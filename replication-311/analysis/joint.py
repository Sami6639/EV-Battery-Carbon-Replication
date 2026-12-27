"""Recalculate the decision limits, profile sensitivity and equal-service checks.
All inputs are from the same build. Read common withdrawal results before reuse.
"""
from pathlib import Path
import numpy as np
import pandas as pd
from itertools import combinations
root=Path(__file__).resolve().parent
out=root/'validation/results'
out.mkdir(exist_ok=True,parents=True)
def read(p):
    return pd.read_csv(root/(p+'.csv'))
def save(p,rows):
    pd.DataFrame(rows).to_csv(out/(p+'.csv'),index=False,float_format='%.10g',lineterminator='\n')
K=77.413145
L=10729.496448
eta=read('checks/charging_measurements').Efficiency.median()/100
e=.270072194*eta/1.609344
loss=read('inputs/fastsim').fresh_storage_loss_kwh_per_km.iloc[-1]
cut=400*(e+loss/2)/(.9*K)
flow=read('field_checks/inputs/session_flow')
sessions=read('field_checks/inputs/sessions')
sessions['month']=sessions.stamp%100
sessions['year']=sessions.stamp//100
rows=[]
for label,start,end,rise,thermal in [('Aug-Oct',8,10,40,False),('Aug-Sep',8,9,40,False),
        ('Sep-Oct',9,10,40,False),('30-40 deg C',8,10,40,True),('50 pp',8,10,50,False)]:
    sub=sessions[sessions.month.between(start,end)&(sessions.end-sessions.start>=rise-1e-8)]
    if thermal:sub=sub[sub.temp.between(30,40)]
    g=sub.groupby(['id','year']).capacity_Ah
    assert g.size().unstack().fillna(0).min().min()>=5
    q=g.median().unstack()/145
    assert q.shape==(20,3)
    x,y,z=q[2019],q[2020],q[2021]
    mean=(x-y).mean()
    a=(x>=cut)&(x-mean>=cut)
    b=(x>=cut)&(y>=cut)
    rows.append(dict(sample=label,all_readings=flow.rows.sum(),all_sessions=flow.sessions.sum(),
        retained_readings=sub.n.sum(),sessions=len(sub),vehicles=len(x),
        mean_only=(a&~b).sum(),both=(a&b).sum(),individual_only=(b&~a).sum(),neither=(~a&~b).sum(),
        changed=(a^b).sum(),mae_mean_pp=100*(y-mean-z).abs().mean(),mae_individual_pp=100*(2*y-x-z).abs().mean()))
assert [r['changed'] for r in rows]==[9,12,3,8,9]
assert (rows[0]['retained_readings'],rows[0]['sessions'])==(2938319,4009)
save('season_windows',rows)
cal=read('results/annual_factors')
surv=read('results/survival')
d=read('results/decomposition').query("year==2025 and d==1 and curve!='planned'").copy()
assert len(d)==108 and not d.duplicated(['curve','path','grid','r']).any()
h=1-d.curve.map(surv.iloc[1])
rate=d.op/L
fixed=d['prod']+d['exit']
def floor(km,b):
    # b is in g per km in this calculation, converted to kg here.
    return fixed-km*(rate+9*h*b/1000)
assert np.isclose(floor(L,50).min(),62.938066)
diag=read('validation/results/withdrawal_diagnostics').set_index('schedule')
delayed=d.delta-.05*d.curve.map(diag.outside_class_lagged_effect_km)
assert (delayed>50).sum()==105 and round(delayed.min(),2)==48.88
save('lagged_protection',[dict(cases=len(d),above_zero=(delayed>0).sum(),above_50=(delayed>50).sum(),min_kg=delayed.min())])
lines=[]
for km in sorted(set([*range(6000,18001,50),L])):
    zero=1000*(fixed/km-rate)/(9*h)
    band=1000*((fixed-50)/km-rate)/(9*h)
    lines.append(dict(km_year=km,limit_zero_g_km=zero.min(),limit_50_g_km=band.min(),
                      min_50g_kg=floor(km,50).min(),min_54g_kg=floor(km,54).min(),
                      above50_at_50g=(floor(km,50)>50).sum(),above50_at_54g=(floor(km,54)>50).sum()))
save('joint_frontiers',lines)
assert round(floor(11500,54).min(),2)==43.62 and (floor(11500,54)>50).sum()==54
# A fixed total battery-side increment replaces the three pulse settings.
# Once the loss is fixed, the 108 entries collapse to 36 distinct cases.
x=d.loc[d.r==1.5].copy()
assert len(x)==36 and not x.duplicated(['curve','path','grid']).any()
items=[]
for pen in [loss*500,loss*5000,e*1000*.115*2/3,e*1000*.162*2/3]:
    for row in x.itertuples():
        p=surv[row.curve][1]
        burden=pen*.001*L*cal[row.grid][0]/eta
        lower=row.prod+row.exit-.05*9*L*(1-p)-burden
        # Independent calculation using protection from installation to contract end.
        direct=K*(cal['NMC811_'+row.path][0]-p*cal['NMC811_'+row.path][1])-.05*(10*L-(L+9*p*L))-burden
        assert abs(direct-lower)<1e-6
        items.append(dict(total_extra_Wh_km=pen,schedule=row.curve,path=row.path,grid=row.grid,
                          min_kg=lower,above_zero=lower>0,above_50=lower>50))
save('energy_exit',items)
stats=pd.DataFrame(items).groupby('total_extra_Wh_km').agg(cases=('min_kg','size'),min_kg=('min_kg','min'),
                         above_zero=('above_zero','sum'),above_50=('above_50','sum')).reset_index()
assert stats.above_zero.tolist()==[36,36,36,22] and stats.above_50.tolist()==[36,36,18,3]
save('energy_exit_summary',stats)
f=read('results/factorial')
assert len(f)==32768 and not f.duplicated(list(f.columns[:15])).any()
# Orthogonal main and two-factor contrasts in the full, equal-weight design.
g=f.net.to_numpy()
v=np.var(g)
signs={name:np.where(f[name]==f[name].max(),1.,-1.) for name in f.columns[:15]}
effects=[dict(term=a,order=1,share=np.mean(g*sa)**2/v) for a,sa in signs.items()]
multiple=1-sum(x['share'] for x in effects)
for a,b in combinations(signs,2):
    effects.append(dict(term=a+' x '+b,order=2,share=np.mean(g*signs[a]*signs[b])**2/v))
assert round(multiple*100,2)==27.81
assert round(next(x['share'] for x in effects if x['term']=='annual x pen')*100,2)==10.14
effects.append(dict(term='Order 3 and higher combined',order=3,share=1-sum(x['share'] for x in effects)))
save('variance_components',effects)
sv=surv.width45.to_numpy()
# Sum over every possible exit year. Each pack can displace only one use.
def rerun(d,j,window):
    n=len(d)
    hazard=np.array([np.where(d.curve=='planned',0.,(1-sv[t+1]/sv[t])*(d.rho if t>=j else 1)) for t in range(9)])
    s=np.vstack([np.ones(n),(1-hazard).cumprod(axis=0),np.zeros(n)])
    w=s[:-1]-s[1:]
    assert np.all(w>=0) and np.allclose(w.sum(axis=0),1)
    grid=np.array([cal[k].values[:16] for k in ['HighRECost','LowRECost']])[(d.g=='LowRECost').to_numpy(int)].T
    assert set(d.g)=={'HighRECost','LowRECost'}
    def burden(a,chem):
        return K*np.where(d.path=='SPS',cal[chem+'_SPS'][a],cal[chem+'_SDS'][a])
    deliveries=np.zeros((16,n));car=np.zeros((10,n));sub=np.zeros((10,n));net=np.zeros(n)
    for t in range(1,11):
        weight=w[t-1]; bought=t>j; credit=np.zeros(n)
        car[:t]+=weight*d.annual.to_numpy()
        sub[t:]+=weight*d.annual.to_numpy()
        removals=[(j,.8-j*d.k),(t,1-(t-j)*d.k)] if bought else [(t,.8-t*d.k)]
        for a,q in removals:
            power=100*K*q*.8*d.yield_
            veh=burden(a,'NMC811')*d.reuse*np.maximum(0,(q-.85)/.15)
            if window!='all' and a!=window: station=-np.ones(n)
            else: station=6*power*d.alpha*burden(a,'LFP')/(K*d.N)-d.processing-power*(1/d.eff-1/.90)*grid[a:a+6].sum(axis=0)
            deliveries[a:a+6]+=(power*weight*(station>veh)).to_numpy()
            credit+=np.maximum(veh,station).to_numpy()
        net+=(weight*(bought*burden(j,'NMC811')+min(t,j)*grid[0]*d.pen*.001*d.annual/eta+(10-t)*d.annual*d.b/1000+(1+bought)*d.recycle-credit)).to_numpy()
    assert np.allclose(car+sub,d.annual.to_numpy(),atol=1e-8,rtol=0)
    assert np.min(deliveries)>=0 and np.max(deliveries)<=K*.8*200
    ref=K*.8*200-deliveries
    assert np.allclose(ref+deliveries,K*.8*200,rtol=0,atol=1e-8)
    return net
r=rerun(f,0,'all')-rerun(f,1,'all')
assert abs(r-f.net).max()<1e-6
g=f[f.alpha==1].copy().reset_index(drop=True);g['alpha']=.5
h=[rerun(g,0,i)-rerun(g,1,i) for i in ['all',0,1]]
rows=[]
for i,j in [(0,1),(0,2),(1,2)]:
    u,v=h[i],h[j]
    mask=((u*v<0)&(abs(u)>50)&(abs(v)>50))
    assert (g.eff[mask]==.9).all()
    rows.append(dict(earlier=['recurring','2025','2026'][i],alternative=['recurring','2025','2026'][j],
        pairs=len(g),opposite=(u*v<0).sum(),both_beyond_50=mask.sum(),at_85pct=(mask&(g.eff==.85)).sum(),
        at_90pct=(mask&(g.eff==.9)).sum()))
assert [q['both_beyond_50'] for q in rows]==[1892,480,3438]
save('paired_intake',rows)
orders=read('results/dated_orders').query("y==2025 and window=='now'")
assert len(orders)==32 and (orders.half< -50).sum()==6 and (orders.loc[orders.half< -50,'eff']==.90).all()
save('service_audit',[dict(pairs=len(f),years_travel=10,years_storage=16,services_match=True,
       emissions_match_within_1e_6_kg=True,wait=(r>50).sum(),buy=(r< -50).sum(),within=(abs(r)<=50).sum())])
print('Verified seasonal windows, energy and exit risks, variance components, all 32,768 service pairs and three dated comparisons.')
