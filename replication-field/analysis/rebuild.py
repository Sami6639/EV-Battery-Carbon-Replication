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
    a.add_argument('--download',action='store_true',help='Get any missing source archives (around 1.51 GB total).')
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
    new=[]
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
    for file in new:
        if digest(inputs/file)!=digest(ROOT/'inputs'/file):raise ValueError('Input mismatch: '+file)
    for name in ('reproduce','field','figures','verify'):
        f=name+'.py';shutil.copyfile(ROOT/f,dest/f)
        subprocess.run([sys.executable,str(dest/f)],check=True,cwd=dest)
    ref={p.name for p in (ROOT/'results').glob('*.csv')}
    got={p.name for p in (dest/'results').glob('*.csv')}
    if got!=ref:raise ValueError(str(ref^got))
    paths=['inputs/'+x for x in new]+['results/'+x for x in sorted(ref)]
    if opt.mode!='quick':paths+=['checks/'+x for x in ['source_checks.csv','cycle_profiles.csv']]
    import csv
    with (dest/'comparison.csv').open('w',newline='') as out:
        w=csv.writer(out);w.writerow(['file','reference_sha256','new_sha256','equal'])
        for p in paths:
            r=digest(ROOT/p);v=digest(dest/p);w.writerow([p,r,v,v==r])
            if r!=v:raise ValueError('Byte difference: '+p)
    print('PASS',opt.mode,len(new),'source tables rebuilt,',len(got),'result tables identical.')
if __name__=='__main__':main()
