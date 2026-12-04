"""Testes do dashboard base e dos gráficos (T10, #105)."""

import sys

import pandas as pd
import plotly.graph_objects as go
import pytest
from streamlit.testing.v1 import AppTest

import adoption
import figures
import stats
from config import PALETTE, ROOT
from schema import load_runs

sys.path.insert(0, str(ROOT))
import app  # noqa: E402, I001


def test_figures_use_fixed_palette():
    df = load_runs()
    if df.empty:
        df = load_runs(include_synthetic=True)
    desc = stats.describe(df)
    fig = figures.fig_metric_by_scenario(desc)
    assert isinstance(fig, go.Figure)
    assert len(fig.data) > 0
    for trace in fig.data:
        assert trace.marker.color in PALETTE.values()

    vs_ctrl = stats.compare_to_control(df, n_resamples=100)
    fig_sp = figures.fig_speedup_vs_control(vs_ctrl)
    assert isinstance(fig_sp, go.Figure)
    for trace in fig_sp.data:
        if trace.marker and trace.marker.color:
            assert trace.marker.color in PALETTE.values()


def test_dashboard_renders_all_tabs_without_errors():
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60)
    at.run()
    assert not at.exception
    # `at.tabs` traz também as abas aninhadas, intercaladas (a de Adoção tem "Valores
    # absolutos" e "Participação (%)" dentro dela). As 7 de primeiro nível têm de estar
    # todas presentes e na ordem certa entre si.
    tab_labels = [t.label for t in at.tabs]
    assert set(app.TABS) <= set(tab_labels)
    posicoes = [tab_labels.index(t) for t in app.TABS]
    assert posicoes == sorted(posicoes)


def test_aba_de_adocao_desenha_os_graficos():
    """Com os CSVs da T15 presentes, a aba sai do estado de espera e mostra as figuras."""
    if not adoption.available():
        pytest.skip("sem data/npm_downloads/: rode `uv run lab05 downloads`")
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60)
    at.run()
    assert not at.exception
    assert len(at.get("plotly_chart")) >= 4   # as outras abas + as 4 figuras da adoção
    textos = " ".join(m.value for m in at.markdown)
    assert "Séries históricas de downloads" in textos
    assert "Crescimento no último ano" in textos
    assert "Adoção × speedup medido" in textos
    # a limitação central não pode sumir da tela
    avisos = " ".join(e.value for e in at.error)
    assert "download não é uso" in avisos.lower() or "já vem instalado" in avisos



def test_yarn_footprint_stacks_project_and_cache():
    df = load_runs(include_synthetic=True)
    fig = figures.fig_yarn_footprint(df)
    assert fig.layout.barmode == "stack"
    names = {t.name for t in fig.data}
    assert names == {"No projeto", "No cache"}
    for trace in fig.data:
        assert set(trace.marker.color) <= set(PALETTE.values())


def test_yarn_readings_use_data():
    df = load_runs(include_synthetic=True)
    yarn = df[df["manager"].isin(stats.YARN_VARIANTS)]
    text = app._yarn_time_reading(yarn, stats.machine_agreement(yarn, stats.YARN_VARIANTS))
    assert "células" in text
    assert app._range(0.231, 0.229) == "cerca de 0,23 s"


def test_tab_vs_npm_claims_and_footprint_figures():
    df = load_runs(include_synthetic=True)
    vs_ctrl = stats.compare_to_control(df, n_resamples=100)
    claims = stats.compare_claims(vs_ctrl)
    assert not claims.empty
    fig_claims = figures.fig_claims_vs_measured(claims)
    assert isinstance(fig_claims, go.Figure) and len(fig_claims.data) > 0

    fig_all = figures.fig_footprint(df, scenario="ci")
    assert fig_all.layout.barmode == "stack"
    for trace in fig_all.data:
        assert set(trace.marker.color) <= set(PALETTE.values())

    agreement = stats.machine_agreement(df, list(PALETTE))
    reading = app._vs_npm_time_reading(df, vs_ctrl, agreement)
    assert "Wilcoxon" not in reading and "Holm" in reading
    assert "promessas" in " ".join(m.value.lower() for m in []) or app._claims_reading(claims)


# --------------------------------------------------------------------------- revisão dos gráficos (#125)


def test_distribution_shows_every_run_per_manager():
    df = load_runs(include_synthetic=True)
    fig = figures.fig_distribution(df, "express-api", "cold")
    assert {t.type for t in fig.data} == {"box"}
    assert all(t.boxpoints == "all" for t in fig.data)
    assert {t.marker.color for t in fig.data} <= set(PALETTE.values())


def test_speedup_marks_non_significant_as_open():
    df = load_runs(include_synthetic=True)
    vs = stats.compare_to_control(df, n_resamples=50)
    fig = figures.fig_speedup_vs_control(vs, log_y=True)
    data = [t for t in fig.data if t.y is not None and any(v is not None for v in t.y)]
    symbols = {s for t in data for s in (t.marker.symbol if isinstance(t.marker.symbol, tuple)
                                         else (t.marker.symbol,))}
    assert symbols <= {"circle", "circle-open"}
    legend = [t for t in fig.data if t.showlegend is not False]
    assert legend and all(t.marker.symbol in (None, "circle") for t in legend)   # legenda sempre cheia


def test_bars_have_independent_y_axes():
    df = load_runs(include_synthetic=True)
    fig = figures.fig_metric_by_scenario(stats.describe(df))
    assert fig.layout.yaxis2.matches is None


def test_claims_axis_is_not_stretched_by_slogan():
    df = load_runs(include_synthetic=True)
    claims = stats.compare_claims(stats.compare_to_control(df, n_resamples=50))
    fig = figures.fig_claims_vs_measured(claims)
    assert fig.layout.yaxis.range[1] < 3          # log10(160) ≈ 2,2; antes ia a 25
    assert all(a.y < 3 for a in fig.layout.annotations if a.yref and a.yref.startswith("y"))


def test_adoption_share_leaves_npm_out():
    weekly = adoption.load_weekly()
    if weekly.empty:
        pytest.skip("sem séries de downloads")
    fig = figures.fig_adoption_share(weekly)
    assert "npm" not in {t.name for t in fig.data}


def test_xrange_collapses_equal_ends():
    assert app._xrange(0.41, 0.44) == "cerca de 0,4×"
    assert app._xrange(1.2, 3.4) == "1,2×–3,4×"


def test_dashboard_first_presentation_last_and_talk_numbers():
    assert app.TABS[0] == "Dashboard" and app.TABS[-1] == "Apresentação"
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=120).run()
    assert not at.exception
    labels = [m.label for m in at.metric]
    for esperado in ("Usam Node.js", "Instalações medidas", "Mais rápido por célula",
                     "Promessas acima do medido"):
        assert esperado in labels


def test_direction_consistency_counts_only_significant_comparisons():
    vs = pd.DataFrame({
        "project": ["p", "p", "p"], "scenario": ["ci"] * 3, "manager": ["a", "b", "c"],
        "speedup": [2.0, 0.5, 1.1], "reject": [True, True, False],
    })
    by_machine = pd.DataFrame({
        "machine": ["m1", "m2"] * 3, "project": ["p"] * 6, "scenario": ["ci"] * 6,
        "manager": ["a", "a", "b", "b", "c", "c"], "speedup": [1.5, 3.0, 0.8, 1.2, 0.9, 1.3],
    })
    assert stats.direction_consistency(vs, by_machine) == (1, 2)
