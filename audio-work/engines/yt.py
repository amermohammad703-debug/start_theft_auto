import json,re,subprocess,time
from concurrent.futures import ThreadPoolExecutor
o=json.load(open('verified.json'))
def one(x):
    vid=re.search(r'\(YouTube (.{11})\)',x['title']).group(1).replace(' ','_')
    x['youtube']='https://www.youtube.com/watch?v='+vid
    try:
        r=subprocess.run(['yt-dlp','--skip-download','--socket-timeout','10','--print','%(license)s\t%(uploader)s',x['youtube']],capture_output=True,text=True,timeout=30)
        x['yt']=r.stdout.strip() or 'ERR '+r.stderr.strip()[-120:]
    except Exception as e:x['yt']='ERR '+type(e).__name__
    return x
with ThreadPoolExecutor(5) as ex:o=list(ex.map(one,o))
json.dump(o,open('verified.json','w'),indent=1)
for x in o:print(x['n'],x['youtube'],x['yt'])
