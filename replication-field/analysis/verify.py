from pathlib import Path
import pandas as pd
import numpy as np
root=Path(__file__).resolve().parent
def r(n,dr='results'):return pd.read_csv(root/dr/(n+'.csv'))
a=r('decomposition').query("year==2025 and curve=='width45'")
b=a.merge(r('delay','inputs'),left_on=['d','r','grid','path'],right_on=['delay','r10','grid','path'],validate='one_to_one')
assert len(b)==54 and np.allclose(b.delta,b.immediate_minus_delayed_kg,rtol=0,atol=1e-7)
s=r('survival')
assert (np.diff(s.values[:,1:],axis=0)<=0).all()
p=r('pairs','inputs');f=r('first_breach');assert len(f)==3*228
assert f.groupby('km')['observed'].sum().tolist()==[0,106,166]
assert f.groupby('km').consecutive.sum().tolist()==[0,57,138]
assert r('route_summary').joint.tolist()==[0,244,1106]
assert p.cell_key.nunique()==228 and len(p)==3142
assert (r('intervention').query('h==1').net.abs()<1e-8).all()
v=r('matched_distance').query("d==1 and path=='SPS' and curve=='width45' and rho==0.5")
assert np.allclose(v.net,218.164362211-v.b*1.330279683)
assert len(r('continuous_storage'))==4608 and r('continuous_storage').lo.min()>144
assert r('storage_thresholds','inputs').roots.sum()==3
fac=r('factorial');assert len(fac)==2**15 and (fac.net<0).sum()==5848
assert len(r('factor_effects'))==15 and len(r('annual_factors'))==26
assert len(list((root/'figures').glob('*.pdf')))==5
print('All reference, trajectory, policy, storage and factorial checks passed.')
# Cross-check selection, eligibility, ages, output and policy totals from the saved tables.
g=r('measured_gate')
z=g.query("curve=='width45' and k==.01")
assert len(z)==185 and z.d.value_counts().sort_index().tolist()==[42,9,18,36,80]
assert len(g.query("not immediate_ok and k==.02"))==555
assert np.isclose(z.difference.mean(),648.359459,atol=.001)
h=r('landmark_counts').query("D==400 and h==90").iloc[0]
assert list(h[['breach','ineligible','not_reached','pass','unresolved']])==[103,33,43,20,29]
assert r('pulse_checks').query("km==400").checks.tolist()==[1106,1108]
u=r('dated_orders').query("y==2025 and N==1600 and eff==.90 and processing==100 and fade==0")
assert np.allclose(u.half,[198.38616315,-171.94244111,577.26754454])
assert list(u.window)==['all','now','next']
v=r('service_ledger')
assert len(v)==384 and not v.duplicated(['rho','window','alpha','delay','year']).any()
assert np.allclose(v.car_km+v.substitute_km,np.where(v.year<2035,10729.496448,0))
assert np.allclose(v.recovered_kWh+v.reference_kWh,77.413145*.8*200)
assert min(v.recovered_kWh.min(),v.reference_kWh.min(),v.car_km.min(),v.substitute_km.min())>=0
for w in u.itertuples():
 a=v[(v.rho==1)&(v.window==w.window)&(v.alpha==.5)].groupby("delay").net_kg.sum()
 assert np.isclose(a[0]-a[1],w.half)
f=r('joint_frontier').query("path=='SPS' and rho==.5 and 10000<annual<11000")
assert np.rint(f.query("curve=='width45'").breakeven_premium_g).tolist()==[164,107,83]
assert np.rint(f.query("curve=='GB_18'").breakeven_premium_g).tolist()==[162,104,79]
assert np.rint(r('age_loss').query("curve=='planned' and b==0 and rho==1").net).tolist()==[28,22]
assert len(fac.query("curve=='planned' and annual>18000 and pen>22 and net<0"))==4096
print('Verified landmark, pulse, travel, recovery, capacity and dated order comparisons.')
# Independent field and service checks
raw=r('field_records','inputs')
f=r('field_flow','inputs')
assert f.vehicles.sum()==464 and f.snippets.sum()==1278277 and f.usable_vehicles.sum()==191
assert f.positive_capacity.sum()==585922 and f.both_positive.sum()==585847
assert f.segments.sum()==44022 and f.records.sum()==len(raw)==42745
a=r('field_ratios')
sets=[set(x.car) for _,x in a.groupby('offset')]
members=set.intersection(*sets)
assert len(members)==91
assert list(map(len,sets))==[163,151,100]
t=r('route_summary').loc[lambda x:x.km==400,'threshold'].item()
for car,d in raw.groupby('car'):
    gap=d.distance-d.distance.min()
    bins=[d.value[(gap>=j)&(gap<j+10000)] for j in range(0,60001,20000)]
    assert (min(map(len,bins))>=5)==(car in members)
    if car in members:
        m=a.loc[a.car==car].sort_values('offset')
        assert np.allclose(m.ratio,[np.median(v)/np.median(bins[0]) for v in bins[1:]],atol=1e-9,rtol=0)
m=a.loc[a.matched].pivot(index='car',columns='offset',values='ratio')
assert (m*.9<t).sum().tolist()==[0,1,23] and m.shape==(91,3)
assert (m[60000]*.88<t).sum()==64 and (m[60000]*.92<t).sum()==3
b=r('service_thresholds')
assert np.allclose(b.required_months*10729.496448/12*b.premium_g_km/1000,b.net_before_substitution)
assert np.allclose(b.query("curve=='width45' and path=='SPS' and premium_g_km==100").required_months,[2.4399769,1.2286320])
print('Verified field eligibility, all complete profiles and additional service thresholds.')
