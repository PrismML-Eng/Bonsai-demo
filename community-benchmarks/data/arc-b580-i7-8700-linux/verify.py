"""Offline recomputation of public evidence; no runtime, network or model needed."""
import collections
import hashlib
import json
import math
import re
import statistics as st
import subprocess
import sys
from pathlib import Path
HERE=Path(__file__).parent
BASE=Path(sys.argv[1]) if len(sys.argv)>1 else HERE if (HERE/'summary.json').exists() else HERE.parent
DATA=BASE/'audit-supplement' if (BASE/'audit-supplement').is_dir() else BASE
read=lambda p:json.loads(p.read_text())
summary=read(BASE/'summary.json');manifest=read(BASE/'source-manifest.json')
if (DATA/'publication-sha256.json').exists():
    for name,meta in read(DATA/'publication-sha256.json').items():
        path=BASE/name;assert path.stat().st_size==meta['bytes'] and hashlib.sha256(path.read_bytes()).hexdigest()==meta['sha256'],name
fixtures={c['id']:c for c in read(DATA/'quality-fixtures.json')};reviews=read(DATA/'manual-review.json');code_cache={}
def binding(row):
    for b in row['source_artifacts']:assert manifest['raw_artifacts'][b['id']]=={'sha256':b['sha256'],'bytes':b['bytes']}
def machine(case,result):
    cat=case['category'];text=result['text'];out={}
    if cat in ('classification','json'):
        try:value=json.loads(text)
        except ValueError:return {'pass':False,'json_valid':False,**({'correct_labels':0,'total_labels':len(case['expected'])} if cat=='classification' else {})}
        passed=value==case['expected'] and type(value)==type(case['expected'])
        if case['id']=='json':passed=passed and type(value.get('count')) is int and type(value.get('active')) is bool
        out={'pass':passed,'json_valid':True}
        if cat=='classification':out.update(correct_labels=sum(a==b for a,b in zip(value,case['expected'])) if isinstance(value,list) else 0,total_labels=len(case['expected']))
    elif cat=='tool':
        calls=result['tool_calls'];want=case['expected']
        if isinstance(want,str):passed=not calls and text.strip()==want
        else:
            try:passed=len(calls)==1 and calls[0]['name']==want['name'] and json.loads(calls[0]['arguments'])==want['arguments']
            except (ValueError,KeyError):passed=False
        out={'pass':passed}
    elif cat=='coding':
        key=(text,case['function'])
        if key not in code_cache:
            r=subprocess.run([sys.executable,'-I','-S',str(DATA/'check_code.py')],input=json.dumps({'source':text,'function':case['function']}),capture_output=True,text=True,timeout=3)
            code_cache[key]=json.loads(r.stdout)['pass']
        out={'pass':code_cache[key]}
    return out
quality=0;partial=0;profiles={};counts_report={}
for file in sorted((DATA/'quality').glob('*.json')):
    profile=read(file);key=profile['profile'];entry=summary['quality'][key];counts={};syntax=[];labels=[];metrics=[];cases={}
    for row in profile['trials']:
        binding(row);case=fixtures[row['case']];result=row['result'];score=row['score'];cat=case['category'];derived=machine(case,result)
        if cat in ('summarization','narration'):
            digest=hashlib.sha256((case['id']+'\0'+result['text']).encode()).hexdigest();assert digest==row['published_review_key']
            if not row['text_redacted']:assert digest==row['review_key']
            digest=row['review_key']
            if digest in reviews:derived['pass']=reviews[digest]['pass']
        for k,v in derived.items():
            if k in score:assert score[k]==v,(key,row['case'],k)
        c=counts.setdefault(cat,{'passed':0,'scored':0,'trials':0});c['trials']+=1
        if 'pass' in derived:c['scored']+=1;c['passed']+=int(derived['pass'] and not score.get('truncated'))
        if 'json_valid' in derived:syntax.append(derived['json_valid'])
        if 'total_labels' in derived:labels.append(derived)
        metrics.append(result);cases.setdefault(row['case'],[]).append(row['trial'])
    assert counts==entry['counts'],(key,counts,entry['counts'])
    assert {'valid':sum(syntax),'trials':len(syntax)}==entry['json_syntax']
    assert {'correct':sum(x['correct_labels'] for x in labels),'total':sum(x['total_labels'] for x in labels)}==entry['classification_labels']
    assert {r['trial'] for r in profile['trials']}==set(entry['completed_repetitions'])
    for trials in cases.values():assert len(trials)==len(set(trials))==len(entry['completed_repetitions'])
    assert st.median(r['ttft_seconds'] for r in metrics)==entry['request_aggregates']['median_ttft_seconds']
    assert st.median(r['timings']['predicted_per_second'] for r in metrics)==entry['request_aggregates']['median_generation_tokens_per_second']
    if len(entry['completed_repetitions'])==5:quality+=len(metrics)
    else:partial+=len(metrics)
    profiles[key]=profile;counts_report[key]=counts
assert quality==1095 and partial==13
contexts=read(DATA/'context-trials.json');assert len(contexts)==290
lookup={(r['backend'],r['model'],r['profile'],r['trial']):r for r in summary['context']};cg=collections.defaultdict(list)
for row in contexts:
    binding(row);key=(row['backend'],row['model'],row['profile'],row['trial']);original=lookup[key]
    assert row['response']['timings']==original['timings'] and row['metrics']==original['metrics']
    capacity=int(row['trial'].split('-')[0]);assert row['request']['prompt_token_run']=={'token_id':1000,'count':capacity-256}
    assert row['response']['tokens_predicted']==128 and row['request']['n_predict']==128
    cg[key[:3]+(capacity,)].append(row)
context_aggregates=[]
for key,rows in cg.items():
    assert len(rows)==5
    context_aggregates.append({'profile':list(key),'n':5,'median_prompt_tps':st.median(r['response']['timings']['prompt_per_second'] for r in rows),'median_generation_tps':st.median(r['response']['timings']['predicted_per_second'] for r in rows),'median_request_seconds':st.median(r['metrics']['seconds'] for r in rows),'median_output_tokens_per_gpu_joule':st.median(128/r['metrics']['gpu_card_joules'] for r in rows)})
def edit(a,b):
    prev=list(range(len(b)+1))
    for i,x in enumerate(a,1):
        row=[i]
        for j,y in enumerate(b,1):row.append(min(row[-1]+1,prev[j]+1,prev[j-1]+(x!=y)))
        prev=row
    return prev[-1]
def normalize(v):
    if isinstance(v,dict) and isinstance(v.get('shape_order'),list):v={**v,'shape_order':[x.casefold() if isinstance(x,str) else x for x in v['shape_order']]}
    return v
expected=read(DATA/'vision-expected.json');vision=read(DATA/'vision-trials.json');vision_count=0;vg={}
for key,rows in vision.items():
    check=summary['vision'][key];computed=[]
    for row in rows:
        binding(row);vision_count+=1;fixture=row['fixture'];text=row['result']['text']
        # Source record IDs retain the trial/fixture identity after path sanitization.
        candidates=[r for r in check if r['fixture']==fixture]
        if fixture=='shapes-receipt':
            try:v=normalize(json.loads(text));valid=True;passed=v==expected['shapes-receipt.png'] and type(v.get('quantity')) is int
            except (ValueError,AttributeError):valid=False;passed=False
            try:diagnostic=normalize(json.JSONDecoder().raw_decode(text[text.index('{'):])[0]);fields=sum(diagnostic.get(k)==v for k,v in expected['shapes-receipt.png'].items())
            except (ValueError,AttributeError):fields=None
            derived={'json_valid':valid,'pass':passed,'diagnostic_fields_correct':fields}
        else:
            truth=' '.join(' '.join(expected['inventory-ocr.png']['exact_lines']).split());actual=' '.join(text.split());errors=edit(truth,actual)
            derived={'character_errors':errors,'reference_characters':len(truth),'cer':errors/len(truth),'exact':actual==truth}
        assert any(all(c.get(k)==v for k,v in derived.items()) for c in candidates),(key,fixture,derived)
        computed.append({'fixture':fixture,**derived})
    # Multiset comparison catches repeated/missing trials even if outputs differ.
    keys=('fixture','json_valid','pass','diagnostic_fields_correct','character_errors','reference_characters','cer','exact')
    canon=lambda r:json.dumps({k:r[k] for k in keys if k in r},sort_keys=True)
    assert collections.Counter(map(canon,computed))==collections.Counter(map(canon,check))
    vg[key]={'trials':len(rows),'strict_receipt_passes':sum(r.get('pass',False) for r in computed),'clean_cer_median':st.median(r['cer'] for r in computed if r['fixture']=='inventory-ocr') if any(r['fixture']=='inventory-ocr' for r in computed) else None,'degraded_cer_median':st.median(r['cer'] for r in computed if r['fixture']=='inventory-ocr-degraded') if any(r['fixture']=='inventory-ocr-degraded' for r in computed) else None}
assert vision_count==95
loads=read(DATA/'loading-trials.json');load_count=0;lg={}
for key,rows in loads.items():
    group={}
    for row in rows:
        binding(row);load_count+=1;kind=row['kind'];assert row['cache']['fraction']==(0 if kind=='cold' else 1)
        times=[]
        for line in row['native_log'].splitlines():
            m=re.match(r'(\d+)\.(\d+)\.(\d+)\.(\d+) ',line);assert m,line
            a,b,c,d=map(int,m.groups());times.append(a*60+b+c/1000+d/1000000)
        assert len(times)==2
        native=times[1]-times[0];ready=row['startup']['ready_seconds'];group.setdefault(kind,[]).append((native,ready))
        assert any(x['ready_seconds']==ready and x['native_model_initialization_seconds']==native and x['cache']==row['cache'] for x in summary['load'][key][kind])
    assert len(group['cold'])==len(group['warm'])==5
    lg[key]={kind:{'n':len(v),'native_median_seconds':st.median(x[0] for x in v),'ready_median_seconds':st.median(x[1] for x in v)} for kind,v in group.items()}
assert load_count==90
result={'verified':True,'quality_full_profile_responses':quality,'quality_partial_responses_separately_excluded':partial,'quality_profiles':len(profiles),'context_trials':len(contexts),'vision_trials':vision_count,'loading_trials':load_count,'referenced_source_artifacts':len(manifest['raw_artifacts']),'quality_counts':counts_report,'context_aggregates':context_aggregates,'vision_aggregates':vg,'loading_aggregates':lg}
print(json.dumps(result,indent=2))
