# Beyond Battery Ageing: The Carbon Consequences of Replacement Decisions

[Download the complete package](replication-311/EV_Battery_Replication.zip) · [Instructions and data sources](replication-311/analysis/) · [Rebuild comparison](replication-311/analysis/checks/quick_comparison.csv) · [Plots](replication-311/analysis/figures/) · [Tables](replication-311/analysis/tables/) · [LaTeX source](replication-311/analysis/equations.tex) · [Seven numbered equations](replication-311/analysis/equations.pdf)

This analysis uses 311 charging measurements, 3,142 matched checks on 228 cells and two separate vehicle panels. The policy model compares equal travel and, where relevant, equal storage output. The data do not identify how replacement changes vehicle retirement.

## Decision bounds and storage timing

At 400 km, 142 of the 185 cell histories reaching the inspection threshold could wait one year under a one percentage point annual decline. The 5,112 early-exit comparisons use these same histories repeatedly. At 19,312 km/year and 50 g CO₂e per substitute kilometre, a 50% cap on the proportional reduction in withdrawal risk leaves at least 88.04 kg CO₂e saved by waiting. Including planned retention lowers this to 41.21 kg. The model does not estimate the causal effect of replacement on withdrawal.

For a 2026 storage order and half displacement at 201 km, a one-year preparation period shifts 3,364 of 16,384 pairs from a saving above 50 kg for waiting to a saving above 50 kg for immediate purchase. Free inventory reduces this count to 1,904. Changing the delivery year is a separate test.

[Result index](replication-311/analysis/INDEX.md) · [Derivation and assumptions](replication-311/analysis/BOUNDS.md) · [Scenario checks](replication-311/analysis/inference/) · [Seven equation rows](replication-311/analysis/rows.tex)

[Charging correction, vehicle weights and decision classes](replication-311/analysis/README.md#charging-correction-vehicle-weights-and-decision-classes) documents how the corrected estimate affects 400 km feasibility, how the 20 vehicles contribute to the seasonal medians and why a change in sign can leave a decision inside the tolerance band.

[Four decision checks](replication-311/analysis/README.md#four-checks-on-the-decision-comparisons) separate lifetime output, charging estimates, vehicle decision rules and operating losses. Of 3,438 clear switches, 3,390 occurred at 1,280 kWh/kWh and 48 at 4,800. For a 399 km route at 1.5 percentage points of annual loss, only the pooled charging estimate permits a matched comparison. [Lifetime output](replication-311/analysis/validation/results/commissioning_life.csv) · [Charging and routes](replication-311/analysis/validation/results/route_charging.csv) · [Vehicle choices](replication-311/analysis/validation/results/route_overlap.csv) · [Break-even losses](replication-311/analysis/results/decomposition.csv)

[Conversion and grid losses](replication-311/analysis/README.md#conversion-grid-losses-and-comparable-decisions) affect the timing result. With half displacement and same-year commissioning, 3,438 of 16,384 comparisons cross both ±50 kg limits at the original 100 and 300 kg conversion loads. In a separate, illustrative 598 kg test, none of 8,192 does. [Conversion loads](replication-311/analysis/validation/results/conversion_load.csv) · [Grid boundary](replication-311/analysis/validation/results/grid_boundary.csv) · [Route limits](replication-311/analysis/validation/results/route_boundary.csv) · [Schedule counts](replication-311/analysis/validation/results/loss_by_schedule.csv) · [Code](replication-311/analysis/boundary_checks.py)

[Commissioning and feasible service](replication-311/analysis/README.md#commissioning-feasible-service-and-forced-purchase) explain how a one-year lead changes which pack can meet a 2026 deadline. [Timing](replication-311/analysis/validation/results/commissioning_pairs.csv) · [400 km screen](replication-311/analysis/validation/results/joint_duty.csv) · [Compulsory purchase](replication-311/analysis/validation/results/forced_at_inspection.csv) · [Travel needed for break-even](replication-311/analysis/validation/results/service_break_even.csv) · [Script](replication-311/analysis/policy_checks.py)

[Decision checks](replication-311/analysis/README.md#decision-checks) quantify the charging correction and the sensitivity of recovered storage to the efficiency of its alternative. At half displacement with same-year availability, moving the order from 2025 to 2026 reverses 4,022 of 16,384 rankings. Both margins exceed the illustrative tolerance in magnitude in 3,438 reversals. [Reference efficiency](replication-311/analysis/validation/results/reference_summary.csv) · [Conditional rankings](replication-311/analysis/validation/results/ranking_groups.csv) · [Code](replication-311/analysis/decision_checks.py)

[Measured eligibility and carbon bounds](replication-311/analysis/validation/results/bounds_summary.csv) link 142 qualifying histories at 400 km to 36 settings across six early-exit schedules per annual distance. At 50 g CO₂e per substitute kilometre, the lowest bound on the saving from waiting one year is +64.72 kg at 10,729 km/year and −64.90 kg at 19,312 km/year. A negative bound leaves the ranking open. [Additional calculations](replication-311/analysis/extensions.py) vary the starting year at 201 km, charger weighting, common auxiliary demand and recovered storage efficiency. [Table 5](replication-311/analysis/tables/Table_5.csv) reports six efficiency levels for 2025-only intake.

[Matched checks](replication-311/analysis/README.md#decisions-at-the-boundary-of-service) add planned retention, isolate resistance, pair 16 storage configurations and vary the year-ten exit rule. Including planned retention lowers the minimum saving at 400 km and 10,729 km/year to 42.03 kg across 5,964 comparisons. Changing recovered efficiency from 88% to 89% reverses two of 16 matched decisions under the 2025-only half-displacement order with 90% reference efficiency. Continuing withdrawal risks through year ten changes 687 signs among 32,768 pairs, all within ±50 kg under both rules. [Code](replication-311/analysis/robustness.py) · [Year-ten counts](replication-311/analysis/validation/results/horizon_transitions.csv) · [400 km bounds](replication-311/analysis/validation/results/scope_400.csv)

Five [additional tables](replication-311/analysis/validation/results/) cover the conversion threshold, overlapping eligibility at 399–401 km, alternative initial retention, laboratory timing resolution and matched internal loss comparisons. The [withdrawal bound](replication-311/analysis/validation/withdrawal.md) adds a proof and three checks for equation (6). For 201 km in 2025 at 10,729 km/year before reuse, at an extra 50 g CO₂e/km, the minimum saving across 108 early-exit settings is 62.94 kg under a common protective effect that cannot strengthen after installation. The analysis also reports 18 planned-service settings separately. [Joint tests](replication-311/analysis/joint.py) cover seasonal selection, equations (6)–(7), higher losses, interactions and an independent reconstruction of both policies for all 32,768 pairs. The reference result depends on the energy increment. With a fixed 16.02 Wh/km increment replacing the pulse estimates, the lower bound remains positive in 22 of 36 distinct settings. These are design counts. The current quick run matched 135 files, plus five 600 dpi PNGs and five vector PDFs. The earlier source-based run remains documented separately.

Extract the ZIP in an empty directory. For the short run use Python 3.12 with the included requirements.

```sh
python -m pip install -r requirements.txt
python rebuild.py --mode quick --out quick-check
```

See the [complete instructions](replication-311/analysis/README.md) for the full source reconstruction, limitations and input licences. [Charging audit](replication-311/analysis/charger/README.md) · [Field methods](replication-311/analysis/field_checks/) · [Additional checks](replication-311/analysis/validation/results/)

ZIP SHA-256   `d5ce71949f58c5ce23e4c4f82a72d82d02386364cd73d4e4b30887d590aa1b4b`

## Archived versions

The [earlier field release](replication-field/) predates the charging correction. Its 353-row join contains 42 extra observations. Use the [current release](replication-311/) for all manuscript results. Historical instructions and results below apply only to earlier work.

<details>
<summary>Earlier revisions and original project documentation</summary>

## Earlier revision

**Electric Vehicle Battery Replacement: Investment Timing and Life Cycle Carbon Emissions**

[Download the earlier replication package](replication/EV_Battery_Final_Replication.zip) or [browse the analysis scripts and results](replication/revision/). The [replication instructions](replication/README.md) list the input sources, the two original laboratory files to acquire and the execution order. The package reproduces the duty curves, early replacement sensitivity, stationary storage break-even thresholds and energy-boundary checks.

## Original submission

Reproducibility package for the study:

**Electric Vehicle Battery Replacement as a Lifecycle Carbon Decision: Trajectory-Free Set Identification for First-Life Extension**

Repository: https://github.com/Sami6639/EV-Battery-Carbon-Replication

## Overview

This repository contains the computational workflow, provenance metadata, validation reports, environment specifications, and tests used to support a trajectory-free, state-conditioned lifecycle greenhouse-gas (GHG) comparison between:

- **C — Continue:** continued first-life use of the installed traction battery; and
- **R — Replace:** immediate traction-battery replacement in the **same BEV**.

The analysis does **not** infer a battery replacement age, time-to-state, or long-run degradation trajectory. Instead, it conditions the comparison on empirically admissible current battery states and evaluates policy-symmetric lifecycle-GHG bounds across matched vehicle-service and carbon contexts.

The core policy contrast is

\[
\Delta G = G_R - G_C,
\]

where positive values indicate lower lifecycle GHG for continued first-life use and negative values indicate lower lifecycle GHG for immediate replacement.

## Main scientific result

Within the implemented and source-supported domain:

- **567** admissible dual-state NMC battery states were evaluated.
- **3,402 / 3,402** primary state-context intervals were classified as **ROBUST CONTINUE**.
- The minimum primary lower lifecycle-GHG margin was approximately **5,464.41 kg CO2e**.
- **17,010 / 17,010** temporal state-context intervals across 2025–2045 remained **ROBUST CONTINUE**.
- The global temporal minimum lower margin was approximately **4,011.59 kg CO2e**.
- The maximum primary operational-carbon saving from replacement was approximately **3.1787 kg CO2e**.
- The primary manufacturing-intensity break-even threshold was approximately **0.0411 kg CO2e/kWh_pack**, compared with a minimum frozen prospective NMC811 manufacturing intensity of approximately **48.9176 kg CO2e/kWh_pack**.

These results are bounded to the implemented evidence architecture and should not be interpreted as a universal engineering rule against battery replacement.

## Methodological boundary

The repository implements a **trajectory-free** decision architecture. The following are intentionally **not** inferred:

- no real-world degradation trajectory;
- no time-to-state;
- no calendar-time assignment of battery state;
- no replacement-time optimization;
- no universal state-of-health retirement threshold;
- no complete aged-state engineering replacement rule.

Calendar year enters only as an exogenous grid-carbon, battery-manufacturing, and residual-service context.

## Repository structure

```text
EV-Battery-Carbon-Replication/
├── data/
│   └── metadata/              # Provenance, source manifests, source selections, contracts
├── docs/                      # Scientific validation, architecture, and decision reports
├── src/
│   ├── preprocessing/         # Canonical preprocessing and verification
│   ├── degradation/           # NMC dual-state degradation processing
│   ├── degradation_bridge/    # Historical bridge assessment code
│   ├── degradation_bridge_r3/ # Controlled bridge-revision code and audits
│   ├── vehicle_energy/        # FASTSim-based vehicle-energy translation
│   ├── lifecycle_inputs/      # Mobility, survival, grid, charging, manufacturing inputs
│   ├── lifecycle_accounting/  # P15/P16 accounting, bounds, classification, robustness
│   └── source_freeze/         # Source-artifact freeze utilities
├── tests/                     # Validation and regression tests
├── environment.yml            # Conda environment specification
├── requirements-lock.txt      # Pinned Python package versions
└── .gitignore
```

## Software environment

The frozen analysis environment is based on:

- **Python 3.11.15**
- **FASTSim 3.0.6**
- NumPy
- pandas
- SciPy
- PyArrow
- Matplotlib
- OpenPyXL
- PyYAML
- pytest

The exact environment is defined in `environment.yml` and `requirements-lock.txt`.

### Create the Conda environment

```bash
conda env create -f environment.yml
conda activate ev-battery-carbon
```

If the environment already exists:

```bash
conda env update -f environment.yml --prune
conda activate ev-battery-carbon
```

## Reproduction workflow

The computational workflow is organized sequentially rather than as a single black-box script.

### 1. Canonical preprocessing

Relevant modules are located in:

```text
src/preprocessing/
```

These scripts standardize source data, enforce schema and provenance rules, and generate canonical machine-readable inputs.

### 2. NMC battery-state construction

Relevant modules are located in:

```text
src/degradation/
```

The primary state representation preserves both:

- usable-capacity retention; and
- relative pulse resistance.

The primary resistance specification uses the validated **10-ms, 50% SOC, 25°C** domain. A separate **1-s** specification is retained for robustness.

### 3. Vehicle-energy translation

Relevant modules are located in:

```text
src/vehicle_energy/
```

FASTSim v3.0.6 is used to translate supported battery resistance states into vehicle-level battery-side energy consequences. Resistance percentages are **not** directly equated to energy-use percentages.

### 4. Lifecycle input architecture

Relevant modules are located in:

```text
src/lifecycle_inputs/
```

This stage constructs matched mobility, vehicle-survival, charging-efficiency, grid-carbon, and prospective battery-manufacturing contexts.

### 5. Lifecycle accounting and identified-set analysis

Relevant modules are located in:

```text
src/lifecycle_accounting/
```

The P15/P16 workflow implements:

- same-BEV continuation-versus-immediate-replacement accounting;
- policy-symmetric admissible endpoint sets;
- lower and upper lifecycle-GHG bounds;
- sign-based carbon classification;
- temporal context modulation;
- resistance-timescale robustness;
- mobility, mileage, survival, charging, regional-grid, and vehicle-age robustness;
- Cambium-2023 LRMER sensitivity;
- conditional/extreme physical stress tests; and
- manufacturing-intensity break-even analysis.

## Decision rule

For each matched context, the identified lifecycle-GHG interval is classified as:

\[
\text{ROBUST CONTINUE}
\quad \text{if} \quad
\underline{\Delta G} > 0,
\]

\[
\text{CARBON DECISION INDETERMINATE}
\quad \text{if} \quad
\underline{\Delta G} \le 0 \le \overline{\Delta G},
\]

and

\[
\text{ROBUST REPLACE}
\quad \text{if} \quad
\overline{\Delta G} < 0.
\]

No probabilistic interpretation is attached to these identified intervals.

## Tests

Regression and scientific-contract tests are located in `tests/`.

Where all required source artifacts are available locally, tests can be run with:

```bash
pytest -q
```

Some tests and pipeline stages depend on third-party source artifacts that are **not redistributed in this public repository**. Those stages require independent source acquisition before execution.

## Data provenance and third-party data

The repository is designed to preserve provenance without redistributing third-party raw data where licences or source terms do not permit redistribution.

Source metadata, source identifiers, acquisition records, selection documents, and processing lineage are stored under:

```text
data/metadata/
docs/
```

Important source families include:

- Luh & Blank (2024) NMC capacity and impedance ageing evidence;
- Schreiber et al. (2025) automotive NMC validation evidence;
- Volkswagen ID.3 multiscale evidence;
- FASTSim v3.0.6;
- 2022 NextGen NHTS;
- Greene & Leard (2024) vehicle survival;
- Cambium 2024 average grid-carbon pathways;
- Cambium-2023 LRMER sensitivity;
- Llamas-Orozco et al. (2023) prospective battery-manufacturing pathways; and
- Sevdari et al. (2023) charging-efficiency evidence.

Users should obtain any non-redistributed third-party data directly from the original providers and comply with the corresponding licences and terms of use.

## Important robustness boundaries

The following layers are **not** represented as completed numerical robustness analyses:

- Xu et al. (2022) as a separate manufacturing sensitivity; and
- recycling-credit sensitivity.

These sources are used for literature positioning and limitations, not as implemented numerical P16 result layers.

Aged-state power capability is also not resolved state by state. Therefore, the repository supports a lifecycle-GHG classification, **not** a complete engineering replacement recommendation.

## Reproducibility and provenance

The project uses:

- pinned software dependencies;
- deterministic processing;
- machine-readable intermediate artifacts;
- source manifests and metadata;
- schema and integrity checks;
- explicit evidence-role separation; and
- regression tests.

Scientific design decisions and validation history are documented in `docs/`.

## Associated manuscript

**Electric Vehicle Battery Replacement as a Lifecycle Carbon Decision: Trajectory-Free Set Identification for First-Life Extension**

Journal citation and DOI will be added here after publication.

## Citation

Until a publication DOI or archived software DOI is available, please cite the associated manuscript and this repository URL:

> Sami Küçükoğlu. *EV Battery Carbon Replication*.  
> https://github.com/Sami6639/EV-Battery-Carbon-Replication

For reproducible reporting, users are encouraged to record the exact Git commit hash used in their analysis.

## Funding

This research received no external funding.

## Conflict of Interest

The author declares no competing financial interests or personal relationships that could have appeared to influence the work reported in this paper.

## Licence and reuse

Third-party datasets remain subject to their original licences and terms of use.

No rights to third-party raw data are granted by this repository. Code reuse should follow the repository's `LICENSE` file if and when one is added.

## Contact

Questions concerning the replication workflow may be submitted through the repository's GitHub Issues page.

</details>
