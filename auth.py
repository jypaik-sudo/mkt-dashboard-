"""auth.py — st.secrets 기반 비밀번호 게이트"""
import streamlit as st


def check_password() -> bool:
    """
    True  → 접근 허용
    False → 로그인 화면 표시 후 st.stop() 대신 app.py에서 처리
    - secrets.toml에 ACCESS_PASSWORD 없으면 로컬 개발로 간주 → 즉시 통과
    """
    # 로컬 개발 모드 (secrets 미설정)
    try:
        correct = st.secrets["ACCESS_PASSWORD"]
    except (KeyError, FileNotFoundError):
        return True

    # 이미 인증됨
    if st.session_state.get("_auth_ok"):
        return True

    # ── 로그인 UI ────────────────────────────────────────────────────────────
    _login_page(correct)
    return False


def _login_page(correct: str) -> None:
    st.markdown(
        """
        <style>
        .login-wrap{max-width:360px;margin:100px auto 0;padding:40px;
          background:#fff;border:1px solid #e8e8e8;border-radius:16px;
          box-shadow:0 4px 24px rgba(0,0,0,.06)}
        .login-wrap h2{font-size:20px;margin-bottom:4px;color:#212121}
        .login-wrap p{font-size:13px;color:#9e9e9e;margin-bottom:24px}
        </style>
        <div class="login-wrap">
          <h2>📊 마케팅 성과 대시보드</h2>
          <p>접근 권한이 있는 분만 이용 가능합니다.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    # st.markdown 내부 폼은 Streamlit 위젯으로 대체
    col = st.columns([1, 2, 1])[1]
    with col:
        pw = st.text_input("비밀번호", type="password", label_visibility="collapsed",
                           placeholder="비밀번호 입력", key="_pw")
        if st.button("로그인", use_container_width=True, type="primary"):
            if pw == correct:
                st.session_state["_auth_ok"] = True
                st.rerun()
            else:
                st.error("비밀번호가 올바르지 않습니다.")
