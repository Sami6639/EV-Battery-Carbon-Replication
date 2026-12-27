"""Matched checks of the 400 km screen, storage order and year-ten exit rule.

Run through rebuild.py, after extensions.py. All amounts are kg CO2e per
initial vehicle unless a column gives another unit. Positive favours waiting.
"""
from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd

root = Path(__file__).resolve().parent
dest = root / "validation" / "results"


def read(name):
    return pd.read_csv(root / (name + ".csv"))


def save(name, rows):
    pd.DataFrame(rows).to_csv(dest / (name + ".csv"), index=False,
                              float_format="%.10g", lineterminator="\n")


K = 77.413145
L = 10729.496448
eta = read("checks/charging_measurements").Efficiency.median() / 100
e = .270072194 * eta / 1.609344
loss = read("inputs/fastsim").fresh_storage_loss_kwh_per_km.iloc[-1]
cal = read("results/annual_factors")
survival = read("results/survival")
assert cal.calendar_year.iloc[:16].tolist() == list(range(2025, 2041))

# First encounter with retention <= 90%. The first-year charge requirement
# and both successor checks must hold. A common load affects both policies.
pairs = read("inputs/pairs").sort_values("timestamp_s")
cells = pairs.loc[pairs.q <= .90].drop_duplicates("cell_key").copy()
cells["extra"] = loss * (cells.r10_rel - 1).clip(lower=0)
assert len(cells) == 185
gates = []
for rate, aux in product([.01, .015, .02], [0, 1, 5]):
    total = e + aux / 1000
    new_now = .9 * K * (1 - 10 * rate) / total
    new_later = .9 * K * (1 - 9 * rate) / total
    for source in ("measured", "fresh"):
        penalty = cells.extra if source == "measured" else 0.
        passed = .9 * K * (cells.q - rate) >= 400 * (total + penalty)
        feasible = passed & (new_now >= 400) & (new_later >= 400)
        gates.append(dict(decline_pp=rate * 100, auxiliary_Wh_km=aux,
                          resistance=source, states=len(cells),
                          original_pass=int(passed.sum()), new_now_km=new_now,
                          new_later_km=new_later, both_policies=int(feasible.sum())))
        if rate == .01 and aux == 0 and source == "measured":
            eligible = cells[feasible]
assert [x["both_policies"] for x in gates[:6:2]] == [142, 138, 77]
assert gates[1]["both_policies"] == 143
assert gates[6]["original_pass"] == 138 and gates[6]["both_policies"] == 0
save("gate_400", gates)

# Hold the 142 eligible states fixed for the carbon comparison. Add the
# planned profile separately. The premium threshold uses unrounded distances.
summary = []
benchmark = read("validation/results/measured_400km")
assert len(benchmark) == 10224
for annual in (L, 19312.128):
    rows = []
    for curve, path, grid in product(survival.columns[1:], ["SPS", "SDS"],
                                    ["HighRECost", "LowRECost", "MidCase"]):
        s1 = survival[curve].iloc[1]
        production = cal["NMC811_" + path]
        saving = K * (production.iloc[0] - s1 * production.iloc[1])
        operating = annual * eligible.extra * cal[grid].iloc[0] / eta
        km = 9 * annual * (1 - s1)
        rows.append(pd.DataFrame(dict(cell=eligible.cell_key, curve=curve,
                    pathway=path, grid=grid, km=km, measured=saving-operating-.05*km,
                    fresh=saving-.05*km)))
    all_rows = pd.concat(rows, ignore_index=True)
    early = all_rows[all_rows.curve != "planned"]
    ref = benchmark[benchmark.km_per_year == annual]
    merged = early.merge(ref, on=["cell", "curve", "pathway", "grid"], validate="1:1")
    assert len(merged) == len(early) == 5112
    assert (merged.measured - merged.lower_bound_kg).abs().max() < 1e-8
    for label, data in [("early_exit", early), ("planned", all_rows[all_rows.km == 0]),
                        ("combined", all_rows)]:
        a, b = data.measured, data.fresh
        out = dict(annual_km=annual, scope=label, cells=len(eligible), pairs=len(data),
                   measured_min_kg=a.min(), fresh_min_kg=b.min(),
                   positive=(a > 0).sum(), above_50=(a > 50).sum(),
                   sign_changes=(a*b < 0).sum(), max_operating_kg=(b-a).max())
        for margin in (0, 50):
            # If planned service is already below target, no nonnegative
            # premium makes the entire design exceed the target.
            pos = data.km > 0
            cap = ((a[pos] - margin) * 1000 / data.km[pos] + 50).min()
            out[f"premium_at_{margin}_g_km"] = (cap if pos.any() and
                (a[~pos] > margin).all() else np.nan)
        summary.append(out)
assert [round(r["measured_min_kg"], 2) for r in summary] == [64.72,42.03,42.03,-64.90,41.21,-64.90]
assert round(summary[0]["fresh_min_kg"], 2) == 65.74 and all(r["sign_changes"] == 0 for r in summary)
save("scope_400", summary)

# Pair like cases across efficiencies rather than comparing marginal counts.
cases = read("validation/results/intake_2025")
paired = cases.pivot(index=["fade", "conversion_kg", "N"], columns="efficiency",
                     values="waiting_saving_kg")[[.88, .89]].reset_index()
paired.columns = ["fade", "conversion_kg", "N", "kg_88", "kg_89"]
paired["switch"] = paired.kg_88 * paired.kg_89 < 0
paired["opposite_beyond_50"] = paired.switch & (paired.kg_88.abs() > 50) & (paired.kg_89.abs() > 50)
assert (len(paired), paired.switch.sum(), paired.opposite_beyond_50.sum()) == (16, 2, 1)
save("efficiency_pairs", paired)

# Reconstruct both policies from annual conditional probabilities. A forced
# exit at year ten releases every remaining pack. Under continued hazards,
# vehicles active after year ten supply no release, resale or recycling flow.
def policy(f, d, force_exit, window="all"):
    def production(chemistry, t):
        return K * np.where(f.path == "SPS", cal.loc[t, chemistry+"_SPS"],
                            cal.loc[t, chemistry+"_SDS"])

    def grid(t):
        return np.select([f.g == "HighRECost", f.g == "LowRECost"],
                         [cal.loc[t, "HighRECost"], cal.loc[t, "LowRECost"]],
                         default=cal.loc[t, "MidCase"])

    delivered = np.zeros((16, len(f)))

    def release(t, q, weight):
        flow = 80 * K * q * f.yield_
        station = (6 * flow * f.alpha * production("LFP", t) / (K * f.N)
                   - f.processing - flow * (1/f.eff - 1/.9) * sum(grid(t+i) for i in range(6)))
        if window != "all" and t != window:
            station = station * 0
        auto = production("NMC811", t) * f.reuse * np.maximum(0, (q-.85)/.15)
        delivered[t:t+6] += np.asarray(flow * weight * (station > auto))
        return weight * (f.recycle - np.maximum(auto, station))

    s = survival.width45.to_numpy()
    risk = 1 - s[1:] / s[:-1]
    prob = np.ones(len(f))
    value = np.zeros(len(f))
    for t in range(10):
        if t == d:
            value += prob * production("NMC811", t) + release(t, .8 - f.k*t, prob)
        if t < d:
            value += prob * f.annual * f.pen / 1000 * grid(t) / eta
        value += (1-prob) * f.annual * f.b / 1000
        assert np.allclose(prob*f.annual + (1-prob)*f.annual, f.annual, rtol=0, atol=1e-8)
        hazard = np.where(f.curve == "planned", 0., risk[t]) * (f.rho if t >= d else 1.)
        if t == 9 and force_exit:
            hazard = 1.
        q = 1 - f.k*(t+1-d) if t >= d else .8 - f.k*(t+1)
        value += release(t+1, q, prob*hazard)
        prob = prob * (1-hazard)
    reference = 160*K - delivered
    assert reference.min() >= 0 and delivered.min() >= 0
    assert np.allclose(reference + delivered, 160*K, rtol=0, atol=1e-8)
    return value


def contrast(f, forced, window="all"):
    return policy(f, 0, forced, window) - policy(f, 1, forced, window)


f = read("results/factorial")
assert len(f) == 32768 and set(f.curve) == {"planned", "width45"}
base = contrast(f, True)
alternative = contrast(f, False)
assert np.max(abs(f.net - base)) < 1e-6


# Independent check: remove the year-ten net credits of survivors from
# the distributed contrasts. The stationary balancing system covers gaps.
def survivor_credit(j):
    s = survival.width45.to_numpy()
    h = 1 - s[1:] / s[:-1]
    surv = np.prod([1 - np.where(f.curve == "planned", 0., h[t])
                    * np.where(t < j, 1., f.rho) for t in range(10)], axis=0)
    q = 1 - (10-j)*f.k
    output = 80*K*q*f.yield_
    grids = np.where(f.g == "HighRECost", cal.HighRECost[10:16].sum(), cal.LowRECost[10:16].sum())
    storage = (6*output*f.alpha*np.where(f.path == "SPS", cal.LFP_SPS[10], cal.LFP_SDS[10])/f.N
               - f.processing - output*grids*(1/f.eff - 1/.9))
    auto = f.reuse*K*np.where(f.path == "SPS", cal.NMC811_SPS[10], cal.NMC811_SDS[10])*np.maximum(0,(q-.85)/.15)
    return surv*(np.maximum(storage, auto)-f.recycle)


assert np.max(abs(f.net + survivor_credit(0) - survivor_credit(1) - alternative)) < 1e-6
def classify(x):
    return np.select([x > 50, x < -50], ["wait", "buy"], default="within")


changes = pd.DataFrame(dict(factorial_row=np.arange(1, len(f)+1), base_kg=base,
                            alternative_kg=alternative, base=classify(base),
                            continued=classify(alternative), switch=base*alternative < 0))
changes["opposite_beyond_50"] = changes.switch & (abs(base)>50) & (abs(alternative)>50)
assert changes.switch.sum() == 687 and not changes.opposite_beyond_50.any()
assert (changes.continued == "within").sum() == 8746
save("horizon_pairs", changes)
flows = changes.groupby(["base", "continued"], as_index=False).agg(
    pairs=("switch", "size"), sign_changes=("switch", "sum"),
    opposite_beyond_50=("opposite_beyond_50", "sum"))
save("horizon_transitions", flows)

# Table 5 reference parameters. No alternative car credit or recycling charge.
example = pd.DataFrame([dict(curve="width45", path="SPS", g="MidCase", annual=L,
    rho=1., b=0., pen=loss*500, k=.02, N=1600, eff=.9, processing=100,
    alpha=.5, reuse=0., yield_=1., recycle=0.)])
dated = read("results/dated_orders").query("y==2025 and N==1600 and processing==100 and eff==.90 and fade==0")
checks = []
for key, window in [("all","all"), ("now",0), ("next",1)]:
    old = contrast(example, True, window)[0]
    new = contrast(example, False, window)[0]
    assert abs(old - dated[dated.window == key].half.item()) < 1e-6
    if key != "all":
        assert abs(old-new) < 1e-6
    checks.append(dict(intake=key, base_kg=old, continued_kg=new))
save("horizon_examples", checks)
print("Matched 400 km eligibility, six and seven schedules, 16 storage pairs and 32,768 year-ten comparisons.")
