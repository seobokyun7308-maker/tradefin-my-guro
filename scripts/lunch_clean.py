"""3일차 실습 C — 한빛식당(가상) 점심 기록 정제.

workbench/day3/outputs/lunch_rules.md 의 규칙 10개를 표의 순서 그대로 적용한다.
원본 labs/day3/lab-c/hanbit_lunch_log.csv 는 읽기만 한다.
'수기 집계' 줄: 수강생 결정 = 뺀다.
실행: uv run python scripts/lunch_clean.py
"""

from __future__ import annotations

import math
import re
from datetime import date
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "labs/day3/lab-c/hanbit_lunch_log.csv"
OUT_DIR = ROOT / "workbench/day3/outputs"
OUT_CSV = OUT_DIR / "lunch_clean.csv"
OUT_LOG = OUT_DIR / "lunch_clean_log.md"

HANDWRITTEN_DECISION = "뺀다"  # '수기 집계' 줄: 뺀다 / ×10 보정

WEEKDAY_KO = ["월", "화", "수", "목", "금", "토", "일"]
WEEKDAY_ALIAS = {
    "월": 0, "화": 1, "수": 2, "목": 3, "금": 4,
    "월요일": 0, "화요일": 1, "수요일": 2, "목요일": 3, "금요일": 4,
    "Mon": 0, "Tue": 1, "Wed": 2, "Thu": 3, "Fri": 4,
}
WEATHER_MAP = {
    "맑음": "맑음", "맑": "맑음", "sunny": "맑음",
    "흐림": "흐림", "구름많음": "흐림", "cloudy": "흐림",
    "비": "비", "rain": "비", "우천": "비", "소나기": "비", "흐리고 비": "비",
    "눈": "눈", "snow": "눈",
    "": "모름",
}
MENU_MAP = {"돈까스": "돈가스", "카레라이스": "카레", "제육": "제육볶음",
            "치킨마요덮밥": "치킨마요", "김치 찌개": "김치찌개"}
EVENT_MAP = {"외부손님": "외부 손님 방문", "전사교육": "전사 교육"}


def parse_date(s: str) -> date:
    s = s.strip()
    m = re.fullmatch(r"(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})", s)
    if m:
        return date(int(m[1]), int(m[2]), int(m[3]))
    m = re.fullmatch(r"(\d{1,2})월\s*(\d{1,2})일", s)
    if m:
        mon, day = int(m[1]), int(m[2])
        return date(2025 if mon >= 10 else 2026, mon, day)
    raise ValueError(f"날짜를 읽을 수 없음: {s!r}")


def round_half_up(x: float) -> int:
    return int(math.floor(x + 0.5))


def main() -> None:
    df = pd.read_csv(SRC, encoding="utf-8-sig", dtype=str, keep_default_na=False)
    cols = list(df.columns)
    n_start = len(df)
    log: list[tuple[int, str, str, int, int]] = []  # 순서, 규칙, 할 일, 고친(뺀) 줄, 남은 줄

    def record(step: int, rule: str, what: str, n: int) -> None:
        log.append((step, rule, what, n, len(df)))

    # 1. R1 날짜 → YYYY-MM-DD
    new_dates = df["날짜"].map(lambda s: parse_date(s).isoformat())
    n = int((new_dates != df["날짜"]).sum())
    df["날짜"] = new_dates
    record(1, "R1", "날짜를 YYYY-MM-DD로", n)

    # 2. R2 요일 다시 계산 (실제 요일과 달랐던 줄만 셈)
    real = df["날짜"].map(lambda s: date.fromisoformat(s).weekday())
    written = df["요일"].map(lambda s: WEEKDAY_ALIAS.get(s.strip()))
    n = int(sum(w is not None and w != r for w, r in zip(written, real)))
    df["요일"] = real.map(lambda i: WEEKDAY_KO[i])
    record(2, "R2", "요일을 날짜에서 다시 계산(실제와 달랐던 줄만 셈)", n)

    # 3. R3 휴무 줄 빼기
    mask = df["비고"].str.strip() == "휴무"
    n = int(mask.sum())
    df = df[~mask].copy()
    record(3, "R3", "비고 '휴무' 줄 빼기", n)

    # 4. R4 같은 날짜 두 줄 → '재집계' 줄, 없으면 나중 줄
    df["_pos"] = range(len(df))
    df["_recount"] = df["비고"].str.contains("재집계").astype(int)
    before = len(df)
    df = (df.sort_values(["날짜", "_recount", "_pos"])
            .drop_duplicates(subset="날짜", keep="last")
            .sort_values("_pos"))
    n = before - len(df)
    df = df.drop(columns=["_recount"])
    record(4, "R4", "같은 날짜 두 줄 → 재집계 줄(없으면 나중 줄)만 남기기", n)

    # 5. R5 식수 빈칸 빼기
    mask = df["식수"].str.strip() == ""
    n = int(mask.sum())
    df = df[~mask].copy()
    record(5, "R5", "식수 빈칸 줄 빼기", n)

    # 6. R10 출근예정 빈칸 → 같은 요일 바로 앞 4개(출근예정 있는 줄)의 median, 반올림
    df = df.sort_values("날짜").reset_index(drop=True)
    blank = df["출근예정"].str.strip() == ""
    filled = 0
    for i in df.index[blank]:
        prev = df[(df["날짜"] < df.at[i, "날짜"])
                  & (df["요일"] == df.at[i, "요일"])
                  & (df["출근예정"].str.strip() != "")]
        last4 = prev.tail(4)["출근예정"].astype(int)
        if len(last4) == 0:
            continue
        df.at[i, "출근예정"] = str(round_half_up(float(last4.median())))
        filled += 1
    record(6, "R10", "출근예정 빈칸 → 같은 요일 앞 4개 median(반올림)", filled)

    # 7. R6 불가능한 식수 빼기 · '수기 집계' 줄은 결정대로
    meal = df["식수"].astype(int)
    plan = df["출근예정"].astype(int)
    handwritten = df["비고"].str.strip() == "수기 집계"
    n_fix = 0
    if HANDWRITTEN_DECISION == "×10 보정":
        df.loc[handwritten, "식수"] = (meal[handwritten] * 10).astype(str)
        n_fix = int(handwritten.sum())
        meal = df["식수"].astype(int)
        impossible = ((meal > plan) | (meal < 0.2 * plan)) & ~handwritten
    else:  # 뺀다
        impossible = (meal > plan) | (meal < 0.2 * plan) | handwritten
    n = int(impossible.sum()) + n_fix
    df = df[~impossible].copy()
    record(7, "R6", f"식수 > 출근예정 또는 < 20% 줄 빼기('수기 집계' 줄: {HANDWRITTEN_DECISION})", n)

    # 8. R7 날씨 4가지로
    new = df["날씨"].map(lambda s: WEATHER_MAP.get(s.strip(), s))
    unknown = set(new) - {"맑음", "흐림", "비", "눈", "모름"}
    if unknown:
        raise ValueError(f"날씨 규칙에 없는 값: {unknown}")
    n = int((new != df["날씨"]).sum())
    df["날씨"] = new
    record(8, "R7", "날씨를 맑음·흐림·비·눈(빈칸 → 모름)으로", n)

    # 9. R8 최고기온 단위 · 공백 떼기
    new = df["최고기온"].str.replace("℃", "", regex=False).str.replace("°C", "", regex=False).str.replace(" ", "", regex=False)
    n = int((new != df["최고기온"]).sum())
    df["최고기온"] = new
    record(9, "R8", "최고기온 ℃·°C·공백 떼기", n)

    # 10. R9 메뉴 · 행사 이름 통일 (따로 세어 더함)
    n_menu = int(df["메인메뉴"].isin(MENU_MAP).sum())
    n_event = int(df["행사"].isin(EVENT_MAP).sum())
    df["메인메뉴"] = df["메인메뉴"].replace(MENU_MAP)
    df["행사"] = df["행사"].replace(EVENT_MAP)
    record(10, "R9", f"메뉴·행사 이름 통일(메뉴 {n_menu} + 행사 {n_event})", n_menu + n_event)

    # 마무리
    df["월급날"] = (df["월급날"].str.strip() == "Y").astype(int)
    df["출근예정"] = df["출근예정"].astype(int)
    df["식수"] = df["식수"].astype(int)
    df = df.sort_values("날짜")[cols].reset_index(drop=True)
    assert df["날짜"].is_unique

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT_CSV, index=False, encoding="utf-8-sig")

    lines = [
        "# 한빛식당(가상) 점심 기록 정제 기록",
        "",
        "- 코드: `scripts/lunch_clean.py` · 규칙: `workbench/day3/outputs/lunch_rules.md`",
        "- 세는 법: 그 규칙을 적용할 때 남아 있는 줄에서 센다",
        f"- '수기 집계' 줄: {HANDWRITTEN_DECISION}",
        "",
        "| 순서 | 규칙 | 할 일 | 고친(뺀) 줄 | 남은 줄 |",
        "|---:|---|---|---:|---:|",
    ]
    for step, rule, what, n, left in log:
        lines.append(f"| {step} | {rule} | {what} | {n} | {left} |")
    lines += ["", f"처음 {n_start}줄 → 남은 {len(df)}줄 · 기간 {df['날짜'].min()} ~ {df['날짜'].max()}", ""]
    OUT_LOG.write_text("\n".join(lines), encoding="utf-8")

    print(f"처음 {n_start}줄 → 남은 {len(df)}줄 ({df['날짜'].min()} ~ {df['날짜'].max()})")
    for step, rule, what, n, left in log:
        print(f"{step:>2} {rule:<4} {n:>4}  (남은 {left})  {what}")
    print(f"→ {OUT_CSV.relative_to(ROOT)}\n→ {OUT_LOG.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
