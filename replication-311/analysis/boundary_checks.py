"""Separate the storage, route and withdrawal boundaries of the one-year decision."""
from pathlib import Path
from itertools import product
import numpy as np
import pandas as pd

root = Path(__file__).resolve().parent
def read(path):
    return pd.read_csv(root/(path+'.csv'))
def save(name, data):
    frame = pd.DataFrame(data)
    frame.to_csv(root/'validation/results'/(name+'.csv'), index=False, float_format='%.12g')
    return frame

capacity = 77.413145
km = 10729.496448
chargers = read('checks/charging_measurements')
eta = chargers.Efficiency.median()/100
pulse = read('inputs/fastsim').fresh_storage_loss_kwh_per_km.iloc[-1]
calendar = read('results/annual_factors').set_index('calendar_year')
survival = read('results/survival').iloc[1, 1:]
s1 = survival.width45
power = calendar.loc[2025:2030, 'MidCase'].to_numpy()
travel = (capacity*(calendar.NMC811_SPS[2025] - s1*calendar.NMC811_SPS[2026])
          - km*pulse*.5*power[0]/eta)
assert abs(travel-218.167534411)<1e-6

# The reference pack differs in design, chemistry and conversion work.
# Proportional scaling is a stress test, not a calibration or upper limit.
scaled = 88.1*capacity/11.4
fac = read('results/factorial')
# At alpha=0 no storage earns credit in the factorial. Other outlets, travel
# and recycling are already in 'net'. Keep one copy of the 13 other factors.
x = fac.loc[(fac.alpha==0) & (fac.processing==100)].reset_index(drop=True)
keys = [k for k in fac.columns[:15] if k not in ('alpha','processing')]
assert len(keys)==13 and not x.duplicated(keys).any() and len(x)==8192
base = fac.loc[(fac.alpha==0) & (fac.processing==300)].reset_index(drop=True)
pd.testing.assert_frame_equal(base[keys+['net']], x[keys+['net']])

def extra_credit(year, q, load):
    energy = 80*capacity*q*x.yield_
    def factor(chem):
        return np.where(x.path=='SPS', calendar.loc[year,chem+'_SPS'],
                        calendar.loc[year,chem+'_SDS'])
    grid = np.where(x.g=='HighRECost', calendar.HighRECost.loc[year:year+5].sum(),
                    calendar.LowRECost.loc[year:year+5].sum())
    store = .5*6*energy*factor('LFP')/x.N - load - energy*grid*(1/x.eff-1/.9)
    resale = x.reuse*capacity*factor('NMC811')*np.maximum(0, (q-.85)/.15)
    return np.maximum(0, store-resale)

out = []
for f in (100, 300, scaled):
    # In 2026 the old pack is released under deferral even on vehicle exit.
    # Under immediate purchase the successor is available only on first exit.
    prob = np.where(x.curve=='planned',0.,1-s1)*x.rho
    u = x.net-extra_credit(2025,.8,f)
    v = x.net+extra_credit(2026,.8-x.k,f)-prob*extra_credit(2026,1-x.k,f)
    out.append(dict(conversion_kg=f, scaled_stress=f==scaled, pairs=len(x),
                    sign_switches=(u*v<0).sum(),
                    wait_2026_beyond_50=((u < -50)&(v > 50)).sum(),
                    buy_2026_beyond_50=((u > 50)&(v < -50)).sum()))
a=save('conversion_load',out)
assert a.sign_switches.tolist()==[2372,1650,48]
assert a.wait_2026_beyond_50.tolist()==[2088,1350,0] and a.buy_2026_beyond_50.sum()==0
baseline=read('validation/results/commissioning_pairs').iloc[0]
assert a.sign_switches.iloc[:2].sum()==baseline.sign_switches
assert a.wait_2026_beyond_50.iloc[:2].sum()==baseline.wait_in_2026_beyond_50

# Table 5, half displacement. Choose no storage when its net credit is negative.
gross=.5*6*80*capacity*.8*calendar.LFP_SPS[2025]/1600
zero=gross-travel
def margin(f):
    return travel-max(0,gross-f)
bal=save('conversion_balance',[
    dict(conversion_kg=f, avoided_kg=gross, travel_kg=travel, net_credit_kg=max(0,gross-f),
         waiting_saving_kg=margin(f), classification='within' if abs(margin(f))<=50+1e-8
         else ('wait' if margin(f)>0 else 'replace'))
    for f in (100, zero-50, zero, 300, zero+50, gross, scaled)])
assert np.allclose(bal.waiting_saving_kg.iloc[:6],
                   read('validation/results/conversion_threshold').delay_net_kg,atol=1e-6,rtol=0)
assert np.isclose(bal.waiting_saving_kg.iloc[-1],travel)

# PNNL-33283 Table 4.4, 2021 LFP. Keep delivered output fixed. A common
# multiplicative AC conversion factor scales both DC round-trip efficiencies.
# No conversion term is added twice. This is an illustrative system boundary.
ac=.8259/.8955
rows=[]
for factor,reference,old in product((1.,ac),(.90,.8955),(.88,.89,.90)):
    extra=80*capacity*.8*power.sum()*(1/(old*factor)-1/(reference*factor))
    delta=travel-max(0,gross-100-extra)
    rows.append(dict(common_factor=factor,reference_dc=reference,recovered_dc=old,
                     reference_effective=reference*factor,recovered_effective=old*factor,
                     additional_electricity_kg=extra,waiting_saving_kg=delta,
                     within_50=abs(delta)<=50))
b=save('grid_boundary',rows)
assert np.allclose(b.waiting_saving_kg.iloc[[0,1,6,7]],[57.87,-58.33,77.24,-48.75],atol=.005)
assert np.allclose(b.waiting_saving_kg.iloc[[2,8]],margin(100))
assert np.allclose(b.waiting_saving_kg.iloc[[3,4]],[7.05739137,-109.13797599])

# End-of-year checks suffice under monotone annual capacity decline with
# constant resistance and demand. Use the same 185 inspection histories.
h = read('inputs/pairs').sort_values(['cell_key','timestamp_s'])
h = h.loc[h.q<=.9].drop_duplicates('cell_key')
assert len(h)==185
penalty = pulse*(h.r10_rel-1).clip(lower=0)
rows=[]
for distance,annual_loss in product((399,400,401),(.01,.015,.02)):
    e = .270072194*eta/1.609344
    first = capacity*.9*(h.q-annual_loss)/(e+penalty)
    now = capacity*.9*(1-10*annual_loss)/e
    later = capacity*.9*(1-9*annual_loss)/e
    delay_ok = (first>=distance)&(later>=distance)
    rows.append(dict(route_km=distance,decline_pp=100*annual_loss,histories=len(h),
                     immediate_year10_km=now,deferred_year10_km=later,
                     incumbent_year1=(first>=distance).sum(),deferred_feasible=delay_ok.sum(),
                     immediate_feasible=now>=distance,comparable=(delay_ok&(now>=distance)).sum()))
r=save('route_boundary',rows)
assert r.comparable.iloc[[1,3,4]].tolist()==[141,142,0]
assert r.deferred_feasible.iloc[4]==138 and not r.immediate_feasible.iloc[4]

# Separate the six planned cases from the 36 per increment with early exit.
rows=[]
for intensity in (.115,.162):
    draw=.270072194*eta/1.609344*intensity*.2/.3
    for name, schedules in [('early_exit',survival.drop('planned')),('planned',survival[['planned']])]:
        values=[]
        for s, path, g in product(schedules, ('SDS','SPS'), ('HighRECost','LowRECost','MidCase')):
            production=calendar['NMC811_'+path]
            values.append(capacity*(production[2025]-s*production[2026])
                          - km*draw*calendar.loc[2025,g]/eta - .05*9*km*(1-s))
        values=np.array(values)
        rows.append(dict(extra_Wh_km=1000*draw,schedule=name,settings=len(values),
                         positive=(values>0).sum(),above_50=(values>50).sum(),
                         minimum_kg=values.min(),maximum_kg=values.max()))
v=save('loss_by_schedule',rows)
assert v.positive.tolist()==[36,3,22,3] and v.above_50.tolist()==[18,3,3,0]
assert np.allclose(v.minimum_kg.iloc[[0,2]],read('validation/results/energy_exit_summary').min_kg.iloc[-2:])
print('Verified conversion loads, efficiency boundaries, comparable strategies and separate loss scenarios.')

# Cross the route test with the three pre-existing charging summaries.
# Retain the 185 inspection histories and the wall-energy reference. A
# common charger estimate applies to both policies within each comparison.
assert len(chargers)==311 and chargers.sheet_row.nunique()==36 and chargers.current_A.nunique()==14
methods = {
    'pooled': eta,
    'unit': chargers.groupby('sheet_row').Efficiency.median().median()/100,
    'current': chargers.groupby('current_A').Efficiency.median().median()/100
}
rows = []
for method, efficiency in methods.items():
    demand = .270072194 * efficiency / 1.609344
    for distance, rate in product((399,400,401),(.01,.015,.02)):
        # Test every year end, separately from the endpoint shortcut above.
        installed = capacity*.9*(h.q-rate)/(demand+penalty)
        successor = capacity*.9*(1-rate*np.arange(1,11))/demand
        passes = installed.ge(distance)
        delayed = passes & (successor[:9] >= distance).all()
        immediate = (successor >= distance).all()
        rows.append(dict(weighting=method, charging_fraction=efficiency,
                         battery_Wh_km=demand*1000, route_km=distance,
                         decline_pp=rate*100, histories=len(h),
                         immediate_year10_km=successor[-1],
                         deferred_year10_km=successor[-2],
                         incumbent_year1=passes.sum(),deferred_feasible=delayed.sum(),
                         immediate_feasible=immediate,comparable=(delayed & immediate).sum()))
cross = save('route_charging',rows)
pd.testing.assert_frame_equal(cross[cross.weighting=='pooled'][r.columns],r,rtol=1e-10,atol=1e-10)
test = cross.query('decline_pp==1.5 and route_km==399')
assert test.comparable.tolist()==[141,0,0]
assert test.immediate_year10_km.round(2).tolist()==[399.21,395.30,398.75]
assert cross.query('decline_pp==1 and route_km==400').comparable.tolist()==[142,133,141]
assert cross.query('decline_pp==1.5 and route_km==400').comparable.sum()==0

# Only the two endpoint outputs contribute to the 16,384 deadline pairs.
life = read('validation/results/commissioning_life')
ends = life.loc[life.lifetime_kWh_per_kWh.isin([1280,4800])].sort_values('lifetime_kWh_per_kWh')
assert ends.pairs.tolist()==[8192,8192]
assert ends.wait_in_2026_beyond_50.tolist()==[3390,48]
for col in ('pairs','sign_switches','wait_in_2026_beyond_50','buy_in_2026_beyond_50'):
    assert ends[col].sum()==baseline[col]
assert ends.buy_in_2026_beyond_50.sum()==0

# Four possible decision rules are discussed. Figure 3C compares the mean
# and individual rules at the reference route. Check the adjacent routes.
route = read('validation/results/route_overlap').set_index('km')
assert route.loc[399,'shared_mean_individual']==2
assert route.loc[401,['fixed','mean','individual']].tolist()==[20,0,5]

# Figure 4A plots one point per schedule, not the whole range.
dec = read('results/decomposition').query('year==2025 and d==1 and r==1.5')
for curve, limits in [('width45',[47.9,59.5,48.1]), ('planned',[9.4,23.1,9.4])]:
    sub = dec[dec.curve==curve]
    assert len(sub)==6 and not sub.duplicated(['path','grid']).any()
    v = sub.breakeven_Wh
    example = sub.query("path=='SPS' and grid=='MidCase'").breakeven_Wh.item()
    assert np.round([v.min(),v.max(),example],1).tolist()==limits
print('Verified route and charging weights, deadline counts by lifetime output, adjacent routes and Figure 4A.')

# A diagnostic of the corrected charging join. Historical weights enter
# this comparison only, never the estimates used for recommendations.
legacy = chargers.Efficiency.repeat(chargers.previous_multiplicity.astype(int))
assert len(legacy) == 353 and len(chargers) == 311
comparison = []
for name, efficiency in [('previous_join', legacy.median()/100), ('source_cells', eta)]:
    demand = .270072194 * efficiency / 1.609344
    year10 = capacity * .9 * (1 - 10*.015) / demand
    year9 = capacity * .9 * (1 - 9*.015) / demand
    incumbent = capacity*.9*(h.q-.015)/(demand+penalty) >= 400
    valid = incumbent & (year9 >= 400) & (year10 >= 400)
    comparison.append((round(year10, 2), int(incumbent.sum()), int(valid.sum())))
assert comparison == [(400.11, 141, 141), (399.21, 138, 0)]
assert cross.query("weighting=='pooled' and route_km==400 and decline_pp==1").comparable.item()==142
print('400 km at 1.5 pp/year, year-ten km, incumbents passing, comparable histories:', comparison)

# One estimate per vehicle per season. The pooled session median is a
# check on weighting and is not used in the vehicle comparisons.
sessions = read('field_checks/inputs/sessions')
season = sessions.loc[(sessions.stamp%100).between(8,10) &
                      ((sessions.end-sessions.start) >= 40-1e-8)].copy()
season['year'] = season.stamp//100
groups = season.groupby(['id','year'])
assert groups.size().min() >= 5
profiles = groups.capacity_Ah.median().unstack()/145
assert profiles.shape == (20,3) and not profiles.isna().any().any()
assert season.groupby('year').size().tolist() == [2720,426,863]
recorded = read('field_checks/results/vehicle_profiles').set_index('id')
for year in profiles:
    np.testing.assert_allclose(profiles[year], recorded.loc[profiles.index,'share_rated_'+str(year)], atol=1e-7)
percent = 100*profiles.median()
pooled = 100*season.groupby('year').capacity_Ah.median()/145
assert percent.round(1).tolist() == [91.7,84.6,79.9]
assert round(percent[2020],2) == 84.62 and round(pooled[2020],2) == 84.75
print('Seasonal medians across vehicles (%):', percent.round(2).to_dict(),
      'Pooled sessions in 2020 (%):', round(pooled[2020],2))

# Reclassify raw margins independently. A sign change inside the
# tolerance band is distinct from crossing a decision boundary.
horizon = read('validation/results/horizon_pairs')
def classify(amount):
    return np.select([amount > 50, amount < -50], ['wait','buy'], default='within')
base_class = classify(horizon.base_kg)
continued_class = classify(horizon.alternative_kg)
assert (base_class == horizon.base).all() and (continued_class == horizon.continued).all()
transitions = pd.crosstab(base_class,continued_class)
assert transitions.loc['wait','within'] == 2085 and transitions.loc['within','buy'] == 420
assert len(horizon) == 32768 and (base_class != continued_class).sum() == 2505
reversed_sign = (horizon.base_kg * horizon.alternative_kg < 0).to_numpy()
assert reversed_sign.sum() == 687
assert ((base_class[reversed_sign]=='within') & (continued_class[reversed_sign]=='within')).all()
print('Changes of decision class: 2085 wait to within, 420 within to buy, 0 direct reversals.')
