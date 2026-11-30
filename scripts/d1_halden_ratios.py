"""1일차 A-2: Halden(가상) 연차보고서의 위험 신호 비율 계산.

입력값은 data/day1/reports/halden_fictional_annual_report.md 의 표·본문 숫자를 손으로 옮긴 것이다.
위치는 각 줄 주석에 적었다. 단위는 £'000(천 파운드).
실행: uv run python scripts/d1_halden_ratios.py
"""

# [H7] 재무상태표 (p. 19) — (2026, 2025)
current_assets = (40_500, 39_000)
inventories = (19_450, 19_860)
cash = (1_140, 2_860)
current_liabilities = (28_920, 16_450)
bank_borrowings = (8_370, 9_000)  # 2026 유동, 2025 비유동
total_equity = (21_110, 22_880)
share_capital = (2_000, 2_000)
goodwill_intangibles = (3_960, 4_120)

# [H6] 손익계산서 (p. 18)
revenue = (86_420, 92_950)
gross_profit = (17_630, 21_380)
operating_result = (-920, 3_500)

# [H2] KPI (p. 4) — £m을 £'000으로
ebitda = (1_100, 5_500)

# [H3] (p. 5), [H8] 주석 15·16 (p. 30–31)
op_cash_flow = 1_900
wc_initiatives = 4_400
facility_limit_new = 11_000
drawn = 8_400
min_ebitda_covenant = 2_500
leverage_covenant_max = 3.0
scf_used = 7_600
scf_limit_new = 3_000


def pct(a, b):
    return a / b * 100


rows = [
    ("매출 증감률 %", "(86,420 − 92,950) / 92,950", pct(revenue[0] - revenue[1], revenue[1])),
    ("매출총이익률 % (2026)", "17,630 / 86,420", pct(gross_profit[0], revenue[0])),
    ("매출총이익률 % (2025)", "21,380 / 92,950", pct(gross_profit[1], revenue[1])),
    ("유동비율 배 (2026)", "40,500 / 28,920", current_assets[0] / current_liabilities[0]),
    ("유동비율 배 (2025)", "39,000 / 16,450", current_assets[1] / current_liabilities[1]),
    ("당좌비율 배 (2026)", "(40,500 − 19,450) / 28,920",
     (current_assets[0] - inventories[0]) / current_liabilities[0]),
    ("당좌비율 배 (2025)", "(39,000 − 19,860) / 16,450",
     (current_assets[1] - inventories[1]) / current_liabilities[1]),
    ("현금 증감률 %", "(1,140 − 2,860) / 2,860", pct(cash[0] - cash[1], cash[1])),
    ("운전자본 조치 뺀 영업현금흐름 £'000", "1,900 − 4,400", op_cash_flow - wc_initiatives),
    ("순차입금(리스 제외) £'000", "8,370 − 1,140", bank_borrowings[0] - cash[0]),
    ("순차입금/EBITDA 배 (2026)", "7,230 / 1,100", (bank_borrowings[0] - cash[0]) / ebitda[0]),
    ("레버리지 약정 한도 배", "주석 15", leverage_covenant_max),
    ("FY2026 EBITDA ÷ 최소 EBITDA 약정", "1,100 / 2,500", ebitda[0] / min_ebitda_covenant),
    ("RCF 남은 한도 £'000", "11,000 − 8,400", facility_limit_new - drawn),
    ("SCF 사용액 − 새 한도 £'000", "7,600 − 3,000", scf_used - scf_limit_new),
    ("자본총계 ÷ 자본금 배 (2026)", "21,110 / 2,000", total_equity[0] / share_capital[0]),
    ("유형자본(자본 − 영업권·무형) £'000", "21,110 − 3,960", total_equity[0] - goodwill_intangibles[0]),
]

print(f"{'항목':<34}{'계산식':<30}{'값':>10}")
for name, formula, value in rows:
    print(f"{name:<34}{formula:<30}{value:>10,.2f}")
