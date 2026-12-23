import json,os,re,datetime as dt,requests
from urllib.parse import urljoin
from bs4 import BeautifulSoup
D=json.loads(open('data.js',encoding='utf-8').read().split('=',1)[1])
H={'User-Agent':'Mozilla/5.0 (personal job alert)'}
GOOD=re.compile(r'\b(intern|graduate|fresher|trainee|associate|junior|new grad|university|off.?campus|sde[- ]?(1|i)|engineer (1|i))\b',re.I)
BAD=re.compile(r'\b(senior|sr|staff|lead|principal|manager|director|ii|iii)\b',re.I)
IN=re.compile(r'india|bangalore|bengaluru|chennai',re.I)
ok=lambda t:GOOD.search(t) and not BAD.search(t)

def get(u): return requests.get(u,headers=H,timeout=15)
def boards(name):
    s=re.sub('[^a-z0-9]','',name.lower())
    for url,parse in [
      (f'https://boards-api.greenhouse.io/v1/boards/{s}/jobs',lambda d:[(x['title'],x['location']['name'],x['absolute_url']) for x in d['jobs']]),
      (f'https://api.lever.co/v0/postings/{s}?mode=json',lambda d:[(x['text'],x['categories'].get('location',''),x['hostedUrl']) for x in d]),
      (f'https://api.ashbyhq.com/posting-api/job-board/{s}',lambda d:[(x['title'],x.get('location',''),x['jobUrl']) for x in d['jobs']])]:
        try:
            r=get(url)
            if r.ok: return [(t,u) for t,l,u in parse(r.json()) if ok(t) and IN.search(l or '')]
        except Exception: pass

def page(u):
    try:
        r=get(u); r.raise_for_status()
        a=BeautifulSoup(r.text,'html.parser').find_all('a',href=True)
        out=[(x.get_text(' ',strip=True)[:120],urljoin(r.url,x['href'])) for x in a]
        return [(t,l) for t,l in out if ok(t)] or None
    except Exception: return None

def send(msg):
    r=requests.post(f"https://api.telegram.org/bot{os.environ['TG_TOKEN']}/sendMessage",data={'chat_id':os.environ['TG_CHAT'],'text':msg[:4000]},timeout=20)
    r.raise_for_status()

try: F=json.load(open('found.json'))
except FileNotFoundError: F={'jobs':[],'reminded':[]}
first='checked' not in F
seen={j['u'] for j in F['jobs']}
now=dt.datetime.now(dt.timezone.utc); new=[]; blind=[]
for c in D['companies']:
    res=boards(c['n'])
    if res is None: res=page(c['url']) if c['url'] else None
    if res is None: blind.append(c['n']); continue
    for t,u in res:
        if u not in seen:
            seen.add(u); new.append({'c':c['n'],'t':t,'u':u,'at':now.isoformat()})
# Fresher job sites: catch posts naming any listed company, even if its own site can't be read
import xml.etree.ElementTree as ET
def alias(n):
    if n=='Target India': return n
    if n.startswith('HP '): return 'HPE|HP Enterprise'
    return re.escape(re.sub(r" \(.*| Corporation| India| USI| Global Tech| Systems| GBS| Labs| Energy|'s","",n))
for feed in ['https://offcampusjobs4u.com/feed/','https://www.fresheroffcampus.com/feed/']:
    try:
        items=ET.fromstring(get(feed).content).findall('.//item')
        print(feed,len(items),'posts read')
    except Exception as e:
        print('FEED FAILED',feed,e); continue
    for it in items:
        t,u,d=(it.findtext(k) or '' for k in ('title','link','description'))
        if '2027' in t+d and '2026' not in t+d: continue
        for c in D['companies']:
            if re.search(rf"(?<!\w)(?:{alias(c['n'])})(?!\w)",t,re.I) and u not in seen:
                seen.add(u); new.append({'c':c['n'],'t':t,'u':u,'at':now.isoformat()})
if first:
    send(f"Radar is on. {len(new)} openings already listed. {len(blind)} companies can't be read automatically; see the dashboard.")
else:
    for i in range(0,len(new),8):
        send('New openings\n\n'+'\n\n'.join(f"{j['c']}: {j['t']}\n{j['u']}" for j in new[i:i+8]))
today=(now+dt.timedelta(hours=5,minutes=30)).date()
for n,d in D['deadlines']:
    left=(dt.date.fromisoformat(d)-today).days; key=f'{n}{today}'
    if 0<=left<=3 and key not in F['reminded']:
        send(f'Deadline: {n} on {d} ({left} days left)'); F['reminded'].append(key)
F.update(jobs=new+F['jobs'],blind=blind,checked=now.isoformat())
json.dump(F,open('found.json','w'),indent=1)
print(len(new),'new,',len(blind),'unreadable')
