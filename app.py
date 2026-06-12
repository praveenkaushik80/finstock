"""
Root launcher for FinAxis Pro.

Run the full multi-page app with either of:

    uv run python app.py
    uv run finaxis-pro

(Equivalent to: uv run streamlit run src/finaxis_pro/Dashboard.py)
Note: don't use `streamlit run app.py` — Streamlit would look for the
pages/ folder next to this file and the sidebar pages live next to
Dashboard.py inside the package.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

from finaxis_pro.cli import main

if __name__ == "__main__":
    main()
