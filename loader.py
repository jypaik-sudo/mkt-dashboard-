"""
loader.py — 로컬 폴더 + Streamlit 업로드 파일 지원
"""
from __future__ import annotations

import io
import re
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

CHANNEL_MAP = {
    "googleadwords_int": "구글",
    "Facebook Ads":      "메타",
    "facebook":          "메타",
    "naver_search":      "네이버",
    "구글":   "구글",
    "메타":   "메타",
    "네이버": "네이버",
}

# 파일명 패턴: YYYY-MM-DD_channel.csv / YYYY-MM-DD_appsflyer*.csv
_CH_PAT = re.compile(r"\d{4}-\d{2}-\d{2}_channel\.csv$", re.I)
_AF_PAT = re.compile(r"\d{4}-\d{2}-\d{2}_appsflyer.*\.csv$", re.I)


@dataclass
class LoadedData:
    channel:   pd.DataFrame
    appsflyer: pd.DataFrame
    sources:   list[str] = field(default_factory=list)


# ── 공통 파서 ─────────────────────────────────────────────────────────────────
def _norm_ch(name) -> str:
    if pd.isna(name):
        return "기타"
    return CHANNEL_MAP.get(str(name).strip(), str(name).strip())


def _parse_channel(dfs: list[pd.DataFrame]) -> pd.DataFrame:
    df = pd.concat(dfs, ignore_index=True)
    df["일"] = pd.to_datetime(df["일"]).dt.date
    df["채널_표준"] = df["채널"].apply(_norm_ch)
    for col in ["노출", "클릭", "비용", "회원가입", "구매", "구매매출"]:
        if col in df.columns:
            dt = "float64" if col in ("비용", "구매매출") else "int64"
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0).astype(dt)
    return df


def _parse_appsflyer(dfs: list[pd.DataFrame]) -> pd.DataFrame:
    df = pd.concat(dfs, ignore_index=True)
    df["일"] = pd.to_datetime(df["일"]).dt.date
    df["채널_표준"] = df["미디어소스"].apply(_norm_ch)
    for col in ["클릭", "회원가입", "구매", "구매매출"]:
        if col in df.columns:
            dt = "float64" if col == "구매매출" else "int64"
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0).astype(dt)
    return df


# ── CSV 읽기 ──────────────────────────────────────────────────────────────────
def _read_path(path: Path) -> pd.DataFrame:
    for enc in ("utf-8-sig", "utf-8", "cp949"):
        try:
            return pd.read_csv(path, encoding=enc)
        except UnicodeDecodeError:
            continue
    raise RuntimeError(f"인코딩 감지 실패: {path}")


def _read_bytes(data: bytes) -> pd.DataFrame:
    for enc in ("utf-8-sig", "utf-8", "cp949"):
        try:
            return pd.read_csv(io.BytesIO(data), encoding=enc)
        except UnicodeDecodeError:
            continue
    raise RuntimeError("인코딩 감지 실패 (업로드 파일)")


# ── 로컬 폴더 로드 ────────────────────────────────────────────────────────────
def load_folder(data_dir: str | Path) -> LoadedData:
    data_dir = Path(data_dir)
    if not data_dir.exists():
        return LoadedData(pd.DataFrame(), pd.DataFrame(), [])

    ch_files = sorted(f for f in data_dir.iterdir() if _CH_PAT.search(f.name))
    af_files = sorted(f for f in data_dir.iterdir() if _AF_PAT.search(f.name))

    sources   = [f.name for f in ch_files + af_files]
    channel   = _parse_channel([_read_path(f) for f in ch_files]) if ch_files else pd.DataFrame()
    appsflyer = _parse_appsflyer([_read_path(f) for f in af_files]) if af_files else pd.DataFrame()
    return LoadedData(channel=channel, appsflyer=appsflyer, sources=sources)


# ── 업로드 파일 로드 (Streamlit UploadedFile) ─────────────────────────────────
def load_uploaded(ch_files, af_files) -> LoadedData:
    """
    ch_files, af_files : List[streamlit.UploadedFile]
    파일명이 _channel / _appsflyer 패턴인지 묻지 않고 순서대로 처리.
    """
    def _read(f) -> pd.DataFrame:
        return _read_bytes(f.read())

    ch_dfs = [_read(f) for f in ch_files] if ch_files else []
    af_dfs = [_read(f) for f in af_files] if af_files else []

    sources   = [f.name for f in (ch_files or []) + (af_files or [])]
    channel   = _parse_channel(ch_dfs)   if ch_dfs else pd.DataFrame()
    appsflyer = _parse_appsflyer(af_dfs) if af_dfs else pd.DataFrame()
    return LoadedData(channel=channel, appsflyer=appsflyer, sources=sources)
