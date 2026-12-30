import json,urllib.request,os,time
rows=[json.loads(l) for l in open('found.txt')]
rows=[r for r in rows if 'engine and exhaust' in r[0] or 'Tarpan239Dvandriving' in r[0]]
UA={'User-Agent':'SaltHarborGame/0.1 (https://example.org/salt-harbor; game prototype) python-urllib'}
t0=time.time()
for i,r in enumerate(rows):
    f=f'raw/{i}.opus'
    if os.path.exists(f) and os.path.getsize(f)>1000:continue
    if time.time()-t0>40:break
    try:
        d=urllib.request.urlopen(urllib.request.Request(r[4].split('?')[0],headers=UA),timeout=12).read();open(f,'wb').write(d)
    except Exception as e:print(i,e)
print('have',len(os.listdir('raw')),'of',len(rows))
