# Beyond Battery Ageing: The Carbon Consequences of Replacement Decisions

[Download the complete package](EV_Battery_Replication.zip) · [Instructions and data sources](analysis/) · [Rebuild comparison](analysis/checks/quick_comparison.csv) · [Plots](analysis/figures/) · [Tables](analysis/tables/) · [LaTeX source](analysis/equations.tex) · [Seven numbered equations](analysis/equations.pdf)

This analysis uses 311 charging measurements, 3,142 matched checks on 228 cells and two separate vehicle panels. The policy model compares equal travel and, where relevant, equal storage output. The data do not identify how replacement changes vehicle retirement.

[Measured eligibility and carbon bounds](analysis/validation/results/bounds_summary.csv) link 142 qualifying histories at 400 km to 36 settings per annual distance. At 50 g CO₂e per substitute kilometre, the lowest bound on the saving from waiting one year is +64.72 kg at 10,729 km/year and −64.90 kg at 19,312 km/year. A negative bound leaves the ranking open. [Additional calculations](analysis/extensions.py) vary the starting year at 201 km, charger weighting, common auxiliary demand and recovered storage efficiency. [Table 5](analysis/tables/Table_5.csv) reports six efficiency levels for 2025-only intake.

Five [additional tables](analysis/validation/results/) cover the conversion threshold, overlapping eligibility at 399–401 km, alternative initial retention, laboratory timing resolution and matched internal loss comparisons. The [withdrawal bound](analysis/validation/withdrawal.md) adds a proof and three checks for equation (6). For 201 km in 2025 at 10,729 km/year before reuse, at an extra 50 g CO₂e/km, the minimum saving across 108 early-exit settings is 62.94 kg under a common protective effect that cannot strengthen after installation. The analysis also reports 18 planned-service settings separately. [Joint tests](analysis/joint.py) cover seasonal selection, equations (6)–(7), higher losses, interactions and an independent reconstruction of both policies for all 32,768 pairs. The reference result depends on the energy increment. With a fixed 16.02 Wh/km increment replacing the pulse estimates, the lower bound remains positive in 22 of 36 distinct settings. These are design counts. The current quick run matched 87 files, plus five 600 dpi PNGs and five vector PDFs. The earlier source-based run remains documented separately.

Extract the ZIP in an empty directory. For the short run use Python 3.12 with the included requirements.

```sh
python -m pip install -r requirements.txt
python rebuild.py --mode quick --out quick-check
```

See the [complete instructions](analysis/README.md) for the full source reconstruction, limitations and input licences. [Charging audit](analysis/charger/README.md) · [Field methods](analysis/field_checks/) · [Additional checks](analysis/validation/results/)

ZIP SHA-256   `0f3d935c543e6630078399c60d27722e614de2aec19e37dba664854b02fb80a8`
