import json, pathlib, glob
from collections import Counter
root = pathlib.Path(__file__).parent
party_order = ["自由民主党","中道改革連合","日本維新の会","国民民主党","参政党","チームみらい","日本共産党","れいわ新選組","減税日本・ゆうこく連合","日本保守党","社会民主党"]
def norm_field(f):
    rules = [
        ("外交・安全保障", ["外交","安全保障","防衛","皇室","憲法","国体"]),
        ("経済・税制・財政", ["経済","税制","財政","金融","物価","郵政"]),
        ("社会保障・医療・福祉", ["社会保障","医療","福祉","年金","介護","障がい"]),
        ("子育て・教育", ["子育て","教育","子ども","女性","ジェンダー","家族","人権"]),
        ("労働・雇用", ["労働","雇用"]),
        ("産業・中小企業・観光・交通", ["産業","中小企業","観光","交通","デジタル","科学技術","情報通信","成長"]),
        ("農林水産業・食料", ["農","食料","漁"]),
        ("エネルギー・環境", ["エネルギー","環境","気候","動物"]),
        ("国土・防災・地方", ["国土","防災","地方","住宅","住まい","復興","災害","社会資本","生活安全","治安"]),
        ("外国人・共生", ["外国人","移民","共生","人口"]),
        ("政治・行政改革", ["政治","行政","統治","司法","民主主義","公務員","言論"]),
    ]
    for name, keys in rules:
        if any(k in f for k in keys):
            return name
    return "その他"
data = []
for fn in sorted(glob.glob(str(root / "research" / "*.json"))):
    data += json.loads(pathlib.Path(fn).read_text(encoding="utf-8"))
for d in data:
    d["field"] = norm_field(d["field"])
data.sort(key=lambda d: (party_order.index(d["party"]), d["field"], d["pledge"]))
assert set(d["party"] for d in data) == set(party_order)
print("total", len(data)); print(Counter(d["party"] for d in data)); print(Counter(d["status"] for d in data))
for p in party_order:
    items = [d for d in data if d["party"] == p]
    print(p, len(items), dict(Counter(d["status"] for d in items)))
(root / "data.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
html = (root / "template.html").read_text(encoding="utf-8").replace("__DATA__", json.dumps(data, ensure_ascii=False))
(root / "index.html").write_text(html, encoding="utf-8")
(root / "robots.txt").write_text("User-agent: *\nAllow: /\n", encoding="utf-8")
(root / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>https://ryonaidn.github.io/japan-party-pledge-tracker/</loc><lastmod>2026-12-24</lastmod></url></urlset>\n', encoding="utf-8")
print("built", len(html))
