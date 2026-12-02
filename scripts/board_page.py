"""바이어 리스크 보드 v1 — CSV를 읽어 계산하고 HTML 한 장을 쓴다.

입력: labs/day3/lab-d/buyer_board.csv (읽기만)
토큰: workbench/day3/outputs/design.md (아래 TOKENS에 그대로 옮김)
결과: workbench/day3/outputs/buyer_board.html
실행: uv run python scripts/board_page.py
같은 입력이면 같은 결과(정렬 고정, 시간 · 난수 없음).
"""

import json
import sys
from pathlib import Path

import pandas as pd

# ── design.md 토큰 (여기 한 곳에만 둔다) ─────────────────────────────
TOKENS = {
    # 색 6개
    "bg": "#F6F5F2",
    "surface": "#FFFFFF",
    "border": "#DEDCD6",
    "text": "#1D1C1A",
    "text-muted": "#5C5A55",
    "accent": "#2C5A85",
    # 등급 색 4개와 라벨 글자색
    "grade-s": "#2E7D4F",
    "grade-a": "#B7C94A",
    "grade-b": "#E8A93A",
    "grade-c": "#C0392B",
    "on-grade-s": "#FFFFFF",
    "on-grade-a": "#1D1C1A",
    "on-grade-b": "#1D1C1A",
    "on-grade-c": "#FFFFFF",
    # 글꼴
    "font": "'Noto Sans KR', sans-serif",
    # 글자 크기 6단계
    "fs-xs": "12px",
    "fs-sm": "14px",
    "fs-md": "16px",
    "fs-lg": "20px",
    "fs-xl": "28px",
    "fs-2xl": "40px",
    # 간격(4의 배수)
    "sp-1": "4px",
    "sp-2": "8px",
    "sp-3": "12px",
    "sp-4": "16px",
    "sp-5": "24px",
    "sp-6": "32px",
    "sp-7": "48px",
    # 모서리 · 그림자 · 폭
    "radius-sm": "4px",
    "radius": "8px",
    "shadow": "none",
    "page-max": "1184px",
}

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "labs/day3/lab-d/buyer_board.csv"
OUT = ROOT / "workbench/day3/outputs/buyer_board.html"
BASE_LINE = 17  # 처음 위험 선(%)
AS_OF = "2026-09-30"

COUNTRY_KO = {
    "ARE": "아랍에미리트", "BRA": "브라질", "CHN": "중국", "DEU": "독일",
    "EGY": "이집트", "GBR": "영국", "IDN": "인도네시아", "IND": "인도",
    "JPN": "일본", "MEX": "멕시코", "MYS": "말레이시아", "NGA": "나이지리아",
    "NLD": "네덜란드", "POL": "폴란드", "SAU": "사우디아라비아", "THA": "태국",
    "TUR": "튀르키예", "TWN": "대만", "USA": "미국", "VNM": "베트남",
}


def grade_for(pd_value: float, line: int) -> str:
    """위험 선(%)으로 등급을 매긴다. C부터 검사 — 페이지 JS의 gradeFor와 같은 규칙."""
    t = line / 100
    if pd_value >= t:
        return "C"
    if pd_value >= t / 2:
        return "B"
    if pd_value >= t / 4:
        return "A"
    return "S"


def none_if_na(v):
    return None if pd.isna(v) else v


def load() -> pd.DataFrame:
    df = pd.read_csv(SRC, encoding="utf-8-sig")
    unknown = sorted(set(df["country_code"]) - set(COUNTRY_KO))
    if unknown:
        sys.exit(f"COUNTRY_KO에 없는 나라 코드: {unknown} — 사전에 더한 뒤 다시 실행하세요.")
    df["country_ko"] = df["country_code"].map(COUNTRY_KO)
    return df.sort_values(["pd_30d", "buyer_id"], ascending=[False, True]).reset_index(drop=True)


def report(df: pd.DataFrame) -> None:
    regraded = df["pd_30d"].apply(lambda p: grade_for(p, BASE_LINE))
    match = int((regraded == df["grade"]).sum())
    counts = df["grade"].value_counts().reindex(list("SABC"), fill_value=0)
    ar_by = df.groupby("grade")["open_ar_usd"].sum().reindex(list("SABC"), fill_value=0)
    total = int(df["open_ar_usd"].sum())
    c_ar = int(ar_by["C"])
    od = df[df["overdue_usd"] > 0]
    print("[확인] 등급별 곳 수(grade 열):", {g: int(counts[g]) for g in "SABC"}, "합", int(counts.sum()))
    print("[확인] 등급별 채권:", {g: f"${int(ar_by[g]):,}" for g in "SABC"})
    print(f"[확인] C등급 채권 ${c_ar:,} / 전체 채권 ${total:,} ({c_ar / total * 100:.1f}%)")
    print(f"[확인] 연체 ${int(od['overdue_usd'].sum()):,} · {len(od)}곳")
    print(f"[확인] grade 열 = {BASE_LINE}% 규칙 다시 매김: {match}/{len(df)}줄 일치")
    reg = df.groupby("region")["open_ar_usd"].sum().sort_values(ascending=False)
    print("[확인] 지역별 채권:", {k: f"${int(v):,}" for k, v in reg.items()})


def page_data(df: pd.DataFrame) -> list[dict]:
    rows = []
    for r in df.itertuples(index=False):
        rows.append({
            "id": r.buyer_id,
            "name": r.buyer_name,
            "country": r.country_ko,
            "region": r.region,
            "ar": int(r.open_ar_usd),
            "overdue": int(r.overdue_usd),
            "pd": float(r.pd_30d),
            "signal": none_if_na(r.signal_1),
        })
    return rows


CSS = """
:root { /*TOKENS*/ }
* { box-sizing: border-box; }
html { -webkit-text-size-adjust: 100%; }
body {
  margin: 0; background: var(--bg); color: var(--text);
  font-family: var(--font); font-size: var(--fs-md); line-height: 1.5;
  word-break: keep-all; overflow-wrap: break-word;
}
.num { font-variant-numeric: tabular-nums; white-space: nowrap; }
.page { max-width: calc(var(--page-max) + var(--sp-7) * 2); margin: 0 auto; padding: var(--sp-7); }
header.head { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: baseline; gap: var(--sp-2) var(--sp-5); margin-bottom: var(--sp-6); }
header.head h1 { margin: 0; font-size: var(--fs-xl); font-weight: 700; color: var(--text); }
header.head .scope { margin: var(--sp-1) 0 0; font-size: var(--fs-sm); color: var(--text-muted); }
header.head .asof { font-size: var(--fs-sm); color: var(--text-muted); }
header.head .asof strong { color: var(--text); font-weight: 500; }
section { margin-bottom: var(--sp-6); }
h2 { margin: 0 0 var(--sp-4); font-size: var(--fs-lg); font-weight: 700; color: var(--text); }
.card { background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius); box-shadow: var(--shadow); padding: var(--sp-5); }

/* KPI */
.kpis { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: var(--sp-5); }
.kpi .label { margin: 0; font-size: var(--fs-sm); color: var(--text-muted); }
.kpi .kpi-num { display: block; overflow: hidden; margin: var(--sp-2) 0 var(--sp-1); font-size: var(--fs-2xl); font-weight: 700; line-height: 1.2; color: var(--text); text-align: left; }
.kpi .kpi-num.s1 { font-size: var(--fs-xl); }
.kpi .kpi-num.s2 { font-size: var(--fs-lg); }
.kpi .sub { margin: 0; font-size: var(--fs-sm); color: var(--text-muted); }

/* 등급 분포 + 슬라이더 */
.split { display: grid; grid-template-columns: minmax(0, 2fr) minmax(0, 1fr); gap: var(--sp-5); }
.gbar { display: flex; height: var(--sp-6); border-radius: var(--radius-sm); overflow: hidden; background: var(--border); }
.gbar .seg { display: flex; align-items: center; justify-content: center; font-size: var(--fs-xs); font-weight: 700; }
.legend { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: var(--sp-3); margin: var(--sp-4) 0 0; padding: 0; list-style: none; }
.legend li { display: flex; flex-direction: column; gap: var(--sp-1); font-size: var(--fs-sm); color: var(--text); }
.legend .amt { color: var(--text-muted); }
.badge { display: inline-block; padding: 0 var(--sp-2); border-radius: var(--radius-sm); font-size: var(--fs-xs); font-weight: 700; line-height: 1.7; }
.g-S { background: var(--grade-s); color: var(--on-grade-s); }
.g-A { background: var(--grade-a); color: var(--on-grade-a); }
.g-B { background: var(--grade-b); color: var(--on-grade-b); }
.g-C { background: var(--grade-c); color: var(--on-grade-c); }
.slider-head { display: flex; justify-content: space-between; align-items: baseline; gap: var(--sp-3); }
.slider-head label { font-size: var(--fs-md); font-weight: 500; color: var(--text); }
.slider-head output { font-size: var(--fs-xl); font-weight: 700; color: var(--text); }
input[type=range] { width: 100%; margin: var(--sp-4) 0 var(--sp-1); accent-color: var(--accent); }
.range-ends { display: flex; justify-content: space-between; font-size: var(--fs-xs); color: var(--text-muted); }
.rule { margin: var(--sp-3) 0 0; font-size: var(--fs-xs); color: var(--text-muted); }
.delta { margin: var(--sp-3) 0 0; font-size: var(--fs-sm); font-weight: 500; color: var(--text); }

/* 위험 상위 10 */
table.top { width: 100%; border-collapse: collapse; font-size: var(--fs-sm); color: var(--text); }
table.top th { padding: var(--sp-2) var(--sp-3); border-bottom: 1px solid var(--border); font-size: var(--fs-xs); font-weight: 500; color: var(--text-muted); text-align: left; white-space: nowrap; }
table.top td { padding: var(--sp-3); border-bottom: 1px solid var(--border); vertical-align: top; text-align: left; }
table.top tr:last-child td { border-bottom: 0; }
table.top .r { text-align: right; }
table.top .sig { color: var(--text-muted); }
.top-wrap { padding: var(--sp-2) var(--sp-3); }
.top-cards { display: none; gap: var(--sp-3); margin: 0; padding: 0; list-style: none; }
.tcard .row1 { display: flex; justify-content: space-between; align-items: flex-start; gap: var(--sp-3); }
.tcard .nm { margin: 0; font-size: var(--fs-md); font-weight: 500; color: var(--text); }
.tcard .ct { margin: 0; font-size: var(--fs-xs); color: var(--text-muted); }
.tcard dl { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: var(--sp-2); margin: var(--sp-3) 0; }
.tcard dt { font-size: var(--fs-xs); color: var(--text-muted); }
.tcard dd { margin: 0; font-size: var(--fs-sm); font-weight: 500; color: var(--text); text-align: left; }
.tcard .sig { margin: 0; font-size: var(--fs-sm); color: var(--text-muted); }

/* 지역별 채권 */
.regions { margin: 0; padding: 0; list-style: none; display: grid; gap: var(--sp-4); }
.reg { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 3fr) minmax(0, 1fr); gap: var(--sp-4); align-items: center; }
.reg .rn { font-size: var(--fs-sm); font-weight: 500; color: var(--text); }
.reg .track { height: var(--sp-4); }
.reg .bar { height: 100%; background: var(--border); border-radius: var(--radius-sm); overflow: hidden; }
.reg .bar .c { height: 100%; background: var(--grade-c); }
.reg .vals { text-align: right; font-size: var(--fs-sm); color: var(--text); }
.reg .vals .cv { display: block; font-size: var(--fs-xs); color: var(--text-muted); }
.reg-note { margin: var(--sp-4) 0 0; font-size: var(--fs-xs); color: var(--text-muted); }

footer { padding-top: var(--sp-4); border-top: 1px solid var(--border); font-size: var(--fs-xs); color: var(--text-muted); }

:focus-visible { outline: 1px solid var(--accent); outline-offset: var(--sp-1); }

@media (max-width: 640px) {
  .page { padding: var(--sp-5) var(--sp-4); }
  .card { padding: var(--sp-4); }
  .kpis { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: var(--sp-3); }
  .kpi .kpi-num { font-size: var(--fs-xl); }
  .kpi .kpi-num.s1 { font-size: var(--fs-lg); }
  .kpi .kpi-num.s2 { font-size: var(--fs-md); }
  .split { grid-template-columns: minmax(0, 1fr); gap: var(--sp-3); }
  .legend { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .top-wrap { display: none; }
  .top-cards { display: grid; }
  .reg { grid-template-columns: minmax(0, 1fr) auto; gap: var(--sp-1) var(--sp-3); }
  .reg .track { grid-column: 1 / -1; grid-row: 2; }
}
"""

BODY = """
<div class="page">
  <header class="head">
    <div>
      <h1>바이어 리스크 한눈에</h1>
      <p class="scope">(가상) 한빛정밀(주) 바이어 150곳 · 합성 데이터</p>
    </div>
    <div class="asof">기준일 <strong class="num">__AS_OF__</strong></div>
  </header>

  <section aria-label="핵심 숫자">
    <div class="kpis">
      <div class="card kpi"><p class="label">위험 바이어</p><span class="kpi-num num" id="k-c-count"></span><p class="sub" id="k-c-count-sub"></p></div>
      <div class="card kpi"><p class="label">C등급 채권</p><span class="kpi-num num" id="k-c-ar"></span><p class="sub" id="k-c-ar-sub"></p></div>
      <div class="card kpi"><p class="label">전체 채권</p><span class="kpi-num num" id="k-total"></span><p class="sub" id="k-total-sub"></p></div>
      <div class="card kpi"><p class="label">연체 금액</p><span class="kpi-num num" id="k-od"></span><p class="sub" id="k-od-sub"></p></div>
    </div>
  </section>

  <section class="split">
    <div class="card">
      <h2>신호등 등급 분포</h2>
      <div class="gbar" id="gbar" role="img" aria-label="등급별 곳 수 막대"></div>
      <ul class="legend" id="legend"></ul>
    </div>
    <div class="card">
      <div class="slider-head">
        <label for="line">위험 선</label>
        <output class="num" id="line-out" for="line"></output>
      </div>
      <input type="range" id="line" min="5" max="30" step="1" value="__BASE__">
      <div class="range-ends num"><span>5%</span><span>30%</span></div>
      <p class="delta num" id="delta"></p>
      <p class="rule">위험 점수가 선 이상이면 C, 선의 절반 이상이면 B, 4분의 1 이상이면 A, 나머지는 S입니다.</p>
    </div>
  </section>

  <section>
    <h2>위험 상위 10 — 이번 주 전화할 곳</h2>
    <div class="card top-wrap">
      <table class="top">
        <thead><tr>
          <th scope="col">바이어</th><th scope="col">나라</th><th scope="col">등급</th>
          <th scope="col" class="r">위험 점수</th><th scope="col" class="r">채권</th><th scope="col" class="r">연체</th>
          <th scope="col">위험 신호</th>
        </tr></thead>
        <tbody id="top-body"></tbody>
      </table>
    </div>
    <ul class="top-cards" id="top-cards"></ul>
  </section>

  <section>
    <h2>지역별 채권</h2>
    <div class="card">
      <ul class="regions" id="regions"></ul>
      <p class="reg-note">회색 막대는 지역 채권 전체, 빨간 부분은 지금 위험 선에서 C등급인 몫입니다.</p>
    </div>
  </section>

  <footer>(가상) 합성 데이터 · 기준일 __AS_OF__ · 위험 점수는 판단을 돕는 값이고 결정은 사람이 합니다</footer>
</div>
"""

JS = """
(function () {
  var BUYERS = JSON.parse(document.getElementById('board-data').textContent);
  var BASE = __BASE__;
  var GRADES = ['S', 'A', 'B', 'C'];

  function gradeFor(pd, line) {            // board_page.py grade_for와 같은 규칙(C부터 검사)
    var t = line / 100;
    if (pd >= t) return 'C';
    if (pd >= t / 2) return 'B';
    if (pd >= t / 4) return 'A';
    return 'S';
  }
  function comma(n) { return Math.round(Math.abs(n)).toString().replace(/\\B(?=(\\d{3})+(?!\\d))/g, ','); }
  function money(n) { return (n < 0 ? '\\u2212' : '') + '$' + comma(n); }
  function signedMoney(n) { return (n < 0 ? '\\u2212' : '+') + '$' + comma(n); }
  function signedCount(n) { return (n < 0 ? '\\u2212' : '+') + Math.abs(n) + '곳'; }
  function pct1(x) { return (x * 100).toFixed(1) + '%'; }
  function esc(s) {
    return String(s).replace(/[&<>"]/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c];
    });
  }
  function $(id) { return document.getElementById(id); }

  var totalAR = 0, odSum = 0, odCount = 0, regionTotal = {};
  BUYERS.forEach(function (b) {
    totalAR += b.ar;
    if (b.overdue > 0) { odSum += b.overdue; odCount += 1; }
    regionTotal[b.region] = (regionTotal[b.region] || 0) + b.ar;
  });
  var regions = Object.keys(regionTotal).sort(function (a, b) {
    return regionTotal[b] - regionTotal[a] || (a < b ? -1 : 1);
  });
  var regionMax = regionTotal[regions[0]];

  function summarize(line) {
    var s = { count: { S: 0, A: 0, B: 0, C: 0 }, ar: { S: 0, A: 0, B: 0, C: 0 }, regionC: {} };
    BUYERS.forEach(function (b) {
      var g = gradeFor(b.pd, line);
      s.count[g] += 1; s.ar[g] += b.ar;
      if (g === 'C') s.regionC[b.region] = (s.regionC[b.region] || 0) + b.ar;
    });
    return s;
  }
  var base = summarize(BASE);

  function fitKpi() {
    var els = document.querySelectorAll('.kpi-num');
    for (var i = 0; i < els.length; i++) {
      var el = els[i];
      el.classList.remove('s1', 's2');
      if (el.scrollWidth > el.clientWidth) el.classList.add('s1');
      if (el.scrollWidth > el.clientWidth) { el.classList.remove('s1'); el.classList.add('s2'); }
    }
  }

  function render(line) {
    var s = summarize(line);
    $('line-out').textContent = line + '%';

    $('k-c-count').textContent = s.count.C + '곳';
    $('k-c-count-sub').textContent = 'C등급 · 위험 선 ' + line + '%';
    $('k-c-ar').textContent = money(s.ar.C);
    $('k-c-ar-sub').textContent = '전체 채권의 ' + pct1(totalAR ? s.ar.C / totalAR : 0);
    $('k-total').textContent = money(totalAR);
    $('k-total-sub').textContent = BUYERS.length + '곳';
    $('k-od').textContent = money(odSum);
    $('k-od-sub').textContent = odCount + '곳에서 연체';

    var n = BUYERS.length, bar = '', leg = '';
    GRADES.forEach(function (g) {
      var w = s.count[g] / n * 100;
      if (s.count[g] > 0) {
        bar += '<div class="seg g-' + g + '" style="width:' + w.toFixed(3) + '%">' + (w >= 4 ? g : '') + '</div>';
      }
      leg += '<li><span><span class="badge g-' + g + '">' + g + '</span> <strong class="num">' + s.count[g] + '곳</strong></span>' +
             '<span class="amt num">' + money(s.ar[g]) + '</span></li>';
    });
    $('gbar').innerHTML = bar;
    $('gbar').setAttribute('aria-label', GRADES.map(function (g) { return g + ' ' + s.count[g] + '곳'; }).join(', '));
    $('legend').innerHTML = leg;

    $('delta').textContent = '처음 ' + BASE + '%보다 C등급 ' + signedCount(s.count.C - base.count.C) + ' · ' + signedMoney(s.ar.C - base.ar.C);

    var rows = '', cards = '';
    BUYERS.slice(0, 10).forEach(function (b) {
      var g = gradeFor(b.pd, line);
      var sig = b.signal === null ? '–' : esc(b.signal);
      rows += '<tr><td>' + esc(b.name) + '</td><td>' + esc(b.country) + '</td>' +
              '<td><span class="badge g-' + g + '">' + g + '</span></td>' +
              '<td class="r num">' + pct1(b.pd) + '</td><td class="r num">' + money(b.ar) + '</td>' +
              '<td class="r num">' + money(b.overdue) + '</td><td class="sig">' + sig + '</td></tr>';
      cards += '<li class="card tcard"><div class="row1"><div><p class="nm">' + esc(b.name) + '</p>' +
               '<p class="ct">' + esc(b.country) + ' · ' + esc(b.region) + '</p></div>' +
               '<span class="badge g-' + g + '">' + g + '</span></div>' +
               '<dl><div><dt>위험 점수</dt><dd class="num">' + pct1(b.pd) + '</dd></div>' +
               '<div><dt>채권</dt><dd class="num">' + money(b.ar) + '</dd></div>' +
               '<div><dt>연체</dt><dd class="num">' + money(b.overdue) + '</dd></div></dl>' +
               '<p class="sig">' + sig + '</p></li>';
    });
    $('top-body').innerHTML = rows;
    $('top-cards').innerHTML = cards;

    var reg = '';
    regions.forEach(function (r) {
      var t = regionTotal[r], c = s.regionC[r] || 0;
      reg += '<li class="reg"><span class="rn">' + esc(r) + '</span>' +
             '<div class="track"><div class="bar" style="width:' + (t / regionMax * 100).toFixed(3) + '%">' +
             '<div class="c" style="width:' + (t ? c / t * 100 : 0).toFixed(3) + '%"></div></div></div>' +
             '<span class="vals num">' + money(t) + '<span class="cv">C ' + money(c) + '</span></span></li>';
    });
    $('regions').innerHTML = reg;

    fitKpi();
  }

  var slider = $('line');
  slider.addEventListener('input', function () { render(parseInt(slider.value, 10)); });
  window.addEventListener('resize', fitKpi);
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(fitKpi);
  render(parseInt(slider.value, 10));
})();
"""

HTML = """<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>바이어 리스크 한눈에</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;500;700&display=swap">
<style>__CSS__</style>
</head>
<body>
__BODY__
<script type="application/json" id="board-data">__DATA__</script>
<script>__JS__</script>
</body>
</html>
"""


def build_html(rows: list[dict]) -> str:
    root_vars = " ".join(f"--{k}: {v};" for k, v in TOKENS.items())
    data = json.dumps(rows, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    html = HTML
    html = html.replace("__CSS__", CSS.replace("/*TOKENS*/", root_vars))
    html = html.replace("__BODY__", BODY)
    html = html.replace("__JS__", JS)
    html = html.replace("__AS_OF__", AS_OF).replace("__BASE__", str(BASE_LINE))
    html = html.replace("__DATA__", data)  # 데이터는 마지막에(데이터 안 글자가 다른 자리표시와 섞이지 않게)
    return html


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    df = load()
    report(df)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(build_html(page_data(df)), encoding="utf-8", newline="\n")
    print(f"[완료] {OUT.relative_to(ROOT).as_posix()} ({OUT.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
