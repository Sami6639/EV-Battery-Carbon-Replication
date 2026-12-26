"""Additional RQ1–RQ3 comparisons for the common input build."""
from pathlib import Path
import pandas as pd,numpy as np
base_dir=Path(__file__).resolve().parent
target=base_dir/'additional'
target.mkdir(exist_ok=True)
def read(s):return pd.read_csv(base_dir/(s+'.csv'))
def save(name,data):
    pd.DataFrame(data).to_csv(target/(name+'.csv'),index=False,float_format='%.11g')
F=read('results/factorial')
A=read('results/annual_factors')
S=read('results/survival')
K=77.413145
eta=pd.read_parquet(base_dir/'inputs/p14_charging_conversion.parquet').query("scenario_id=='central_efficiency'").charging_efficiency_fraction.item()
km=10729.496448
ell=read('inputs/fastsim').iloc[-1].fresh_storage_loss_kwh_per_km
e=.270072194/1.609344*eta
cut=400*(e+.5*ell)/(K*.9)
base=K*(A.NMC811_SPS[0]-S.width45[1]*A.NMC811_SPS[1])-km*.5*ell*A.MidCase[0]/eta
assert np.isclose(base,read('results/decomposition').query("year==2025 and d==1 and curve=='width45' and path=='SPS' and grid=='MidCase' and r==1.5").delta.item(),atol=1e-7,rtol=0)
# RQ1. Each car has equal weight. Restrict to the same three-month season each year.
s=read('field_checks/inputs/sessions')
s['year']=s.stamp//100
s['month']=s.stamp%100
a=s[(s.end-s.start>=40-1e-8)&s.month.between(8,10)]
assert list(a.groupby('year').size())==[2720,426,863]
q=a.groupby(['id','year']).capacity_Ah.median().unstack()/145
assert q.shape==(20,3) and q.notna().all().all()
x,y,z=q[2019].values,q[2020].values,q[2021].values
def alternative(x,y):
    return {'fixed':x-.015,'common_mean':x-(x-y).mean(axis=0),
            'common_median':x-np.median(x-y,axis=0),'individual':y}
rows=[]
for shift in [-1,0,1]:
    t=cut+shift/100
    measured=(x>=t)&(y>=t)
    for method,future in alternative(x,y).items():
        eligible=(x>=t)&(future>=t)
        rows.append(dict(shift_pp=shift,method=method,n=len(x),mean_loss_pp=100*(x-future).mean(),
            threshold=t,passes=eligible.sum(),avg_kg=eligible.mean()*base,
            shared=(eligible&measured).sum(),method_only=(eligible&~measured).sum(),
            individual_only=(measured&~eligible).sum(),different=(eligible!=measured).sum()))
assert all(w['different']==w['method_only']+w['individual_only'] and w['passes']==w['shared']+w['method_only'] for w in rows)
save('rq1_capacity',rows)
projections={'fixed':y-.015,'previous_mean':y-(x-y).mean(),'previous_individual':2*y-x}
save('rq1_next_season',[dict(method=k,n=len(y),mae_pp=100*np.mean(abs(pred-z)),
    eligible_2020=(y>=cut).sum(),passes_projected=((y>=cut)&(pred>=cut)).sum(),
    passes_proxy=((y>=cut)&(z>=cut)).sum()) for k,pred in projections.items()])
rng=np.random.default_rng(2601433)
vals=[]
for _,block in a.groupby(['id','year','month'],sort=True):
    v=block.capacity_Ah.to_numpy()
    pick=np.argpartition(rng.uniform(size=(2000,len(v))),2,axis=1)[:,:3]
    vals.append(v[pick])
x,y,z=np.median(np.stack(vals).reshape(20,3,3,2000,3),axis=(2,4)).transpose(1,0,2)/145
t0=400*e/(K*.9)
assert np.array_equal(((x>=t0)&(y>=t0)).sum(axis=0),read('field_checks/results/balanced_session_draws').pass2020)
passes={k:(x>=cut)&(v>=cut) for k,v in alternative(x,y).items()}
counts={k:v.sum(axis=0) for k,v in passes.items()}
counts['different_mean_vs_individual']=(passes['common_mean']!=passes['individual']).sum(axis=0)
save('rq1_balance',[dict(metric=k,p025=np.quantile(m,.025),p50=np.median(m),p975=np.quantile(m,.975)) for k,m in counts.items()])
# RQ2. Identical mobility. Risk falls for h years from installation under both policies.
h0=1-S.width45.to_numpy()[1:]/S.width45.to_numpy()[:-1]
def substitute(j,h):
    risk=h0.copy()
    risk[j:j+h]*=.5
    return km*(10-np.r_[1,(1-risk[:9]).cumprod()].sum())
rows=[]
for h in range(1,11):
    diff=substitute(1,h)-substitute(0,h)
    rows.append(dict(duration_years=h,extra_substitute_km=diff,waiting_saving_kg=base-.2*diff))
benchmark=read('results/duration').query('d==1 and rho==.5 and b==200')
for ref in benchmark.itertuples():
    assert np.isclose(rows[int(ref.duration)-1]['waiting_saving_kg'],ref.net)
save('rq2_duration',rows)
# RQ3. Independently accumulate annual flows for each delivery rule.

def run(frame):
    """Compare three storage intake windows using shared transport and output requirements."""
    z = frame.reset_index(drop=True)
    for t in range(16):
        assert A.calendar_year[t] == 2025 + t

    def prod(t, chem):
        return np.where(z.path == 'SPS', A[chem + '_SPS'][t], A[chem + '_SDS'][t])

    def grid(t):
        return np.select([z.g == 'HighRECost', z.g == 'MidCase', z.g == 'LowRECost'], [A.HighRECost[t], A.MidCase[t], A.LowRECost[t]], default=np.nan)

    def service(j):
        s = np.ones(len(z))
        bought = np.zeros(len(z))
        m = np.zeros(len(z))
        op = np.zeros(len(z))
        travel = np.zeros(len(z))
        credits = np.zeros((len(z), 3))

        def released(t, q, weight):
            # Credit only the most valuable eligible use for each released pack.
            a = K * prod(t, 'NMC811') * z.reuse.to_numpy() * np.maximum(0.0, (np.array(q) - 0.85) / 0.15)
            Q = 100 * 0.8 * K * np.array(q) * z.yield_.to_numpy()
            c = 6 * Q * z.alpha.to_numpy() * prod(t, 'LFP') / z.N.to_numpy() - z.processing.to_numpy() - Q * (1 / z.eff.to_numpy() - 1 / 0.9) * sum((grid(t + i) for i in range(6)))
            for i, accept in enumerate([True, t == 0, t == 1]):
                credits[:, i] += weight * np.maximum(a, c if accept else 0.0)
        for t in range(10):
            # Purchase at the beginning of the year. Withdrawal follows annual service.
            if t == j:
                bought = s.copy()
                m = bought * K * prod(t, 'NMC811')
                released(t, 0.8 - t * z.k, bought)
            if t < j:
                op += s * z.annual.to_numpy() * z.pen.to_numpy() * 0.001 * grid(t) / eta
            travel += (1 - s) * z.annual.to_numpy()
            hazard = np.where(z.curve == 'planned', 0, 1 - S.width45[t + 1] / S.width45[t])
            exit = s * hazard * (z.rho.to_numpy() if t >= j else 1) if t < 9 else s.copy()
            released(t + 1, 1 - (t + 1 - j) * z.k if t >= j else 0.8 - (t + 1) * z.k, exit)
            s -= exit
        assert np.allclose(s, 0)
        return (m + op + travel * z.b.to_numpy() / 1000 + (1 + bought) * z.recycle.to_numpy())[:, None] - credits
    return pd.DataFrame(service(0) - service(1), columns=['recurring', 'only_2025', 'only_2026'])
out = run(F)
print('max error=', abs(out.recurring - F.net).max())
assert np.allclose(out.recurring, F.net, rtol=0, atol=1e-06)
assert np.allclose(out[F.alpha == 0].std(axis=1), 0)
G = F[F.alpha == 1].copy().reset_index(drop=True)
assert len(G) == 2 ** 14 and (not G.duplicated(list(G.columns[:15])).any())
G['alpha'] = 0.5
half = run(G)
rows = []
for u, v in [('recurring', 'only_2025'), ('recurring', 'only_2026'), ('only_2025', 'only_2026')]:
    for eff in ('both', 0.85, 0.9):
        sub = half if eff == 'both' else half[G.eff == eff]
        k, l = (sub[u], sub[v])
        rows.append(dict(window_a=u, window_b=v, efficiency=eff, n=len(sub), opposite=(k * l < 0).sum(), wait_to_buy=((k > 50) & (l < -50)).sum(), buy_to_wait=((k < -50) & (l > 50)).sum()))
assert all(0<=v['wait_to_buy']+v['buy_to_wait']<=v['opposite']<=v['n'] for v in rows)
save('rq3_timing', rows)
print('Verified all base comparisons and calculated the exploratory results.')
