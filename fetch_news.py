import json
import datetime
import xml.etree.ElementTree as ET
import urllib.request

# ملاحظة: روابط الخلاصات قد تتغير. لو توقف مصدر، استبدله برابط آر إس إس صالح.
FEEDS = {
    "أخبار عامة": [
        ("الجزيرة", "https://www.aljazeera.net/aljazeerarss/a7c186be-1baa-4bd4-9d80-a84db769f779/73d0e1b4-532f-45ef-b135-bfdff8b8cab9"),
        ("العربية", "https://www.alarabiya.net/feed/rss2/ar.xml"),
    ],
    "الرياضة السعودية": [
        ("العربية - رياضة", "https://www.alarabiya.net/feed/rss2/ar/sport.xml"),
        ("الجزيرة - رياضة", "https://www.aljazeera.net/aljazeerarss/5b63a7d4-6b0e-4d0e-9d6b-9f5f3a1c4e55/4e0e3c3a-3a63-4a8e-8f3a-1d0f0e4b9a77"),
    ],
    "اليمن": [
        ("العربية", "https://www.alarabiya.net/feed/rss2/ar.xml"),
        ("الجزيرة", "https://www.aljazeera.net/aljazeerarss/a7c186be-1baa-4bd4-9d80-a84db769f779/73d0e1b4-532f-45ef-b135-bfdff8b8cab9"),
    ],
}

# كلمات تفلتر الأقسام
SAUDI_WORDS = ["الهلال", "النصر", "الأهلي", "الاتحاد", "الشباب", "الأخضر", "دوري روشن", "السعودي", "السعودية", "الدوري السعودي", "الفتح", "الاتفاق", "التعاون"]
WORLD_WORDS = ["دوري أبطال أوروبا", "الدوري الإنجليزي", "الليغا", "كأس العالم", "ريال مدريد", "برشلونة", "ليفربول", "مانشستر", "رونالدو", "ميسي"]
YEMEN_WORDS = ["اليمن", "يمني", "الحوثي", "الحوثيين", "تعز", "صنعاء", "عدن", "الحديدة", "مأرب"]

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
    except Exception as e:
        print("فشل:", name, e)
    return items

def contains_any(text, words):
    return any(w in text for w in words)

def dedupe(items):
    seen, out = set(), []
    for i in items:
        if i["title"] not in seen:
            seen.add(i["title"])
            out.append(i)
    return out

sections = []

# أخبار عامة
general = []
for name, url in FEEDS["أخبار عامة"]:
    general += read_feed(name, url)
sections.append({"title": "أبرز الأخبار", "items": dedupe(general)[:10]})

# اليمن
yemen = []
for name, url in FEEDS["اليمن"]:
    yemen += [i for i in read_feed(name, url) if contains_any(i["title"], YEMEN_WORDS)]
sections.append({"title": "اليمن", "items": dedupe(yemen)[:8]})

# الرياضة
sport = []
for name, url in FEEDS["الرياضة السعودية"]:
    sport += read_feed(name, url)
sport = dedupe(sport)
saudi = [i for i in sport if contains_any(i["title"], SAUDI_WORDS)]
world = [i for i in sport if contains_any(i["title"], WORLD_WORDS) and i not in saudi]
sections.append({"title": "الرياضة السعودية", "items": saudi[:10]})
sections.append({"title": "رياضة عالمية مهمة", "items": world[:5]})

riyadh = datetime.timezone(datetime.timedelta(hours=3))
now = datetime.datetime.now(riyadh).strftime("%Y-%m-%d %H:%M")

with open("news.json", "w", encoding="utf-8") as f:
    json.dump({"updated": now, "sections": sections}, f, ensure_ascii=False, indent=2)

print("تم التحديث", now)
