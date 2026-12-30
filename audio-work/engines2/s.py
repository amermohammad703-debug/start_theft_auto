import urllib.request,urllib.parse,re,html,json
from concurrent.futures import ThreadPoolExecutor
UA={'User-Agent':'Mozilla/5.0 (X11; Linux x86_64) Chrome/130 Safari/537.36'}
def page(q):
    u='https://freesound.org/search/?'+urllib.parse.urlencode({'q':q,'f':'license:"Creative Commons 0"'})
    try:return urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=20).read().decode()
    except Exception as e:print('ERR',q,e);return ''
qs=["car engine revving exhaust","victormalloy","muscle car idle revs","car revving close","sports car idle revs exhaust","car exhaust revs","V6 engine rev","BMW engine rev","mustang engine rev","porsche rev"]
import time,os
out={x['id']:x for x in json.load(open('cand.json'))}
if True:
    for q,p in ((q,(time.sleep(5),page(q))[1]) for q in qs):
        for blk in re.split(r'(?=data-sound-id=")',p)[1:]:
            g=lambda k:(re.search(k+r'="([^"]*)"',blk) or [None,''])[1]
            i=g('data-sound-id');mp3=g('data-mp3');
            if i and mp3 and i not in out:
                out[i]=dict(id=i,mp3=mp3,title=html.unescape(g('data-title')),dur=float(g('data-duration') or 0),q=q)
json.dump(list(out.values()),open('cand.json','w'))
print(len(out))
for x in list(out.values())[28:]:
    if 6<=x['dur']<=150:print(x['id'],round(x['dur']),x['title'][:70],'|',x['q'])
