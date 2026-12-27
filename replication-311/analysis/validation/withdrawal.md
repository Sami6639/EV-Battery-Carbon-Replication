# How much extra travel can an earlier battery purchase preserve?

## Question and scope

Equation (8) bounds the effect of an unknown response on an emissions comparison. It does not estimate how a purchase changes withdrawal in any fleet. The alternatives are immediate replacement and one year of deferral, with a purchase at year one only if the vehicle remains active. Both deliver the same ten years of travel (age eight at inspection). Each active car covers L = 10,729.496448 km per year. A substitute supplies any shortfall at an extra b kg CO₂e/km. The 201 km assignment is feasible under both alternatives. Only the original pack incurs incremental demand during the first year. There is no compulsory early intervention, reuse, differential recycling or age-dependent successor penalty. Year-end withdrawal precedes the next purchase. Travel is governed by start-of-year survival.

## Proof

Write h(t) for the baseline annual withdrawal risk given survival to year t. Installation multiplies it by m(a) in [0,1] at pack age a in whole years. The same schedule applies at either installation date, and m(a) is nondecreasing with pack age. Thus a protective effect may persist, fade or expire. An unprotected vehicle has multiplier one. The restriction concerns the conditional risks used by the model.

Let u(t) and v(t) denote probabilities of being in service at the start of year t under immediate and deferred purchase. Both equal one initially. With S₁ = 1 − h(0), the first gap u(1) − v(1) is h(0)[1 − m(0)] ≤ 1 − S₁. From t = 1 the earlier installation is one year older. Its conditional probability of remaining active, a(t) = 1 − h(t)m(t), is at most c(t) = 1 − h(t)m(t−1). Consequently

    u(t+1) − v(t+1) = a(t)[u(t) − v(t)] + [a(t) − c(t)]v(t)
                       ≤ max(0, u(t) − v(t)) ≤ 1 − S₁.

The gap can be negative. Induction bounds its positive part in each of the T − 1 remaining years. The additional expected substitute distance under delay is X = L times the sum of u(t) − v(t) over t = 0,...,T−1. Hence X ≤ X_max = (T−1)L(1−S₁). Setting m(a) = 0 at every age attains the upper bound. A nonnegative premium gives the sharp lower bound for the saving from waiting

    G₀ − G₁ = ΔG₁ − bX ≥ ΔG₁ − bX_max.

Here ΔG₁ is the common-withdrawal contrast before reuse from equation (4) at one year. The delayed purchase probability remains S₁ and neither policy changes the first year's travel. The upper bound on distance is per initial vehicle in expectation. It is not the remaining travel of a single vehicle.

## Numerical checks

- [Settings](results/withdrawal_bounds.csv) contain 6 early-exit schedules × 2 manufacturing pathways × 3 grids × 3 resistance ratios, plus 18 separate planned-service cases. All start in 2025. Premiums of 50, 100 and 200 g/km are converted to kg/km. Lower bounds are conditional on the other inputs.
- [Summary](results/withdrawal_summary.csv) gives each schedule's smallest and largest lower bound at 50 g/km. All 108 early-exit settings exceed +50 kg. The minimum is 62.94 kg. Under planned service X is zero, and 9 of 18 settings fall inside ±50 kg. The band is a decision tolerance. Counts are design counts.
- In the central illustration (width45, SPS, MidCase, r = 1.5), X_max is 2,974.09 km and ΔG₁ is 218.17 kg. The lower bounds are +69.46, −79.24 and −376.65 kg. A negative lower bound permits a reversal. The zero-effect case still gives +218.17 kg.
- [Diagnostics](results/withdrawal_diagnostics.csv) enumerate 101 constant multipliers from zero to one in steps of 0.01, lasting one through ten years, for each of the seven schedules. The proof covers all common nondecreasing profiles. These 7,070 checks test implementation. The final two columns use a separate out-of-class example, m(0) = 1 and m(a) = 0 thereafter. Protection beginning a year late can violate the bound. The example is excluded from the 108 settings.

Run the normal rebuild to reproduce these tables. The input calculations and the comparison with the existing matched-distance model are in [audit.py](audit.py).

## Conditional use at 400 km

The proof also holds for a cell whose original pack passes for one further year and whose successors satisfy both schedules. Only the first-year energy term in ΔG₁ changes with the measured resistance. Exclude ineligible states before evaluating the minimum. In [the extension](../extensions.py), each qualifying state is paired with every schedule, production path and grid. The count is the number of comparisons, with repeated use of the same states. [Results](results/bounds_summary.csv) give the minima for each distance and year separately. A longer annual distance scales both terms involving travel while the imposed annual capacity loss stays fixed.
