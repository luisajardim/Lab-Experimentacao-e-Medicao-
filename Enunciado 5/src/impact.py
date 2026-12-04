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

# Gerenciadores cujo `node_modules` é feito de hard links para o store global: o pnpm sempre, e o
# Bun, cujo backend padrão no Windows é `hardlink`. Projetos com as mesmas versões apontam para os
# mesmos inodes, então os bytes do projeto não se repetem de um projeto para o outro. Os dados
# confirmam: nesses dois, `cache_mb` fica perto de zero, porque o que está no store já foi contado
# no projeto (docs/schema.md, "Disco").
HARDLINK_MANAGERS = frozenset({"pnpm", "bun"})

# Os dois extremos do compartilhamento entre projetos na mesma máquina.
DISK_SHARING: dict[str, str] = {
    "same": "Mesmas versões dos pacotes (máximo compartilhamento)",
    "distinct": "Versões todas diferentes (nenhum compartilhamento)",
}
DEFAULT_DISK_SHARING = "same"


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


def disk_impact_total_mb(manager: str, disk_mb: float, cache_mb: float, n_projects: int,
                         sharing: str = DEFAULT_DISK_SHARING) -> float:
    """Pegada (MB) de `n_projects` projetos iguais no mesmo volume, para um gerenciador.

    - `same`: os projetos usam as mesmas versões. O cache/store é um só; quem copia os pacotes
      para o projeto (npm, Yarn) repete `disk_mb` em cada projeto, e quem usa hard link (pnpm,
      Bun) não repete, porque os arquivos do projeto são os mesmos inodes do store.
    - `distinct`: nenhuma versão em comum. Cada projeto traz o próprio conteúdo para o projeto e
      para o cache, então tudo se multiplica por N.
    """
    if sharing not in DISK_SHARING:
        raise ValueError(f"sharing deve ser um de {list(DISK_SHARING)}")
    if sharing == "distinct":
        return (disk_mb + cache_mb) * n_projects
    copies = 1 if manager in HARDLINK_MANAGERS else n_projects
    return disk_mb * copies + cache_mb


def disk_impact_table(
    df: pd.DataFrame,
    project: str = DEFAULT_PROJECT,
    scenario: str = DEFAULT_SCENARIO_CI,
    n_projects: int = DEFAULT_DEV_PROJECTS,
    sharing: str = DEFAULT_DISK_SHARING,
    control: str = CONTROL,
) -> pd.DataFrame:
    """Estima o espaço em disco na máquina de desenvolvimento para `n_projects` projetos.

    Usa as medianas de `disk_mb` e `cache_mb` no `(project, scenario)` e a regra de
    `disk_impact_total_mb` para o compartilhamento escolhido.
    """
    sub = stats.valid_runs(df[(df["project"] == project) & (df["scenario"] == scenario)])
    if sub.empty:
        return pd.DataFrame()

    med = sub.groupby("manager", observed=True)[["disk_mb", "cache_mb"]].median()
    if control not in med.index:
        return pd.DataFrame()

    def total_gb(manager: str) -> float:
        row = med.loc[manager]
        return disk_impact_total_mb(manager, float(row["disk_mb"]), float(row["cache_mb"]),
                                    n_projects, sharing) / 1024.0

    ctrl_total_gb = total_gb(control)
    rows = []
    for manager in [m for m in MANAGERS if m in med.index]:
        total = total_gb(manager)
        rows.append(
            {
                "manager": manager,
                "label": MANAGERS[manager]["label"],
                "project_mb": float(med.loc[manager, "disk_mb"]),
                "cache_mb": float(med.loc[manager, "cache_mb"]),
                "hardlink": manager in HARDLINK_MANAGERS,
                "total_gb": total,
                "saved_gb_vs_ctrl": ctrl_total_gb - total,
            }
        )
    return pd.DataFrame(rows).sort_values("total_gb").reset_index(drop=True)
