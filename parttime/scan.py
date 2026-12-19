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

def main():
    db=json.loads(FILE.read_text(encoding='utf-8'))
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
