"""Dev-set check of the page splitter on real public FAC reports (no model, no cost).
Usage: python3 scripts/real/split_eval.py  (PDFs in /mnt/user-data/uploads/Downloads/*GSAFAC*.pdf; truth = FAC summary pages: awards, findings, total federal expenditure)"""
import sys, json, pathlib, collections
sys.path.insert(0,'.')
from ember_ledger.ingest import pdf_pages, looks_scanned
from ember_ledger.split import split_package
truth={l.split('|')[0]:l.strip().split('|') for l in open('docs/real/fac_dev_truth_2024.psv')}
rows=[]
for f in sorted(pathlib.Path('/mnt/user-data/uploads/Downloads').glob('*GSAFAC*.pdf')):
    rid=f.stem
    try:
        pages=pdf_pages(f)
    except Exception as e:
        rows.append((rid,'ERR read',str(e)[:60])); continue
    sc=looks_scanned(pages)
    r={'id':rid,'pages':len(pages),'scanned':sc,'mb':round(f.stat().st_size/1e6,1),'aw':truth.get(rid,['','?'])[1],'tot':truth.get(rid,['','','','?'])[3]}
    if sc: r['split']='scanned'
    else:
        try:
            parts=split_package(pages); r['split']='ok'; r['slots']={k:len(v) for k,v in parts.items()}
            r['chars']={k:sum(len(p) for p in v) for k,v in parts.items()}
        except ValueError as e: r['split']='fail: '+str(e)[:70]
    rows.append(r)
json.dump(rows,open('/tmp/split.json','w'),indent=1)
for r in rows: print(r if isinstance(r,tuple) else (r['id'][-10:],r['pages'],r['mb'],'SCAN' if r['scanned'] else '', r['split'], r.get('slots',''), 'aw',r['aw']))
print(collections.Counter(r['split'][:4] for r in rows if isinstance(r,dict)))
# correctness: does the SEFA slot contain the FAC total expenditure?
ok=0;n=0;bad=[]
for r in rows:
    if r.get('split')!='ok': continue
    pages=pdf_pages(f"/mnt/user-data/uploads/Downloads/{r['id']}.pdf"); parts=split_package(pages)
    tot=f"{int(truth[r['id']][3]):,}"; n+=1
    if any(tot in p for p in parts['sefa']): ok+=1
    else: bad.append(r['id'][-10:])
print('split ok:',n,'| FAC total found inside the SEFA slot:',ok,'| not found:',bad)
