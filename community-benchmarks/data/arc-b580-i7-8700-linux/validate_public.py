"""Check this contribution's native/storage numbers, tables, links and public scope."""
import collections
import hashlib
import json
import re
import statistics as st
import subprocess
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[2];CB=REPO/'community-benchmarks'
NAME='sycl-vulkan-cpu-arc-b580-i7-8700-linux.md'
read=lambda p:json.loads(p.read_text())
runs=read(HERE/'native-pp512-tg128.json');assert len(runs)==37
models=read(HERE/'models.json');assert len(models)==10 and len({r['model'].split('-PQ2_0')[0].split('-PTQ1_0')[0] for r in runs})==9
labels={'cpu':'CPU (6 threads)','vulkan':'Vulkan baseline','sycl-local':'SYCL baseline','sycl-local-xmx':'SYCL XMX (released commit)'}
folders={'1':'ternary-bonsai','2':'bonsai2','2.5':'bonsai25'};samples=0
for run in runs:
    assert run['model']+'.gguf' in {m['filename'] for m in models}
    command=run['command']['argv'];assert command[command.index('-r')+1]=='5' and command[command.index('-t')+1]=='6'
    expected_ngl=0 if run['backend']=='cpu' else 99;assert command[command.index('-ngl')+1]==str(expected_ngl)
    for row in run['raw']:
        assert row['build_commit']=='41c86f7d6' and row['n_batch']==2048 and row['n_ubatch']==512 and row['n_threads']==6 and row['n_gpu_layers']==expected_ngl
        assert row['type_k']==row['type_v']=='q4_0' and row['flash_attn']==1
        assert len(row['samples_ts'])==len(row['samples_ns'])==5;samples+=5
        n=row['n_prompt']+row['n_gen'];rates=[n*1e9/ns for ns in row['samples_ns']]
        assert abs(st.mean(rates)-row['avg_ts'])<=max(.001,row['avg_ts']*.000001),(run['model'],row['avg_ts'],st.mean(rates))
        assert abs(st.stdev(rates)-row['stddev_ts'])<=max(.001,row['stddev_ts']*.0001)
    pp,tg=run['raw'];report=(CB/folders[run['family']]/NAME).read_text()
    packing='PTQ1_0' if 'PTQ1_0' in run['model'] else 'PQ2_0'
    expected='| '+' | '.join([run['size'],packing,labels[run['backend']],f"{pp['avg_ts']:.4f} ± {pp['stddev_ts']:.4f}",f"{tg['avg_ts']:.4f} ± {tg['stddev_ts']:.4f}"])+' |'
    assert expected in report,(run['model'],run['backend'])
    env=run['command']['environment'];keys=('GGML_SYCL_PTQ1_T2','GGML_SYCL_FA_DEC_DPAS','GGML_SYCL_T2_W8A8_MIN')
    if run['backend']=='sycl-local-xmx':assert [env[k] for k in keys]==['all','1','0']
    else:assert not any(k in env for k in keys)
assert samples==370
assert (CB/'README.md').read_text().count(NAME)==37
for family in folders:
    assert (CB/folders[family]/'README.md').read_text().count(NAME)==sum(r['family']==family for r in runs)
# Validate storage group statistics from the60 trial values rather than copying means.
storage=read(HERE/'storage-metrics.json');assert len(storage['trials'])==60
for group in storage['groups']:
    rows=[r for r in storage['trials'] if (r['model'],r['placement'],r['kind'])==(group['model'],group['placement'],group['kind'])]
    assert len(rows)==5 and {r['rep'] for r in rows}==set(range(5))
    for name,stats in group['metrics'].items():
        values=[r[name] for r in rows if r[name] is not None]
        if stats is None:assert not values
        else:
            assert len(values)==stats['n']
            assert abs(st.mean(values)-stats['mean'])<max(1e-9,abs(stats['mean'])*1e-12)
            assert abs((st.stdev(values) if len(values)>1 else 0)-stats['stdev'])<max(1e-9,abs(stats['stdev'])*1e-12)
# Only new reports/data and the three relevant indexes are part of this contribution.
files=[HERE/p for p in []]+list(HERE.rglob('*'))+[CB/f/NAME for f in folders.values()]+[CB/f/'README.md' for f in folders.values()]+[CB/'README.md']
private=re.compile(r'/home/[^/]+/|/mnt/[^/]+/|192\.168\.|BEGIN.{0,20}PRIVATE KEY|gh[pousr]_[a-zA-Z0-9]{20,}|Bearer\s+[A-Za-z0-9._-]{16}',re.I)
# Exclude this scanner's own negative-pattern literals; source strings are not data.
for p in files:
    if not p.is_file() or '__pycache__' in p.parts or p.suffix=='.png' or p.name=='validate_public.py':continue
    text=p.read_text();matches=list(private.finditer(text));assert not matches,(str(p),[m.group(0) for m in matches[:3]])
    if p.suffix=='.md':
        for target in re.findall(r'\]\(([^)]+)\)',text):
            if target.startswith(('https://','http://','#')):continue
            assert (p.parent/target.split('#')[0]).exists(),(p,target)
        # Table rows must agree with the nearest header's number of columns.
        width=None
        for line in text.splitlines():
            if line.startswith('|'):
                columns=len(re.split(r'(?<!\\)\|',line))-2
                if width is None:width=columns
                assert columns==width,(p,line)
            else:width=None
# Verify all hashes after the package's final publication manifest has been created.
if (HERE/'publication-sha256.json').exists():
    for name,m in read(HERE/'publication-sha256.json').items():
        p=HERE/name;assert p.stat().st_size==m['bytes'] and hashlib.sha256(p.read_bytes()).hexdigest()==m['sha256'],name
r=subprocess.run([sys.executable,str(HERE/'verify.py')],capture_output=True,text=True,timeout=60);assert r.returncode==0,r.stderr
report=json.loads(r.stdout);assert report['quality_full_profile_responses']==1095 and report['context_trials']==290 and report['vision_trials']==95 and report['loading_trials']==90
print(json.dumps({'native_runs':37,'native_rows':74,'timed_samples':samples,'language_models':9,'storage_loads':60,'secondary_recomputed':True,'scope_links_tables_sanitization':'PASS'}))
