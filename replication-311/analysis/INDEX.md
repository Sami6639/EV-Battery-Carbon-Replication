# Results and sources

The directory names below are relative to the analysis root. Equal weights define a scenario design. These frequencies do not estimate fleet shares. In the tables, positive kilograms of carbon dioxide equivalent favour a delay.

## Results used in the article and supporting information

- [Feasibility by usable share of nominal energy](inference/usable_energy.csv) and [calculation](usable_energy.py). The same 185 histories are used throughout. The sample of histories eligible for both dates changes as the energy window changes.
- [Incumbent and successor eligibility](validation/results/gate_400.csv), [matched carbon bounds](validation/results/scope_400.csv), [ten-year route boundary](validation/results/route_boundary.csv) and [common and incumbent-only energy losses](validation/results/joint_duty.csv).
- [Charging measurement reconciliation](validation/results/charging_impact.csv), [three demand references and pulse multipliers](results/energy_screen.csv), [pulse durations](results/pulse_checks.csv) and [operating penalties](validation/results/loss_comparison.csv).
- [Compulsory purchase at inspection](validation/results/forced_at_inspection.csv), [durations of protection](results/duration.csv) and [delayed onset](validation/results/withdrawal_diagnostics.csv).
- [Alternative automotive credit](results/matched_storage.csv), [stationary conversion balance](validation/results/conversion_balance.csv) and [reference round-trip efficiency](validation/results/reference_summary.csv).

## S1. Equal travel and withdrawal

The [derivation](BOUNDS.md) extends equations (3), (6) and (7). [Risk profiles](validation/results/withdrawal_diagnostics.csv) include a delayed-onset exception. The 400 km comparison links [cell cases](validation/results/measured_400km.csv) to the first year of feasible service under one percentage point of annual loss. [Table 3](tables/Table_3.csv) uses 201 km and common withdrawal. The [decomposition](results/decomposition.csv) separates production and operation.

## S2. Energy margins and field comparisons

[Cell histories](inputs/pairs.csv), [charging audit](checks/charging_measurements.csv), [route thresholds](results/route_summary.csv), [Table 2A](tables/Table_2.csv), [Table 2B](tables/Table_2B.csv), [alternative charging weights](validation/results/route_charging.csv), [route overlap](validation/results/route_overlap.csv), [field checks](field_checks/README.md), [season estimates](field_checks/results/vehicle_profiles.csv) and [membership](additional/profile_membership.csv). Table 2A counts repeated observations. Panel B compares the selected histories seen at all three inspection cutoffs. Tests in verify_findings.py include the checks on measurement and selection.

## S3. Sensitivity to energy and service assumptions

[Published inputs and interpolation](results/annual_factors.csv), [survival](results/survival.csv), [Table 1](tables/Table_1.csv), [loss by schedule](validation/results/loss_by_schedule.csv), [joint bounds](validation/results/bounds_summary.csv), [service and loss checks](validation/results/), [road load alternatives](results/) and [discharge tests](field_checks/results/pack_retention.csv).

## S4. Storage timing and operational tolerance

[Table 4](tables/Table_4.csv), [Table 5A](tables/Table_5.csv), [Table 5B](tables/Table_5B.csv), [dated procurement](validation/results/commissioning_example.csv), [energy accounting](validation/results/service_audit.csv), [conversion](validation/results/conversion_load.csv), [reference life](validation/results/commissioning_life.csv), [AC and DC boundaries](validation/results/grid_boundary.csv) and [variance shares](results/factor_effects.csv). Table 5B first fixes delivery in 2025 and then in 2026. Holding permits the earlier release to wait without carrying losses. Each release is credited once.

## Additional calculations

- [Protective effects by pack age, including overlapping grids of profiles](inference/age_profiles.csv)
- [Four withdrawal profiles preserving positive high-mileage bounds under Sustainable Development](inference/bounds_by_scenario.csv)
- [Classification accuracy and forecast errors by selection rule](inference/classification_forecast.csv)
- [Comparisons with common risks and admissible protection](inference/common_and_bounded.csv)
- [Critical relative risk reductions and limiting schedules](inference/conditional_cutoffs.csv)
- [Matched delivery, preparation and holding contrasts at three tolerances](inference/delivery_checks.csv)
- [Table 5B with and without inventory](inference/example_2026.csv)
- [Table 2B eligibility under fixed membership and savings among 105 histories](inference/fixed_sets.csv)
- [Follow-up of 142 eligible cells and the ten additional initial passes](inference/followup.csv)
- [Censoring bounds by laboratory subgroup](inference/followup_90_lab_days.csv)
- [Joint assumptions supporting a strong reversal under holding](inference/holding_support.csv)
- [Full transition counts under extended exit risks](inference/horizon_changes.csv)
- [Composition and negative increment check at inspection](inference/landmarks.csv)
- [Matched effects by withdrawal and manufacturing profile](inference/matched_by_profile.csv)
- [Withdrawal protection caps and band counts](inference/matched_policy.csv)
- [Three forecasting rules and absolute errors in 2021](inference/next_season.csv)
- [Displacement alone with recurring intake](inference/recurring_displacement.csv)
- [Overlap of the groups eligible at three inspection dates](inference/same_history.csv)
- [Planned retention versus six early-exit scenarios](inference/scope.csv)
- [Alternative filters using the same vehicles](inference/seasonal_checks.csv)
- [Separate preparation and procurement comparisons by efficiency, conversion and output](inference/storage.csv)
- [Limiting successor loss rate and range](inference/successor.csv)
- [One-vehicle-out screen and membership agreement](inference/vehicles.csv)
- [Per-point response to the baseline withdrawal risk by production path](inference/withdrawal_mechanism.csv)

## Input provenance

- [Luh and Blank](https://doi.org/10.1038/s41597-024-03831-x). [Preparation manifest](prepare/sources.json) gives dates, filenames and digests. Recoveries between observation dates are not observed.
- [BatICM](https://github.com/BatICM/battery-charging-data-of-on-road-electric-vehicles/commit/36fef4bd99f626561e2d138a40ccff3d1f3ddfc2). The 2023 dataset and README clarification dated 31 March 2025 serve different purposes. Lu's independent vehicle panel is documented in the source manifest.
- [TUM](https://doi.org/10.14459/2022mp1656314), 21 April 2022, measurement record for the ID.3. The driving-cycle DOI ending in 6313 is distinct. [DTU Data](https://doi.org/10.11583/DTU.25425262.v1), Kristian Sevdari, 18 March 2024. The three workbooks and the source paper are documented in [the charging folder](charger/).
- [Meng, production data](https://doi.org/10.6084/m9.figshare.23454449.v2) supplies manufacturing values for interpolation. [Cambium 2024](https://scenarioviewer.nlr.gov/), Annual GEA file 69141, retrieved 20 August 2026, project 5c7bef16-7e38-4094-92ce-8b03dfa93380. The analysis combines aer_load_co2e with enduse_load for 18 regions from Cambium24_allScenarios_annual_gea.csv. [Original transformation](https://github.com/Sami6639/EV-Battery-Carbon-Replication/blob/6bc81f0879cf8c12908c67111cfbd0d86716e5af/src/lifecycle_inputs/p14_pipeline.py).
- [Greene and Leard, Table 1](https://doi.org/10.1016/j.tra.2024.103982) gives 16.1 years for passenger cars in 2020 and the pooled annual trend of 0.67%. The assumed 2025 median compounds the latter for five years. Three logistic scales are scenario choices. Planned retention has no withdrawal before the travel obligation ends.
