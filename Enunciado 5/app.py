"""Dashboard Streamlit do Lab05 — Experimento em Software Real (npm × pnpm × Yarn × Bun).

Abas: Dashboard (gráficos principais) · Todos × npm · Yarn × Yarn · Adoção × desempenho · Impacto ·
Método & Links · Apresentação (o estudo em 10 minutos, na ordem das falas).
Lê o dataset congelado pela validação (`data/processed/runs_all.csv`, T13). Sem ele, junta a coleta
em `data/raw/<maquina>/runs.csv` via `schema.load_runs()`, que deixa de fora o piloto e o
sintético. Enquanto ela não existe, mostra o piloto (ou, sem piloto, o CSV sintético) com aviso
explícito.

Issues: #105 (T10), #111 (T14), #113 (T16), #115 (T18), #117 (T20).
"""

from __future__ import annotations

import sys
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

import adoption  # noqa: E402
import figures  # noqa: E402
import impact  # noqa: E402
import stats  # noqa: E402
from config import (  # noqa: E402
    ALPHA,
    CONTROL,
    DASHBOARD_URL,
    MANAGERS,
    PROJECTS,
    PROJECTS_URL,
    REPO_URL,
    SCENARIOS,
    YARN_VARIANTS,
)
from schema import load_dataset, load_runs  # noqa: E402

TABS = (
    "Dashboard",
    "Todos × npm",
    "Yarn × Yarn",
    "Adoção × desempenho",
    "Impacto",
    "Método & Links",
    "Apresentação",
)


@st.cache_data
def get_runs() -> tuple[pd.DataFrame, str]:
    """Dataset validado; sem ele, a coleta crua; sem ela, o piloto; sem piloto, o sintético."""
    df = load_dataset()
    if df.empty:
        df = load_runs()
    if not df.empty:
        machines = sorted(df["machine"].dropna().unique())
        if len(machines) < 3 or set(df["scenario"].unique()) < set(SCENARIOS):
            return df, "partial"
        return df, "full"
    pilot = load_runs(include_pilot=True)
    if not pilot.empty:
        return pilot, "pilot"
    return load_runs(include_synthetic=True), "synthetic"


def render_header(df: pd.DataFrame, source_kind: str) -> None:
    """Cabeçalho com pergunta de pesquisa, status dos dados e links do projeto."""
    st.title("Lab05 — Gerenciadores de Pacotes Node no Windows 11")
    st.markdown(
        "> **Pergunta:** *Quanto tempo e quanto disco cada gerenciador gasta para instalar projetos "
        "Node reais no Windows? As promessas dos fabricantes se confirmam? A adoção real acompanha "
        "o desempenho?*"
    )
    st.caption(
        f"[Dashboard publicado]({DASHBOARD_URL}) · [Repositório GitHub]({REPO_URL}) · "
        f"[Board Kanban Lab]({PROJECTS_URL}) · "
        f"Controle: `{CONTROL}` · Nível de significância: `α = {ALPHA:.2f}`".replace("0.", "0,")
    )

    if source_kind == "synthetic":
        st.warning(
            "**Modo sintético:** Ainda não há coleta real versionada; exibindo `data/raw/synthetic/runs.csv` "
            "(números inventados apenas para desenvolvimento da interface e dos testes)."
        )
    elif source_kind in ("partial", "pilot"):
        machines = ", ".join(sorted(df["machine"].unique()))
        scenarios = ", ".join(sorted(df["scenario"].unique()))
        label = "Dados do piloto" if source_kind == "pilot" else "Coleta parcial"
        st.info(
            f"**{label}:** Exibindo {len(df)} instalações medidas "
            f"(máquina(s): `{machines}`; cenário(s): `{scenarios}`). "
            "A análise definitiva entra após a coleta completa nas 3 máquinas (T12a/b/c)."
        )

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Instalações medidas", len(df))
    c2.metric("Tratamentos", df["manager"].nunique())
    c3.metric("Cenários", df["scenario"].nunique())
    valid_pct = ((df["exit_code"] == 0) & df["build_ok"].astype(bool)).mean()
    c4.metric("Taxa de builds válidos", f"{valid_pct:.1%}".replace(".", ","))


def _vs_npm_time_reading(
    df: pd.DataFrame, vs_ctrl: pd.DataFrame, agreement: pd.DataFrame
) -> str:
    """Leitura do tempo e concordância entre máquinas calculada diretamente dos dados."""
    if vs_ctrl.empty:
        return ""
    lines = []
    n_cells = len(vs_ctrl[["project", "scenario"]].drop_duplicates())
    n_sig = int(vs_ctrl["reject"].sum())
    faster_sig = int((vs_ctrl["reject"] & (vs_ctrl["speedup"] > 1)).sum())
    slower_sig = int((vs_ctrl["reject"] & (vs_ctrl["speedup"] < 1)).sum())
    lines.append(
        f"- Das **{len(vs_ctrl)} comparações** contra o `npm` ({n_cells} células × 5 tratamentos), "
        f"**{n_sig}** rejeitam $H_0$ após correção de Holm ($\\alpha = {_num(ALPHA, 2)}$): em "
        f"**{faster_sig}** o tratamento é significativamente mais rápido e em **{slower_sig}** é mais lento."
    )

    pnpm = vs_ctrl[vs_ctrl["manager"] == "pnpm"]
    if not pnpm.empty:
        wins_pnpm = int((pnpm["reject"] & (pnpm["speedup"] > 1)).sum())
        lines.append(
            f"- **{_label('pnpm')} é o mais consistente:** vence o `npm` em **{wins_pnpm} de "
            f"{len(pnpm)} células**, com speedup de {_num(pnpm['speedup'].min())}× a "
            f"{_num(pnpm['speedup'].max())}× (sem nenhuma derrota significativa)."
        )

    bun = vs_ctrl[vs_ctrl["manager"] == "bun"]
    if not bun.empty:
        reinst = bun[bun["scenario"] == "reinstall"]
        other = bun[bun["scenario"] != "reinstall"]
        slower = other[other["speedup"] < 1]
        parts = []
        if not reinst.empty:
            parts.append(
                f"no **reinstalar** dispara para {_xrange(reinst['speedup'].min(), reinst['speedup'].max())} "
                f"({_range(reinst['median_manager'].min(), reinst['median_manager'].max())})"
            )
        if not slower.empty:
            parts.append(
                f"mas perde do `npm` em {len(slower)} células de projeto menor "
                f"({_xrange(slower['speedup'].min(), slower['speedup'].max())})"
            )
        if parts:
            lines.append(f"- **{_label('bun')} depende muito do cenário:** " + ", ".join(parts) + ".")

    pnp_next = vs_ctrl[(vs_ctrl["manager"] == "yarn-berry-pnp") & (vs_ctrl["project"] == "next-app")]
    if not pnp_next.empty:
        warm = pnp_next[pnp_next["scenario"] == "warm-cache"]
        if not warm.empty:
            w = warm.iloc[0]
            lines.append(
                f"- **{_label('yarn-berry-pnp')}** brilha no projeto grande (`Next.js`), chegando a "
                f"**{_num(w['speedup'])}×** no cache quente ({_num(w['median_manager'])} s contra "
                f"{_num(w['median_control'])} s do `npm`), ao evitar a extração de milhares de arquivos no NTFS."
            )

    if not agreement.empty and agreement["n_machines"].notna().all():
        n_machines = int(agreement["n_machines"].max())
        if n_machines > 1:
            same = agreement[agreement["n_agree"] == agreement["n_machines"]]
            lines.append(
                f"- **Concordância entre máquinas (ameaça C1):** o vencedor absoluto é o mesmo nas "
                f"{n_machines} máquinas em **{len(same)} de {len(agreement)} células** "
                "(ex.: `Bun` vence `reinstall` e `pnpm` vence `React + Vite` nas 3 máquinas)."
            )
    return "\n".join(lines)


FRAGILE_S = 0.1   # abaixo disto o speedup depende da resolução do relógio (#125, ponto 10)


def _claims_reading(claims_df: pd.DataFrame) -> str:
    """Resumo calculado dos dados sobre as promessas do pnpm e do Bun (RQ3)."""
    if claims_df.empty:
        return ""
    lines = []
    for manager in ("pnpm", "bun"):
        sub = claims_df[claims_df["manager"] == manager]
        if sub.empty:
            continue
        ok = sub[sub["status"].isin(["Confirma (no IC 95%)", "Supera o anunciado"])]
        if ok.empty:
            lines.append(
                f"- **{_label(manager)}:** o intervalo de confiança de 95% fica abaixo do anunciado "
                f"em todas as {len(sub)} células ({_num(sub['speedup'].min())}× a {_num(sub['speedup'].max())}×)."
            )
        else:
            cells = _join([f"{_cell(r.project, r.scenario)} ({_num(r.speedup)}×)" for r in ok.itertuples()])
            lines.append(
                f"- **{_label(manager)}:** confirma ou supera o valor publicado em **{len(ok)} de "
                f"{len(sub)} células** ({cells}); nas demais fica abaixo do benchmark Linux."
            )
            fragile = ok[ok["median_manager"] < FRAGILE_S]
            if not fragile.empty:
                lines.append(
                    f"  - Veredito **frágil** em {_join([_cell(r.project, r.scenario) for r in fragile.itertuples()])}: "
                    f"a instalação leva menos de {_num(FRAGILE_S, 1)} s, perto da resolução do relógio, "
                    "e o IC vai de "
                    + _join([f"{_num(r.speedup_low)}× a {_num(r.speedup_high)}×" for r in fragile.itertuples()])
                    + "."
                )
    return "\n".join(lines)


def _vs_npm_disk_reading(df: pd.DataFrame, scenario: str = "ci") -> str:
    """Leitura da pegada em disco, nº de arquivos e compatibilidade no cenário `ci`."""
    sub = stats.add_derived(stats.valid_runs(df[df["scenario"] == scenario]))
    if sub.empty:
        return ""
    med = sub.groupby(["project", "manager"])[["disk_mb", "cache_mb", "footprint_mb", "n_files"]].median()
    lines = []
    if "next-app" in med.index.get_level_values("project"):
        nx = med.loc["next-app"]
        if {"pnpm", "npm", "yarn-classic"} <= set(nx.index):
            lines.append(
                f"- **Pegada total no `Next.js` (`disk_mb + cache_mb`):** "
                f"`pnpm` gasta **{_num(nx.loc['pnpm', 'footprint_mb'], 0)} MB** (o store é ligado ao "
                "projeto por hard links, então quase todo o espaço já aparece no projeto e o cache "
                f"acrescenta só {_num(nx.loc['pnpm', 'cache_mb'], 0)} MB) contra "
                f"{_num(nx.loc['npm', 'footprint_mb'], 0)} MB do `npm` e "
                f"{_num(nx.loc['yarn-classic', 'footprint_mb'], 0)} MB do `Yarn Classic` "
                "(que baixa binários nativos de todas as plataformas)."
            )
        if "yarn-berry-pnp" in nx.index:
            lines.append(
                f"- **Nº de arquivos no projeto (`Next.js`):** o `Yarn Berry (PnP)` cria só "
                f"**{_num(nx.loc['yarn-berry-pnp', 'n_files'], 0)} arquivos** no projeto, contra mais de "
                f"**10.300 arquivos** em qualquer gerenciador com `node_modules`."
            )
    ok = (df["exit_code"] == 0) & df["build_ok"].astype(bool)
    rate_all = ok.mean()
    lines.append(
        f"- **Compatibilidade (`build_ok`):** taxa global de **{_num(100 * rate_all)}%** "
        f"({int(ok.sum())} de {len(df)} instalações passaram no `build` após instalar)."
    )
    return "\n".join(lines)


def render_tab_vs_npm(df: pd.DataFrame) -> None:
    """Aba 1: Todos × npm — testes contra controle, promessas (RQ3), disco e arquivos (T18, #115)."""
    st.subheader("Todos × npm: desempenho, promessas dos fabricantes e disco")
    st.markdown(
        "Compara cada gerenciador contra o controle **`npm`** (`11.19.1`) nas 3 máquinas "
        "(`Wilcoxon pareado` por máquina × repetição + correção de `Holm`, Cliff's δ e "
        "speedup com IC 95% por bootstrap)."
    )

    vs_ctrl_time = stats.compare_to_control(df, metric="wall_s")
    agreement = stats.machine_agreement(df, list(MANAGERS), metric="wall_s")

    # ---------------------------------------------------------------- 1. Tempo e Speedup
    st.markdown("#### 1. Tempo de instalação e speedup em relação ao npm (RQ1)")
    if not vs_ctrl_time.empty:
        st.plotly_chart(figures.fig_speedup_vs_control(vs_ctrl_time, log_y=True), width="stretch")
        st.caption(
            "Speedup = mediana do npm / mediana do tratamento (> 1× = mais rápido que o npm). "
            "Barras: IC 95% por bootstrap pareado. Marcador cheio = diferença significativa depois "
            "do Holm; vazado = não significativa. Eixo Y em escala logarítmica."
        )
        st.markdown(_vs_npm_time_reading(df, vs_ctrl_time, agreement))

    metric = st.selectbox(
        "Explorar medianas absolutas por métrica",
        options=["wall_s", "n_files", "cpu_s", "peak_rss_mb"],
        format_func=lambda m: figures.METRIC_LABELS.get(m, m),
        key="tab1_metric",
    )
    if metric in ("cpu_s", "peak_rss_mb"):
        st.caption(
            "Ressalva (ameaça Co1): `cpu_s` e `peak_rss_mb` são amostrados a cada 50 ms e "
            "subestimados no Windows (sobretudo no Bun); use-os apenas como referência secundária."
        )
    desc = stats.describe(df, metric=metric)
    st.plotly_chart(figures.fig_metric_by_scenario(desc, metric=metric), width="stretch")
    st.caption("Disco e arquivos por gerenciador estão na seção 3, com projeto e cache separados.")

    st.markdown("##### Distribuição das medições de uma célula")
    c_proj, c_scen = st.columns(2)
    dist_project = c_proj.selectbox("Projeto", list(PROJECTS), format_func=lambda p: PROJECTS[p]["label"],
                                    key="tab1_dist_project")
    dist_scenario = c_scen.selectbox("Cenário", list(SCENARIOS),
                                     format_func=lambda s: SCENARIOS[s]["label"], key="tab1_dist_scenario")
    st.plotly_chart(figures.fig_distribution(df, dist_project, dist_scenario), width="stretch")
    st.caption(
        "Cada ponto é uma instalação. Os picos ficam no dataset e não são removidos (C2); passe o "
        "mouse para ver de que máquina vieram. Ex.: API Express · A frio mostra os picos do npm na "
        "máquina `luisa`."
    )

    # ---------------------------------------------------------------- 2. Promessas (RQ3)
    st.markdown("#### 2. Promessas dos fabricantes × medido no Windows 11 (RQ3)")
    claims_df = stats.compare_claims(vs_ctrl_time)
    if not claims_df.empty:
        st.plotly_chart(figures.fig_claims_vs_measured(claims_df), width="stretch")
        st.markdown(_claims_reading(claims_df))

        claims_view = pd.DataFrame({
            "Gerenciador": claims_df["manager"].map(_label),
            "Projeto": claims_df["project"].map(lambda p: PROJECTS[p]["label"]),
            "Cenário": claims_df["scenario"].map(lambda s: SCENARIOS[s]["label"]),
            "Anunciado": claims_df["claimed_label"],
            "Speedup medido": claims_df["speedup"].map(lambda v: f"{_num(v, 2)}×"),
            "IC 95% (bootstrap)": [
                f"[{_num(lo, 2)}×; {_num(hi, 2)}×]"
                for lo, hi in zip(claims_df["speedup_low"], claims_df["speedup_high"], strict=True)
            ],
            "Veredito": claims_df["status"],
            "Observação": [f"frágil: mediana < {_num(FRAGILE_S, 1)} s" if m < FRAGILE_S else ""
                           for m in claims_df["median_manager"]],
            "Fonte": claims_df["source"],
        })
        with st.expander("Ver tabela completa: prometido × medido"):
            st.dataframe(claims_view, width="stretch", hide_index=True)

        st.info(
            "**Quatro ressalvas declaradas antes de julgar as promessas (`docs/proposta.md` §6.3):** "
            "(1) Os benchmarks do `pnpm` e do `Bun` rodam em **Linux x64**, enquanto medimos no **Windows 11** "
            "(onde criar milhares de arquivos no NTFS + Defender custa mais caro); "
            "(2) eles comparam contra o **npm 12**, e usamos o **npm 11.19.1** (Node 24 LTS); "
            "(3) os projetos-carga são diferentes; e "
            "(4) na página do Bun, há inconsistência entre gráfico (`0,21 s`) e tabela (`210 s`)."
        )

    # ---------------------------------------------------------------- 3. Disco e arquivos
    st.markdown("#### 3. Disco, número de arquivos e compatibilidade (cenário CI)")
    st.plotly_chart(
        figures.fig_footprint(df, scenario="ci", title="Pegada total em disco: projeto + cache (mediana, cenário CI)"),
        width="stretch",
    )
    st.markdown(_vs_npm_disk_reading(df, scenario="ci"))

    ci_valid = stats.add_derived(stats.valid_runs(df[df["scenario"] == "ci"]))
    if not ci_valid.empty:
        ok_series = (df["exit_code"] == 0) & df["build_ok"].astype(bool)
        compat = ok_series.groupby([df["project"], df["manager"]], observed=True).mean().rename("valid_rate")
        summary_ci = (
            ci_valid.groupby(["project", "manager"], observed=True)[
                ["wall_s", "disk_mb", "cache_mb", "footprint_mb", "n_files"]
            ]
            .median()
            .join(compat)
            .reset_index()
        )
        ci_table = pd.DataFrame({
            "Projeto": summary_ci["project"].map(lambda p: PROJECTS[p]["label"]),
            "Gerenciador": summary_ci["manager"].map(_label),
            "Tempo CI (s)": summary_ci["wall_s"].round(2),
            "Projeto (MB)": summary_ci["disk_mb"].round(1),
            "Cache (MB)": summary_ci["cache_mb"].round(1),
            "Total em disco (MB)": summary_ci["footprint_mb"].round(1),
            "Arquivos no projeto": summary_ci["n_files"].round(0).astype(int),
            "Build válido": summary_ci["valid_rate"].map(lambda v: f"{_num(100 * v, 0)}%"),
        })
        st.dataframe(ci_table, width="stretch", hide_index=True)

    # ---------------------------------------------------------------- 4. Testes estatísticos
    st.markdown("#### 4. Testes: Wilcoxon pareado + correção de Holm e Cliff's δ (tempo)")
    if not vs_ctrl_time.empty:
        test_view = pd.DataFrame({
            "Projeto": vs_ctrl_time["project"].map(lambda p: PROJECTS[p]["label"]),
            "Cenário": vs_ctrl_time["scenario"].map(lambda s: SCENARIOS[s]["label"]),
            "Gerenciador": vs_ctrl_time["manager"].map(_label),
            "Pares": vs_ctrl_time["n_pairs"],
            "Mediana npm (s)": vs_ctrl_time["median_control"].round(2),
            "Mediana (s)": vs_ctrl_time["median_manager"].round(2),
            "Speedup": vs_ctrl_time["speedup"].map(lambda v: f"{_num(v, 2)}×"),
            "IC 95%": [
                f"[{_num(lo, 2)}×; {_num(hi, 2)}×]"
                for lo, hi in zip(vs_ctrl_time["speedup_low"], vs_ctrl_time["speedup_high"], strict=True)
            ],
            "Cliff's δ": vs_ctrl_time["cliffs_delta"].round(2),
            "Magnitude": vs_ctrl_time["magnitude"],
            "p (Holm)": vs_ctrl_time["p_holm"].map(_pval),
            "Rejeita H₀": vs_ctrl_time["reject"].map({True: "sim", False: "não"}),
        })
        st.dataframe(test_view, width="stretch", hide_index=True)

        by_machine = stats.compare_to_control(
            df, metric="wall_s", group=("machine", "project", "scenario")
        )
        with st.expander("Ver análise por máquina (ameaça C1 — blocos individuais)"):
            st.caption(
                "Como as 10 repetições na mesma máquina não são totalmente independentes (C1), "
                "mostramos também o speedup e o Wilcoxon pareado separadamente por máquina."
            )
            if not by_machine.empty:
                m_view = pd.DataFrame({
                    "Máquina": by_machine["machine"],
                    "Projeto": by_machine["project"].map(lambda p: PROJECTS[p]["label"]),
                    "Cenário": by_machine["scenario"].map(lambda s: SCENARIOS[s]["label"]),
                    "Gerenciador": by_machine["manager"].map(_label),
                    "Mediana npm (s)": by_machine["median_control"].round(2),
                    "Mediana (s)": by_machine["median_manager"].round(2),
                    "Speedup": by_machine["speedup"].map(lambda v: f"{_num(v, 2)}×"),
                    "p (Holm)": by_machine["p_holm"].map(_pval),
                    "Rejeita H₀": by_machine["reject"].map({True: "sim", False: "não"}),
                })
                st.dataframe(m_view, width="stretch", hide_index=True)


def _num(x: float, decimals: int = 1) -> str:
    """Número no formato brasileiro (1.234,5)."""
    return f"{x:,.{decimals}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _pval(p: float) -> str:
    return "< 0,001" if p < 0.001 else _num(p, 3)


def _range(low: float, high: float, decimals: int = 2) -> str:
    """"de 0,46 a 0,96 s", ou "cerca de 0,23 s" quando os extremos coincidem no arredondamento."""
    a, b = _num(low, decimals), _num(high, decimals)
    return f"cerca de {a} s" if a == b else f"de {a} a {b} s"


def _xrange(low: float, high: float, decimals: int = 1) -> str:
    """"1,2×–3,4×", ou "cerca de 0,4×" quando os extremos coincidem no arredondamento (#125)."""
    a, b = _num(low, decimals), _num(high, decimals)
    return f"cerca de {a}×" if a == b else f"{a}×–{b}×"


def _label(manager: str) -> str:
    return MANAGERS[manager]["label"]


def _cell(project: str, scenario: str) -> str:
    return f"{PROJECTS[project]['label']} · {SCENARIOS[scenario]['label']}"


def _join(items: list[str]) -> str:
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " e " + items[-1]


def _yarn_time_reading(yarn_df: pd.DataFrame, best: pd.DataFrame) -> str:
    """Leitura do tempo calculada dos dados: quem vence onde e se as máquinas concordam."""
    lines = []
    for manager in YARN_VARIANTS:
        wins = best[best["manager"] == manager]
        if wins.empty:
            lines.append(f"- **{_label(manager)}** não é o mais rápido em nenhuma célula.")
            continue
        cells = _join([_cell(r.project, r.scenario) for r in wins.itertuples()])
        lines.append(f"- **{_label(manager)}** é o mais rápido em {len(wins)} de {len(best)} "
                     f"células: {cells}.")

    med = (stats.valid_runs(yarn_df).groupby(["project", "scenario", "manager"])["wall_s"]
           .median().unstack())
    reinstall = med.xs("reinstall", level="scenario") if "reinstall" in med.index.get_level_values(
        "scenario") else pd.DataFrame()
    if not reinstall.empty and stats.YARN_BASE in reinstall:
        berry = reinstall.drop(columns=stats.YARN_BASE)
        lines.append(
            f"- No **reinstalar**, com tudo já instalado, o Classic leva "
            f"{_range(reinstall[stats.YARN_BASE].min(), reinstall[stats.YARN_BASE].max())}"
            f" e o Berry, {_range(berry.min().min(), berry.max().max())}: o Classic "
            "confere o arquivo de integridade e sai, e o Berry passa de novo pelas etapas de "
            "resolução, busca e link, mesmo sem baixar nada. A diferença absoluta fica abaixo de "
            "1 s, então é significativa, mas pouco relevante (C7 em `ameacas.md`)."
        )

    if {"yarn-berry-nm", "yarn-berry-pnp"} <= set(med.columns):
        ratio = (med["yarn-berry-nm"] / med["yarn-berry-pnp"]).dropna()
        if not ratio.empty:
            project, scenario = ratio.idxmax()
            files = (stats.valid_runs(yarn_df).query(
                "project == @project and scenario == @scenario and manager == 'yarn-berry-nm'")
                ["n_files"].median())
            lines.append(
                f"- A maior diferença entre os dois modos do Berry está em **{_cell(project, scenario)}**:"
                f" {_num(med.loc[(project, scenario), 'yarn-berry-nm'])} s com `node_modules` contra "
                f"{_num(med.loc[(project, scenario), 'yarn-berry-pnp'])} s com PnP "
                f"({_num(ratio.max())}×). Com o cache cheio, o modo `node_modules` ainda precisa "
                f"extrair cerca de {_num(files, 0)} arquivos dos zips do cache para o projeto; o PnP "
                "só escreve o mapa e lê os pacotes direto dos zips."
            )

    if not best.empty and best["n_machines"].notna().all():
        n_machines = int(best["n_machines"].max())
        same = best[best["n_agree"] == best["n_machines"]]
        text = (f"- O mais rápido é o mesmo nas {n_machines} máquinas em **{len(same)} de "
                f"{len(best)} células**")
        diff = best[best["n_agree"] < best["n_machines"]]
        if not diff.empty:
            text += (". Nas outras, a ordem muda em pelo menos uma máquina: "
                     + _join([_cell(r.project, r.scenario) for r in diff.itertuples()]))
        lines.append(text + ".")
    return "\n".join(lines)


def _yarn_disk_reading(yarn_df: pd.DataFrame, scenario: str = "ci") -> str:
    """Leitura de disco, arquivos e memória (cenário `ci`, em que a pegada se estabiliza)."""
    sub = stats.add_derived(stats.valid_runs(yarn_df[yarn_df["scenario"] == scenario]))
    med = sub.groupby(["project", "manager"])[
        ["n_files", "disk_mb", "cache_mb", "footprint_mb", "peak_rss_mb"]].median()
    if med.empty:
        return ""
    lines = []
    files = med["n_files"].unstack()
    if {"yarn-berry-pnp", "yarn-berry-nm"} <= set(files.columns):
        lines.append(
            f"- **O PnP quase não cria arquivos no projeto:** de {_num(files['yarn-berry-pnp'].min(), 0)}"
            f" a {_num(files['yarn-berry-pnp'].max(), 0)}, contra "
            f"{_num(files.drop(columns='yarn-berry-pnp').min().min(), 0)} a "
            f"{_num(files.drop(columns='yarn-berry-pnp').max().max(), 0)} das variantes com "
            "`node_modules`. O que sobra no projeto são o `.pnp.cjs`, o carregador e os pacotes que "
            "precisam ficar descompactados (binários nativos, por exemplo)."
        )
    disk = med["disk_mb"].unstack()
    cache = med["cache_mb"].unstack()
    if {"yarn-berry-pnp", "yarn-berry-nm"} <= set(disk.columns):
        cut = (1 - disk["yarn-berry-pnp"] / disk["yarn-berry-nm"]).dropna()
        lines.append(
            f"- **No projeto, o PnP ocupa de {_num(100 * cut.min(), 0)} % a {_num(100 * cut.max(), 0)} % "
            "menos disco** que o Berry com `node_modules`. O cache dos dois modos do Berry é o mesmo "
            "(um zip por pacote), então a economia é toda no projeto."
        )
    if stats.YARN_BASE in cache and "yarn-berry-nm" in cache:
        project = (cache[stats.YARN_BASE] / cache["yarn-berry-nm"]).idxmax()
        lines.append(
            f"- **O cache do Classic é o maior:** {_num(cache.loc[project, stats.YARN_BASE], 0)} MB "
            f"no {PROJECTS[project]['label']}, contra {_num(cache.loc[project, 'yarn-berry-nm'], 0)} MB "
            "do Berry. O Classic baixa para o cache os pacotes opcionais de **todas** as plataformas "
            "(binários nativos para Linux, macOS, AIX etc.) e instala no projeto só o da plataforma "
            "atual; o Berry baixa só o que a plataforma usa. No React + Vite, os 20 binários nativos "
            "do TypeScript 7 somam cerca de 716 MB do cache do Classic (reproduzido fora da coleta). "
            "Por isso a pegada total do Classic é a maior quando há dependências com binários nativos."
        )
    ram = med["peak_rss_mb"].unstack()
    if stats.YARN_BASE in ram and len(ram.columns) == len(YARN_VARIANTS):
        project = ram.max(axis=1).idxmax()
        lines.append(
            f"- Memória (métrica secundária, Co1): no {PROJECTS[project]['label']}, o Berry chega a "
            f"{_num(ram.loc[project].drop(stats.YARN_BASE).max(), 0)} MB de pico, contra "
            f"{_num(ram.loc[project, stats.YARN_BASE], 0)} MB do Classic. A amostragem subestima o "
            "pico, então o valor do Berry é um piso."
        )
    return "\n".join(lines)


def _yarn_compat_reading(yarn_df: pd.DataFrame) -> str:
    ok = (yarn_df["exit_code"] == 0) & yarn_df["build_ok"].astype(bool)
    rate = ok.groupby(yarn_df["manager"]).agg(["sum", "size"])
    parts = [f"{_label(m)}: {int(rate.loc[m, 'sum'])} de {int(rate.loc[m, 'size'])}"
             for m in YARN_VARIANTS if m in rate.index]
    head = ("Todas as instalações das três variantes terminaram sem erro e o build passou"
            if bool(ok.all()) else "Instalações que terminaram sem erro e com build válido")
    return (f"{head} ({'; '.join(parts)}). O PnP só compila os três projetos com o build ajustado "
            "(`vite build` sem `tsc -b` e `next build --webpack`), aplicado aos 6 tratamentos para "
            "manter a comparação justa. O sucesso do PnP vale **nessa configuração** (Co7 em "
            "`ameacas.md`); um projeto com ferramentas que leem o `node_modules` direto pode "
            "exigir mais ajustes.")


def render_tab_yarn(df: pd.DataFrame) -> None:
    """Aba 2: Yarn × Yarn (Classic 1.22 × Berry 4 node-modules × Berry 4 PnP), T14 (#111)."""
    st.subheader("Yarn × Yarn: a evolução do mesmo software e o trade-off do PnP")
    st.markdown(
        "Três modos do mesmo gerenciador: o **Yarn Classic 1.22**, a linha antiga, o **Yarn Berry 4 "
        "com `node_modules`** e o **Yarn Berry 4 com Plug'n'Play (PnP)**, que troca o "
        "`node_modules` por um mapa (`.pnp.cjs`) e lê os pacotes direto dos zips do cache. O "
        "Classic é a referência: a pergunta é o que mudou da versão antiga para a nova (RQ2)."
    )
    yarn_df = df[df["manager"].isin(YARN_VARIANTS)]
    if yarn_df.empty:
        st.info("Não há instalações do Yarn nos dados carregados.")
        return

    st.markdown("#### Tempo de instalação: depende do projeto e do cenário")
    vs_classic = stats.yarn_vs_classic(yarn_df)
    st.plotly_chart(figures.fig_speedup_vs_control(vs_classic, control=stats.YARN_BASE, log_y=True),
                    width="stretch")
    st.caption(
        "Speedup = mediana do Classic / mediana da variante, nos pares de mesma máquina e "
        "repetição. Acima de 1×, o Berry é mais rápido que o Classic. Barras: IC 95% por bootstrap "
        "pareado. Eixo em escala log, para 2× e 0,5× ficarem à mesma distância do 1×."
    )
    st.markdown(_yarn_time_reading(yarn_df, stats.machine_agreement(yarn_df, YARN_VARIANTS)))
    metric = st.selectbox(
        "Valores absolutos por métrica",
        options=["wall_s", "cpu_s", "peak_rss_mb"],
        format_func=lambda m: figures.METRIC_LABELS.get(m, m),
        key="tab2_metric",
    )
    if metric in ("cpu_s", "peak_rss_mb"):
        st.caption(
            "Ressalva (ameaça Co1): `cpu_s` e `peak_rss_mb` são amostrados a cada 50 ms e "
            "subestimados no Windows; use-os apenas como referência secundária."
        )
    st.plotly_chart(figures.fig_yarn_comparison(yarn_df, metric=metric), width="stretch")

    st.markdown("#### Disco e arquivos: o que o PnP economiza")
    st.plotly_chart(figures.fig_yarn_footprint(yarn_df), width="stretch")
    st.markdown(_yarn_disk_reading(yarn_df))
    ci = stats.add_derived(stats.valid_runs(yarn_df[yarn_df["scenario"] == "ci"]))
    if not ci.empty:
        table = (ci.groupby(["project", "manager"])[["n_files", "disk_mb", "cache_mb", "footprint_mb"]]
                 .median().reset_index())
        table["project"] = table["project"].map(lambda p: PROJECTS[p]["label"])
        table["manager"] = table["manager"].map(_label)
        st.dataframe(
            table.rename(columns={"project": "Projeto", "manager": "Variante",
                                  "n_files": "Arquivos no projeto", "disk_mb": "Projeto (MB)",
                                  "cache_mb": "Cache (MB)", "footprint_mb": "Total (MB)"}).round(1),
            width="stretch", hide_index=True,
        )
        st.caption("Medianas depois do cenário CI (lockfile presente, cache vazio antes da instalação).")

    st.markdown("#### Compatibilidade")
    st.markdown(_yarn_compat_reading(yarn_df))

    st.markdown("#### Testes: Friedman + post-hoc de Wilcoxon com Holm (tempo)")
    omnibus, posthoc = stats.yarn_friedman(yarn_df, metric="wall_s")
    if not omnibus.empty:
        rejected = int(omnibus["reject"].sum())
        st.markdown(
            f"O Friedman rejeita a igualdade das três variantes em **{rejected} de {len(omnibus)}** "
            f"combinações de projeto e cenário (α = {_num(ALPHA, 2)})."
        )
        view = pd.DataFrame({
            "Projeto": omnibus["project"].map(lambda p: PROJECTS[p]["label"]),
            "Cenário": omnibus["scenario"].map(lambda s: SCENARIOS[s]["label"]),
            "Blocos": omnibus["n_blocks"],
            **{f"Mediana {_label(v)} (s)": omnibus[f"median_{v}"].round(2) for v in YARN_VARIANTS},
            "χ²": omnibus["statistic"].round(1),
            "p": omnibus["p"].map(_pval),
            "Rejeita H₀": omnibus["reject"].map({True: "sim", False: "não"}),
        })
        st.dataframe(view, width="stretch", hide_index=True)
    if not posthoc.empty:
        not_sig = posthoc[~posthoc["reject"]]
        if not not_sig.empty:
            st.markdown(
                "No post-hoc, os pares **sem diferença significativa** depois do Holm são: "
                + _join([f"{_label(r.a)} × {_label(r.b)} em {_cell(r.project, r.scenario)}"
                         for r in not_sig.itertuples()]) + "."
            )
        faster_a = posthoc["median_a"] <= posthoc["median_b"]
        pairs = pd.DataFrame({
            "Projeto": posthoc["project"].map(lambda p: PROJECTS[p]["label"]),
            "Cenário": posthoc["scenario"].map(lambda s: SCENARIOS[s]["label"]),
            "Par": [f"{_label(a)} × {_label(b)}" for a, b in zip(posthoc["a"], posthoc["b"], strict=True)],
            "Mais rápido": [_label(a if f else b)
                            for a, b, f in zip(posthoc["a"], posthoc["b"], faster_a, strict=True)],
            "Razão das medianas": (posthoc[["median_a", "median_b"]].max(axis=1)
                                   / posthoc[["median_a", "median_b"]].min(axis=1)).round(2),
            "Cliff's δ": posthoc["cliffs_delta"].abs().round(2),
            "Magnitude": posthoc["magnitude"],
            "p (Holm)": posthoc["p_holm"].map(_pval),
            "Significativo": posthoc["reject"].map({True: "sim", False: "não"}),
        })
        with st.expander("Ver as comparações post-hoc"):
            st.dataframe(pairs, width="stretch", hide_index=True)
    st.caption(
        "Os blocos (máquina × repetição) são tratados como independentes: leia os p-valores como "
        "comparação **nestas 3 máquinas** (C1 em `ameacas.md`). O apoio mais forte para "
        "generalizar é a concordância entre as máquinas, mostrada acima."
    )


@st.cache_data
def get_downloads() -> tuple[pd.DataFrame, pd.DataFrame, str]:
    """Séries de downloads da T15: diária, semanal e a data da coleta."""
    return adoption.load_daily(), adoption.load_weekly(), adoption.fetched_at()


def render_tab_adoption(df: pd.DataFrame) -> None:
    """Aba 3: Adoção (API de downloads do npm) × Desempenho (T16, #113).

    A ordem é proposital: primeiro as séries, depois o cruzamento, e o texto das limitações
    **antes** do gráfico que mais convida à leitura causal.
    """
    st.subheader("Adoção × Desempenho")
    st.markdown(
        "*O mercado escolhe o mais rápido?* Este é o **2º caminho** do estudo: dados de operação "
        "do registry público, lidos ao lado do desempenho que medimos nas 3 máquinas."
    )

    if not adoption.available():
        st.info(
            "**Sem séries coletadas.** Rode `uv run lab05 downloads` para gerar "
            "`data/npm_downloads/*.csv` (T15, `#112`)."
        )
        return

    daily, weekly, quando = get_downloads()
    if daily.empty or weekly.empty:
        st.warning("Os CSVs de downloads existem, mas estão vazios. Refaça a coleta da T15.")
        return

    table = adoption.adoption_table(daily)
    inicio, fim = daily["day"].min(), daily["day"].max()
    st.caption(
        f"Série de {inicio:%d/%m/%Y} a {fim:%d/%m/%Y} · {len(daily):,} dias-pacote · "
        f"coletada em {quando[:10] if quando else '—'} · "
        "só a era de cada ferramenta ([por quê](https://github.com/luisajardim/"
        "Lab-Experimentacao-e-Medicao-/blob/main/Enunciado%205/docs/fonte_downloads.md))"
        .replace(",", ".")
    )

    st.error(
        "**Leia antes dos gráficos: download não é uso.** O npm **já vem instalado com o "
        "Node.js**, então quase ninguém o baixa do registry — ele aparece aqui com "
        f"{table.loc[table['package'] == 'npm', 'share_window'].iloc[0]:.1%} dos downloads da "
        "semana, o inverso do uso declarado no Stack Overflow Survey. "
        "**Não compare o nível do npm com o dos outros.** O que estes gráficos sustentam é a "
        "**tendência de cada série** e a comparação **entre os não-npm**, que dependem do "
        "registry para se instalar."
    )

    # ---------------------------------------------------------------- 1. séries temporais
    st.markdown("#### 1. Séries históricas de downloads")
    serie_abs, serie_share = st.tabs(["Valores absolutos", "Participação (%)"])
    with serie_abs:
        st.plotly_chart(figures.fig_adoption_series(weekly), width="stretch")
    with serie_share:
        st.plotly_chart(figures.fig_adoption_share(weekly), width="stretch")

    # ---------------------------------------------------------------- 2. último ano
    st.markdown("#### 2. Crescimento no último ano")
    col_graf, col_tab = st.columns([3, 2])
    with col_graf:
        st.plotly_chart(figures.fig_adoption_growth(table), width="stretch")
    with col_tab:
        view = table.rename(columns={
            "label": "Pacote",
            "downloads_window": "7 dias",
            "share_window": "Fatia",
            "downloads_year": "365 dias",
            "downloads_prev_year": "365 anteriores",
            "growth_pct": "Crescimento",
        })[["Pacote", "7 dias", "Fatia", "365 dias", "365 anteriores", "Crescimento"]]
        st.dataframe(
            view.style.format({
                "7 dias": "{:,.0f}",
                "Fatia": "{:.1%}",
                "365 dias": "{:,.0f}",
                "365 anteriores": "{:,.0f}",
                "Crescimento": "{:+.0f}%",
            }),
            width="stretch",
            hide_index=True,
        )

    # ---------------------------------------------------------------- 3. limitações
    st.markdown("#### 3. O que esta comparação pode e não pode dizer")
    st.markdown(
        "São **5 gerenciadores**, ou seja 5 pontos: a análise é **descritiva**, sem teste de "
        "correlação. Com n = 5 e dados observacionais, qualquer coeficiente seria ruído com "
        "aparência de resultado, e não há tratamento atribuído que permita falar de causa.\n\n"
        "**Limites de cada eixo:**\n"
        "- **Adoção (eixo X).** Cada ferramenta tem canais que não passam pelo registry: o npm vem "
        "com o Node, o pnpm tem Corepack e script próprio, o Bun recomenda o próprio instalador e "
        "o Berry é versionado dentro do projeto — é o que os nossos lockfiles fazem. O viés "
        "**não é igual entre os tratamentos**, então a ordem dos downloads não é a ordem da "
        "adoção. Um download também não é uma pessoa: CI, espelhos, bots e rebuilds de imagem "
        "Docker contam igual.\n"
        "- **O pacote `yarn` mistura as duas linhas.** O `yarn` 1.22 é o Classic e também o atalho "
        "que inicia um projeto Berry, então `yarn` → Yarn Classic é aproximado. O "
        "`@yarnpkg/cli` serve aos **dois** linkers do Berry: esses pontos compartilham o mesmo x "
        "(marcados com losango).\n"
        "- **Desempenho (eixo Y).** É a média geométrica dos speedups das células (projeto × "
        "cenário) — média geométrica porque speedup é razão. As barras são a **amplitude entre as "
        "células**, não intervalo de confiança: o IC por bootstrap está na aba *Todos × npm*, "
        "onde ele é calculado por célula.\n\n"
        "Ameaças registradas como **Co5** e **Co12** em `docs/ameacas.md`."
    )

    # ---------------------------------------------------------------- 4. cruzamento
    st.markdown("#### 4. Adoção × speedup medido")
    points = adoption.adoption_vs_performance(df, daily)
    if points.empty:
        st.info("Sem desempenho pareado suficiente para cruzar com a adoção.")
        return
    st.plotly_chart(figures.fig_adoption_vs_speedup(points), width="stretch")

    mais_rapido = points.loc[points["speedup_geo"].idxmax()]
    mais_baixado = points.loc[points["downloads_year"].idxmax()]
    if mais_rapido["manager"] == mais_baixado["manager"]:
        leitura = (
            f"Entre os não-npm, **{mais_rapido['label']}** é ao mesmo tempo o mais rápido "
            f"({mais_rapido['speedup_geo']:.2f}×) e o mais baixado. Os dois sinais apontam para o "
            "mesmo lado — o que é consistente com a adoção acompanhar o desempenho, mas com 5 "
            "pontos observacionais **não demonstra** que um causa o outro."
        )
    else:
        leitura = (
            f"Entre os não-npm, o mais rápido é **{mais_rapido['label']}** "
            f"({mais_rapido['speedup_geo']:.2f}×), mas o mais baixado é "
            f"**{mais_baixado['label']}**. Os dois sinais **não coincidem**: pelo menos nesta "
            "amostra, a adoção medida por downloads não segue o desempenho."
        )
    st.markdown(leitura)
    st.caption(
        "Análise completa contra as promessas dos fabricantes na T18 (`#115`); tradução em horas "
        "e custo de CI na T20 (`#117`)."
    )


def render_tab_impact(df: pd.DataFrame) -> None:
    """Aba 4: Impacto prático — horas e custo em CI + disco na máquina do dev (T20, #117)."""
    st.subheader("Impacto Prático: CI (Lead Time e Custo) e Disco do Desenvolvedor")
    st.markdown(
        "Traduz as medianas medidas para dois cenários concretos: execução recorrente em "
        "**GitHub Actions** (conexão direta com o *lead time* de CI do Lab03) e acúmulo de "
        "espaço em disco na máquina de desenvolvimento."
    )

    col_p, col_s, col_r, col_d, col_n = st.columns([1.2, 1.2, 1.8, 1.0, 1.0])
    with col_p:
        project = st.selectbox(
            "Projeto de referência",
            options=list(PROJECTS),
            index=list(PROJECTS).index(impact.DEFAULT_PROJECT),
            format_func=lambda p: PROJECTS[p]["label"],
            key="impact_project",
        )
    with col_s:
        scenario = st.selectbox(
            "Cenário no CI",
            options=["ci", "warm-cache", "cold"],
            index=0,
            format_func=lambda s: SCENARIOS[s]["label"],
            key="impact_scenario",
        )
    with col_r:
        runner_key = st.selectbox(
            "Runner (preço/min GitHub Actions)",
            options=list(impact.RUNNER_RATES_USD_PER_MIN),
            format_func=lambda k: impact.RUNNER_RATES_USD_PER_MIN[k][0],
            key="impact_runner",
        )
        _, rate_usd = impact.RUNNER_RATES_USD_PER_MIN[runner_key]
    with col_d:
        runs_day = st.number_input(
            "Builds / dia útil",
            min_value=1,
            max_value=500,
            value=impact.DEFAULT_RUNS_PER_DAY,
            step=5,
            key="impact_runs_day",
        )
    with col_n:
        n_projects = st.number_input(
            "Projetos no disco (dev)",
            min_value=1,
            max_value=50,
            value=impact.DEFAULT_DEV_PROJECTS,
            step=1,
            key="impact_n_projects",
        )

    ci_df = impact.ci_impact_table(
        df,
        project=project,
        scenario=scenario,
        runs_per_day=int(runs_day),
        days_per_month=impact.DEFAULT_WORKDAYS_PER_MONTH,
        rate_per_min_usd=rate_usd,
    )
    sharing = st.radio(
        "Projetos no disco do dev",
        options=list(impact.DISK_SHARING),
        format_func=lambda k: impact.DISK_SHARING[k],
        horizontal=True,
        key="impact_sharing",
        help="Os dois extremos. Na prática, projetos da mesma máquina dividem parte das versões.",
    )
    disk_df = impact.disk_impact_table(
        df,
        project=project,
        scenario="ci",
        n_projects=int(n_projects),
        sharing=sharing,
    )

    if not ci_df.empty:
        best_ci = ci_df.iloc[0]
        pnpm_row = ci_df[ci_df["manager"] == "pnpm"].iloc[0]
        npm_row = ci_df[ci_df["manager"] == CONTROL].iloc[0]
        k1, k2, k3, k4 = st.columns(4)
        k1.metric(
            f"Mais rápido ({best_ci['label']})",
            f"{_num(best_ci['hours_month'], 2)} h/mês",
            delta=f"{_num(-best_ci['saved_hours_month'], 2)} h vs. npm",
            delta_color="inverse",
        )
        k2.metric(
            "pnpm × npm (horas/mês)",
            f"{_num(pnpm_row['hours_month'], 2)} h",
            delta=f"-{_num(pnpm_row['saved_hours_month'], 2)} h/mês",
            delta_color="inverse",
        )
        k3.metric(
            f"Economia direta ({best_ci['label']})",
            f"US$ {_num(best_ci['saved_usd_month'], 2)}/mês",
            delta=f"npm gasta US$ {_num(npm_row['cost_usd_month'], 2)}",
            delta_color="off",
        )
        if not disk_df.empty:
            pnpm_d = disk_df[disk_df["manager"] == "pnpm"].iloc[0]
            classic_d = disk_df[disk_df["manager"] == "yarn-classic"].iloc[0]
            k4.metric(
                f"Disco ({int(n_projects)} projetos): pnpm × Yarn Classic",
                f"{_num(pnpm_d['total_gb'], 2)} GB",
                delta=f"Classic: {_num(classic_d['total_gb'], 2)} GB",
                delta_color="off",
            )

    col_ci, col_disk = st.columns(2)
    with col_ci:
        if not ci_df.empty:
            st.plotly_chart(figures.fig_impact_ci(ci_df), width="stretch")
    with col_disk:
        if not disk_df.empty:
            st.plotly_chart(figures.fig_impact_disk(disk_df, int(n_projects), sharing), width="stretch")

    if not ci_df.empty:
        st.markdown(
            f"#### Estimativa detalhada — {PROJECTS[project]['label']} "
            f"({int(runs_day)} builds/dia × {impact.DEFAULT_WORKDAYS_PER_MONTH} dias = "
            f"{int(runs_day) * impact.DEFAULT_WORKDAYS_PER_MONTH} execuções/mês)"
        )
        view_ci = pd.DataFrame({
            "Gerenciador": ci_df["label"],
            "Mediana (s)": ci_df["median_s"].round(2),
            "Speedup vs. npm": ci_df["speedup_vs_ctrl"].map(lambda v: f"{_num(v, 2)}×"),
            "Horas/mês": ci_df["hours_month"].round(2),
            "Economia vs. npm (h/mês)": ci_df["saved_hours_month"].round(2),
            "Custo/mês (US$)": ci_df["cost_usd_month"].round(2),
            "Economia/mês (US$)": ci_df["saved_usd_month"].round(2),
        })
        st.dataframe(view_ci, width="stretch", hide_index=True)

    if not disk_df.empty:
        with st.expander(f"Ver tabela de disco para {int(n_projects)} projetos ({PROJECTS[project]['label']})"):
            view_d = pd.DataFrame({
                "Gerenciador": disk_df["label"],
                "Projeto (MB)": disk_df["project_mb"].round(1),
                "Cache compartilhado (MB)": disk_df["cache_mb"].round(1),
                f"Total {int(n_projects)} projetos (GB)": disk_df["total_gb"].round(2),
                "Economia vs. npm (GB)": disk_df["saved_gb_vs_ctrl"].round(2),
            })
            st.dataframe(view_d, width="stretch", hide_index=True)
            st.caption(
                "Com as mesmas versões, o cache é um só: o `npm` e o Yarn copiam os pacotes para "
                "cada projeto, e o `pnpm` e o `Bun` não repetem nada, porque o `node_modules` deles "
                "é feito de *hard links* para o store (os mesmos arquivos). Com versões todas "
                "diferentes, projeto e cache se multiplicam pelo nº de projetos em todos. A "
                "realidade fica entre os dois."
            )

    st.caption(
        f"Fonte de preços: [GitHub Actions Billing]({impact.GHA_SOURCE_URL}) "
        f"(acesso em {impact.GHA_ACCESS_DATE})."
    )

    st.markdown("#### O que não dá para afirmar a partir desta estimativa")
    st.warning(
        "1. **Windows 11 local ≠ runner Linux de CI:** Todas as medições foram feitas em máquinas "
        "Windows 11 (NTFS + Defender); em runners Linux (mais comuns e a US\\$ 0,006/min), o custo "
        "por arquivo criado é menor, então a diferença absoluta em segundos muda.\n"
        "2. **Amostra de apenas 3 projetos e 3 máquinas:** `express-api`, `react-vite` e `next-app` "
        "são projetos pequenos/médios sem monorepos; os ganhos em código legado maior podem divergir.\n"
        "3. **Instalação é só parte do pipeline:** Checkout, lint, testes e build continuam iguais. "
        "Além disso, o GitHub Actions **arredonda cada job para cima no minuto inteiro**: em pipelines "
        "curtos, economizar alguns segundos melhora o *lead time* de feedback, mas pode não reduzir "
        "a fatura de minutos.\n"
        "4. **Repositórios públicos e franquia incluída:** Runners padrão são gratuitos em "
        "repositórios públicos, e planos privados têm cota mensal incluída — a economia financeira "
        "direta só aparece acima da franquia."
    )


# Números citados nas falas que não saem do dataset (fonte e data no artigo e no APRESENTACAO.md).
SO_SURVEY_2025 = {"node": 0.487, "npm": 0.568}

REUSE_LABS = (
    ("Lab01", "Coleta automatizada por API com limite de requisições; Kanban no GitHub Projects",
     "Série de downloads da RQ4; sprints e issues"),
    ("Lab02", "Desenho com tratamentos, sorteio e repetição", "6 tratamentos, ordem sorteada a cada repetição"),
    ("Lab03", "DORA: a instalação é uma etapa do lead time", "Aba Impacto (horas de CI por mês)"),
    ("Lab04", "Escolha do teste, simulação de poder, bootstrap e dashboard publicado",
     "Wilcoxon + Holm, 10 repetições por poder, IC do speedup, este app"),
    ("Novo", "Registry local, CPU, memória e disco por inode, promessas dos fabricantes",
     "Abas Todos × npm e Yarn × Yarn"),
)

SEVEN_CATEGORIES = (
    ("Natureza", "Aplicada"),
    ("Objetivos", "Explicativa quanto ao efeito, descritiva quanto ao mecanismo"),
    ("Abordagem", "Quantitativa"),
    ("Procedimentos", "Experimental (caminho 1) e documental (caminho 2)"),
    ("Tempo", "Transversal (caminho 1) e longitudinal (caminho 2)"),
    ("Controle", "Alto no caminho 1, com três desvios registrados; nulo no caminho 2"),
    ("Nível de evidência", "Alto dentro do escopo, no nível da máquina; baixo no caminho 2"),
)


GQM_GOAL = (
    ("Analisar", "os 6 gerenciadores de pacotes do Node: npm, pnpm, Bun, Yarn Classic, Yarn Berry "
                 "node-modules e Yarn Berry PnP"),
    ("Com o propósito de", "caracterizar e comparar"),
    ("Com respeito a", "tempo de instalação, CPU e memória, pegada em disco e validade da instalação"),
    ("Do ponto de vista de", "quem desenvolve e quem mantém pipelines de CI"),
    ("No contexto de", "3 projetos Node reais (API Express, React + Vite, Next.js), 4 cenários de "
                       "instalação, 3 máquinas Windows 11 e registry local isolando a rede"),
)

GQM_QUESTIONS = (
    ("Q1", "Quanto tempo cada gerenciador leva para instalar, em cada cenário?",
     "wall_s (mediana e IQR por célula)", "razão", "RQ1"),
    ("Q2", "Qual o ganho (ou perda) em relação ao npm?",
     "speedup = mediana(npm) / mediana(gerenciador); δ de Cliff", "razão / ordinal", "RQ1, RQ2, RQ3"),
    ("Q3", "Quanto custa em CPU e memória?", "cpu_s, peak_rss_mb", "razão", "RQ1, RQ2"),
    ("Q4", "Quanto ocupa em disco?", "disk_mb + cache_mb (pegada total), n_files", "razão", "RQ1, RQ2"),
    ("Q5", "A instalação funciona de fato?", "build_ok (proporção), exit_code", "nominal", "RQ1, RQ2"),
    ("Q6", "O cenário muda o ranking?", "wall_s por cenário (a frio, CI, cache quente, reinstalação)",
     "razão × nominal", "RQ1"),
    ("Q7", "A adoção acompanha o desempenho?", "downloads semanais (API do npm) × speedup medido",
     "razão", "RQ4"),
)


def _pct(v: float) -> str:
    return f"{v:.1%}".replace(".", ",")


def render_tab_presentation(df: pd.DataFrame) -> None:
    """Aba 0: o estudo em 10 minutos, na ordem das falas do APRESENTACAO.md (#122–#124)."""
    st.subheader("O estudo em 10 minutos")
    st.caption(
        "Um bloco por fala, na ordem da apresentação. Cada número sai dos dados carregados (exceto "
        "o Stack Overflow Survey) e cada bloco diz em que aba estão os detalhes. Roteiro falado: "
        "`APRESENTACAO.md`."
    )
    vs_ctrl = stats.compare_to_control(df, metric="wall_s")
    if vs_ctrl.empty:
        st.info("Sem comparações contra o npm nos dados carregados.")
        return

    # ------------------------------------------------------------ 1. software e coleta
    st.markdown("### 1 · O software e como medimos")
    st.markdown("#### O problema")
    st.markdown(
        "Todo projeto JavaScript começa com `npm install`, repetido a cada troca de *branch* na "
        "máquina de quem desenvolve e em **todo job de CI**: é a primeira etapa do *lead time* de "
        "qualquer entrega. Hoje há pelo menos **seis formas** de fazer isso, e os fabricantes competem "
        "em velocidade: o **pnpm** anuncia de **3× a 120×** o desempenho do npm e o **Bun**, "
        "**\"até 25× mais rápido\"**. Só que esses números são medidos **em Linux**, pelos próprios "
        "interessados, em projetos que não são os seus, e não dizem nada sobre o **Windows**, onde "
        "cada um dos milhares de arquivos criados passa pelo NTFS e pelo antivírus. "
        "**Este estudo mede de forma independente, no Windows 11, quanto tempo e quanto disco cada "
        "gerenciador gasta em projetos reais.**"
    )
    n_machines = df["machine"].nunique()
    n_fail = int(((df["exit_code"] != 0) | ~df["build_ok"].astype(bool)).sum())
    c = st.columns(4)
    c[0].metric("Usam Node.js", _pct(SO_SURVEY_2025["node"]),
                help="Stack Overflow Developer Survey 2025, todos os respondentes.")
    c[1].metric("Usam npm", _pct(SO_SURVEY_2025["npm"]),
                help="Stack Overflow Developer Survey 2025: 2ª ferramenta mais usada, atrás do Docker.")
    c[2].metric("Instalações medidas", f"{len(df):,}".replace(",", "."),
                delta=f"{n_fail} falhas", delta_color="off")
    c[3].metric("Desenho", f"{len(MANAGERS)} × {len(SCENARIOS)} × {len(PROJECTS)} × 10",
                delta=f"em {n_machines} máquinas (blocos)", delta_color="off",
                help="Gerenciadores × cenários × projetos × repetições por máquina.")
    st.markdown(
        "- **Windows 11, ambiente portátil:** Node e os gerenciadores numa pasta só, versões fixadas "
        "e conferidas por hash, nada instalado no sistema.\n"
        "- **Registry local (Verdaccio)** com o mesmo storage nas 3 máquinas: a rede de casa sai da "
        "medição e a árvore instalada é idêntica em todas as células.\n"
        "- **Checagem contra o registry público (#116):** o ranking não muda; no cenário a frio o "
        "Verdaccio era gargalo, então lá os ganhos de quem baixa em paralelo estão subestimados."
    )
    with st.expander("O que veio dos labs anteriores e o que é novo"):
        st.dataframe(pd.DataFrame(REUSE_LABS, columns=["Lab", "O que voltou", "Onde aparece"]),
                     width="stretch", hide_index=True)

    # ------------------------------------------------------------ 2. pergunta e método
    st.markdown("### 2 · Pergunta, método e o que dá para afirmar")
    st.markdown(
        "**Quanto tempo e quanto disco cada gerenciador gasta para instalar projetos Node reais no "
        "Windows?** RQ1: todos × npm · RQ2: Yarn × Yarn · RQ3: promessas × medido · "
        "RQ4: adoção × desempenho. Hipóteses bicaudais sobre a mediana, α = 0,05: Wilcoxon "
        "pareado + Holm, Friedman, δ de Cliff e speedup com IC 95% por bootstrap."
    )
    st.markdown("#### GQM (template de Basili)")
    st.dataframe(pd.DataFrame(GQM_GOAL, columns=["Objetivo", ""]), width="stretch", hide_index=True)
    st.dataframe(
        pd.DataFrame(GQM_QUESTIONS, columns=["Q", "Pergunta", "Métrica", "Escala", "Responde"]),
        width="stretch", hide_index=True,
        column_config={"Q": st.column_config.TextColumn(width="small"),
                       "Pergunta": st.column_config.TextColumn(width="large"),
                       "Métrica": st.column_config.TextColumn(width="large")},
    )
    st.caption("Entidade medida: o **processo** de instalação (um recurso, o gerenciador, agindo sobre "
               "um produto, o projeto). As métricas brutas são medidas diretas de atributos externos; "
               "speedup, pegada total e taxa de build_ok são derivadas.")
    by_machine = stats.compare_to_control(df, metric="wall_s", group=("machine", "project", "scenario"))
    same, n_sig = stats.direction_consistency(vs_ctrl, by_machine)
    c = st.columns(3)
    c[0].metric("Comparações contra o npm que rejeitam H₀", f"{n_sig} de {len(vs_ctrl)}")
    c[1].metric(f"Com o mesmo sentido nas {n_machines} máquinas", f"{same} de {n_sig}",
                help="Consistência entre blocos, não generalização (ameaça C1).")
    c[2].metric("Máquinas no nível que generalizaria", f"n = {n_machines}",
                help="Pseudorreplicação: as 10 repetições de uma máquina não são 10 máquinas.")
    with st.expander("As 7 categorias da pesquisa"):
        st.dataframe(pd.DataFrame(SEVEN_CATEGORIES, columns=["Categoria", "Classificação"]),
                     width="stretch", hide_index=True)
    st.caption("Detalhes: abas Todos × npm (seção 4, por máquina) e Adoção × desempenho (RQ4).")

    # ------------------------------------------------------------ 3. resultados e impacto
    st.markdown("### 3 · Resultados e impacto")
    st.plotly_chart(figures.fig_speedup_vs_control(vs_ctrl, log_y=True), width="stretch",
                    key="presentation_speedup")
    winners = stats.fastest_by_cell(df, list(MANAGERS))["manager"].value_counts()
    claims = stats.compare_claims(vs_ctrl)
    pnpm = vs_ctrl[vs_ctrl["manager"] == "pnpm"]
    pnpm_wins = int((pnpm["reject"] & (pnpm["speedup"] > 1)).sum())
    ci = impact.ci_impact_table(df)
    c = st.columns(4)
    top, rest = winners.index[0], winners.iloc[1:]
    c[0].metric("Mais rápido por célula", f"{_label(top)}: {winners.iloc[0]} de {int(winners.sum())}",
                delta=" · ".join(f"{_label(m)} {n}" for m, n in rest.items()) or None,
                delta_color="off",
                help="Menor mediana em cada célula de projeto × cenário.")
    c[1].metric("pnpm vence o npm", f"{pnpm_wins} de {len(pnpm)} células",
                delta=f"{_num(pnpm['speedup'].min(), 2)}× a {_num(pnpm['speedup'].max(), 2)}×",
                delta_color="off")
    if not claims.empty:
        below = int((claims["status"] == "Abaixo do anunciado").sum())
        c[2].metric("Promessas acima do medido", f"{below} de {len(claims)}",
                    help="O IC 95% medido no Windows 11 fica inteiro abaixo do anunciado (Linux).")
    if not ci.empty:
        best = ci.iloc[0]
        c[3].metric(f"CI no {PROJECTS[impact.DEFAULT_PROJECT]['label']}: {best['label']}",
                    f"−{_num(best['saved_hours_month'], 2)} h/mês",
                    delta=f"{impact.DEFAULT_RUNS_PER_DAY} builds/dia contra o npm", delta_color="off")
    st.success(
        "**Para quem decide:** CI sem mexer no build → **pnpm** (nunca perde para o npm). Projeto "
        "grande que aceita PnP → **Yarn Berry PnP** (menos arquivos, CI mais curto). Disco → **pnpm** "
        "ou **Bun**. Antes de trocar qualquer coisa → **ligar o cache do CI**, que rende mais que a troca."
    )
    st.warning(
        "**O que não dá para afirmar:** que vale para outras máquinas (n = 3), para runners Linux de "
        "CI, para monorepos ou que download seja uso. Detalhes nas abas Todos × npm, Yarn × Yarn e "
        "Impacto."
    )


def render_tab_dashboard(df: pd.DataFrame) -> None:
    """Aba 0: só os gráficos principais, com os resultados em destaque."""
    vs_ctrl = stats.compare_to_control(df, metric="wall_s")
    if vs_ctrl.empty:
        st.info("Sem comparações contra o npm nos dados carregados.")
        return
    winners = stats.fastest_by_cell(df, list(MANAGERS))["manager"].value_counts()
    claims = stats.compare_claims(vs_ctrl)
    pnpm = vs_ctrl[vs_ctrl["manager"] == "pnpm"]
    pnpm_wins = int((pnpm["reject"] & (pnpm["speedup"] > 1)).sum())
    geo = adoption.overall_speedup(df).set_index("manager")["speedup_geo"]

    c = st.columns(4)
    c[0].metric("Mais rápido por célula", f"{_label(winners.index[0])}: {winners.iloc[0]} de {int(winners.sum())}",
                delta=" · ".join(f"{_label(m)} {n}" for m, n in winners.iloc[1:].items()) or None,
                delta_color="off")
    c[1].metric("pnpm nunca perde do npm", f"{pnpm_wins} de {len(pnpm)} células",
                delta=f"média geométrica {_num(geo.get('pnpm', float('nan')), 2)}×", delta_color="off")
    if not claims.empty:
        below = int((claims["status"] == "Abaixo do anunciado").sum())
        c[2].metric("Promessas acima do medido", f"{below} de {len(claims)}",
                    delta="benchmarks Linux × Windows 11", delta_color="off")
    ci = impact.ci_impact_table(df)
    if not ci.empty:
        best = ci.iloc[0]
        c[3].metric(f"CI no Next.js: {best['label']}", f"−{_num(best['saved_hours_month'], 2)} h/mês",
                    delta=f"{impact.DEFAULT_RUNS_PER_DAY} builds/dia contra o npm", delta_color="off")

    st.markdown("#### Speedup contra o npm (acima de 1× = mais rápido)")
    st.plotly_chart(figures.fig_speedup_vs_control(vs_ctrl, log_y=True), width="stretch",
                    key="dash_speedup")
    st.caption("Marcador cheio = significativo depois do Holm; barras = IC 95% por bootstrap. "
               "Passe o mouse para ver medianas e p-valores; clique na legenda para isolar um gerenciador.")

    col_a, col_b = st.columns(2)
    with col_a:
        st.markdown("#### Promessas dos fabricantes × medido")
        if not claims.empty:
            st.plotly_chart(figures.fig_claims_vs_measured(claims), width="stretch", key="dash_claims")
    with col_b:
        st.markdown("#### Disco: projeto + cache (cenário CI)")
        st.plotly_chart(figures.fig_footprint(df, scenario="ci", title=""), width="stretch",
                        key="dash_footprint")

    st.markdown("#### Impacto em CI")
    col_p, col_s, col_r = st.columns(3)
    project = col_p.selectbox("Projeto", list(PROJECTS), index=list(PROJECTS).index(impact.DEFAULT_PROJECT),
                              format_func=lambda p: PROJECTS[p]["label"], key="dash_project")
    runs_day = col_s.slider("Builds por dia útil", 5, 200, impact.DEFAULT_RUNS_PER_DAY, step=5,
                            key="dash_runs")
    runner = col_r.selectbox("Runner", list(impact.RUNNER_RATES_USD_PER_MIN),
                             format_func=lambda k: impact.RUNNER_RATES_USD_PER_MIN[k][0], key="dash_runner")
    ci_sel = impact.ci_impact_table(df, project=project, runs_per_day=int(runs_day),
                                    days_per_month=impact.DEFAULT_WORKDAYS_PER_MONTH,
                                    rate_per_min_usd=impact.RUNNER_RATES_USD_PER_MIN[runner][1])
    if not ci_sel.empty:
        st.plotly_chart(figures.fig_impact_ci(ci_sel), width="stretch", key="dash_impact")
    st.success(
        "**Para quem decide:** CI sem mexer no build → **pnpm**. Projeto grande que aceita PnP → "
        "**Yarn Berry PnP**. Disco → **pnpm** ou **Bun**. Antes de trocar → **ligar o cache do CI**."
    )


def render_tab_method() -> None:
    """Aba 5: Método, protocolo e links de referência."""
    st.subheader("Método e Desenho Experimental")
    st.markdown(
        "- **Tratamentos (6):** `npm` (controle), `pnpm`, `bun`, `yarn-classic` (1.22), "
        "`yarn-berry-nm` (4.18.1) e `yarn-berry-pnp` (4.18.1).\n"
        "- **Cargas (3):** `express-api` (API pequena), `react-vite` (SPA) e `next-app` (SSR/App Router).\n"
        "- **Cenários (4):** `cold` (sem cache/lockfile), `ci` (lockfile, sem cache), "
        "`warm-cache` (lockfile + cache) e `reinstall` (tudo presente).\n"
        "- **Isolamento de rede:** Registry local **Verdaccio** com cache pré-aquecido.\n"
        "- **Testes não paramétricos:** Wilcoxon pareado por `(máquina, projeto, cenário, repetição)` "
        "com correção de Holm (`α = 0,05`); Friedman + post-hoc para família Yarn; Cliff's δ e "
        "speedup com IC 95% por bootstrap pareado."
    )


def main() -> None:
    st.set_page_config(
        page_title="Lab05 — Gerenciadores de Pacotes Node",
        page_icon="📦",
        layout="wide",
    )
    df, source_kind = get_runs()
    render_header(df, source_kind)

    tab0, tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs(list(TABS))
    with tab0:
        render_tab_dashboard(df)
    with tab1:
        render_tab_vs_npm(df)
    with tab2:
        render_tab_yarn(df)
    with tab3:
        render_tab_adoption(df)
    with tab4:
        render_tab_impact(df)
    with tab5:
        render_tab_method()
    with tab6:
        render_tab_presentation(df)


if __name__ == "__main__":
    main()
