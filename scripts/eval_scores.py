"""2일차: 뉴스 점수 평가 — news_scored.jsonl 을 정답 20건(d2_news_answer.csv)과 비교.

원본(data/checkpoints/)은 읽기만 한다.
지표 (정답이 있는 n건만)
  MAE        = Σ|내 점수 − 정답 점수| / n
  ±2 이내    = (|내 점수 − 정답 점수| ≤ 2 인 건수) / n
  라벨 일치율 = (내 label == label_true 인 건수) / n
출력: workbench/day2/outputs/eval.md
실행: uv run python scripts/eval_scores.py  (저장소 맨 위 폴더에서)
"""
from pathlib import Path
import csv
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
ANSWER = ROOT / "data/checkpoints/d2_news_answer.csv"
NEWS = ROOT / "data/checkpoints/d2_news.csv"
SCORED = ROOT / "workbench/day2/outputs/news_scored.jsonl"
PROMPT = "workbench/day2/prompts/news_score_v1.md"
OUT_MD = ROOT / "workbench/day2/outputs/eval.md"
TOP_N = 2

# 차이가 큰 행의 이유 — 계산이 아니라 사람(이번에는 AI 채점자)이 원문을 다시 읽고 쓴 판단이다. 없으면 '확인 필요'.
REASONS = {
    "N01339": "'영업이익률 19%p 하락 전망'은 척도의 '실적 둔화 전망·원가 상승'(5)에 해당하는데, 하락 폭이 크다고 한 단계 더 내렸다 — 규칙에 없는 '크기 가중'을 내가 덧붙인 것.",
    "N01371": "'감원'은 척도에 3–4로 적혀 있는데 6%라는 규모를 보고 약하게 봤다 — 정답은 '두 분기 연속 적자'와 함께 감원 자체를 뚜렷한 부정(3)으로 본다.",
}


def read_csv(path: Path) -> list[dict]:
    with open(path, encoding="utf-8-sig", newline="") as f:  # 원본 CSV 맨 앞 BOM
        return list(csv.DictReader(f))


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    answers = read_csv(ANSWER)
    news = {r["news_id"]: r for r in read_csv(NEWS)}
    mine = {}
    for line in SCORED.read_text(encoding="utf-8").splitlines():
        if line.strip():
            o = json.loads(line)
            mine[o["news_id"]] = o

    rows, missing = [], []
    for a in answers:
        nid = a["news_id"]
        if nid not in mine:
            missing.append(nid)
            continue
        m = mine[nid]
        t = int(a["news_sent_0_10_true"])
        rows.append({
            "news_id": nid, "buyer_id": m["buyer_id"], "mine": m["news_sent_0_10"], "true": t,
            "diff": m["news_sent_0_10"] - t, "label": m["label"], "label_true": a["label_true"],
            "confidence": m["confidence"], "evidence": m["evidence"], "note": a["note_ko"],
        })

    n = len(rows)
    abs_sum = sum(abs(r["diff"]) for r in rows)
    within2 = sum(1 for r in rows if abs(r["diff"]) <= 2)
    label_ok = sum(1 for r in rows if r["label"] == r["label_true"])
    mae = abs_sum / n

    # 차이 큰 순 — 동률이면 ① 라벨 불일치 먼저 ② 위험을 낮게 본 쪽(내 점수 > 정답) 먼저 ③ 확신도 낮은 순
    ranked = sorted(rows, key=lambda r: (-abs(r["diff"]), r["label"] == r["label_true"], -r["diff"], r["confidence"]))
    top = ranked[:TOP_N]
    top_abs = abs(top[0]["diff"]) if top else 0
    tied = sum(1 for r in rows if abs(r["diff"]) == top_abs)

    md = []
    md.append("# 2일차 뉴스 점수 평가 — news_score_v1 vs 정답 20건\n")
    md.append(f"- 채점 결과: `workbench/day2/outputs/news_scored.jsonl` (프롬프트 `{PROMPT}`, 100건)")
    md.append("- 정답: `data/checkpoints/d2_news_answer.csv` (20건)")
    md.append("- 계산 코드: `scripts/eval_scores.py` — 이 파일은 그 스크립트가 만든다")
    md.append(f"- 비교 건수: {n}건" + (f" (점수 파일에 없는 정답 {len(missing)}건: {', '.join(missing)})" if missing else " (정답 20건 모두 점수 파일에 있음)"))
    md.append("")
    md.append("## 지표\n")
    md.append("| 지표 | 값 | 계산 |")
    md.append("|---|---|---|")
    md.append(f"| MAE | **{mae:.2f}** | Σ\\|내 점수 − 정답\\| / n = {abs_sum} / {n} |")
    md.append(f"| ±2 이내 비율 | **{within2 / n:.0%}** | {within2} / {n} |")
    md.append(f"| 라벨 일치율 | **{label_ok / n:.0%}** | {label_ok} / {n} |")
    md.append("")
    over = sum(1 for r in rows if r["diff"] > 0)
    under = sum(1 for r in rows if r["diff"] < 0)
    md.append(f"차이 방향: 정답보다 높게(위험을 낮게) 본 건 {over}건 · 낮게(위험을 높게) 본 건 {under}건 · 같은 건 {n - over - under}건.\n")

    md.append(f"## 차이가 가장 큰 {TOP_N}건\n")
    md.append(f"가장 큰 차이는 {top_abs}점이고 {tied}건이 같은 차이다. 동률 안에서는 ① 라벨이 어긋난 건 ② 정답보다 위험을 낮게 본 건 "
              "③ 확신도가 낮은 건 순으로 골랐다.\n")
    for r in top:
        src = news[r["news_id"]]
        md.append(f"### {r['news_id']} · {r['buyer_id']} — 내 점수 {r['mine']}({r['label']}) / 정답 {r['true']}({r['label_true']}) / 차이 {r['diff']:+d}\n")
        md.append(f"- 원문 headline: \"{src['headline']}\"")
        md.append(f"- 원문 body_short: \"{src['body_short']}\"")
        md.append(f"- 정답 메모: {r['note']}")
        md.append(f"- 이유: {REASONS.get(r['news_id'], '확인 필요')}")
        md.append("")

    md.append("## 20건 전체 비교\n")
    md.append("| news_id | buyer | 내 점수 | 정답 | 차이 | 내 label | 정답 label | 일치 | confidence |")
    md.append("|---|---|---|---|---|---|---|---|---|")
    for r in rows:
        ok = "O" if r["label"] == r["label_true"] else "**X**"
        md.append(f"| {r['news_id']} | {r['buyer_id']} | {r['mine']} | {r['true']} | {r['diff']:+d} | {r['label']} | {r['label_true']} | {ok} | {r['confidence']} |")
    md.append("")

    OUT_MD.write_text("\n".join(md), encoding="utf-8")
    print(f"MAE {mae:.2f} ({abs_sum}/{n}) · ±2 이내 {within2}/{n} · 라벨 일치 {label_ok}/{n}")
    print("차이 큰 순:", ", ".join(f"{r['news_id']}({r['diff']:+d})" for r in ranked[:tied]))
    print(f"썼음: {OUT_MD.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
