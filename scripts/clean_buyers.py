"""2일차: buyers 시트 정제 — workbench/day2/rules/정제규칙.md 1–7칸을 코드로 옮김.

원본(data/checkpoints/)은 읽기만 한다.
출력: workbench/day2/outputs/d2_buyers_clean.csv, workbench/day2/outputs/dq_report.md
실행: uv run python scripts/clean_buyers.py  (저장소 맨 위 폴더에서)
"""
from pathlib import Path
import re

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data/checkpoints/d2_start.xlsx"
FX_DAILY = ROOT / "data/checkpoints/fx_krw_daily.csv"
OUT_DIR = ROOT / "workbench/day2/outputs"
OUT_CSV = OUT_DIR / "d2_buyers_clean.csv"
OUT_MD = OUT_DIR / "dq_report.md"

REF_DATE = pd.Timestamp("2026-08-31")
LAG30 = REF_DATE - pd.Timedelta(days=30)  # 2026-08-01
LAG60 = REF_DATE - pd.Timedelta(days=60)  # 2026-07-02

# 1칸. 통화 매핑 (map_ccy 시트가 비어 있어 규칙 문서의 표를 쓴다)
CCY_MAP = {"USD": "USD", "US$": "USD", "EUR": "EUR", "EURO": "EUR",
           "JPY": "JPY", "YEN": "JPY", "CNY": "CNY", "RMB": "CNY"}
FX_KEY = {"USD": "USD", "EUR": "EUR", "CNY": "CNY", "JPY": "JPY100"}      # fx_at_ref.ccy
FX_COL = {"USD": "usd_krw", "EUR": "eur_krw", "CNY": "cny_krw", "JPY": "jpy100_krw"}  # fx_krw_daily
FX_UNIT = {"USD": 1, "EUR": 1, "CNY": 1, "JPY": 100}

OUT_COLS = ["buyer_id", "payment_method", "ccy_clean", "amt_num", "ar_balance_usd",
            "pct_current", "pct_ar_31p", "pct_91plus", "max_dpd", "avg_days_late",
            "late_ratio", "dpd_trend", "dispute_ratio", "current_ratio", "debt_to_equity",
            "dso_buyer", "op_margin", "fin_missing", "neg_equity", "country_risk",
            "crc_unclassified", "unit_flag", "fx_chg_30d", "fx_chg_30d_lag30", "late_30d"]


def parse_num(v):
    """2칸. 공백·콤마·통화 문자 제거, k → ×1,000. 실패하면 ValueError."""
    if isinstance(v, (int, float, np.integer, np.floating)):
        return float(v)
    s = str(v).strip().upper().replace(",", "")
    mult = 1.0
    if s.endswith("K"):
        mult, s = 1000.0, s[:-1]
    s = re.sub(r"[A-Z$\s]", "", s)
    return float(s) * mult


def safe_div(a, b):
    """분모가 0이거나 빈칸이면 빈칸(NaN)."""
    b = b.where(b != 0)
    return a / b


def type_mix(s):
    return ", ".join(f"{k} {v}" for k, v in s.map(lambda x: type(x).__name__).value_counts().items())


def main():
    raw = pd.read_excel(SRC, sheet_name="buyers")
    fx_ref = pd.read_excel(SRC, sheet_name="fx_at_ref")
    fx_daily = pd.read_csv(FX_DAILY, parse_dates=["date"]).set_index("date").sort_index()
    df = raw.copy()
    assert len(df) == 150 and df["buyer_id"].is_unique

    # 1칸. 통화
    df["ccy_clean"] = df["currency"].astype(str).str.strip().str.upper().map(CCY_MAP)
    assert df["ccy_clean"].notna().all(), "통화 매핑 실패 행이 있습니다"

    # 2칸. 숫자 변환
    for c in ["ar_balance", "ar_current", "ar_1_30"]:
        df[c] = df[c].map(parse_num)
    df["amt_num"] = df["ar_balance"]

    # 7칸. 기준일 환율 (fx_at_ref의 ref_date == 2026-08-31 행만)
    fx_now = fx_ref[pd.to_datetime(fx_ref["ref_date"]) == REF_DATE].set_index("ccy")
    usd_krw = fx_now.loc["USD", "krw_close"]
    rate_to_usd = {c: fx_now.loc[FX_KEY[c], "krw_close"] / FX_UNIT[c] / usd_krw for c in CCY_MAP.values()}
    df["fx_chg_30d"] = df["ccy_clean"].map(lambda c: fx_now.loc[FX_KEY[c], "chg_30d"])

    def at_or_before(d, col):  # 관측이 없으면 직전 관측일
        return fx_daily.loc[:d, col].dropna().iloc[-1]

    lag = {c: at_or_before(LAG30, FX_COL[c]) / at_or_before(LAG60, FX_COL[c]) - 1 for c in FX_COL}
    lag_dates = {d: fx_daily.loc[:d].index[-1].date() for d in (LAG30, LAG60)}
    df["fx_chg_30d_lag30"] = df["ccy_clean"].map(lag)
    df["ar_balance_usd"] = df["amt_num"] * df["ccy_clean"].map(rate_to_usd)

    # 4칸. 단위 의심 — USD 환산 뒤 한도 × 10 비교
    df["unit_flag"] = (df["ar_balance_usd"] > df["credit_limit_usd"] * 10).astype(int)
    unit_before = df.loc[df["unit_flag"] == 1, ["buyer_id", "ccy_clean", "amt_num", "ar_balance_usd"]].copy()
    df.loc[df["unit_flag"] == 1, ["amt_num", "ar_balance_usd"]] /= 1000

    # 잔액 구성비 · 행동 지표 (규칙 문서에 없던 정의 — 보고서에 적음)
    over31 = df["ar_31_60"] + df["ar_61_90"] + df["ar_91p"]
    df["pct_current"] = safe_div(df["ar_current"], df["amt_num"])
    df["pct_ar_31p"] = safe_div(over31, df["amt_num"])
    df["pct_91plus"] = safe_div(df["ar_91p"], df["amt_num"])
    df["avg_days_late"] = df["avg_days_late_12m"]
    df["late_ratio"] = safe_div(df["late_invoices_12m"], df["invoices_12m"])
    df["dpd_trend"] = df["avg_dpd_last3m"] - df["avg_dpd_prev3m"]
    df["dispute_ratio"] = safe_div(df["dispute_cnt_12m"], df["invoices_12m"])

    # 5칸. 자본잠식
    df["neg_equity"] = (df["equity"] <= 0).astype(int)

    # 3칸. 결측 — 비율 먼저 계산, 그 열의 대체 전 중위수로 채움
    fin = ["current_assets", "current_liabilities", "total_liabilities", "equity", "revenue"]
    df["fin_missing"] = df[fin].isna().any(axis=1).astype(int)
    df["current_ratio"] = safe_div(df["current_assets"], df["current_liabilities"])
    df["debt_to_equity"] = safe_div(df["total_liabilities"], df["equity"])
    df.loc[df["neg_equity"] == 1, "debt_to_equity"] = np.nan
    df["dso_buyer"] = safe_div(df["accounts_receivable"], df["revenue"]) * 365
    df["op_margin"] = safe_div(df["operating_income"], df["revenue"])

    ratio_cols = ["current_ratio", "debt_to_equity", "dso_buyer", "op_margin"]
    ratio_na_before = df[ratio_cols].isna().sum()
    medians = df[ratio_cols].median()
    for c in ratio_cols:
        fill_mask = df[c].isna()
        if c == "debt_to_equity":
            fill_mask &= df["neg_equity"] == 0
        df.loc[fill_mask, c] = medians[c]

    # 6칸. 국가위험
    unclassified = df["oecd_crc"].astype(str).str.strip() == "-"
    df["crc_unclassified"] = unclassified.astype(int)
    df["country_risk"] = pd.to_numeric(df["oecd_crc"].where(~unclassified, 0)).astype(int)

    out = df[OUT_COLS]
    assert len(out) == 150 and out.columns[0] == "buyer_id" and out.columns[-1] == "late_30d"
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT_CSV, index=False, encoding="utf-8-sig")

    write_report(raw, out, medians, ratio_na_before, unit_before, rate_to_usd, lag, lag_dates)
    print(f"저장: {OUT_CSV.relative_to(ROOT)} ({out.shape[0]}행 × {out.shape[1]}열)")
    print(f"저장: {OUT_MD.relative_to(ROOT)}")


def write_report(raw, out, medians, ratio_na_before, unit_before, rate_to_usd, lag, lag_dates):
    L = []
    w = L.append
    w("# buyers 정제 전·후 비교 (dq_report)\n")
    w(f"- 입력: `{SRC.relative_to(ROOT).as_posix()}` 시트 buyers · `{FX_DAILY.relative_to(ROOT).as_posix()}` (읽기만 함)")
    w("- 규칙: `workbench/day2/rules/정제규칙.md` 1–7칸 · 코드: `scripts/clean_buyers.py`")
    w(f"- 출력: `{OUT_CSV.relative_to(ROOT).as_posix()}` — {out.shape[0]}행 × {out.shape[1]}열\n")

    w("## 1. 열 단위 전·후\n")
    w("| 항목 | 전 (원본) | 후 (정제) |")
    w("|---|---|---|")
    w(f"| 통화 표기 | {raw['currency'].nunique()}종: " + ", ".join(f"{k} {v}" for k, v in raw['currency'].value_counts().items())
      + f" | {out['ccy_clean'].nunique()}종: " + ", ".join(f"{k} {v}" for k, v in out['ccy_clean'].value_counts().items()) + " |")
    w(f"| ar_balance 타입 | {type_mix(raw['ar_balance'])} | amt_num: 실수 {out['amt_num'].notna().sum()} |")
    w(f"| ar_current 타입 | {type_mix(raw['ar_current'])} | 실수로 변환 (pct_current에 사용) |")
    w(f"| ar_1_30 타입 | {type_mix(raw['ar_1_30'])} | 실수로 변환 |")
    w(f"| oecd_crc | {type_mix(raw['oecd_crc'])} (\"-\" {(raw['oecd_crc'].astype(str) == '-').sum()}건) | country_risk 정수, crc_unclassified=1 {out['crc_unclassified'].sum()}건 |")
    w("")

    w("## 2. 플래그\n")
    w("| 플래그 | 1인 행 수 | 해당 바이어 |")
    w("|---|---|---|")
    for f in ["fin_missing", "neg_equity", "crc_unclassified", "unit_flag"]:
        ids = out.loc[out[f] == 1, "buyer_id"].tolist()
        w(f"| {f} | {len(ids)} | {', '.join(ids) if len(ids) <= 20 else ', '.join(ids[:20]) + ' …'} |")
    w("")

    w("## 3. 단위 의심 처리 (USD 환산 뒤 잔액 > 한도 × 10 → ÷1,000)\n")
    w("| buyer_id | 통화 | 원통화 잔액 전 | USD 잔액 전 | USD 잔액 후 |")
    w("|---|---|---|---|---|")
    for _, r in unit_before.iterrows():
        after = out.loc[out["buyer_id"] == r["buyer_id"], "ar_balance_usd"].iloc[0]
        w(f"| {r['buyer_id']} | {r['ccy_clean']} | {r['amt_num']:,.0f} | {r['ar_balance_usd']:,.0f} | {after:,.2f} |")
    w("")

    w("## 4. 재무 비율 결측 채우기 (대체 전 중위수)\n")
    w("| 열 | 계산식 | 대체 전 빈칸 | 중위수 | 대체 후 빈칸 |")
    w("|---|---|---|---|---|")
    formulas = {"current_ratio": "유동자산 ÷ 유동부채", "debt_to_equity": "총부채 ÷ 자기자본 (자기자본 ≤ 0이면 빈칸)",
                "dso_buyer": "매출채권 ÷ 매출 × 365", "op_margin": "영업이익 ÷ 매출"}
    for c, fml in formulas.items():
        w(f"| {c} | {fml} | {ratio_na_before[c]} | {medians[c]:.4f} | {out[c].isna().sum()} |")
    w("")

    w("## 5. 환율 (기준일 2026-08-31)\n")
    w("| 통화 | 1단위 → USD | fx_chg_30d | fx_chg_30d_lag30 |")
    w("|---|---|---|---|")
    for c in ["USD", "EUR", "CNY", "JPY"]:
        chg = out.loc[out["ccy_clean"] == c, "fx_chg_30d"].iloc[0]
        w(f"| {c} | {rate_to_usd[c]:.6f} | {chg:.4f} | {lag[c]:.4f} |")
    d30, d60 = lag_dates.values()
    w(f"\nlag30 = (2026-08-01 이전 마지막 관측 {d30}) ÷ (2026-07-02 이전 마지막 관측 {d60}) − 1\n")

    w("## 6. 결과 열에 남은 빈칸\n")
    w("| 열 | 빈칸 | 이유 |")
    w("|---|---|---|")
    reasons = {"pct_current": "잔액(amt_num)이 0 → 분모 0", "pct_ar_31p": "잔액이 0 → 분모 0", "pct_91plus": "잔액이 0 → 분모 0",
               "avg_days_late": "12개월 인보이스 0건", "late_ratio": "12개월 인보이스 0건 → 분모 0",
               "dpd_trend": "최근·직전 3개월 DPD 중 하나라도 빈칸", "dispute_ratio": "12개월 인보이스 0건 → 분모 0",
               "debt_to_equity": "자본잠식(neg_equity=1) — 규칙상 채우지 않음"}
    for c in OUT_COLS:
        n = out[c].isna().sum()
        if n:
            w(f"| {c} | {n} | {reasons.get(c, '확인 필요')} |")
    w("")

    w("## 7. 규칙 문서에 없던 정의 (확인 필요)\n")
    w("| 열 | 이번에 쓴 계산식 |")
    w("|---|---|")
    w("| amt_num | 정제한 ar_balance (원통화, 단위 의심 ÷1,000 반영) |")
    w("| pct_current | ar_current ÷ amt_num |")
    w("| pct_ar_31p | (ar_31_60 + ar_61_90 + ar_91p) ÷ amt_num |")
    w("| pct_91plus | ar_91p ÷ amt_num |")
    w("| avg_days_late | avg_days_late_12m 그대로 |")
    w("| late_ratio | late_invoices_12m ÷ invoices_12m |")
    w("| dpd_trend | avg_dpd_last3m − avg_dpd_prev3m (+면 악화) |")
    w("| dispute_ratio | dispute_cnt_12m ÷ invoices_12m |")
    w("\n분모가 0이면 0으로 채우지 않고 빈칸으로 두었습니다. 어떻게 처리할지는 정해 주셔야 합니다.\n")

    w("## 8. 남은 확인 사항\n")
    b141 = out.loc[out["buyer_id"] == "B141"].iloc[0]
    raw141 = raw.loc[raw["buyer_id"] == "B141"].iloc[0]
    bucket = sum(float(parse_num(raw141[c])) for c in ["ar_current", "ar_1_30", "ar_31_60", "ar_61_90", "ar_91p"])
    w(f"- B141 `'47.0k'` → amt_num {b141['amt_num']:,.0f}. 버킷 합은 {bucket:,.0f}이라 pct 합계가 1이 되지 않습니다.")
    w("- avg_days_late · dpd_trend의 빈칸은 결측 규칙(3칸) 대상이 아니라서 그대로 두었습니다.")
    OUT_MD.write_text("\n".join(L) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
