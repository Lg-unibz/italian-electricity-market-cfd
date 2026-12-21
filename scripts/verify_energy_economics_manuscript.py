"""Verify the Energy Economics manuscript against regenerated results."""

import argparse
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from cfd_analysis.historical_backtest import _build_zonal_concentration_summary
from verify_manuscript_consistency import (
    Audit, MECHANISM_ORDER, PACKAGE_ROOT, regional_result_row,
    table_block, verify_distribution_table,
)
def csv(name, **kwargs):
    return pd.read_csv(TABLES / f"{name}.csv", **kwargs)


def block(label, end=r"\end{table}"):
    return table_block(manuscript, rf"\label{{{label}}}", end)


def require_row(label, fields, end=r"\end{table}"):
    audit.contains(block(label, end), " & ".join(map(str, fields)), f"{label} {fields[0]}")


def find_unique(frame, **selectors):
    for column, value in selectors.items():
        frame = frame.loc[frame[column].eq(value)]
    if len(frame) != 1:
        raise ValueError(f"{selectors} matched {len(frame)} rows")
    return frame.iloc[0]


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--manuscript", type=Path, required=True)
parser.add_argument("--results-dir", type=Path, default=PACKAGE_ROOT / "results" / "historical_cfd_backtest_2015_2024")
args = parser.parse_args()
TABLES = args.results_dir / "tables"
manuscript = args.manuscript.read_text(encoding="utf-8")
audit = Audit()
figure_names = re.findall(r"\\includegraphics(?:\[[^\]]*\])?\{(figures/[^}]+)\}", manuscript)
for name in figure_names:
    manuscript_figure = args.manuscript.parent / name
    reference_figure = args.results_dir / name
    audit.require(manuscript_figure.is_file() and reference_figure.is_file() and manuscript_figure.read_bytes() == reference_figure.read_bytes(), f"figure {name}")
print("Figure file checks:", len(figure_names))

for row in csv("uniform_strike_calibration").itertuples(index=False):
    audit.contains(manuscript, f"{row.reference_flh_mwh_per_mw:,.2f}", f"{row.strike_label} FLH")
    calibration = manuscript.split(r"\label{eq:strikes}", 1)[1].split(r"\label{eq:calibrated_strikes}", 1)[0]
    audit.contains(calibration,
                   f"{row.strike_real_2024_eur_per_mwh:.2f}", f"{row.strike_label} strike")
for row in csv("copernicus_technology_selection").itertuples(index=False):
    escaped = row.technology.replace("_", r"\_")
    require_row("tab:technology_selection", [
        rf"\texttt{{{escaped}}}", f"{row.mean_absolute_error_mwh_per_mw:,.1f}",
        f"{row.mean_bias_mwh_per_mw:,.1f}", "Yes" if row.selected_national_technology else "No",
    ])

proxy = csv("regional_proxy_validation")
populations = {
    "All capacity": "all_observed_capacity",
    "Positive production": "positive_observed_production",
    r"$\ge 10$ MW": "positive_observed_production_and_capacity_gte_10_mw",
    "Positive prod.": "positive_observed_production",
}
for line in block("tab:proxy_validation_summary").splitlines():
    parts = [part.strip() for part in line.removesuffix(r"\\").split("&")]
    if len(parts) != 7 or parts[1] not in populations:
        continue
    displayed, population = parts[:2]
    if displayed == "National (Italy)":
        level, unit = "national", "Italy"
    elif displayed == "Pooled regions":
        level, unit = "pooled_region_year", "Italy"
    else:
        level, unit = "historical_zone", displayed.split(" (")[0]
    row = find_unique(proxy, geographic_level=level, geographic_unit=unit, analysis_population=populations[population])
    require_row("tab:proxy_validation_summary", [
        displayed, population, row.eligible_region_years, f"{row.mae_mwh_per_mw:.1f}",
        f"{row.mean_bias_mwh_per_mw:.1f}", f"{row.pearson_r:.3f}", f"{row.spearman_rho:.3f}",
    ])

concentration = csv("zonal_concentration_summary")
umbria = csv("zonal_concentration_annual").query("region == 'Umbria'")
concentration = pd.concat([
    concentration.loc[concentration.region.ne("Umbria")],
    *(_build_zonal_concentration_summary(spell) for _, spell in umbria.groupby("zone")),
], ignore_index=True)
for fin in concentration.loc[concentration.mechanism.eq("schlecht_fcfd")].itertuples(index=False):
    yard = find_unique(concentration, region=fin.region, historical_zone=fin.historical_zone,
                       mechanism="zonal_yardstick_cfd", strike_label="K_P50")
    display = fin.region
    if fin.eligible_years < 10:
        display += f" ({fin.first_year % 100:02d}--{fin.last_year % 100:02d})"
    require_row("tab:zonal_concentration_summary", [
        display, fin.historical_zone, f"{fin.mean_own_capacity_share * 100:.1f}",
        f"{fin.mean_zonal_hhi:.3f}", f"{fin.inclusive_std_annual_revenue_real_2024_eur_per_mw / 1000:.2f}",
        f"{fin.inclusive_to_leave_one_out_sd_ratio:.3f}",
        f"{yard.inclusive_std_annual_revenue_real_2024_eur_per_mw / 1000:.2f}",
        f"{yard.inclusive_to_leave_one_out_sd_ratio:.3f}",
    ])

flow = csv("zonal_public_settlement_summary")
statistics = {
    "full_sample_annual_mean": "Full mean",
    "full_sample_annual_median": "Median",
    "excluding_2021_2022_annual_mean": r"Excl.\ crisis",
}
for conv in flow.loc[flow.mechanism.eq("conventional_cfd") & flow.strike_label.eq("K_P50")].itertuples(index=False):
    fin = find_unique(flow, zone=conv.zone, summary_statistic=conv.summary_statistic,
                      mechanism="schlecht_fcfd", strike_label="not_applicable")
    values = (conv.top_up_real_2024_eur_per_mw, conv.clawback_real_2024_eur_per_mw,
              conv.net_public_cost_real_2024_eur_per_mw, fin.clawback_real_2024_eur_per_mw,
              fin.net_public_cost_real_2024_eur_per_mw)
    zone = "Calabria (2021--2024)" if conv.zone == "Calabria" else conv.zone
    require_row("tab:zonal_public_settlement_kp50", [zone, statistics[conv.summary_statistic],
                                                    *(f"{value / 1000:.1f}" for value in values)])

for row in csv("centro_sud_leave_one_out_summary").itertuples(index=False):
    inc = row.inclusive_std_annual_revenue_real_2024_eur_per_mw
    loo = row.leave_one_out_std_annual_revenue_real_2024_eur_per_mw
    require_row("tab:centro_sud_leave_one_out", [
        row.region, row.mechanism.removesuffix(" CfD") if row.mechanism == "Zonal Yardstick CfD" else row.mechanism,
        f"{row.mean_own_capacity_share * 100:.1f}",
        f"{inc / 1000:.2f}", f"{loo / 1000:.2f}", f"{inc / loo:.3f}",
        f"{row.inclusive_mean_annual_revenue_real_2024_eur_per_mw / 1000:.2f}",
    ])

source = csv("regional_comparison_map_source", dtype={"producer_sharpe_ratio": str})
full = " ".join(block("tab:regional_results_full", r"\end{longtable}").split())
for region, rows in source.groupby("region"):
    for mechanism, row in rows.set_index("mechanism").loc[list(MECHANISM_ORDER)].iterrows():
        row["mechanism"] = mechanism
        expected = regional_result_row(row, include_region=mechanism == "market_only")
        if mechanism == "schlecht_fcfd" and region in {"Sardegna", "Sicilia"}:
            expected = expected.replace(r"$+\infty$", "Undef.")
        audit.contains(full, " ".join(expected.split()), f"regional row {region}/{mechanism}")
distribution = Audit()
verify_distribution_table(distribution, manuscript, TABLES, source)
for failure in distribution.failures:
    if "Sharpe range ('Sharpe Ratio', 'Financial CfD')" not in failure:
        audit.failures.append(failure)
audit.checks += distribution.checks - 1
fin = pd.to_numeric(source.loc[source.mechanism.eq("schlecht_fcfd"), "producer_sharpe_ratio"], errors="coerce")
fin = fin.loc[fin.notna() & fin.abs().lt(float("inf"))]
audit.contains(block("tab:regional_distribution"), f"{fin.min():.2f}--{fin.max():.2f}", "Financial CfD finite Sharpe range")

vf = csv("annual_market_only_value_factor")
require_row("tab:value_factor_summary", ["Overall Mean", f"{vf.value_factor.mean():.3f}"])
require_row("tab:value_factor_summary", ["Sample Standard Deviation", f"{vf.value_factor.std():.3f}"])
for kind in ("Minimum", "Maximum"):
    record = vf.loc[getattr(vf.value_factor, "idxmin" if kind == "Minimum" else "idxmax")()]
    require_row("tab:value_factor_summary", [
        f"{kind} Observation ({record.region}, {int(record.year)})", f"{record.value_factor:.3f}",
    ])
for row in csv("zonal_yardstick_30000_mwh_limit").itertuples(index=False):
    annual_generation_values = vf.loc[vf.region.eq(row.region), "regional_generation_mwh_per_mw"]
    std = annual_generation_values.std()
    annual_generation = f"{row.mean_annual_generation_mwh_per_mw:,.1f} $\\pm$ {std:,.1f}"
    duration_sd = (row.limit_mwh_per_mw / annual_generation_values).std()
    duration = f"{row.estimated_years_to_30000_mwh_per_mw:.1f} $\\pm$ {duration_sd:.1f}"
    require_row("tab:app_volume_limit", [row.region, row.zone_2024, annual_generation, duration])

print(f"Manuscript checks: {audit.checks - len(audit.failures)}/{audit.checks}")
for failure in audit.failures:
    print("Mismatch:", failure)


raise SystemExit(bool(audit.failures))
