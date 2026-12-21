# Reproducibility protocol

## Maintenance release 1.1.1

The reference manifest retains the v1.1.0 scientific inputs and outputs. The
software records describe the maintenance release. Git checkouts must preserve
LF line endings for byte-identical software checks, for example use
`git -c core.autocrlf=false clone <repository-url>`.

The 2015–2024 backtest requires GME prices, annual Terna capacity and
production, the normalized Copernicus wind CSV from the companion dataset and
the 2024 ISTAT boundary layer for maps. The 2024 preprocessing baseline also
requires the Terna wind forecast. Reproducing Copernicus normalization from
scratch additionally requires the original CDS ZIP archives and Natural Earth
Admin-1 5.1.1. These provenance archives are not required when using the
archived normalized CSV.

The ten public GME annual statistical archives can be converted into the input
layout using `scripts/prepare_gme_statistical_inputs.py`. Download Anno2015.zip
through Anno2024.zip into one directory, then run:

```powershell
python -X utf8 scripts/prepare_gme_statistical_inputs.py `
  --package-root . --archives-dir path/to/gme-archives --output-dir data/raw/xlsx
```

The converter rounds nominal prices to cents with decimal ROUND_HALF_UP. It
reproduces all 561,096 archived input price values, but the generated XLSX
files have different SHA-256 values from the original GME exports. Treat them
as numerically equivalent input, not byte-identical input.

Terna's current 2024 forecast differs from the frozen snapshot and changes
the 2024 preprocessing outputs. The historical backtest uses the normalized
Copernicus hourly profile and annual Terna capacity and production; it does not
use the forecast. Reordered or revised provider data can cause byte-level
differences. Record the download date and compare actual values separately.

The historical runner now generates all twelve archived figures, including
both Sharpe maps. The original 2026-09-16 manifest recorded the v1.0.0 hash of
`tests/test_package_manifest.py`; its software hash is corrected for this
maintenance version. Reference hashes for inputs and outputs are unchanged.

This document describes the complete local workflow for rebuilding the
preprocessing baseline and the historical CfD backtest.

## 1. Environment

The paper reference environment is Python 3.14.0. Install the exact dependency
versions recorded in the lock file:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-lock.txt
```

Set the source path for direct execution:

```powershell
$env:PYTHONPATH = "src"
```

## 2. Acquire inputs

Follow `data/README.md` and `data/source_manifest.csv`. GME files are obtained
from the historical zonal-price portal. Terna files are downloaded through the
included adapter where an API endpoint is available. Copernicus retrieval
requires a CDS account and acceptance of the dataset terms.

Download the annual Terna capacity and production files with:

```powershell
python -X utf8 scripts/fetch_terna_historical_wind.py
```

Download the optional geographic layers with:

```powershell
python -X utf8 scripts/fetch_istat_boundaries.py
python -X utf8 scripts/fetch_natural_earth_admin1.py
```

Retrieve and normalise Copernicus ADM1 archives with:

```powershell
python -X utf8 scripts/fetch_copernicus_wind_archives.py
python -X utf8 scripts/prepare_copernicus_wind.py
```

The normaliser maps 110 coded Italian ADM1 units to 20 regions using
geodesic-area weights. It writes the canonical long-form CSV expected by the
backtest.

## 3. Run and validate

Run the offline tests first:

```powershell
$env:PYTHONPATH = "src"
python -m unittest discover -s tests -v
```

Run the 2024 preprocessing pipeline:

```powershell
python -X utf8 scripts/fetch_terna_wind_data.py
python -X utf8 scripts/run_pipeline.py
```

The pipeline writes auditable CSVs and diagnostic figures under
`data/processed/`. It checks 8,784 Europe/Rome delivery hours per 2024 zone,
capacity-factor bounds, and the known Terna source-hour gap.

Run the complete historical comparison:

```powershell
python -X utf8 scripts/run_historical_cfd_backtest.py
```

Use `--skip-maps` if ISTAT boundaries are unavailable. Results are written to
`results/historical_cfd_backtest_2015_2024/`.

Verify input and output hashes against the reference run:

```powershell
python -X utf8 scripts/verify_reproduction.py
```

The verifier covers all runtime inputs, all 21 preprocessing outputs, and all
40 historical-backtest outputs. A mismatch is a failed reproduction even when
the pipeline itself exits successfully.

If the manuscript source is available, run:

```powershell
python -X utf8 scripts/verify_manuscript_consistency.py `
  --manuscript path/to/main.tex
```

For the Energy Economics revision this checks ten referenced figures,
calibration, technology selection, proxy validation, concentration,
public settlements, regional outcomes, distribution statistics, and the
volume-limit appendix. The earlier manuscript layout remains supported.

## 4. Reproducibility notes

- The empirical unit is a stylised 1 MW regional proxy asset, not an individual
  metered wind farm.
- Prices are converted to real 2024 EUR/MWh using the Italian annual-average
  HICP values embedded in the input module.
- Terna annual data provide capacity weights and an external production check;
  Copernicus/ERA5 supplies the homogeneous hourly wind profiles.
- The historical mapping assigns Umbria to Centro Nord and Calabria to Sud
  through 2020, then applies the seven-zone configuration from 2021.
- No NPV, ROI, future-price scenario, stochastic extension, or original hybrid
  mechanism is generated by this release.

For the full equations, assumptions, and output contracts, read
[`historical_cfd_backtest.md`](historical_cfd_backtest.md).

## 5. Zenodo data deposit

The normalized Copernicus input is redistributable under CC BY 4.0 but is too
large for ordinary GitHub tracking. GME and Terna raw files are excluded from
redistribution. After reproducing the outputs, build the separate data record:

```powershell
python -X utf8 scripts/build_zenodo_data_deposit.py
```

The published dataset is DOI `10.5281/zenodo.22790673`. The maintenance release
uses this existing scientific dataset and does not require a replacement.
