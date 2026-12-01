"""2일차: 뉴스 점수 파일 검사 — workbench/day2/prompts/news_score_v1.md 의 [척도] · [규칙] 2 · 5 · [출력]을 코드로 확인.

원본(data/checkpoints/d2_news.csv)은 읽기만 한다. 점수 파일은 고치지 않고 위반 행만 알려 준다.
검사
  1. 줄 수가 EXPECTED_LINES(100)와 같은가
  2. news_sent_0_10 이 0–10 정수인가 (true/false · 3.0 같은 실수는 위반)
  3. label 이 점수 대역과 맞는가 — 0–2 severe, 3–4 high, 5 watch, 6–10 low
  4. evidence 가 같은 news_id 원문의 headline · body_short 안에 글자 그대로 있는가
실행: uv run python scripts/validate_scores.py  (저장소 맨 위 폴더에서)
      uv run python scripts/validate_scores.py 경로/다른파일.jsonl   # 다른 점수 파일 검사
종료 코드: 위반 없음 0, 위반 있음 1
"""
from pathlib import Path
import csv
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data/checkpoints/d2_news.csv"
SCORED = ROOT / "workbench/day2/outputs/news_scored.jsonl"
EXPECTED_LINES = 100


def band(score: int) -> str:
    if score <= 2:
        return "severe"
    if score <= 4:
        return "high"
    if score == 5:
        return "watch"
    return "low"


def load_news() -> dict[str, dict]:
    # utf-8-sig: 원본 CSV 맨 앞에 BOM이 있어 첫 열 이름이 깨지지 않게
    with open(SRC, encoding="utf-8-sig", newline="") as f:
        return {r["news_id"]: r for r in csv.DictReader(f)}


def check(path: Path) -> list[tuple[int, str, str]]:
    """위반 목록: (줄 번호, news_id, 이유)."""
    news = load_news()
    lines = [l for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]
    problems: list[tuple[int, str, str]] = []
    if len(lines) != EXPECTED_LINES:
        problems.append((0, "-", f"줄 수 {len(lines)}개 (기대 {EXPECTED_LINES}개)"))

    for no, line in enumerate(lines, 1):
        try:
            row = json.loads(line)
        except json.JSONDecodeError as e:
            problems.append((no, "-", f"JSON 아님 ({e.msg})"))
            continue
        nid = str(row.get("news_id", "-"))

        score = row.get("news_sent_0_10")
        score_ok = isinstance(score, int) and not isinstance(score, bool) and 0 <= score <= 10
        if not score_ok:
            problems.append((no, nid, f"점수가 0–10 정수가 아님 ({score!r})"))
        elif row.get("label") != band(score):
            problems.append((no, nid, f"label {row.get('label')!r} ≠ 점수 {score}의 대역 {band(score)!r}"))

        src = news.get(nid)
        evidence = row.get("evidence")
        if src is None:
            problems.append((no, nid, "원문에 없는 news_id"))
        elif not isinstance(evidence, str) or not evidence.strip():
            problems.append((no, nid, "evidence 비어 있음"))
        elif evidence not in src["headline"] and evidence not in src["body_short"]:
            problems.append((no, nid, f"evidence가 원문에 그대로 없음 ({evidence!r})"))
    return problems


def main() -> int:
    for stream in (sys.stdout, sys.stderr):  # Windows 터미널에서도 한글이 깨지지 않게
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else SCORED
    problems = check(path)
    print(f"검사 파일: {path}")
    if not problems:
        print(f"위반 없음 — {EXPECTED_LINES}줄 · 점수 · label 대역 · evidence 원문 일치 모두 통과")
        return 0
    print(f"위반 {len(problems)}건")
    print("| 줄 | news_id | 이유 |")
    print("|---|---|---|")
    for no, nid, why in problems:
        print(f"| {no or '-'} | {nid} | {why} |")
    return 1


if __name__ == "__main__":
    sys.exit(main())
