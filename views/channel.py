"""views/channel.py — 📢 채널 탭"""
from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import config
from transform import by_channel


def render(df: pd.DataFrame, target_roas: float) -> None:
    ch = by_channel(df)

    # ── 메인 비교 차트 ────────────────────────────────────────────────────
    c1, c2 = st.columns([3, 2])
    with c1:
        st.subheader("채널별 비용 vs 매출 + ROAS")
        _bar_dual(ch, target_roas)
    with c2:
        st.subheader("채널별 지표")
        _table(ch)

    st.divider()

    # ── 채널별 세부 지표 (CPC, CVR, CPM) ─────────────────────────────────
    st.subheader("📊 채널별 효율 비교")
    _radar_metrics(ch)

    # ── 채널분류 (외부 vs 자체) ────────────────────────────────────────────
    if "채널분류" in df.columns and df["채널분류"].notna().any():
        st.divider()
        st.subheader("🏷 채널분류 (외부 vs 자체)")
        _classification(df)


def _bar_dual(ch, target_roas):
    fig = go.Figure()
    fig.add_trace(go.Bar(x=ch["채널_표준"], y=ch["비용"],
                         name="비용", marker_color=config.COLOR_COST, yaxis="y"))
    fig.add_trace(go.Bar(x=ch["채널_표준"], y=ch["구매매출_af"],
                         name="매출(AF)", marker_color=config.COLOR_REVENUE, yaxis="y"))
    fig.add_trace(go.Scatter(
        x=ch["채널_표준"], y=ch["ROAS"], name="ROAS", yaxis="y2",
        mode="lines+markers+text",
        text=[f"{v:.1f}x" for v in ch["ROAS"]],
        textposition="top center",
        marker=dict(size=12, color=config.COLOR_ROAS),
        line=dict(width=3, color=config.COLOR_ROAS),
    ))
    fig.add_hline(y=target_roas, line_dash="dash", line_color=config.COLOR_TARGET,
                  annotation_text=f"목표 {target_roas}x",
                  annotation_position="bottom right", yref="y2")
    fig.update_layout(
        barmode="group", height=380,
        yaxis=dict(title="원"),
        yaxis2=dict(title="ROAS", overlaying="y", side="right", showgrid=False),
        margin=dict(t=20, b=10), legend=dict(orientation="h", y=1.05),
    )
    st.plotly_chart(fig, use_container_width=True)


def _table(ch):
    st.dataframe(
        ch[["채널_표준", "비용", "구매매출_af", "ROAS", "CPC", "CVR_af"]]
          .rename(columns={"채널_표준": "채널", "구매매출_af": "매출(AF)", "CVR_af": "CVR"})
          .style.format({
              "비용": "₩{:,.0f}", "매출(AF)": "₩{:,.0f}",
              "ROAS": "{:.2f}x", "CPC": "₩{:,.0f}", "CVR": "{:.2%}",
          }),
        use_container_width=True, hide_index=True,
    )


def _radar_metrics(ch):
    metrics = ["비용", "구매매출_af", "ROAS", "CPC", "CVR_af"]
    labels  = ["비용", "매출(AF)", "ROAS", "CPC", "CVR"]
    c1, c2, c3 = st.columns(3)
    for col, metric, label in zip(
        [c1, c2, c3],
        ["ROAS", "CPC", "CVR_af"],
        ["ROAS 비교", "CPC 비교", "CVR 비교"],
    ):
        colors = [config.COLORS_CH.get(c, "#9e9e9e") for c in ch["채널_표준"]]
        fig = go.Figure(go.Bar(
            x=ch["채널_표준"], y=ch[metric],
            marker_color=colors,
            text=[f"{v:.2f}x" if metric == "ROAS" else
                  f"₩{v:,.0f}" if metric == "CPC" else
                  f"{v:.1%}" for v in ch[metric]],
            textposition="outside",
        ))
        if metric == "ROAS":
            fig.add_hline(y=10, line_dash="dash", line_color=config.COLOR_TARGET)
        fig.update_layout(
            title=label, height=260,
            margin=dict(t=40, b=10), showlegend=False,
            yaxis=dict(ticksuffix="x" if metric == "ROAS" else ""),
        )
        col.plotly_chart(fig, use_container_width=True)


def _classification(df):
    g = df.groupby("채널분류", as_index=False).agg(
        비용=("비용", "sum"), 구매매출_af=("구매매출_af", "sum"),
        클릭_ch=("클릭_ch", "sum"),
    )
    g["ROAS"] = (g["구매매출_af"] / g["비용"]).replace([float("inf"), float("nan")], 0)
    c1, c2, c3 = st.columns(3)
    for col, metric, label in zip(
        [c1, c2, c3],
        ["비용", "구매매출_af", "ROAS"],
        ["총 비용", "총 매출(AF)", "ROAS"],
    ):
        fig = px.pie(g, names="채널분류", values=metric, title=label,
                     hole=0.55, color_discrete_sequence=["#424242", "#bdbdbd"])
        fig.update_layout(height=240, margin=dict(t=40, b=10),
                          legend=dict(orientation="h", y=-0.1))
        col.plotly_chart(fig, use_container_width=True)
