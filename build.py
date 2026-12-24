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
    if pathlib.Path(fn).name in ("discussion-progress.json", "bills-2026-spring.json", "bills-2026-autumn.json", "contribution-class.json"):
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

# --- 棚ぼた／貢献区分（v1.4で追加） ---
# 達成・一部達成について、自ら貢献／共同で貢献／棚ぼた／判定不能を付ける。
# 与党（自民=政府実施主体、維新=連立与党）は共同・自らとし、野党分は
# research/contribution-class.json（公式記録で確認できた関与のみ貢献）を使う。
contrib = {(c["party"], c["pledge"]): c for c in json.loads((root / "research" / "contribution-class.json").read_text(encoding="utf-8"))}
for d in data:
    if d["status"] not in ("達成", "一部達成"):
        d["contribCategory"] = ""; d["contribNote"] = ""; d["contribUrl"] = ""
    elif d["party"] == "自由民主党":
        d["contribCategory"] = "自ら貢献"
        d["contribNote"] = "政府・与党として法案提出・予算・制度決定の実施主体。"
        d["contribUrl"] = d["evidenceUrl"]
    elif d["party"] == "日本維新の会":
        d["contribCategory"] = "共同で貢献"
        d["contribNote"] = "連立与党として政府の法案提出・制度決定に共同で関与。"
        d["contribUrl"] = d["evidenceUrl"]
    else:
        c = contrib.get((d["party"], d["pledge"]))
        assert c is not None, f"contribution class missing: {d['party']} {d['pledge']}"
        d["contribCategory"] = c["category"]; d["contribNote"] = c["note"]; d["contribUrl"] = c["url"]
print("contrib categories", Counter(d["contribCategory"] for d in data if d["contribCategory"]))

# --- 法案の賛否・貢献率（v1.4で追加） ---
# 貢献率 = 各主体の点数 / その法案で配分された総点数。
# 点数: 提出・共同提出25（提出主体で等分。内閣提出は連立与党の自民・維新で等分）、
# 修正・附帯決議25（採択された修正・決議の提案主体で等分。なければ配分なし）、
# 議論20（委員会質疑・討論の関与を確認できた主体で等分）、
# 賛成票30（賛成した主体の衆院議席数で按分。反対・棄権・未確認は0。
# 賛成したこと自体は成立への寄与として数えるが、反対側も修正・議論で点を得る）。
HOUSE_SEATS = {"自由民主党":316,"中道改革連合":49,"日本維新の会":36,"国民民主党":28,
 "参政党":15,"チームみらい":11,"日本共産党":4,"れいわ新選組":1,
 "減税日本・ゆうこく連合":1,"日本保守党":0,"社会民主党":0}
bills = []
for fn in ("bills-2026-spring.json", "bills-2026-autumn.json"):
    bills += json.loads((root / "research" / fn).read_text(encoding="utf-8"))
for b in bills:
    pts = {p: {"proposal":0.0,"amendment":0.0,"discussion":0.0,"vote":0.0} for p in party_order}
    if b["proposers"]:
        for p in b["proposers"]: pts[p]["proposal"] += 25/len(b["proposers"])
    if b["amendmentParties"]:
        for p in b["amendmentParties"]: pts[p]["amendment"] += 25/len(b["amendmentParties"])
    if b["discussionParties"]:
        for p in b["discussionParties"]: pts[p]["discussion"] += 20/len(b["discussionParties"])
    yes_seats = sum(HOUSE_SEATS[p] for p in party_order if b["stances"].get(p) == "賛成")
    if yes_seats:
        for p in party_order:
            if b["stances"].get(p) == "賛成":
                pts[p]["vote"] += 30*HOUSE_SEATS[p]/yes_seats
    total_pts = sum(sum(v.values()) for v in pts.values())
    b["contributions"] = {}
    for p in party_order:
        tot = sum(pts[p].values())
        b["contributions"][p] = {**{k: round(v,1) for k,v in pts[p].items()},
                                 "points": round(tot,1),
                                 "rate": round(tot/total_pts*100,1) if total_pts else 0}
    b["totalPoints"] = round(total_pts,1)
bills.sort(key=lambda b: b["date"])
print("bills", len(bills), Counter(b["result"] for b in bills))
(root / "bills.json").write_text(json.dumps(bills, ensure_ascii=False, indent=2), encoding="utf-8")

data.sort(key=lambda d: (party_order.index(d["party"]), d["field"], d["pledge"]))
assert set(d["party"] for d in data) == set(party_order)
print("total", len(data)); print(Counter(d["party"] for d in data)); print(Counter(d["status"] for d in data))
for p in party_order:
    items = [d for d in data if d["party"] == p]
    print(p, len(items), dict(Counter(d["status"] for d in items)))
(root / "data.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
html = (root / "template.html").read_text(encoding="utf-8").replace("__DATA__", json.dumps(data, ensure_ascii=False)).replace("__BILLS__", json.dumps(bills, ensure_ascii=False))
(root / "index.html").write_text(html, encoding="utf-8")
(root / "robots.txt").write_text("User-agent: *\nAllow: /\n", encoding="utf-8")
(root / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>https://ryonaidn.github.io/japan-party-pledge-tracker/</loc><lastmod>2026-12-24</lastmod></url></urlset>\n', encoding="utf-8")
print("built", len(html))
