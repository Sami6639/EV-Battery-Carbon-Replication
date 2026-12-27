# Beyond Battery Ageing: The Carbon Consequences of Replacement Decisions

[Download the complete package](EV_Battery_Replication.zip) · [Instructions and data sources](analysis/) · [Rebuild comparison](analysis/checks/quick_comparison.csv) · [Plots](analysis/figures/) · [Tables](analysis/tables/) · [LaTeX source](analysis/equations.tex) · [Seven numbered equations](analysis/equations.pdf)

This analysis uses 311 charging measurements, 3,142 matched checks on 228 cells and two separate vehicle panels. The policy model compares equal travel and, where relevant, equal storage output. The data do not identify how replacement changes vehicle retirement.

[Conversion and grid losses](analysis/README.md#conversion-grid-losses-and-comparable-decisions) affect the timing result. With half displacement and same-year commissioning, 3,438 of 16,384 comparisons cross both ±50 kg limits at the original 100 and 300 kg conversion loads. In a separate, illustrative 598 kg test, none of 8,192 does. [Conversion loads](analysis/validation/results/conversion_load.csv) · [Grid boundary](analysis/validation/results/grid_boundary.csv) · [Route limits](analysis/validation/results/route_boundary.csv) · [Schedule counts](analysis/validation/results/loss_by_schedule.csv) · [Code](analysis/boundary_checks.py)

[Commissioning and feasible service](analysis/README.md#commissioning-feasible-service-and-forced-purchase) explain how a one-year lead changes which pack can meet a 2026 deadline. [Timing](analysis/validation/results/commissioning_pairs.csv) · [400 km screen](analysis/validation/results/joint_duty.csv) · [Compulsory purchase](analysis/validation/results/forced_at_inspection.csv) · [Travel needed for break-even](analysis/validation/results/service_break_even.csv) · [Script](analysis/policy_checks.py)

[Decision checks](analysis/README.md#decision-checks) quantify the charging correction and the sensitivity of recovered storage to the efficiency of its alternative. At half displacement with same-year availability, moving the order from 2025 to 2026 reverses 4,022 of 16,384 rankings. Both margins exceed the illustrative tolerance in magnitude in 3,438 reversals. [Reference efficiency](analysis/validation/results/reference_summary.csv) · [Conditional rankings](analysis/validation/results/ranking_groups.csv) · [Code](analysis/decision_checks.py)

[Measured eligibility and carbon bounds](analysis/validation/results/bounds_summary.csv) link 142 qualifying histories at 400 km to 36 settings across six early-exit schedules per annual distance. At 50 g CO₂e per substitute kilometre, the lowest bound on the saving from waiting one year is +64.72 kg at 10,729 km/year and −64.90 kg at 19,312 km/year. A negative bound leaves the ranking open. [Additional calculations](analysis/extensions.py) vary the starting year at 201 km, charger weighting, common auxiliary demand and recovered storage efficiency. [Table 5](analysis/tables/Table_5.csv) reports six efficiency levels for 2025-only intake.

[Matched checks](analysis/README.md#decisions-at-the-boundary-of-service) add planned retention, isolate resistance, pair 16 storage configurations and vary the year-ten exit rule. Including planned retention lowers the minimum saving at 400 km and 10,729 km/year to 42.03 kg across 5,964 comparisons. Changing recovered efficiency from 88% to 89% reverses two of 16 matched decisions under the 2025-only half-displacement order with 90% reference efficiency. Continuing withdrawal risks through year ten changes 687 signs among 32,768 pairs, all within ±50 kg under both rules. [Code](analysis/robustness.py) · [Year-ten counts](analysis/validation/results/horizon_transitions.csv) · [400 km bounds](analysis/validation/results/scope_400.csv)

Five [additional tables](analysis/validation/results/) cover the conversion threshold, overlapping eligibility at 399–401 km, alternative initial retention, laboratory timing resolution and matched internal loss comparisons. The [withdrawal bound](analysis/validation/withdrawal.md) adds a proof and three checks for equation (6). For 201 km in 2025 at 10,729 km/year before reuse, at an extra 50 g CO₂e/km, the minimum saving across 108 early-exit settings is 62.94 kg under a common protective effect that cannot strengthen after installation. The analysis also reports 18 planned-service settings separately. [Joint tests](analysis/joint.py) cover seasonal selection, equations (6)–(7), higher losses, interactions and an independent reconstruction of both policies for all 32,768 pairs. The reference result depends on the energy increment. With a fixed 16.02 Wh/km increment replacing the pulse estimates, the lower bound remains positive in 22 of 36 distinct settings. These are design counts. The current quick run matched 108 files, plus five 600 dpi PNGs and five vector PDFs. The earlier source-based run remains documented separately.

Extract the ZIP in an empty directory. For the short run use Python 3.12 with the included requirements.

```sh
python -m pip install -r requirements.txt
python rebuild.py --mode quick --out quick-check
```

See the [complete instructions](analysis/README.md) for the full source reconstruction, limitations and input licences. [Charging audit](analysis/charger/README.md) · [Field methods](analysis/field_checks/) · [Additional checks](analysis/validation/results/)

ZIP SHA-256   `67bba64db14b4143e6ea950c3092a149b66d5554ea5841d2698fec13aeb110f9`
