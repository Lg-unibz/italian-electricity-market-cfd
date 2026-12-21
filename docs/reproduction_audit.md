# Reproduction audit

## Maintenance verification, 21 December 2026

The original v1.1.0 output records remain the reference. A clean Windows
Python 3.14 environment installed the locked dependencies and passed the
offline tests. The corrected Energy Economics manuscript passed 297 checks
against the regenerated reference tables and ten manuscript figures. The
software manifest corrects the packaging-test hash that had been recorded
from v1.0.0 and records the maintenance changes to the runner and verifier.

The 1.1.1 runner regenerated 28 historical tables and 12 figures. All 40
historical files and all 21 preprocessing files matched the frozen SHA-256
reference with the original inputs and reference environment.

An independent acquisition of the public GME annual statistical archives
reproduced all 561,096 nominal input prices after decimal ROUND_HALF_UP to
cents. The workbook files differ at the byte level. The refreshed 2024 Terna
forecast changed 57 selected values and 14 preprocessing outputs. It is not
used by the historical CfD backtest. The historical results obtained with
current provider inputs matched 31 of 40 archived files byte-for-byte; the
other nine CSVs differed only by floating-point amounts up to 9.54e-7 in
their respective units. All twelve historical figures matched byte-for-byte.

The original audit below describes the earlier v1.0.0 run and its scope.

Audit date: 2026-07-28

Reference environment:

- Windows 11;
- Python 3.14.0;
- NumPy 2.5.0;
- pandas 3.0.4;
- Matplotlib 3.11.0;
- seaborn 0.13.2;
- pyproj 3.7.2.

Verified evidence:

- 26 copied scientific source, runner, and research-document files were
  byte-identical to the internal research repository;
- the public package, using the same local raw inputs, regenerated all 21
  preprocessing files with identical SHA-256 hashes;
- it regenerated all 20 historical tables and 8 paper figures with identical
  SHA-256 hashes;
- the full reference verifier passed for 140 software, input, provenance, and
  output files;
- the manuscript consistency verifier passed 317 checks covering every paper
  figure reference, static quantitative table, regional row, robustness flow,
  and headline numerical claim.
- the historical Terna downloader reproduced all 20 annual capacity and
  production files semantically; 14 were byte-identical and six contained the
  same complete row set in a different provider-return order.

Reference results:

- selected Copernicus technology: `ic2_5hh100e`;
- `K_P50`: 91.63795919934368 real-2024 EUR/MWh;
- `K_P25`: 98.6846843409995 real-2024 EUR/MWh;
- annualized cost: 178395.1046661212 real-2024 EUR/MW-year.

The authoritative per-file evidence is stored in
`reproducibility/reference_manifest.json`. Re-run both verification scripts
after any change to scientific code, result tables, figures, or the manuscript.
