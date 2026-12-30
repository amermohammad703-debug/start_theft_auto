import json,urllib.request,urllib.parse,hashlib,re,html,os
UA={'User-Agent':'SaltHarborGame/0.1 (https://example.org/salt-harbor; game prototype) python-urllib'}
clips=json.load(open('clips.json'))
rows=[json.loads(l) for l in open('found.txt')]
rows=[r for r in rows if 'engine and exhaust' in r[0] or 'Tarpan239Dvandriving' in r[0]]
idx={r[0]:i for i,r in enumerate(rows)}
u='https://commons.wikimedia.org/w/api.php?'+urllib.parse.urlencode({'action':'query','format':'json','titles':'|'.join(c[3] for c in clips),'prop':'imageinfo|categories|revisions','iiprop':'url|sha1|extmetadata','cllimit':'500','rvprop':'content','rvslots':'main'})
data={};cont={}
while True:
    d=json.load(urllib.request.urlopen(urllib.request.Request(u+('&'+urllib.parse.urlencode(cont) if cont else ''),headers=UA),timeout=25))
    for p in d['query']['pages'].values():
        e=data.setdefault(p['title'],{'cats':[]})
        e['cats']+=[c['title'] for c in p.get('categories',[])]
        for k in ('imageinfo','revisions'):
            if k in p: e[k]=p[k]
    if 'continue' not in d: break
    cont=d['continue']
clean=lambda s:re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>','',s or ''))).strip()
out=[]
for n,car,lic,title,start,size in clips:
    e=data[title];ii=e['imageinfo'][0];m=ii['extmetadata'];g=lambda k:clean(m.get(k,{}).get('value',''))
    f=f'raw/{idx[title]}.opus'
    match=hashlib.sha1(open(f,'rb').read()).hexdigest()==ii['sha1']
    text=e['revisions'][0]['slots']['main']['*']
    src=re.findall(r'https?://(?:www\.)?youtu[^\s|\]}]+',text)
    review=[l.strip() for l in text.splitlines() if re.search(r'review',l,re.I)]
    out.append(dict(n=n,car=car,title=title[5:],page=ii['descriptionurl'],author=g('Artist'),credit=g('Credit'),attribution=g('Attribution'),license=g('LicenseShortName'),licenseUrl=g('LicenseUrl'),restrictions=g('Restrictions'),source=src[:1],review=review[:2],reviewCats=[c for c in e['cats'] if re.search(r'review|YouTube|licen',c,re.I)],start=start,sha1=ii['sha1'],match=match))
json.dump(out,open('verified.json','w'),indent=1)
print('match',sum(o['match'] for o in out),'of',len(out))
for o in out:print(o['n'],'|',o['author'],'|',o['credit'][:60],'|',o['attribution'],'|',o['license'],o['licenseUrl'],'|',o['restrictions'],'|',o['source'],'|',o['review'],'|',o['reviewCats'])
