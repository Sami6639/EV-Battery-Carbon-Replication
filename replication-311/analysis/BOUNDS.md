# Bounds on substitute travel and the timing of storage procurement

All results are conditional on the indicated model and common service. No vehicle-level causal effect is estimated. Run the [rebuild](README.md) to regenerate [the diagnostic files](inference/).

## What assumption is required for the bound?

Let A and B denote the probabilities that the original vehicle is still active at the start of a given year under purchase now and purchase after one year. Both strategies substitute equivalent travel after withdrawal. Let hₜ be the same baseline conditional withdrawal risk at elapsed year t for both strategies. A replacement of age a multiplies this risk by mₐ. The two strategies use the same multipliers by pack age. Assume 0 ≤ c ≤ m₀ ≤ m₁ ≤ … ≤ 1. Thus the maximum relative risk reduction allowed at any age is 1 − c. It is an assumption about the relative conditional risk, not an absolute change in percentage points.

In the first year the survival gap is D₁ = (1 − m₀)h₀ ≤ (1 − c)h₀. Thereafter Dₜ = Aₜ − Bₜ satisfies

$$
D_{t+1}=(1-h_t m_t)D_t-h_t(m_t-m_{t-1})B_t,\quad t\geq 1.
$$

Since the second term is nonpositive, the positive part of the gap is at most the previous positive part multiplied by 1 − c hₜ. Repeated substitution gives an upper bound on the gap at the start of each of the nine remaining travel years. The constant profile mₐ = c attains all the bounds together. Summing the gaps, multiplying by annual travel and deducting the nonnegative substitute premium times this maximum distance gives the lowest saving in this class. For c = 0, the result reduces to equation (6). This proof requires an immediate, weakly diminishing effect on the relative risk scale. It does not cover a delayed onset, different protection functions under the two policies, selective forced purchases or other unmodelled differences.

The 400 km decision uses 2025, a one-year delay, one percentage point of annual capacity loss, equal travel for ten years, pulse losses and an extra 50 g CO₂e/km. The calculation excludes compulsory purchase, reuse, differential recycling and additional loss differences between successors. There are 142 eligible cell histories, six early-exit profiles, two production paths and three grids. Every annual mileage therefore has 5,112 comparisons. The 852 planned-retention cases are a separate addition. The worst-case thresholds of approximately 66.38%, 82.48% and 96.10% at 19,312 km/year apply to the six-profile comparison at +50, 0 and −50 kg CO₂e respectively. Thresholds solve the equalities before rounding. The minimum can switch between profiles. When planned retention is included, the 41.21 kg minimum for that group prevents an overall +50 kg guarantee even with no protection. The zero crossing remains unchanged.

A negative minimum leaves the policy open. For the same 3,408 combinations that have negative savings under zero post-installation withdrawal risk, no protection gives positive savings. Under maximal protection only 852 of these cases have savings below −50 kg. They involve the Stated Policies pathway with the 5.5-year US scale or the 15-month British exit definition, each contributing 142 × 3 cases. They are scenarios, not estimates of how often a policy would be preferable. The analytical argument covers the continuum. The 1,716 discrete profile checks test implementation, and the 10,224 unrestricted bounds were matched to the matched 400 km comparisons within 0.000001 kg.

## Storage checks

In the recurring 201 km design the 32,768 combinations were paired by all inputs other than displacement. The sign changed in 414 of 16,384 pairs. With ±50 kg, both observations remained inside the band for 332 pairs and one remained inside for 82. No pair crossed both limits. At ±25 kg, 66 pairs did so. The tolerance is a decision convention, not a confidence interval.

In a separate set of 16,384 paired comparisons with displacement fixed at one half, the delivery year and preparation time are two distinct inputs. For fixed 2026 delivery, an additional sensitivity allows the 2025 pack to be held until 2026 with no extra deterioration or carrying emissions. Storage credits are valued at commissioning. The recovered pack starts at 80% retention, below the automotive credit threshold. The zero-preparation immediate strategy may then use this pack in addition to any other qualifying release. Even with two releases, annual delivered energy fits within the common divisible demand. This is checked in each row. The one-year preparation case is unchanged. Each pack earns only the incremental benefit above its best alternative. No stock before inspection is assumed.

The new alternative changes the illustrative ready-to-use saving from +577.27 to +190.73 kg CO₂e. One year of preparation still gives −168.38 kg. The change in the gross contrast is the 386.54 kg net credit that a stored pack can earn at 2026 commissioning. The 1,904 clear switches under free holding are all within the 90% recovered-efficiency and 1,280 kWh/kWh lifetime-output settings. At 100 and 300 kg conversion they split into 1,262 and 642. The separate 598 kg stress test uses 8,192 pairs. Actual inventory costs, degradation, demand indivisibility and market availability are not observed.

## Output guide

- matched_policy.csv and matched_by_profile.csv compare constant multipliers. A multiplier of one means no effect. Zero means prevention of all post-installation withdrawals.
- conditional_cutoffs.csv and age_profiles.csv provide model cutoffs and implementation checks. The tests include overlapping subfamilies.
- followup.csv and seasonal_checks.csv distinguish samples, laboratory follow-up and prediction.
- recurring_displacement.csv isolates changes in the displacement fraction.
- delivery_checks.csv, example_2026.csv and holding_support.csv compare deadlines, preparation and holding. Positive values favour deferral.

## Response to a change in first-year withdrawal risk

For a fixed eligible cell, mileage, grid and production path, vary only the baseline withdrawal schedule. For a one-percentage-point increase in the first-year risk, the expected production saving in equation (3) rises by one hundredth of the 2026 pack burden. Under complete protection, the worst substitute cost rises by one hundredth of nine years of travel times the unit premium in equation (6). The difference describes that scenario. Equation (7) selects the smallest result across scenarios and the minimising profile can change.

For 142 cells, 3 grids, 2 production pathways, 2 distances and 15 pairs of schedules per group, [25,560 paired checks](inference/withdrawal_mechanism.csv) confirm this relation. These comparisons reuse the same underlying cells. They supply no independent observations of survival. See the [common ranking and its changes](inference/common_and_bounded.csv).
