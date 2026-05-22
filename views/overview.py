"""views/overview.py — 📊 개요: KPI 카드 + 인사이트 + 트렌드(복수일)"""
from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import config
from transform import kpi_totals, daily_trend, by_channel, by_creative_type


def render(df: pd.DataFrame, target_roas: float) -> None:
    kpis = kpi_totals(df)
    days = df["일"].nunique()

    # ── KPI 카드 ─────────────────────────────────────────────────────────────
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("💰 총 광고비",   f"₩{kpis['비용']:,}")
    c2.metric("💎 총 매출(AF)", f"₩{kpis['구매매출(AF)']:,}")

    rv = kpis["ROAS"]
    c3.metric("📈 ROAS", f"{rv:.2f}x",
              f"{rv - target_roas:+.2f}x vs 목표 {target_roas}x",
              delta_color="normal")
    c4.metric("🛒 구매(AF)", f"{kpis['구매(AF)']:,}건")
    c5.metric("👋 회원가입(AF)", f"{kpis['회원가입(AF)']:,}건")

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("👁 노출",        f"{kpis['노출']:,}")
    c2.metric("👆 클릭(매체)", f"{kpis['클릭(매체)']:,}")
    c3.metric("👆 클릭(AF)",   f"{kpis['클릭(AF)']:,}")
    c4.metric("💵 CPC",         f"₩{kpis['CPC']:,.0f}")
    gap     = kpis["어트리뷰션 갭"]
    gap_pct = gap / kpis["클릭(매체)"] * 100 if kpis["클릭(매체)"] > 0 else 0
    c5.metric("⚠️ 어트리뷰션 갭", f"{gap:+,}",
              f"{gap_pct:+.1f}%", delta_color="inverse")

    # ── 인사이트 ─────────────────────────────────────────────────────────────
    _insights(df, kpis, target_roas)
    st.divider()

    # ── 일별 트렌드 (2일 이상일 때만) ────────────────────────────────────────
    if days >= 2:
        trend = daily_trend(df)
        st.subheader("📈 일별 트렌드")
        t_a, t_b = st.tabs(["비용 vs 매출", "ROAS"])
        with t_a:
            _cost_rev_bar(trend)
        with t_b:
            _roas_line(trend, target_roas)
    else:
        st.info("📅 데이터가 **1일**입니다. 파일을 더 업로드하면 일별 트렌드 차트가 활성화됩니다.")

    # ── 채널×목적 히트맵 ─────────────────────────────────────────────────────
    st.divider()
    if "캠페인목적" in df.columns:
        st.subheader("🗺 채널 × 캠페인목적 ROAS 히트맵")
        _heatmap(df)


# ─────────────────────────────────────────────────────────────────────────────
def _insights(df, kpis, target_roas):
    msgs = []
    rv = kpis["ROAS"]
    msgs.append(f"{'✅' if rv >= target_roas else '🔴'} 전체 ROAS **{rv:.2f}x** "
                f"({'목표 달성' if rv >= target_roas else f'목표 {target_roas}x 미달'})")

    ch = by_channel(df)
    if not ch.empty:
        b = ch.iloc[0]
        msgs.append(f"🏆 매출 1위: **{b['채널_표준']}** "
                    f"(₩{int(b['구매매출_af']):,} · ROAS {b['ROAS']:.2f}x)")

    fmt = by_creative_type(df)
    if not fmt.empty:
        b = fmt.sort_values("ROAS", ascending=False).iloc[0]
        msgs.append(f"🎨 ROAS 최고 포맷: **{b['소재유형']}** ({b['ROAS']:.2f}x)")

    gp = kpis["어트리뷰션 갭"] / kpis["클릭(매체)"] * 100 if kpis["클릭(매체)"] > 0 else 0
    if gp > config.GAP_WARN_PCT:
        msgs.append(f"⚠️ 어트리뷰션 갭 **{gp:.1f}%** — 허용치 {config.GAP_WARN_PCT}% 초과")

    cols = st.columns(len(msgs))
    for col, m in zip(cols, msgs):
        col.info(m)


def _heatmap(df):
    piv = df.groupby(["채널_표준", "캠페인목적"], as_index=False).agg(
        비용=("비용", "sum"), 매출=("구매매출_af", "sum")
    )
    piv["ROAS"] = (piv["매출"] / piv["비용"]).replace([float("inf"), float("nan")], 0).round(2)
    pt = piv.pivot(index="채널_표준", columns="캠페인목적", values="ROAS").fillna(0)

    fig = go.Figure(go.Heatmap(
        z=pt.values,
        x=list(pt.columns),
        y=list(pt.index),
        colorscale=[[0, "#f5f5f5"], [0.5, "#ffcdd2"], [1, config.COLOR_COST]],
        text=[[f"{v:.1f}x" for v in row] for row in pt.values],
        texttemplate="%{text}",
        showscale=True,
        colorbar=dict(title="ROAS"),
    ))
    fig.update_layout(height=260, margin=dict(t=10, b=10),
                      xaxis=dict(side="top"))
    st.plotly_chart(fig, use_container_width=True)


def _cost_rev_bar(trend):
    fig = go.Figure()
    fig.add_trace(go.Bar(x=trend["일"], y=trend["비용"],
                         name="비용", marker_color=config.COLOR_COST, opacity=0.85))
    fig.add_trace(go.Bar(x=trend["일"], y=trend["구매매출_af"],
                         name="매출(AF)", marker_color=config.COLOR_REVENUE))
    fig.update_layout(barmode="group", height=340,
                      hovermode="x unified", margin=dict(t=10, b=10),
                      legend=dict(orientation="h", y=1.05))
    st.plotly_chart(fig, use_container_width=True)


def _roas_line(trend, target_roas):
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=trend["일"], y=trend["ROAS"],
                              name="ROAS", mode="lines+markers",
                              line=dict(color=config.COLOR_ROAS, width=2.5),
                              marker=dict(size=6)))
    if len(trend) >= 7:
        ma7 = trend["ROAS"].rolling(7, min_periods=1).mean()
        fig.add_trace(go.Scatter(x=trend["일"], y=ma7,
                                  name="7일 MA",
                                  line=dict(color="#9e9e9e", width=1.5, dash="dot"),
                                  mode="lines"))
    fig.add_hline(y=target_roas, line_dash="dash",
                  line_color=config.COLOR_TARGET,
                  annotation_text=f"목표 {target_roas}x",
                  annotation_position="bottom right")
    fig.update_layout(height=340, margin=dict(t=10, b=10),
                      yaxis=dict(ticksuffix="x"),
                      legend=dict(orientation="h", y=1.05))
    st.plotly_chart(fig, use_container_width=True)
