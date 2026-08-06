import sys
import traceback
from PySide6.QtWidgets import QApplication, QMessageBox
from solarshare.ui import MainWindow


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("SolarShare")
    try:
        window = MainWindow()
        window.show()
        return app.exec()
    except Exception:
        QMessageBox.critical(None, "Erro ao iniciar", traceback.format_exc())
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
