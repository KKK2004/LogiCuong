"""Read public SmartRecruiters postings for Vietnam. No credentials."""
import html,json,re,urllib.request
from datetime import datetime,timezone,timedelta
from pathlib import Path
from urllib.parse import urlsplit

FILE=Path(__file__).with_name('jobs.json')
BOARDS=['Expeditors','BoschGroup','HMGroup','AccorHotel']
NOW=datetime.now(timezone(timedelta(hours=7)))
PT=re.compile(r'\bpart[\s-]*time\b|bán thời gian',re.I)
LOGISTICS=re.compile(r'\b(?:logistics?|warehouse|inventory|supply chain|fulfill?ment|shipping|freight|forwarding|forwarder|packer|picker|dispatch|courier|delivery driver|procurement|purchasing|export|import|customs|stockroom|kho|kiểm kê|soạn hàng|đóng gói|phân loại hàng|phân loại bưu kiện|xử lý đơn hàng|vận đơn|xuất nhập khẩu|xuất khẩu|nhập khẩu|xnk|hải quan|giao nhận|giao hàng|vận tải|vận chuyển|điều phối đơn|điều phối xe|điều phối giao|thu mua|mua hàng|chuỗi cung ứng)\b',re.I)
def fetch(url):
    req=urllib.request.Request(url,headers={'User-Agent':'LogiCuong/4.0 public posting reader'})
    with urllib.request.urlopen(req,timeout=15) as r:
        return json.load(r)

def parse(d,board):
    title=d['name'].strip()
    if not LOGISTICS.search(title):return
    loc=d['location']
    if not d.get('active',True) or loc.get('country','').lower()!='vn':return
    if not PT.search(title+' '+str(d.get('typeOfEmployment'))):return
    if re.search(r'full[ -]?time|toàn thời gian',title,re.I) and not PT.search(title):return
    if re.search(r'\b(manager|supervisor|senior|lead|director|internship|intern)\b|quản lý|thực tập',title,re.I):return
    sections=d['jobAd']['sections']
    def section(key):
        return ' '.join(html.unescape(re.sub('<[^>]+>',' ',sections.get(key,{}).get('text') or '')).split())
    req=section('qualifications')
    text=' '.join([req,section('additionalInformation'),section('jobDescription')])
    # Only explicitly endorsed records in the curated list can carry both confirmations.
    if re.search(r"bachelor.s degree|university degree|tốt nghiệp (?:đại học|cao đẳng|thpt)|you have sales experience|experience working with customers|previous experience within|[1-9]\d*\+? years? (?:of )?experience|[1-9]\d* năm kinh nghiệm",req,re.I):return
    m=re.search(r'(?:no later than|deadline|hạn nộp)[^0-9]{0,25}(\d{1,2}[./-]\d{1,2}[./-]\d{4})',text,re.I)
    deadline=''
    if m:
        deadline=datetime.strptime(re.sub('[.-]','/',m[1]),'%d/%m/%Y').date().isoformat()
        if deadline<NOW.date().isoformat():return
    if not deadline and datetime.fromisoformat(d['releasedDate'].replace('Z','+00:00')) < NOW-timedelta(days=60):return
    url=d['postingUrl']
    if urlsplit(url).scheme!='https' or urlsplit(url).hostname!='jobs.smartrecruiters.com':return
    city=loc.get('city') or loc.get('region') or 'Việt Nam'
    if re.search(r'ho chi minh|hồ chí minh|\bhcm\b',city+' '+(loc.get('region') or '')+' '+title,re.I):city='TP. Hồ Chí Minh'
    elif loc.get('region') and loc['region']!=city:city+=', '+loc['region']
    return dict(id='sr-'+board+'-'+str(d['id']),board=board,type='parttime',title=title,company=d['company']['name'],location=city,url=url,deadline=deadline,added=d['releasedDate'],source='SmartRecruiters · '+d['company']['name'],note='Tin từ trang tuyển dụng của doanh nghiệp. Kiểm tra yêu cầu bằng cấp, kinh nghiệm và lịch làm trước khi ứng tuyển.',checked=NOW.date().isoformat())

def scan(board):
    base='https://api.smartrecruiters.com/v1/companies/'+board+'/postings'
    offset=0
    found={}
    for page in range(10):
        result=fetch(base+'?country=vn&limit=100'+('&offset='+str(offset) if offset else ''))
        rows=result['content']
        for j in rows:
            if not LOGISTICS.search(j['name']):continue
            if not PT.search(j['name']+' '+str(j.get('typeOfEmployment'))):continue
            if not str(j['id']).isdigit():continue
            job=parse(fetch(base+'/'+str(j['id'])),board)
            if job:found[job['id']]=job
        offset+=len(rows)
        if offset>=result['totalFound']:return list(found.values())
        if not rows:break
    raise ValueError('Incomplete list')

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

def extract(entry):
    def field(*names):
        for name in names:
            e=entry.find('{*}'+name)
            if e is not None and e.text:return e.text
        return ''
    raw=next((e.get('href') or e.text or '' for e in entry.findall('{*}link') if e.get('rel','alternate')=='alternate'),'')
    url=link(raw)
    if not url:return
    stamp=field('published','pubDate','updated')
    if stamp:
        try:when=datetime.fromisoformat(stamp.replace('Z','+00:00'))
        except ValueError:when=parsedate_to_datetime(stamp)
        if not when.tzinfo:when=when.replace(tzinfo=timezone.utc)
        if when<NOW-timedelta(days=21) or when>NOW+timedelta(days=1):return
    text=' '.join(re.sub('<[^>]*>',' ',html.unescape(field('title')+' '+field('content','summary','description'))).split())
    term=LOGISTICS.search(text)
    if not term or not PT.search(text) or not re.search(r'tuyển|cần tìm nhân viên|cần người|hiring|recruiting|ứng tuyển|việc làm',text,re.I):return
    if re.search(r'tìm việc|ngừng tuyển|đã đủ|không tuyển|hết hạn|đặt cọc|phí hồ sơ|nạp tiền|tốt nghiệp (?:THPT|đại học|cao đẳng)|\d+\s*(tháng|năm) kinh nghiệm',text,re.I):return
    district=next((x for x in ['Bình Thạnh','Gò Vấp','Phú Nhuận','Quận 1','Quận 3','Thủ Đức','Tân Bình','Bình Tân'] if re.search(r'\b'+x+r'\b',text,re.I)),None)
    city=(district+', ' if district else '')+'TP. Hồ Chí Minh' if district or re.search(r'\b(hcm|tphcm|hồ chí minh|sài gòn)\b',text,re.I) else ''
    # Publish only a short category and the direct post URL, never personal details.
    name='Part-time · '+term.group().lower()
    for keyword in ['soạn hàng','đóng gói','kiểm kê','phân loại hàng','giao nhận','giao hàng','nhân viên kho','xuất nhập khẩu','điều phối xe']:
        if keyword in text.lower():name='Part-time · '+keyword;break
    return dict(id='fb-'+hashlib.sha256(url.encode()).hexdigest()[:18],type='parttime',title=name,location=city,company='Xem bài đăng gốc',source='Facebook · Google Alerts',url=url,linkType='post',added=(when if stamp else NOW).isoformat(timespec='seconds'),deadline='',note='Chưa xác minh. Mở bài gốc để kiểm tra nơi làm, ca, lương, bằng cấp và kinh nghiệm.',board='Facebook')

def facebook(db,reader=read_feed):
    urls=set();errors=0;received=0;found={}
    for key in ['GOOGLE_ALERTS_FEEDS','PARTTIME_ALERTS_FEEDS']:
        value=os.getenv(key,'').strip()
        if not value:continue
        try:
            feeds=json.loads(value)
            if not isinstance(feeds,dict):raise ValueError()
            for url in feeds.values():
                if isinstance(url,str) and re.fullmatch(r'https://www\.google\.com/alerts/feeds/\d+/\d+',url):urls.add(url)
                else:errors+=1
        except ValueError:errors+=1
    old={j['url']:j for j in db.get('facebook',[]) if j.get('added','')[:10]>=(NOW-timedelta(days=21)).date().isoformat()} if urls or errors else {}
    with ThreadPoolExecutor(max_workers=3) as pool:
        for task in [pool.submit(reader,u) for u in sorted(urls)]:
            try:root=task.result()
            except Exception:errors+=1;continue
            for entry in root.findall('.//{*}entry')+root.findall('.//{*}item'):
                received+=1
                try:item=extract(entry)
                except Exception:errors+=1;continue
                if item:
                    if item['url'] in old:item['added']=old[item['url']]['added']
                    found[item['url']]=item
    old.update(found)
    db['facebook']=sorted(old.values(),key=lambda j:j['added'],reverse=True)[:150]
    db['fbStatus']=dict(feeds=len(urls),received=received,matched=len(found),errors=errors)
    print('Facebook Alerts',db['fbStatus'])


def main():
    db=json.loads(FILE.read_text(encoding='utf-8'))
    facebook(db)
    old=db.get('automatic',[])
    current=[];log=[]
    for board in BOARDS:
        try:
            rows=scan(board)
            status='ok'
        except Exception as e:
            status='error'
            print(board,type(e).__name__,str(e)[:120])
            rows=[j for j in old if LOGISTICS.search(j['title']) and j['board']==board and j['checked']>=(NOW-timedelta(days=7)).date().isoformat()]
        current.extend(rows)
        log.append(dict(board=board,status=status,count=len(rows)))
        print(board,status,len(rows))
    db.update(automatic=current,attempted=NOW.isoformat(timespec='minutes'),sources=log)
    tmp=FILE.with_suffix('.tmp')
    tmp.write_text(json.dumps(db,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    tmp.replace(FILE)
if __name__=='__main__':main()
