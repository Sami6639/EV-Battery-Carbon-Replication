"""Conditional decision tests, run after decision_checks.py in both modes.

The sign convention is immediate minus delayed emissions, kg CO2e per
initial vehicle. All probabilities and delays varied here are assumptions.
"""
from pathlib import Path
from itertools import product
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'validation' / 'results'


def read(stem):
    return pd.read_csv(ROOT / (stem + '.csv'))


def write(stem, rows):
    frame = pd.DataFrame(rows)
    frame.to_csv(OUT / (stem + '.csv'), index=False, float_format='%.12g')
    return frame


K, L = 77.413145, 10729.496448
charger = read('validation/results/charging_impact').set_index('sample').loc['source_cells']
eta, demand = charger['median'], charger.battery_Wh_km
loss = read('inputs/fastsim').iloc[-1].fresh_storage_loss_kwh_per_km * 1000
x = read('inputs/pairs').sort_values(['cell_key', 'timestamp_s'])
cal = read('results/annual_factors').set_index('calendar_year')
surv = read('results/survival').set_index('years_after_conditioning')
grids = ['HighRECost', 'MidCase', 'LowRECost']


def screen(total=None, auxiliary=0):
    # The same auxiliary load applies to all packs. A fixed old-pack loss
    # replaces the pulse estimate. Only on-board energy draw affects range.
    a = x.loc[x.q <= .90].drop_duplicates('cell_key')
    assert len(a) == 185
    inc = loss * (a.r10_rel-1).clip(lower=0) if total is None else pd.Series(total, index=a.index)
    per_km = demand + auxiliary
    available = .9 * K * 1000 / 400
    start = a.q * available >= per_km + inc
    old = (a.q-.01) * available >= per_km + inc
    eligible = start & old & (.90*available >= per_km) & (.91*available >= per_km)
    row = dict(installed_Wh_km='pulse' if total is None else total,
               common_Wh_km=auxiliary, sample=len(a), pass_now=start.sum(),
               can_wait=eligible.sum(), max_total_increment_Wh_km=((a.q-.01)*available-demand).max())
    if not eligible.any():
        return row  # no feasible comparison is not zero saving
    all_bounds = []
    for label, curves in [('early', surv.columns.drop('planned')), ('planned', ['planned'])]:
        bounds = []
        for name, path, grid in product(curves, ['SDS','SPS'], grids):
            s1 = surv.loc[1, name]
            m = cal['NMC811_'+path]
            gross = K * (m.loc[2025] - s1*m.loc[2026])
            penalty = L * inc[eligible] * cal.loc[2025, grid] / (1000*eta)
            bounds.extend(gross - 9*.05*L*(1-s1) - penalty)
        assert len(bounds) == len(curves)*6*eligible.sum()
        row[label+'_min_kg'] = min(bounds)
        all_bounds.extend(bounds)
    row['combined_min_kg'] = min(all_bounds)
    return row


screening = write('joint_duty', [screen(), screen(auxiliary=5)] +
                  [screen(total=v) for v in [loss*5, 5, 6, 7, 11.37329544, 16.02151184]])
assert screening.can_wait.tolist() == [142,77,120,79,40,0,0,0]
assert screening.early_min_kg.iloc[:5].round(2).tolist() == [64.72,64.72,51.72,42.82,38.23]
assert screening.combined_min_kg.iloc[:5].round(2).tolist() == [42.03,42.03,29.02,20.12,15.54]
assert screening.early_min_kg.iloc[5:].isna().all()
r = screening.iloc[0]
assert np.isclose(r.early_min_kg, read('validation/results/scope_400').iloc[0].measured_min_kg)
# The override is common and independent. The paths coincide in the override
# branch, and remain as originally specified in the other branch.
critical = 1 - 50/r.early_min_kg
write('forced_at_inspection', [
    dict(probability=p, early_min_kg=(1-p)*r.early_min_kg,
         combined_min_kg=(1-p)*r.combined_min_kg, at_threshold=(p == critical))
    for p in (0,.1,critical,.25,.5,1)
])
assert np.isclose(.75*r.early_min_kg,48.542239985) and .2274 < critical < .2275

# Expected use, not an estimate of calendar lifetime. Compare a break-even
# distance to the maximum under the shape restriction in equation (6).
s1 = surv.loc[1,'width45']
travel = (K*(cal.loc[2025,'NMC811_SPS']-s1*cal.loc[2026,'NMC811_SPS'])
          - L*loss*.5*cal.loc[2025,'MidCase']/(1000*eta))
limit = 9*L*(1-s1)
assert abs(travel-218.167534411) < 1e-6 and abs(limit-2974.087839) < 1e-5
exposure = write('service_break_even', [
    dict(premium_g_km=b, before_substitution_kg=travel,
         equal_emissions_km=travel*1000/b, limit_km=limit,
         equal_emissions_months=12*travel*1000/(b*L), limit_months=12*limit/L,
         lower_bound_kg=travel-b*limit/1000)
    for b in (50,100,200)
])
assert exposure.lower_bound_kg.round(2).tolist() == [69.46,-79.24,-376.65]

# Begin with the full non-storage contrast (automotive credit included).
# When a release qualifies, only the credit in excess of its best other
# outlet is incremental. The two dates are commissioning deadlines.
fac = read('results/factorial')
a = fac[fac.alpha == 0].reset_index(drop=True)
assert len(a) == 16384
assert not a.duplicated(list(a.columns[:15])).any()


def timing(d, lead=0):
    h = np.where(d.curve=='planned',0.,1-s1)
    def added(t, q):
        output = 80*K*q*d.yield_
        assert np.all(output*2 <= 160*K)
        at = 2025+t
        def factor(key):
            return np.where(d.path=='SPS', cal.loc[at,key+'_SPS'], cal.loc[at,key+'_SDS'])
        grid = np.where(d.g=='HighRECost',cal.HighRECost.loc[at:at+5].sum(),
                        cal.LowRECost.loc[at:at+5].sum())
        storage = .5*6*output*factor('LFP')/d.N-d.processing-output*(1/d.eff-1/.9)*grid
        auto = K*factor('NMC811')*d.reuse*np.maximum(0,(q-.85)/.15)
        return np.maximum(0,storage-auto)
    if lead == 0:
        # A delayed policy releases its incumbent at year one whether the
        # vehicle exits or receives its scheduled replacement.
        u = d.net - added(0,.8)
        v = d.net + added(1,.8-d.k) - h*d.rho*added(1,1-d.k)
    else:
        # No ready stock, no additional fade or conversion emissions.
        # Only the original pack removed at inspection can meet year one.
        # Its retention is below the automotive threshold.
        assert lead == 1
        u, v = d.net, d.net-added(1,.8)
    wait, buy = (u < -50)&(v > 50), (u > 50)&(v < -50)
    return dict(lead_years=lead, pairs=len(d), sign_switches=(u*v < 0).sum(),
                wait_in_2026_beyond_50=wait.sum(), buy_in_2026_beyond_50=buy.sum(),
                beyond_50_eff85=((wait|buy)&(d.eff==.85)).sum(),
                beyond_50_eff90=((wait|buy)&(d.eff==.90)).sum())


pairs = write('commissioning_pairs',[timing(a),timing(a,1)])
assert pairs.sign_switches.tolist() == [4022,3240]
assert pairs.wait_in_2026_beyond_50.tolist() == [3438,0]
assert pairs.buy_in_2026_beyond_50.tolist() == [0,1956]
assert pairs.sign_switches.iloc[0] == read('validation/results/paired_intake').opposite.iloc[-1]
low = a.loc[a.N==1280].copy()
assert np.array_equal(low.net.values,a.loc[a.N==4800].net.values)
lifetime = write('commissioning_life', [
    dict(lifetime_kWh_per_kWh=n, **timing(low.assign(N=n))) for n in (1280,1600,1920,4800)
])
assert lifetime.wait_in_2026_beyond_50.tolist() == [3390,2499,1712,48]
assert lifetime.sign_switches.iloc[[0,3]].sum() == 4022


# Direct calculation of the single Table 5 example under both lead times.
def net_credit(y, q):
    return .5*6*80*K*q*cal.loc[y,'LFP_SPS']/1600-100


example = write('commissioning_example',[
    dict(lead_years=0, only_2025_kg=travel-net_credit(2025,.8),
         only_2026_kg=travel+net_credit(2026,.78)-(1-s1)*net_credit(2026,.98)),
    dict(lead_years=1, only_2025_kg=travel, only_2026_kg=travel-net_credit(2026,.8))
])
assert np.allclose(example.iloc[0,1:],read('validation/results/horizon_examples').base_kg.iloc[1:],
                   rtol=0,atol=1e-6)
assert example.iloc[1,1:].round(2).tolist() == [218.17,-168.38]
print('Verified duty, compulsory purchase, service thresholds, delivery timing and lifetime.')
