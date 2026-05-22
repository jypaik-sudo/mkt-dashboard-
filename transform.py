"""
transform.py — 조인 + KPI + 집계
"""
from __future__ import annotations
import pandas as pd

JOIN_KEYS = ["일", "채널_표준", "캠페인", "그룹", "소재"]


# ── Join ──────────────────────────────────────────────────────────────────────
def join(channel: pd.DataFrame, appsflyer: pd.DataFrame) -> pd.DataFrame:
    if channel.empty and appsflyer.empty:
        return pd.DataFrame()

    if channel.empty:
        af = appsflyer.copy()
        af = af.rename(columns={"클릭": "클릭_af", "회원가입": "회원가입_af",
                                  "구매": "구매_af", "구매매출": "구매매출_af"})
        for c in ["노출", "클릭_ch", "비용", "회원가입_ch", "구매_ch", "구매매출_ch"]:
            af[c] = 0
        return _calc_kpis(af)

    if appsflyer.empty:
        ch = channel.copy()
        ch = ch.rename(columns={"클릭": "클릭_ch", "회원가입": "회원가입_ch",
                                   "구매": "구매_ch", "구매매출": "구매매출_ch"})
        for c in ["클릭_af", "회원가입_af", "구매_af", "구매매출_af"]:
            ch[c] = 0
        return _calc_kpis(ch)

    ch = channel.rename(columns={"클릭": "클릭_ch", "회원가입": "회원가입_ch",
                                    "구매": "구매_ch", "구매매출": "구매매출_ch"})
    af = appsflyer.rename(columns={"클릭": "클릭_af", "회원가입": "회원가입_af",
                                     "구매": "구매_af", "구매매출": "구매매출_af"})

    merged = ch.merge(af, on=JOIN_KEYS, how="outer", suffixes=("", "_dup"))

    fill_zero = ["노출", "클릭_ch", "비용", "회원가입_ch", "구매_ch", "구매매출_ch",
                 "클릭_af", "회원가입_af", "구매_af", "구매매출_af"]
    for c in fill_zero:
        if c in merged.columns:
            merged[c] = pd.to_numeric(merged[c], errors="coerce").fillna(0)

    for c in ["채널분류", "캠페인목적"]:
        if c in merged.columns:
            merged[c] = merged[c].fillna("기타")

    return _calc_kpis(merged)


def _calc_kpis(df: pd.DataFrame) -> pd.DataFrame:
    def sdiv(a, b):
        return (a / b).where(b > 0, 0)

    df["ROAS"]        = sdiv(df["구매매출_af"], df["비용"])
    df["CPC"]         = sdiv(df["비용"], df["클릭_ch"])
    df["CPM"]         = sdiv(df["비용"] * 1000, df["노출"])
    df["CTR"]         = sdiv(df["클릭_ch"], df["노출"])
    df["CVR_af"]      = sdiv(df["구매_af"], df["클릭_af"])
    df["가입율_af"]   = sdiv(df["회원가입_af"], df["클릭_af"])
    df["AOV"]         = sdiv(df["구매매출_af"], df["구매_af"])
    df["어트리뷰션갭"] = df["클릭_ch"] - df["클릭_af"]
    return df


# ── KPI 합계 ─────────────────────────────────────────────────────────────────
def kpi_totals(df: pd.DataFrame) -> dict:
    if df.empty:
        return {}
    cost    = df["비용"].sum()
    revenue = df["구매매출_af"].sum()
    clicks_ch = df["클릭_ch"].sum()
    clicks_af = df["클릭_af"].sum()
    impressions = df["노출"].sum()
    return {
        "노출":          int(impressions),
        "클릭(매체)":    int(clicks_ch),
        "클릭(AF)":      int(clicks_af),
        "비용":          int(cost),
        "회원가입(AF)":  int(df["회원가입_af"].sum()),
        "구매(AF)":      int(df["구매_af"].sum()),
        "구매매출(AF)":  int(revenue),
        "ROAS":          revenue / cost if cost > 0 else 0,
        "CPC":           cost / clicks_ch if clicks_ch > 0 else 0,
        "CPM":           cost * 1000 / impressions if impressions > 0 else 0,
        "CTR":           clicks_ch / impressions if impressions > 0 else 0,
        "CVR(AF)":       df["구매_af"].sum() / clicks_af if clicks_af > 0 else 0,
        "어트리뷰션 갭": int(clicks_ch - clicks_af),
    }


# ── 채널별 ────────────────────────────────────────────────────────────────────
def by_channel(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df
    g = df.groupby("채널_표준", as_index=False).agg({
        "노출": "sum", "클릭_ch": "sum", "비용": "sum",
        "클릭_af": "sum", "회원가입_af": "sum", "구매_af": "sum", "구매매출_af": "sum",
    })
    g["ROAS"]   = (g["구매매출_af"] / g["비용"]).replace([float("inf"), float("nan")], 0)
    g["CPC"]    = (g["비용"] / g["클릭_ch"]).replace([float("inf"), float("nan")], 0)
    g["CVR_af"] = (g["구매_af"] / g["클릭_af"]).replace([float("inf"), float("nan")], 0)
    return g.sort_values("구매매출_af", ascending=False)


# ── 캠페인목적별 ──────────────────────────────────────────────────────────────
def by_objective(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty or "캠페인목적" not in df.columns:
        return pd.DataFrame()
    g = df.groupby("캠페인목적", as_index=False).agg({
        "비용": "sum", "클릭_ch": "sum", "구매_af": "sum", "구매매출_af": "sum",
    })
    g["ROAS"] = (g["구매매출_af"] / g["비용"]).replace([float("inf"), float("nan")], 0)
    return g.sort_values("비용", ascending=False)


# ── 캠페인별 ──────────────────────────────────────────────────────────────────
def by_campaign(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df
    gcols = ["채널_표준", "캠페인"]
    if "캠페인목적" in df.columns:
        gcols.append("캠페인목적")
    g = df.groupby(gcols, as_index=False).agg({
        "노출": "sum", "클릭_ch": "sum", "비용": "sum",
        "구매_af": "sum", "구매매출_af": "sum",
    })
    g["ROAS"] = (g["구매매출_af"] / g["비용"]).replace([float("inf"), float("nan")], 0)
    g["CPC"]  = (g["비용"] / g["클릭_ch"]).replace([float("inf"), float("nan")], 0)
    return g.sort_values("구매매출_af", ascending=False)


# ── 소재명 파싱 ───────────────────────────────────────────────────────────────
def parse_creative_col(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    parts = df["소재"].str.split("_", n=3, expand=True)
    df["소재유형"]   = parts[0].fillna("기타")
    df["소재메시지"] = parts[1].fillna("기타")
    df["소재시즌"]   = parts[2].fillna("기타")
    df["소재버전"]   = parts[3].fillna("v1")
    return df


# ── 소재유형별 ────────────────────────────────────────────────────────────────
def by_creative_type(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df
    df2 = parse_creative_col(df)
    g = df2.groupby("소재유형", as_index=False).agg({
        "노출": "sum", "클릭_ch": "sum", "비용": "sum",
        "구매_af": "sum", "구매매출_af": "sum", "클릭_af": "sum",
    })
    g["ROAS"] = (g["구매매출_af"] / g["비용"]).replace([float("inf"), float("nan")], 0)
    g["CPC"]  = (g["비용"] / g["클릭_ch"]).replace([float("inf"), float("nan")], 0)
    g["CVR"]  = (g["구매_af"] / g["클릭_af"]).replace([float("inf"), float("nan")], 0)
    return g.sort_values("구매매출_af", ascending=False)


# ── 메시지별 ──────────────────────────────────────────────────────────────────
def by_message(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df
    df2 = parse_creative_col(df)
    g = df2.groupby(["소재유형", "소재메시지"], as_index=False).agg({
        "비용": "sum", "클릭_ch": "sum", "구매_af": "sum", "구매매출_af": "sum",
    })
    g["ROAS"] = (g["구매매출_af"] / g["비용"]).replace([float("inf"), float("nan")], 0)
    return g.sort_values("구매매출_af", ascending=False)


# ── 소재 효율 매트릭스 ────────────────────────────────────────────────────────
def by_creative(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df
    g = df.groupby(["채널_표준", "캠페인", "그룹", "소재"], as_index=False).agg({
        "노출": "sum", "클릭_ch": "sum", "비용": "sum",
        "구매_af": "sum", "구매매출_af": "sum",
    })
    g["ROAS"] = (g["구매매출_af"] / g["비용"]).replace([float("inf"), float("nan")], 0)
    return g.sort_values("구매매출_af", ascending=False)


# ── 일별 트렌드 (복수일 데이터 필요) ─────────────────────────────────────────
def daily_trend(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df
    g = df.groupby("일", as_index=False).agg({
        "비용": "sum", "구매매출_af": "sum", "구매_af": "sum",
        "클릭_ch": "sum", "노출": "sum",
    })
    g["ROAS"] = (g["구매매출_af"] / g["비용"]).replace([float("inf"), float("nan")], 0)
    return g.sort_values("일")
