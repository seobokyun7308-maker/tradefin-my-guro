"""1일차: 바이어 원본(d1_buyers_raw.xlsx) 품질 진단 — 읽기 전용.

원본은 수정하지 않고, 정제(고치기)도 하지 않는다. 진단 숫자만 출력한다.
보고서: workbench/day1/outputs/d1_quality_report.md
실행: uv run python scripts/d1_quality_check.py
"""

import re
import sys

import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")

SRC = "data/day1/d1_buyers_raw.xlsx"
DICT = "data/data_dictionary.xlsx"

df = pd.read_excel(SRC, sheet_name="buyers", dtype=object)
df.index = df.index + 2  # 엑셀 행 번호(1행 = 머리글)

print(f"# 크기: {df.shape[0]}행 x {df.shape[1]}열")

# 1) 열별 유형 · 결측
print("\n## 열별 파이썬 값 유형 · 결측")
for c in df.columns:
    s = df[c]
    types = s.dropna().map(lambda v: type(v).__name__).value_counts().to_dict()
    blank = s.map(lambda v: isinstance(v, str) and v.strip() == "").sum()
    dash = s.map(lambda v: isinstance(v, str) and v.strip() == "-").sum()
    print(f"{c}: 결측={s.isna().sum()} 빈문자={blank} '-'={dash} 유형={types} 고유값={s.nunique()}")

# 2) 중복
print("\n## 중복")
print("완전 중복 행(모든 열 같음):", df.duplicated(keep=False).sum(), "행")
print(df[df.duplicated(keep=False)][["buyer_id", "buyer_name"]])
print("buyer_id 중복:", df.buyer_id.duplicated(keep=False).sum(), "행")
print(df[df.buyer_id.duplicated(keep=False)][["buyer_id", "buyer_name"]])
rest = df.drop(columns="buyer_name")
print("buyer_name 빼고 같은 행:", rest.duplicated(keep=False).sum(), "행")

# 3) 숫자처럼 보이는 글자 (숫자 열에 문자열로 들어간 값)
print("\n## 숫자 열의 문자열 값")
num_cols = ["ar_balance", "max_dpd_days", "overdue_amount", "pay_score", "oecd_crc",
            "revenue_usd_fy2025", "current_ratio_fy2025", "debt_to_equity_fy2025",
            "dso_fy2025", "op_margin_fy2025"]
for c in num_cols:
    s = df[c]
    st = s[s.map(lambda v: isinstance(v, str))]
    if len(st):
        print(c, len(st), [(i, df.at[i, "buyer_id"], v) for i, v in st.items()])

# 4) 날짜 형식
print("\n## since_date 형식")
pats = {
    "YYYY-MM-DD": r"^\d{4}-\d{2}-\d{2}$",
    "YYYY.M.D": r"^\d{4}\.\d{1,2}\.\d{1,2}$",
    "DD/MM/YYYY(또는 MM/DD)": r"^\d{2}/\d{2}/\d{4}$",
    "Mon D YYYY": r"^[A-Z][a-z]{2} \d{1,2} \d{4}$",
}
s = df.since_date.astype(str)
hit = pd.Series(False, index=s.index)
for k, p in pats.items():
    m = s.str.match(p)
    hit |= m
    print(k, m.sum(), list(s[m].head(3)))
print("기타:", s[~hit].to_dict())
sl = s[s.str.match(pats["DD/MM/YYYY(또는 MM/DD)"])].str.split("/", expand=True).astype(int)
print("슬래시형: 앞자리>12", (sl[0] > 12).sum(), "뒷자리>12", (sl[1] > 12).sum(),
      "둘 다 ≤12(모호)", ((sl[0] <= 12) & (sl[1] <= 12)).sum())

# 5) 글자 열 표기
print("\n## 앞뒤 공백")
for c in df.columns:
    st = df[c][df[c].map(lambda v: isinstance(v, str))]
    ws = st[st != st.str.strip()]
    if len(ws):
        print(c, len(ws), list(ws.head(5)))
print("\n## country ↔ country_code")
print(df.groupby("country_code").country.unique().to_dict())
print("\n## ar_currency", df.ar_currency.value_counts().to_dict())

# 6) 결제조건: 사전 매핑표 대조 (TRIM · UPPER 후)
m = pd.read_excel(DICT, sheet_name="payment_terms_map", header=2)
keys = set(m["raw_upper"].astype(str).str.strip())
up = df.payment_terms_raw.astype(str).str.strip().str.upper()
print("\n## payment_terms_raw: 고유 표기", df.payment_terms_raw.nunique(),
      "/ TRIM·UPPER 후", up.nunique())
miss = up[~up.isin(keys)]
print("매핑표에 없는 표기:", miss.value_counts().to_dict())
print("매핑된 표준코드 분포:", up.map(dict(zip(m.raw_upper, m.payment_method))).value_counts(dropna=False).to_dict())

# 7) 값 범위 · 정합성
print("\n## 범위")
for c in ["pay_score", "current_ratio_fy2025", "debt_to_equity_fy2025", "dso_fy2025",
          "op_margin_fy2025", "revenue_usd_fy2025"]:
    n = pd.to_numeric(df[c], errors="coerce")
    print(c, "min", n.min(), "max", n.max())
de = pd.to_numeric(df.debt_to_equity_fy2025, errors="coerce")
print("부채비율 음수(자본잠식):", df[de < 0][["buyer_id", "debt_to_equity_fy2025"]].values.tolist())
ps = pd.to_numeric(df.pay_score, errors="coerce")
print("pay_score < 50:", df[ps < 50][["buyer_id", "pay_score", "max_dpd_days"]].values.tolist())
nr = df.fin_summary_text.str.contains("not received")
print("재무 미수령 문구", nr.sum(), "/ 매출 결측", df.revenue_usd_fy2025.isna().sum(),
      "/ 둘 다", (nr & df.revenue_usd_fy2025.isna()).sum())
print("industry 결측 행:", df[df.industry.isna()][["buyer_id", "segment"]].values.tolist())
print("ar_balance 결측 행:", df[df.ar_balance.isna()][["buyer_id", "overdue_amount"]].values.tolist())
print("segment x buyer_type:\n", pd.crosstab(df.segment, df.buyer_type))
print("pay_score 결측 by segment:", df.pay_score.isna().groupby(df.segment).sum().to_dict())
