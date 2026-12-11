from pypdf import PdfReader,PdfWriter
from pypdf.generic import NameObject,ArrayObject,DictionaryObject,BooleanObject
import gzip,base64
r=PdfReader('/home/user/raw/will/res.pdf');w=PdfWriter()
for i in range(28,34): w.add_page(r.pages[i])
fields=[];seen=set()
for p in w.pages:
    for a in p.get('/Annots') or []:
        o=a.get_object();ref=a
        while '/Parent' in o: ref=o['/Parent'];o=ref.get_object()
        if id(o) in seen: continue
        seen.add(id(o));fields.append(ref)
af=r.trailer['/Root']['/AcroForm']
d=DictionaryObject();d[NameObject('/Fields')]=ArrayObject(fields)
for k in ('/DA','/DR'):
    if k in af: d[NameObject(k)]=af[k].get_object().clone(w) if k=='/DR' else af[k]
w._root_object[NameObject('/AcroForm')]=w._add_object(d)
w.write('willform.pdf')
b=open('willform.pdf','rb').read();open('willform.txt','wb').write(base64.b64encode(gzip.compress(b,9)))
rr=PdfReader('willform.pdf');print(len(rr.pages),len(rr.get_fields() or {}),len(b))
