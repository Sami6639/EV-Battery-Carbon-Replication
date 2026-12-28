"""Recompute the discussion checks from the working analysis directory."""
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
def save(name, columns, rows):
    with (dest/(name+'.csv')).open('w', newline='', encoding='utf-8') as h:
        table = csv.writer(h,lineterminator='\n')
        table.writerow(columns.split())
        table.writerows(rows)

# Are classification disagreements evidence of predictive ability?
windows=read('validation/results/season_windows')
assert len(windows)==5
checks=[]
for w in windows:
    m,i = float(w['mae_mean_pp']),float(w['mae_individual_pp'])
    assert int(w['vehicles'])==20 and sum(int(w[t]) for t in ['mean_only','both','individual_only','neither'])==20
    assert int(w['mean_only'])+int(w['individual_only'])==int(w['changed'])
    assert i>m
    checks.append([w['sample'],int(w['changed']),int(w['both']),round(m,4),round(i,4),round(i-m,4)])
save('classification_forecast','selection disagreements shared_eligible mae_mean_pp mae_individual_pp mae_individual_less_mean_pp',checks)
assert checks[0][1:3]==[9,0] and min(r[1] for r in checks)==3 and max(r[1] for r in checks)==12
assert [int(i['passes_projected']) for i in read('additional/rq1_next_season') if i['method']!='fixed']==[0,0]

# 2025 decision and 2026 purchase. Compare the no-protection scenario and
# the minimum over allowed protective effects, prior to reuse. All units
# are km, kWh and kg CO2e, apart from explicitly marked columns.
K=77.413145
b=0.050
L1,L2=10729.496448,19312.128
factors={int(r['calendar_year']):r for r in read('results/annual_factors')}
def factor(year,key): return float(factors[year][key])
def pack(year,path): return K*factor(year,'NMC811_'+path)
surv=read('results/survival')[1]
h={key:1-float(value) for key,value in surv.items() if key not in ['years_after_conditioning','planned']}
assert len(h)==6 and len(set(h.values()))==6
charge=read('checks/charging_measurements')
assert len(charge)==311
eta=statistics.median(float(r['Efficiency']) for r in charge)/100.
ell=float(read('inputs/fastsim')[-1]['fresh_storage_loss_kwh_per_km'])
pairs=read('validation/results/measured_400km')
group=defaultdict(dict)
for row in pairs:
    cell=row['cell']
    L=float(row['km_per_year'])
    path=row['pathway']
    g=row['grid']
    r=h[row['curve']]
    # S_1 = 1-r. Retirement risk r is the baseline, not the causal effect.
    op = L*max(0,float(row['resistance_ratio'])-1)*ell*factor(2025,g)/eta
    common = pack(2025,path)-(1-r)*pack(2026,path)-op
    floor = common-9*L*b*r
    assert abs(floor-float(row['lower_bound_kg']))<1.e-6
    key=(L,cell,path,g)
    assert row['curve'] not in group[key]
    group[key][row['curve']]=(common,floor)
assert len(group)==1704 and len(pairs)==10224
slopes=[]; all_rows=[]
for L in [L1,L2]:
    for path in ['SPS','SDS']:
        chosen=[v for (km,_,p,_),v in group.items() if km==L and p==path]
        assert len(chosen)==426
        M=pack(2026,path)
        gain=M/100
        extra=9*L*b/100
        diffs=[]
        for matched in chosen:
            assert set(matched)==set(h)
            for left,right in itertools.combinations(sorted(h,key=h.get),2):
                dr=h[right]-h[left]
                # Verify the implied kg change per one percentage point
                # using all 15 schedule contrasts, within each group.
                diffs.append((matched[right][1]-matched[left][1])/(100*dr))
                assert abs((matched[right][0]-matched[left][0])/(100*dr)-gain)<1.e-6
        assert max(abs(x-(gain-extra)) for x in diffs)<1.e-6
        assert (min(diffs)>0 if L==L1 else max(diffs)<0)
        slopes.append([L,path,round(M,4),round(gain,6),round(extra,6),round(gain-extra,6),len(chosen),len(diffs)])
    values=[pair for (km,_,_,_),v in group.items() if km==L for pair in v.values()]
    common=[p[0] for p in values]
    bounds=[p[1] for p in values]
    assert len(values)==5112 and min(common)>0
    assert sum(x<0 for x in bounds)==(0 if L==L1 else 3408)
    assert sum(x>50 for x in bounds)==(5112 if L==L1 else 0)
    all_rows.append([L,len(values),round(min(common),5),round(min(bounds),5),sum(x>0 for x in common),sum(x>0 for x in bounds),sum(x<0 for x in bounds),sum(x>50 for x in bounds)])
save('withdrawal_mechanism','km_per_year path new_pack_2026_kg avoided_manufacture_per_pp_kg extra_substitute_cost_per_pp_kg net_lower_bound_change_per_pp_kg matched_groups pairwise_checks',slopes)
save('common_and_bounded','km_per_year comparisons min_common_kg min_lower_bound_kg positive_common positive_lower_bound negative_lower_bound lower_bound_over_50',all_rows)
print('Verified all 10,224 bounds and',sum(j[-1] for j in slopes),'paired differences from the same design, plus five overlapping selections.')
