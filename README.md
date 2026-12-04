# Tashkent Stock Market: Random Walk Analysis

A reproducible Python analysis of serial dependence and variance-ratio behavior in a Tashkent stock-index dataset.

## Research Question

Do daily log returns of the Uzbekistan Stock Exchange price index behave like a random walk, or do they show serial dependence that would signal weak-form inefficiency?


## Methods

- Calculate daily log returns from validated, chronologically sorted index levels.
- Audit duplicate dates, zero returns, and extreme observations.
- Apply Ljung–Box tests at lags 1, 5, 10, and 20, with Holm-adjusted p-values.
- Calculate overlapping Lo–MacKinlay variance ratios at horizons 2, 4, 8, and 16.
- Estimate permutation p-values by shuffling observed returns.
- Perform sign-randomization robustness tests for variance ratios.
- Generate synthetic random-walk reference paths using locally permuted returns.

Permutation tests assume exchangeable, i.i.d. increments. Results do not independently establish market efficiency or prove a random walk.

## Data policy

The original Excel workbook, cleaned observations, and data-derived outputs are excluded from Git. No third-party market data is downloaded or redistributed.

The original workbook's source and index identity have not been independently verified. Redistribution requires confirmation of the source provider's terms. UZSE attribution: [uzse.uz](https://www.uzse.uz/price_indices/upi).

## Requirements and execution

Python 3.10+.

```bash
python -m pip install -r requirements.txt
python run_analysis.py
```

Alternative:

```bash
python -m src.analysis --workbook "path/to/workbook.xlsx" --out outputs --reps 4999 --seed 20261205
```

## Outputs

Generated locally in `outputs/`:

- `data_audit.json`
- `ljung_box_results.csv`
- `variance_ratio_results.csv`
- `local_analysis_returns.csv`

## References

- Lo, A. W., & MacKinlay, A. C. (1988). *Stock Market Prices Do Not Follow Random Walks*. [DOI](https://doi.org/10.1093/rfs/1.1.41).
- Ljung, G. M., & Box, G. E. P. (1978). *On a Measure of Lack of Fit in Time Series Models*. [DOI](https://doi.org/10.1093/biomet/65.2.297).

## License

MIT applies only to original code and documentation, not third-party data or the original workbook.
