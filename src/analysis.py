
from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import chi2

DATE_COL = "Date"
PRICE_COL = "Current Index"


def load_uzse_workbook(path: str | Path) -> pd.DataFrame:
    raw = pd.read_excel(path, sheet_name=0)
    required = {DATE_COL, PRICE_COL}
    missing = required.difference(raw.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")

    df = raw[[DATE_COL, PRICE_COL]].copy()
    df[DATE_COL] = pd.to_datetime(df[DATE_COL], dayfirst=True, errors="coerce")
    df[PRICE_COL] = pd.to_numeric(df[PRICE_COL], errors="coerce")
    df = df.dropna().sort_values(DATE_COL)

    nonpositive = int((df[PRICE_COL] <= 0).sum())
    if nonpositive:
        raise ValueError("Index levels must be positive to calculate log returns.")

    df = df.drop_duplicates(DATE_COL, keep="first").sort_values(DATE_COL)
    df["log_return"] = np.log(df[PRICE_COL]).diff()

    returns = df.dropna(subset=["log_return"]).reset_index(drop=True)

    return returns


def ljung_box_q(x: np.ndarray, lag: int) -> float:
    x = np.asarray(x, dtype=float)
    x = x - x.mean()
    n = len(x)

    if lag < 1 or lag >= n:
        raise ValueError("lag must be between 1 and n-1")

    denom = np.dot(x, x)

    if denom == 0:
        return 0.0

    acf = np.array([
        np.dot(x[k:], x[:-k]) / denom
        for k in range(1, lag + 1)
    ])

    return float(
        n * (n + 2) *
        np.sum(acf**2 / (n - np.arange(1, lag + 1)))
    )


def variance_ratio(x: np.ndarray, q: int) -> float:
    x = np.asarray(x, dtype=float)

    if q < 2 or q >= len(x):
        raise ValueError("q must be between 2 and n-1")

    x = x - x.mean()
    one_period_var = np.var(x, ddof=1)

    if one_period_var == 0:
        return float("nan")

    sums = np.convolve(x, np.ones(q), mode="valid")

    return float(
        np.var(sums, ddof=1) / (q * one_period_var)
    )


def _permutation_null(
    x: np.ndarray,
    reps: int,
    seed: int,
    lags: list[int],
    horizons: list[int]
) -> tuple[dict, dict]:

    """I.i.d.-increments random-walk null via permutation of observed returns."""

    rng = np.random.default_rng(seed)

    q_draws = {lag: np.empty(reps) for lag in lags}
    vr_draws = {q: np.empty(reps) for q in horizons}

    for b in range(reps):
        simulated = rng.permutation(x)

        for lag in lags:
            q_draws[lag][b] = ljung_box_q(simulated, lag)

        for q in horizons:
            vr_draws[q][b] = variance_ratio(simulated, q)

    return q_draws, vr_draws


def run_tests(
    returns: np.ndarray,
    reps: int = 4999,
    seed: int = 20261205,
    lags: list[int] | None = None,
    horizons: list[int] | None = None
) -> tuple[pd.DataFrame, pd.DataFrame]:

    x = np.asarray(returns, dtype=float)
    x = x[np.isfinite(x)]

    if lags is None:
        lags = [1, 5, 10, 20]

    if horizons is None:
        horizons = [2, 4, 8, 16]

    lags = [k for k in lags if k < len(x)]
    horizons = [q for q in horizons if q < len(x)]

    q_null, vr_null = _permutation_null(
        x, reps, seed, lags, horizons
    )

    rng = np.random.default_rng(seed + 1)
    centered = x - x.mean()

    lb_rows, vr_rows = [], []

    for lag in lags:
        observed = ljung_box_q(x, lag)
        null = q_null[lag]

        p = (1 + np.count_nonzero(null >= observed)) / (reps + 1)

        lb_rows.append({
            "max_lag": lag,
            "ljung_box_Q": observed,
            "chi_square_reference_p": float(chi2.sf(observed, lag)),
            "permutation_iid_increments_p": float(p),
            "permutation_null_95pct": float(np.quantile(null, .95))
        })

    # Holm family-wise adjustment across Ljung-Box lag choices.
    if lb_rows:
        order = np.argsort([
            row["permutation_iid_increments_p"]
            for row in lb_rows
        ])

        adjusted = np.empty(len(lb_rows), dtype=float)
        running = 0.0

        for rank, idx in enumerate(order):
            candidate = (
                (len(lb_rows) - rank) *
                lb_rows[idx]["permutation_iid_increments_p"]
            )

            running = max(running, candidate)
            adjusted[idx] = min(1.0, running)

        for idx, row in enumerate(lb_rows):
            row["holm_adjusted_p"] = float(adjusted[idx])

    for q in horizons:
        observed = variance_ratio(x, q)
        null = vr_null[q]
        distance = abs(observed - 1.0)

        p = (
            1 + np.count_nonzero(np.abs(null - 1.0) >= distance)
        ) / (reps + 1)

        # Sign-randomization robustness.
        exceed = 0

        for _ in range(reps):
            wild = centered * rng.choice(
                np.array([-1.0, 1.0]),
                size=len(x)
            )

            exceed += (
                abs(variance_ratio(wild, q) - 1.0) >= distance
            )

        wild_p = (1 + exceed) / (reps + 1)

        vr_rows.append({
            "horizon_q": q,
            "variance_ratio": observed,
            "distance_from_one": distance,
            "permutation_iid_increments_p": float(p),
            "sign_randomization_p": float(wild_p),
            "permutation_null_2_5pct": float(np.quantile(null, .025)),
            "permutation_null_97_5pct": float(np.quantile(null, .975))
        })

    return pd.DataFrame(lb_rows), pd.DataFrame(vr_rows)


def main(workbook: Path, out_dir: Path, reps: int, seed: int) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)

    data = load_uzse_workbook(workbook)

    lb, vr = run_tests(
        data.log_return.to_numpy(),
        reps=reps,
        seed=seed
    )

    # Save aggregate statistical results only.
    lb.to_csv(out_dir / "ljung_box_results.csv", index=False)
    vr.to_csv(out_dir / "variance_ratio_results.csv", index=False)

    print("\nLjung-Box\n", lb.to_string(index=False))
    print("\nVariance ratios\n", vr.to_string(index=False))


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)

    parser.add_argument(
        "--workbook",
        type=Path,
        default=Path("data/private/uzse_price_index_20260905.xlsx")
    )

    parser.add_argument("--out", type=Path, default=Path("outputs"))
    parser.add_argument("--reps", type=int, default=4999)
    parser.add_argument("--seed", type=int, default=20261205)

    args = parser.parse_args()

    main(args.workbook, args.out, args.reps, args.seed)
