"""Check policy, field, storage and factorial results in a rebuilt directory."""
import csv, math, statistics as st
from collections import Counter
from pathlib import Path
root_path=Path(__file__).resolve().parents[1]
out=root_path/'validation/results'
out.mkdir(parents=True,exist_ok=True)
def require(ok,message):
    if not ok:
        raise ValueError(message)
def check(x,y,tol=1e-6):
    require(math.isclose(x,y,rel_tol=0,abs_tol=tol),f'Different values {x} vs {y}')
def read(path):
    with (root_path/(path+'.csv')).open(encoding='utf-8-sig') as fp: return list(csv.DictReader(fp))
def write(name,cols,rows):
    with (out/(name+'.csv')).open('w',encoding='utf8',newline='') as a:
        tab=csv.writer(a,lineterminator='\n')
        tab.writerow(cols)
        tab.writerows(rows)
def f(x,key):
    return float(x[key])
# Use the unrounded, pooled efficiency and the published energy conversion.
charger=read('checks/charging_measurements')
require(len(charger)==len({(r['sheet_row'],r['current_A']) for r in charger})==311,'Charger key mismatch')
eta=st.median(f(x,'Efficiency') for x in charger)/100
K=77.413145
e=.270072194*eta/1.609344
ell=f(read('inputs/fastsim')[-1],'fresh_storage_loss_kwh_per_km')
L=10729.496448
S=[f(v,'width45') for v in read('results/survival')]
factors=read('results/annual_factors')
require(factors[0]['calendar_year']=='2025','Check origin')
M=[K*f(t,'NMC811_SPS') for t in factors]
grid=[f(t,'MidCase') for t in factors]
cells=[r for r in read('results/measured_gate') if r['curve']=='width45' and f(r,'k')==.01]
require(len(cells)==len({r['cell'] for r in cells})==185,'Unexpected number of landmark cells')
def pass_now(q,r):
    return K*.90*q >= 400*(e+ell*max(0,r-1))
def delay(q,r):
    # The successor always covers 400 km over ten years at a loss of one percentage point per year.
    return max([0]+[d for d in range(1,6) if pass_now(q-.01*d,r) and pass_now(1-.01*(10-d),1)])
require(pass_now(.90,1),'Immediate purchase infeasible')
eligible=[r for r in cells if pass_now(f(r,'q'),f(r,'r10_rel'))]
require(len(eligible)==152,'Expected 152 currently eligible cells')
qbar=st.mean(f(x,'q') for x in eligible)
mv=[]
diff=[]
for row in cells:
    q,r=f(row,'q'),f(row,'r10_rel')
    d=delay(q,r)
    check(d,f(row,'d'))
    v=M[0]-S[d]*M[d]-L*ell*max(0,r-1)*sum(a*b for a,b in zip(S[:d],grid[:d]))/eta
    check(v,f(row,'difference'))
    diff.append(v)
    if pass_now(q,r):
        j=delay(qbar,r)
        initial=delay(q,1)
        mv.append([row['cell'],row['cond'],format(q,'.10f'),format(r,'.10f'),d,j,
                   'too_long' if j>d else ('shorter' if j<d else 'same'),initial])
require({x[5] for x in mv}=={3},'Check common-capacity decisions')
counts=Counter(x[6] for x in mv)
require(counts==Counter(too_long=40,same=42,shorter=70),'Check individual delays')
write('cell_comparison',['cell','condition','q','resistance_ratio','individual_years','mean_q_years','mean_q_vs_individual','fresh_resistance_years'],mv)
write('cell_summary',['currently_eligible','mean_q','same','too_long','shorter','all_landmarks','mean_saving_individual_all_landmarks_kg'],[[len(mv),round(qbar,10),counts['same'],counts['too_long'],counts['shorter'],len(diff),round(st.mean(diff),6)]])
# Repeat the seasonal threshold with the same five eligible 2020 profiles under two resistance assumptions.
cars=read('field_checks/results/vehicle_profiles')
require(len(cars)==20,'Check seasonal sample')
ss=[]
for r in [1,1.5]:
    ids=[x['id'] for x in cars if pass_now(f(x,'share_rated_2020'),r)]
    passes=[x for x in cars if x['id'] in ids and pass_now(f(x,'share_rated_2020')-.015,r)]
    actual=[x for x in cars if x['id'] in ids and pass_now(f(x,'share_rated_2021'),r)]
    ss.append([r,round(400*(e+(r-1)*ell)/(.9*K),10),len(ids),len(passes),len(actual)])
require([x[2:] for x in ss]==[[5,4,0],[5,3,0]],'Check thresholds')
write('seasonal_check',['resistance_ratio','required_retention','eligible_2020','projected_2021_fixed_1_5pp','observed_proxy_pass_2021'],ss)
# The end-only group contains the nine additional profiles that do not meet all four distance windows.
dist=[x for x in read('results/field_ratios') if f(x,'offset')==60000]
rows=[]
for lab,selection in [('all_four_bands','True'),('additional_endpoints','False'),('any_endpoints',None)]:
    g=[x for x in dist if selection is None or x['matched']==selection]
    rows.append([lab,len(g),sum(not pass_now(.9*f(x,'ratio'),1) for x in g)])
require([x[1:] for x in rows]==[[91,28],[9,4],[100,32]],'Check distance groups')
write('distance_check',['group','n','hypothetical_shortfall'],rows)
# Independent calculation for the inspection-only storage window. The delayed policy cannot deliver at t=0.
base=M[0]-S[1]*M[1]-L*.5*ell*grid[0]/eta
orders=[r for r in read('results/dated_orders') if f(r,'y')==2025 and r['window']=='now']
require(len(orders)==32,'Expected 32 storage configurations')
def contrast(row,alpha):
    Q=[K*.8*.8*100*(1-f(row,'fade'))**t for t in range(6)]
    prod=alpha*f(factors[0],'LFP_SPS')*sum(Q)/f(row,'N')
    operating=sum(q*g for q,g in zip(Q,grid))*(1/f(row,'eff')-1/.90)
    return base-max(0,prod-operating-f(row,'processing'))
def region(v,b):
    if v>b:return 'wait'
    if v< -b:return 'replace'
    return 'within_band'
def key(o):
    return [f(o,k) for k in ['fade','eff','processing','N']]
order_rows=[]
for row in orders:
    for k,alpha in [('zero',0),('quarter',.25),('half',.50),('three_quarters',.75),('full',1.)]:
        check(contrast(row,alpha),f(row,k))
    order_rows.append(key(row)+[round(f(row,'half'),6),round(f(row,'full'),6),region(f(row,'half'),50)])
write('order_check',['fade','efficiency','conversion_kg','lifetime_kwh_per_kwh','half_kg','full_kg','half_class_50kg'],order_rows)
require(Counter(row[-1] for row in order_rows)==Counter(wait=23,replace=6,within_band=3),'Order classification')
# Recurring-access factorial. Counts are design weights and do not represent frequencies in a fleet.
fact=[f(row,'net') for row in read('results/factorial')]
require(len(fact)==32768,'Unexpected design')
tols=[]
for t in [0,25,50,100]:
    c=Counter(region(v,t) for v in fact)
    tols.append([t,c['wait'],c['within_band'],c['replace'],len(fact)])
write('tolerance',['tolerance_kg','wait','within_band','replace','total'],tols)
require(tols[2][1:4]==[20905,7081,4782],'Check main tolerance')
# Verify yearly totals in the existing service ledger, by scenario and by policy.
service=read('results/service_ledger')
require(len(service)==384,'Service ledger')
keys=set()
for row in service:
    k=tuple(row[n] for n in ['rho','window','alpha','delay','year'])
    require(k not in keys,'Duplicated year')
    keys.add(k)
    check(f(row,'car_km')+f(row,'substitute_km'),L if f(row,'year')<2035 else 0)
    check(f(row,'recovered_kWh')+f(row,'reference_kWh'),K*.8*200)
print('Verified 185 cell decisions, 152 matched comparisons, 20 seasonal profiles, 100 distance profiles, 160 storage contrasts, 32,768 scenarios and 384 service rows.')

# Matched checks for the three research questions. Work at full input precision.
# (1) Conversion burden, Table 5. At inspection only, the later purchase
# cannot supply this order. Only a positive net storage credit is used.
gross=.50*K*.80*.80*100*6*f(factors[0],'LFP_SPS')/1600
cross=gross-base
require(base>50 and cross>50,'The illustrative tolerance must straddle the crossing')
conversions=[]
for cost in (100,cross-50,cross,300,cross+50,gross):
    delta=base-max(0,gross-cost)
    if cost in (100,300):
        hit=[o for o in orders if key(o)==[0,.9,cost,1600]]
        require(len(hit)==1,'Unmatched Table 5 scenario')
        check(delta,f(hit[0],'half'))
    d=round(delta,6)
    conversions.append([round(x,6) for x in (cost,gross,base,delta)]+[region(d,50)])
write('conversion_threshold',['conversion_kg','gross_avoided_production_kg','delay_before_storage_kg','delay_net_kg','class_50kg'],conversions)
# (2) Sessions repeated within cars. Keep the same 20 profiles as distance varies.
from collections import defaultdict
samples=defaultdict(list)
for v in read('field_checks/inputs/sessions'):
    year,month=divmod(int(v['stamp']),100)
    if 8<=month<=10 and f(v,'end')-f(v,'start')>=40-1e-8 and v['capacity_Ah']:
        samples[v['id'],year].append(f(v,'capacity_Ah'))
require(len(samples)==60 and min(map(len,samples.values()))>=5 and sum(map(len,samples.values()))==4009,'Session selection')
pres=[]
for car in cars:
    q=[st.median(samples[car['id'],y])/145 for y in (2019,2020,2021)]
    for y,item in enumerate(q,2019):check(item,f(car,'share_rated_'+str(y)))
    pres.append(q)
meanloss=st.mean(a-b for a,b,c in pres)
routes=[]
for km in [399,400,401]:
    cut=km*(e+.5*ell)/(.9*K)
    def eligible(fn):
        return {i for i,(a,b,c) in enumerate(pres) if a>=cut and fn(a,b)>=cut}
    fixed=eligible(lambda a,b:a-.015)
    avg=eligible(lambda a,b:a-meanloss)
    own=eligible(lambda a,b:b)
    loo=eligible(lambda a,b:a-(len(pres)*meanloss-(a-b))/(len(pres)-1))
    routes.append([km,round(cut,9),len(fixed),len(avg),len(own),len(avg&own),len(avg^own),len(loo),len(loo&own)]+
                  [round(len(group)*base/len(pres),6) for group in (fixed,avg,own)])
require([r[2:6] for r in routes]==[[20,8,5,2],[20,4,5,0],[20,0,5,0]],'Route sensitivity')
write('route_overlap',['km','required_fraction','fixed','mean','individual','shared_mean_individual','different_decisions','leave_one_out_mean','shared_loo_individual','fixed_kg_per_profile','mean_kg_per_profile','individual_kg_per_profile'],routes)
anchors=[]
for start in [.88,.90,.92]:
    cut=400*(e+.5*ell)/(.9*K)
    n=sum(start>=cut and start*b/a>=cut for a,b,c in pres)
    anchors.append([start,n,round(n*base/len(pres),6)])
require([row[1] for row in anchors]==[0,2,6],'Seasonal anchors')
write('initial_retention',['initial_fraction','eligible','mean_kg_all_20'],anchors)
# (3) Interval widths for observed events only, cross-checked against paired tests.
hist=defaultdict(list)
for v in read('inputs/pairs'):
    hist[v['cell_key']].append((f(v,'timestamp_s'),pass_now(f(v,'q'),f(v,'r10_rel'))))
gaps=[]
events={v['cell']:v for v in read('results/first_breach') if f(v,'km')==400 and f(v,'observed')==1}
for cell,obs in hist.items():
    obs.sort()
    idx=next((i for i,(_,ok) in enumerate(obs) if not ok),None)
    if idx is None:continue
    require(idx>0 and cell in events,'Unbracketed observation')
    gap=(obs[idx][0]-obs[idx-1][0])/86400
    check(gap,f(events[cell],'right_day')-f(events[cell],'left_day'))
    gaps.append(gap)
require(len(hist)==228 and len(gaps)==len(events)==166,'Event count')
write('event_resolution',['cells','observed','no_observed_shortfall','median_width_days','width_over_30_days'],
      [[len(hist),len(gaps),len(hist)-len(gaps),round(st.median(gaps),6),sum(t>30 for t in gaps)]])
# (4) Planned service. Pair grids and manufacturing paths, varying only the
# extra loss above fresh demand. The nominal resistance ratio is 1.5.
loss=[]
for rec in read('results/loss_stress'):
    if rec['curve']!='planned' or abs(f(rec,'annual')-L)>1e-5:continue
    for multiple in (1,10):
        pen=.5*ell*1000*multiple
        if abs(f(rec,'pen')-pen)>1e-7:continue
        g=rec['g'];path=rec['path'];name='NMC811_'+path
        delta=K*(f(factors[0],name)-f(factors[1],name))-L*pen/1000*f(factors[0],g)/eta
        check(delta,f(rec,'net'))
        loss.append([multiple,path,g,round(pen,9),round(delta,6),region(delta,50)])
require(len(loss)==len(set(tuple(r[:3]) for r in loss))==12,'Two loss levels, two paths and three grids')
write('loss_comparison',['multiple','production','grid','increment_Wh_per_km','delay_net_kg','class_50kg'],sorted(loss))
print('Verified Table 5 conversion threshold, local route overlap, retention anchors, event resolution and paired internal losses.')

# Equation (8). Derive everything from the annual schedules and energy inputs.
# The previous 11 outputs and the original model are left intact.
from itertools import product
curves = ['width35','width45','width55','GB_15','GB_18','GB_21','planned']
schedules = read('results/survival')
require([int(r['years_after_conditioning']) for r in schedules]==list(range(11)), 'Calendar order')
def one_year(r):
    return int(r['year'])==2025 and int(r['d'])==1
reference = {(r['curve'],r['path'],r['grid'],f(r,'r')):f(r,'delta')
             for r in read('results/decomposition') if one_year(r)}
require(len(reference)==126,'Expected 7 x 2 x 3 x 3 common-risk entries')
def km_gap(h,m):
    # Years 0,...,9 use start-of-year status. The final exit has no further travel.
    now=wait=1.
    gap=0.
    for t in range(9):
        now *= 1-h[t]*m[t]
        wait *= 1-h[t]*(1. if t==0 else m[t-1])
        gap += now-wait
    return L*gap
def row6(values):
    return [round(z,6) if isinstance(z,float) else z for z in values]
cells8=[]; summaries=[]; diagnostics=[]
for curve in curves:
    surv=[f(r,curve) for r in schedules]
    h=[1-v/u for u,v in zip(surv,surv[1:])]
    require(surv[0]==1 and all(0<=v<=1 for v in h),'Bad survival schedule')
    xmax=9*L*h[0]
    check(km_gap(h,[0]*10),xmax)
    check(km_gap(h,[1]*10),0)
    # Cross-check all 4 common test multipliers against the original program.
    for r in read('results/matched_distance'):
        if int(r['d'])==1 and r['curve']==curve and r['path']=='SPS' and f(r,'b')==0:
            check(km_gap(h,[f(r,'rho')]*10),f(r,'makeup_km'))
    # The mathematical bound covers a continuum of nondecreasing multipliers.
    # These enumerations are implementation checks only.
    checks=[km_gap(h,[rho/100]*d+[1.]*(10-d))
            for d,rho in product(range(1,11),range(101))]
    require(max(checks)<=xmax+1e-7 and len(checks)==1010,'Unexpected service difference')
    # Outside the maintained class: protection only starts after one year.
    late=km_gap(h,[1.]+[0.]*9)
    diagnostics.append(row6([curve,len(checks),min(checks),max(checks),xmax,late,late>xmax+1e-7]))
    lowers=[]
    for path,g,r in product(['SPS','SDS'],['HighRECost','LowRECost','MidCase'],[1.1238,1.5,2.]):
        prices=[K*f(t,'NMC811_'+path) for t in factors[:2]]
        operating=L*ell*(r-1)*f(factors[0],g)/eta
        d0=prices[0]-surv[1]*prices[1]-operating
        check(d0,reference[curve,path,g,r])
        bounds=[d0-b/1000*xmax for b in [50,100,200]]
        lowers.append(bounds[0])
        cells8.append(row6([curve,path,g,r,h[0],xmax,d0,*bounds]))
    summaries.append(row6([curve,len(lowers),xmax,min(lowers),max(lowers),
                           sum(x>50 for x in lowers),sum(abs(x)<=50 for x in lowers)]))
require(len(cells8)==126 and len(summaries)==7,'Wrong design')
require(all(row[5]==18 for row in summaries[:6]),'Wrong 108-case result')
require(summaries[-1][2]==0 and summaries[-1][6]>0,'Planned-service check')
require(any(r[-1] for r in diagnostics[:-1]),'Delayed-onset exception lost')
write('withdrawal_bounds',['schedule','production','grid','resistance_ratio','first_year_exit',
      'max_extra_substitute_km','common_saving_kg','lower_50g_kg','lower_100g_kg','lower_200g_kg'],cells8)
write('withdrawal_summary',['schedule','settings','max_extra_substitute_km','min_lower_50g_kg',
      'max_lower_50g_kg','above_50kg','within_50kg'],summaries)
write('withdrawal_diagnostics',['schedule','profiles_checked','min_gap_km','max_gap_km','analytical_limit_km',
      'outside_class_lagged_effect_km','outside_class_exceeds_limit'],diagnostics)
print('Verified withdrawal bounds: 108 early-exit and 18 planned-service settings, 7070 implementation checks.')
