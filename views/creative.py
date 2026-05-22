"""views/creative.py — 🎨 소재 탭"""
from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import config
from transform import by_creative, by_creative_type, by_message, parse_creative_col


def render(df: pd.DataFrame, target_roas: float) -> None:
    fmt = by_creative_type(df)

    st.subheader("🎨 소재 유형별 성과")
    c1, c2 = st.columns(2)
    with c1:
        _fmt_roas_bar(fmt, target_roas)
    with c2:
        _fmt_cost_rev(fmt)

    st.dataframe(
        fmt[["소재유형", "비용", "클릭_ch", "구매매출_af", "구매_af", "ROAS", "CPC"]]
          .rename(columns={"소재유형": "유형", "클릭_ch": "클릭",
                           "구매매출_af": "매출(AF)", "구매_af": "구매"})
          .style.format({"비용": "₩{:,.0f}", "매출(AF)": "₩{:,.0f}",
                         "ROAS": "{:.2f}x", "CPC": "₩{:,.0f}"}),
        use_container_width=True, hide_index=True,
    )

    st.divider()
    c1, c2 = st.columns([2, 3])
    with c1:
        st.subheader("💬 메시지별 매출")
        _message_bar(df)
    with c2:
        st.subheader("🗺 소재 효율 매트릭스")
        st.caption("버블 크기 = AF 구매 수 · 점선 = 손익분기(ROAS 1)")
        _scatter(df)


def _fmt_roas_bar(fmt, target_roas):
    colors = [config.COLOR_ROAS if v >= target_roas else "#9e9e9e" for v in fmt["ROAS"]]
    fig = go.Figure(go.Bar(
        x=fmt["소재유형"], y=fmt["ROAS"],
        marker_color=colors,
        text=[f"{v:.2f}x" for v in fmt["ROAS"]],
        textposition="outside",
    ))
    fig.add_hline(y=target_roas, line_dash="dash", line_color=config.COLOR_TARGET,
                  annotation_text=f"목표 {target_roas}x")
    fig.update_layout(height=300, margin=dict(t=10, b=10),
                      yaxis=dict(title="ROAS", ticksuffix="x"), showlegend=False)
    st.plotly_chart(fig, use_container_width=True)


def _fmt_cost_rev(fmt):
    fig = go.Figure()
    fig.add_trace(go.Bar(x=fmt["소재유형"], y=fmt["비용"],
                         name="비용", marker_color=config.COLOR_COST))
    fig.add_trace(go.Bar(x=fmt["소재유형"], y=fmt["구매매출_af"],
                         name="매출(AF)", marker_color=config.COLOR_REVENUE))
    fig.update_layout(barmode="group", height=300, margin=dict(t=10, b=10),
                      legend=dict(orientation="h", y=1.05))
    st.plotly_chart(fig, use_container_width=True)


def _message_bar(df):
    msg = by_message(df)
    fig = px.bar(
        msg.head(8).iloc[::-1], x="구매매출_af", y="소재메시지",
        color="소재유형", orientation="h",
        color_discrete_map=config.COLORS_FMT,
        labels={"구매매출_af": "매출(AF, ₩)", "소재메시지": ""},
    )
    fig.update_layout(height=320, margin=dict(t=10, b=10))
    st.plotly_chart(fig, use_container_width=True)


def _scatter(df):
    cr = by_creative(df)
    cr = cr[cr["클릭_ch"] >= config.CREATIVE_MIN_CLICKS]
    if cr.empty:
        st.caption(f"클릭 {config.CREATIVE_MIN_CLICKS}회 이상 소재가 없습니다.")
        return
    m = max(cr["비용"].max(), cr["구매매출_af"].max()) * 1.05
    fig = px.scatter(
        cr, x="비용", y="구매매출_af",
        color="채널_표준", color_discrete_map=config.COLORS_CH,
        size="구매_af", size_max=36,
        hover_data={"소재": True, "캠페인": True, "그룹": True,
                    "ROAS": ":.2f", "비용": ":,.0f", "구매매출_af": ":,.0f"},
        labels={"비용": "비용(₩)", "구매매출_af": "매출(AF, ₩)"},
    )
    fig.add_shape(type="line", x0=0, y0=0, x1=m, y1=m,
                  line=dict(dash="dash", color="#e0e0e0", width=1))
    fig.update_layout(height=320, margin=dict(t=10, b=10))
    st.plotly_chart(fig, use_container_width=True)
