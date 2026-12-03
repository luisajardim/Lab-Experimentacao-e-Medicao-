"""Estimativa de impacto prático (T20, #117): horas e custo de CI + disco na máquina do dev.

Traduz as medianas medidas (`wall_s`, `disk_mb`, `cache_mb`) para cenários concretos de
integração contínua (GitHub Actions) e espaço em disco para múltiplos projetos.

Fontes públicas de cobrança do GitHub Actions (acesso em 03/12/2026):
- https://docs.github.com/en/billing/managing-billing-for-your-products/managing-billing-for-github-actions/about-billing-for-github-actions
- Linux 2-core (padrão): US$ 0,006 / minuto
- Windows 2-core (mesmo SO do experimento): US$ 0,010 / minuto
"""

from __future__ import annotations

import pandas as pd

import stats
from config import CONTROL, MANAGERS

GHA_ACCESS_DATE = "03/12/2026"
GHA_SOURCE_URL = (
    "https://docs.github.com/en/billing/managing-billing-for-your-products/"
    "managing-billing-for-github-actions/about-billing-for-github-actions"
)

# Preços oficiais por minuto (USD) nos runners hospedados padrão do GitHub Actions.
RUNNER_RATES_USD_PER_MIN: dict[str, tuple[str, float]] = {
    "windows-2core": ("Windows 2-core (US$ 0,010/min — mesmo SO medido)", 0.010),
    "linux-2core": ("Linux 2-core (US$ 0,006/min — runner CI mais comum)", 0.006),
}

DEFAULT_RUNS_PER_DAY = 30
DEFAULT_WORKDAYS_PER_MONTH = 22
DEFAULT_DEV_PROJECTS = 10
DEFAULT_SCENARIO_CI = "ci"
DEFAULT_PROJECT = "next-app"


def ci_impact_table(
    df: pd.DataFrame,
    project: str = DEFAULT_PROJECT,
    scenario: str = DEFAULT_SCENARIO_CI,
    runs_per_day: int = DEFAULT_RUNS_PER_DAY,
    days_per_month: int = DEFAULT_WORKDAYS_PER_MONTH,
    rate_per_min_usd: float = 0.010,
    control: str = CONTROL,
) -> pd.DataFrame:
    """Calcula horas mensais, horas economizadas e custo estimado em CI por gerenciador.

    Usa a mediana de `wall_s` das instalações válidas no `(project, scenario)` escolhido.
    `saved_hours_month` e `saved_usd_month` são positivos quando o gerenciador é mais rápido
    que o controle (`npm`).
    """
    sub = stats.valid_runs(df[(df["project"] == project) & (df["scenario"] == scenario)])
    if sub.empty:
        return pd.DataFrame()

    med = sub.groupby("manager", observed=True)["wall_s"].median()
    if control not in med.index:
        return pd.DataFrame()

    monthly_runs = runs_per_day * days_per_month
    ctrl_s = float(med.loc[control])
    rows = []
    for manager in [m for m in MANAGERS if m in med.index]:
        med_s = float(med.loc[manager])
        hours_month = (med_s * monthly_runs) / 3600.0
        cost_month = (med_s / 60.0) * monthly_runs * rate_per_min_usd
        ctrl_hours = (ctrl_s * monthly_runs) / 3600.0
        ctrl_cost = (ctrl_s / 60.0) * monthly_runs * rate_per_min_usd
        rows.append(
            {
                "manager": manager,
                "label": MANAGERS[manager]["label"],
                "median_s": med_s,
                "speedup_vs_ctrl": ctrl_s / med_s if med_s > 0 else float("nan"),
                "monthly_runs": monthly_runs,
                "hours_month": hours_month,
                "saved_hours_month": ctrl_hours - hours_month,
                "cost_usd_month": cost_month,
                "saved_usd_month": ctrl_cost - cost_month,
            }
        )
    return pd.DataFrame(rows).sort_values("median_s").reset_index(drop=True)


def disk_impact_table(
    df: pd.DataFrame,
    project: str = DEFAULT_PROJECT,
    scenario: str = DEFAULT_SCENARIO_CI,
    n_projects: int = DEFAULT_DEV_PROJECTS,
    control: str = CONTROL,
) -> pd.DataFrame:
    """Estima o espaço em disco na máquina de desenvolvimento para `n_projects` projetos.

    Premissa conservadora: `disk_mb` (artefatos em cada pasta de projeto) multiplica por
    `n_projects`, enquanto `cache_mb` (store/cache do gerenciador) é contado uma vez como cache
    compartilhado no mesmo disco.
    """
    sub = stats.valid_runs(df[(df["project"] == project) & (df["scenario"] == scenario)])
    if sub.empty:
        return pd.DataFrame()

    med = sub.groupby("manager", observed=True)[["disk_mb", "cache_mb"]].median()
    if control not in med.index:
        return pd.DataFrame()

    ctrl_total_gb = (
        float(med.loc[control, "disk_mb"]) * n_projects + float(med.loc[control, "cache_mb"])
    ) / 1024.0
    rows = []
    for manager in [m for m in MANAGERS if m in med.index]:
        disk_mb = float(med.loc[manager, "disk_mb"])
        cache_mb = float(med.loc[manager, "cache_mb"])
        total_gb = (disk_mb * n_projects + cache_mb) / 1024.0
        rows.append(
            {
                "manager": manager,
                "label": MANAGERS[manager]["label"],
                "project_mb": disk_mb,
                "cache_mb": cache_mb,
                "total_gb": total_gb,
                "saved_gb_vs_ctrl": ctrl_total_gb - total_gb,
            }
        )
    return pd.DataFrame(rows).sort_values("total_gb").reset_index(drop=True)
