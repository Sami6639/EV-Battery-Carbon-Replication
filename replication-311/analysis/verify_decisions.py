"""Recompute the decisions checks from the working analysis directory."""
from pathlib import Path
import csv,io,itertools,statistics,math,sys
from collections import defaultdict, Counter
if not __debug__:raise SystemExit("Enable assertions")
root=Path(__file__).resolve().parent
out=dest=root/"inference"
out.mkdir(exist_ok=True)
def read(path):
    with (root/(path+".csv")).open(encoding="utf-8-sig",newline="") as f:
        return list(csv.DictReader(f))
rd=read
def write(s,fields,vals):
    with (out/(s+'.csv')).open('w',encoding='utf8',newline='') as f:
        t=csv.writer(f,lineterminator='\n'); t.writerow(fields.split()); t.writerows(vals)
K=77.413145
b=.050
eta=statistics.median(float(t['Efficiency']) for t in rd('checks/charging_measurements'))/100
ell=float(rd('inputs/fastsim')[-1]['fresh_storage_loss_kwh_per_km'])
years={int(r['calendar_year']):r for r in rd('results/annual_factors')}
sur=rd('results/survival')
def close(a,b,eps=1.e-6):assert abs(a-b)<eps, (a,b)
def costpath(x,m):
    # Ten years of equal travel. m scales the same conditional withdrawal risks
    # permanently after installation. The base risk applies before replacement.
    km=float(x['km_per_year'])
    s=[float(row[x['curve']]) for row in sur[:11]]
    h=[1-u/v for u,v in zip(s[1:],s)]
    p0,p1=[K*float(years[yr]['NMC811_'+x['pathway']]) for yr in [2025,2026]]
    op=km*ell*max(float(x['resistance_ratio'])-1,0)*float(years[2025][x['grid']])/eta
    a=c=1.
    # a and c are the probabilities of operation at the start of each year
    # for purchase now or in one year. The first-year purchase is preceded by exit.
    gn=p0
    gd=s[1]*p1+op
    for j in range(10):
        gn+=km*b*(1-a)
        gd+=km*b*(1-c)
        a*=1-h[j]*m
        c*=1-h[j]*(m if j else 1)
    return gn-gd
raw=rd('validation/results/measured_400km')
assert len(raw)==10224
vals=defaultdict(list)
groups=defaultdict(set)
combos=defaultdict(set)
ms=(1.,.75,.50,0.)
for r in raw:
    L=float(r['km_per_year'])
    keys=(r['curve'],r['pathway'],r['grid'])
    assert keys[0]!='planned' and keys not in groups[L,r['cell']]
    groups[L,r['cell']].add(keys)
    a=[costpath(r,m) for m in ms]
    close(a[-1],float(r['lower_bound_kg']))
    assert min(a)>=a[-1]-1.e-6
    for m,v in zip(ms,a):
        vals[L,m].append(v)
        vals[L,m,*keys[:2]].append(v)
        if v<0:combos[L,r['cell'],m].add(keys)
assert len(groups)==284 and all(len(x)==36 for x in groups.values())
def summary(v):
    return [len(v),round(min(v),6),round(max(v),6),sum(x>0 for x in v),sum(x<0 for x in v),sum(x>50 for x in v),sum(abs(x)<=50 for x in v),sum(x< -50 for x in v)]
def rowkeys(n):
    for k in sorted((k for k in vals if len(k)==n),key=lambda k:(k[0],-k[1],*k[2:])):
        yield [*k,*summary(vals[k])]
f=' comparisons minimum_kg maximum_kg positive negative wait_over_50 within_50 buy_over_50'
write('matched_policy','annual_km multiplier'+f,rowkeys(2))
write('matched_by_profile','annual_km multiplier schedule production'+f,rowkeys(4))
for L in sorted(set(k[0] for k in groups)):
    v=vals[L,1.]; w=vals[L,0.]
    assert len(v)==len(w)==5112 and min(v)>50
    neg=[combos[ll,c,0.] for ll,c in groups if ll==L]
    assert all(a==neg[0] for a in neg)
    assert len(neg[0])==(24 if L>15000 else 0)
    for m in ms:print(L,m,summary(vals[L,m]))
# Compare seasonal filters. All are sensitivity checks on overlapping cars.
seas=rd('validation/results/season_windows')
assert len(seas)==5 and all(int(a['vehicles'])==20 for a in seas)
for a in seas:
    assert int(a['changed'])==int(a['mean_only'])+int(a['individual_only'])
    assert float(a['mae_mean_pp'])<float(a['mae_individual_pp'])
write('seasonal_checks','filter vehicles disagree overlap MAE_mean MAE_individual',[[a[k] for k in ['sample','vehicles','changed','both','mae_mean_pp','mae_individual_pp']] for a in seas])
# Truncate the observed follow-up of the cells that enter at 90% charge retention.
pairs=rd('inputs/pairs')
assert len(pairs)==3142
bycell=defaultdict(list)
for x in pairs:bycell[x['cell_key']].append(x)
assert len(bycell)==228
eta0=.270072194*eta/1.609344
def ok(q,r):return K*.9*q>=(eta0+max(0,r-1)*ell)*400
selection=set(c for L,c in groups)
status=Counter()
for key,obs in bycell.items():
    obs=sorted(obs,key=lambda r:float(r['timestamp_s']))
    idx=next((j for j,x in enumerate(obs) if float(x['q'])<=.9),None)
    if idx is None:continue
    x=obs[idx];q,r=float(x['q']),float(x['r10_rel'])
    assert ok(q-.01,r)==(key in selection)
    if not ok(q,r):status['failed_at_start']+=1;continue
    nm='can_delay' if key in selection else 'pass_no_delay'
    findings=[((float(y['timestamp_s'])-float(x['timestamp_s']))/86400,ok(float(y['q']),float(y['r10_rel']))) for y in obs[idx+1:]]
    bad=next((t for t,v in findings if not v),float('inf'))
    state='shortfall' if bad<=90 else ('passed' if any(t>=90 and t<bad for t,v in findings if v) else 'unresolved')
    status[nm,state]+=1
assert status['failed_at_start']==33
rows=[[s]+[status[s,k] for k in ['shortfall','passed','unresolved']] for s in ['can_delay','pass_no_delay']]
print('followup',rows)
assert rows[0][1:]==[97,18,27] and rows[1][1:]==[10,0,0]
write('followup','subset shortfall passed unresolved',rows)

# Check the upper limit for the survival gap if m_0 is at least m_floor.
# D1 <= (1-m_floor)*h[0]. For t>=1, A and B denote the probabilities still
# active under now and delay. If the multiplier is nondecreasing in pack age,
# D_next = (1-h[t]*m[t])*D - h[t]*(m[t]-m[t-1])*B.
# Thus max(D_next,0) <= (1-h[t]*m_floor)*max(D,0). The constant floor attains
# all limits simultaneously. This proof, not the grid, covers the continuum.
def gap(h,m):
    x=y=1.;total=0.
    for t in range(9):
        x*=1-h[t]*m[t]
        y*=1-h[t]*(m[t-1] if t else 1.)
        total+=x-y
    return total
def maxgap(h,m_floor):
    carry=h[0]*(1-m_floor)
    maximum=carry
    for ht in h[1:9]:
        carry*=1-m_floor*ht
        maximum+=carry
    return maximum
hs={s:[1-float(v[s])/float(u[s]) for u,v in zip(sur,sur[1:])] for s in {r['curve'] for r in raw}}
checks=[]
for s in sorted(hs):
    h=hs[s]
    for floor in (0.,.5,.75,1.):
        permitted=[z for z in [0.,.5,.75,1.] if z>=floor]
        mx=maxgap(h,floor)
        d=[gap(h,a) for a in itertools.combinations_with_replacement(permitted,9)]
        close(max(d),mx,1e-10)
        close(gap(h,[floor]*9),mx,1e-10)
        checks.append([s,floor,len(d),round(mx,10),round(max(d),10)])
write('age_profiles','schedule minimum_multiplier profiles_checked analytical_max_in_annual_distances attained_max_in_annual_distances',checks)
print('Profile tests',sum(k[2] for k in checks))
for L,m,curve,prod in sorted(k for k in vals if len(k)==4):
    baseline=vals[L,1.,curve,prod]
    for mz,obs in zip(baseline,vals[L,m,curve,prod]):
        close(mz-b*L*maxgap(hs[curve],m),obs)
# Break-even in the allowed upper limit on the fractional risk reduction.
# Conditional design thresholds only. No empirical replacement effect is estimated.
def min_withcap(L,hmax):
    return min((min(vals[L,1.,s,prod])-b*L*maxgap(hs[s],1-hmax),s,prod)
               for s in hs for prod in ['SPS','SDS'])
cuts=[]
for L in [10729.496448,19312.128]:
    for goal in [50.,0.,-50.]:
        if min_withcap(L,1)[0]>goal:
            cuts.append([L,goal,'not reached','','']); continue
        lo,hi=0.,1.
        for _ in range(64):
            mid=(lo+hi)/2
            if min_withcap(L,mid)[0]>goal:lo=mid
            else:hi=mid
        v,s,p=min_withcap(L,hi);close(v,goal)
        cuts.append([L,goal,round(hi,8),s,p])
write('conditional_cutoffs','annual_km target_kg maximum_relative_reduction_at_equality schedule production',cuts)
print('Conditional boundaries',cuts)
# Distinguish changes in sign from reaching opposite sides of a decision band.
factor=rd('results/factorial')
labels=list(factor[0])[:15]
assert len(factor)==32768 and labels[11]=='alpha'
matched=defaultdict(dict)
for z0 in factor:
    key=tuple(z0[t] for t in labels if t!='alpha')
    a=float(z0['alpha'])
    assert a not in matched[key]
    matched[key][a]=float(z0['net'])
assert len(matched)==16384 and all(set(v)=={0.,1.} for v in matched.values())
outcomes=[]
for band in [25.,50.,100.]:
    def cat(a):return int(a>band)-int(a< -band)
    flips=Counter()
    for pair in matched.values():
        a,b1=pair[0.],pair[1.]
        if a*b1<0:
            flips['all']+=1
            flips['both']+=int(cat(a)*cat(b1)<0)
            flips['within']+=int(cat(a)==cat(b1)==0)
            flips['one']+=int(abs(cat(a))+abs(cat(b1))==1)
    assert flips['all']==414==flips['both']+flips['within']+flips['one']
    outcomes.append([band,len(matched),flips['all'],flips['within'],flips['one'],flips['both']])
write('recurring_displacement','band_kg pairs sign_changes both_in_band one_in_band opposite_beyond_band',outcomes)
print('Displacement sign changes',outcomes)

# Counterfactual: a single 2026 commissioning date. A ready pack removed
# in 2025 may now be held to 2026 at zero carrying emissions and zero
# additional fade. Nothing can be supplied from purchases before 2025.
# Dated output and factors are still valued at commissioning. Credits below
# are incremental over any automotive credit. No pack receives two credits.
comparisons=defaultdict(list)
demand=160*K
for v in factor:
    if float(v['alpha'])!=0:continue
    def num(key):return float(v[key])
    h=(1-float(sur[1][v['curve']]))*num('rho')
    def added(year,q,load):
        output=80*K*q*num('yield_')
        production=output*6*.50*float(years[year]['LFP_'+v['path']])/num('N')
        auto=K*num('reuse')*float(years[year]['NMC811_'+v['path']])*max(0,(q-.85)/.15)
        extra=output*(1/num('eff')-1/.90)*sum(float(years[tt][v['g']]) for tt in range(year,year+6))
        return max(0.,production-load-extra-auto)
    # Even if the successor exits after one year, both the carried pack and the
    # successor fit in the same divisible annual storage service.
    assert 80*K*(.8+1-num('k'))*num('yield_')<=demand
    for load in [num('processing')]+([88.1*K/11.4] if num('processing')==100 else []):
        base=num('net')
        ready25=base-added(2025,.8,load)
        ready26=base+added(2026,.8-num('k'),load)-h*added(2026,1-num('k'),load)
        stored=added(2026,.8,load)
        ready26_hold=ready26-stored
        prep26=base-stored
        close(ready26_hold-prep26,ready26-base)
        for contrast,x,y in [('move_order_2025_to_2026_ready',ready25,ready26),
                             ('change_preparation_fixed_2026',ready26,prep26),
                             ('change_preparation_fixed_2026_holding_allowed',ready26_hold,prep26)]:
            comparisons[contrast,'100_300' if load<500 else 'scaled_598'].append((x,y))
counts=[]
for (name,load),arr in sorted(comparisons.items()):
    for tol in (25,50,100):
        changes=sum(x*y<0 for x,y in arr)
        now=sum(x>tol and y< -tol for x,y in arr)
        wait=sum(x< -tol and y>tol for x,y in arr)
        if tol==50:print(name,load,len(arr),changes,now,wait)
        if tol==50 and name=='change_preparation_fixed_2026':
            assert (changes,now,wait)==((3958,3364,0) if load=='100_300' else (0,0,0))
        if tol==50 and name=='move_order_2025_to_2026_ready':
            assert (changes,now,wait)==((4022,0,3438) if load=='100_300' else (48,0,0))
        counts.append([name,load,tol,len(arr),changes,now,wait])
write('delivery_checks','comparison conversion_kg band_kg pairs sign_change beyond_both_to_buy beyond_both_to_wait',counts)
# Table 5 case. No alternative automotive use at 80% capacity.
demo=rd('validation/results/commissioning_example')
ready=float(demo[0]['only_2026_kg'])
prep=float(demo[1]['only_2026_kg'])
travel=float(demo[1]['only_2025_kg'])
hold_credit=.5*6*80*K*.8*float(years[2026]['LFP_SPS'])/1600-100
close(hold_credit,travel-prep)
print('Example no hold, hold, preparation',ready,ready-hold_credit,prep)
write('example_2026','holding ready_kg one_year_preparation_kg',[[0,ready,prep],[1,round(ready-hold_credit,8),prep]])
# Check the scope of the retained reversals under free holding.
support=Counter()
for v in factor:
    if float(v['alpha'])!=0:continue
    def numeric(k):return float(v[k])
    def improvement(q):
        def unit(y,k):return float(years[y][k])
        demand_i=80*K*q*numeric('yield_')
        fresh=unit(2026,'LFP_'+v['path'])
        traction=unit(2026,'NMC811_'+v['path'])*K*numeric('reuse')*max((q-.85)/.15,0)
        charge=sum((demand_i/numeric('eff')-demand_i/.9)*unit(yr,v['g']) for yr in range(2026,2032))
        return max(traction,3*demand_i*fresh/numeric('N')-charge-numeric('processing'),0)-traction
    w1=numeric('net')-improvement(.8)
    w0=w1+improvement(.8-numeric('k'))-(1-float(sur[1][v['curve']]))*numeric('rho')*improvement(1-numeric('k'))
    if w0>50 and w1< -50:
        support[numeric('eff'),numeric('N'),numeric('processing')]+=1
assert sum(support.values())==1904 and set((k[0],k[1]) for k in support)=={(.9,1280.)}
write('holding_support','efficiency lifetime_kWh_per_kWh conversion_kg wait_to_now_50',[[*k,v] for k,v in sorted(support.items())])
print(support)
