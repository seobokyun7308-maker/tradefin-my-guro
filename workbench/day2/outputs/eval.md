# 2일차 뉴스 점수 평가 — news_score_v1 vs 정답 20건

- 채점 결과: `workbench/day2/outputs/news_scored.jsonl` (프롬프트 `workbench/day2/prompts/news_score_v1.md`, 100건)
- 정답: `data/checkpoints/d2_news_answer.csv` (20건)
- 계산 코드: `scripts/eval_scores.py` — 이 파일은 그 스크립트가 만든다
- 비교 건수: 20건 (정답 20건 모두 점수 파일에 있음)

## 지표

| 지표 | 값 | 계산 |
|---|---|---|
| MAE | **0.40** | Σ\|내 점수 − 정답\| / n = 8 / 20 |
| ±2 이내 비율 | **100%** | 20 / 20 |
| 라벨 일치율 | **95%** | 19 / 20 |

차이 방향: 정답보다 높게(위험을 낮게) 본 건 2건 · 낮게(위험을 높게) 본 건 6건 · 같은 건 12건.

## 차이가 가장 큰 2건

가장 큰 차이는 1점이고 8건이 같은 차이다. 동률 안에서는 ① 라벨이 어긋난 건 ② 정답보다 위험을 낮게 본 건 ③ 확신도가 낮은 건 순으로 골랐다.

### N01339 · B032 — 내 점수 4(high) / 정답 5(watch) / 차이 -1

- 원문 headline: "Nilora Water & Wastewater Authority warns margins will narrow on higher input costs"
- 원문 body_short: "Management expects operating margin to fall by about 19 points this year."
- 정답 메모: 약한 부정·경계(실적 둔화 전망·원가 상승·소규모 소송·투자·가동 연기) → 앵커 5
- 이유: '영업이익률 19%p 하락 전망'은 척도의 '실적 둔화 전망·원가 상승'(5)에 해당하는데, 하락 폭이 크다고 한 단계 더 내렸다 — 규칙에 없는 '크기 가중'을 내가 덧붙인 것.

### N01371 · B066 — 내 점수 4(high) / 정답 3(high) / 차이 +1

- 원문 headline: "Marano Home & Lab Stores FZE to cut 6% of workforce in restructuring"
- 원문 body_short: "The layoffs follow two quarters of losses."
- 정답 메모: 뚜렷한 부정(감원·대금 지연·신용등급 하향·주요 고객 이탈) → 앵커 3–4 · 위험 표현: layoffs
- 이유: '감원'은 척도에 3–4로 적혀 있는데 6%라는 규모를 보고 약하게 봤다 — 정답은 '두 분기 연속 적자'와 함께 감원 자체를 뚜렷한 부정(3)으로 본다.

## 20건 전체 비교

| news_id | buyer | 내 점수 | 정답 | 차이 | 내 label | 정답 label | 일치 | confidence |
|---|---|---|---|---|---|---|---|---|
| N01383 | B034 | 7 | 7 | +0 | low | low | O | 0.85 |
| N01381 | B141 | 9 | 9 | +0 | low | low | O | 0.9 |
| N01374 | B085 | 2 | 2 | +0 | severe | severe | O | 0.75 |
| N01371 | B066 | 4 | 3 | +1 | high | high | O | 0.55 |
| N01361 | B002 | 7 | 8 | -1 | low | low | O | 0.9 |
| N01360 | B086 | 8 | 9 | -1 | low | low | O | 0.6 |
| N01357 | B018 | 7 | 7 | +0 | low | low | O | 0.6 |
| N01356 | B065 | 7 | 8 | -1 | low | low | O | 0.8 |
| N01354 | B048 | 0 | 0 | +0 | severe | severe | O | 0.9 |
| N01351 | B134 | 8 | 9 | -1 | low | low | O | 0.65 |
| N01347 | B077 | 10 | 10 | +0 | low | low | O | 0.8 |
| N01343 | B113 | 5 | 5 | +0 | watch | watch | O | 0.6 |
| N01339 | B032 | 4 | 5 | -1 | high | watch | **X** | 0.55 |
| N01334 | B053 | 5 | 5 | +0 | watch | watch | O | 0.7 |
| N01327 | B053 | 7 | 7 | +0 | low | low | O | 0.55 |
| N01321 | B140 | 7 | 8 | -1 | low | low | O | 0.9 |
| N01311 | B013 | 0 | 0 | +0 | severe | severe | O | 0.9 |
| N01312 | B081 | 7 | 7 | +0 | low | low | O | 0.55 |
| N01314 | B088 | 4 | 3 | +1 | high | high | O | 0.6 |
| N01295 | B128 | 7 | 7 | +0 | low | low | O | 0.6 |
