"""Testes da estimativa de impacto prático (T20, #117)."""

import plotly.graph_objects as go
import pytest

import figures
import impact
from config import PALETTE
from schema import load_dataset, load_runs


def _df():
    df = load_dataset()
    return df if not df.empty else load_runs(include_synthetic=True)


def test_ci_impact_table_computes_hours_cost_and_savings():
    df = _df()
    tbl = impact.ci_impact_table(df, project="next-app", scenario="ci",
                                 runs_per_day=30, days_per_month=22, rate_per_min_usd=0.010)
    assert not tbl.empty
    assert set(tbl["manager"]) == set(PALETTE)
    npm = tbl[tbl["manager"] == "npm"].iloc[0]
    assert npm["saved_hours_month"] == pytest.approx(0.0)
    assert npm["saved_usd_month"] == pytest.approx(0.0)
    assert npm["speedup_vs_ctrl"] == pytest.approx(1.0)
    # 660 runs * median_s / 3600
    assert npm["hours_month"] == pytest.approx(660 * npm["median_s"] / 3600.0)
    assert npm["cost_usd_month"] == pytest.approx(660 * (npm["median_s"] / 60.0) * 0.010)


def test_disk_impact_same_versions_does_not_repeat_hard_links():
    df = _df()
    tbl = impact.disk_impact_table(df, project="next-app", scenario="ci", n_projects=10,
                                   sharing="same")
    assert not tbl.empty
    for _, row in tbl.iterrows():
        copies = 1 if row["manager"] in impact.HARDLINK_MANAGERS else 10
        expected_gb = (row["project_mb"] * copies + row["cache_mb"]) / 1024.0
        assert row["total_gb"] == pytest.approx(expected_gb)
    # pnpm e Bun: os 10 projetos apontam para os mesmos inodes do store.
    pnpm = tbl.set_index("manager").loc["pnpm"]
    npm = tbl.set_index("manager").loc["npm"]
    assert pnpm["total_gb"] < npm["total_gb"]


def test_disk_impact_distinct_versions_multiplies_everything():
    df = _df()
    tbl = impact.disk_impact_table(df, project="next-app", scenario="ci", n_projects=10,
                                   sharing="distinct")
    for _, row in tbl.iterrows():
        assert row["total_gb"] == pytest.approx((row["project_mb"] + row["cache_mb"]) * 10 / 1024.0)


def test_disk_impact_one_project_is_the_measured_footprint():
    assert impact.disk_impact_total_mb("pnpm", 300.0, 2.0, 1, "same") == pytest.approx(302.0)
    assert impact.disk_impact_total_mb("npm", 300.0, 90.0, 1, "same") == pytest.approx(390.0)
    assert impact.disk_impact_total_mb("npm", 300.0, 90.0, 1, "distinct") == pytest.approx(390.0)
    with pytest.raises(ValueError):
        impact.disk_impact_total_mb("npm", 1.0, 1.0, 1, "metade")


def test_impact_figures_use_fixed_palette():
    df = _df()
    ci_df = impact.ci_impact_table(df)
    disk_df = impact.disk_impact_table(df)
    fig_ci = figures.fig_impact_ci(ci_df)
    fig_disk = figures.fig_impact_disk(disk_df, impact.DEFAULT_DEV_PROJECTS)
    assert isinstance(fig_ci, go.Figure) and len(fig_ci.data) == 1
    assert isinstance(fig_disk, go.Figure) and len(fig_disk.data) == 1
    assert set(fig_ci.data[0].marker.color) <= set(PALETTE.values())
    assert set(fig_disk.data[0].marker.color) <= set(PALETTE.values())
