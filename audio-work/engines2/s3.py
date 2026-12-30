import urllib.request,urllib.parse,re,html,json,time
UA={'User-Agent':'Mozilla/5.0 (X11; Linux x86_64) Chrome/130 Safari/537.36'}
old={x['id'] for x in json.load(open('cand.json'))}
out={}
for q in ['engine loop','car engine loop seamless','constant rpm engine','car engine steady rpm','engine sound for game loop','racing game engine loop','car interior engine steady driving','motor loop car','v8 loop','engine hum car smooth']:
    u='https://freesound.org/search/?'+urllib.parse.urlencode({'q':q,'f':'license:"Creative Commons 0"'})
    try:p=urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=15).read().decode()
    except Exception as e:print('ERR',q,e);time.sleep(8);continue
    for blk in re.split(r'(?=data-sound-id=")',p)[1:]:
        g=lambda k:(re.search(k+r'="([^"]*)"',blk) or [None,''])[1]
        i=g('data-sound-id');mp3=g('data-mp3')
        if i and mp3 and i not in old and i not in out:out[i]=dict(id=i,mp3=mp3,title=html.unescape(g('data-title')),dur=float(g('data-duration') or 0),q=q)
    time.sleep(4)
json.dump(out,open('cand3.json','w'))
for x in out.values():
    if 1.5<=x['dur']<=200 and re.search(r'engine|car|motor|v8|v6|rpm|drive|vehicle',x['title'],re.I):print(x['id'],round(x['dur']),x['title'][:60],'|',x['q'])
