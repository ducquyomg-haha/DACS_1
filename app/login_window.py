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
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QStackedWidget,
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
    """Cửa sổ đăng nhập, đăng ký và khôi phục mật khẩu dạng một thẻ hiện đại."""

    login_success = pyqtSignal(dict)

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Cảnh Báo Đột Quỵ Người Trẻ - Đăng Nhập")
        self.setFixedSize(460, 550)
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
            QWidget#StackPage {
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
            QFrame#DividerLine {
                background-color: #E2E8F0;
                border: none;
                max-height: 1px;
                min-height: 1px;
            }
            QLineEdit, QComboBox, QSpinBox {
                padding: 6px 10px;
                border: 1px solid #CBD5E1;
                border-radius: 8px;
                background-color: #FFFFFF;
                color: #0F172A;
                min-height: 18px;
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
                padding: 7px 12px;
                border-radius: 8px;
                font-weight: bold;
                color: #0F766E;
                background-color: #F0FDFA;
                border: 1px solid #5EEAD4;
            }
            QPushButton#OutlineBtn:hover {
                background-color: #CCFBF1;
            }
            QPushButton#LinkBtn {
                background: transparent;
                border: none;
                color: #0D9488;
                font-weight: bold;
                padding: 2px 4px;
            }
            QPushButton#LinkBtn:hover {
                color: #0F766E;
                text-decoration: underline;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(14)

        banner = QFrame()
        banner.setObjectName("BannerFrame")
        banner.setFixedHeight(88)
        b_lay = QVBoxLayout(banner)
        b_lay.setContentsMargins(18, 12, 18, 12)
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
        c_lay.setContentsMargins(22, 18, 22, 18)

        self.stack = QStackedWidget()
        self.stack.addWidget(self._build_login_page())     # 0: Đăng nhập
        self.stack.addWidget(self._build_register_page())  # 1: Đăng ký
        self.stack.addWidget(self._build_forgot_page())    # 2: Quên mật khẩu
        c_lay.addWidget(self.stack)
        layout.addWidget(card)

    def _make_primary_btn(self, text: str, min_height: int = 40) -> QPushButton:
        btn = QPushButton(text)
        btn.setObjectName("PrimaryBtn")
        btn.setMinimumHeight(min_height)
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        return btn

    def _make_link_btn(self, text: str) -> QPushButton:
        btn = QPushButton(text)
        btn.setObjectName("LinkBtn")
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        return btn

    def _make_divider(self) -> QFrame:
        line = QFrame()
        line.setObjectName("DividerLine")
        line.setFrameShape(QFrame.Shape.HLine)
        return line

    # ---------- TRANG 0: ĐĂNG NHẬP ----------
    def _build_login_page(self) -> QWidget:
        page = QWidget()
        page.setObjectName("StackPage")
        layout = QVBoxLayout(page)
        layout.setContentsMargins(2, 2, 2, 2)
        layout.setSpacing(10)

        heading = QLabel("Đăng nhập")
        heading.setStyleSheet("font-size: 16px; font-weight: bold; color: #0F172A;")
        layout.addWidget(heading)

        intro = QLabel("Đăng nhập để theo dõi chỉ số sức khỏe và lịch sử nguy cơ.")
        intro.setWordWrap(True)
        intro.setStyleSheet("color: #64748B; font-size: 12px; margin-bottom: 4px;")
        layout.addWidget(intro)

        lbl_u = QLabel("Tên đăng nhập")
        lbl_u.setStyleSheet("font-weight: 600; color: #334155;")
        self.login_user_input = QLineEdit()
        self.login_user_input.setPlaceholderText("Nhập tên đăng nhập")

        lbl_p = QLabel("Mật khẩu")
        lbl_p.setStyleSheet("font-weight: 600; color: #334155;")
        self.login_pass_input = QLineEdit()
        self.login_pass_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.login_pass_input.setPlaceholderText("Nhập mật khẩu")

        self.login_user_input.returnPressed.connect(self._handle_login)
        self.login_pass_input.returnPressed.connect(self._handle_login)

        layout.addWidget(lbl_u)
        layout.addWidget(self.login_user_input)
        layout.addWidget(lbl_p)
        layout.addWidget(self.login_pass_input)
        layout.addSpacing(4)

        btn_login = self._make_primary_btn("Đăng nhập vào hệ thống", min_height=42)
        btn_login.clicked.connect(self._handle_login)
        layout.addWidget(btn_login)

        layout.addSpacing(6)
        layout.addWidget(self._make_divider())
        layout.addSpacing(4)

        reg_row = QHBoxLayout()
        reg_row.setSpacing(2)
        reg_row.addStretch()
        lbl_no_acc = QLabel("Chưa có tài khoản?")
        lbl_no_acc.setStyleSheet("color: #64748B;")
        btn_go_register = self._make_link_btn("Đăng ký ngay")
        btn_go_register.clicked.connect(lambda: self.stack.setCurrentIndex(1))
        reg_row.addWidget(lbl_no_acc)
        reg_row.addWidget(btn_go_register)
        reg_row.addStretch()
        layout.addLayout(reg_row)

        forgot_row = QHBoxLayout()
        forgot_row.addStretch()
        btn_go_forgot = self._make_link_btn("Quên mật khẩu?")
        btn_go_forgot.clicked.connect(lambda: self.stack.setCurrentIndex(2))
        forgot_row.addWidget(btn_go_forgot)
        forgot_row.addStretch()
        layout.addLayout(forgot_row)

        layout.addStretch()
        return page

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

    # ---------- TRANG 1: ĐĂNG KÝ ----------
    def _build_register_page(self) -> QWidget:
        page = QWidget()
        page.setObjectName("StackPage")
        layout = QVBoxLayout(page)
        layout.setContentsMargins(2, 2, 2, 2)
        layout.setSpacing(8)

        heading = QLabel("Tạo tài khoản mới")
        heading.setStyleSheet("font-size: 16px; font-weight: bold; color: #0F172A; margin-bottom: 2px;")
        layout.addWidget(heading)

        form = QFormLayout()
        form.setSpacing(8)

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

        bg_row = QWidget()
        bg_row.setStyleSheet("background: transparent;")
        bg_lay = QHBoxLayout(bg_row)
        bg_lay.setContentsMargins(0, 0, 0, 0)
        bg_lay.setSpacing(8)
        bg_lay.addWidget(self.reg_birth, 1)
        lbl_g = QLabel("Giới tính:")
        bg_lay.addWidget(lbl_g)
        bg_lay.addWidget(self.reg_gender, 1)

        self.reg_ques = QComboBox()
        self.reg_ques.setEditable(True)
        self.reg_ques.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.reg_ques.setMinimumContentsLength(14)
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
        form.addRow("Năm sinh:", bg_row)
        form.addRow("Câu hỏi bảo mật:", self.reg_ques)
        form.addRow("Câu trả lời:", self.reg_ans)
        layout.addLayout(form)

        layout.addSpacing(4)
        btn_reg = self._make_primary_btn("Tạo tài khoản")
        btn_reg.clicked.connect(self._handle_register)
        layout.addWidget(btn_reg)

        back_row = QHBoxLayout()
        back_row.setSpacing(2)
        back_row.addStretch()
        lbl_has = QLabel("Đã có tài khoản?")
        lbl_has.setStyleSheet("color: #64748B;")
        btn_back = self._make_link_btn("← Quay lại đăng nhập")
        btn_back.clicked.connect(lambda: self.stack.setCurrentIndex(0))
        back_row.addWidget(lbl_has)
        back_row.addWidget(btn_back)
        back_row.addStretch()
        layout.addLayout(back_row)
        layout.addStretch()
        return page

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
            self.stack.setCurrentIndex(0)
        else:
            QMessageBox.warning(self, "Không thể đăng ký", msg)

    # ---------- TRANG 2: QUÊN MẬT KHẨU ----------
    def _build_forgot_page(self) -> QWidget:
        page = QWidget()
        page.setObjectName("StackPage")
        layout = QVBoxLayout(page)
        layout.setContentsMargins(2, 2, 2, 2)
        layout.setSpacing(10)

        heading = QLabel("Khôi phục mật khẩu")
        heading.setStyleSheet("font-size: 16px; font-weight: bold; color: #0F172A;")
        layout.addWidget(heading)

        lbl_u = QLabel("Tên đăng nhập")
        lbl_u.setStyleSheet("font-weight: 600; color: #334155;")
        layout.addWidget(lbl_u)

        find_row = QHBoxLayout()
        find_row.setSpacing(8)
        self.fg_user = QLineEdit()
        self.fg_user.setPlaceholderText("Nhập tên đăng nhập cần khôi phục")
        btn_find = QPushButton("Tìm câu hỏi")
        btn_find.setObjectName("OutlineBtn")
        btn_find.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_find.clicked.connect(self._handle_find_question)
        find_row.addWidget(self.fg_user, 1)
        find_row.addWidget(btn_find)
        layout.addLayout(find_row)

        ques_box = QFrame()
        ques_box.setObjectName("QuesBox")
        ques_box.setStyleSheet(
            "QFrame#QuesBox { background: #F0FDFA; border: 1px solid #99F6E4; border-radius: 8px; padding: 8px 10px; }"
        )
        qb_lay = QVBoxLayout(ques_box)
        qb_lay.setContentsMargins(0, 0, 0, 0)
        self.fg_ques_label = QLabel("(Nhập tên đăng nhập rồi bấm Tìm câu hỏi)")
        self.fg_ques_label.setWordWrap(True)
        self.fg_ques_label.setStyleSheet("color: #0F766E; font-weight: bold;")
        qb_lay.addWidget(self.fg_ques_label)
        layout.addWidget(ques_box)

        lbl_a = QLabel("Câu trả lời bảo mật")
        lbl_a.setStyleSheet("font-weight: 600; color: #334155;")
        self.fg_ans = QLineEdit()
        self.fg_ans.setPlaceholderText("Nhập câu trả lời bảo mật")

        lbl_np = QLabel("Mật khẩu mới")
        lbl_np.setStyleSheet("font-weight: 600; color: #334155;")
        self.fg_new_pass = QLineEdit()
        self.fg_new_pass.setEchoMode(QLineEdit.EchoMode.Password)
        self.fg_new_pass.setPlaceholderText("Nhập mật khẩu mới")

        layout.addWidget(lbl_a)
        layout.addWidget(self.fg_ans)
        layout.addWidget(lbl_np)
        layout.addWidget(self.fg_new_pass)
        layout.addSpacing(4)

        btn_reset = self._make_primary_btn("Đặt lại mật khẩu")
        btn_reset.clicked.connect(self._handle_reset_password)
        layout.addWidget(btn_reset)

        back_row = QHBoxLayout()
        back_row.addStretch()
        btn_back = self._make_link_btn("← Quay lại đăng nhập")
        btn_back.clicked.connect(lambda: self.stack.setCurrentIndex(0))
        back_row.addWidget(btn_back)
        back_row.addStretch()
        layout.addLayout(back_row)

        layout.addStretch()
        return page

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
            self.stack.setCurrentIndex(0)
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
