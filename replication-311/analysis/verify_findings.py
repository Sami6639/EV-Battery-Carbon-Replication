"""Recompute the findings checks from the working analysis directory."""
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
def write(stem,cols,rows):
    with (dest/(stem+'.csv')).open('w',newline='',encoding='utf-8') as out:
        w=csv.writer(out,lineterminator='\n')
        w.writerow(cols.split())
        w.writerows(rows)
def val(row,field):
    return float(row[field])
eff=read('checks/charging_measurements')
assert len(eff)==len({(t['sheet_row'],t['current_A']) for t in eff})==311
eta=statistics.median(val(t,'Efficiency') for t in eff)/100
energy=270.072194*eta/1.609344
K=77.413145
usable=.90*K*1000
ell=1000*val(read('inputs/fastsim')[-1],'fresh_storage_loss_kwh_per_km')
raw=read('inputs/pairs')
groups=defaultdict(list)
for row in raw:
    groups[row['cell_key']].append((val(row,'timestamp_s'),val(row,'q'),ell*(val(row,'r10_rel')-1)))
assert len(raw)==3142 and len(groups)==228
for history in groups.values():
    history.sort()
    assert history[0][1:]==(1.,0.)
surv=read('results/survival')[1]
rates=[float(r) for c,r in surv.items() if c not in ('years_after_conditioning','planned')]
assert len(rates)==6
annual={int(row['calendar_year']):row for row in read('results/annual_factors')}
L=10729.496448
def factor(y,col):
    return float(annual[y][col])
def bound(worst):
    # All lower bounds decrease with the extra energy input at fixed travel.
    lower=[]
    for s,m,g in itertools.product(rates,['NMC811_SPS','NMC811_SDS'],['HighRECost','LowRECost','MidCase']):
        gross=K*(factor(2025,m)-s*factor(2026,m))
        lower.append(gross-L*(worst*factor(2025,g)/(1000*eta)+.05*9*(1-s)))
    return min(lower)
def pick(cut):
    return {key:next(h for h in seq if h[1]<=cut) for key,seq in groups.items() if any(h[1]<=cut for h in seq)}
cohort=pick(.88)
assert len(cohort)==176
records=[]
for pct in [88,90,92]:
    d=pick(pct/100)
    for scope in ['all_at_cut','same_cells']:
        cells={c:v for c,v in d.items() if scope=='all_at_cut' or c in cohort}
        for truncate in ([True,False] if pct==90 else [True]):
            def passed(decline):
                return {k:p for k,(_,q,a) in cells.items()
                        if usable*(q-decline)>=400*(energy+(p:=(max(a,0.) if truncate else a)))}
            assert usable*(1-10*.01)/energy>=400
            eligible=passed(.01)
            records.append([pct,scope,int(truncate),len(cells),len(passed(0)),len(eligible),round(bound(max(eligible.values())),6)])
            if pct==90 and scope=='all_at_cut':
                assert (len(cells),len(passed(0)),len(eligible))==(185,152,142)
                assert len(passed(.015))==138
                assert round(bound(max(eligible.values())),2)==64.72
write('landmarks','threshold_pct sample nonnegative_loss entered pass_now wait_one_year lower_bound_kg',records)
write('successor','km annual_limit_pp year10_range_at_loss_1_5_pp',[[km,round(10*(1-km*energy/usable),6),round(usable*.85/energy,6)] for km in (399,400,401)])
# Reconstruct the seasonal profiles from supplied sessions. One median per car per season.
seasons=defaultdict(list)
for row in read('field_checks/inputs/sessions'):
    year,month=divmod(int(row['stamp']),100)
    if 8<=month<=10 and val(row,'end')-val(row,'start')>=40-1e-8:
        seasons[int(row['id']),year].append(val(row,'capacity_Ah')/145)
assert len(seasons)==60 and sum(map(len,seasons.values()))==4009 and min(map(len,seasons.values()))>=5
q={k:statistics.median(v) for k,v in seasons.items()}
ids=sorted({i for i,_ in seasons})
loss={i:q[i,2019]-q[i,2020] for i in ids}
thresh=400*(energy+.5*ell)/usable
avg=statistics.mean(loss.values())
def other(i):
    return statistics.mean(loss[j] for j in ids if i!=j)
def choose(rule):
    return {i for i in ids if min(q[i,2019],q[i,2019]-rule(i))>=thresh}
individual=choose(lambda i:loss[i])
mean=choose(lambda i:avg)
loo=choose(other)
assert mean==loo and not mean&individual and (len(mean),len(individual))==(4,5)
write('vehicles','method cars wait overlap_with_individual different_from_individual',[[n,len(ids),len(s),len(s&individual),len(s^individual)] for n,s in [('own',individual),('mean',mean),('leave_own_out',loo)]])
# Use one zero-storage-credit row per combination. Retain all non-storage effects.
# With 50% displacement, add only the storage benefit above the alternative outlet.
summary=defaultdict(lambda:[0]*5)
def compare(name,threshold,u,v):
    r=summary[name,threshold]
    r[0]+=1
    r[1]+=int(u*v<0)
    r[2]+=int((int(u>threshold)-int(u< -threshold))!=(int(v>threshold)-int(v< -threshold)))
    r[3]+=int(u>threshold and v< -threshold)
    r[4]+=int(u< -threshold and v>threshold)
for row in read('results/factorial'):
    if val(row,'alpha')!=0:
        continue
    def get(key):
        return val(row,key)
    def credit(yr,ret,conversion):
        output=K*80*ret*get('yield_')
        production=output*6*.5*factor(yr,'LFP_'+row['path'])/get('N')
        alternative=K*get('reuse')*factor(yr,'NMC811_'+row['path'])*max(0,ret-.85)/.15
        excess=output*(1/get('eff')-1/.9)*sum(factor(t,row['g']) for t in range(yr,yr+6))
        return max(0,production-conversion-excess-alternative)
    base=get('net')
    h=(1-float(surv[row['curve']]))*get('rho')
    for load in [get('processing')]+([88.1*K/11.4] if get('processing')==100 else []):
        # U is available immediately. P requires one year of preparation.
        U25=base-credit(2025,.8,load)
        U26=base+credit(2026,.8-get('k'),load)-h*credit(2026,1-get('k'),load)
        P25=base
        P26=base-credit(2026,.8,load)
        if load>300:
            compare('fixed_2026_scaled_598',50,U26,P26)
            compare('change_year_no_lead_scaled_598',50,U25,U26)
            continue
        compare('change_year_no_lead',50,U25,U26)
        compare('change_year_one_year_lead',50,P25,P26)
        compare('fixed_2025',50,U25,P25)
        for tol in (25,50,100):
            compare('fixed_2026',tol,U26,P26)
        for key in ['processing','eff','N']:
            compare('fixed_2026_'+key+'_'+str(get(key)),50,U26,P26)
assert summary['change_year_no_lead',50][1:2]==[4022] and summary['change_year_no_lead',50][-1]==3438
assert summary['change_year_one_year_lead',50][1]==3240 and summary['change_year_one_year_lead',50][-2:]==[1956,0]
assert summary['fixed_2026',50]==[16384,3958,4456,3364,0]
assert summary['fixed_2026_scaled_598',50]==[8192,0,0,0,0]
write('storage','contrast tolerance_kg pairs sign_change class_change wait_to_now now_to_wait',[[k,t]+v for (k,t),v in sorted(summary.items())])

# Findings audit. Rebuild laboratory outcomes, cross-check against the original tables and
# link observations to scenarios by cell ID. No laboratory-to-road time mapping.
from collections import Counter
def route_ok(state,loss=0.):
    _,retention,delta=state
    return usable*(retention-loss)>=400*(energy+max(0.,delta))

land={r['cell']:r['status'] for r in read('results/landmark_history')
      if float(r['D'])==400 and int(r['h'])==90}
delays={r['cell']:int(r['d']) for r in read('results/measured_gate')
        if r['curve']=='width45' and float(r['k'])==.01}
states={p:pick(p/100) for p in (92,90,88)}
eligible_by_cut={p:{c for c,a in w.items() if route_ok(a,.01)} for p,w in states.items()}
initial=set(states[90])
current={c for c in initial if route_ok(states[90][c])}
one=eligible_by_cut[90]
assert initial==set(delays) and one=={k for k,v in delays.items() if v>0}
assert set(groups)==set(land)
direct={}
for cell,hist in groups.items():
    if cell not in initial:
        value='not_reached'
    elif cell not in current:
        value='ineligible'
    else:
        inspection=states[90][cell][0]
        observations=[(a[0]-inspection,route_ok(a)) for a in hist if a[0]>=inspection]
        horizon=90*86400
        if any(t<=horizon and not ok for t,ok in observations):
            value='breach'
        elif any(t>=horizon and ok for t,ok in observations):
            value='pass'
        else:
            value='unresolved'
    direct[cell]=value
assert direct==land
def summarise(label,subset):
    n=len(subset)
    tally=Counter(direct[c] for c in subset)
    b,p,u=[tally[key] for key in ['breach','pass','unresolved']]
    assert b+p+u==n
    return [label,n,b,p,u,round(100*b/n,3),round(100*(b+u)/n,3)]
tab=[summarise('pass_at_inspection',current),summarise('one_year_feasible',one),
     summarise('pass_now_but_cannot_wait',current-one)]
assert tab[0][1:5]==[152,107,18,27] and tab[1][1:5]==[142,97,18,27]
write('followup_90_lab_days','group n shortfall pass_through_day90 unresolved lower_pct upper_pct',tab)
fixed=set.intersection(*map(set,states.values()))
stable=set.intersection(*eligible_by_cut.values())
assert fixed==set(cohort) and len(stable)==105
pattern=Counter(tuple(int(c in eligible_by_cut[p]) for p in states) for c in fixed)
assert pattern=={(1,1,1):105,(1,1,0):28,(1,0,0):20,(0,0,0):23}
write('same_history','eligible_92 eligible_90 eligible_88 histories',
      [[*k,v] for k,v in sorted(pattern.items(),reverse=True)])
same=[]
for p in states:
    ee=fixed&eligible_by_cut[p]
    bb=[bound(max(0.,states[p][c][2])) for c in stable]
    same.append([p,len(fixed),len(ee),round(100*len(ee)/len(fixed),3),
                 len(stable),round(min(bb),6),round(max(bb),6)])
write('fixed_sets','threshold_pct common_histories eligible_n eligible_pct eligible_all_three_n stable_min_kg stable_max_kg',same)
assert [r[2] for r in same]==[153,133,105]
assert [round(r[5],2) for r in same]==[65.03,64.72,64.57]
assert sum(not route_ok(a) for hist in groups.values() for a in hist)==1121
assert sum(max(0,a[2])!=a[2] for hist in groups.values() for a in hist)==763
cells=read('validation/results/cell_comparison')
assert {r['cell'] for r in cells}==current
assert Counter(r['mean_q_vs_individual'] for r in cells)==dict(too_long=40,same=42,shorter=70)

# Count positive bounds per cell for 36 common input combinations.
measurements=read('validation/results/measured_400km')
assert len(measurements)==10224
schedules=sorted(set(r['curve'] for r in measurements))
assert len(schedules)==6
out=[]
for km in [L,19312.128]:
    observed=[r for r in measurements if val(r,'km_per_year')==km]
    assert len(observed)==5112 and {r['cell'] for r in observed}==one
    assert len({(r['cell'],r['curve'],r['pathway'],r['grid']) for r in observed})==5112
    per_cell=Counter()
    combos=defaultdict(list)
    for r in observed:
        c=r['cell']
        s=float(surv[r['curve']])
        f='NMC811_'+r['pathway']
        pulse_loss=max(0.,states[90][c][2])
        result=K*(factor(2025,f)-s*factor(2026,f))-km*(pulse_loss*factor(2025,r['grid'])/(1000*eta)+.05*9*(1-s))
        assert abs(result-val(r,'lower_bound_kg'))<1e-6
        per_cell[c]+=int(result>0)
        combos[r['pathway'],r['curve']].append(result)
    assert set(per_cell.values())==({36} if km==L else {12})
    for (path,curve),values in sorted(combos.items()):
        assert len(values)==426
        out.append([km,path,curve,142,3,len(values),sum(v>0 for v in values),sum(v>50 for v in values),
                    round(min(values),6),round(max(values),6)])
assert sum(r[6] for r in out if r[0]!=L)==1704
assert all(r[1]=='SDS' and r[2] in ['width35','width45','GB_18','GB_21'] for r in out if r[0]!=L and r[6])
write('bounds_by_scenario','annual_km production survival cells grids pairs positive above_50 min_kg max_kg',out)

# Retrospective classification versus next-season absolute prediction errors.
forecasts=[]
for name,rule in [('mean',lambda i:avg),('individual',lambda i:loss[i]),('fixed',lambda i:.015)]:
    pred={i:q[i,2020]-rule(i) for i in ids}
    err=statistics.mean(abs(pred[i]-q[i,2021]) for i in ids)*100
    forecasts.append([name,len(ids),round(err,6),len(individual),
                     sum(pred[i]>=thresh for i in individual),sum(q[i,2021]>=thresh for i in individual)])
assert [round(r[2],2) for r in forecasts]==[1.84,2.46,3.65]
write('next_season','method n MAE_pp pass_2020 projected_pass_2021 proxy_pass_2021',forecasts)
# The 50% substitution example is a separate, illustrative setting in Table 5.
cases=read('validation/results/commissioning_example')
assert [(int(r['lead_years']),round(val(r,'only_2025_kg')),round(val(r,'only_2026_kg'))) for r in cases]==[(0,-172,577),(1,218,-168)]

horizons=read('validation/results/horizon_pairs')
assert len(horizons)==32768
trans=Counter((r['base'],r['continued']) for r in horizons)
assert trans['within','buy']==420 and trans['wait','within']==2085
assert sum(val(r,'base_kg')*val(r,'alternative_kg')<0 for r in horizons)==687
assert all(r['base']==r['continued']=='within' for r in horizons if val(r,'base_kg')*val(r,'alternative_kg')<0)
write('horizon_changes','baseline continued cases',[[*k,v] for k,v in sorted(trans.items())])
# Extend to planned retention. Keep early-exit bounds distinct from the union.
make=[]
for km in [L,19312.128]:
    data_rows=[r for r in measurements if val(r,'km_per_year')==km]
    early=[val(r,'lower_bound_kg') for r in data_rows]
    planned=[]
    for c,path,g in itertools.product(sorted(one),['NMC811_SPS','NMC811_SDS'],['HighRECost','LowRECost','MidCase']):
        extra=max(0.,states[90][c][2])
        planned.append(K*(factor(2025,path)-factor(2026,path))-km*extra*factor(2025,g)/(1000*eta))
    for scope,vec in [('early_exit',early),('planned',planned),('combined',early+planned)]:
        row=next(r for r in read('validation/results/scope_400') if abs(val(r,'annual_km')-km)<.01 and r['scope']==scope)
        assert abs(min(vec)-val(row,'measured_min_kg'))<.00001
        assert [len(vec),sum(v>0 for v in vec),sum(v>50 for v in vec)]==[int(row[key]) for key in ('pairs','positive','above_50')]
        make.append([km,scope,len(vec),round(min(vec),6),sum(v>0 for v in vec),sum(v>50 for v in vec)])
write('scope','annual_km scope pairs minimum_kg positive above_50',make)
duty=read('validation/results/joint_duty')
assert [(int(r['can_wait']),round(val(r,'early_min_kg'),2)) for r in duty if r['common_Wh_km']=='5' or r['installed_Wh_km']=='5']==[(77,64.72),(79,42.82)]
assert round(min(val(r,'early_min_kg') for r in read('validation/results/forced_at_inspection') if val(r,'probability')==.25),2)==48.54
print('Verified. Tables in',dest)
