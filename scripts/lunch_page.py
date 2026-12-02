"""3일차 실습 C — 한빛식당(가상) '밥 예보' 페이지 만들기.

workbench/day3/outputs/lunch_clean.csv 를 읽어 계산하고
workbench/day3/outputs/hanbit_lunch.html 한 장을 쓴다(같은 입력이면 같은 페이지).
페이지는 손으로 고치지 않는다 — 이 스크립트를 고쳐 다시 만든다.

지금 구역: 머리 · 다음 주 예보 · 예보 성적표 · 영양사님 감 검증 · 메뉴 한눈에 보기 · 고생하셨어요 · 만든 방법
실행: uv run python scripts/lunch_page.py
"""

from __future__ import annotations

import html
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd
from lightgbm import LGBMRegressor
from sklearn.linear_model import LinearRegression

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


# ---------------------------------------------------------------- 예보관 시험 계산
TEST_START = "2026-09-14"   # 이 날부터 = 시험 기간
SPARE = 10                  # AI 준비 = 예보 + 10
COST = 4500                 # 1인분 원가(가정)
TEXT_COLS = ["요일", "날씨", "메인메뉴", "행사"]
NUM_COLS = ["최고기온", "월급날", "출근예정"]
MENU_MULT = {"돈가스": 1.1, "카레": 1.1, "샐러드": 0.9}
EVENTS = {
    "2026-09-23": "추석 연휴 전날 · 돈가스",
    "2026-09-30": "비 오는 수요일 · 카레",
}


def make_X(frame: pd.DataFrame, temp_fill: float, columns: list[str] | None = None) -> pd.DataFrame:
    """재료 열을 만든다. columns 를 주면 배울 때와 같은 열로 맞추고 없는 열은 0."""
    x = frame[TEXT_COLS + NUM_COLS].copy()
    x["최고기온"] = pd.to_numeric(x["최고기온"], errors="coerce").fillna(temp_fill)
    x["행사"] = x["행사"].replace("", "없음")
    x = pd.get_dummies(x, columns=TEXT_COLS, dtype=int)
    if columns is not None:
        x = x.reindex(columns=columns, fill_value=0)
    return x.astype(float)


def formula(history: pd.DataFrame, day: str, weekday: str, menu: str) -> float:
    """영양사님 공식: 그날 전 같은 요일 실제 식수 4개(가장 가까운 날부터)의 평균 × 메뉴 배수."""
    prev = history[(history["날짜"] < day) & (history["요일"] == weekday)].sort_values("날짜").tail(4)
    return float(prev["식수"].mean()) * MENU_MULT.get(menu, 1.0)


def forecast_test(df: pd.DataFrame) -> tuple[dict, dict]:
    """(페이지에 넣을 숫자, 다음 주 예보에 쓸 예보관 · 열 · 빈칸 값)"""
    train = df[df["날짜"] < TEST_START]
    test = df[df["날짜"] >= TEST_START]
    temp_fill = float(pd.to_numeric(train["최고기온"], errors="coerce").median())

    X_train = make_X(train, temp_fill)
    cols = list(X_train.columns)
    X_test = make_X(test, temp_fill, cols)
    y_train, y_test = train["식수"].to_numpy(float), test["식수"].to_numpy(float)

    models = {
        "선형 회귀": LinearRegression(),
        "LightGBM": LGBMRegressor(n_estimators=300, learning_rate=0.05, num_leaves=15,
                                  min_child_samples=5, random_state=42, verbose=-1),
    }
    preds, scores = {}, {}
    for name, mdl in models.items():
        mdl.fit(X_train, y_train)
        preds[name] = mdl.predict(X_test)
        scores[name] = float(np.mean(np.abs(preds[name] - y_test)))
    chosen = min(scores, key=scores.get)

    ai = preds[chosen]
    fm = np.array([formula(df, r["날짜"], r["요일"], r["메인메뉴"]) for _, r in test.iterrows()])

    def outcome(prep: np.ndarray) -> dict:
        left = np.clip(prep - y_test, 0, None)
        short = np.clip(y_test - prep, 0, None)
        return dict(left=round(float(left.sum())), left_won=round(float(left.sum())) * COST,
                    short=round(float(short.sum())), short_days=int((short > 0).sum()))

    ai_res = outcome(ai + SPARE) | dict(mae=round(float(np.mean(np.abs(ai - y_test))), 1))
    fm_res = outcome(fm) | dict(mae=round(float(np.mean(np.abs(fm - y_test))), 1))

    days = list(test["날짜"])
    marks = []
    for d, note in EVENTS.items():
        if d in days:
            i = days.index(d)
            marks.append(dict(date=d, idx=i, note=note, actual=int(y_test[i]),
                              ai=round(float(ai[i])), ai_prep=round(float(ai[i] + SPARE)),
                              formula=round(float(fm[i]))))

    result = dict(
        train_days=len(train), test_days=len(test), test_from=days[0], test_to=days[-1],
        scores={k: round(v, 1) for k, v in scores.items()}, chosen=chosen,
        labels=[d[5:].replace("-", "/") for d in days],
        actual=[int(v) for v in y_test],
        ai=[round(float(v), 1) for v in ai],
        formula=[round(float(v), 1) for v in fm],
        ai_res=ai_res, fm_res=fm_res, marks=marks,
    )
    ctx = dict(model=models[chosen], cols=cols, temp_fill=temp_fill, chosen=chosen)
    return result, ctx


# ---------------------------------------------------------------- 다음 주 예보 계산
NEXT_PLAN = ROOT / "labs/day3/lab-c/next_week_plan.csv"


def comment(r: dict) -> str:
    """영양사님께 드리는 한 줄 — 그날 조건과 공식과의 차이(코드가 계산한 숫자만)."""
    conds = [f"{r['weekday']}요일", f"{r['weather']} 예보", r["menu"]]
    if r["event"] != "없음":
        conds.append(r["event"])
    if r["payday"]:
        conds.append("월급날")
    d = r["pred"] - r["formula"]
    if abs(d) < 5:
        tail = f"영양사님 공식({r['formula']}인분)과 거의 같아요(차이 {abs(d)}명)."
    elif d > 0:
        tail = f"영양사님 공식({r['formula']}인분)보다 {d}명 많이 오실 것 같아요."
    else:
        tail = f"영양사님 공식({r['formula']}인분)보다 {-d}명 적게 오실 것 같아요."
    return f"{' · '.join(conds)}인 날이에요. {tail}"


def next_week(df: pd.DataFrame, ctx: dict) -> dict:
    plan = pd.read_csv(NEXT_PLAN, encoding="utf-8-sig", dtype=str, keep_default_na=False)
    q = pd.DataFrame({
        "날짜": plan["날짜"],
        "요일": plan["요일"],
        "날씨": plan["날씨예보"],
        "최고기온": plan["최고기온예보"],
        "메인메뉴": plan["메인메뉴"],
        "행사": plan["행사"].replace("", "없음"),
        "월급날": (plan["월급날"].str.strip() == "Y").astype(int),
        "출근예정": plan["출근예정"].astype(int),
    })
    X = make_X(q, ctx["temp_fill"], ctx["cols"])
    preds = ctx["model"].predict(X)

    days = []
    for (_, r), p in zip(q.iterrows(), preds):
        pred = round(float(p))
        day = dict(date=r["날짜"], md=r["날짜"][5:].replace("-", "/"), weekday=r["요일"],
                   weather=r["날씨"], temp=r["최고기온"], menu=r["메인메뉴"], event=r["행사"],
                   payday=int(r["월급날"]), staff=int(r["출근예정"]),
                   pred=pred, prep=pred + SPARE,
                   formula=round(formula(df, r["날짜"], r["요일"], r["메인메뉴"])))
        day["comment"] = comment(day)
        days.append(day)
    hi = max(range(len(days)), key=lambda i: days[i]["pred"])
    lo = min(range(len(days)), key=lambda i: days[i]["pred"])
    return dict(days=days, hi=hi, lo=lo, chosen=ctx["chosen"])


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


def section_next_week(nw: dict) -> str:
    cards = []
    for i, d in enumerate(nw["days"]):
        flag = ""
        if i == nw["hi"]:
            flag = '<span class="badge ok">이번 주 가장 많은 날</span>'
        elif i == nw["lo"]:
            flag = '<span class="badge half">이번 주 가장 적은 날</span>'
        chips = [d["weather"], d["menu"]]
        if d["event"] != "없음":
            chips.append(d["event"])
        if d["payday"]:
            chips.append("월급날")
        chip_html = "".join(f'<span class="chip">{esc(c)}</span>' for c in chips)
        cls = "day hi" if i == nw["hi"] else "day lo" if i == nw["lo"] else "day"
        cards.append(f"""
      <article class="card {cls}">
        <div class="day-top"><span class="date">{esc(d['md'])} ({esc(d['weekday'])})</span>{flag}</div>
        <p class="big">{d['pred']}명</p>
        <p class="prep">준비 {d['prep']}인분</p>
        <p class="small">영양사님 공식이면 {d['formula']}인분</p>
        <div class="chips">{chip_html}</div>
        <p class="cmt">{esc(d['comment'])}</p>
      </article>""")
    first, last = nw["days"][0]["md"], nw["days"][-1]["md"]
    return f"""
  <section id="next-week">
    <h2>다음 주 예보</h2>
    <p class="lead">{esc(first)} ~ {esc(last)} 계획(메뉴 · 날씨예보 · 행사 · 출근예정)을 시험에서 이긴 우리 예보관({esc(nw['chosen'])})에게 물었어요.
    준비 인분 = 예보 + {SPARE}인분이에요.</p>
    <div class="week">{''.join(cards)}
    </div>
  </section>"""


def section_scorecard(fc: dict) -> str:
    other = [k for k in fc["scores"] if k != fc["chosen"]][0]
    a, f = fc["ai_res"], fc["fm_res"]
    marks = "".join(
        f'<li><b>{m["date"][5:].replace("-", "/")}</b> {esc(m["note"])} — 실제 {m["actual"]}명 · '
        f'우리 예보관 {m["ai"]}명(준비 {m["ai_prep"]}인분) · 영양사님 공식 {m["formula"]}인분</li>'
        for m in fc["marks"]
    )

    def pair(title: str, ai_main: str, ai_sub: str, fm_main: str, fm_sub: str) -> str:
        return f"""
      <article class="card">
        <p class="tag">{title}</p>
        <div class="vs">
          <div><span class="who">AI(우리 예보관)</span><span class="n">{ai_main}</span><span class="l">{ai_sub}</span></div>
          <div><span class="who">영양사님 공식</span><span class="n">{fm_main}</span><span class="l">{fm_sub}</span></div>
        </div>
      </article>"""

    cards = (
        pair("하루 평균 몇 인분 차이", f"{a['mae']:.1f}인분", "예보와 실제의 차이",
             f"{f['mae']:.1f}인분", "공식과 실제의 차이")
        + pair("남은 밥", f"{a['left']:,}인분", f"{a['left_won']:,}원",
               f"{f['left']:,}인분", f"{f['left_won']:,}원")
        + pair("모자란 밥(컵라면을 드신 분)", f"{a['short']:,}인분", f"모자란 날 {a['short_days']}일",
               f"{f['short']:,}인분", f"모자란 날 {f['short_days']}일")
    )
    return f"""
  <section id="scorecard">
    <h2>예보 성적표</h2>
    <p class="lead">{fc['test_from']} 전의 기록 {fc['train_days']}일로 배우고, 그 뒤 {fc['test_days']}일({esc(fc['test_from'])} ~ {esc(fc['test_to'])})은 배울 때 쓰지 않고 시험만 봤어요.</p>
    <div class="grid two">
      <article class="card">
        <p class="tag">예보관 두 명의 시험 성적 — 하루 평균 몇 인분 차이</p>
        <div class="vs">
          <div><span class="who">선형 회귀</span><span class="n">{fc['scores']['선형 회귀']:.1f}인분</span></div>
          <div><span class="who">LightGBM</span><span class="n">{fc['scores']['LightGBM']:.1f}인분</span></div>
        </div>
        <p class="sum"><span class="badge ok">우리 예보관</span> <b>{esc(fc['chosen'])}</b> — {esc(other)}보다 차이가 작아요.</p>
        <p class="sum">복잡한 쪽이 늘 이기지는 않는다 — 시험으로 고른다.</p>
        <p class="note">예보관 설정은 모두 같은 결과를 보려고 고정했어요.</p>
      </article>
      <article class="card">
        <p class="tag">시험 {fc['test_days']}일 — 실제 · 우리 예보관 · 영양사님 공식</p>
        <div class="chart" style="height:260px"><canvas id="testChart"></canvas></div>
        <ul class="marks">{marks}</ul>
      </article>
    </div>
    <p class="lead" style="margin-top:16px">AI 준비 = 우리 예보관의 예보 + {SPARE}인분, 영양사님 준비 = 공식. 1인분 원가 {COST:,}원(가정).</p>
    <div class="grid">{cards}
    </div>
  </section>"""


# ---------------------------------------------------------------- 9-⑥ 내 아이디어: 메뉴 한눈에 보기 · 고생하셨어요
# 1인분 칼로리(kcal) — 참고용 어림값(가정).
# 점심 기록 · 한빛식당(가상) 식단표에는 영양 정보가 없어서, 밥 · 국이 함께 나오는 한 끼 1인분의
# 일반적인 평균 열량을 50 kcal 단위로 어림해 넣었다. 실제 식단표의 영양 정보를 받으면 그 값으로 바꾼다.
# (값이 없는 메뉴는 화면에 '확인 필요')
MENU_KCAL: dict[str, int] = {
    "카레": 650,
    "돈가스": 750,
    "치킨마요": 750,
    "제육볶음": 700,
    "김치찌개": 550,
    "비빔밥": 600,
    "짜장": 700,
    "국수": 450,
    "생선구이": 550,
    "샐러드": 350,
}
KCAL_NOTE = "참고용 어림값(가정) — 한 끼 1인분의 일반적인 평균 열량을 50 kcal 단위로 어림한 값"


def menu_overview(bc: dict) -> dict:
    """감 검증 믿음 3에서 계산한 메뉴별 '출근 100명당 식수'를 그대로 쓴다."""
    menu_card = next(c for c in bc["cards"] if c["kind"] == "menu")
    normal = next(c for c in bc["cards"] if c["no"] == 0)["values"][1]  # 보통 날 평균
    rows = []
    for name, v, d in zip(menu_card["labels"], menu_card["values"], menu_card["days"]):
        gap = round(v - normal, 1)
        level = "많이 찾음" if gap >= GAP else "덜 찾음" if gap <= -GAP else "보통"
        rows.append(dict(menu=name, per100=v, days=d, gap=gap, level=level,
                         kcal=MENU_KCAL.get(name)))
    return dict(normal=normal, rows=rows)


def section_menu(mo: dict) -> str:
    cls = {"많이 찾음": "ok", "보통": "half", "덜 찾음": "bad"}
    trs = "".join(
        f"<tr><td class='menu-name'>{esc(r['menu'])}</td>"
        f"<td class='num' data-label='100명당'>{r['per100']:.1f}</td>"
        f"<td class='num' data-label='보통 날과 차이'>{r['gap']:+.1f}</td>"
        f"<td data-label='얼마나 찾나'><span class='badge {cls[r['level']]}'>{r['level']}</span></td>"
        f"<td class='num' data-label='1인분 칼로리(어림값)'>"
        f"{('약 ' + format(r['kcal'], ',') + ' kcal') if r['kcal'] else '확인 필요'}</td></tr>"
        for r in mo["rows"]
    )
    return f"""
  <section id="menu">
    <h2>메뉴 한눈에 보기</h2>
    <p class="lead">맛은 기록에 없어서, 그 메뉴가 나온 날 <b>출근 100명당 몇 분이 오셨는지</b>로 '얼마나 찾으셨나'를 봤어요
    (행사 없고 월급날 아닌 날, 보통 날 평균 {mo['normal']:.1f}명과 견줌 · 2명 이상 차이 나면 많이/덜 찾음).
    많이 찾는다고 꼭 맛있다는 뜻은 아니에요 — 맛은 영양사님과 직원분들 말씀이 더 정확해요.</p>
    <div class="table-wrap">
      <table class="menu-table">
        <thead><tr><th>메뉴</th><th class="num">100명당</th><th class="num">보통 날과 차이</th><th>얼마나 찾나</th><th class="num">1인분 칼로리(어림값)</th></tr></thead>
        <tbody>{trs}</tbody>
      </table>
    </div>
    <p class="note">칼로리는 점심 기록에 없어서 {KCAL_NOTE}이에요. 한빛식당 레시피 · 양과 다를 수 있으니,
    정확한 값은 영양사님 식단표의 영양 정보로 바꿔 주세요(확인 필요).</p>
  </section>"""


def section_thanks(bc: dict, fc: dict) -> str:
    beliefs = [c for c in bc["cards"] if c["no"] != 0]
    right = [c for c in beliefs if c["badge"] == "맞음"]
    right_names = " · ".join(f"믿음 {c['no']}" for c in right)
    return f"""
  <section id="thanks">
    <article class="card thanks">
      <h2>영양사님, 고생 많으셨어요</h2>
      <p>정 영양사님(가상), 30년 동안 매일 아침 몇 분이 오실지 가늠하며 밥을 지어 주셔서 고맙습니다.
      데이터로 확인해 보니 믿음 다섯 가지 중 {len(right)}가지({esc(right_names)})는 기록으로도 그대로 맞았어요.
      영양사님 감이 바탕이 되어 예보관도 시험 {fc['test_days']}일 동안 하루 평균 {fc['ai_res']['mae']:.1f}인분 차이로 맞힐 수 있었어요.</p>
      <p>예보는 거드는 도구일 뿐, 준비량은 늘 영양사님이 정해 주세요. 오늘도 맛있는 점심 감사합니다.</p>
      <p class="sign">총무팀 최 대리(가상) 드림</p>
    </article>
  </section>"""


def section_method(df: pd.DataFrame, fc: dict) -> str:
    """맨 아래 '만든 방법' — 숫자는 계산된 값을 그대로 끼워 넣는다."""
    names = " · ".join(fc["scores"])
    return f"""
  <section id="method">
    <h2>만든 방법</h2>
    <ul class="method">
      <li>데이터: (가상) 한빛정밀(주) 본사 구내식당 '한빛식당'의 점심 기록(실습용 가상 자료) · 기록 기간 {esc(df['날짜'].min())} ~ {esc(df['날짜'].max())} · 정제 규칙 10개를 거친 뒤 {len(df)}줄</li>
      <li>예보관 두 명: {esc(names)} — {fc['test_from']}부터 {fc['test_days']}일 시험에서 차이가 더 작은 <b>{esc(fc['chosen'])}</b>를 골랐어요.</li>
      <li>예보관 설정은 모두 같은 결과를 보려고 고정했어요.</li>
      <li>메뉴 칼로리는 기록에 없어 참고용 어림값(가정)이에요.</li>
      <li><b>결정은 영양사님이 한다</b> — 이 페이지는 준비량을 정하실 때 참고하시라고 만든 것이에요.</li>
    </ul>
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
.nums > div {{ flex:1; min-width:0; }}
.nums .n {{ display:block; font-size:26px; font-weight:700; line-height:1.2; }}
.nums .l {{ display:block; font-size:14px; color:var(--sub); }}
.chart {{ position:relative; width:100%; }}
.sum {{ margin:10px 0 0; font-size:15px; }}
.grid.two {{ grid-template-columns:repeat(auto-fit, minmax(min(100%, 320px), 1fr)); }}
@media (min-width:860px) {{ .grid.two {{ grid-template-columns:1fr 2fr; }} }}
.vs {{ display:flex; gap:16px; margin-top:10px; }}
.vs > div {{ flex:1; min-width:0; }}
.vs .who {{ display:block; font-size:14px; color:var(--sub); }}
.vs .n {{ display:block; font-size:26px; font-weight:700; line-height:1.25; }}
.vs .l {{ display:block; font-size:14px; color:var(--sub); }}
.note {{ margin:8px 0 0; font-size:14px; color:var(--sub); }}
.marks {{ margin:12px 0 0; padding-left:18px; font-size:14px; }}
.marks li {{ margin-bottom:4px; }}
.week {{ display:grid; grid-template-columns:1fr; gap:12px; }}
@media (min-width:900px) {{ .week {{ grid-template-columns:repeat(5, minmax(0, 1fr)); }} }}
.day {{ display:flex; flex-direction:column; }}
.day.hi {{ border:2px solid var(--accent); }}
.day.lo {{ border:2px solid var(--grey); }}
.day-top {{ display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; gap:6px; }}
.date {{ font-weight:700; font-size:16px; }}
.big {{ font-size:40px; font-weight:700; line-height:1.15; margin:10px 0 2px; }}
.prep {{ font-size:18px; font-weight:500; margin:0; }}
.small {{ font-size:14px; color:var(--sub); margin:2px 0 10px; }}
.chips {{ display:flex; flex-wrap:wrap; gap:6px; margin-bottom:10px; }}
.chip {{ font-size:14px; padding:1px 10px; border:1px solid var(--line); border-radius:999px; background:var(--bg); }}
.cmt {{ font-size:14px; margin:auto 0 0; color:var(--ink); }}
.table-wrap {{ width:100%; overflow-x:auto; background:#fff; border:1px solid var(--line); border-radius:12px; }}
.menu-table {{ width:100%; border-collapse:collapse; font-size:15px; }}
.menu-table th, .menu-table td {{ padding:8px 10px; border-bottom:1px solid var(--line); text-align:left; }}
.menu-table th {{ font-size:14px; color:var(--sub); font-weight:500; }}
.menu-table .num {{ text-align:right; white-space:nowrap; }}
.menu-table tr:last-child td {{ border-bottom:none; }}
@media (max-width:560px) {{
  .table-wrap {{ background:transparent; border:none; }}
  .menu-table thead {{ display:none; }}
  .menu-table, .menu-table tbody, .menu-table tr, .menu-table td {{ display:block; width:100%; }}
  .menu-table tr {{ background:#fff; border:1px solid var(--line); border-radius:12px; padding:10px 14px; margin-bottom:10px; }}
  .menu-table td {{ display:flex; justify-content:space-between; align-items:center; gap:12px; padding:4px 0; border:none; font-size:15px; }}
  .menu-table td.menu-name {{ font-size:17px; font-weight:700; padding-bottom:6px; }}
  .menu-table td[data-label]::before {{ content:attr(data-label); color:var(--sub); font-size:14px; }}
  .menu-table .num {{ text-align:right; }}
}}
.method {{ margin:0; padding-left:20px; font-size:15px; color:var(--sub); }}
.method li {{ margin-bottom:6px; }}
.thanks {{ border-left:4px solid var(--accent); }}
.thanks h2 {{ margin-bottom:8px; }}
.thanks p {{ margin:0 0 8px; }}
.thanks .sign {{ text-align:right; color:var(--sub); font-size:15px; margin:0; }}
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

(function () {
  const F = DATA.forecast, el = document.getElementById('testChart');
  if (!F || !el) return;
  const markIdx = F.marks.map(m => m.idx);
  const radius = F.labels.map((_, i) => markIdx.includes(i) ? 7 : 3);
  new Chart(el, {
    type: 'line',
    data: { labels: F.labels, datasets: [
      { label: '실제', data: F.actual, borderColor: '#1d2228', backgroundColor: '#1d2228', pointRadius: radius, borderWidth: 2, tension: 0 },
      { label: '우리 예보관(' + F.chosen + ')', data: F.ai, borderColor: C.accent, backgroundColor: C.accent, pointRadius: 2, borderWidth: 2, tension: 0 },
      { label: '영양사님 공식', data: F.formula, borderColor: C.warn, backgroundColor: C.warn, pointRadius: 2, borderWidth: 2, borderDash: [5, 4], tension: 0 }
    ]},
    options: {
      responsive: true, maintainAspectRatio: false, animation: false,
      interaction: { mode: 'index', intersect: false },
      plugins: { legend: { position: 'bottom', labels: { boxWidth: 14 } },
                 tooltip: { callbacks: { afterTitle: (items) => {
                   const m = F.marks.find(x => x.idx === items[0].dataIndex); return m ? m.note : ''; } } } },
      scales: { y: { title: { display: true, text: '명 · 인분' }, grid: { color: '#eceef1' } },
                x: { grid: { display: false }, ticks: { maxRotation: 0, autoSkip: true } } }
    }
  });
})();
"""


def build_page(df: pd.DataFrame) -> str:
    period = f"{df['날짜'].min()} ~ {df['날짜'].max()}"
    bc = belief_check(df)
    fc, ctx = forecast_test(df)
    nw = next_week(df, ctx)
    data = dict(colors=dict(accent=ACCENT, warn=WARN, grey=GREY), beliefs=bc, forecast=fc, next_week=nw)
    data_json = json.dumps(data, ensure_ascii=False, sort_keys=True).replace("</", "<\\/")

    sections = [
        header(period),
        section_next_week(nw),
        section_scorecard(fc),
        section_beliefs(bc, period),
        section_menu(menu_overview(bc)),
        section_thanks(bc, fc),
        section_method(df, fc),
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

    fc, ctx = forecast_test(df)
    nw = next_week(df, ctx)
    print(f"[다음 주 예보] 우리 예보관 = {nw['chosen']}")
    for i, d in enumerate(nw["days"]):
        flag = " ← 가장 많은 날" if i == nw["hi"] else " ← 가장 적은 날" if i == nw["lo"] else ""
        print(f"  {d['date']}({d['weekday']}) 예보 {d['pred']}명 · 준비 {d['prep']}인분 · 공식 {d['formula']}인분{flag}")
        print(f"    {d['comment']}")
    print(f"[예보 성적표] 배우는 {fc['train_days']}일 · 시험 {fc['test_days']}일({fc['test_from']} ~ {fc['test_to']})")
    for k, v in fc["scores"].items():
        print(f"  {k}: 하루 평균 {v:.1f}인분 차이")
    print(f"  우리 예보관 = {fc['chosen']}")
    for m in fc["marks"]:
        print(f"  {m['date']} 실제 {m['actual']} · AI 예보 {m['ai']}(준비 {m['ai_prep']}) · 공식 {m['formula']}")
    for who, r in [("AI", fc["ai_res"]), ("공식", fc["fm_res"])]:
        print(f"  {who}: 평균 차이 {r['mae']:.1f} · 남은 {r['left']}인분({r['left_won']:,}원) · "
              f"모자란 {r['short']}인분 · 모자란 날 {r['short_days']}일")

    bc = belief_check(df)
    print(f"[감 검증] 기준 날(행사 없음 · 월급날 아님): {bc['base_days']}일")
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
