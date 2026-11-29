"""Quét tin thực tập và việc làm không cần kinh nghiệm ngành logistics từ các trang tuyển dụng công khai và cập nhật data/jobs.json.

Chạy tự động bằng GitHub Actions (.github/workflows/update.yml), hoặc chạy tay:
    pip install requests beautifulsoup4
    python scraper/scrape.py

Mỗi nguồn chạy độc lập: một trang lỗi hay đổi giao diện thì các nguồn khác vẫn chạy.
"""
import json
import os
import hashlib
import unicodedata
from feeds import get_items, facebook_link
import re
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "jobs.json"
VN = timezone(timedelta(hours=7))
NOW = datetime.now(VN)

# ---- Cấu hình nguồn -------------------------------------------------------
# kind="intern": chỉ lấy tin có chữ thực tập/intern.
# kind="fresher": trang lọc "Không yêu cầu kinh nghiệm"; lấy tin có từ khoá logistics (tin thực tập vẫn xếp vào Thực tập).
# need_kw=True: chỉ lấy tin có từ khoá logistics trong tên.
CV_LINK = r"careerviet\.vn/vi/tim-viec-lam/[^/]+\.[0-9A-Fa-f]+\.html"
SOURCES = [
    {"name": "TopCV", "url": "https://www.topcv.vn/tim-viec-lam-thuc-tap-sinh-kcr711", "pages": 3,
     "page_param": "page", "link": r"topcv\.vn/viec-lam/[^/]+/\d+\.html", "need_kw": False, "kind": "intern"},
    {"name": "CareerViet", "url": "https://careerviet.vn/viec-lam/logistics-ke1-vi.html", "pages": 1,
     "link": r"careerviet\.vn/vi/tim-viec-lam/[^/]+\.[0-9A-Fa-f]+\.html", "need_kw": True, "kind": "intern"},
    {"name": "CareerViet", "url": "https://careerviet.vn/viec-lam/xuat-nhap-khau-c18e1-vi.html", "pages": 1,
     "link": r"careerviet\.vn/vi/tim-viec-lam/[^/]+\.[0-9A-Fa-f]+\.html", "need_kw": True, "kind": "intern"},
    {"name": "Joboko", "url": "https://vn.joboko.com/tim-viec-lam-thuc-tap-sinh-logistics", "pages": 1,
     "link": r"joboko\.com/viec-lam-[^\"'?#]+-xvi\d+", "need_kw": True, "kind": "intern"},
    {"name": "Joboko", "url": "https://vn.joboko.com/tim-viec-lam-thuc-tap-sinh-xuat-nhap-khau", "pages": 1,
     "link": r"joboko\.com/viec-lam-[^\"'?#]+-xvi\d+", "need_kw": True, "kind": "intern"},
    # Việc làm không yêu cầu kinh nghiệm (CareerViet: đuôi -kn1 = Không yêu cầu kinh nghiệm, -kn2 = Chưa có kinh nghiệm)
    {"name": "CareerViet", "url": "https://careerviet.vn/viec-lam/logistics-kn1-vi.html", "pages": 1, "link": CV_LINK, "need_kw": True, "kind": "fresher"},
    {"name": "CareerViet", "url": "https://careerviet.vn/viec-lam/logistics-kn2-vi.html", "pages": 1, "link": CV_LINK, "need_kw": True, "kind": "fresher"},
    {"name": "CareerViet", "url": "https://careerviet.vn/viec-lam/xuat-nhap-khau-kn1-vi.html", "pages": 1, "link": CV_LINK, "need_kw": True, "kind": "fresher"},
    {"name": "CareerViet", "url": "https://careerviet.vn/viec-lam/mua-hang-kn1-vi.html", "pages": 1, "link": CV_LINK, "need_kw": True, "kind": "fresher"},
    {"name": "CareerViet", "url": "https://careerviet.vn/viec-lam/kho-van-kn1-vi.html", "pages": 1, "link": CV_LINK, "need_kw": True, "kind": "fresher"},
]

SENIOR = re.compile(r"có kinh nghiệm|senior|trưởng|quản lý|manager|giám sát|supervisor|leader|giám đốc|director|chuyên gia", re.I)

INTERN = re.compile(r"thực tập|thuc tap|intern|\btts\b|học việc|trainee", re.I)
LOGI = re.compile(
    r"logistic|xuất nhập khẩu|xnk|chứng từ|hải quan|forward|giao nhận|freight|kho|warehouse|"
    r"mua hàng|thu mua|purchas|procure|cung ứng|supply|chuỗi|vận tải|điều phối|vận hành|"
    r"shipping|order|đơn hàng|import|export|ngoại thương|kinh doanh quốc tế|merchandis", re.I)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
                  "Chrome/126.0 Safari/537.36",
    "Accept-Language": "vi-VN,vi;q=0.9,en;q=0.8",
}

KEEP_EXPIRED_DAYS = 7      # giữ tin hết hạn thêm bao nhiêu ngày rồi mới gỡ
AUTO_UNSEEN_DAYS = 21      # tin quét tự động không còn thấy trên nguồn sau bao nhiêu ngày thì gỡ
NO_DEADLINE_MAX_DAYS = 45  # tin không có hạn nộp, quá bao nhiêu ngày kể từ lúc thêm thì gỡ


def clean(s):
    return re.sub(r"\s+", " ", s or "").strip()


def pick(box, *hints):
    for h in hints:
        el = box.select_one(f'[class*="{h}"]')
        if el:
            t = clean(el.get_text(" "))
            if t:
                return t
    return ""


def find_deadline(text):
    m = re.search(r"còn[:\s]*(\d+)\s*ngày", text, re.I)
    if m:
        return (NOW + timedelta(days=int(m.group(1)))).strftime("%Y-%m-%d")
    if re.search(r"(hạn nộp|cơ hội ứng tuyển)[^0-9]{0,20}hôm nay", text, re.I):
        return NOW.strftime("%Y-%m-%d")
    m = re.search(r"(?:hạn nộp|hạn|deadline)[^0-9]{0,15}(\d{1,2})[-/.](\d{1,2})[-/.](\d{4})", text, re.I)
    if not m:
        return ""
    d, mth, y = map(int, m.groups())
    try:
        return datetime(y, mth, d).strftime("%Y-%m-%d")
    except ValueError:
        return ""


def posted_note(text):
    m = re.search(r"(đăng|cập nhật)[:\s]*((\d+\s*(giờ|ngày|tuần|tháng)\s*trước)|\d{1,2}[-/]\d{1,2}[-/]\d{4})", text, re.I)
    return clean(m.group(0)).capitalize() if m else ""


def scrape(src):
    found = {}
    pat = re.compile(src["link"])
    for p in range(1, src.get("pages", 1) + 1):
        url = src["url"]
        if p > 1 and src.get("page_param"):
            url += ("&" if "?" in url else "?") + f"{src['page_param']}={p}"
        r = requests.get(url, headers=HEADERS, timeout=30)
        r.raise_for_status()
        soup = BeautifulSoup(r.text, "html.parser")
        anchors = [a for a in soup.find_all("a", href=True) if pat.search(urljoin(url, a["href"]))]
        for a in anchors:
            href = urljoin(url, a["href"]).split("?")[0].split("#")[0]
            title = clean(a.get("title") or a.get_text(" "))
            if len(title) < 6 or href in found:
                continue
            # khung chứa của 1 tin: đi lên cho tới khi khung chứa nhiều tin khác nhau
            box = a
            while box.parent is not None:
                links = {urljoin(url, x["href"]).split("?")[0] for x in box.parent.find_all("a", href=True)
                         if pat.search(urljoin(url, x["href"]))}
                if len(links) > 1:
                    break
                box = box.parent
            text = clean(box.get_text(" "))
            if INTERN.search(title):
                typ = "intern"
            elif src.get("kind") == "fresher" and not SENIOR.search(title):
                typ = "fresher"
            else:
                continue
            if src.get("need_kw") and not LOGI.search(title):
                continue
            found[href] = {
                "title": title,
                "company": pick(box, "company"),
                "location": pick(box, "city", "location", "address"),
                "salary": pick(box, "salary"),
                "deadline": find_deadline(text),
                "url": href,
                "note": posted_note(text),
                "source": src["name"],
                "type": typ,
            }
        time.sleep(2)
    return list(found.values())


def main():
    data = json.loads(DATA.read_text(encoding="utf-8")) if DATA.exists() else {"jobs": []}
    jobs = data if isinstance(data, list) else data.get("jobs", [])
    cfg = json.loads((ROOT / "scraper/sources.json").read_text(encoding="utf-8"))
    active = (SOURCES if cfg.get("legacy_enabled") else []) + cfg.get("feeds", [])
    raw=os.environ.get('GOOGLE_ALERTS_FEEDS','').strip()
    if raw:
        try:
            secret=json.loads(raw)
            if not isinstance(secret,dict) or not secret: raise ValueError()
            from urllib.parse import urlparse
            for name,url in secret.items():
                if not isinstance(url,str) or not re.fullmatch(r'https://www\.google\.com/alerts/feeds/\d+/\d+',url): raise ValueError()
            active += [{'kind':'google_alerts','name':'Facebook · '+name,'url':url} for url,name in {url:name for name,url in secret.items()}.items()]
        except (ValueError,TypeError):
            sys.exit('GOOGLE_ALERTS_FEEDS không đúng định dạng; kiểm tra Secret.')
    status_path=ROOT/'data/status.json'
    try: previous=json.loads(status_path.read_text(encoding='utf-8'))
    except (OSError,ValueError): previous={}
    last_search=previous.get('last_search_attempt')
    search_enabled=bool(os.environ.get('BRAVE_SEARCH_API_KEY','').strip())
    try: due=not last_search or NOW-datetime.fromisoformat(last_search)>=timedelta(hours=6)
    except (ValueError,TypeError): due=True
    if search_enabled and due:
        last_search=NOW.isoformat(timespec='seconds')
        active += [{'kind':'brave','name':'Facebook Search · '+name,'query':query} for name,query in [
            ('Intern','site:facebook.com logistics intern Vietnam'),
            ('Thực tập','site:facebook.com thực tập logistics tuyển dụng'),
            ('XNK','site:facebook.com thực tập xuất nhập khẩu chứng từ'),
            ('Supply chain','site:facebook.com supply chain intern Vietnam')]]
    statuses = []
    by_url = {(facebook_link(j["url"]) or j["url"]): j for j in jobs if j.get("url")}
    by_name = {(j.get("title", "") + "|" + j.get("company", "")).lower(): j for j in jobs}
    today = NOW.strftime("%d/%m/%Y")
    added = updated = 0
    report = []

    for src in active:
        try:
            stats={}
            if src['kind'] in ('rss','greenhouse','lever','google_alerts','brave'):
                items = []
                for it in get_items(src,stats):
                    text=it['title']+' '+it['note']
                    plain=unicodedata.normalize('NFD',text.lower()).replace('đ','d')
                    plain=''.join(c for c in plain if not unicodedata.combining(c))
                    relevant=LOGI.search(text) or re.search(r'logistic|xuat nhap khau|chung tu|hai quan|forward|freight|warehouse|kho van|thu mua|purchas|procure|supply chain|chuoi cung ung|van tai|dieu phoi|import|export|customs|inventory',plain)
                    intern=INTERN.search(text) or re.search(r'thuc tap|\btts\b|intern|trainee',plain)
                    entry=re.search(r'\bfresher\b|entry.level|khong (yeu cau )?kinh nghiem|no experience|chua co kinh nghiem',plain)
                    if not relevant: continue
                    if SENIOR.search(it['title']) and not (intern or entry): continue
                    if intern: it['type']='intern'
                    elif entry: it['type']='fresher'
                    else: continue
                    if src['kind'] in ('google_alerts','brave'):
                        if not re.search(r'tuyen|hiring|recruit|vacancy|job|intern|thuc tap|trainee|fresher|ung tuyen',plain): continue
                        if re.search(r'\b(hcm|ho chi minh|sai gon)\b',plain): it['location']='TP. Hồ Chí Minh (cần kiểm tra)'
                        it['linkType']='post'; it['verified']=False
                    items.append(it)
            else:
                items = scrape(src)
                stats={'received':None,'valid_links':None}
            statuses.append({'name':src['name'],'status':'ok' if items else 'empty','count':len(items),**stats})
            report.append(f"{src['name']}: {len(items)} tin")
        except Exception as e:  # nguồn lỗi thì bỏ qua, nguồn khác vẫn chạy
            statuses.append({"name":src["name"],"status":"error","count":0,"error":e.__class__.__name__})
            report.append(f"{src['name']}: LỖI {e.__class__.__name__}")
            continue
        for it in items:
            old = by_url.get(it["url"]) or (by_name.get((it["title"] + "|" + it["company"]).lower()) if it["company"] else None)
            if old:
                for k in ("company", "location", "salary", "deadline"):
                    if it[k] and not old.get(k):
                        old[k] = it[k]
                if not old.get("type"):
                    old["type"] = it["type"]
                if old.get("auto"):
                    old["lastSeen"] = NOW.isoformat(timespec="seconds")
                old["checked"] = today
                updated += 1
            else:
                slug = re.sub(r"[^a-z0-9]+", "-", it["url"].lower().split("//")[-1])[-60:].strip("-")
                it.update({"id": "auto-" + hashlib.sha256(it["url"].encode()).hexdigest()[:20], "added": NOW.isoformat(timespec="seconds"),
                           "lastSeen": NOW.isoformat(timespec="seconds"), "checked": today, "auto": True})
                jobs.append(it)
                by_url[it["url"]] = it
                by_name[(it["title"] + "|" + it["company"]).lower()] = it
                added += 1

    # dọn tin cũ
    def keep(j):
        d = j.get("deadline") or ""
        if d:
            try:
                if datetime.strptime(d, "%Y-%m-%d").replace(tzinfo=VN) < NOW - timedelta(days=KEEP_EXPIRED_DAYS):
                    return False
            except ValueError:
                pass
        if j.get("auto") and j.get("lastSeen"):
            if datetime.fromisoformat(j["lastSeen"]) < NOW - timedelta(days=AUTO_UNSEEN_DAYS):
                return False
        if not d and j.get("added") and j.get("type") != "master":
            try:
                a = datetime.fromisoformat(j["added"].replace("Z", "+00:00"))
                if a < NOW - timedelta(days=NO_DEADLINE_MAX_DAYS):
                    return False
            except ValueError:
                pass
        return True

    before = len(jobs)
    # Preserve existing opportunities: absence from a feed is not proof of closure.
    # Expired records remain visible via the existing expired filter.
    jobs = jobs
    removed = before - len(jobs)

    status_path.write_text(json.dumps({'attempted':NOW.isoformat(timespec='seconds'),'sources':statuses,'added':added,'updated_count':updated,'last_search_attempt':last_search,'search_enabled':search_enabled,'search_ran':search_enabled and due},ensure_ascii=False,indent=2),encoding='utf-8')
    print('\n'.join(report))
    if not any(x['status']=='ok' for x in statuses):
        print('No nonempty successful source; preserving jobs.json')
        return
    DATA.write_text(json.dumps({"updated": NOW.isoformat(timespec="seconds"), "jobs": jobs},
                               ensure_ascii=False, indent=1), encoding="utf-8")
    print("\n".join(report))
    print(f"Thêm {added}, cập nhật {updated}, gỡ {removed}, tổng {len(jobs)} tin.")


if __name__ == "__main__":
    sys.exit(main())
