"""Optional authorized RSS and public ATS feeds. No Facebook scraping."""
import re
import os
import xml.etree.ElementTree as ET
import requests
from bs4 import BeautifulSoup
from urllib.parse import urlparse, quote, parse_qs, urlunparse, urlencode


def facebook_link(url):
    p=urlparse(url or '')
    if p.hostname in ('google.com','www.google.com') and p.path=='/url':
        q=parse_qs(p.query); p=urlparse((q.get('url') or q.get('q') or [''])[0])
    if p.scheme!='https' or p.hostname not in ('facebook.com','www.facebook.com','m.facebook.com','web.facebook.com'): return ''
    path=p.path.rstrip('/')
    q=parse_qs(p.query)
    if not (re.search(r'/(posts|permalink|videos)/[^/]+',path) or path in ('/story.php','/permalink.php') and q.get('story_fbid')): return ''
    keep={k:v[0] for k,v in q.items() if k in ('id','story_fbid','fbid') and v}
    return urlunparse(('https','www.facebook.com',path,'',urlencode(keep),''))


def get_items(src, stats=None):
    stats = stats if stats is not None else {}
    kind=src['kind']; key=src.get('board',''); url=src.get('url','')
    if kind in ('greenhouse','lever') and not re.fullmatch(r'[a-zA-Z0-9_-]+',key):
        raise ValueError('Invalid board name')
    if kind=='greenhouse': url=f'https://boards-api.greenhouse.io/v1/boards/{quote(key)}/jobs?content=true'
    elif kind=='lever': url=f'https://api.lever.co/v0/postings/{quote(key)}?mode=json'
    if kind=='brave': url='https://api.search.brave.com/res/v1/web/search'
    if urlparse(url).scheme!='https': raise ValueError('HTTPS required')
    headers={'User-Agent':'LogiCuong/3.2 (career feed reader)'}
    params={}
    if kind=='brave':
        headers['X-Subscription-Token']=os.environ['BRAVE_SEARCH_API_KEY']
        params={'q':src['query'],'count':20,'freshness':'pm','safesearch':'strict'}
    r=requests.get(url,timeout=15,headers=headers,params=params)
    r.raise_for_status()
    if kind=='brave':
        rows=[(x.get('title'),x.get('url'),'',x.get('description')) for x in r.json().get('web',{}).get('results',[])]
    elif kind=='greenhouse':
        rows=[(x.get('title'),x.get('absolute_url'),(x.get('location') or {}).get('name'),x.get('content')) for x in r.json()['jobs']]
    elif kind=='lever':
        rows=[(x.get('text'),x.get('hostedUrl'),(x.get('categories') or {}).get('location'),x.get('descriptionPlain')) for x in r.json()]
    elif kind in ('rss','google_alerts'):
        root=ET.fromstring(r.content); rows=[]
        for x in root.findall('.//item'):
            rows.append((x.findtext('title'),x.findtext('link'),'',x.findtext('description')))
        for x in root.findall('.//{http://www.w3.org/2005/Atom}entry'):
            link=next((l.get('href') for l in x.findall('{http://www.w3.org/2005/Atom}link') if l.get('rel','alternate')=='alternate'),'')
            rows.append((x.findtext('{http://www.w3.org/2005/Atom}title'),link,'',x.findtext('{http://www.w3.org/2005/Atom}summary')))
    else: raise ValueError('Unknown feed kind')
    stats["received"]=len(rows)
    out=[]
    for title,url,location,desc in rows:
        if kind in ('google_alerts','brave'): url=facebook_link(url)
        if not title or urlparse(url or '').scheme!='https': continue
        title=BeautifulSoup(title, 'html.parser').get_text(' ',strip=True)
        text=BeautifulSoup(desc or '', 'html.parser').get_text(' ',strip=True)
        out.append(dict(title=title, url=url, location=location or '', company=src.get('company',''), salary='',deadline='',note=('Chưa xác minh · '+text[:450]) if kind in ('google_alerts','brave') else text[:450],source=src['name']))
    stats["valid_links"]=len(out)
    return out
