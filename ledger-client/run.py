from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from PySide6.QtWidgets import QApplication

from app.build_flags import ENABLE_MOCK_TRANSPORT
from app.store import AppStore
from app.ui.main_window import MainWindow
from app.ui.theme import apply_theme


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Meshtastic Python UI Client")
    parser.add_argument(
        "--mock",
        action="store_true",
        help="Meshtastic 実機なしでモックUIを起動する",
    )
    return parser


def main() -> int:
    args = build_arg_parser().parse_args()
    if args.mock and not ENABLE_MOCK_TRANSPORT:
        print('Mock transport is disabled by build flags.', file=sys.stderr)
        return 2

    app = QApplication(sys.argv)
    app.setApplicationName("Meshtastic Python UI")
    apply_theme(app)

    store = AppStore()
    window = MainWindow(store=store, use_mock=args.mock)
    window.resize(1200, 820)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
