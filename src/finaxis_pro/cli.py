"""Console entry point: `finaxis-pro` launches the Streamlit terminal."""
import sys
from pathlib import Path

THEME_FLAGS = [
    "--theme.base", "dark",
    "--theme.primaryColor", "#6366f1",
    "--theme.backgroundColor", "#0b0f1a",
    "--theme.secondaryBackgroundColor", "#141a2a",
    "--theme.textColor", "#e5e7eb",
    "--browser.gatherUsageStats", "false",
]


def main() -> None:
    from streamlit.web import cli as stcli

    app = Path(__file__).parent / "Dashboard.py"
    # pass through any extra user flags, e.g. `finaxis-pro --server.port 9000`
    sys.argv = ["streamlit", "run", str(app), *THEME_FLAGS, *sys.argv[1:]]
    sys.exit(stcli.main())


if __name__ == "__main__":
    main()
