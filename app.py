"""
Root entry point for FinAxis Pro. Works in all three modes:

  1. streamlit run app.py        (this is what Streamlit Community Cloud does)
  2. python app.py               (launches the Streamlit server itself)
  3. uv run finaxis-pro          (packaged CLI)

When executed *by* Streamlit (mode 1), a runtime already exists, so we must
NOT start a server — we register the multipage navigation instead.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).parent
PKG = ROOT / "src" / "finaxis_pro"
# Pages import `from utils import ...`; make that resolvable regardless of cwd.
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(PKG))


def _inside_streamlit() -> bool:
    try:
        from streamlit.runtime.scriptrunner import get_script_run_ctx
        return get_script_run_ctx() is not None
    except Exception:
        return False


if _inside_streamlit():
    import streamlit as st

    P = PKG / "pages"
    nav = st.navigation([
        st.Page(str(PKG / "Dashboard.py"), title="Dashboard", icon="🌐", default=True),
        st.Page(str(P / "1_🔎_Analyzer.py"), title="Analyzer", icon="🔎"),
        st.Page(str(P / "2_💼_Portfolio.py"), title="Portfolio", icon="💼"),
        st.Page(str(P / "3_🧪_Quant_Lab.py"), title="Quant Lab", icon="🧪"),
        st.Page(str(P / "4_📊_Financials.py"), title="Financials", icon="📊"),
        st.Page(str(P / "5_🏦_Economy.py"), title="Economy", icon="🏦"),
        st.Page(str(P / "6_📰_News.py"), title="News", icon="📰"),
        st.Page(str(P / "7_📄_Reports.py"), title="Reports", icon="📄"),
        st.Page(str(P / "8_⚙️_Settings.py"), title="Settings", icon="⚙️"),
    ])
    nav.run()
elif __name__ == "__main__":
    from finaxis_pro.cli import main
    main()
