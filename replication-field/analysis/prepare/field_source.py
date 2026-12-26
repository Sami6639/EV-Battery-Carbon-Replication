"""Read numeric labels without unpickling or writing any archive member to disk.
Lu (2024), EV field datasets Tsinghua, https://doi.org/10.17632/mcsh4hnb8b.1, CC BY 4.0.
"""
from pathlib import Path
import tarfile, struct, csv, gzip, io, sys
import pandas as pd
from concurrent.futures import ProcessPoolExecutor
def parse(payload):
    # The source serialises an array then an OrderedDict in protocol 2.
    # Only the dictionary is needed. Read its five literal fields as data.
    a=payload[payload.rindex(b'X\x05\0\0\0label'):]
    lab=a[17:19].decode('ascii')
    p=a.index(b'carq')+5
    if a[p:p+1]==b'K':car=a[p+1]
    elif a[p:p+1]==b'M':car=struct.unpack_from('<H',a,p+1)[0]
    else:raise ValueError(a)
    p=a.index(b'charge_segmentq')+16
    assert a[p:p+1]==b'X'
    n=struct.unpack_from('<I',a,p+1)[0]
    seg=int(a[p+5:p+5+n])
    p=a.index(b'mileageq')+9
    assert a[p:p+1]==b'G'
    dist=struct.unpack_from('>d',a,p+1)[0]
    p=a.index(b'capacityq')+10
    if a[p:p+2]==b'K\x00':cap=0
    elif a[p:p+6]==b'cnumpy':
        assert b'f8' in a[p:]
        q=a.index(b'bh\x03X',p)+4
        size=struct.unpack_from('<I',a,q)[0]
        cap=struct.unpack('<d',a[q+4:q+4+size].decode('utf-8').encode('latin-1'))[0]
    elif a[p:p+1]==b'G':cap=struct.unpack_from('>d',a,p+1)[0]
    else:raise ValueError(a)
    return car,lab,seg,dist,cap

def process(job):
    fn,out=job
    i=int(fn.name[len('battery_dataset')])
    n=0
    with gzip.open(fn,'rb') as compressed,tarfile.open(fileobj=compressed,mode='r|',bufsize=32768) as tar,open(out/('field%d.csv'%i),'w') as fp:
        writer=csv.writer(fp);writer.writerow(['car','label','segment','mileage','capacity'])
        for member in tar:
            if not member.isfile():continue
            if member.name.endswith('label.csv'):
                labels=pd.read_csv(io.BytesIO(tar.extractfile(member).read())).set_index('car').label.to_dict()
            if '/data/' not in member.name or not member.name.endswith('.pkl'):continue
            assert member.size<100000
            blob=tar.extractfile(member).read()
            try:
                row=parse(blob);assert labels[row[0]]==int(row[1][0])
            except Exception:
                print(member.name,blob[-211:],flush=True);raise
            n+=1
            writer.writerow(row)
            if n%100000==0:print(i,n,flush=True)
            tar.members.clear()
    return n
def extract(raw,work):
    jobs=[(raw/f'battery_dataset{i}.tar.gz',work) for i in (1,2,3)]
    with ProcessPoolExecutor(3) as pool:print(list(pool.map(process,jobs)),flush=True)
if __name__=='__main__':extract(Path(sys.argv[1]),Path(sys.argv[2]))

def collapse(work,inputs):
    """Remove snippet replication and require consistent labels within a segment."""
    raw=pd.concat([pd.read_csv(work/f'field{i}.csv',float_precision='round_trip').assign(group=i) for i in (1,2,3)],ignore_index=True)
    assert len(raw)==1278277 and raw.car.nunique()==464 and raw.groupby('car').group.nunique().max()==1
    assert not raw.isna().any().any() and raw.capacity.min()>=0 and raw.mileage.min()>=0
    valid=raw.query('capacity>0 and mileage>0')
    y=valid.groupby(['group','car','segment'],sort=True).agg(distance=('mileage','median'),value=('capacity','median'),nd=('mileage','nunique'),nc=('capacity','nunique'),flag=('label','max')).reset_index()
    assert y.nd.max()==y.nc.max()==1
    y["distance"]=y["distance"].round(6)
    backward=set(y.loc[y.groupby('car').distance.diff()<0,'car'])
    z=y.groupby(['group','car','distance']).agg(value=('value','median'),flag=('flag','max')).reset_index()
    z['reversal']=z.car.isin(backward).astype(int)
    assert len(backward)==7
    results=[]
    for i,w in raw.groupby('group'):
        results.append(dict(group=i,snippets=len(w),vehicles=w.car.nunique(),blank_capacity=(w.capacity==0).sum(),
        positive_capacity=(w.capacity>0).sum(),both_positive=len(valid[valid.group==i]),segments=len(y[y.group==i]),records=len(z[z.group==i]),usable_vehicles=z[z.group==i].car.nunique(),reversals=z[(z.group==i)&(z.reversal==1)].car.nunique()))
    z.to_csv(inputs/'field_records.csv',index=False,float_format='%.12g')
    pd.DataFrame(results).to_csv(inputs/'field_flow.csv',index=False)
