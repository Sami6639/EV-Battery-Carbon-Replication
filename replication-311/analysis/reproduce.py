"""Rebuild the policy comparisons using the input tables in this directory."""
from pathlib import Path
import numpy as np, pandas as pd
from itertools import product

root=Path(__file__).resolve().parent
src=root/'inputs'; out=root/'results';out.mkdir(exist_ok=True)
rng=np.random.default_rng(2601433)
def save(name,rows):
    a=pd.DataFrame(rows);a.to_csv(out/(name+'.csv'),index=False,float_format='%.12g');return a
def rd(n):return pd.read_parquet(src/('p14_'+n+'.parquet'))
K=77.413145; km=10729.496448
eta=rd('charging_conversion').query("scenario_id=='central_efficiency'").charging_efficiency_fraction.item()
e=.270072194/1.609344*eta
fresh=pd.read_csv(src/'fastsim.csv').iloc[-1];loss=fresh.fresh_storage_loss_kwh_per_km
x=pd.read_csv(src/'pairs.csv').sort_values(['cell_key','timestamp_s']).reset_index(drop=True)
assert not x.isna().any().any() and not x.duplicated(['cell_key','timestamp_s']).any()
assert x.lag_hours.between(0,24).all() and len(x)==3142 and x.cell_key.nunique()==228
assert x.groupby('condition_id').cell_key.nunique().eq(3).all()
x['day']=(x.timestamp_s-x.groupby('cell_key').timestamp_s.transform('min'))/86400
x['range']=K*.9*x.q/(e+loss*(x.r10_rel-1).clip(lower=0))
assert x.groupby('cell_key')['range'].first().min()>400
# Resample entire three-cell condition blocks; describe design sensitivity only.
boots=rng.integers(0,76,size=(5000,76))
def ci(means):
    return np.quantile(np.asarray(means)[boots].mean(axis=1),[.025,.975])
rows=[];traj=[];points=[]
for D in (201.1744,350.,400.):
    failed=x['range']<D
    cap=K*.9*x.q/e<D
    ar=x.assign(fail=failed).groupby(['condition_id','cell_key']).fail.mean()
    lo,hi=ci(ar.groupby(level=0).mean())
    for (cond,cell),a in x.groupby(['condition_id','cell_key']):
        A=a.day.to_numpy();f=(a['range']<D).to_numpy();j=np.argmax(f) if f.any() else len(f)
        assert j>0
        L=A[j-1];R=A[j] if j<len(A) else np.inf
        traj.append(dict(km=D,condition=cond,cell=cell,n=len(a),left_day=L,right_day=R if np.isfinite(R) else None,last_day=A[-1],observed=int(f.any()),recovered=int((~f[j:]).any()),consecutive=int((f[:-1]&f[1:]).any()),min_q=a.q.min()))
    t=pd.DataFrame(traj).query('km==@D')
    for T in [90,180,365]:
        late=t.right_day.astype(float).fillna(np.inf).clip(upper=T);early=t.left_day.clip(upper=T)
        # Bracket first threshold crossing under absorbing first breach. Later isolated rebounds do not reset the clock.
        points.append(dict(km=D,horizon=T,n_observed=(t.right_day<=T).sum(),known_pass_to_horizon=(t.left_day>=T).sum(),mean_min_days=early.mean(),mean_max_days=late.mean(),frac_min=early.mean()/T,frac_max=late.mean()/T))
    rows.append(dict(km=D,threshold=D*e/(K*.9),capacity_only=cap.sum(),joint=failed.sum(),cells=t.observed.sum(),censored=228-t.observed.sum(),consecutive=t.consecutive.sum(),recovered=t.recovered.sum(),checks=failed.mean(),equal_cell=ar.mean(),block_low=lo,block_high=hi))
summary=save('route_summary',rows);save('first_breach',traj);br=save('wait_bounds',points)
assert summary.joint.tolist()[::2]==pd.read_csv(src/'cell_weighting.csv').query("reference=='ATB' and model=='Joint'").failed_checks.tolist()
pert=[]
for D,u,aux,model,m in product([201.1744,400],[.85,.90,.95],[0,20,40],['road','external','cycle'],[1,2,5,10]):
    ee={'road':e,'external':.13352505+loss,'cycle':fresh.fresh_battery_side_kwh_per_km}[model]+aux/1000
    f=K*u*x.q/(ee+m*loss*(x.r10_rel-1).clip(lower=0))<D
    pert.append(dict(km=D,window=u,aux_Wh=aux,model=model,scale=m,new_pack_pass=K*u/ee>=D,checks=f.sum(),cells=x.cell_key[f].nunique()))
save('energy_screen',pert)
S=rd('vehicle_survival').query('current_vehicle_age_years==8').pivot(index='years_after_conditioning',columns='logistic_scale_years_assumption',values='conditional_survival').loc[:10]
S.columns=['width35','width45','width55']
yrs=np.arange(11)
# Nguyen-Tien et al. (2025), Tables 1 and 2. Synthetic Weibull at reported typical median.
# Matched 15-, 18- and 21-month definitions. Do not interpret as a population fit.
for mo,median,shape in [(15,16.9,2.507),(18,18.4,2.453),(21,18.6,2.503)]:
    S["GB_"+str(mo)]=np.exp(-np.log(2)*(((8+yrs)/median)**shape-(8/median)**shape))
S['planned']=1.
save('survival',S.reset_index())
G=rd('grid_pathways').query("geography_level=='US_LOAD_WEIGHTED' and pathway_role=='PRIMARY_AVERAGE_CI'").pivot(index='calendar_year',columns='scenario',values='grid_ci_gco2e_per_kwh')/1000
M=rd('battery_manufacturing_pathways').query("benchmark_type=='PROSPECTIVE'").pivot(index='calendar_year',columns=['chemistry','pathway'],values='pack_ghg_kgco2e_per_kwh')
I=M[['NMC811','LFP']].copy();I.columns=['_'.join(c) for c in I.columns]
save('annual_factors',I.join(G).reset_index())
rows=[]
for y,d,curve,path,g,r in product([2025,2035],[1,3,5],S.columns,['SPS','SDS'],G.columns,[1.1238,1.5,2.]):
    s=S[curve].to_numpy(); cost=K*M['NMC811',path]; new=cost[y]; future=cost[y+d]
    F=sum(km*s[t]*G[g][y+t]/eta for t in range(d))
    op=F*loss*(r-1)
    rows.append(dict(year=y,d=d,curve=curve,path=path,grid=g,r=r,prod=new-future,exit=(1-s[d])*future,op=op,delta=new-s[d]*future-op,breakeven_Wh=(new-s[d]*future)*1000/F))
R=save('decomposition',rows)
ref=pd.read_csv(src/'delay.csv')
test=R.query("year==2025 and curve=='width45'").merge(ref,left_on=['path','grid','r','d'],right_on=['path','grid','r10','delay'],validate='one_to_one')
assert len(test)==54 and np.max(abs(test.delta-test.immediate_minus_delayed_kg))<1e-7
# Fixed mobility demand. Paid pack may change withdrawal for up to duration years.
# Enter year t if not retired. At t=10 all remaining vehicles exit. External vehicle supplies every uncovered km.
def model(y=2025,d=1,curve='width45',path='SPS',g='MidCase',rho=1.,b=0.,pen=1000*loss*.5,annual=km,k=.02,alpha=0.,processing=100,eff=.90,N=1600,reuse=0.,yield_=1.,recycle=0.,q0=.8,duration=10,window='all',fade=0.,age_pen=0.):
    S0=S[curve].to_numpy()
    assert q0-10*k>0 and 0<=rho<=1
    H=1-S0[1:]/S0[:-1]
    F=G[g].loc[y:y+15].to_numpy()
    A=K*M['NMC811',path].loc[y:y+10].to_numpy()
    B=M['LFP',path].loc[y:y+10].to_numpy()
    # common annual service, system expansion only for verified eligible output
    def credit(t,q):
        q=np.asarray(q)
        c=K*q*.8*yield_
        # Frozen annual storage output pool. Restrict access by release date, never by policy.
        power=(1.-fade)**np.arange(6)
        if window=="now": available=np.asarray(t)==0
        elif window=="next": available=np.asarray(t)==1
        else:
            assert window=="all"
            available=1
        station=available*alpha*c*100*power.sum()/N*B[t]-processing-c*100*(1/eff-1/.90)*np.array([F[i:i+6]@power for i in np.atleast_1d(t)])
        vehicle=reuse*A[t]*np.maximum(0,(q-.85)/.15)
        return np.maximum(0,np.maximum(station,vehicle))
    def policy(j):
        mult=np.where((np.arange(10)>=j)&(np.arange(10)<j+duration),rho,1.)
        s=np.r_[1.,np.cumprod(1-H*mult)[:9],0.]
        w=-np.diff(s);t=np.arange(1,11)
        assert np.isclose(w.sum(),1) and w.min()>-1e-12
        # No pack bought on the date of permanent withdrawal.
        buy=s[j] if j<10 else 0.
        p=buy*A[j] if j<10 else 0.
        q=np.where(t<=j,q0-k*t,1-k*(t-j))
        old=buy*credit(j,q0-k*j).item() if j<10 else 0.
        recovered=w@credit(t,q)+old
        service=annual*s[:10].sum()
        substitute=10*annual-service
        oldop=annual*pen/1000/eta*(s[:min(10,j)]@F[:min(10,j)])
        # Optional age slope per year of pack use applies to both successors.
        # At inspection, retained battery is equivalent to (1-q0)/k model years of use.
        if age_pen:
            ages=np.where(np.arange(10)<j,(1-q0)/k+np.arange(10),np.arange(10)-j)
            oldop=annual*age_pen/1000/eta*((s[:10]*ages)@F[:10])
        # differential retirement burden per released pack, original and successor
        val=p+oldop+substitute*b/1000-recovered+recycle*(1+buy)
        return np.array([val,p,oldop,substitute,recovered,buy,service])
    delta=policy(0)-policy(d)
    assert abs(delta[3]+delta[6])<1e-6
    return delta
def record(**kw):
    ans=model(**kw)
    return dict(**kw,net=ans[0],production=ans[1],retained_op=-ans[2],makeup_km=-ans[3],credit_diff=ans[4],extra_buys=ans[5])
sv=[]
for d,curve,rho,b,path in product([1,3,5,10],S.columns,[1,.75,.5,0],[0,50,100,200],['SPS','SDS']):
    z=record(d=d,curve=curve,rho=rho,b=b,path=path)
    z['threshold_g_km']=1000*(z['net']+b*z['makeup_km']/1000)/z['makeup_km'] if z['makeup_km']>1e-6 else None
    sv.append(z)
sv=save('matched_distance',sv)
stress=[]
for curve,annual,path,g,pen in product(['width45','planned'],[3218.688,km,19312.128],['SPS','SDS'],G.columns,[loss*500,loss*1000,loss*2500,loss*5000,1000*e*.115,1000*e*.162,40,60]):
    stress.append(record(curve=curve,annual=annual,path=path,g=g,pen=pen))
save('loss_stress',stress)
# Every full year can start with a forced purchase if still active. No purchase after withdrawal.
save('intervention',[dict(d=d,h=h,curve=c,net=(1-h)**d*model(d=d,curve=c)[0]+sum(h*(1-h)**j*model(d=j,curve=c)[0] for j in range(d))) for d,c,h in product([1,3,5],S.columns,[0,.05,.1,.25,.5,1])])
# Time-matched stationary service, alternative automotive reuse, common capacity rule.

st=[]
for y,d,path,g,k,N,eff,processing,reuse in product([2025,2035],[1,3,5,10],['SPS','SDS'],G.columns,[.01,.02,.03],[1280,1600,1920,4800],[.85,.90],[100,300],[0,.25]):
    for alpha in [0,.5,1]:
        st.append(record(y=y,d=d,path=path,g=g,k=k,N=N,eff=eff,processing=processing,reuse=reuse,alpha=alpha))
st=save('matched_storage',st)
# Full, balanced two-level factorial on a common one-year comparison. Corners are stress tests, not forecasts.
axes=dict(curve=['width45','planned'],rho=[.5,1.],b=[0,100],path=['SPS','SDS'],g=['HighRECost','LowRECost'],annual=[3218.688,19312.128],pen=[loss*500,1000*e*.162],k=[.01,.03],N=[1280,4800],eff=[.85,.90],processing=[100,300],alpha=[0,1],reuse=[0,.25],yield_=[.8,1],recycle=[-100,100])
rows=[]
for vals in product(*axes.values()):
    rows.append(record(**dict(zip(axes,vals))))
fac=save('factorial',rows)
v=fac.net.values.reshape([2]*len(axes))
# Orthogonal ANOVA on a uniform finite product; each pair differs by one input.
m=[]
for i,key in enumerate(axes):
    w=np.moveaxis(v,i,0);dif=w[1]-w[0]
    m.append(dict(input=key,low=axes[key][0],high=axes[key][1],contrast=dif.mean(),first=dif.mean()**2/(4*v.var()),total=(dif**2).mean()/(4*v.var()),switches=int((w[0]*w[1]<0).sum()),pairs=dif.size))
m=save('factor_effects',m)
assert m['first'].sum()<=1+1e-8 and m.total.sum()>=1-1e-8
assert np.isclose(model(d=0)[0],0)
for d in [1,3,5]:
    assert np.isclose(model(d=d)[0],R.query("year==2025 and d==@d and curve=='width45' and path=='SPS' and grid=='MidCase' and r==1.5").delta.item())
assert (x['range']>201.1744).all()
print(summary.to_string(index=False),br.to_string(index=False),sep='\n')
print(R.query('year==2025 and d==1').groupby('curve').agg({'delta':['min','max'],'breakeven_Wh':['min','max']}))
print(sv.query("d==1 and curve=='width45' and path=='SPS' and b==0").to_string(index=False))
print(st.groupby(['y','d','reuse']).net.agg(['min','max']))
print(m.sort_values('total',ascending=False).to_string(index=False))
print(fac.net.min(),fac.net.max(),(fac.net<0).sum())
save('duration',[record(d=d,rho=r,b=b,duration=n) for d,r,b,n in product([1,3,5],[.5,.75,1.],[0,100,200],[3,10])])
# Grid charging or thermal effects are represented by total battery-equivalent excess, not added twice.
save('matched_examples',[record(d=1,path=path,rho=rho,b=b,curve=curve,pen=pen,annual=annual) for path,rho,b,curve,pen,annual in product(['SPS','SDS'],[1,.5],[0,100,200],['width45','planned'],[loss*500,1000*e*.115,1000*e*.162],[km,19312.128])])
# Continuous displacement interval: evaluate the endpoints and every credit activation knot.
def envelope(y,d,path,g,k,N,eff,processing,reuse):
    s=S.width45.values.copy();s[10]=0
    W=-np.diff(s);terms=[]
    def add(t,q,w):
        c=K*q*.8
        z=K*M['NMC811',path][y+t]*reuse*max(0,(q-.85)/.15)
        u=c*600/N*M['LFP',path][y+t]
        v=processing+c*100*(1/eff-1/.90)*G[g].loc[y+t:y+t+5].sum()
        terms.append([w,z,u,v])
    add(0,.8,-1)
    if d<10:add(d,.8-k*d,s[d])
    for j,w in enumerate(W,1):
        add(j,1-k*j,-w)
        add(j,.8-k*j if j<=d else 1-k*(j-d),w)
    w,z,u,v=np.array(terms).T
    intercept=model(y=y,d=d,path=path,g=g,k=k)[0]
    knots=np.unique(np.r_[0,1,np.clip((v+z)/u,0,1)])
    values=intercept+np.maximum(z[:,None],u[:,None]*knots-v[:,None]).T@w
    return dict(y=y,d=d,path=path,g=g,k=k,N=N,eff=eff,processing=processing,reuse=reuse,lo=min(values),hi=max(values),alpha_min=knots[values.argmin()])
E=save('continuous_storage',[envelope(*args) for args in product([2025,2035],[1,3,5,10],['SPS','SDS'],G.columns,[.01,.02,.03],[1280,1600,1920,4800],[.85,.90],[100,300],[0,.25])])
v=st.merge(E,on=['y','d','path','g','k','N','eff','processing','reuse'],validate='many_to_one')
assert (v.net>=v.lo-1e-6).all() and (v.net<=v.hi+1e-6).all()
print(E.groupby(['y','d']).agg({'lo':'min','hi':'max'}))
# Empirical gate. A cell crossing 90% may already fail a route when next checked.
# A successful check bracketing T establishes eligibility through T only under the absorbing convention.
land=[]
for (cond,cell),a in x.groupby(['condition_id','cell_key']):
    z=a.loc[a.q<=.90]
    for D in [201.1744,350.,400.]:
        for h in [90,180]:
            b=dict(cond=cond,cell=cell,D=D,h=h)
            if z.empty:
                land.append(dict(**b,status='not_reached'));continue
            start=z.iloc[0]
            b.update(q=start.q,r=start.r10_rel,inspection_day=start.day)
            w=a.loc[a.day>=start.day]
            if start['range']<D:
                land.append(dict(**b,status='ineligible'));continue
            fail=w.loc[w['range']<D]
            if not fail.empty and fail.day.iloc[0]<=start.day+h:
                status='breach'
            elif ((w.day>=start.day+h)&(w['range']>=D)).any():status='pass'
            else:status='unresolved'
            land.append(dict(**b,status=status))
land=save('landmark_history',land)
L=save('landmark_counts',land.groupby(['D','h','status']).size().unstack(fill_value=0).reset_index())
print(L.to_string(index=False))
# Dynamic road eligibility. Enforce end-of-year range under monotone decline.
# The longest admissible wait asks for a pass throughout, including the successor's use.
gates=[]
for D,q0,k,r in product([201.1744,350,400],[.8,.90],[.01,.02,.03],[1.5,2]):
    original=K*.9*(q0-k*yrs)/(e+loss*(r-1))
    success=K*.9*(1-k*yrs)/e
    allow=[j for j in range(11) if (j==0 or original[j]>=D) and (j==10 or success[10-j]>=D)]
    # Compare a planned five-year delay, shortened to an earlier purchase if feasible.
    immediate=(0 in allow)
    maximal=max([j for j in allow if j<=5],default=-1)
    g0=original[0]>=D
    val=model(d=maximal,k=k,q0=q0,pen=1000*loss*(r-1))[0] if immediate and maximal>=0 else None
    gates.append(dict(D=D,q0=q0,k=k,r=r,original_pass=g0,immediate_ok=immediate,allowed=','.join(map(str,allow)),chosen=maximal if immediate else None,net=val))
gates=save('route_constrained',gates)
print(gates.query("r==1.5").to_string(index=False))
# Change pulse duration. Keep the 10 ms calibration fixed to isolate the measured ratio.
pulse=[]
for col,D in product(['r10_rel','r1s_rel'],[201.1744,350,400]):
    pen=loss*(x[col]-1).clip(lower=0)
    f=K*.9*x.q/(e+pen)<D
    pulse.append(dict(column=col,km=D,checks=f.sum(),cells=x[f].cell_key.nunique(),max_ratio=x[col].max(),p95_ratio=x[col].quantile(.95),median_ratio=x[col].median()))
print(save('pulse_checks',pulse))
# Repeated storage access versus a single intake. Same contract and calendar for both policies.
dated=[]
for y,window,fade,eff,proc,N in product([2025,2035],['all','now','next'],[0,.05],[.85,.9],[100,300],[1280,1600,1920,4800]):
    kw=dict(y=y,window=window,fade=fade,eff=eff,processing=proc,N=N)
    z=[model(alpha=aa,**kw)[0] for aa in [0,.25,.50,.75,1]]
    # With a single intake now only the installed pack from immediate purchase can qualify.
    root=None
    if window=='now':
        c=K*.8*.8; pw=(1-fade)**np.arange(6)
        charge=c*100*(1/eff-1/.9)*(G.MidCase.loc[y:y+5].to_numpy()@pw)
        gross=c*100*pw.sum()*M['LFP','SPS'][y]/N
        root=(z[0]+proc+charge)/gross
        if root>1:root=None
        if root is not None: assert abs(model(alpha=root,**kw)[0])<1e-6
    dated.append(dict(**kw,zero=z[0],quarter=z[1],half=z[2],three_quarters=z[3],full=z[4],threshold=root))
dated=save('dated_orders',dated)
print(dated.query("y==2025 and N==1600 and processing==100 and eff==.90").to_string(index=False))
# Intensity of battery losses tied to capacity lost, with successors incurring losses too.
age=[]
for curve,rate,rho,b in product(['width45','GB_18','planned'],[.115,.162],[1,.5],[0.,100.,200.]):
    # Cross-technology perturbation. k = 0.025 reproduces 20 points lost at age eight.
    age.append(record(curve=curve,rho=rho,b=b,k=.025,age_pen=e*1000*rate*.025/.30))
ag=save('age_loss',age);print(ag.query('rho==1 and b==0').to_string(index=False))
# Avoid probabilistic interpretation of factorial design. Exact conditional thresholds at central grid.
front=[]
for curve,path,annual,rho,pen in product(S.columns,['SPS','SDS'],[3218.688,km,19312.128],[1,.75,.5],[loss*500,1000*e*.115,1000*e*.162]):
    t=record(curve=curve,path=path,annual=annual,rho=rho,pen=pen)
    t['breakeven_premium_g']=1000*t['net']/t['makeup_km'] if t['makeup_km']>1e-6 and t['net']>0 else None
    front.append(t)
front=save('joint_frontier',front)
print(front.query('path=="SPS" and annual>10000 and annual<11000 and rho==.5').to_string(index=False))
# Direct transport and stationary service balances. Independently enumerate the release dates.
# Half-risk case, 2025 Stated Policies, no automotive outlet, equal efficiencies, full recovery.
ledger=[]
for rho,win,alpha,d in product([.5,1.],['all','now','next'],[.5,1.],[0,1]):
    s=[1.]
    for t in range(9):
        risk=(1-S.width45[t+1]/S.width45[t])*(rho if t>=d else 1.)
        s.append(s[-1]*(1-risk))
    s=np.r_[s,0.]
    deliveries=np.zeros(16);recovery=np.zeros(16);purch=np.zeros(16)
    for t in range(1,11):
        w=s[t-1]-s[t]
        if t>d:
            purch[d]+=w*K*M['NMC811','SPS'][2025+d]
            removals=[(d,.8-.02*d),(t,1-.02*(t-d))]
        else:
            removals=[(t,.8-.02*t)]
        for a,q in removals:
            if win=='now' and a!=0 or win=='next' and a!=1:continue
            useful=K*q*.8
            cr=alpha*useful*600/1600*M['LFP','SPS'][2025+a]-100
            if cr>0:
                deliveries[a:a+6]+=w*100*useful
                recovery[a]+=w*cr
    # Include a reference service in all years even if a receiving project cannot take used batteries.
    for t in range(16):
        km_all=km if t<10 else 0
        car=km*s[t] if t<10 else 0
        storage=K*.8*2*100
        assert 0<=deliveries[t]<=storage and km_all>=car
        energy=car*(loss*.5)*G.MidCase[2025+t]/eta if t<d else 0
        premium=(km_all-car)*.1
        ledger.append(dict(rho=rho,window=win,alpha=alpha,delay=d,year=2025+t,car_km=car,substitute_km=km_all-car,recovered_kWh=deliveries[t],reference_kWh=storage-deliveries[t],purchases_kg=purch[t],loss_kg=energy,substitute_kg=premium,credit_kg=recovery[t],net_kg=purch[t]+energy+premium-recovery[t]))
lt=save('service_ledger',ledger)
for (rho,win,alpha),u in lt.groupby(['rho','window','alpha']):
    totals=u.groupby('delay').net_kg.sum()
    assert abs(totals[0]-totals[1]-model(rho=rho,window=win,alpha=alpha,b=100.)[0])<1e-7
# Conditional mapping from one measured state per cell to a feasible purchase date.
# Determine feasibility with the unrounded charger median, including at 1.5 points per year.
# Pass all comparisons through the same test including the fresh pack.
observed=[]
for entry in land.query("D==400 and h==90 and status!='not_reached'").itertuples():
    for k in [.01,.015,.02]:
        feasible_new=K*.9*(1-10*k)/e>=400
        p0=loss*max(0,entry.r-1)
        maxwait=max([0]+[j for j in range(1,6) if K*.9*(entry.q-k*j)/(e+p0)>=400 and K*.9*(1-(10-j)*k)/e>=400])
        for curve in ['width45','GB_18','planned']:
            delta=model(curve=curve,d=maxwait,k=k,q0=entry.q,pen=1000*p0)[0] if feasible_new else None
            observed.append(dict(cell=entry.cell,cond=entry.cond,q=entry.q,r10_rel=entry.r,k=k,curve=curve,immediate_ok=feasible_new,landmark_eligible=entry.status!='ineligible',d=maxwait if feasible_new else None,difference=delta))
obs=save('measured_gate',observed)
assert obs.query('immediate_ok').groupby(['curve','k']).size().eq(185).all()
assert (obs.query('immediate_ok and not landmark_eligible').d==0).all()
assert obs.query('not immediate_ok').difference.isna().all()
print(obs.groupby(['curve','k']).difference.agg(['count','mean','median','min','max']))
print(obs.query("curve=='width45'").groupby(['k','d']).size())
