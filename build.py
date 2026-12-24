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
    if pathlib.Path(fn).name == "discussion-progress.json":
        continue
    data += json.loads(pathlib.Path(fn).read_text(encoding="utf-8"))
_order = {}
for d in data:
    d["field"] = norm_field(d["field"])
    # 公式公約の掲載順（主体内）。主要公約の抽出基準に使う。
    d["order"] = _order.get(d["party"], 0)
    _order[d["party"]] = d["order"] + 1

# --- 進捗段階（v1.2で追加） ---
# 法案成立・実施だけでなく、議論に進めたものも評価に含めるための段階表示。
# 段階は既存の根拠文（公式資料に基づく）から判定し、未達成・判定保留については
# research/discussion-progress.json に公式記録で確認できた議論進展を個別に上書きする。
STAGES = ["達成", "実施中", "法案成立・制度決定", "予算・計画に反映",
          "法案審議", "法案提出", "委員会・審議会で議論", "提起・質問",
          "未着手（確認できず）", "段階未確認"]

def derive_stage(d):
    ev = d["evidence"]
    st = d["status"]
    if st == "達成":
        return "達成"
    if st == "一部達成":
        if any(k in ev for k in ["実施された", "実施される", "本格実施", "施行され", "支給", "適用される", "開始された", "発足し", "設置され"]):
            return "実施中"
        if any(k in ev for k in ["成立し", "閣議決定", "法制化された", "制度化に至った", "方針として示された", "見直しが実現"]):
            return "法案成立・制度決定"
        return "実施中"
    if st == "進行中":
        if "成立し" in ev and "成立には至っていない" not in ev and "成立は確認できない" not in ev:
            return "法案成立・制度決定"
        if any(k in ev for k in ["閣議決定", "予算", "計上", "計画", "骨格取りまとめ", "試行開始"]):
            return "予算・計画に反映"
        if any(k in ev for k in ["検討", "審議会", "委員会", "協議", "会議"]):
            return "委員会・審議会で議論"
        return "予算・計画に反映"
    if st == "未達成":
        return "未着手（確認できず）"
    # 判定保留
    if any(k in ev for k in ["予算・施策は存在", "予算が計上", "対策予算は計上", "予算は計上"]):
        return "予算・計画に反映"
    return "段階未確認"

for d in data:
    d["stage"] = derive_stage(d)
    d["stageNote"] = ""
    d["stageUrl"] = ""

overrides = json.loads((root / "research" / "discussion-progress.json").read_text(encoding="utf-8"))
by_key = {(d["party"], d["pledge"]): d for d in data}
applied = 0
for o in overrides:
    d = by_key.get((o["party"], o["pledge"]))
    assert d is not None, f"discussion override not matched: {o['party']} {o['pledge']}"
    assert o["stage"] in STAGES
    d["stage"] = o["stage"]
    d["stageNote"] = o["note"]
    d["stageUrl"] = o["url"]
    applied += 1
print("discussion overrides applied", applied)
print("stages", Counter(d["stage"] for d in data))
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
