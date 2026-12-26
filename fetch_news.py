import json
import datetime
import email.utils
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

MAX_AGE_DAYS = 3
PER_SECTION = 30


def gnews_rss(query):

    q = urllib.parse.quote(query)
    return f"https://news.google.com/rss/search?q={q}&hl=ar&gl=SA&ceid=SA:ar"


GENERAL_FEEDS = [
    (
        "الشرق الأوسط - العالم العربي",
        "http://aawsat.com/feed/arab-world",
    ),
    (
        "الشرق الأوسط - الخليج",
        "http://aawsat.com/feed/gulf",
    ),
]

YEMEN_FEEDS = [
    ("يمن مونيتور", "https://www.yemenmonitor.com/feed"),
    (
        "الشرق الأوسط - العالم العربي",
        "http://aawsat.com/feed/arab-world",
    ),
]

# مصادر متنوعة للرياضة السعودية والعالمية المهمة عبر خلاصات Google News المجمعة + الشرق الأوسط رياضة
SAUDI_SPORT_FEEDS = [
    (
        "أخبار الرياضة السعودية",
        gnews_rss(
            "(دوري روشن OR الهلال OR النصر OR الاتحاد OR الأهلي OR المنتخب السعودي) رياضة"
        ),
    ),
    ("الشرق الأوسط - رياضة", "http://aawsat.com/feed/sport"),
]

WORLD_SPORT_FEEDS = [
    (
        "رياضة عالمية",
        gnews_rss(
            "(دوري أبطال أوروبا OR الدوري الإنجليزي OR ريال مدريد OR برشلونة OR ليفربول OR مانشستر سيتي OR كأس العالم) رياضة"
        ),
    ),
]

SAUDI_WORDS = [
    "الهلال",
    "النصر",
    "الأهلي",
    "الاتحاد",
    "الشباب",
    "الأخضر",
    "روشن",
    "السعودي",
    "السعودية",
    "الفتح",
    "الاتفاق",
    "التعاون",
    "الأخدود",
    "الفيحاء",
    "الرياض",
    "الخليج",
    "القادسية",
    "الاتحاد السعودي",
]
WORLD_WORDS = [
    "دوري أبطال أوروبا",
    "الدوري الإنجليزي",
    "الليغا",
    "كأس العالم",
    "ريال مدريد",
    "برشلونة",
    "ليفربول",
    "مانشستر",
    "رونالدو",
    "ميسي",
    "صلاح",
    "مان سيتي",
    "آرسنال",
    "بايرن",
    "مبابي",
    "فينيسيوس",
    "تشيلسي",
    "يوفنتوس",
    "ميلان",
    "إنتر",
]
YEMEN_WORDS = [
    "اليمن",
    "يمني",
    "اليمنية",
    "الحوثي",
    "الحوثيين",
    "تعز",
    "صنعاء",
    "عدن",
    "الحديدة",
    "مأرب",
]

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
        return datetime.datetime.fromisoformat(
            text.strip().replace("Z", "+00:00")
        )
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
            src = (it.findtext("source") or name).strip()
            if title and link:
                items.append(
                    {"title": title, "link": link, "source": src, "date": date}
                )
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
        key = i["title"].split(" - ")[0].strip()
        if key not in seen:
            seen.add(key)
            out.append(i)
    return out


def fresh_sorted(items, limit):
    limit_date = NOW - datetime.timedelta(days=MAX_AGE_DAYS)
    recent = [
        i for i in items if i["date"] is None or i["date"] >= limit_date
    ]
    min_date = datetime.datetime.min.replace(tzinfo=datetime.timezone.utc)
    recent.sort(key=lambda i: i["date"] or min_date, reverse=True)
    return recent[:limit]


def clean(items):
    return [
        {"title": i["title"], "link": i["link"], "source": i["source"]}
        for i in items
    ]


sections = []

general = dedupe(read_all(GENERAL_FEEDS))
sections.append(
    {
        "title": "أبرز الأخبار",
        "items": clean(fresh_sorted(general, PER_SECTION)),
    }
)

yemen = []
for name, url in YEMEN_FEEDS:
    got = read_feed(name, url)
    if name != "يمن مونيتور":
        got = [i for i in got if contains_any(i["title"], YEMEN_WORDS)]
    yemen += got
yemen += [i for i in general if contains_any(i["title"], YEMEN_WORDS)]
sections.append(
    {
        "title": "اليمن",
        "items": clean(fresh_sorted(dedupe(yemen), PER_SECTION)),
    }
)

saudi_raw = read_all(SAUDI_SPORT_FEEDS)
world_raw = read_all(WORLD_SPORT_FEEDS)
all_sport = dedupe(saudi_raw + world_raw)

saudi_sport = [
    i for i in dedupe(saudi_raw) if contains_any(i["title"], SAUDI_WORDS)
]
if not saudi_sport:
    saudi_sport = dedupe(saudi_raw)

saudi_titles = {i["title"] for i in saudi_sport}
world_sport = [
    i
    for i in all_sport
    if i["title"] not in saudi_titles and contains_any(i["title"], WORLD_WORDS)
]
if not world_sport:
    world_sport = [
        i
        for i in dedupe(world_raw)
        if i["title"] not in saudi_titles
    ]

sections.append(
    {
        "title": "الرياضة السعودية",
        "items": clean(fresh_sorted(saudi_sport, PER_SECTION)),
    }
)
sections.append(
    {
        "title": "رياضة عالمية مهمة",
        "items": clean(fresh_sorted(world_sport, 15)),
    }
)

riyadh = datetime.timezone(datetime.timedelta(hours=3))
now_txt = datetime.datetime.now(riyadh).strftime("%Y-%m-%d %H:%M")

with open("news.json", "w", encoding="utf-8") as f:
    json.dump(
        {"updated": now_txt, "sections": sections},
        f,
        ensure_ascii=False,
        indent=2,
    )

print("تم التحديث", now_txt)
