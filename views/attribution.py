"""views/attribution.py — ⚠️ 어트리뷰션 탭"""
from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import config


def render(df: pd.DataFrame, target_roas: float) -> None:
    st.subheader("⚠️ 어트리뷰션 갭 — 매체 신고 vs AppsFlyer 실측")

    gap = _build_gap(df)

    c1, c2 = st.columns([3, 2])
    with c1:
        _gap_bar(gap)
    with c2:
        _gap_table(gap)

    st.divider()

    # 일별 추이 (복수일 데이터)
    days = df["일"].nunique()
    if days >= 2:
        st.subheader("📈 일별 클릭 갭률 추이")
        _gap_daily(df)
    else:
        st.info("📅 일별 갭 추이는 2일 이상 데이터가 필요합니다.")

    st.divider()
    _raw_expander(df)


def _build_gap(df):
    g = df.groupby("채널_표준", as_index=False).agg(
        클릭_ch=("클릭_ch", "sum"), 클릭_af=("클릭_af", "sum"),
    )
    g["갭"]   = g["클릭_ch"] - g["클릭_af"]
    g["갭%"]  = (g["갭"] / g["클릭_ch"] * 100).round(1)
    g["상태"] = g["갭%"].apply(
        lambda v: "🟢 양호" if v <= config.GAP_WARN_PCT else "🔴 요주의"
    )
    return g


def _gap_bar(gap):
    fig = go.Figure()
    fig.add_trace(go.Bar(name="매체 신고", x=gap["채널_표준"],
                         y=gap["클릭_ch"], marker_color="#616161"))
    fig.add_trace(go.Bar(name="AF 실측", x=gap["채널_표준"],
                         y=gap["클릭_af"], marker_color="#bdbdbd"))
    fig.update_layout(barmode="group", height=300, margin=dict(t=10, b=10),
                      legend=dict(orientation="h", y=1.05))
    st.plotly_chart(fig, use_container_width=True)


def _gap_table(gap):
    st.dataframe(
        gap[["채널_표준", "클릭_ch", "클릭_af", "갭", "갭%", "상태"]]
          .rename(columns={"채널_표준": "채널", "클릭_ch": "매체", "클릭_af": "AF"})
          .style.format({"매체": "{:,}", "AF": "{:,}",
                         "갭": "{:+,}", "갭%": "{:+.1f}%"}),
        use_container_width=True, hide_index=True,
    )
    st.caption("💡 갭이 클수록 어트리뷰션 손실 가능성 높음")


def _gap_daily(df):
    gd = df.groupby("일", as_index=False).agg(
        클릭_ch=("클릭_ch", "sum"), 클릭_af=("클릭_af", "sum"),
    )
    gd["갭%"] = ((gd["클릭_ch"] - gd["클릭_af"]) / gd["클릭_ch"] * 100).round(1)
    fig = px.area(gd, x="일", y="갭%",
                  labels={"갭%": "클릭 갭 (%)", "일": ""},
                  color_discrete_sequence=["#9e9e9e"])
    fig.update_layout(height=240, margin=dict(t=10, b=10))
    st.plotly_chart(fig, use_container_width=True)


def _raw_expander(df):
    with st.expander("🗂 조인된 원본 데이터 보기 / 다운로드"):
        st.dataframe(df, use_container_width=True, hide_index=True)
        d_min, d_max = str(df["일"].min()), str(df["일"].max())
        st.download_button(
            "📥 CSV 다운로드",
            data=df.to_csv(index=False).encode("utf-8-sig"),
            file_name=f"merged_{d_min}_{d_max}.csv",
            mime="text/csv",
        )
