# Rapport de preuves GreenSkill

_2026-12-04 04:42 — greenskill 1.0.0_

## Synthèse

- Tentatives par verdict: ⚠️ à arbitrer 1, ✅ acceptée 1
- ✅ **list-membership-in-loop+string-concat-in-loop@orders.py:13**: cpu_total_s 1.492 s → 78.1 ms (**-94.8%**, mesurée)

## Profil du projet

- Langages: python (2 files, rules)
- Frameworks: aucun
- Commandes de test détectées: aucun

## Tentatives d'optimisation

### 1. ⚠️ list-membership-in-loop+string-concat-in-loop@orders.py:13 — **À ARBITRER**

- Change: list->set for active_ids; str += -> list + join
- Charge de travail: `python orders.py`
- Exécutions: 10 vs 10 (target: cpu_total_s; min effect 5%)
- Machine: Windows 11, 16 CPUs, Python 3.13.5
- Contrôles fonctionnels: tests before=pass, after=pass, stdout identical=True, exit codes={'baseline': [0], 'candidate': [0]}

| Métrique | Avant (médiane) | Après (médiane) | Variation | IC 95 % du ratio | Provenance |
|---|---:|---:|---:|---|---|
| wall_time_s | 1.494 s | 89.4 ms | -94.0% ✔ | [0.056, 0.064] | mesurée |
| cpu_user_s | 1.414 s | 62.5 ms | -95.6% ✔ | [0.028, 0.045] | mesurée |
| cpu_system_s | 93.8 ms | 31.2 ms | -66.7% ✔ | [0.167, 0.500] | mesurée |
| **cpu_total_s** | 1.492 s | 93.8 ms | -93.7% ✔ | [0.048, 0.063] | mesurée |
| peak_rss_mb | 34.7 MiB | 36.5 MiB | +5.3% ✖ | [1.047, 1.057] | mesurée |
| peak_tree_commit_mb | 26.1 MiB | 28.7 MiB | +10.1% ✖ | [1.068, 1.107] | mesurée |
| io_read_ops | 33 | 33 | +0.0% | n/a | mesurée |
| io_write_ops | 1 | 1 | +0.0% | n/a | mesurée |
| io_read_mb | 0.1 MiB | 0.1 MiB | +0.1% | n/a | mesurée |
| io_write_mb | 0.0 MiB | 0.0 MiB | +0.0% | n/a | mesurée |

**Justification:**

- trade-off: peak_tree_commit_mb +10.1% (budget +10%)

**Régressions sur d'autres ressources (compromis):** peak_tree_commit_mb +10.1%

### 2. ✅ list-membership-in-loop+string-concat-in-loop@orders.py:13 — **ACCEPTÉE**

- Change: list->set for active_ids; str += -> io.StringIO
- Charge de travail: `python orders.py`
- Exécutions: 10 vs 10 (target: cpu_total_s; min effect 5%)
- Machine: Windows 11, 16 CPUs, Python 3.13.5
- Contrôles fonctionnels: tests before=pass, after=pass, stdout identical=True, exit codes={'baseline': [0], 'candidate': [0]}

| Métrique | Avant (médiane) | Après (médiane) | Variation | IC 95 % du ratio | Provenance |
|---|---:|---:|---:|---|---|
| wall_time_s | 1.494 s | 90.4 ms | -94.0% ✔ | [0.057, 0.064] | mesurée |
| cpu_user_s | 1.414 s | 62.5 ms | -95.6% ✔ | [0.033, 0.049] | mesurée |
| cpu_system_s | 93.8 ms | 31.2 ms | -66.7% ✔ | [0.143, 0.500] | mesurée |
| **cpu_total_s** | 1.492 s | 78.1 ms | -94.8% ✔ | [0.052, 0.063] | mesurée |
| peak_rss_mb | 34.7 MiB | 35.1 MiB | +1.1% | n/a | mesurée |
| peak_tree_commit_mb | 26.1 MiB | 26.9 MiB | +2.9% | n/a | mesurée |
| io_read_ops | 33 | 33 | +0.0% | n/a | mesurée |
| io_write_ops | 1 | 1 | +0.0% | n/a | mesurée |
| io_read_mb | 0.1 MiB | 0.1 MiB | +0.5% | n/a | mesurée |
| io_write_mb | 0.0 MiB | 0.0 MiB | +0.0% | n/a | mesurée |

**Justification:**

- target improved: cpu_total_s -94.8%
- workload output identical (SHA-256 of stdout)

## Métriques indisponibles

- `energy_pkg_j`: no readable RAPL counter (Linux /sys/class/powercap); energy is NOT estimated from time - use an external meter or CodeCarbon if energy figures are required
- `carbon_gco2e`: not computed: requires measured energy plus a documented grid carbon-intensity factor; GreenSkill never converts time into CO2

## Limites

- Les constats statiques sont des hypothèses structurelles ; seules les tentatives mesurées constituent une preuve.
- Les mesures valent pour la charge et la machine indiquées ; les gains en production peuvent différer.
- Des tests au vert montrent que le comportement est préservé pour les entrées testées, pas pour toutes.
- Moins de temps écoulé n'implique pas moins d'énergie ; temps CPU, mémoire et E/S sont rapportés séparément.
- Aucune valeur d'énergie ou de carbone n'est déduite du temps. L'énergie n'apparaît que si un compteur matériel a été lu.

## Reproductibilité

- `.greenskill/baseline-1.json` vs `.greenskill/candidate-1.json` → `python scripts/compare.py --baseline .greenskill/baseline-1.json --candidate .greenskill/candidate-1.json --target cpu_total_s`
- `.greenskill/baseline-1.json` vs `.greenskill/candidate-2.json` → `python scripts/compare.py --baseline .greenskill/baseline-1.json --candidate .greenskill/candidate-2.json --target cpu_total_s`
