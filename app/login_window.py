import sys
from pathlib import Path
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QColor, QPalette
from PyQt6.QtWidgets import (
    QApplication,
    QComboBox,
    QFormLayout,
    QFrame,
    QGraphicsDropShadowEffect,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from db.database import (
    get_security_question,
    login_user,
    register_user,
    reset_password,
)


def apply_light_palette(app: QApplication) -> None:
    """Ép bảng màu sáng cố định để tránh xung đột với Windows Dark Mode."""
    palette = QPalette()
    roles = {
        QPalette.ColorRole.Window: "#F4F7FA",
        QPalette.ColorRole.WindowText: "#0F172A",
        QPalette.ColorRole.Base: "#FFFFFF",
        QPalette.ColorRole.AlternateBase: "#F8FAFC",
        QPalette.ColorRole.ToolTipBase: "#FFFFFF",
        QPalette.ColorRole.ToolTipText: "#0F172A",
        QPalette.ColorRole.Text: "#0F172A",
        QPalette.ColorRole.Button: "#F1F5F9",
        QPalette.ColorRole.ButtonText: "#0F172A",
        QPalette.ColorRole.BrightText: "#FFFFFF",
        QPalette.ColorRole.Highlight: "#0D9488",
        QPalette.ColorRole.HighlightedText: "#FFFFFF",
    }
    for role, hex_color in roles.items():
        palette.setColor(role, QColor(hex_color))
    app.setPalette(palette)


def _apply_shadow(widget: QWidget, blur: int = 20, y_offset: int = 4) -> None:
    shadow = QGraphicsDropShadowEffect(widget)
    shadow.setBlurRadius(blur)
    shadow.setOffset(0, y_offset)
    shadow.setColor(QColor(15, 23, 42, 24))
    widget.setGraphicsEffect(shadow)


class LoginWindow(QWidget):
    """Cửa sổ đăng nhập, đăng ký và khôi phục mật khẩu."""

    login_success = pyqtSignal(dict)

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Cảnh Báo Đột Quỵ Người Trẻ - Đăng Nhập")
        self.setFixedSize(490, 570)
        self._build_ui()

    def _build_ui(self) -> None:
        self.setObjectName("LoginRoot")
        self.setStyleSheet("""
            QWidget#LoginRoot {
                background-color: #F4F7FA;
                font-family: 'Segoe UI';
                font-size: 13px;
                color: #0F172A;
            }
            QWidget#TabPage {
                background-color: #FFFFFF;
            }
            QLabel {
                background: transparent;
                border: none;
                color: #334155;
            }
            QFrame#BannerFrame {
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #0F172A, stop:0.55 #115E59, stop:1 #0369A1
                );
                border-radius: 14px;
            }
            QFrame#CardContainer {
                background-color: #FFFFFF;
                border: 1px solid #E2E8F0;
                border-radius: 14px;
            }
            QLineEdit, QComboBox, QSpinBox {
                padding: 7px 10px;
                border: 1px solid #CBD5E1;
                border-radius: 8px;
                background-color: #FFFFFF;
                color: #0F172A;
                min-height: 20px;
            }
            QLineEdit:focus, QComboBox:focus, QSpinBox:focus {
                border: 2px solid #0D9488;
            }
            QComboBox QAbstractItemView {
                background-color: #FFFFFF;
                color: #0F172A;
                border: 1px solid #CBD5E1;
                selection-background-color: #CCFBF1;
                selection-color: #0F766E;
                outline: 0;
            }
            QPushButton#PrimaryBtn {
                padding: 10px 16px;
                border-radius: 8px;
                font-weight: bold;
                font-size: 13px;
                color: #FFFFFF;
                border: none;
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #0D9488, stop:1 #0284C7
                );
            }
            QPushButton#PrimaryBtn:hover {
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #0F766E, stop:1 #0369A1
                );
            }
            QPushButton#OutlineBtn {
                padding: 8px 14px;
                border-radius: 8px;
                font-weight: bold;
                color: #0F766E;
                background-color: #F0FDFA;
                border: 1px solid #5EEAD4;
            }
            QPushButton#OutlineBtn:hover {
                background-color: #CCFBF1;
            }
            QTabWidget::pane {
                border: none;
                border-top: 1px solid #E2E8F0;
                background-color: #FFFFFF;
                padding-top: 12px;
            }
            QTabBar::tab {
                padding: 8px 14px;
                background: transparent;
                color: #64748B;
                font-weight: 600;
                border-bottom: 3px solid transparent;
                margin-right: 4px;
            }
            QTabBar::tab:hover {
                color: #0F172A;
            }
            QTabBar::tab:selected {
                color: #0F766E;
                font-weight: bold;
                background-color: #F0FDFA;
                border-top-left-radius: 8px;
                border-top-right-radius: 8px;
                border-bottom: 3px solid #0D9488;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(14)

        banner = QFrame()
        banner.setObjectName("BannerFrame")
        banner.setFixedHeight(92)
        b_lay = QVBoxLayout(banner)
        b_lay.setContentsMargins(18, 14, 18, 14)
        b_lay.setSpacing(4)

        title = QLabel("CẢNH BÁO ĐỘT QUỴ NGƯỜI TRẺ")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("font-size: 17px; font-weight: bold; color: #FFFFFF; letter-spacing: 0.5px;")

        subtitle = QLabel("Sàng lọc nguy cơ sớm tích hợp Học máy XGBoost")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle.setStyleSheet("font-size: 12px; color: #CCFBF1;")

        b_lay.addWidget(title)
        b_lay.addWidget(subtitle)
        _apply_shadow(banner, blur=18, y_offset=4)
        layout.addWidget(banner)

        card = QFrame()
        card.setObjectName("CardContainer")
        _apply_shadow(card, blur=22, y_offset=4)
        c_lay = QVBoxLayout(card)
        c_lay.setContentsMargins(18, 14, 18, 18)

        self.tabs = QTabWidget()
        self.tabs.tabBar().setUsesScrollButtons(False)
        self.tabs.addTab(self._build_login_tab(), "Đăng nhập")
        self.tabs.addTab(self._build_register_tab(), "Đăng ký")
        self.tabs.addTab(self._build_forgot_tab(), "Quên mật khẩu")
        c_lay.addWidget(self.tabs)
        layout.addWidget(card)

    def _make_primary_btn(self, text: str) -> QPushButton:
        btn = QPushButton(text)
        btn.setObjectName("PrimaryBtn")
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        return btn

    def _build_login_tab(self) -> QWidget:
        tab = QWidget()
        tab.setObjectName("TabPage")
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(4, 8, 4, 4)
        layout.setSpacing(14)

        intro = QLabel("Đăng nhập để theo dõi chỉ số sức khỏe và lịch sử nguy cơ.")
        intro.setWordWrap(True)
        intro.setStyleSheet("color: #64748B; font-size: 12px;")
        layout.addWidget(intro)

        form = QFormLayout()
        form.setSpacing(12)

        self.login_user_input = QLineEdit()
        self.login_user_input.setPlaceholderText("Nhập tên đăng nhập")

        self.login_pass_input = QLineEdit()
        self.login_pass_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.login_pass_input.setPlaceholderText("Nhập mật khẩu")

        self.login_user_input.returnPressed.connect(self._handle_login)
        self.login_pass_input.returnPressed.connect(self._handle_login)

        form.addRow("Tên đăng nhập:", self.login_user_input)
        form.addRow("Mật khẩu:", self.login_pass_input)
        layout.addLayout(form)

        btn_login = self._make_primary_btn("Đăng nhập vào hệ thống")
        btn_login.clicked.connect(self._handle_login)
        layout.addWidget(btn_login)
        layout.addStretch()
        return tab

    def _handle_login(self) -> None:
        username = self.login_user_input.text().strip()
        password = self.login_pass_input.text()
        if not username or not password:
            QMessageBox.warning(self, "Thiếu thông tin", "Vui lòng nhập đầy đủ tên đăng nhập và mật khẩu.")
            return

        try:
            user = login_user(username, password)
        except Exception as e:
            QMessageBox.critical(self, "Lỗi kết nối", f"Không thể kết nối CSDL MySQL:\n{e}")
            return

        if not user:
            QMessageBox.critical(self, "Thất bại", "Sai tên đăng nhập hoặc mật khẩu!")
            return

        self.login_success.emit(user)

    def _build_register_tab(self) -> QWidget:
        tab = QWidget()
        tab.setObjectName("TabPage")
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(4, 6, 4, 4)
        layout.setSpacing(10)

        form = QFormLayout()
        form.setSpacing(9)

        self.reg_user = QLineEdit()
        self.reg_user.setPlaceholderText("VD: quyhd25ds")
        self.reg_pass = QLineEdit()
        self.reg_pass.setEchoMode(QLineEdit.EchoMode.Password)
        self.reg_pass.setPlaceholderText("Nhập mật khẩu")
        self.reg_name = QLineEdit()
        self.reg_name.setPlaceholderText("VD: Hoàng Đức Quý")

        self.reg_birth = QSpinBox()
        self.reg_birth.setRange(1975, 2008)
        self.reg_birth.setValue(2004)

        self.reg_gender = QComboBox()
        self.reg_gender.addItem("Nam", 1)
        self.reg_gender.addItem("Nữ", 0)

        self.reg_ques = QComboBox()
        self.reg_ques.setEditable(True)
        self.reg_ques.addItems([
            "Quê quán của bạn là ở đâu?",
            "Tên trường cấp 3 của bạn là gì?",
            "Tên thú cưng đầu tiên của bạn là gì?",
        ])

        self.reg_ans = QLineEdit()
        self.reg_ans.setPlaceholderText("Dùng để khôi phục khi quên mật khẩu")

        form.addRow("Tên đăng nhập:", self.reg_user)
        form.addRow("Mật khẩu:", self.reg_pass)
        form.addRow("Họ và tên:", self.reg_name)
        form.addRow("Năm sinh:", self.reg_birth)
        form.addRow("Giới tính:", self.reg_gender)
        form.addRow("Câu hỏi bảo mật:", self.reg_ques)
        form.addRow("Câu trả lời:", self.reg_ans)
        layout.addLayout(form)

        btn_reg = self._make_primary_btn("Tạo tài khoản")
        btn_reg.clicked.connect(self._handle_register)
        layout.addWidget(btn_reg)
        layout.addStretch()
        return tab

    def _handle_register(self) -> None:
        if not all([
            self.reg_user.text().strip(),
            self.reg_pass.text(),
            self.reg_name.text().strip(),
            self.reg_ques.currentText().strip(),
            self.reg_ans.text().strip(),
        ]):
            QMessageBox.warning(self, "Thiếu thông tin", "Vui lòng điền đầy đủ tất cả các ô.")
            return

        try:
            ok, msg = register_user(
                username=self.reg_user.text(),
                password=self.reg_pass.text(),
                full_name=self.reg_name.text(),
                birth_year=self.reg_birth.value(),
                is_male=self.reg_gender.currentData(),
                security_ques=self.reg_ques.currentText(),
                security_ans=self.reg_ans.text(),
            )
        except Exception as e:
            QMessageBox.critical(self, "Lỗi kết nối", f"Không thể kết nối CSDL MySQL:\n{e}")
            return

        if ok:
            QMessageBox.information(self, "Thành công", msg)
            self.login_user_input.setText(self.reg_user.text().strip())
            self.login_pass_input.clear()
            self.tabs.setCurrentIndex(0)
        else:
            QMessageBox.warning(self, "Không thể đăng ký", msg)

    def _build_forgot_tab(self) -> QWidget:
        tab = QWidget()
        tab.setObjectName("TabPage")
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(4, 8, 4, 4)
        layout.setSpacing(12)

        form = QFormLayout()
        form.setSpacing(10)

        self.fg_user = QLineEdit()
        self.fg_user.setPlaceholderText("Nhập tên đăng nhập cần khôi phục")

        btn_find = QPushButton("Tìm câu hỏi bảo mật")
        btn_find.setObjectName("OutlineBtn")
        btn_find.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_find.clicked.connect(self._handle_find_question)

        self.fg_ques_label = QLabel("(Chưa tìm kiếm)")
        self.fg_ques_label.setWordWrap(True)
        self.fg_ques_label.setStyleSheet("color: #0F766E; font-weight: bold;")

        self.fg_ans = QLineEdit()
        self.fg_ans.setPlaceholderText("Nhập câu trả lời bảo mật")
        self.fg_new_pass = QLineEdit()
        self.fg_new_pass.setEchoMode(QLineEdit.EchoMode.Password)
        self.fg_new_pass.setPlaceholderText("Nhập mật khẩu mới")

        form.addRow("Tên đăng nhập:", self.fg_user)
        form.addRow("", btn_find)
        form.addRow("Câu hỏi của bạn:", self.fg_ques_label)
        form.addRow("Câu trả lời:", self.fg_ans)
        form.addRow("Mật khẩu mới:", self.fg_new_pass)
        layout.addLayout(form)

        btn_reset = self._make_primary_btn("Đặt lại mật khẩu")
        btn_reset.clicked.connect(self._handle_reset_password)
        layout.addWidget(btn_reset)
        layout.addStretch()
        return tab

    def _handle_find_question(self) -> None:
        username = self.fg_user.text().strip()
        if not username:
            QMessageBox.warning(self, "Thiếu thông tin", "Hãy nhập tên đăng nhập trước.")
            return
        try:
            ques = get_security_question(username)
        except Exception as e:
            QMessageBox.critical(self, "Lỗi kết nối", f"Không thể kết nối CSDL MySQL:\n{e}")
            return

        if not ques:
            self.fg_ques_label.setText("Không tìm thấy tài khoản này!")
        else:
            self.fg_ques_label.setText(ques)

    def _handle_reset_password(self) -> None:
        username = self.fg_user.text().strip()
        ans = self.fg_ans.text().strip()
        new_pass = self.fg_new_pass.text()
        if not all([username, ans, new_pass]):
            QMessageBox.warning(self, "Thiếu thông tin", "Vui lòng nhập đầy đủ thông tin.")
            return

        try:
            ok, msg = reset_password(username, ans, new_pass)
        except Exception as e:
            QMessageBox.critical(self, "Lỗi kết nối", f"Không thể kết nối CSDL MySQL:\n{e}")
            return

        if ok:
            QMessageBox.information(self, "Thành công", msg)
            self.login_user_input.setText(username)
            self.login_pass_input.clear()
            self.tabs.setCurrentIndex(0)
        else:
            QMessageBox.warning(self, "Thất bại", msg)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    apply_light_palette(app)
    win = LoginWindow()
    win.login_success.connect(
        lambda u: QMessageBox.information(win, "Đăng nhập thành công", f"Xin chào {u['full_name']}!")
    )
    win.show()
    sys.exit(app.exec())
