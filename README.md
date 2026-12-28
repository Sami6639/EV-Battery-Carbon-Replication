# Beyond Battery Ageing: The Carbon Consequences of Replacement Decisions

[Download the analysis package](replication-311/EV_Battery_Replication.zip) · [Results and sources](replication-311/analysis/INDEX.md) · [Reproduction guide](replication-311/analysis/README.md) · [Tables](replication-311/analysis/tables/) · [Figures](replication-311/analysis/figures/) · [Equations](replication-311/analysis/equations.tex)

When does replacing a battery that still meets a vehicle’s travel needs reduce emissions? The analysis compares immediate purchase with a delay at the same level of mobility. The storage comparison also holds the buyer’s energy requirement fixed.

## Route requirements and usable energy

The laboratory record contains 3,142 paired checks on 228 cells. A separate set of 311 charging measurements converts wall consumption into battery demand. Laboratory intervals locate the first observed energy shortfall. Annual declines on the road are assumptions.

At 400 km, 185 cell histories reached the inspection threshold. Assuming a decline of one percentage point per year, the number supporting both dates over ten years depends on the share of nominal energy available to the vehicle.

| Usable share | Pass at inspection | Both dates feasible |
|---|---:|---:|
| 85% | 0 | 0 |
| 90% | 152 | 142 |
| 95% | 169 | 166 |

The [energy window test](replication-311/analysis/inference/usable_energy.csv) applies the same usable share to both packs. It cannot identify the individual effects of temperature, battery control or cell imbalance. The [vehicle measurements](replication-311/analysis/field_checks/) are separate from the laboratory histories.

## Waiting and withdrawal

At 10,729 km/year, 50 g of extra CO₂e per substitute kilometre and 90% usable energy, the minimum saving before reuse is 64.72 kg CO₂e across six early-exit schedules. Including planned retention lowers it to 42.03 kg. The [derivation](replication-311/analysis/BOUNDS.md) assumes any protective effect starts at purchase and cannot strengthen with battery age. At 19,312 km/year the corresponding early-exit bound is negative. The data do not identify a causal effect on vehicle life.

[Operating losses](replication-311/analysis/validation/results/loss_by_schedule.csv) and [compulsory purchase at inspection](replication-311/analysis/validation/results/forced_at_inspection.csv) narrow these conditions. The latter assumes that both choices coincide if a purchase is required, independently of potential outcomes.

## Storage orders

For the separate 201 km duty, [an automotive buyer](replication-311/analysis/results/matched_storage.csv) can change the value of a pack released early. At half displacement and recurring storage intake, the Table 5 example gives savings of 198 kg CO₂e without automotive reuse and 208 kg when that option is available.

The [dated order comparisons](replication-311/analysis/inference/delivery_checks.csv) vary preparation time separately from delivery year. With 2026 delivery and half displacement, adding one year of preparation changes 3,364 of 16,384 comparisons from savings above 50 kg for waiting to savings above 50 kg for immediate purchase. Costless holding reduces that count to 1,904. These counts describe the design.

## Reproduce the calculations

Extract the package in a clean folder. From the extracted directory, run

```sh
python -m pip install -r requirements.txt
python rebuild.py --mode quick --out ../rebuild
```

The [calculation check](replication-311/analysis/checks/quick_comparison.csv) covers 136 files. All ten [figure exports](replication-311/analysis/checks/quick_figures.csv) also match. This run uses matched records, saved FASTSim results and processed field inputs. The [full instructions](replication-311/analysis/README.md) describe source extraction, upstream data and licensing.

[Charging data](replication-311/analysis/charger/) · [Numerical checks](replication-311/analysis/usable_energy.py) · [Figure captions](replication-311/analysis/Figure_legends.txt) · [Typeset equations](replication-311/analysis/equations.pdf) · [Input and output checksums](replication-311/analysis/SHA256SUMS)
