"""Verify the single-applicant PNG + one-page PDF regression fixture. Trusted test archives only."""
import io, json, sys, hashlib
from pathlib import Path
from zipfile import ZipFile

def require(ok, message):
    if not ok: raise ValueError(message)

def clean(z):
    require(len(z.namelist())==len(set(z.namelist())) and z.testzip() is None,'duplicate ZIP member or CRC failure')

def run(result, personal, college, png, pdf):
    r=json.loads(result.read_text(encoding='utf-8-sig'))
    ids=r['materialIds']
    require(len(set(ids))==len(ids)==2,'expected two material IDs')
    sources=[png.read_bytes(),pdf.read_bytes()]
    require(sources[0].startswith(b'\x89PNG') and sources[1].startswith(b'%PDF-'),'wrong input formats')
    expected=dict(zip(ids,sources))
    def inspect(z):
        clean(z)
        m=json.loads(z.read('版本清单.json'))
        require(m['formal'] and m['term']==r['term'] and str(m['batchId'])==str(r['batch']),'snapshot mismatch')
        with ZipFile(io.BytesIO(z.read('填报明细.xlsx'))) as sheet:
            clean(sheet)
            require('xl/workbook.xml' in sheet.namelist(),'missing workbook')
        require(z.read('填报说明.pdf').startswith(b'%PDF-'),'missing instructions')
        rows=[x for x in m['items'] if x['appNo']==r['appNo']]
        originals=[n for n in z.namelist() if '/原件/' in n and not n.endswith('/')]
        images=[n for n in z.namelist() if '/上传图片/' in n and not n.endswith('/')]
        if not rows:
            require(not originals and not images,'unexpected attachments in another student package')
            return None
        require(len(rows)==1 and len(originals)==2 and len(images)==2,'wrong counts')
        item=rows[0]
        uid=str(m['student']['userId'])
        require(str(item['studentId'])==uid,'owner mismatch')
        if r.get('studentNo'): require(str(m['student']['studentNo'])==str(r['studentNo']),'student number mismatch')
        require(float(item['finalValue'])==float(r['score']),'score mismatch')
        materials={x['materialNo']:x for x in item['materials']}
        require(len(item['materials'])==2 and set(materials)==set(ids),'material manifest mismatch')
        for mid, original in expected.items():
            names=[n for n in originals if Path(n).stem==mid]
            require(len(names)==1 and z.read(names[0])==original,'original mismatch '+mid)
            require(hashlib.sha256(original).hexdigest()==materials[mid]['sha256'].lower(),'manifest hash mismatch')
        require({Path(n).name for n in images}=={ids[0]+'.png',ids[1]+'-page-1.png'},'wrong preview images')
        for n in images: require(z.read(n).startswith(b'\x89PNG'),'preview format')
        return uid
    with ZipFile(personal) as z: owner=inspect(z)
    require(owner is not None,'personal application missing')
    with ZipFile(college) as z:
        clean(z)
        scope=json.loads(z.read('scope-manifest.json'))
        names=[n for n in z.namelist() if n.endswith('.zip')]
        require(len(names)==len(scope)==int(r['students']) and set(names)=={x['file'] for x in scope},'roster count or filename mismatch')
        seen=set()
        found=[]
        for x in scope:
            job=x['job']
            uid=str(job['student_id'])
            require(uid not in seen and job['status']=='SUCCEEDED' and str(job['batch_id'])==str(r['batch']),'duplicate or incomplete job')
            seen.add(uid)
            with ZipFile(io.BytesIO(z.read(x['file']))) as sub:
                require(str(json.loads(sub.read('版本清单.json'))['student']['userId'])==uid,'wrong nested owner')
                who=inspect(sub)
                if who: found.append(who)
        require(found==[owner],'application missing or repeated')
    print('PASS: roster',len(seen),'one matching student, two originals, two PNG previews')

if __name__=='__main__':
    if len(sys.argv)!=6: sys.exit('Usage: check_college_zip.py result.json personal.zip college.zip screen.png evidence.pdf')
    try: run(*map(Path,sys.argv[1:]))
    except Exception as exc: sys.exit('FAIL: '+str(exc))
