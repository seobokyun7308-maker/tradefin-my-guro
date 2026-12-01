# buyers 정제 전·후 비교 (dq_report)

- 입력: `data/checkpoints/d2_start.xlsx` 시트 buyers · `data/checkpoints/fx_krw_daily.csv` (읽기만 함)
- 규칙: `workbench/day2/rules/정제규칙.md` 1–7칸 · 코드: `scripts/clean_buyers.py`
- 출력: `workbench/day2/outputs/d2_buyers_clean.csv` — 150행 × 25열

## 1. 열 단위 전·후

| 항목 | 전 (원본) | 후 (정제) |
|---|---|---|
| 통화 표기 | 9종: USD 81, EUR 18, US$ 15, usd 14, JPY 8, CNY 5, euro 5, RMB 2, yen 2 | 4종: USD 110, EUR 23, JPY 10, CNY 7 |
| ar_balance 타입 | int 140, str 9, float 1 | amt_num: 실수 150 |
| ar_current 타입 | int 148, str 2 | 실수로 변환 (pct_current에 사용) |
| ar_1_30 타입 | int 148, str 2 | 실수로 변환 |
| oecd_crc | int 93, str 57 ("-" 57건) | country_risk 정수, crc_unclassified=1 57건 |

## 2. 플래그

| 플래그 | 1인 행 수 | 해당 바이어 |
|---|---|---|
| fin_missing | 47 | B003, B005, B006, B016, B023, B026, B027, B030, B031, B032, B033, B035, B036, B042, B044, B047, B055, B058, B060, B062 … |
| neg_equity | 2 | B013, B048 |
| crc_unclassified | 57 | B001, B007, B008, B010, B014, B018, B019, B024, B025, B028, B034, B038, B046, B050, B051, B053, B054, B055, B056, B062 … |
| unit_flag | 1 | B072 |

## 3. 단위 의심 처리 (USD 환산 뒤 잔액 > 한도 × 10 → ÷1,000)

| buyer_id | 통화 | 원통화 잔액 전 | USD 잔액 전 | USD 잔액 후 |
|---|---|---|---|---|
| B072 | EUR | 8,320,000 | 9,665,368 | 9,665.37 |

## 4. 재무 비율 결측 채우기 (대체 전 중위수)

| 열 | 계산식 | 대체 전 빈칸 | 중위수 | 대체 후 빈칸 |
|---|---|---|---|---|
| current_ratio | 유동자산 ÷ 유동부채 | 39 | 1.4218 | 0 |
| debt_to_equity | 총부채 ÷ 자기자본 (자기자본 ≤ 0이면 빈칸) | 36 | 1.4579 | 2 |
| dso_buyer | 매출채권 ÷ 매출 × 365 | 39 | 66.4395 | 0 |
| op_margin | 영업이익 ÷ 매출 | 37 | 0.0654 | 0 |

## 5. 환율 (기준일 2026-08-31)

| 통화 | 1단위 → USD | fx_chg_30d | fx_chg_30d_lag30 |
|---|---|---|---|
| USD | 1.000000 | -0.0477 | -0.0658 |
| EUR | 1.161703 | -0.0396 | -0.0600 |
| CNY | 0.148818 | -0.0433 | -0.0606 |
| JPY | 0.006260 | -0.0512 | -0.0556 |

lag30 = (2026-08-01 이전 마지막 관측 2026-07-31) ÷ (2026-07-02 이전 마지막 관측 2026-07-02) − 1

## 6. 결과 열에 남은 빈칸

| 열 | 빈칸 | 이유 |
|---|---|---|
| pct_current | 51 | 잔액(amt_num)이 0 → 분모 0 |
| pct_ar_31p | 51 | 잔액이 0 → 분모 0 |
| pct_91plus | 51 | 잔액이 0 → 분모 0 |
| avg_days_late | 11 | 12개월 인보이스 0건 |
| late_ratio | 11 | 12개월 인보이스 0건 → 분모 0 |
| dpd_trend | 55 | 최근·직전 3개월 DPD 중 하나라도 빈칸 |
| dispute_ratio | 11 | 12개월 인보이스 0건 → 분모 0 |
| debt_to_equity | 2 | 자본잠식(neg_equity=1) — 규칙상 채우지 않음 |

## 7. 규칙 문서에 없던 정의 (확인 필요)

| 열 | 이번에 쓴 계산식 |
|---|---|
| amt_num | 정제한 ar_balance (원통화, 단위 의심 ÷1,000 반영) |
| pct_current | ar_current ÷ amt_num |
| pct_ar_31p | (ar_31_60 + ar_61_90 + ar_91p) ÷ amt_num |
| pct_91plus | ar_91p ÷ amt_num |
| avg_days_late | avg_days_late_12m 그대로 |
| late_ratio | late_invoices_12m ÷ invoices_12m |
| dpd_trend | avg_dpd_last3m − avg_dpd_prev3m (+면 악화) |
| dispute_ratio | dispute_cnt_12m ÷ invoices_12m |

분모가 0이면 0으로 채우지 않고 빈칸으로 두었습니다. 어떻게 처리할지는 정해 주셔야 합니다.

## 8. 남은 확인 사항

- B141 `'47.0k'` → amt_num 47,000. 버킷 합은 47,030이라 pct 합계가 1이 되지 않습니다.
- avg_days_late · dpd_trend의 빈칸은 결측 규칙(3칸) 대상이 아니라서 그대로 두었습니다.
