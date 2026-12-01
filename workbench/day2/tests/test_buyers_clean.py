"""2일차: d2_buyers_clean.csv 검증 — scripts/clean_buyers.py 결과를 확인한다.

실행: uv run pytest workbench/day2/tests -q  (저장소 맨 위 폴더에서)
"""
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[3]
CLEAN = ROOT / "workbench/day2/outputs/d2_buyers_clean.csv"


@pytest.fixture(scope="module")
def df():
    assert CLEAN.exists(), "먼저 uv run python scripts/clean_buyers.py 를 실행하세요"
    return pd.read_csv(CLEAN)


def test_row_count(df):
    assert len(df) == 150


def test_buyer_id_unique(df):
    assert df["buyer_id"].notna().all()
    assert df["buyer_id"].is_unique
    assert df.columns[0] == "buyer_id"


def test_currency_four_kinds(df):
    assert set(df["ccy_clean"]) == {"USD", "EUR", "JPY", "CNY"}
    assert df["ccy_clean"].notna().all()


@pytest.mark.parametrize("col", ["amt_num", "ar_balance_usd"])
def test_amount_non_negative(df, col):
    assert df[col].notna().all(), f"{col}에 빈칸이 있습니다"
    assert (df[col] >= 0).all(), f"{col}에 음수가 있습니다: {df.loc[df[col] < 0, 'buyer_id'].tolist()}"


def test_b072_unit_flag(df):
    assert df.loc[df["unit_flag"] == 1, "buyer_id"].tolist() == ["B072"]
    b072 = df.loc[df["buyer_id"] == "B072"].iloc[0]
    assert b072["amt_num"] == pytest.approx(8320.0)  # 8,320,000 ÷ 1,000 = 버킷 합 8,320
