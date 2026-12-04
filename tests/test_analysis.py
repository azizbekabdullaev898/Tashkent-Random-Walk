
import numpy as np
import pandas as pd
from src.analysis import ljung_box_q, variance_ratio, run_tests
import src.analysis as analysis


def test_ljung_box_nonnegative():
    x = np.random.default_rng(4).normal(size=200)
    assert ljung_box_q(x, 5) >= 0


def test_variance_ratio_iid_near_one():
    x = np.random.default_rng(5).normal(size=100_000)
    assert abs(variance_ratio(x, 2) - 1) < 0.03


def test_run_tests_returns_expected_tables():
    x = np.random.default_rng(6).normal(size=300)
    lb, vr = run_tests(x, reps=99, lags=[1, 5], horizons=[2, 4])

    assert list(lb.max_lag) == [1, 5]
    assert list(vr.horizon_q) == [2, 4]
    assert lb.permutation_iid_increments_p.between(0, 1).all()


def test_main_does_not_export_individual_observations(tmp_path, monkeypatch):
    synthetic_returns = np.random.default_rng(9).normal(size=300)

    monkeypatch.setattr(
        analysis,
        "load_uzse_workbook",
        lambda _: pd.DataFrame({"log_return": synthetic_returns})
    )

    output_dir = tmp_path / "outputs"

    analysis.main(
        tmp_path / "workbook.xlsx",
        output_dir,
        99,
        20261205
    )

    generated_files = {f.name for f in output_dir.iterdir()}

    assert generated_files == {
        "ljung_box_results.csv",
        "variance_ratio_results.csv"
    }
