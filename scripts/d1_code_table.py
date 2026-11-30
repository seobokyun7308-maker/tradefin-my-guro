"""1일차: payment_terms_raw 표기 → 표준 결제조건 코드 7종 매핑표 만들기.

원본(data/day1/d1_buyers_raw.xlsx)은 읽기만 한다. 원본 데이터는 바꾸지 않고 매핑표만 만든다.
결과: workbench/day1/outputs/d1_code_table.csv (utf-8-sig, 엑셀에서 한글 깨짐 방지)
실행: uv run python scripts/d1_code_table.py

규칙은 위에서부터 차례로 맞춰 보고, 처음 맞은 규칙을 쓴다(순서가 중요하다).
판단이 애매한 표기는 코드를 추측하지 않고 '검토 필요'로 둔다.
참고: data/data_dictionary.xlsx codes 시트(payment_method 비고) · payment_terms_map 시트.
"""

import re
import sys

import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")

SRC = "data/day1/d1_buyers_raw.xlsx"
OUT = "workbench/day1/outputs/d1_code_table.csv"
REVIEW = "검토 필요"

# (정규식, 표준 코드, 판단 근거, 확신) — 정규식은 TRIM · UPPER 한 표기에 맞춘다
RULES = [
    # 혼합 조건: 선수 10% + O/A 90일 — 7종 중 맞는 코드가 없다(TT_SPLIT_30_70은 30/70 고정)
    (r"10% T/T ADVANCE \+ 90% O/A", REVIEW,
     "'10% T/T advance' + '90% O/A' 혼합 — 7종 중 10/90 분할 코드 없음(TT_SPLIT_30_70과 비율 다름)", "낮음"),
    # 신용장
    (r"^신용장 일람불$", "LC_SIGHT", "'신용장'(=L/C) + '일람불'(=at sight)", "높음"),
    (r"\bL/?C\b.*\bSIGHT\b", "LC_SIGHT", "'L/C'(LC) + 'at sight'", "높음"),
    (r"\bUSANCE\b.*\bL/C\b", "LC_USANCE", "'Usance' + 'L/C' + 기간(90 days)", "높음"),
    (r"^L/C \d+ DAYS$", "LC_USANCE", "'L/C' + 기간(N days) — 일람불(sight) 아닌 기한부", "높음"),
    # 추심
    (r"^D/?P\b", "DP", "'D/P'(DP) = Documents against Payment", "높음"),
    (r"^D/?A ?\d|^DOCUMENTS AGAINST ACCEPTANCE", "DA",
     "'D/A'(DA) 또는 'Documents against acceptance'", "높음"),
    # 송금
    (r"^T/T 30[/:]70$", "TT_SPLIT_30_70", "'T/T' + '30/70'(30:70) 분할 표기", "높음"),
    (r"^30% T/T ADVANCE, 70% WITHIN 30 DAYS", "TT_SPLIT_30_70",
     "'30% T/T advance' + '70% within 30 days after B/L'", "높음"),
    (r"T/T IN ADVANCE|T/T BEFORE SHIPMENT", "TT_ADV",
     "'in advance' 또는 'before shipment'(선적 전 송금)", "높음"),
    (r"^O/?A ?\d|\d+ DAYS O/A$", "OA", "'O/A'(OA) = Open Account", "높음"),
    (r"OPEN ACCOUNT|OPEN ACCT", "OA", "'Open account'('open acct') 표기", "높음"),
    (r"^NET \d+", "OA",
     "'Net N'(송장 후 N일 내 지급) = 사후송금 — 사전 codes OA 비고 '공공 Net30 포함'", "높음"),
    (r"^T/T \d+ DAYS AFTER B/L$", "OA", "'T/T' + 'N days after B/L'(선적 후 송금) = 사후송금", "높음"),
    (r"^T/T \d+ ?DAYS$", "OA",
     "'T/T' + 'N days' — 사전 codes OA 비고 'T/T 60days처럼 T/T + 일수 표기는 O/A'", "높음"),
    # 송금 시점 없음
    (r"^TT$", REVIEW,
     "'TT'만 있고 송금 시점(선적 전/후) 표시 없음 — 과정 매핑표는 TT_ADV로 두지만 원문만으로 판단 불가", "낮음"),
]


def classify(raw: str):
    key = raw.strip().upper()
    for pat, code, why, conf in RULES:
        if re.search(pat, key):
            return code, why, conf
    raise ValueError(f"어느 규칙에도 맞지 않는 표기: {raw!r} — 규칙을 추가하세요")


df = pd.read_excel(SRC, sheet_name="buyers", dtype=object)
raws = sorted(df["payment_terms_raw"].dropna().unique(), key=lambda s: (s.strip().upper(), s))

rows = []
for raw in raws:
    code, why, conf = classify(raw)
    rows.append({"원래 표기": raw, "표준 코드": code, "판단 근거": why, "확신": conf})
table = pd.DataFrame(rows)

table.to_csv(OUT, index=False, encoding="utf-8-sig")

# 확인용 출력
counts = df["payment_terms_raw"].map(dict(zip(table["원래 표기"], table["표준 코드"]))).value_counts()
print(f"원래 표기 {len(table)}가지 → {OUT}")
print("표기 수:", table["표준 코드"].value_counts().to_dict())
print("행 수(153행 기준):", counts.to_dict())
print(table[table["표준 코드"] == REVIEW].to_string(index=False))
