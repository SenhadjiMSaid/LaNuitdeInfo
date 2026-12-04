# Rapport de preuves GreenSkill

_2026-12-04 04:42 — greenskill 1.0.0_

## Synthèse

- 3 candidat(s) statique(s) — network: 2, cpu: 1, memory: 1
- Tentatives par verdict: ✅ acceptée 2
- ✅ **gs-cs-string-concat-in-loop @ Before.cs:13**: cpu_total_s 2.797 s → 62.5 ms (**-97.8%**, mesurée)
- ✅ **gs-cs-http-in-loop + gs-cs-httpclient-per-call @ Before.cs:24**: http_requests 1,000 → 1 (**-99.90%**, instrumentée)

## Constats priorisés (candidats statiques)

| # | Priorité | Règle | Emplacement | Statut |
|---|---:|---|---|---|
| 1 | 3.0 | `gs-cs-string-concat-in-loop` | `Before.cs:13` | detected |
| 2 | 2.1 | `gs-cs-http-in-loop` | `Before.cs:24` | detected |
| 3 | 2.0 | `gs-cs-httpclient-per-call` | `Before.cs:20` | detected |

## Tentatives d'optimisation

### 1. ✅ gs-cs-string-concat-in-loop @ Before.cs:13 — **ACCEPTÉE**

- Modification: string += in foreach -> pre-sized StringBuilder
- Charge de travail: `dotnet bin/Release/net8.0/GreenDemo.dll csv`
- Exécutions: 10 vs 10 (cible: cpu_total_s; effet minimal 5%)
- Machine: Windows 11, 16 CPUs, Python 3.13.5
- Contrôles fonctionnels: tests before=pass, after=pass, stdout identical=True, exit codes={'baseline': [0], 'candidate': [0]}

| Métrique | Avant (médiane) | Après (médiane) | Variation | IC 95 % du ratio | Provenance |
|---|---:|---:|---:|---|---|
| wall_time_s | 1.916 s | 69.3 ms | -96.4% ✔ | [0.035, 0.038] | mesurée |
| cpu_user_s | 1.914 s | 54.7 ms | -97.1% ✔ | [0.016, 0.035] | mesurée |
| cpu_system_s | 851.6 ms | 23.4 ms | -97.2% ✔ | [0.000, 0.055] | mesurée |
| **cpu_total_s** | 2.797 s | 62.5 ms | -97.8% ✔ | [0.022, 0.031] | mesurée |
| peak_rss_mb | 67.8 MiB | 34.5 MiB | -49.1% ✔ | [0.444, 0.532] | mesurée |
| peak_tree_commit_mb | 52.3 MiB | 17.5 MiB | -66.5% ✔ | [0.282, 0.357] | mesurée |
| io_read_ops | 31 | 31 | +0.0% | n/a | mesurée |
| io_write_ops | 2 | 2 | +0.0% | n/a | mesurée |
| io_read_mb | 0.1 MiB | 0.1 MiB | +0.0% | n/a | mesurée |
| io_write_mb | 0.0 MiB | 0.0 MiB | +0.0% | n/a | mesurée |

**Justification:**

- target improved: cpu_total_s -97.8%
- workload output identical (SHA-256 of stdout)

### 2. ✅ gs-cs-http-in-loop + gs-cs-httpclient-per-call @ Before.cs:24 — **ACCEPTÉE**

- Modification: dedupe ids + one batch call through a shared HttpClient
- Charge de travail: `dotnet bin/Release/net8.0/GreenDemo.dll http`
- Exécutions: 10 vs 10 (cible: http_requests; effet minimal 5%)
- Machine: Windows 11, 16 CPUs, Python 3.13.5
- Contrôles fonctionnels: tests before=pass, after=pass, stdout identical=True, exit codes={'baseline': [0], 'candidate': [0]}

| Métrique | Avant (médiane) | Après (médiane) | Variation | IC 95 % du ratio | Provenance |
|---|---:|---:|---:|---|---|
| wall_time_s | 383.4 ms | 146.3 ms | -61.9% ✔ | [0.366, 0.391] | mesurée |
| cpu_user_s | 265.6 ms | 125.0 ms | -52.9% ✔ | [0.316, 0.531] | mesurée |
| cpu_system_s | 203.1 ms | 70.3 ms | -65.4% ✔ | [0.143, 0.500] | mesurée |
| cpu_total_s | 484.4 ms | 187.5 ms | -61.3% ✔ | [0.338, 0.429] | mesurée |
| peak_rss_mb | 46.9 MiB | 38.4 MiB | -18.0% ✔ | [0.818, 0.827] | mesurée |
| peak_tree_commit_mb | 18.6 MiB | 10.0 MiB | -46.4% ✔ | [0.532, 0.540] | mesurée |
| io_read_ops | 31 | 31 | +0.0% | n/a | mesurée |
| io_write_ops | 3 | 3 | +0.0% | n/a | mesurée |
| io_read_mb | 0.1 MiB | 0.1 MiB | +0.0% | n/a | mesurée |
| io_write_mb | 0.0 MiB | 0.0 MiB | -6.2% | n/a | mesurée |
| **http_requests** | 1,000 | 1 | -99.90% ✔ | [0.001, 0.001] | instrumentée |
| http_response_bytes | 23,011 | 3,603 | -84.3% ✔ | [0.157, 0.157] | instrumentée |

**Justification:**

- target improved: http_requests -99.9%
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

- `.greenskill/baseline-csv.json` vs `.greenskill/candidate-csv.json` → `python scripts/compare.py --baseline .greenskill/baseline-csv.json --candidate .greenskill/candidate-csv.json --target cpu_total_s`
- `.greenskill/baseline-http.json` vs `.greenskill/candidate-http.json` → `python scripts/compare.py --baseline .greenskill/baseline-http.json --candidate .greenskill/candidate-http.json --target http_requests`
