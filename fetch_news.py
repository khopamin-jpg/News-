import json
import datetime
import xml.etree.ElementTree as ET
import urllib.request

# روابط الخلاصات. لو توقف مصدر، يتجاهله السكربت ويكمل بالباقي.
GENERAL_FEEDS = [
    ("الشرق الأوسط", "https://aawsat.com/feed/news"),
    ("العربية", "https://www.alarabiya.net/feed/rss2/ar.xml"),
]

YEMEN_FEEDS = [
    ("يمن مونيتور", "https://www.yemenmonitor.com/feed"),
    ("الشرق الأوسط", "https://aawsat.com/feed/arab-world"),
]

SPORT_FEEDS = [
    ("الشرق الأوسط", "https://aawsat.com/feed/sport"),
    ("العربية", "https://www.alarabiya.net/feed/rss2/ar/sport.xml"),
]

SAUDI_WORDS = ["الهلال", "النصر", "الأهلي", "الاتحاد", "الشباب", "الأخضر", "روشن", "السعودي", "السعودية", "الفتح", "الاتفاق", "التعاون", "الأخدود", "الفيحاء", "الرياض", "الخليج"]
WORLD_WORDS = ["دوري أبطال أوروبا", "الدوري الإنجليزي", "الليغا", "كأس العالم", "ريال مدريد", "برشلونة", "ليفربول", "مانشستر", "رونالدو", "ميسي", "صلاح"]
YEMEN_WORDS = ["اليمن", "يمني", "اليمنية", "الحوثي", "الحوثيين", "تعز", "صنعاء", "عدن", "الحديدة", "مأرب"]

def read_feed(name, url):
    items = []
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        data = urllib.request.urlopen(req, timeout=20).read()
        root = ET.fromstring(data)
        for it in root.iter("item"):
            title = (it.findtext("title") or "").strip()
            link = (it.findtext("link") or "").strip()
            if title and link:
                items.append({"title": title, "link": link, "source": name})
        print("تم:", name, len(items))
    except Exception as e:
        print("فشل:", name, e)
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

def mix(items, limit):
    # يوزع النتائج بين المصادر حتى ما يطغى مصدر واحد
    by_source = {}
    for i in items:
        by_source.setdefault(i["source"], []).append(i)
    out = []
    while len(out) < limit and any(by_source.values()):
        for s in list(by_source):
            if by_source[s] and len(out) < limit:
                out.append(by_source[s].pop(0))
    return out

sections = []

general = dedupe(read_all(GENERAL_FEEDS))
sections.append({"title": "أبرز الأخبار", "items": mix(general, 10)})

# اليمن: يمن مونيتور كله يمني، والشرق الأوسط نفلتره بالكلمات
yemen = []
for name, url in YEMEN_FEEDS:
    got = read_feed(name, url)
    if name != "يمن مونيتور":
        got = [i for i in got if contains_any(i["title"], YEMEN_WORDS)]
    yemen += got
yemen += [i for i in general if contains_any(i["title"], YEMEN_WORDS)]
sections.append({"title": "اليمن", "items": mix(dedupe(yemen), 10)})

sport = dedupe(read_all(SPORT_FEEDS))
saudi = [i for i in sport if contains_any(i["title"], SAUDI_WORDS)]
world = [i for i in sport if contains_any(i["title"], WORLD_WORDS) and i not in saudi]
sections.append({"title": "الرياضة السعودية", "items": mix(saudi, 10)})
sections.append({"title": "رياضة عالمية مهمة", "items": mix(world, 5)})

riyadh = datetime.timezone(datetime.timedelta(hours=3))
now = datetime.datetime.now(riyadh).strftime("%Y-%m-%d %H:%M")

with open("news.json", "w", encoding="utf-8") as f:
    json.dump({"updated": now, "sections": sections}, f, ensure_ascii=False, indent=2)

print("تم التحديث", now)
