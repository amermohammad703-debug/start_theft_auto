import urllib.request,re,html,json,time,os
UA={'User-Agent':'Mozilla/5.0 (X11; Linux x86_64) Chrome/130 Safari/537.36'}
C={x['id']:x for x in json.load(open('cand.json'))}
ids='113205 472610 200973 273334 438069 437997 432508 505321 873856 840305 478756 651534 213977 861293 669623 379914 555319 815853 865222 728811 818293 18620 433866 448217 881525 478757'.split()
os.makedirs('raw',exist_ok=True)
done=json.load(open('pages.json')) if os.path.exists('pages.json') else {}
t0=time.time()
for i in ids:
    if i in done or time.time()-t0>85:continue
    for a in range(3):
        try:
            r=urllib.request.urlopen(urllib.request.Request(f'https://freesound.org/s/{i}/',headers=UA),timeout=15);p=r.read().decode();url=r.geturl();break
        except Exception as e:p='';time.sleep(8)
    if not p:print(i,'page fail');continue
    lic=sorted(set(re.findall(r'https?://creativecommons\.org/(?:publicdomain/zero|licenses)/[^"\s<]+',p)))
    d=re.search(r'<meta name="description" content="([^"]*)"',p)
    mp3=C[i]['mp3'].replace('-lq.mp3','-hq.mp3')
    try:open(f'raw/{i}.mp3','wb').write(urllib.request.urlopen(urllib.request.Request(mp3,headers=UA),timeout=20).read())
    except Exception as e:print(i,'mp3',e);continue
    done[i]=dict(url=url,user=url.split('/people/')[1].split('/')[0] if '/people/' in url else '',lic=lic,title=C[i]['title'],desc=html.unescape(d.group(1))[:300] if d else '')
    json.dump(done,open('pages.json','w'))
    time.sleep(1.5)
for i,v in done.items():print(i,v['user'],v['lic'],'|',v['title'][:50],'|',v['desc'][:170].replace('\n',' '))
