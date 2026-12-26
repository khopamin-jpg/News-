import json
import datetime
import email.utils
import xml.etree.ElementTree as ET
import urllib.request

MAX_AGE_DAYS = 3
PER_SECTION = 30

# روابط الشرق الأوسط مكتوبة بالضبط مثل صفحة الخلاصات عندهم: aawsat.com/rss-feed
GENERAL_FEEDS = [
    ("الشرق الأوسط", "http://aawsat.com/feed/news"),
    ("الشرق الأوسط - العالم العربي", "http://aawsat.com/feed/arab-world"),
    ("الشرق الأوسط - الخليج", "http://aawsat.com/feed/gulf"),
]

YEMEN_FEEDS = [
    ("يمن مونيتور", "https://www.yemenmonitor.com/feed"),
    ("الشرق الأوسط - العالم العربي", "http://aawsat.com/feed/arab-world"),
]

SPORT_FEEDS = [
    ("الشرق الأوسط - رياضة", "http://aawsat.com/feed/sport"),
]

SAUDI_WORDS = ["الهلال", "النصر", "الأهلي", "الاتحاد", "الشباب", "الأخضر", "روشن", "السعودي", "السعودية", "الفتح", "الاتفاق", "التعاون", "الأخدود", "الفيحاء", "الرياض", "الخليج"]
WORLD_WORDS = ["دوري أبطال أوروبا", "الدوري الإنجليزي", "الليغا", "كأس العالم", "ريال مدريد", "برشلونة", "ليفربول", "مانشستر", "رونالدو", "ميسي", "صلاح", "مان سيتي", "آرسنال", "بايرن"]
YEMEN_WORDS = ["اليمن", "يمني", "اليمنية", "الحوثي", "الحوثيين", "تعز", "صنعاء", "عدن", "الحديدة", "مأرب"]

NOW = datetime.datetime.now(datetime.timezone.utc)

def parse_date(text):
    if not text:
        return None
    try:
        d = email.utils.parsedate_to_datetime(text.strip())
        if d.tzinfo is None:
            d = d.replace(tzinfo=datetime.timezone.utc)
        return d
    except Exception:
        pass
    try:
        return datetime.datetime.fromisoformat(text.strip().replace("Z", "+00:00"))
    except Exception:
        return None

def read_feed(name, url):
    items = []
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        data = urllib.request.urlopen(req, timeout=20).read()
        root = ET.fromstring(data)
        for it in root.iter("item"):
            title = (it.findtext("title") or "").strip()
            link = (it.findtext("link") or "").strip()
            date = parse_date(it.findtext("pubDate"))
            if title and link:
                items.append({"title": title, "link": link, "source": name, "date": date})
        print("تم:", name, len(items))
    except Exception as e:
        print("فشل:", name, url, e)
    return items

def read_all(feeds):
    out = []
    for name, url in feeds:
        out += read_feed(name, url)
    return out

def contains_any(text, words):
    return any(w in text for w in words)

def dedupe(items):
    seen, out = set(), []
    for i in items:
        if i["title"] not in seen:
            seen.add(i["title"])
            out.append(i)
    return out

def fresh_sorted(items, limit):
    limit_date = NOW - datetime.timedelta(days=MAX_AGE_DAYS)
    recent = [i for i in items if i["date"] is None or i["date"] >= limit_date]
    min_date = datetime.datetime.min.replace(tzinfo=datetime.timezone.utc)
    recent.sort(key=lambda i: i["date"] or min_date, reverse=True)
    return recent[:limit]

def clean(items):
    return [{"title": i["title"], "link": i["link"], "source": i["source"]} for i in items]

sections = []

general = dedupe(read_all(GENERAL_FEEDS))
sections.append({"title": "أبرز الأخبار", "items": clean(fresh_sorted(general, PER_SECTION))})

yemen = []
for name, url in YEMEN_FEEDS:
    got = read_feed(name, url)
    if name != "يمن مونيتور":
        got = [i for i in got if contains_any(i["title"], YEMEN_WORDS)]
    yemen += got
yemen += [i for i in general if contains_any(i["title"], YEMEN_WORDS)]
sections.append({"title": "اليمن", "items": clean(fresh_sorted(dedupe(yemen), PER_SECTION))})

sport = dedupe(read_all(SPORT_FEEDS))
saudi = [i for i in sport if contains_any(i["title"], SAUDI_WORDS)]
world = [i for i in sport if contains_any(i["title"], WORLD_WORDS) and i not in saudi]
sections.append({"title": "الرياضة السعودية", "items": clean(fresh_sorted(saudi, PER_SECTION))})
sections.append({"title": "رياضة عالمية مهمة", "items": clean(fresh_sorted(world, 15))})

riyadh = datetime.timezone(datetime.timedelta(hours=3))
now_txt = datetime.datetime.now(riyadh).strftime("%Y-%m-%d %H:%M")

with open("news.json", "w", encoding="utf-8") as f:
    json.dump({"updated": now_txt, "sections": sections}, f, ensure_ascii=False, indent=2)

print("تم التحديث", now_txt)
