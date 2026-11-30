# Halden Industrial Supplies Ltd. — 대금 지급 위험 신호 점검 (1일차 A-2)

| 항목 | 내용 |
|---|---|
| 대상 문서 | `data/day1/reports/halden_fictional_annual_report.md` (가상 기업 · 교육용, FY2026 = 2025-07-01 ~ 2026-06-30) |
| 관점 | 수출기업 신용관리 분석가. 이 바이어에게 60일 외상(O/A)으로 수출하는 경우 |
| 작성일 | 2026-11-30 |
| 계산 코드 | `scripts/d1_halden_ratios.py` (`uv run python scripts/d1_halden_ratios.py`) |
| 결정 | 이 문서는 점검 초안입니다. 외상 계속 여부는 사람이 결정합니다. |

금액 단위: 재무표 £'000(천 파운드), 본문 £m(백만 파운드). 인용은 원문 그대로 옮겼고, 위치는 보고서 안의 `[H번호]`와 쪽 번호입니다.

---

## 1. 체크리스트 8개 유형 점검 결과

| # | 유형 | 결과 | 심각도 |
|---|---|---|---|
| 1 | 계속기업 불확실성 | 감사인과 이사회가 모두 "material uncertainty"를 명시 | 상 |
| 2 | 유동성 부족 | 현금 60% 감소, 당좌비율 0.73배, 최소 여유 한도 £0.9m | 상 |
| 3 | 차입 약정 위반 | 2026-03-31 레버리지 약정 위반, 면제 조건부 | 상 |
| 4 | 차입 만기 | RCF 2027-03-31 만기, 갱신 조건 미합의 | 상 |
| 5 | 매출 감소·영업손실 | 매출 7.0% 감소, 영업손실 £0.9m | 중 |
| 6 | 자본잠식 | 명시되지 않음 (자본총계 £21.1m로 자본금 £2.0m를 크게 웃돎) | — |
| 7 | 결제조건 변경 | 아시아 공급사 지급조건 60→90일, L/C→O/A 전환 | 상 |
| 8 | 구조조정 | 명시되지 않음 (비용 조치 언급만 있음) | — |

---

## 2. 위험 신호 표

| 신호 | 원문 인용 | 위치 | 심각도 |
|---|---|---|---|
| ① 계속기업 불확실성 — 감사보고서 강조 | "indicate that a material uncertainty exists that may cast significant doubt on the Company's ability to continue as a going concern." | [H5] Independent Auditor's Report, p. 14 | 상 |
| ① 계속기업 불확실성 — 이사회 주석 | "These conditions indicate the existence of a material uncertainty which may cast significant doubt on the Company's ability to continue as a going concern." | [H8] 주석 2, p. 21 | 상 |
| ② 유동성 부족 — 최소 여유 한도 | "In the base case the Company operates within its facilities, with minimum headroom of £0.9 million in November 2026." | [H8] 주석 2, p. 21 | 상 |
| ② 유동성 부족 — 공급망금융 한도 축소 | "Following its annual review, the bank reduced the programme limit from £10.0 million to £3.0 million with effect from 1 August 2026." | [H8] 주석 16, p. 31 | 상 |
| ② 유동성 부족 — 현금 감소 | 재무상태표 Cash and cash equivalents: 2026 "1,140", 2025 "2,860" | [H7] p. 19 | 상 |
| ② 유동성 부족 — 영업현금흐름의 질 | "Net cash generated from operating activities was £1.9 million (2025: £4.6 million), of which working capital initiatives contributed £4.4 million." | [H3] p. 5 | 중 |
| ③ 차입 약정 위반 | "At the 31 March 2026 quarterly test date the Company did not meet its leverage covenant." | [H3] p. 5 | 상 |
| ③ 차입 약정 — 면제 조건 | "(i) the facility limit was reduced from £15.0 million to £11.0 million; (ii) the margin increased from 2.25% to 3.75% over SONIA; (iii) until the facility is refinanced, the leverage covenant is replaced by a minimum EBITDA covenant of £2.5 million for the twelve months to 31 December 2026" | [H8] 주석 15, p. 30 | 상 |
| ③ 차입 약정 — 추가 위반 가능성 | "In a reasonably possible downside scenario, in which revenue is 5% below the base case, the Company would not meet the minimum EBITDA covenant at 31 December 2026 and would require a further waiver from the bank." | [H8] 주석 2, p. 21 | 상 |
| ④ 차입 만기 | "The facility expires on 31 March 2027. Discussions on a renewal have commenced, but no terms had been agreed at the date of approval of these financial statements." | [H8] 주석 15, p. 30 | 상 |
| ④ 차입 만기 — 유동부채 재분류 | "Accordingly, the amount drawn of £8.4 million is presented within current liabilities (2025: £9.0 million, within non-current liabilities)." | [H8] 주석 15, p. 30 | 상 |
| ⑤ 매출 감소 | "Revenue was £86.4 million (2025: £93.0 million), a decrease of 7.0%" | [H1] p. 3 | 중 |
| ⑤ 영업손실 | "we reported an operating loss of £0.9 million (2025: operating profit of £3.5 million)." | [H1] p. 3 | 중 |
| ⑦ 결제조건 변경 — 공급사 지급 연장 | "extending standard payment terms from 60 to 90 days from the bill of lading date and replacing documentary letters of credit with open account terms for suppliers representing approximately 35% of our purchases." | [H3] p. 5 | 상 |
| ⑦ 결제조건 변경 — 연장의 전제가 흔들림 | "Certain suppliers agreed to extended payment terms on the basis that early payment would be available under the programme." | [H8] 주석 16, p. 31 | 상 |
| ⑦ 결제조건 변경 — 매입채무 회전일 증가 | "Creditor days increased to 88 (2025: 62)." | [H3] p. 5 | 중 |
| (기타) 매출채권 연체 증가 | "Trade receivables more than 60 days past due were £2.6 million (2025: £0.9 million)." | [H8] 주석 13, p. 28 | 중 |
| (기타) 고객 집중 | "Our largest customer accounted for 31% of revenue (2025: 24%) and our three largest customers for 52% (2025: 44%)." | [H4] p. 7 | 중 |

### 찾지 못한 유형

| 유형 | 결과 | 비고 |
|---|---|---|
| ⑥ 자본잠식 | 명시되지 않음 | 자본총계 21,110 ÷ 자본금 2,000 = 10.55배. 영업권·무형자산을 빼도 17,150으로 양수 |
| ⑧ 구조조정 | 명시되지 않음 | 구조조정·인원 감축·사업 매각을 적은 문장은 없습니다. "We have taken decisive action on costs and working capital" ([H1] p. 3)이라는 비용 조치 언급만 있습니다 |

---

## 3. 계산 근거

`scripts/d1_halden_ratios.py` 실행 결과입니다. 단위는 £'000이고, 비율은 배 또는 %입니다.

| 항목 | 계산식 | 값 | 출처 |
|---|---|---:|---|
| 매출 증감률 | (86,420 − 92,950) / 92,950 | −7.03% | [H6] |
| 매출총이익률 2026 / 2025 | 17,630 / 86,420 · 21,380 / 92,950 | 20.40% / 23.00% | [H6] |
| 유동비율 2026 / 2025 | 40,500 / 28,920 · 39,000 / 16,450 | 1.40배 / 2.37배 | [H7] |
| 당좌비율 2026 / 2025 | (40,500 − 19,450) / 28,920 · (39,000 − 19,860) / 16,450 | 0.73배 / 1.16배 | [H7] |
| 현금 증감률 | (1,140 − 2,860) / 2,860 | −60.14% | [H7] |
| 운전자본 조치를 뺀 영업현금흐름 | 1,900 − 4,400 | −2,500 | [H3] |
| 순차입금(리스 제외) | 8,370 − 1,140 | 7,230 | [H7] (KPI £7.2m과 일치) |
| 순차입금 / EBITDA | 7,230 / 1,100 | 6.57배 (약정 한도 3.0배) | [H2], [H7], 주석 15 |
| FY2026 EBITDA ÷ 최소 EBITDA 약정 | 1,100 / 2,500 | 0.44배 | [H2], 주석 15 |
| RCF 남은 한도 | 11,000 − 8,400 | 2,600 | 주석 15 |
| 공급망금융 사용액 − 새 한도 | 7,600 − 3,000 | 4,600 | 주석 16 |

참고로 최소 EBITDA 약정은 "twelve months to 31 December 2026" 기준이고, FY2026 EBITDA는 2026-06-30까지의 12개월 값입니다. 기간이 달라서 0.44배는 방향을 보는 참고값입니다. 2026-12-31 실제 충족 여부는 확인 필요입니다.

공급망금융 차이 4,600은 2026-08-01 이후 한도를 넘는 금액입니다. 사용액 7,600은 2026-06-30 시점 값이라, 한도 축소 뒤 실제 잔액과 상환 방식은 확인 필요입니다.

---

## 4. 안심 요소 표

| 요소 | 원문 인용 | 위치 | 한계 |
|---|---|---|---|
| 모회사 증자 £4.0m | "On 5 September 2026, Altmoor Holdings Ltd, the Company's parent company, subscribed £4.0 million in cash for 4,000,000 new ordinary shares of £1 each. The proceeds were received on that date and will be used for working capital." | [H8] 주석 24, p. 34 | 이사회 전망에 이미 반영된 뒤에도 최소 여유 한도는 £0.9m입니다. 추가 지원 약속은 명시되지 않음 |
| 감사의견은 적정 | "Our opinion is not modified in respect of this matter." | [H5] p. 14 | 계속기업 불확실성 강조는 그대로 남아 있습니다 |
| 은행의 약정 위반 면제 | "On 12 May 2026 the bank agreed to waive the covenant breach for the March and June 2026 test dates" | [H3] p. 5 | 한도 축소·금리 인상·배당 금지 조건이 붙었습니다 |
| 자본 양수 | 재무상태표 Net assets: 2026 "21,110" | [H7] p. 19 | 손실로 2025년 22,880에서 1,770 감소 |
| 매출채권 보험 91% | "At 30 June 2026, 91% of gross trade receivables (2025: 89%) were covered by trade credit insurance with Arcbridge Credit Insurance Ltd." | [H8] 주석 13, p. 28 | Halden이 자기 고객에게서 받을 돈을 지키는 보험입니다. 우리가 Halden에게서 받을 돈을 지켜 주지는 않습니다 |
| 대손 손실 작음 | "impairment losses recognised on trade receivables were £0.1 million (2025: £0.1 million)." | [H8] 주석 13, p. 28 | 60일 넘은 연체는 £0.9m에서 £2.6m로 늘었습니다 |
| 이사회의 갱신 기대 | "The directors nevertheless have a reasonable expectation that the facility will be renewed" | [H8] 주석 2, p. 21 | 경영진의 기대일 뿐, 은행 합의는 아직 없습니다 |

---

## 5. 60일 O/A 일정과 겹치는 날짜 (참고)

외상 기간을 선하증권(B/L) 날짜부터 60일로 가정했습니다. 실제 기산일은 계약서로 확인 필요입니다.

| 날짜 | 사건 | 60일 O/A와의 관계 |
|---|---|---|
| 2026-11 | 이사회 전망의 최소 여유 한도 £0.9m 시점 ([H8] 주석 2) | 지금(2026-11-30) 선적분의 만기는 2027-01-29 무렵 |
| 2026-12-31 | 최소 EBITDA £2.5m 약정 점검일 ([H8] 주석 15) | 2026-11-01 이후 선적분은 점검일 뒤에 만기가 옴 |
| 2027-03-31 | RCF 만기 ([H8] 주석 15) | 2027-01-31 이후 선적분은 RCF 만기 뒤에 만기가 옴 |

---

## 6. 세 줄 요약

1. 감사인과 이사회가 모두 **계속기업 불확실성**을 명시했고, 이 회사는 약정 위반 면제와 2027-03-31 만기인 은행 한도(갱신 미합의)에 기대어 운영됩니다.
2. 아시아 공급사에 **지급을 60→90일로 늘리고 L/C를 O/A로 바꿨는데**, 그 전제였던 공급망금융 한도가 £10.0m에서 £3.0m로 줄었습니다. 한빛정밀 같은 공급사의 대금 지연 위험이 직접 커지는 신호입니다.
3. 모회사 증자 £4.0m와 적정 감사의견은 안심 요소지만, 최소 여유 한도는 £0.9m에 그칩니다. 외상 한도·기간·보험·담보를 어떻게 할지는 담당자가 판단해야 합니다.
