import struct,csv,json,base64,pathlib
p=pathlib.Path
data=[]
f=open("Source/Arc.mesh","rb")
rows=list(csv.DictReader(open("parts.csv")))
for j,r in enumerate(rows):
 i,n,m=struct.unpack('<iii',f.read(12))
 assert i==j and n%3==0 and m%3==0
 v=struct.unpack('<%dd'%n,f.read(n*8))
 ids=struct.unpack('<%di'%m,f.read(m*4))
 assert max(ids)<n/3 and min(ids)>=0
 encode=lambda b:base64.b64encode(b).decode()
 data.append([r['group'],r['part'],r['finish'],encode(struct.pack('<%df'%n,*[x*10 for x in v])),encode(struct.pack('<%dH'%m,*ids))])
assert not f.read(1)
page=p('Source/view.html').read_text().replace('MODEL_DATA',json.dumps(data))
for name in ['Open','Shade','System']:
 page=page.replace(name+'_PNG','data:image/png;base64,'+encode(p('Arc-'+name+'.png').read_bytes()))
p('Vela-Arc.html').write_text(page)
