import requests
from bs4 import BeautifulSoup
import re, json, os
from datetime import datetime

TOKEN = os.environ.get("TOKEN")
CHAT_ID = os.environ.get("CHAT_ID")

URL = "https://beta.mr/beta/liste_offres/1"
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
SEEN_FILE = "seen_jobs.json"


def send_telegram(text):
    try:
        r = requests.get(
            f"https://api.telegram.org/bot{TOKEN}/sendMessage",
            params={"chat_id": CHAT_ID, "text": text, "parse_mode": "HTML", "disable_web_page_preview": False},
            timeout=10,
        )
        if r.status_code != 200:
            print(f"⚠️ تيليجرام رد: {r.status_code} - {r.text[:200]}")
        return r.status_code == 200
    except Exception as e:
        print("فشل إرسال تيليجرام:", e)
        return False


def get_current_offers():
    r = requests.get(URL, headers=HEADERS, timeout=15)
    soup = BeautifulSoup(r.text, "html.parser")
    found = {}
    for a in soup.find_all("a", href=True):
        m = re.search(r"/beta/offre/([^/]+)/(\d+)", a["href"])
        if m:
            oid = int(m.group(2))
            title = a.get_text(strip=True)[:120]
            full = "https://beta.mr" + a["href"] if a["href"].startswith("/") else a["href"]
            if oid not in found or len(title) > len(found[oid]["title"]):
                found[oid] = {"id": oid, "title": title, "url": full}
    return found


def load_seen():
    if os.path.exists(SEEN_FILE):
        with open(SEEN_FILE, "r", encoding="utf-8") as f:
            return set(json.load(f))
    return None


def save_seen(ids):
    with open(SEEN_FILE, "w", encoding="utf-8") as f:
        json.dump(sorted(ids), f)


print(f"🕐 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

current = get_current_offers()
if not current:
    print("⚠️ لم يتم العثور على وظائف.")
else:
    seen = load_seen()
    if seen is None:
        save_seen(current.keys())
        print(f"✅ أول تشغيل: تم حفظ {len(current)} وظيفة كخط أساس.")
    else:
        new_ids = set(current.keys()) - seen
        if new_ids:
            print(f"🎯 {len(new_ids)} وظيفة جديدة!")
            for oid in sorted(new_ids, reverse=True):
                job = current[oid]
                msg = f"🆕 <b>{job['title']}</b>\n\n🔗 {job['url']}"
                if send_telegram(msg):
                    print(f"   ✅ أُرسل: [{oid}] {job['title']}")
            save_seen(seen | new_ids)
        else:
            print(f"📭 لا جديد (المعروض حالياً: {len(current)})")
