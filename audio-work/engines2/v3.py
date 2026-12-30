import urllib.request,re,html,json,time,os
UA={'User-Agent':'Mozilla/5.0 (X11; Linux x86_64) Chrome/130 Safari/537.36'}
C={x['id']:x for x in json.load(open('cand.json'))}
ids='748027 369053 186940 522225 482664 349170 349171 216563 325810 679693 269771 54909'.split()
os.makedirs('raw',exist_ok=True)
done=json.load(open('pages.json')) if os.path.exists('pages.json') else {}
t0=time.time()
for i in ids:
    if i in done or time.time()-t0>85:continue
    for a in range(3):
        try:
            r=urllib.request.urlopen(urllib.request.Request(f'https://freesound.org/s/{i}/',headers=UA),timeout=15);p=r.read().decode();url=r.geturl();break
        except Exception as e:p='';time.sleep(5)
    if not p:print(i,'page fail');continue
    lic=sorted(set(re.findall(r'https?://creativecommons\.org/(?:publicdomain/zero|licenses)/[^"\s<]+',p)))
    d=re.search(r'<meta name="description" content="([^"]*)"',p)
    mp3=C[i]['mp3'].replace('-lq.mp3','-hq.mp3')
    try:open(f'raw/{i}.mp3','wb').write(urllib.request.urlopen(urllib.request.Request(mp3,headers=UA),timeout=20).read())
    except Exception as e:print(i,'mp3',e);continue
    done[i]=dict(url=url,user=url.split('/people/')[1].split('/')[0] if '/people/' in url else '',lic=lic,title=C[i]['title'],desc=html.unescape(d.group(1))[:300] if d else '')
    json.dump(done,open('pages.json','w'))
    time.sleep(1.5)
for i,v in [(i,done[i]) for i in ids if i in done]:print(i,v['user'],v['lic'],'|',v['title'][:50],'|',v['desc'][:170].replace('\n',' '))
