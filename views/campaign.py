"""views/campaign.py — 🎯 캠페인 탭"""
from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import config
from transform import by_campaign, by_objective


def render(df: pd.DataFrame, target_roas: float) -> None:
    c1, c2 = st.columns([1, 2])

    with c1:
        if "캠페인목적" in df.columns and df["캠페인목적"].notna().any():
            st.subheader("캠페인목적별 비용")
            obj = by_objective(df)
            if not obj.empty:
                _objective_donut(obj)

    with c2:
        st.subheader("🏆 캠페인 매출 Top 10")
        _campaign_bar(df, target_roas)

    st.divider()
    st.subheader("📋 캠페인 전체 성과")
    _full_table(df)


def _objective_donut(obj):
    fig = px.pie(obj, names="캠페인목적", values="비용",
                 hole=0.5, color_discrete_sequence=config.COLOR_SEQ)
    fig.update_traces(textinfo="label+percent")
    fig.update_layout(height=300, margin=dict(t=10, b=10), showlegend=False)
    st.plotly_chart(fig, use_container_width=True)

    st.dataframe(
        obj[["캠페인목적", "비용", "구매매출_af", "ROAS"]]
          .rename(columns={"구매매출_af": "매출(AF)"})
          .style.format({"비용": "₩{:,.0f}", "매출(AF)": "₩{:,.0f}", "ROAS": "{:.2f}x"}),
        use_container_width=True, hide_index=True,
    )


def _campaign_bar(df, target_roas):
    cmp = by_campaign(df).head(10)
    fig = px.bar(
        cmp.iloc[::-1], x="구매매출_af", y="캠페인",
        color="채널_표준", color_discrete_map=config.COLORS_CH,
        orientation="h", text="ROAS",
        labels={"구매매출_af": "매출(AF, ₩)", "캠페인": ""},
    )
    fig.update_traces(texttemplate="ROAS %{text:.1f}x", textposition="outside")
    fig.update_layout(height=440, margin=dict(t=10, b=10, r=80),
                      legend_title="", showlegend=True)
    st.plotly_chart(fig, use_container_width=True)


def _full_table(df):
    cmp = by_campaign(df)
    cols = ["채널_표준", "캠페인", "비용", "구매매출_af", "ROAS", "CPC"]
    if "캠페인목적" in cmp.columns:
        cols = ["채널_표준", "캠페인", "캠페인목적"] + cols[2:]
    st.dataframe(
        cmp[cols]
          .rename(columns={"채널_표준": "채널", "구매매출_af": "매출(AF)"})
          .style.format({"비용": "₩{:,.0f}", "매출(AF)": "₩{:,.0f}",
                         "ROAS": "{:.2f}x", "CPC": "₩{:,.0f}"}),
        use_container_width=True, hide_index=True,
    )
