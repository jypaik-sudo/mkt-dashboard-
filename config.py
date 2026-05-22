"""config.py — 색상·임계값·기본값"""
# ── 색상 ─────────────────────────────────────────────────────────────────────
COLOR_COST    = "#E53935"
COLOR_ROAS    = "#E53935"
COLOR_REVENUE = "#616161"
COLOR_TARGET  = "#bdbdbd"

COLORS_CH: dict[str, str] = {
    "구글":  "#424242",
    "메타":  "#9e9e9e",
    "네이버": "#bdbdbd",
    "기타":  "#757575",
}
COLORS_FMT: dict[str, str] = {
    "VID": "#424242",
    "IMG": "#757575",
    "CRS": "#9e9e9e",
    "TXT": "#bdbdbd",
}
COLOR_SEQ = ["#424242", "#757575", "#9e9e9e", "#bdbdbd", "#212121"]

# ── 임계값 ────────────────────────────────────────────────────────────────────
ROAS_EXCELLENT: float = 30.0
ROAS_GOOD:      float = 10.0
GAP_WARN_PCT:   float = 15.0
CREATIVE_MIN_CLICKS: int = 10   # 소재 산점도 최소 클릭 (단일일 기준 완화)

# ── 기본값 ────────────────────────────────────────────────────────────────────
DEFAULT_TARGET_ROAS: float = 10.0
