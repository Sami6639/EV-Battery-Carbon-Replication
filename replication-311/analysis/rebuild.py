"""Create a separate build and compare with the published numeric outputs."""
import argparse,hashlib,json,os,shutil,sys,subprocess,urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def digest(f):
    with f.open("rb") as fd:return hashlib.file_digest(fd,'sha256').hexdigest()
def fetch(m,raw,download):
    p=raw/m['filename']
    if not p.exists() and download:
        url=m['url']
        if 'api' in m:
            try:
                with urllib.request.urlopen(m['api'],timeout=45) as h:
                    url=json.load(h)['url']
                if not url.startswith('https://'):raise ValueError('Expected an HTTPS source')
            except Exception:
                url=m['url']
        tmp=p.with_suffix(p.suffix+'.part')
        with urllib.request.urlopen(url,timeout=240) as r,tmp.open('wb') as w:
            shutil.copyfileobj(r,w,1024**2)
        if digest(tmp)!=m['sha256']:raise ValueError('Download mismatch: '+p.name)
        tmp.replace(p)
    if not p.is_file():raise FileNotFoundError(f'{p}: supply source or include --download')
    if digest(p)!=m['sha256'] or p.stat().st_size!=m['bytes']:raise ValueError('Source mismatch: '+p.name)
    print('Verified',p.name,flush=True)
def main():
    if not __debug__:raise SystemExit('Run with assertions enabled')
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('--raw',type=Path,default=ROOT/'raw')
    a.add_argument('--out',type=Path,default=ROOT/'build')
    a.add_argument('--download',action='store_true',help='Get any missing source archives (around 1.75 GB total).')
    a.add_argument('--mode',choices=['all','lab','quick'],default='all')
    opt=a.parse_args()
    raw=opt.raw.resolve();dest=opt.out.resolve()
    if dest.exists():raise SystemExit('Choose a new --out directory to protect earlier results')
    if opt.mode!='quick':
        raw.mkdir(exist_ok=True,parents=True)
        for rec in json.loads((ROOT/'prepare/sources.json').read_text()):
            if opt.mode=='all' or rec['filename'].startswith('cell'):fetch(rec,raw,opt.download)
    dest.mkdir(parents=True)
    inputs=dest/'inputs';checks=dest/'checks';inputs.mkdir();checks.mkdir()
    os.environ['MPLCONFIGDIR']=str(dest/'.mpl')
    sys.path.insert(0,str(ROOT/'prepare'))
    new=['p14_charging_conversion.parquet','delay.csv','cell_weighting.csv','storage_thresholds.csv']
    os.environ['SOURCE_DATE_EPOCH']='1798243200'
    from charger.prepare_charging import build as rebuild_charging
    rebuild_charging(dest)
    if opt.mode!='quick':new+=['pairs.csv','fastsim.csv']
    if opt.mode=='all':new+=['field_flow.csv','field_records.csv']
    for file in (ROOT/'inputs').iterdir():
        if file.is_file() and file.name not in new:shutil.copyfile(file,inputs/file.name)
    if opt.mode!='quick':
        import lab
        lab.rebuild(raw,inputs,checks)
    if opt.mode=='all':
        import field_source
        field_source.extract(raw,dest)
        field_source.collapse(dest,inputs)
    (dest/'prepare').mkdir()
    shutil.copyfile(ROOT/'prepare/benchmarks.py',dest/'prepare/benchmarks.py')
    subprocess.run([sys.executable,str(dest/'prepare/benchmarks.py')],check=True)
    for file in new:
        if digest(inputs/file)!=digest(ROOT/'inputs'/file):raise ValueError('Input mismatch: '+file)
    for name in ('reproduce','field','additional','sensitivity','joint','extensions','robustness','decision_checks','policy_checks','boundary_checks','verify_findings','verify_discussion','verify_decisions','usable_energy','tables','figures','verify'):
        if name=='additional':
            fd=dest/'field_checks'
            shutil.copytree(ROOT/'field_checks',fd,ignore=shutil.ignore_patterns('results','__pycache__'))
            sub=fd/'inputs'
            if opt.mode=='all':
                for file in ['registrations.csv','session_flow.csv','sessions.csv']:(sub/file).unlink()
                subprocess.run([sys.executable,str(fd/'extract.py'),str(raw)]+(['--download'] if opt.download else []),check=True)
            shutil.copyfile(inputs/'fastsim.csv',sub/'fastsim.csv')
            for file in ['survival.csv','annual_factors.csv']:shutil.copyfile(dest/'results'/file,sub/file)
            import pandas as pd
            pd.read_csv(dest/'results/decomposition.csv').query('year==2025 and d==1').to_csv(sub/'decomposition.csv',index=False,float_format='%.12g')
            for prog in ['analyse.py','verify.py']:subprocess.run([sys.executable,str(fd/prog)],check=True)
        if name=='joint':
            (dest/'validation').mkdir(exist_ok=True)
            shutil.copyfile(ROOT/'validation/audit.py',dest/'validation/audit.py')
            subprocess.run([sys.executable,str(dest/'validation/audit.py')],check=True,cwd=dest)
        f=name+'.py';shutil.copyfile(ROOT/f,dest/f)
        subprocess.run([sys.executable,str(dest/f)],check=True,cwd=dest)
    ref={p.name for p in (ROOT/'results').glob('*.csv')}
    got={p.name for p in (dest/'results').glob('*.csv')}
    if got!=ref:raise ValueError(str(ref^got))
    paths=['inputs/'+x for x in new]+['results/'+x for x in sorted(ref)]
    if opt.mode!='quick':paths+=['checks/'+x for x in ['source_checks.csv','cycle_profiles.csv']]
    extra={p.name for p in (ROOT/'field_checks/results').glob('*.csv')}
    assert extra=={p.name for p in (fd/'results').glob('*.csv')} and len(extra)==12
    paths+=['field_checks/results/'+x for x in sorted(extra)]
    if opt.mode=='all':paths+=['field_checks/inputs/'+x for x in ['registrations.csv','session_flow.csv','sessions.csv']]
    for folder,count in [('additional',8),('tables',7),('inference',25)]:
        produced={x.name for x in (dest/folder).glob('*.csv')}
        assert len(produced)==count and produced=={x.name for x in (ROOT/folder).glob('*.csv')}
        paths+=[folder+'/'+name for name in sorted(produced)]
    paths+=['checks/'+x+'.csv' for x in ['charging_join_trace','charging_measurements','charging_reconciliation']]
    for idx in range(1,6):
        for suffix in ('pdf','png'):
            rel=f'figures/Figure_{idx}.{suffix}'
            assert (dest/rel).stat().st_size>1000 and digest(dest/rel)==digest(ROOT/rel),rel
    import csv
    extra_check=sorted(p.name for p in (dest/'validation/results').glob('*.csv'))
    assert len(extra_check)==49
    paths+=['validation/results/'+x for x in extra_check]
    with (dest/'comparison.csv').open('w',newline='') as out:
        w=csv.writer(out);w.writerow(['file','reference_sha256','new_sha256','equal'])
        for p in paths:
            r=digest(ROOT/p);v=digest(dest/p);w.writerow([p,r,v,v==r])
            if r!=v:raise ValueError('Byte difference: '+p)
    print('PASS',opt.mode,len(paths),'files identical, 40 core results, 8 additional results, 49 validation and 25 inference files, 5 tables (7 panels) and 5 figures produced.')
if __name__=='__main__':main()
