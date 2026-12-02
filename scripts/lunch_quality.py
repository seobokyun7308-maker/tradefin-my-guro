"""3일차 실습 C — 한빛식당(가상) 점심 기록 진단.

원본 labs/day3/lab-c/hanbit_lunch_log.csv 를 읽기만 하고(고치지 않음),
엉망인 곳을 종류별로 세어 workbench/day3/outputs/lunch_quality.md 에 쓴다.
실행: uv run python scripts/lunch_quality.py
"""

from __future__ import annotations

import re
from datetime import date
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "labs/day3/lab-c/hanbit_lunch_log.csv"
OUT = ROOT / "workbench/day3/outputs/lunch_quality.md"

WEEKDAY_KO = ["월", "화", "수", "목", "금", "토", "일"]
WEEKDAY_ALIAS = {
    "월": 0, "화": 1, "수": 2, "목": 3, "금": 4,
    "월요일": 0, "화요일": 1, "수요일": 2, "목요일": 3, "금요일": 4,
    "Mon": 0, "Tue": 1, "Wed": 2, "Thu": 3, "Fri": 4,
}
WEATHER_OK = {"맑음", "흐림", "비", "눈"}
MENU_VARIANTS = {"돈까스", "카레라이스", "제육", "치킨마요덮밥", "김치 찌개"}
EVENT_VARIANTS = {"외부손님", "전사교육"}


def parse_date(s: str) -> date | None:
    """진단용 임시 해석(원본은 바꾸지 않는다)."""
    s = s.strip()
    m = re.fullmatch(r"(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})", s)
    if m:
        return date(int(m[1]), int(m[2]), int(m[3]))
    m = re.fullmatch(r"(\d{1,2})월\s*(\d{1,2})일", s)
    if m:
        mon, day = int(m[1]), int(m[2])
        year = 2025 if mon >= 10 else 2026
        return date(year, mon, day)
    return None


def to_int(s: str) -> int | None:
    s = s.strip()
    return int(s) if re.fullmatch(r"-?\d+", s) else None


def examples(df: pd.DataFrame, mask: pd.Series, cols: list[str], n: int = 2) -> str:
    rows = df[mask].head(n)
    out = []
    for _, r in rows.iterrows():
        out.append("`" + ",".join(r[c] for c in cols) + "`")
    return " · ".join(out) if out else "-"


def main() -> None:
    df = pd.read_csv(SRC, encoding="utf-8-sig", dtype=str, keep_default_na=False)
    n_rows = len(df)
    cols = list(df.columns)

    parsed = df["날짜"].map(parse_date)
    unparsed = parsed.isna().sum()
    d_min, d_max = min(d for d in parsed if d), max(d for d in parsed if d)

    holiday = df["비고"].str.strip() == "휴무"
    not_hol = ~holiday

    # 1) 날짜 형식 섞임
    iso = df["날짜"].str.fullmatch(r"\d{4}-\d{2}-\d{2}")
    m_date = ~iso

    # 2) 요일 표기 섞임 (한 글자 월–금이 아닌 표기) · 실제 요일과 다른 줄
    m_wd_fmt = ~df["요일"].isin(["월", "화", "수", "목", "금"])
    real_wd = parsed.map(lambda d: d.weekday() if d else None)
    written_wd = df["요일"].map(lambda s: WEEKDAY_ALIAS.get(s.strip()))
    m_wd_wrong = pd.Series(
        [w is not None and r is not None and w != r for w, r in zip(written_wd, real_wd)],
        index=df.index,
    )

    # 3) 같은 날짜가 두 줄
    m_dup = parsed.duplicated(keep=False) & parsed.notna()
    dup_dates = sorted({d for d, f in zip(parsed, m_dup) if f})
    exact_dup_dates = []
    recount_dates = []
    for d in dup_dates:
        g = df[parsed == d]
        if g["비고"].str.contains("재집계").any():
            recount_dates.append(d)
        elif g.drop(columns=["날짜", "요일"]).duplicated(keep=False).all():
            exact_dup_dates.append(d)

    # 4) 휴무 줄
    m_hol = holiday

    # 5) 식수 빈칸
    m_meal_blank = (df["식수"].str.strip() == "") & not_hol

    # 6) 불가능해 보이는 식수
    meal = df["식수"].map(to_int)
    plan = df["출근예정"].map(to_int)
    m_impossible = pd.Series(
        [
            (not h) and m is not None and p not in (None, 0) and (m > p or m < 0.2 * p)
            for h, m, p in zip(holiday, meal, plan)
        ],
        index=df.index,
    )
    m_over = pd.Series(
        [(not h) and m is not None and p not in (None, 0) and m > p for h, m, p in zip(holiday, meal, plan)],
        index=df.index,
    )
    m_under = m_impossible & ~m_over

    # 7) 날씨 표기 섞임
    m_weather = not_hol & ~df["날씨"].isin(WEATHER_OK)
    m_weather_blank = not_hol & (df["날씨"].str.strip() == "")

    # 8) 최고기온 단위와 빈칸
    m_temp_unit = df["최고기온"].str.contains("℃|°C", regex=True)
    m_temp_blank = not_hol & (df["최고기온"].str.strip() == "")

    # 9) 메뉴 · 행사 이름 섞임
    m_menu = df["메인메뉴"].isin(MENU_VARIANTS)
    m_event = df["행사"].isin(EVENT_VARIANTS)

    # 10) 출근예정 빈칸
    m_plan_blank = not_hol & (df["출근예정"].str.strip() == "")

    issues = [
        ("날짜 형식 섞임(YYYY-MM-DD 아님)", m_date, ["날짜"]),
        ("요일 표기 섞임(월–금 한 글자 아님)", m_wd_fmt, ["날짜", "요일"]),
        ("  └ 적힌 요일이 실제 날짜 요일과 다름", m_wd_wrong, ["날짜", "요일"]),
        ("같은 날짜가 두 줄", m_dup, ["날짜", "식수", "비고"]),
        ("휴무 줄", m_hol, ["날짜", "출근예정", "식수", "비고"]),
        ("식수 빈칸(휴무 제외)", m_meal_blank, ["날짜", "식수", "비고"]),
        ("불가능해 보이는 식수(출근예정 초과 또는 20% 미만)", m_impossible, ["날짜", "출근예정", "식수", "비고"]),
        ("날씨 표기 섞임(맑음·흐림·비·눈 아님, 빈칸 포함, 휴무 제외)", m_weather, ["날짜", "날씨"]),
        ("  └ 그중 날씨 빈칸", m_weather_blank, ["날짜", "날씨"]),
        ("최고기온 단위 붙음(℃ · °C)", m_temp_unit, ["날짜", "최고기온"]),
        ("최고기온 빈칸(휴무 제외)", m_temp_blank, ["날짜", "최고기온"]),
        ("메뉴 이름 섞임", m_menu, ["날짜", "메인메뉴"]),
        ("행사 이름 섞임", m_event, ["날짜", "행사"]),
        ("출근예정 빈칸(휴무 제외)", m_plan_blank, ["날짜", "출근예정", "식수"]),
    ]

    lines: list[str] = []
    lines.append("# 한빛식당(가상) 점심 기록 진단")
    lines.append("")
    lines.append(f"- 원본: `labs/day3/lab-c/hanbit_lunch_log.csv` (읽기만 함, 고치지 않음)")
    lines.append("- 코드: `scripts/lunch_quality.py` — 아래 숫자는 모두 이 코드가 센 값")
    lines.append("")
    lines.append("## 1. 기본")
    lines.append("")
    lines.append("| 항목 | 값 |")
    lines.append("|---|---|")
    lines.append(f"| 줄 수(머리줄 제외) | {n_rows} |")
    lines.append(f"| 열 수 | {len(cols)} |")
    lines.append(f"| 열 이름 | {' · '.join(cols)} |")
    lines.append(f"| 날짜 범위(임시 해석) | {d_min} ~ {d_max} |")
    lines.append(f"| 해석 못 한 날짜 | {unparsed} |")
    lines.append("")
    lines.append("## 2. 엉망인 곳(종류별)")
    lines.append("")
    lines.append("예시는 원본 글자 그대로(해당 열만 쉼표로 이어 붙임).")
    lines.append("")
    lines.append("| 종류 | 줄 수 | 예시 2개 |")
    lines.append("|---|---:|---|")
    for name, mask, ex_cols in issues:
        lines.append(f"| {name} | {int(mask.sum())} | {examples(df, mask, ex_cols)} |")
    lines.append("")
    lines.append(
        f"- 같은 날짜 두 줄: {len(dup_dates)}개 날짜 — "
        f"`재집계` 줄이 있는 날 {len(recount_dates)}개({', '.join(map(str, recount_dates))}), "
        f"완전히 같은 줄 {len(exact_dup_dates)}개({', '.join(map(str, exact_dup_dates))})"
    )
    lines.append(
        f"- 불가능해 보이는 식수: 출근예정 초과 {int(m_over.sum())}줄 · 출근예정의 20% 미만 {int(m_under.sum())}줄"
    )
    wrong = df[m_wd_wrong]
    if len(wrong):
        detail = ", ".join(
            f"{r['날짜']}(적힌 {r['요일']} → 실제 {WEEKDAY_KO[parse_date(r['날짜']).weekday()]})"
            for _, r in wrong.iterrows()
        )
        lines.append(f"- 요일이 실제와 다른 줄: {detail}")
    lines.append("")

    lines.append("## 3. 비고 열")
    lines.append("")
    lines.append("| 비고 글 | 줄 수 |")
    lines.append("|---|---:|")
    memo_counts = df.loc[df["비고"].str.strip() != "", "비고"].value_counts()
    for text, cnt in memo_counts.items():
        lines.append(f"| {text} | {cnt} |")
    lines.append(f"| (빈칸) | {int((df['비고'].str.strip() == '').sum())} |")
    lines.append("")

    lines.append("## 4. 사람이 정해야 할 줄")
    lines.append("")
    lines.append("식수가 출근예정보다 많거나 출근예정의 20% 미만인 줄 — 지울지 고칠지 사람이 정한다.")
    lines.append("")
    lines.append("| 날짜 | 출근예정 | 식수 | 식수 ÷ 출근예정 | 비고 |")
    lines.append("|---|---:|---:|---:|---|")
    for i, r in df[m_impossible].iterrows():
        ratio = meal[i] / plan[i]
        lines.append(f"| {r['날짜']} | {r['출근예정']} | {r['식수']} | {ratio:.1%} | {r['비고'] or '(빈칸)'} |")
    lines.append("")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")

    # 콘솔 요약
    print(f"줄 수 {n_rows} · 날짜 범위 {d_min} ~ {d_max} · 해석 못 한 날짜 {unparsed}")
    for name, mask, _ in issues:
        print(f"{int(mask.sum()):>4}  {name}")
    print("비고:", dict(memo_counts))
    print("사람이 정할 줄:")
    for i, r in df[m_impossible].iterrows():
        print(f"  {r['날짜']} 출근예정 {r['출근예정']} 식수 {r['식수']} 비고 {r['비고'] or '(빈칸)'}")
    print(f"→ {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
