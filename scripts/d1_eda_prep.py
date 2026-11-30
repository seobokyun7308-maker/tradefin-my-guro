"""1일차 EDA: 진단 결과를 반영한 분석용 표를 메모리에서 만든다.

원본(data/day1/d1_buyers_raw.xlsx)은 읽기만 하고, 파일로 저장하지 않는다.
결제조건 표준 코드는 workbench/day1/outputs/d1_code_table.csv(사람 검토본)를 그대로 쓴다.
근거: workbench/day1/outputs/d1_quality_report.md
사용: from scripts.d1_eda_prep import load_analysis_table  (노트북 · 저장소 맨 위 폴더 기준)
확인: uv run python scripts/d1_eda_prep.py

정리 규칙(EDA에 필요한 열만):
  R1 buyer_id 중복 3행(B047 · B094 · B114)은 첫 행만 남긴다 → 150곳 (보고서 2-1)
  R2 max_dpd_days: '90일' · '381 days'처럼 단위 글자만 붙은 값은 숫자만 남긴다.
     '-' · '확인중'처럼 숫자가 없는 값은 0으로 바꾸지 않고 결측(NaN)으로 둔다 (보고서 2-2)
  R3 payment_code: payment_terms_raw 원래 표기 그대로 코드표에 대조한다(공백 · 대소문자 포함).
     코드표에 없는 표기가 있으면 멈춘다. '검토 필요'는 그대로 둔다(추측 금지)
  R4 country_std: country 오타 · 약칭 · 한글 표기 대신 country_code별 가장 많은 표기로 통일 (보고서 1-3)
  R5 is_delinquent: max_dpd_days > 0 이면 True, 0이면 False, 결측이면 NaN(연체 여부 '확인 필요')
"""

import re
import sys

import numpy as np
import pandas as pd

SRC = "data/day1/d1_buyers_raw.xlsx"
CODE_TABLE = "workbench/day1/outputs/d1_code_table.csv"


def parse_dpd(v):
    """R2: 연체일 숫자화. 숫자가 없는 글자는 NaN(0 아님)."""
    if pd.isna(v):
        return np.nan
    if isinstance(v, (int, float)):
        return float(v)
    m = re.fullmatch(r"\s*(\d+)\s*(일|days?)?\s*", str(v), flags=re.I)
    return float(m.group(1)) if m else np.nan


def load_analysis_table() -> pd.DataFrame:
    raw = pd.read_excel(SRC, sheet_name="buyers", dtype=object)

    # R1 중복 제거
    df = raw.drop_duplicates(subset="buyer_id", keep="first").reset_index(drop=True)

    # R2 연체일
    df["max_dpd_raw"] = df["max_dpd_days"]
    df["max_dpd_days"] = df["max_dpd_raw"].map(parse_dpd)

    # R3 결제방식 표준 코드
    ct = pd.read_csv(CODE_TABLE, encoding="utf-8-sig", dtype=str, keep_default_na=False)
    code_map = dict(zip(ct["원래 표기"], ct["표준 코드"]))
    df["payment_code"] = df["payment_terms_raw"].map(code_map)
    missing = df.loc[df["payment_code"].isna(), "payment_terms_raw"].unique()
    if len(missing):
        raise ValueError(f"코드표에 없는 결제조건 표기: {list(missing)}")

    # R4 국가 표준명
    std_name = df.groupby("country_code")["country"].agg(lambda s: s.value_counts().index[0])
    df["country_std"] = df["country_code"].map(std_name)

    # R5 연체 바이어
    df["is_delinquent"] = np.where(df["max_dpd_days"].isna(), np.nan, df["max_dpd_days"] > 0)

    return df


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    d = load_analysis_table()
    print(f"분석용 표: {d.shape[0]}행 (원본 153행 − 중복 3행)")
    print("max_dpd 결측(확인 필요):", d.loc[d.max_dpd_days.isna(), ["buyer_id", "max_dpd_raw"]].values.tolist())
    print("연체 바이어:", int((d.is_delinquent == 1).sum()), "/ 판정 가능", int(d.is_delinquent.notna().sum()))
    print("결제방식:", d.payment_code.value_counts().to_dict())
