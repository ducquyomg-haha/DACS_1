import sys
from pathlib import Path
from PyQt6.QtWidgets import QApplication

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.login_window import LoginWindow, apply_light_palette
from app.main_window import MainWindow


class AppController:
    """Điều phối luồng Đăng nhập <-> Cửa sổ chính."""

    def __init__(self) -> None:
        self.login_win: LoginWindow | None = None
        self.main_win: MainWindow | None = None

    def show_login(self) -> None:
        if self.main_win is not None:
            self.main_win.close()
            self.main_win = None

        self.login_win = LoginWindow()
        self.login_win.login_success.connect(self.show_main)
        self.login_win.show()

    def show_main(self, user: dict) -> None:
        if self.login_win is not None:
            self.login_win.close()
            self.login_win = None

        self.main_win = MainWindow(user)
        self.main_win.logout_requested.connect(self.show_login)
        self.main_win.show()


def main() -> None:
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    apply_light_palette(app)
    controller = AppController()
    controller.show_login()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
