"""LogiCuong: part-time logistics, public ATS, licensed RSS and Google Alerts."""
import html,json,re,urllib.request
from datetime import datetime,timezone,timedelta
from pathlib import Path

FILE=Path(__file__).with_name('jobs.json')
BOARDS=['Expeditors','BoschGroup','HMGroup','AccorHotel']
NOW=datetime.now(timezone(timedelta(hours=7)))
PT=re.compile(r'\bpart[\s-]*time\b|bán thời gian',re.I)
def fetch(url):
    req=urllib.request.Request(url,headers={'User-Agent':'LogiCuong/4.0 public posting reader'})
    with urllib.request.urlopen(req,timeout=15) as r:
        return json.load(r)

import os, hashlib, xml.etree.ElementTree as ET
from urllib.parse import urlparse,parse_qs,urlencode
from email.utils import parsedate_to_datetime
from concurrent.futures import ThreadPoolExecutor

def link(url):
    p=urlparse(url)
    if p.hostname in ('google.com','www.google.com') and p.path=='/url':
        q=parse_qs(p.query)
        p=urlparse((q.get('url') or q.get('q') or [''])[0])
    if p.scheme!='https' or p.hostname not in ('facebook.com','www.facebook.com','m.facebook.com','web.facebook.com'):return ''
    path=p.path.rstrip('/')
    if re.fullmatch(r'/(?:groups/[\w.-]+/(?:posts|permalink)|[\w.-]+/posts)/[\w.-]+',path):
        return 'https://www.facebook.com'+path
    q=parse_qs(p.query)
    if path in ('/story.php','/permalink.php') and q.get('story_fbid') and q.get('id'):
        return 'https://www.facebook.com/permalink.php?'+urlencode({k:q[k][0] for k in ('story_fbid','id')})
    return ''

def read_feed(url):
    if not re.fullmatch(r'https://www\.google\.com/alerts/feeds/\d+/\d+',url):raise ValueError()
    with urllib.request.urlopen(url,timeout=12) as response:
        return ET.fromstring(response.read(2000000))

import unicodedata
from collections import Counter
def norm(s):
    return ' '.join(''.join(c for c in unicodedata.normalize('NFD',str(s or '').lower().replace('đ','d')) if not unicodedata.combining(c)).split())

def plain(s):
    return ' '.join(re.sub('<[^>]*>',' ',html.unescape(s or '')).split())

TERMS={norm(t):t for t in ['nhân viên kho','phụ kho','soạn hàng','đóng gói','kiểm kê','phân loại hàng','phân loại bưu kiện','xử lý đơn hàng','giao nhận','giao hàng','vận đơn','điều phối xe','vận chuyển','vận tải','xuất nhập khẩu','hải quan','chứng từ xuất nhập khẩu','thu mua','chuỗi cung ứng','kho','XNK','logistics','warehouse','inventory','supply chain','fulfillment','freight','forwarding','packer','picker','dispatch','shipping','courier','purchasing','procurement','customs','stockroom','delivery driver','export','import','forwarder','fulfilment']}
ROLE=re.compile(r'\b('+'|'.join(map(re.escape,TERMS))+r')\b')
REGIONS=['Bình Thạnh','Phú Nhuận','Gò Vấp','Quận 1','Quận 3','Thủ Đức','Tân Bình','Bình Tân','Quận 7','Quận 12','Bình Chánh']
VN=r'\b(viet ?nam|vn|ha ?noi|hcmc?|tp\.? *hcm|ho chi minh|sai gon|da nang|hai phong|binh duong|dong nai|long an|bac ninh|can tho)\b'
def local(s):
    t=norm(s)
    d=next((x for x in REGIONS if re.search(r'\b'+norm(x)+r'\b',t)),None)
    if d:return d+', TP. Hồ Chí Minh'
    if re.search(r'\b(hcmc?|tp\.? *hcm|ho chi minh|sai gon)\b',t):return 'TP. Hồ Chí Minh'
    for x in ['Hà Nội','Đà Nẵng','Hải Phòng','Bình Dương','Đồng Nai','Long An','Bắc Ninh','Cần Thơ']:
        if norm(x) in t:return x
    return ''

def evaluate(title,desc,loc,mode,url,board,company,date,fb=False):
    t=norm(title); text=norm(title+' '+desc)
    role=ROLE.search(text if fb else t)
    if role and fb and role.group()=='kho' and not re.search(r'\b(kho hang|nhan vien kho|lam kho|phu kho|kho van|kho shopee|kho lazada|kho part|kho spx|kho tm|kho thuong mai|kho phan loai|tuyen kho)\b',text) and not re.search(r'\bkho\b',plain(title+' '+desc),re.I):return 'industry'
    if not role or re.search(r'\b(ke toan|thu ngan|phuc vu|ban hang|sales advisor|manager|supervisor|senior|director|truong nhom|quan ly cap cao)\b',t):return 'industry'
    if fb and (not re.search(r'\b(tuyen|can nguoi|can tim nhan vien|hiring|recruiting|ung tuyen|viec lam)\b',text) or re.search(r'\b(tim viec|ngung tuyen|da du|khong tuyen|het han|dat coc|phi ho so|nap tien)\b',text)):return 'invalid'
    city=local(loc or text)
    if not fb and not (local(loc) or re.search(VN,norm(loc))):return 'region'
    if fb and not city and re.search(r'\b(campuchia|cambodia|philippines|thai lan|lao|malaysia)\b',text):return 'region'
    part=r'\b(part[ _–-]*time|ban thoi gian|lam them theo gio)\b'
    if re.search(r'\b(khong (nhan|tuyen) part[ -]?time|full[ -]?time only|chi tuyen full[ -]?time)\b',text):return 'schedule'
    if not re.search(part,(text if fb else t+' '+norm(mode))) and not re.search(r'\b(this is a part[ -]?time position|hinh thuc.{0,10}ban thoi gian)\b',text):return 'schedule'
    if re.search(r'full[ -]?time|toan thoi gian',t) and not re.search(part,t):return 'schedule'
    clean=re.sub(r'khong (?:bat buoc|yeu cau|can) (?:tot nghiep|bang cap|kinh nghiem)|no (?:degree|experience) (?:required|needed)','',text)
    if re.search(r"\b(?:tot nghiep (?:tu |toi thieu )?(?:thpt|dai hoc|cao dang|trung cap)|bang (?:dai hoc|cao dang)|[1-9]\d*\+? (?:thang|nam|years?|months?) (?:of )?(?:kinh nghiem|experience)|bachelor.s degree|university degree|you have sales experience|previous experience within|bat buoc co kinh nghiem|yeu cau co kinh nghiem)\b",clean):return 'requirements'
    deadline=''
    m=re.search(r'(?:no later than|deadline|han nop|han ung tuyen)[^0-9]{0,22}(\d{1,2}[./-]\d{1,2}[./-]\d{4})',text)
    if m:
        try:deadline=datetime.strptime(re.sub('[.-]','/',m[1]),'%d/%m/%Y').date().isoformat()
        except ValueError:return 'invalid'
        if deadline<NOW.date().isoformat():return 'expired'
    if date and (date<NOW-timedelta(days=21 if fb else 60) and not deadline or date>NOW+timedelta(days=1)):return 'expired'
    if urlparse(url).scheme!='https' or not urlparse(url).hostname:return 'invalid'
    flags=[]
    if re.search(r'khong (can|yeu cau) (kinh nghiem|kn)|no experience required',text):flags.append('kinh nghiệm')
    if re.search(r'khong (can|yeu cau) bang cap|no degree required',text):flags.append('bằng cấp')
    if fb:title='Part-time · '+TERMS[role.group()]
    note='Cần kiểm tra ca làm, lương và điều kiện tại nguồn.'
    if flags:note+=' Trích đoạn có dấu hiệu miễn yêu cầu về '+' và '.join(flags)+'.'
    return dict(id='pt-'+hashlib.sha256(url.encode()).hexdigest()[:20],title=title[:180],company=company,location=city or ('Chưa rõ khu vực' if fb else loc),source=board,board=board,type='parttime',url=url,linkType='post',added=(date or NOW).isoformat(timespec='seconds'),deadline=deadline,checked=NOW.date().isoformat(),note=note,logisticsMatch=True)

def dt(value):
    if not value:return None
    try:d=datetime.fromisoformat(value.replace('Z','+00:00'))
    except ValueError:d=parsedate_to_datetime(value)
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)

def postings(board):
    if board in BOARDS:
        base='https://api.smartrecruiters.com/v1/companies/'+board+'/postings'
        offset=0
        for _ in range(10):
            data=fetch(base+'?country=vn&limit=100'+('&offset='+str(offset) if offset else ''))
            for j in data['content']:
                if not ROLE.search(norm(j['name'])) or not PT.search(j['name']+' '+str(j.get('typeOfEmployment'))):
                    yield 'schedule' if ROLE.search(norm(j['name'])) else 'industry';continue
                d=fetch(base+'/'+str(j['id']))
                if not d.get('active',True) or d['location'].get('country','').lower()!='vn':yield 'region';continue
                body=' '.join(plain(x.get('text')) for x in d['jobAd']['sections'].values())
                yield evaluate(d['name'],body,(d['location'].get('city') or '')+', Việt Nam',str(d.get('typeOfEmployment')),d['postingUrl'],board,d['company']['name'],dt(d['releasedDate']))
            offset+=len(data['content'])
            if offset>=data['totalFound']:return
        raise ValueError('Pagination')
    elif board in LEVER:
        data=fetch('https://api.lever.co/v0/postings/'+LEVER[board]+'?mode=json')
        if not isinstance(data,list):raise ValueError()
        for d in data:
            cat=d['categories']
            body=' '.join([d.get('descriptionPlain') or '',d.get('additionalPlain') or '']+[plain(x.get('content')) for x in d.get('lists',[])])
            yield evaluate(d['text'],body,cat.get('location') or '',cat.get('commitment'),d['hostedUrl'],board,board.split(' · ')[1],datetime.fromtimestamp(d['createdAt']/1000,timezone.utc) if d.get('createdAt') else None)
    elif board in GH:
        for d in fetch('https://boards-api.greenhouse.io/v1/boards/'+GH[board]+'/jobs?content=true')['jobs']:
            yield evaluate(d['title'],plain(d.get('content')),d['location']['name'],'',d['absolute_url'],board,board.split(' · ')[1],dt(d.get('first_published') or d.get('updated_at')))
    else:
        with urllib.request.urlopen(urllib.request.Request('https://weworkremotely.com/remote-jobs.rss',headers={'User-Agent':'LogiCuong/5.0 RSS reader','Accept':'application/rss+xml, application/xml, text/xml'}),timeout=25) as r:root=ET.fromstring(r.read(12000000))
        if root.find('channel') is None:raise ValueError()
        for e in root.findall('./channel/item'):
            org,_,title=e.findtext('title','').partition(': ')
            country=e.findtext('country','') or e.findtext('region','')
            if not re.search(VN,norm(country)) and 'anywhere in the world' not in norm(country):yield 'region';continue
            yield evaluate(title or org,plain(e.findtext('description')), 'Việt Nam · Từ xa',e.findtext('type'),e.findtext('link'),board,org,dt(e.findtext('pubDate')))

LEVER={'Lever · Ninja Van':'ninjavan','Lever · Lalamove':'lalamove'}
GH={'Greenhouse · Flexport':'flexport','Greenhouse · Peak Design':'peakdesign'}
RSS='We Work Remotely'
def collect(board,db):
    old=[r for r in db.get('automatic',[]) if r['board']==board and r['checked']>=(NOW-timedelta(days=7)).date().isoformat()]
    last=next((r for r in db.get('sources',[]) if r['board']==board),{})
    if board==RSS and last.get('at') and NOW-dt(last['at'])<timedelta(hours=1):return old,dict(last,cached=True)
    rows=[];counts=Counter();status='ok'
    try:
        for item in postings(board):
            if isinstance(item,str):counts[item]+=1
            else:rows.append(item)
    except Exception as e:
        print(board,type(e).__name__)
        rows=old;status='error'
    log=dict(board=board,at=NOW.isoformat(timespec='minutes'),status=status,count=len(rows),received=sum(counts.values())+(len(rows) if status=='ok' else 0),excluded=dict(counts))
    print(board,status,log['received'],len(rows))
    return rows,log

def get_alert(entry):
    def field(*names):
        for key in names:
            e=entry.find('{*}'+key)
            if e is not None and e.text:return e.text
        return ''
    raw=next((e.get('href') or e.text or '' for e in entry.findall('{*}link') if e.get('rel','alternate')=='alternate'),'')
    url=link(raw)
    if not url:return 'link'
    return evaluate(plain(field('title')),plain(field('content','summary','description')),'','',url,'Facebook · Google Alerts','Xem bài đăng gốc',dt(field('published','pubDate','updated')),True)

def facebook(db,reader=read_feed):
    feeds={};errors=0;found={};reports=[]
    for key,prefix in [('PARTTIME_ALERTS_FEEDS','PT'),('GOOGLE_ALERTS_FEEDS','RSS')]:
        raw=os.getenv(key,'').strip()
        if not raw:continue
        try:
            cfg=json.loads(raw)
            if not isinstance(cfg,dict):raise ValueError()
            for i,url in enumerate(cfg.values(),1):
                if isinstance(url,str) and re.fullmatch(r'https://www\.google\.com/alerts/feeds/\d+/\d+',url):
                    feeds.setdefault(url,f'{prefix} {i:02d}')
                else:errors+=1
        except ValueError:errors+=1
    old={j['url']:j for j in db.get('facebook',[]) if j.get('added','')[:10]>=(NOW-timedelta(days=21)).date().isoformat()} if feeds or errors else {}
    with ThreadPoolExecutor(max_workers=3) as pool:
        tasks=[(pool.submit(reader,u),label) for u,label in feeds.items()]
        for task,label in tasks:
            n=matched=0; reasons=Counter();status='ok'
            try:
                root=task.result()
                if root.tag.split('}')[-1] not in ('rss','feed','RDF'):raise ValueError()
                for entry in root.findall('.//{*}entry')+root.findall('.//{*}item'):
                    n+=1
                    try:item=get_alert(entry)
                    except Exception:item='invalid'
                    if isinstance(item,str):reasons[item]+=1;continue
                    url=item['url']
                    if url in found:reasons['duplicate']+=1;continue
                    if url in old:item['added']=old[url]['added']
                    found[url]=item;matched+=1
            except Exception:errors+=1;status='error'
            reports.append(dict(board=label,received=n,count=matched,status=status,excluded=dict(reasons)))
    old.update(found)
    db['facebook']=sorted(old.values(),key=lambda j:j['added'],reverse=True)[:150]
    db['fbStatus']=dict(feeds=len(feeds),received=sum(r['received'] for r in reports),matched=len(found),errors=errors,reports=reports)
    print('Alerts:',len(feeds),'feeds,',len(found),'matches,',errors,'errors')

def main():
    db=json.loads(FILE.read_text(encoding='utf-8'))
    facebook(db)
    old={r['url']:r for r in db.get('automatic',[])}
    out={};logs=[]
    with ThreadPoolExecutor(max_workers=4) as pool:
        for rows,log in pool.map(lambda b:collect(b,db),BOARDS+list(LEVER)+list(GH)+[RSS]):
            logs.append(log)
            for row in rows:
                url=row['url']
                if url in old:
                    row['id']=old[url]['id'];row['added']=old[url]['added']
                out[url]=row
    db.update(automatic=list(out.values()),sources=logs,attempted=NOW.isoformat(timespec='minutes'))
    tmp=FILE.with_suffix('.tmp')
    tmp.write_text(json.dumps(db,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    tmp.replace(FILE)
if __name__=='__main__':main()
