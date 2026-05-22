"""
app.py — 마케팅 성과 대시보드 (클라우드 배포용)

새 탭 추가:
  1. views/새탭.py 생성, def render(df, target_roas): 작성
  2. TAB_REGISTRY에 한 줄 추가
"""
from __future__ import annotations
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).parent))

from auth import check_password
from loader import load_folder, load_uploaded
from transform import join
from config import DEFAULT_TARGET_ROAS
from views import overview, channel, campaign, creative, attribution

# ── 탭 레지스트리 ─────────────────────────────────────────────────────────────
TAB_REGISTRY = [
    ("📊 개요",        overview.render),
    ("📢 채널",        channel.render),
    ("🎯 캠페인",      campaign.render),
    ("🎨 소재",        creative.render),
    ("⚠️ 어트리뷰션",  attribution.render),
]

DATA_DIR = Path(__file__).parent / "data"

# ── 페이지 설정 ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="마케팅 성과 대시보드",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── 비밀번호 인증 ─────────────────────────────────────────────────────────────
if not check_password():
    st.stop()

# ── 캐시 헬퍼 ────────────────────────────────────────────────────────────────
@st.cache_data(show_spinner="📂 데이터 로드 중...")
def _load_local(_sig: tuple):
    return load_folder(DATA_DIR)

def _folder_sig() -> tuple:
    if not DATA_DIR.exists():
        return ()
    return tuple(sorted(
        (f.name, f.stat().st_mtime)
        for f in DATA_DIR.iterdir() if f.suffix == ".csv"
    ))

# ── 사이드바 ──────────────────────────────────────────────────────────────────
with st.sidebar:
    st.title("📊 마케팅 대시보드")

    # ── 파일 업로드 ──────────────────────────────────────────────────────────
    with st.expander("📁 데이터 업로드", expanded=False):
        st.caption("여러 날짜 파일을 동시에 업로드할 수 있습니다.")
        ch_files = st.file_uploader(
            "채널 CSV (YYYY-MM-DD_channel.csv)",
            accept_multiple_files=True, type="csv", key="ch_up",
        )
        af_files = st.file_uploader(
            "AppsFlyer CSV (YYYY-MM-DD_appsflyer.csv)",
            accept_multiple_files=True, type="csv", key="af_up",
        )

    # 데이터 소스 결정
    if ch_files or af_files:
        raw = load_uploaded(ch_files, af_files)
        source_label = f"업로드 파일 {len(raw.sources)}개"
    else:
        raw = _load_local(_folder_sig())
        source_label = f"샘플 데이터 {len(raw.sources)}개"

    if not raw.sources:
        st.error("데이터가 없습니다. 파일을 업로드해 주세요.")
        st.stop()

    merged = join(raw.channel, raw.appsflyer)

    st.caption(source_label)

    # ── 필터 ─────────────────────────────────────────────────────────────────
    st.divider()
    all_dates = sorted(merged["일"].unique())
    d_min, d_max = all_dates[0], all_dates[-1]
    if len(all_dates) > 1:
        date_range = st.date_input("📅 날짜 범위", (d_min, d_max),
                                    min_value=d_min, max_value=d_max)
        if isinstance(date_range, tuple) and len(date_range) == 2:
            d_min, d_max = date_range
    else:
        st.caption(f"📅 {d_min}")

    all_ch = sorted(merged["채널_표준"].unique())
    sel_ch = st.multiselect("📢 채널", all_ch, default=all_ch)

    sel_cls = None
    if "채널분류" in merged.columns:
        all_cls = sorted(merged["채널분류"].dropna().unique())
        sel_cls = st.multiselect("🏷 채널분류", all_cls, default=all_cls)

    sel_obj = None
    if "캠페인목적" in merged.columns:
        all_obj = sorted(merged["캠페인목적"].dropna().unique())
        sel_obj = st.multiselect("🎯 캠페인목적", all_obj, default=all_obj)

    all_cmp = sorted(merged["캠페인"].dropna().unique())
    sel_cmp = st.multiselect("📋 캠페인", all_cmp, default=all_cmp)

    st.divider()
    target_roas = st.number_input(
        "🎯 목표 ROAS", min_value=0.0, max_value=100.0,
        value=DEFAULT_TARGET_ROAS, step=0.5,
        help="모든 ROAS 차트에 기준선으로 표시됩니다",
    )

    st.divider()
    if st.button("🔄 캐시 새로고침"):
        st.cache_data.clear()
        st.rerun()

# ── 필터 적용 ────────────────────────────────────────────────────────────────
mask = (
    merged["일"].between(d_min, d_max)
    & merged["채널_표준"].isin(sel_ch)
    & merged["캠페인"].isin(sel_cmp)
)
if sel_cls is not None:
    mask &= merged["채널분류"].isin(sel_cls)
if sel_obj is not None:
    mask &= merged["캠페인목적"].isin(sel_obj)

df = merged[mask].copy()

# ── 헤더 ─────────────────────────────────────────────────────────────────────
days = df["일"].nunique()
st.title("📊 마케팅 성과 대시보드")
st.caption(
    f"기간: **{d_min}** {'~ **' + str(d_max) + '**' if d_min != d_max else ''} "
    f"({days}일) · 채널: {', '.join(sel_ch)} · 행: {len(df):,}"
)

if df.empty:
    st.warning("선택한 필터에 해당하는 데이터가 없습니다.")
    st.stop()

# ── 탭 렌더링 ────────────────────────────────────────────────────────────────
tabs = st.tabs([name for name, _ in TAB_REGISTRY])
for tab, (_, render_fn) in zip(tabs, TAB_REGISTRY):
    with tab:
        render_fn(df, target_roas)

st.caption("📁 사이드바에서 CSV 업로드 · `data/` 샘플 데이터 기본 제공")
