"""Independent field records and the survival effect required for a policy switch."""
from pathlib import Path
import numpy as np
import pandas as pd

root=Path(__file__).resolve().parent
src=root/'inputs'
out=root/'results'
def write(data,name):
    pd.DataFrame(data).to_csv(out/(name+'.csv'),index=False,float_format='%.12g')
z=pd.read_csv(src/'field_records.csv')
assert len(z)==42745 and z.car.nunique()==191 and not z.duplicated(['car','distance']).any()
flow=pd.read_csv(src/'field_flow.csv')
assert flow.snippets.sum()==1278277 and flow.vehicles.sum()==464
assert (flow.blank_capacity+flow.positive_capacity==flow.snippets).all()
z['offset']=z.distance-z.groupby('car').distance.transform('min')
route=pd.read_csv(out/'route_summary.csv').set_index('km').threshold
r400=route[400.]
rng=np.random.default_rng(2601433)
rows=[];persons=[]
def summary(b,t,code,width,m,scope,group):
    k=b['ratio'].to_numpy()
    if not len(k):return
    L,Q,U=np.quantile(k,[.25,.5,.75])
    lo,hi=np.quantile(np.median(rng.choice(k,(5000,len(k)),replace=True),axis=1),[.025,.975])
    rows.append(dict(design=code,scope=scope,group=group,offset=t,width=width,min_distinct=m,vehicles=len(k),
                     actual_gap=np.median(b.gap),q25=L,median=Q,q75=U,boot_low=lo,boot_high=hi,
                     increases=int((k>1).sum()),below_350=int((k*.90<route[350.]).sum()),
                     below_400=int((k*.90<r400).sum()),below_400_at88=int((k*.88<r400).sum()),
                     below_400_at92=int((k*.92<r400).sum())))
for code,width,m in [('main',10000,5),('min3',10000,3),('min10',10000,10),('wide',20000,5),('exclude_flags',10000,5),('ordered',10000,5)]:
    x=z.copy()
    if code=='exclude_flags':x=x.loc[x.flag.eq(0)]
    if code=='ordered':x=x.loc[x.reversal.eq(0)]
    def window(t):
        h=x[(x.offset>=t)&(x.offset<t+width)]
        a=h.groupby(['group','car']).agg(level=('value','median'),pos=('distance','median'),n=('distance','size'))
        return a[a.n>=m]
    controls=window(0)
    later={t:window(t) for t in (20000,40000,60000)}
    common=controls.index
    for w in later.values():common=common.intersection(w.index)
    for t,w in later.items():
        b=controls.join(w,how='inner',rsuffix='_later')
        b['ratio']=b.level_later/b.level
        b['gap']=b.pos_later-b.pos
        b['matched']=b.index.isin(common)
        if code=='main':persons.append(b.reset_index().assign(offset=t))
        for scope,d in [('available',b),('matched',b[b.matched])]:
            summary(d,t,code,width,m,scope,0)
            if code=='main':
                for g,h in d.groupby(level=0):summary(h,t,code,width,m,scope,g)
write(pd.concat(persons,ignore_index=True),'field_ratios')
write(rows,'field_sensitivity')
# Extra distance a substitute must cover under delay to offset the no-reuse margin.
# These are differences in expected service under an identical contract, never observed effects.
a=pd.read_csv(out/'joint_frontier.csv')
a=a.query('10000<annual<11000 and rho==0.5').copy()
a=a.loc[(a.pen<.4)|np.isclose(a.pen,23.97,atol=.12)]
R=[]
for row in a.itertuples():
    for b in [50,100,200]:
        km=row.net*1000/b
        R.append(dict(curve=row.curve,path=row.path,extra_wh_km=row.pen,premium_g_km=b,net_before_substitution=row.net,
                      required_km=km,required_months=12*km/row.annual,illustrative_months_halved_hazard=12*row.makeup_km/row.annual,
                      delta_kg_under_halved_hazard=row.net-b*row.makeup_km/1000))
write(R,'service_thresholds')
print(pd.DataFrame(rows).query("group==0 and (design=='main' or (scope=='matched' and offset==60000))").round(5).to_string(index=False))
print(pd.DataFrame(R).query("curve=='width45' and path=='SPS'").round(4).to_string(index=False))
