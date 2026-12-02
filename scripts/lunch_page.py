"""3일차 실습 C — 한빛식당(가상) '밥 예보' 페이지 만들기.

workbench/day3/outputs/lunch_clean.csv 를 읽어 계산하고
workbench/day3/outputs/hanbit_lunch.html 한 장을 쓴다(같은 입력이면 같은 페이지).
페이지는 손으로 고치지 않는다 — 이 스크립트를 고쳐 다시 만든다.

지금 구역: 머리 · 영양사님 감 검증
실행: uv run python scripts/lunch_page.py
"""

from __future__ import annotations

import html
import json
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CLEAN = ROOT / "workbench/day3/outputs/lunch_clean.csv"
MEMO = ROOT / "labs/day3/lab-c/nutritionist_memo.md"
OUT = ROOT / "workbench/day3/outputs/hanbit_lunch.html"

GAP = 2.0  # 100명당 2명 이상 차이 = '차이 있음' (사람이 정한 선)

ACCENT = "#1f6feb"   # 강조색 — 맞음
WARN = "#d1495b"     # 경고색 — 틀림
GREY = "#8b929a"     # 회색 — 반만 · 보조 막대
CHART_JS = "https://cdnjs.cloudflare.com/ajax/libs/Chart.js/4.4.1/chart.umd.min.js"
FONT_CSS = "https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;500;700&display=swap"


# ---------------------------------------------------------------- 데이터
def load_clean() -> pd.DataFrame:
    df = pd.read_csv(CLEAN, encoding="utf-8-sig", keep_default_na=False, dtype={"최고기온": str})
    df["행사"] = df["행사"].replace("", "없음")
    df["최고기온_num"] = pd.to_numeric(df["최고기온"], errors="coerce")
    df["per100"] = df["식수"] / df["출근예정"] * 100
    return df


def read_beliefs() -> list[str]:
    """메모의 '제가 믿는 다섯 가지' 글을 그대로 가져온다(** 표시만 뗀다)."""
    text = MEMO.read_text(encoding="utf-8")
    items = re.findall(r"^\d+\.\s+(.+)$", text, flags=re.M)
    return [i.replace("**", "").strip() for i in items[:5]]


# ---------------------------------------------------------------- 감 검증 계산
def judge(diff_in_belief_direction: float) -> str:
    """믿음 방향으로 잰 차이(양수 = 믿음대로)."""
    if diff_in_belief_direction >= GAP:
        return "맞음"
    if diff_in_belief_direction <= -GAP:
        return "틀림"
    return "반만"


def belief_check(df: pd.DataFrame) -> dict:
    base = df[(df["행사"] == "없음") & (df["월급날"] == 0)]

    def m(s: pd.Series) -> float:
        return round(float(s.mean()), 1)

    texts = read_beliefs()
    cards = []

    # 믿음 1 — 비 오는 날 vs 맑은 날 (비가 더 많다)
    a, b = base[base["날씨"] == "비"], base[base["날씨"] == "맑음"]
    va, vb = m(a["per100"]), m(b["per100"])
    cards.append(dict(no=1, text=texts[0], kind="pair",
                      labels=["비 오는 날", "맑은 날"], values=[va, vb], days=[len(a), len(b)],
                      diff=round(va - vb, 1), badge=judge(va - vb)))

    # 믿음 2 — 금요일 vs 월–목 (금요일이 적다)
    a, b = base[base["요일"] == "금"], base[base["요일"].isin(["월", "화", "수", "목"])]
    va, vb = m(a["per100"]), m(b["per100"])
    cards.append(dict(no=2, text=texts[1], kind="pair",
                      labels=["금요일", "월–목"], values=[va, vb], days=[len(a), len(b)],
                      diff=round(va - vb, 1), badge=judge(vb - va)))

    # 믿음 3 — 메뉴별(높은 순), 돈가스가 1등인가
    menu = (base.groupby("메인메뉴")["per100"].agg(["mean", "size"])
                .sort_values("mean", ascending=False))
    menu_vals = [round(float(v), 1) for v in menu["mean"]]
    names = list(menu.index)
    top, second = menu_vals[0], menu_vals[1]
    don = menu_vals[names.index("돈가스")]
    if names[0] == "돈가스" and top - second >= GAP:
        badge3 = "맞음"
    elif top - don < GAP:
        badge3 = "반만"
    else:
        badge3 = "틀림"
    cards.append(dict(no=3, text=texts[2], kind="menu",
                      labels=names, values=menu_vals, days=[int(x) for x in menu["size"]],
                      rank=names.index("돈가스") + 1, top=names[0],
                      diff=round(don - top, 1) if names[0] != "돈가스" else round(top - second, 1),
                      badge=badge3))

    # 믿음 4 — 31도 이상 vs 25도 이상 31도 미만 (더우면 적다)
    t = base["최고기온_num"]
    a, b = base[t >= 31], base[(t >= 25) & (t < 31)]
    va, vb = m(a["per100"]), m(b["per100"])
    cards.append(dict(no=4, text=texts[3], kind="pair",
                      labels=["31도 이상", "25도 이상 31도 미만"], values=[va, vb], days=[len(a), len(b)],
                      diff=round(va - vb, 1), badge=judge(vb - va)))

    # 믿음 5 — 월요일 vs 화–목 (월요일이 적다)
    a, b = base[base["요일"] == "월"], base[base["요일"].isin(["화", "수", "목"])]
    va, vb = m(a["per100"]), m(b["per100"])
    cards.append(dict(no=5, text=texts[4], kind="pair",
                      labels=["월요일", "화–목"], values=[va, vb], days=[len(a), len(b)],
                      diff=round(va - vb, 1), badge=judge(vb - va)))

    # 메모에 없던 규칙 — 월급날(모두) vs 보통 날
    a = df[df["월급날"] == 1]
    va, vb = m(a["per100"]), m(base["per100"])
    cards.append(dict(no=0, text="월급날에는 식당에 오는 사람이 달라질까?", kind="pair",
                      labels=["월급날", "보통 날"], values=[va, vb], days=[len(a), len(base)],
                      diff=round(va - vb, 1), badge="메모에 없던 규칙"))

    return dict(base_days=len(base), cards=cards)


# ---------------------------------------------------------------- HTML 조각
def esc(s: object) -> str:
    return html.escape(str(s))


def badge_class(b: str) -> str:
    return {"맞음": "ok", "반만": "half", "틀림": "bad"}.get(b, "note")


def card_summary(c: dict) -> str:
    if c["kind"] == "menu":
        if c["top"] == "돈가스":
            return f"돈가스가 1등이고 2등보다 100명당 {c['diff']:.1f}명 많아요."
        return (f"1등은 {esc(c['top'])}, 돈가스는 {c['rank']}등이에요 "
                f"(1등보다 100명당 {abs(c['diff']):.1f}명 적음).")
    d = c["diff"]
    a, b = c["labels"]
    if abs(d) < 0.05:
        return f"{esc(a)}과 {esc(b)}이 100명당 같아요."
    more = "많아요" if d > 0 else "적어요"
    return f"{esc(a)}이 {esc(b)}보다 100명당 {abs(d):.1f}명 {more}."


def render_belief_card(c: dict, idx: int) -> str:
    head = "메모에 없던 규칙" if c["no"] == 0 else f"믿음 {c['no']}"
    if c["kind"] == "menu":
        nums = (f'<div class="nums"><div><span class="n">{c["values"][0]:.1f}</span>'
                f'<span class="l">1등 {esc(c["labels"][0])}</span></div>'
                f'<div><span class="n">{c["values"][c["rank"] - 1]:.1f}</span>'
                f'<span class="l">돈가스({c["rank"]}등)</span></div></div>')
        h = max(160, 26 * len(c["labels"]))
    else:
        nums = '<div class="nums">' + "".join(
            f'<div><span class="n">{v:.1f}</span><span class="l">{esc(l)} · {d}일</span></div>'
            for l, v, d in zip(c["labels"], c["values"], c["days"])
        ) + "</div>"
        h = 120
    return f"""
    <article class="card">
      <div class="card-top">
        <span class="tag">{head}</span>
        <span class="badge {badge_class(c['badge'])}">{esc(c['badge'])}</span>
      </div>
      <p class="quote">{esc(c['text'])}</p>
      {nums}
      <div class="chart" style="height:{h}px"><canvas id="belief{idx}"></canvas></div>
      <p class="sum">{card_summary(c)}</p>
    </article>"""


def section_beliefs(bc: dict, period: str) -> str:
    cards = "".join(render_belief_card(c, i) for i, c in enumerate(bc["cards"]))
    return f"""
  <section id="beliefs">
    <h2>영양사님 감 검증</h2>
    <p class="lead">정 영양사님(가상)의 '감 노트' 믿음 다섯 가지를 기록({esc(period)})으로 확인했어요.
    출근 인원이 다른 날도 견줄 수 있게 <b>출근 100명당 식수</b>(식수 ÷ 출근예정 × 100)의 평균으로 비교하고,
    행사가 없고 월급날이 아닌 날 {bc['base_days']}일만 썼어요.
    100명당 2명 이상 차이 나면 '차이 있음'으로 봤어요(2명은 사람이 정한 선).</p>
    <div class="legend"><span class="badge ok">맞음</span> 믿음대로 차이 있음
      <span class="badge half">반만</span> 차이가 2명보다 작음
      <span class="badge bad">틀림</span> 믿음과 반대로 차이 있음</div>
    <div class="grid">{cards}
    </div>
  </section>"""


def header(period: str) -> str:
    return f"""
  <header>
    <h1>한빛식당 밥 예보</h1>
    <p>(가상) 한빛정밀(주) 본사 구내식당 · 기록 기간 {esc(period)} · 만든 사람 총무팀 최 대리(가상)</p>
  </header>"""


CSS = f"""
:root {{ --accent:{ACCENT}; --warn:{WARN}; --grey:{GREY}; --bg:#f4f5f7; --ink:#1d2228; --sub:#5b6470; --line:#e2e5e9; }}
* {{ box-sizing:border-box; }}
html, body {{ margin:0; padding:0; }}
body {{ background:var(--bg); color:var(--ink); font-family:'Noto Sans KR', sans-serif; font-size:16px;
       line-height:1.6; word-break:keep-all; overflow-wrap:break-word; }}
.wrap {{ max-width:1080px; margin:0 auto; padding:24px 16px 48px; }}
header {{ padding:8px 0 20px; border-bottom:1px solid var(--line); margin-bottom:28px; }}
header h1 {{ margin:0 0 4px; font-size:30px; font-weight:700; }}
header p {{ margin:0; color:var(--sub); font-size:15px; }}
section {{ margin-bottom:40px; }}
h2 {{ font-size:22px; margin:0 0 8px; }}
.lead {{ color:var(--sub); margin:0 0 12px; font-size:15px; }}
.legend {{ display:flex; flex-wrap:wrap; gap:6px 12px; align-items:center; font-size:14px; color:var(--sub); margin-bottom:16px; }}
.grid {{ display:grid; grid-template-columns:repeat(auto-fill, minmax(min(100%, 320px), 1fr)); gap:16px; }}
.card {{ background:#fff; border:1px solid var(--line); border-radius:12px; padding:16px; min-width:0; }}
.card-top {{ display:flex; justify-content:space-between; align-items:center; gap:8px; }}
.tag {{ font-size:14px; color:var(--sub); font-weight:500; }}
.badge {{ display:inline-block; font-size:14px; font-weight:700; padding:2px 10px; border-radius:999px; color:#fff; white-space:nowrap; }}
.badge.ok {{ background:var(--accent); }}
.badge.half {{ background:var(--grey); }}
.badge.bad {{ background:var(--warn); }}
.badge.note {{ background:#fff; color:var(--sub); border:1px solid var(--grey); }}
.quote {{ font-weight:500; margin:10px 0 12px; }}
.nums {{ display:flex; gap:20px; margin-bottom:8px; }}
.nums .n {{ display:block; font-size:26px; font-weight:700; line-height:1.2; }}
.nums .l {{ display:block; font-size:14px; color:var(--sub); }}
.chart {{ position:relative; width:100%; }}
.sum {{ margin:10px 0 0; font-size:15px; }}
"""


def chart_script() -> str:
    return """
const DATA = JSON.parse(document.getElementById('page-data').textContent);
const C = DATA.colors;
Chart.defaults.font.family = "'Noto Sans KR', sans-serif";
Chart.defaults.font.size = 14;
DATA.beliefs.cards.forEach((c, i) => {
  const el = document.getElementById('belief' + i);
  if (!el) return;
  const isMenu = c.kind === 'menu';
  const colors = c.labels.map((l, j) => isMenu ? (l === '돈가스' ? C.accent : C.grey) : (j === 0 ? C.accent : C.grey));
  new Chart(el, {
    type: 'bar',
    data: { labels: c.labels, datasets: [{ data: c.values, backgroundColor: colors, borderRadius: 4, barThickness: isMenu ? 14 : 22 }] },
    options: {
      indexAxis: 'y', responsive: true, maintainAspectRatio: false, animation: false,
      plugins: { legend: { display: false },
                 tooltip: { callbacks: { label: (x) => '100명당 ' + x.parsed.x.toFixed(1) + '명 · ' + c.days[x.dataIndex] + '일' } } },
      scales: { x: { min: 0, max: 100, ticks: { stepSize: 25 }, grid: { color: '#eceef1' } },
                y: { grid: { display: false } } }
    }
  });
});
"""


def build_page(df: pd.DataFrame) -> str:
    period = f"{df['날짜'].min()} ~ {df['날짜'].max()}"
    bc = belief_check(df)
    data = dict(colors=dict(accent=ACCENT, warn=WARN, grey=GREY), beliefs=bc)
    data_json = json.dumps(data, ensure_ascii=False, sort_keys=True).replace("</", "<\\/")

    sections = [
        header(period),
        section_beliefs(bc, period),
    ]
    return f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>한빛식당 밥 예보</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="{FONT_CSS}">
<style>{CSS}</style>
</head>
<body>
<div class="wrap">{''.join(sections)}
</div>
<script id="page-data" type="application/json">{data_json}</script>
<script src="{CHART_JS}"></script>
<script>{chart_script()}</script>
</body>
</html>
"""


def main() -> None:
    df = load_clean()
    page = build_page(df)
    OUT.write_text(page, encoding="utf-8")

    bc = belief_check(df)
    print(f"기준 날(행사 없음 · 월급날 아님): {bc['base_days']}일")
    for c in bc["cards"]:
        head = "월급날" if c["no"] == 0 else f"믿음 {c['no']}"
        if c["kind"] == "menu":
            pairs = ", ".join(f"{l} {v:.1f}({d}일)" for l, v, d in zip(c["labels"], c["values"], c["days"]))
            print(f"{head} [{c['badge']}] 돈가스 {c['rank']}등 · {pairs}")
        else:
            pairs = " vs ".join(f"{l} {v:.1f}({d}일)" for l, v, d in zip(c["labels"], c["values"], c["days"]))
            print(f"{head} [{c['badge']}] {pairs} · 차이 {c['diff']:+.1f}")
    print(f"→ {OUT.relative_to(ROOT)} ({OUT.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
