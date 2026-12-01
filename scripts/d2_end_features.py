"""2일차: 실습 A 정제 결과 + 연체 · 뉴스 특성 → d2_end_features.csv

원본(data/checkpoints/)은 읽기만 한다.
입력
  workbench/day2/outputs/d2_buyers_clean.csv   실습 A 결과 (buyer_id … fx_chg_30d_lag30, late_30d)
  data/checkpoints/d2_start.xlsx               buyer_features_raw(ref_date 2026-08-31 행만) · fx_at_ref(같은 기준일)
  workbench/day2/outputs/news_scored.jsonl     뉴스 점수(prompts/news_score_v1.md)
  data/checkpoints/d2_news.csv                 창 안의 기사가 모두 채점됐는지 확인용
계산
  뉴스 창: 기준일 2026-08-31, (2026-08-01, 2026-08-31] — 08-01 제외 · 08-31 포함 · 9월 기사 제외
  news_cnt_30d        창 안 기사 수
  news_sent_0_10_30d  창 안 점수 평균 — 기사가 없으면 5(중립) + no_news_flag=1
  news_sent_min_30d   창 안 점수 최솟값 — 기사가 없으면 5(평균과 같은 중립값)
  news_risk_30d       10 − news_sent_0_10_30d
  overdue_usd         overdue_amount × (krw_close / 단위 / USD krw_close) — 엔화는 100엔 단위(JPY100)
  cum_dpd_days        그대로
출력: workbench/day2/outputs/d2_end_features.csv (32열, buyer_id 첫 열 · late_30d 끝 열)
실행: uv run python scripts/d2_end_features.py  (저장소 맨 위 폴더에서)
"""
from pathlib import Path
import json
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CLEAN = ROOT / "workbench/day2/outputs/d2_buyers_clean.csv"
SRC = ROOT / "data/checkpoints/d2_start.xlsx"
SCORED = ROOT / "workbench/day2/outputs/news_scored.jsonl"
NEWS = ROOT / "data/checkpoints/d2_news.csv"
OUT_CSV = ROOT / "workbench/day2/outputs/d2_end_features.csv"

REF_DATE = pd.Timestamp("2026-08-31")
WIN_START = REF_DATE - pd.Timedelta(days=30)  # 2026-08-01 (제외)
NO_NEWS_SENT = 5.0

FX_KEY = {"USD": "USD", "EUR": "EUR", "CNY": "CNY", "JPY": "JPY100"}  # fx_at_ref.ccy
FX_UNIT = {"USD": 1, "EUR": 1, "CNY": 1, "JPY": 100}

NEW_COLS = ["overdue_usd", "cum_dpd_days", "news_cnt_30d", "news_sent_0_10_30d",
            "news_sent_min_30d", "news_risk_30d", "no_news_flag"]
N_BUYERS = 150
N_COLS = 32


def ref_rows(df: pd.DataFrame) -> pd.DataFrame:
    return df[pd.to_datetime(df["ref_date"]) == REF_DATE]


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass

    clean = pd.read_csv(CLEAN)
    base_cols = [c for c in clean.columns if c != "late_30d"]  # buyer_id … fx_chg_30d_lag30

    # 1) 연체 — buyer_features_raw 기준일 행 + 기준일 환율로 USD 환산
    raw = ref_rows(pd.read_excel(SRC, sheet_name="buyer_features_raw"))
    fx = ref_rows(pd.read_excel(SRC, sheet_name="fx_at_ref")).set_index("ccy")
    usd_krw = fx.loc["USD", "krw_close"]
    to_usd = {c: fx.loc[k, "krw_close"] / FX_UNIT[c] / usd_krw for c, k in FX_KEY.items()}
    unknown_ccy = set(raw["overdue_ccy"]) - set(to_usd)
    assert not unknown_ccy, f"환율이 없는 통화: {unknown_ccy}"
    arrears = pd.DataFrame({
        "buyer_id": raw["buyer_id"],
        "overdue_usd": raw["overdue_amount"] * raw["overdue_ccy"].map(to_usd),
        "cum_dpd_days": raw["cum_dpd_days"],
    })

    # 2) 뉴스 — 창 (08-01, 08-31] 안의 채점 결과만
    scored = pd.DataFrame([json.loads(l) for l in SCORED.read_text(encoding="utf-8").splitlines() if l.strip()])
    assert scored["news_id"].is_unique, "점수 파일에 같은 news_id가 두 번 있다"
    scored["date"] = pd.to_datetime(scored["date"])
    in_win = scored[(scored["date"] > WIN_START) & (scored["date"] <= REF_DATE)]

    src_news = pd.read_csv(NEWS, encoding="utf-8-sig", parse_dates=["date"])
    src_win = src_news[(src_news["date"] > WIN_START) & (src_news["date"] <= REF_DATE)]
    not_scored = sorted(set(src_win["news_id"]) - set(in_win["news_id"]))
    assert not not_scored, f"창 안 기사인데 채점되지 않음: {not_scored}"

    agg = in_win.groupby("buyer_id")["news_sent_0_10"].agg(
        news_cnt_30d="count", news_sent_0_10_30d="mean", news_sent_min_30d="min").reset_index()

    # 3) LEFT JOIN — 실습 A 150행이 기준
    out = clean[base_cols].merge(arrears, on="buyer_id", how="left").merge(agg, on="buyer_id", how="left")
    out["no_news_flag"] = out["news_cnt_30d"].isna().astype(int)
    out["news_cnt_30d"] = out["news_cnt_30d"].fillna(0).astype(int)
    out["news_sent_0_10_30d"] = out["news_sent_0_10_30d"].fillna(NO_NEWS_SENT)
    out["news_sent_min_30d"] = out["news_sent_min_30d"].fillna(NO_NEWS_SENT)
    out["news_risk_30d"] = 10 - out["news_sent_0_10_30d"]
    out = out.merge(clean[["buyer_id", "late_30d"]], on="buyer_id", how="left")
    out = out[base_cols + NEW_COLS + ["late_30d"]]

    # 4) 검사
    sept = in_win[in_win["date"] >= pd.Timestamp("2026-09-01")]
    assert len(sept) == 0, f"창 안에 9월 기사 {len(sept)}건"
    assert in_win["date"].min() > WIN_START, "08-01 기사가 창에 들어갔다"
    assert len(out) == N_BUYERS, f"행 수 {len(out)} (기대 {N_BUYERS})"
    assert out["buyer_id"].is_unique, f"buyer_id 중복: {out.loc[out['buyer_id'].duplicated(), 'buyer_id'].tolist()}"
    assert out.shape[1] == N_COLS, f"열 수 {out.shape[1]} (기대 {N_COLS})"
    assert out.columns[0] == "buyer_id" and out.columns[-1] == "late_30d", "첫 열 · 끝 열 순서"
    assert out[["overdue_usd", "cum_dpd_days"]].notna().all().all(), "연체 열에 빈 값 — 기준일 행이 없는 바이어"
    assert set(in_win["buyer_id"]) <= set(out["buyer_id"]), "창 안 기사의 buyer_id가 실습 A 명단에 없다"

    out.to_csv(OUT_CSV, index=False, encoding="utf-8")

    print(f"뉴스 창 ({WIN_START.date()}, {REF_DATE.date()}]: 기사 {len(in_win)}건 · 바이어 {in_win['buyer_id'].nunique()}명 · "
          f"날짜 {in_win['date'].min().date()} ~ {in_win['date'].max().date()} · 9월 기사 {len(sept)}건")
    print(f"원문 CSV의 창 안 기사 {len(src_win)}건 — 모두 채점됨")
    print("USD 환산 비율:", {c: round(v, 6) for c, v in to_usd.items()})
    print(f"결과: {len(out)}행 × {out.shape[1]}열 · buyer_id 중복 0 · 뉴스 없음 {out['no_news_flag'].sum()}명")
    print(f"썼음: {OUT_CSV.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
