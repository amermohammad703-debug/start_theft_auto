import json,urllib.request,urllib.parse,re
UA={'User-Agent':'salt-harbor-dev/1.0 (game prototype; contact via repo)'}
seen=set()
for q in ['car engine revving','engine rev','car engine idle','V8 engine sound','diesel engine car','sports car acceleration','motor car driving sound','engine start car','Formula car engine','vintage car engine']:
    u='https://commons.wikimedia.org/w/api.php?'+urllib.parse.urlencode({'action':'query','format':'json','generator':'search','gsrsearch':q+' filetype:audio','gsrnamespace':6,'gsrlimit':25,'prop':'imageinfo','iiprop':'url|size|extmetadata'})
    try:d=json.load(urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=15))
    except Exception as e:print('ERR',e);continue
    for p in d.get('query',{}).get('pages',{}).values():
        if p['title'] in seen:continue
        seen.add(p['title']);ii=p['imageinfo'][0];m=ii.get('extmetadata',{})
        lic=m.get('LicenseShortName',{}).get('value','')
        if not re.search(r'CC0|Public domain|CC BY( |-)',lic) or 'SA' in lic:continue
        if re.search(r'LL-Q|pronunc|\.mid$',p['title'],re.I):continue
        print(json.dumps([p['title'],lic,round(ii.get('duration',0) or 0),ii['size']//1024,ii['url']]))
