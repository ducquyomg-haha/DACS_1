from datetime import date
from pathlib import Path
import sys

import matplotlib

matplotlib.use("QtAgg")
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFormLayout,
    QFrame,
    QGraphicsDropShadowEffect,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSlider,
    QSpinBox,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from db.database import (
    checkin_this_week,
    delete_assessment,
    get_latest_assessment,
    get_user_history,
    get_weekly_streak,
    save_assessment_and_prediction,
)
from ml.predictor import StrokePredictor

# (nhãn hiển thị, màu chữ, màu nền, màu viền, màu thanh/highlight)
RISK_STYLES = {
    "THAP": ("Nguy cơ THẤP", "#047857", "#ECFDF5", "#6EE7B7", "#10B981"),
    "TRUNG_BINH": ("Nguy cơ TRUNG BÌNH", "#B45309", "#FFFBEB", "#FCD34D", "#F59E0B"),
    "CAO": ("Nguy cơ CAO", "#B91C1C", "#FEF2F2", "#FCA5A5", "#EF4444"),
    "Low": ("Thấp (Low)", "#047857", "#ECFDF5", "#6EE7B7", "#10B981"),
    "Moderate": ("Trung bình (Moderate)", "#B45309", "#FFFBEB", "#FCD34D", "#F59E0B"),
    "High": ("Cao (High)", "#B91C1C", "#FEF2F2", "#FCA5A5", "#EF4444"),
}

SMOKING_OPTIONS = [
    ("Chưa từng hút thuốc", 4),
    ("Đã bỏ thuốc lá", 3),
    ("Hút thỉnh thoảng", 2),
    ("Hút thuốc hằng ngày", 1),
]

ECIG_OPTIONS = [
    ("Chưa từng dùng vape / e-cig", 1),
    ("Đã ngừng sử dụng", 4),
    ("Dùng thỉnh thoảng", 3),
    ("Dùng hằng ngày", 2),
]

SMOKELESS_OPTIONS = [
    ("Không sử dụng", 3),
    ("Dùng thỉnh thoảng", 2),
    ("Dùng hằng ngày", 1),
]

GENHLTH_OPTIONS = [
    ("1 - Rất tốt", 1),
    ("2 - Tốt", 2),
    ("3 - Khá", 3),
    ("4 - Trung bình yếu", 4),
    ("5 - Kém", 5),
]

YES_NO_OPTIONS = [("Không", 0), ("Có", 1)]


def apply_shadow(widget: QWidget, blur: int = 16, y_offset: int = 3) -> None:
    shadow = QGraphicsDropShadowEffect(widget)
    shadow.setBlurRadius(blur)
    shadow.setOffset(0, y_offset)
    shadow.setColor(QColor(15, 23, 42, 20))
    widget.setGraphicsEffect(shadow)


def make_combo(items: list[tuple[str, int]], default_val: int | None = None) -> QComboBox:
    cb = QComboBox()
    cb.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
    cb.setMinimumContentsLength(14)
    for label, val in items:
        cb.addItem(label, val)
    if default_val is not None:
        set_combo_by_data(cb, default_val)
    return cb


def set_combo_by_data(cb: QComboBox, value) -> None:
    if value is None:
        return
    idx = cb.findData(int(value) if isinstance(value, (int, float)) else value)
    if idx >= 0:
        cb.setCurrentIndex(idx)


def make_kpi_card(title: str, value: str = "--", accent: str = "#0D9488") -> tuple[QFrame, QLabel]:
    card = QFrame()
    card.setObjectName("KpiCard")
    card.setStyleSheet(
        f"QFrame#KpiCard {{ background: #FFFFFF; border: 1px solid #E2E8F0; border-left: 4px solid {accent};"
        "border-radius: 10px; padding: 10px 12px; }}"
    )
    lay = QVBoxLayout(card)
    lay.setSpacing(4)
    lbl_title = QLabel(title)
    lbl_title.setStyleSheet("color: #64748B; font-size: 12px; font-weight: 600;")
    lbl_val = QLabel(value)
    lbl_val.setStyleSheet(f"color: {accent}; font-size: 19px; font-weight: bold;")
    lay.addWidget(lbl_title)
    lay.addWidget(lbl_val)
    apply_shadow(card, blur=12, y_offset=2)
    return card, lbl_val


def style_matplotlib_axes(ax) -> None:
    ax.set_facecolor("#FFFFFF")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#CBD5E1")
    ax.spines["bottom"].set_color("#CBD5E1")
    ax.tick_params(colors="#475569", labelsize=9)


class MainWindow(QMainWindow):
    """Cửa sổ chính của ứng dụng Cảnh báo đột quỵ ở người trẻ."""

    logout_requested = pyqtSignal()

    def __init__(self, user: dict) -> None:
        super().__init__()
        self.user = user
        self.predictor = StrokePredictor()
        self.whatif_baseline: dict = {}
        self._updating_whatif = False

        self.setWindowTitle("Hệ Thống Cảnh Báo Đột Quỵ Ở Người Trẻ (XGBoost + MySQL)")
        self.setMinimumSize(1140, 760)
        self._apply_global_style()
        self._build_ui()

        self._load_history_and_chart()
        self._load_whatif_initial_baseline()
        self._refresh_weekly_checkin_tab()

    def _apply_global_style(self) -> None:
        self.setStyleSheet("""
            QMainWindow, QWidget#CentralRoot, QWidget#TabContainer, QWidget#ScrollHost, QWidget#InlineRow {
                font-family: 'Segoe UI';
                font-size: 13px;
                background-color: #F4F7FA;
                color: #0F172A;
            }
            QLabel {
                color: #1E293B;
                background: transparent;
                border: none;
            }
            QFrame#HeaderBar {
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #0F172A, stop:0.55 #115E59, stop:1 #0369A1
                );
                border-radius: 12px;
            }
            QFrame#CardSurface {
                background-color: #FFFFFF;
                border: 1px solid #E2E8F0;
                border-radius: 12px;
            }
            QGroupBox {
                font-weight: bold;
                font-size: 13px;
                color: #0F766E;
                background-color: #FFFFFF;
                border: 1px solid #E2E8F0;
                border-radius: 12px;
                margin-top: 12px;
                padding: 16px 14px 12px 14px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 14px;
                padding: 0 8px;
                background-color: #FFFFFF;
                color: #0F766E;
            }
            QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox, QTextEdit {
                padding: 6px 10px;
                border: 1px solid #CBD5E1;
                border-radius: 8px;
                background-color: #FFFFFF;
                color: #0F172A;
                selection-background-color: #0D9488;
            }
            QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus, QTextEdit:focus {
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
            QCheckBox {
                spacing: 8px;
                color: #1E293B;
                background: transparent;
            }
            QCheckBox::indicator {
                width: 17px;
                height: 17px;
                border-radius: 4px;
                border: 1px solid #94A3B8;
                background: #FFFFFF;
            }
            QCheckBox::indicator:checked {
                background-color: #0D9488;
                border: 1px solid #0D9488;
            }
            QPushButton#PrimaryBtn {
                padding: 9px 16px;
                border-radius: 8px;
                font-weight: bold;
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
            QPushButton#SecondaryBtn {
                padding: 8px 14px;
                border-radius: 8px;
                font-weight: bold;
                background-color: #F1F5F9;
                color: #334155;
                border: 1px solid #CBD5E1;
            }
            QPushButton#SecondaryBtn:hover {
                background-color: #E2E8F0;
            }
            QPushButton#TealBtn {
                padding: 9px 14px;
                border-radius: 8px;
                font-weight: bold;
                background-color: #0F766E;
                color: #FFFFFF;
                border: none;
            }
            QPushButton#TealBtn:hover {
                background-color: #115E59;
            }
            QPushButton#DangerBtn {
                padding: 8px 14px;
                border-radius: 8px;
                font-weight: bold;
                background-color: #EF4444;
                color: #FFFFFF;
                border: none;
            }
            QPushButton#DangerBtn:hover {
                background-color: #DC2626;
            }
            QPushButton#CheckinBtn {
                padding: 9px 18px;
                border-radius: 8px;
                font-weight: bold;
                border: none;
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #EA580C, stop:1 #F59E0B
                );
                color: #FFFFFF;
            }
            QPushButton#CheckinBtn:hover {
                background-color: #C2410C;
            }
            QPushButton#CheckinDoneBtn {
                padding: 9px 18px;
                border-radius: 8px;
                font-weight: bold;
                border: none;
                background-color: #10B981;
                color: #FFFFFF;
            }
            QTabWidget::pane {
                border: 1px solid #E2E8F0;
                border-radius: 12px;
                background-color: #F4F7FA;
                padding: 6px;
            }
            QTabBar::tab {
                padding: 9px 14px;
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
                background-color: #F0FDFA;
                color: #0F766E;
                font-weight: bold;
                border-top-left-radius: 8px;
                border-top-right-radius: 8px;
                border-bottom: 3px solid #0D9488;
            }
            QSlider::groove:horizontal {
                height: 6px;
                background: #E2E8F0;
                border-radius: 3px;
            }
            QSlider::sub-page:horizontal {
                background: #0D9488;
                border-radius: 3px;
            }
            QSlider::handle:horizontal {
                background: #FFFFFF;
                border: 2px solid #0D9488;
                width: 16px;
                height: 16px;
                margin: -6px 0;
                border-radius: 9px;
            }
            QTableWidget {
                background-color: #FFFFFF;
                alternate-background-color: #F8FAFC;
                color: #0F172A;
                border: 1px solid #E2E8F0;
                border-radius: 8px;
                gridline-color: #F1F5F9;
                selection-background-color: #E0F2FE;
                selection-color: #0F172A;
            }
            QTableWidget::item {
                color: #0F172A;
                padding: 4px 6px;
            }
            QTableWidget::item:selected {
                background-color: #E0F2FE;
                color: #0F172A;
            }
            QHeaderView::section {
                background-color: #F1F5F9;
                color: #334155;
                padding: 8px 6px;
                font-weight: bold;
                border: none;
                border-bottom: 1px solid #CBD5E1;
            }
            QScrollBar:vertical {
                background: transparent;
                width: 8px;
                margin: 4px 0;
            }
            QScrollBar::handle:vertical {
                background: #CBD5E1;
                border-radius: 4px;
                min-height: 24px;
            }
            QScrollBar::handle:vertical:hover {
                background: #94A3B8;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0px;
            }
        """)

    def _build_ui(self) -> None:
        central = QWidget()
        central.setObjectName("CentralRoot")
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(16, 14, 16, 14)
        root.setSpacing(12)

        # ---------- HEADER BAR ----------
        header = QFrame()
        header.setObjectName("HeaderBar")
        header.setFixedHeight(68)
        h_lay = QHBoxLayout(header)
        h_lay.setContentsMargins(20, 10, 20, 10)

        title_col = QVBoxLayout()
        title_col.setSpacing(2)
        lbl_app = QLabel("CẢNH BÁO ĐỘT QUỴ Ở NGƯỜI TRẺ")
        lbl_app.setStyleSheet("font-size: 16px; font-weight: bold; color: #FFFFFF; letter-spacing: 0.4px;")
        lbl_sub = QLabel("Hệ thống sàng lọc sớm • Mô hình XGBoost & CSDL MySQL")
        lbl_sub.setStyleSheet("font-size: 11px; color: #CCFBF1;")
        title_col.addWidget(lbl_app)
        title_col.addWidget(lbl_sub)

        self.header_streak_lbl = QLabel("🔥 Chuỗi điểm danh: 0 tuần")
        self.header_streak_lbl.setStyleSheet(
            "background: #FFF7ED; color: #C2410C; border: 1px solid #FDBA74;"
            "border-radius: 14px; padding: 5px 14px; font-weight: bold; font-size: 12px;"
        )

        lbl_user = QLabel(f"👤 {self.user.get('full_name', self.user['username'])}")
        lbl_user.setStyleSheet(
            "background: rgba(255, 255, 255, 0.16); color: #FFFFFF;"
            "border-radius: 14px; padding: 5px 14px; font-weight: 600; font-size: 12px;"
        )

        btn_logout = QPushButton("Đăng xuất")
        btn_logout.setObjectName("DangerBtn")
        btn_logout.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_logout.clicked.connect(self.logout_requested.emit)

        h_lay.addLayout(title_col)
        h_lay.addStretch()
        h_lay.addWidget(self.header_streak_lbl)
        h_lay.addSpacing(8)
        h_lay.addWidget(lbl_user)
        h_lay.addSpacing(8)
        h_lay.addWidget(btn_logout)
        apply_shadow(header, blur=16, y_offset=3)
        root.addWidget(header)

        # ---------- 4 MAIN TABS ----------
        self.tabs = QTabWidget()
        self.tabs.addTab(self._build_predict_tab(), "1. Kiểm tra nguy cơ")
        self.tabs.addTab(self._build_whatif_tab(), "2. Mô phỏng What-If")
        self.tabs.addTab(self._build_history_tab(), "3. Thống kê && Biểu đồ")
        self.tabs.addTab(self._build_checkin_tab(), "4. Điểm danh tuần")
        root.addWidget(self.tabs)

    # =========================================================================
    # TAB 1: KIỂM TRA NGUY CƠ & LƯU VÀO MYSQL
    # =========================================================================
    def _build_predict_tab(self) -> QWidget:
        tab = QWidget()
        tab.setObjectName("TabContainer")
        main_lay = QHBoxLayout(tab)
        main_lay.setContentsMargins(8, 8, 8, 8)
        splitter = QSplitter(Qt.Orientation.Horizontal)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setStyleSheet("QScrollArea { border: none; background: transparent; }")
        form_host = QWidget()
        form_host.setObjectName("ScrollHost")
        form_lay = QVBoxLayout(form_host)
        form_lay.setContentsMargins(2, 0, 10, 4)
        form_lay.setSpacing(10)

        # Nhóm 1: Thông tin cơ bản & Thể trạng
        g1 = QGroupBox("1. Nhân khẩu học && Thể trạng")
        f1 = QFormLayout(g1)
        f1.setSpacing(9)

        birth_year = self.user.get("birth_year") or 2000
        default_age = max(18, min(49, date.today().year - int(birth_year)))
        self.inp_age = QSpinBox()
        self.inp_age.setRange(18, 49)
        self.inp_age.setValue(default_age)

        self.inp_male = make_combo([("Nam", 1), ("Nữ", 0)], self.user.get("is_male", 1))

        self.inp_height = QDoubleSpinBox()
        self.inp_height.setRange(120.0, 220.0)
        self.inp_height.setValue(170.0)
        self.inp_height.setSuffix(" cm")

        self.inp_weight = QDoubleSpinBox()
        self.inp_weight.setRange(30.0, 180.0)
        self.inp_weight.setValue(65.0)
        self.inp_weight.setSuffix(" kg")

        self.inp_bmi = QDoubleSpinBox()
        self.inp_bmi.setRange(12.0, 70.0)
        self.inp_bmi.setDecimals(2)
        self._recalc_bmi()
        self.inp_height.valueChanged.connect(self._recalc_bmi)
        self.inp_weight.valueChanged.connect(self._recalc_bmi)

        hw_row = QWidget()
        hw_row.setObjectName("InlineRow")
        hw_row.setStyleSheet("background: transparent;")
        hw_lay = QHBoxLayout(hw_row)
        hw_lay.setContentsMargins(0, 0, 0, 0)
        hw_lay.addWidget(QLabel("Cao:"))
        hw_lay.addWidget(self.inp_height)
        hw_lay.addSpacing(8)
        hw_lay.addWidget(QLabel("Nặng:"))
        hw_lay.addWidget(self.inp_weight)

        self.inp_education = make_combo([
            ("Chưa đi học", 1),
            ("Tiểu học", 2),
            ("THCS (Cấp 2)", 3),
            ("Tốt nghiệp THPT", 4),
            ("Cao đẳng / Đang học ĐH", 5),
            ("Tốt nghiệp Đại học trở lên", 6),
        ], 6)

        self.inp_employment = make_combo([
            ("Đi làm hưởng lương", 1),
            ("Tự kinh doanh", 2),
            ("Thất nghiệp >= 1 năm", 3),
            ("Thất nghiệp < 1 năm", 4),
            ("Nội trợ", 5),
            ("Học sinh / Sinh viên", 6),
            ("Nghỉ hưu", 7),
            ("Không thể lao động", 8),
        ], 1)

        self.inp_income = make_combo([
            ("Mức 1 - Rất thấp", 1),
            ("Mức 2 - Thấp", 2),
            ("Mức 3 - Dưới trung bình", 3),
            ("Mức 4 - Trung bình thấp", 4),
            ("Mức 5 - Trung bình", 5),
            ("Mức 6 - Trung bình khá", 6),
            ("Mức 7 - Khá", 7),
            ("Mức 8 - Khá cao", 8),
            ("Mức 9 - Cao", 9),
            ("Mức 10 - Rất cao", 10),
            ("Mức 11 - Đặc biệt cao", 11),
        ], 6)

        f1.addRow("Tuổi (18 - 49):", self.inp_age)
        f1.addRow("Giới tính:", self.inp_male)
        f1.addRow("Chiều cao / Cân nặng:", hw_row)
        f1.addRow("Chỉ số BMI (tự tính / sửa):", self.inp_bmi)
        f1.addRow("Trình độ học vấn:", self.inp_education)
        f1.addRow("Nghề nghiệp / Việc làm:", self.inp_employment)
        f1.addRow("Mức thu nhập:", self.inp_income)
        form_lay.addWidget(g1)

        # Nhóm 2: Lối sống & Chất kích thích
        g2 = QGroupBox("2. Lối sống && Chất kích thích")
        f2 = QFormLayout(g2)
        f2.setSpacing(9)

        self.inp_exercise = make_combo([("Có tập thể dục (30 ngày qua)", 1), ("Không tập", 0)], 1)
        self.inp_smoking = make_combo(SMOKING_OPTIONS, 4)
        self.inp_ecig = make_combo(ECIG_OPTIONS, 1)
        self.inp_smokeless = make_combo(SMOKELESS_OPTIONS, 3)
        self.inp_binge = make_combo(YES_NO_OPTIONS, 0)

        self.inp_drinks_day = QDoubleSpinBox()
        self.inp_drinks_day.setRange(0.0, 5.0)
        self.inp_drinks_day.setSingleStep(0.1)
        self.inp_drinks_day.setDecimals(2)
        self.inp_drinks_day.setValue(0.0)

        f2.addRow("Vận động thể chất:", self.inp_exercise)
        f2.addRow("Hút thuốc lá:", self.inp_smoking)
        f2.addRow("Thuốc lá điện tử (Vape):", self.inp_ecig)
        f2.addRow("Thuốc lá không khói:", self.inp_smokeless)
        f2.addRow("Uống rượu bia quá độ theo đợt:", self.inp_binge)
        f2.addRow("Số lần uống rượu/ngày (TB):", self.inp_drinks_day)
        form_lay.addWidget(g2)

        # Nhóm 3: Sức khỏe tổng quát & Stress
        g3 = QGroupBox("3. Sức khỏe tổng quát, Stress && Y tế")
        f3 = QFormLayout(g3)
        f3.setSpacing(9)

        self.inp_genhlth = make_combo(GENHLTH_OPTIONS, 2)
        self.inp_phys_days = QSpinBox()
        self.inp_phys_days.setRange(0, 30)
        self.inp_phys_days.setValue(0)

        self.inp_ment_days = QSpinBox()
        self.inp_ment_days.setRange(0, 30)
        self.inp_ment_days.setValue(2)

        self.inp_diff_walk = make_combo(YES_NO_OPTIONS, 0)
        self.inp_checkup = make_combo([
            ("Trong vòng 1 năm qua", 1),
            ("1 - 2 năm trước", 2),
            ("2 - 5 năm trước", 3),
            ("Hơn 5 năm trước", 4),
            ("Chưa từng đi khám", 5),
        ], 1)
        self.inp_medcost = make_combo(YES_NO_OPTIONS, 0)

        f3.addRow("Tự đánh giá sức khỏe:", self.inp_genhlth)
        f3.addRow("Số ngày thể chất kém (30 ngày):", self.inp_phys_days)
        f3.addRow("Số ngày stress / tâm lý kém:", self.inp_ment_days)
        f3.addRow("Khó khăn đi bộ / leo cầu thang:", self.inp_diff_walk)
        f3.addRow("Lần khám sức khỏe gần nhất:", self.inp_checkup)
        f3.addRow("Từng thiếu tiền đi khám bệnh:", self.inp_medcost)
        form_lay.addWidget(g3)

        # Nhóm 4: Tiền sử bệnh lý nền
        g4 = QGroupBox("4. Tiền sử bệnh lý nền")
        g4_lay = QVBoxLayout(g4)
        chk_grid = QGridLayout()
        chk_grid.setVerticalSpacing(8)

        self.chk_heart_attack = QCheckBox("Từng bị nhồi máu cơ tim")
        self.chk_coronary = QCheckBox("Bệnh mạch vành / Đau thắt ngực")
        self.chk_kidney = QCheckBox("Bệnh thận mãn tính")
        self.chk_depression = QCheckBox("Rối loạn trầm cảm")
        self.chk_copd = QCheckBox("Bệnh phổi tắc nghẽn (COPD)")

        chk_grid.addWidget(self.chk_heart_attack, 0, 0)
        chk_grid.addWidget(self.chk_coronary, 0, 1)
        chk_grid.addWidget(self.chk_kidney, 1, 0)
        chk_grid.addWidget(self.chk_depression, 1, 1)
        chk_grid.addWidget(self.chk_copd, 2, 0)
        g4_lay.addLayout(chk_grid)

        diab_form = QFormLayout()
        self.inp_diabetes = make_combo([
            ("Không bị tiểu đường", 3),
            ("Tiền tiểu đường (ranh giới)", 4),
            ("Có bệnh tiểu đường", 1),
            ("Tiểu đường thai kỳ", 2),
        ], 3)
        diab_form.addRow("Tình trạng tiểu đường:", self.inp_diabetes)
        g4_lay.addLayout(diab_form)
        form_lay.addWidget(g4)

        form_lay.addStretch()
        scroll.setWidget(form_host)

        # --- Cột phải: Nút dự đoán & Khung kết quả ---
        right_panel = QFrame()
        right_panel.setObjectName("CardSurface")
        apply_shadow(right_panel, blur=18, y_offset=3)
        r_lay = QVBoxLayout(right_panel)
        r_lay.setContentsMargins(18, 18, 18, 18)
        r_lay.setSpacing(14)

        btn_predict = QPushButton("Phân tích nguy cơ && Lưu kết quả")
        btn_predict.setObjectName("PrimaryBtn")
        btn_predict.setMinimumHeight(46)
        btn_predict.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_predict.setStyleSheet("font-size: 14px;")
        btn_predict.clicked.connect(self._handle_predict_and_save)
        r_lay.addWidget(btn_predict)

        self.result_card = QFrame()
        self.result_card.setObjectName("ResultCard")
        self.result_card.setStyleSheet(
            "QFrame#ResultCard { background: #F8FAFC; border: 2px solid #E2E8F0; border-radius: 12px; padding: 14px; }"
        )
        rc_lay = QVBoxLayout(self.result_card)
        rc_lay.setSpacing(8)

        self.lbl_risk_score = QLabel("-- / 100")
        self.lbl_risk_score.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_risk_score.setStyleSheet("font-size: 32px; font-weight: bold; color: #334155;")

        self.lbl_risk_badge = QLabel("Chưa có kết quả phân tích")
        self.lbl_risk_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_risk_badge.setStyleSheet("font-size: 14px; font-weight: bold; color: #64748B;")

        self.risk_bar = QProgressBar()
        self.risk_bar.setRange(0, 100)
        self.risk_bar.setValue(0)
        self.risk_bar.setTextVisible(False)
        self.risk_bar.setFixedHeight(12)
        self.risk_bar.setStyleSheet(
            "QProgressBar { background: #E2E8F0; border: none; border-radius: 6px; }"
            "QProgressBar::chunk { background: #94A3B8; border-radius: 6px; }"
        )

        rc_lay.addWidget(self.lbl_risk_score)
        rc_lay.addWidget(self.lbl_risk_badge)
        rc_lay.addWidget(self.risk_bar)
        r_lay.addWidget(self.result_card)

        lbl_rec = QLabel("Nhận xét & Khuyến nghị từ hệ thống:")
        lbl_rec.setStyleSheet("font-weight: bold; color: #0F172A;")
        r_lay.addWidget(lbl_rec)

        self.txt_recommendation = QTextEdit()
        self.txt_recommendation.setReadOnly(True)
        self.txt_recommendation.setStyleSheet(
            "QTextEdit { background: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 8px; padding: 10px; }"
        )
        self.txt_recommendation.setPlaceholderText(
            "Điền các chỉ số bên trái rồi bấm 'Phân tích nguy cơ & Lưu kết quả' để nhận đánh giá từ mô hình XGBoost."
        )
        r_lay.addWidget(self.txt_recommendation)

        btn_to_whatif = QPushButton("Mô phỏng cải thiện (What-If) từ hồ sơ này →")
        btn_to_whatif.setObjectName("TealBtn")
        btn_to_whatif.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_to_whatif.clicked.connect(self._send_current_to_whatif)
        r_lay.addWidget(btn_to_whatif)

        splitter.addWidget(scroll)
        splitter.addWidget(right_panel)
        splitter.setSizes([700, 420])
        main_lay.addWidget(splitter)
        return tab

    def _recalc_bmi(self) -> None:
        h_m = self.inp_height.value() / 100.0
        if h_m > 0:
            bmi = self.inp_weight.value() / (h_m * h_m)
            self.inp_bmi.blockSignals(True)
            self.inp_bmi.setValue(round(bmi, 2))
            self.inp_bmi.blockSignals(False)

    def _collect_form_features(self) -> dict:
        return {
            "age": self.inp_age.value(),
            "is_male": self.inp_male.currentData(),
            "bmi": round(self.inp_bmi.value(), 2),
            "education": self.inp_education.currentData(),
            "employment": self.inp_employment.currentData(),
            "income": self.inp_income.currentData(),
            "exercise_30d": self.inp_exercise.currentData(),
            "smoking_status": self.inp_smoking.currentData(),
            "ecig_status": self.inp_ecig.currentData(),
            "smokeless_tobacco": self.inp_smokeless.currentData(),
            "binge_drinking": self.inp_binge.currentData(),
            "drinks_per_day": round(self.inp_drinks_day.value(), 2),
            "general_health": self.inp_genhlth.currentData(),
            "phys_bad_days": self.inp_phys_days.value(),
            "ment_bad_days": self.inp_ment_days.value(),
            "diff_walking": self.inp_diff_walk.currentData(),
            "last_checkup": self.inp_checkup.currentData(),
            "med_cost_barrier": self.inp_medcost.currentData(),
            "heart_attack": int(self.chk_heart_attack.isChecked()),
            "coronary_heart_disease": int(self.chk_coronary.isChecked()),
            "diabetes": self.inp_diabetes.currentData(),
            "kidney_disease": int(self.chk_kidney.isChecked()),
            "depression": int(self.chk_depression.isChecked()),
            "copd": int(self.chk_copd.isChecked()),
        }

    def _handle_predict_and_save(self) -> None:
        features = self._collect_form_features()
        result = self.predictor.predict(features)

        try:
            save_assessment_and_prediction(
                user_id=self.user["user_id"],
                features=features,
                risk_score=result["risk_score"],
                risk_level=result["risk_level"],
                recommendation=result["recommendation"],
            )
        except Exception as e:
            QMessageBox.critical(self, "Lỗi MySQL", f"Không thể lưu kết quả vào CSDL:\n{e}")
            return

        label, fg, bg, border, bar_color = RISK_STYLES[result["risk_level"]]
        self.result_card.setStyleSheet(
            f"QFrame#ResultCard {{ background: {bg}; border: 2px solid {border}; border-radius: 12px; padding: 14px; }}"
        )
        self.lbl_risk_score.setText(f"{result['risk_score']:.2f} / 100")
        self.lbl_risk_score.setStyleSheet(f"font-size: 32px; font-weight: bold; color: {fg};")
        self.lbl_risk_badge.setText(label)
        self.lbl_risk_badge.setStyleSheet(
            f"font-size: 14px; font-weight: bold; color: {fg}; background: #FFFFFF;"
            f"border: 1px solid {border}; border-radius: 12px; padding: 4px 12px;"
        )
        self.risk_bar.setValue(int(round(result["risk_score"])))
        self.risk_bar.setStyleSheet(
            "QProgressBar { background: rgba(255,255,255,0.8); border: none; border-radius: 6px; }"
            f"QProgressBar::chunk {{ background-color: {bar_color}; border-radius: 6px; }}"
        )
        self.txt_recommendation.setPlainText(result["recommendation"])

        self._set_whatif_baseline(features)
        self._load_history_and_chart()
        QMessageBox.information(self, "Đã lưu", "Đã phân tích và lưu kết quả vào cơ sở dữ liệu MySQL!")

    def _send_current_to_whatif(self) -> None:
        self._set_whatif_baseline(self._collect_form_features())
        self.tabs.setCurrentIndex(1)

    # =========================================================================
    # TAB 2: MÔ PHỎNG CẢI THIỆN LỐI SỐNG (WHAT-IF SIMULATOR)
    # =========================================================================
    def _build_whatif_tab(self) -> QWidget:
        tab = QWidget()
        tab.setObjectName("TabContainer")
        lay = QHBoxLayout(tab)
        lay.setContentsMargins(8, 8, 8, 8)
        lay.setSpacing(14)

        left_box = QGroupBox("Điều chỉnh thói quen để mô phỏng (không ghi đè CSDL)")
        left_lay = QVBoxLayout(left_box)
        form = QFormLayout()
        form.setSpacing(10)

        self.wi_smoking = make_combo(SMOKING_OPTIONS, 4)
        self.wi_ecig = make_combo(ECIG_OPTIONS, 1)
        self.wi_exercise = make_combo([("Có tập thể dục", 1), ("Không tập", 0)], 1)

        self.wi_bmi = QDoubleSpinBox()
        self.wi_bmi.setRange(14.0, 60.0)
        self.wi_bmi.setSingleStep(0.5)
        self.wi_bmi.setValue(23.0)

        self.wi_ment_slider = QSlider(Qt.Orientation.Horizontal)
        self.wi_ment_slider.setRange(0, 30)
        self.wi_ment_val = QLabel("0 ngày")
        ment_row = self._wrap_slider(self.wi_ment_slider, self.wi_ment_val)

        self.wi_phys_slider = QSlider(Qt.Orientation.Horizontal)
        self.wi_phys_slider.setRange(0, 30)
        self.wi_phys_val = QLabel("0 ngày")
        phys_row = self._wrap_slider(self.wi_phys_slider, self.wi_phys_val)

        self.wi_binge = make_combo(YES_NO_OPTIONS, 0)
        self.wi_drinks = QDoubleSpinBox()
        self.wi_drinks.setRange(0.0, 5.0)
        self.wi_drinks.setSingleStep(0.1)

        self.wi_genhlth = make_combo(GENHLTH_OPTIONS, 2)

        form.addRow("Hút thuốc lá:", self.wi_smoking)
        form.addRow("Thuốc lá điện tử:", self.wi_ecig)
        form.addRow("Tập thể dục 30 ngày:", self.wi_exercise)
        form.addRow("Chỉ số BMI mục tiêu:", self.wi_bmi)
        form.addRow("Ngày stress / tâm lý kém:", ment_row)
        form.addRow("Ngày thể chất kém:", phys_row)
        form.addRow("Uống rượu bia quá độ:", self.wi_binge)
        form.addRow("Số lần uống rượu/ngày:", self.wi_drinks)
        form.addRow("Cảm nhận sức khỏe:", self.wi_genhlth)
        left_lay.addLayout(form)

        btn_row = QHBoxLayout()
        btn_reset = QPushButton("Đặt về hồ sơ gốc")
        btn_reset.setObjectName("SecondaryBtn")
        btn_reset.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_reset.clicked.connect(lambda: self._set_whatif_baseline(self.whatif_baseline))

        btn_healthy = QPushButton("Lối sống lành mạnh mẫu")
        btn_healthy.setObjectName("TealBtn")
        btn_healthy.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_healthy.clicked.connect(self._apply_healthy_preset)

        btn_run = QPushButton("Chạy mô phỏng")
        btn_run.setObjectName("PrimaryBtn")
        btn_run.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_run.clicked.connect(self._run_whatif_simulation)

        btn_row.addWidget(btn_reset)
        btn_row.addWidget(btn_healthy)
        btn_row.addWidget(btn_run)
        left_lay.addLayout(btn_row)
        left_lay.addStretch()

        for widget in [self.wi_smoking, self.wi_ecig, self.wi_exercise, self.wi_binge, self.wi_genhlth]:
            widget.currentIndexChanged.connect(self._run_whatif_simulation)
        for widget in [self.wi_bmi, self.wi_drinks]:
            widget.valueChanged.connect(self._run_whatif_simulation)
        self.wi_ment_slider.valueChanged.connect(
            lambda v: (self.wi_ment_val.setText(f"{v} ngày"), self._run_whatif_simulation())
        )
        self.wi_phys_slider.valueChanged.connect(
            lambda v: (self.wi_phys_val.setText(f"{v} ngày"), self._run_whatif_simulation())
        )

        right_box = QGroupBox("So sánh điểm rủi ro trước và sau khi thay đổi lối sống")
        right_lay = QVBoxLayout(right_box)
        right_lay.setSpacing(12)

        cards_row = QHBoxLayout()
        cards_row.setSpacing(12)
        self.wi_before_card, self.wi_before_lbl = make_kpi_card("HIỆN TẠI (Hồ sơ gốc)", "--", "#475569")
        self.wi_after_card, self.wi_after_lbl = make_kpi_card("SAU CẢI THIỆN (Mô phỏng)", "--", "#0D9488")
        cards_row.addWidget(self.wi_before_card)
        cards_row.addWidget(self.wi_after_card)
        right_lay.addLayout(cards_row)

        self.wi_delta_lbl = QLabel("Điều chỉnh các mục bên trái để xem mức thay đổi điểm nguy cơ.")
        self.wi_delta_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.wi_delta_lbl.setStyleSheet(
            "background: #EFF6FF; color: #1E40AF; border: 1px solid #BFDBFE;"
            "border-radius: 10px; padding: 10px; font-size: 13px; font-weight: bold;"
        )
        right_lay.addWidget(self.wi_delta_lbl)

        self.wi_fig = Figure(figsize=(5, 3.3), dpi=100, facecolor="#FFFFFF")
        self.wi_canvas = FigureCanvasQTAgg(self.wi_fig)
        right_lay.addWidget(self.wi_canvas)

        lay.addWidget(left_box, 5)
        lay.addWidget(right_box, 6)
        return tab

    def _wrap_slider(self, slider: QSlider, val_lbl: QLabel) -> QWidget:
        w = QWidget()
        w.setObjectName("InlineRow")
        h = QHBoxLayout(w)
        h.setContentsMargins(0, 0, 0, 0)
        val_lbl.setMinimumWidth(56)
        val_lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        val_lbl.setStyleSheet("font-weight: bold; color: #0F766E;")
        h.addWidget(slider)
        h.addWidget(val_lbl)
        return w

    def _load_whatif_initial_baseline(self) -> None:
        latest = None
        try:
            latest = get_latest_assessment(self.user["user_id"])
        except Exception:
            latest = None

        if latest:
            baseline = {col: latest.get(col) for col in self.predictor.feature_cols}
            for k in ("bmi", "drinks_per_day"):
                if baseline.get(k) is not None:
                    baseline[k] = float(baseline[k])
        else:
            baseline = self._collect_form_features()

        self._set_whatif_baseline(baseline)

    def _set_whatif_baseline(self, features: dict) -> None:
        self.whatif_baseline = dict(features)
        self._updating_whatif = True
        try:
            set_combo_by_data(self.wi_smoking, features.get("smoking_status", 4))
            set_combo_by_data(self.wi_ecig, features.get("ecig_status", 1))
            set_combo_by_data(self.wi_exercise, features.get("exercise_30d", 1))
            self.wi_bmi.setValue(float(features.get("bmi") or 23.0))
            ment = int(features.get("ment_bad_days") or 0)
            phys = int(features.get("phys_bad_days") or 0)
            self.wi_ment_slider.setValue(ment)
            self.wi_ment_val.setText(f"{ment} ngày")
            self.wi_phys_slider.setValue(phys)
            self.wi_phys_val.setText(f"{phys} ngày")
            set_combo_by_data(self.wi_binge, features.get("binge_drinking", 0))
            self.wi_drinks.setValue(float(features.get("drinks_per_day") or 0.0))
            set_combo_by_data(self.wi_genhlth, features.get("general_health", 2))
        finally:
            self._updating_whatif = False

        self._run_whatif_simulation()

    def _apply_healthy_preset(self) -> None:
        self._updating_whatif = True
        try:
            cur_smoke = self.whatif_baseline.get("smoking_status", 4)
            set_combo_by_data(self.wi_smoking, 4 if cur_smoke == 4 else 3)
            set_combo_by_data(self.wi_ecig, 1)
            set_combo_by_data(self.wi_exercise, 1)
            self.wi_bmi.setValue(22.0)
            self.wi_ment_slider.setValue(0)
            self.wi_ment_val.setText("0 ngày")
            self.wi_phys_slider.setValue(0)
            self.wi_phys_val.setText("0 ngày")
            set_combo_by_data(self.wi_binge, 0)
            self.wi_drinks.setValue(0.0)
            set_combo_by_data(self.wi_genhlth, 2)
        finally:
            self._updating_whatif = False
        self._run_whatif_simulation()

    def _run_whatif_simulation(self) -> None:
        if self._updating_whatif or not self.whatif_baseline:
            return

        before_res = self.predictor.predict(self.whatif_baseline)

        sim = dict(self.whatif_baseline)
        sim.update({
            "smoking_status": self.wi_smoking.currentData(),
            "ecig_status": self.wi_ecig.currentData(),
            "exercise_30d": self.wi_exercise.currentData(),
            "bmi": round(self.wi_bmi.value(), 2),
            "ment_bad_days": self.wi_ment_slider.value(),
            "phys_bad_days": self.wi_phys_slider.value(),
            "binge_drinking": self.wi_binge.currentData(),
            "drinks_per_day": round(self.wi_drinks.value(), 2),
            "general_health": self.wi_genhlth.currentData(),
        })
        after_res = self.predictor.predict(sim)

        b_score = before_res["risk_score"]
        a_score = after_res["risk_score"]
        diff = b_score - a_score

        self.wi_before_lbl.setText(f"{b_score:.2f} / 100\n({before_res['risk_label']})")
        self.wi_after_lbl.setText(f"{a_score:.2f} / 100\n({after_res['risk_label']})")

        if diff > 0.01:
            self.wi_delta_lbl.setText(f"Tích cực! Điểm rủi ro giảm {diff:.2f} điểm so với hồ sơ gốc.")
            self.wi_delta_lbl.setStyleSheet(
                "background: #ECFDF5; color: #047857; border: 1px solid #6EE7B7;"
                "border-radius: 10px; padding: 10px; font-size: 13px; font-weight: bold;"
            )
        elif diff < -0.01:
            self.wi_delta_lbl.setText(f"Chú ý! Thay đổi này làm tăng {abs(diff):.2f} điểm rủi ro.")
            self.wi_delta_lbl.setStyleSheet(
                "background: #FEF2F2; color: #B91C1C; border: 1px solid #FCA5A5;"
                "border-radius: 10px; padding: 10px; font-size: 13px; font-weight: bold;"
            )
        else:
            self.wi_delta_lbl.setText("Điểm rủi ro tương đương hồ sơ gốc.")
            self.wi_delta_lbl.setStyleSheet(
                "background: #EFF6FF; color: #1E40AF; border: 1px solid #BFDBFE;"
                "border-radius: 10px; padding: 10px; font-size: 13px; font-weight: bold;"
            )

        self.wi_fig.clear()
        ax = self.wi_fig.add_subplot(111)
        style_matplotlib_axes(ax)

        labels = ["Sau cải thiện", "Hiện tại (gốc)"]
        scores = [a_score, b_score]
        colors = ["#0D9488", "#94A3B8"]
        bars = ax.barh(labels, scores, color=colors, height=0.45)

        low_line = self.predictor.low_threshold * 100
        high_line = self.predictor.high_threshold * 100
        ax.axvline(low_line, color="#F59E0B", linestyle="--", linewidth=1.3, label=f"Ngưỡng TB ({low_line:.1f})")
        ax.axvline(high_line, color="#EF4444", linestyle="--", linewidth=1.3, label=f"Ngưỡng Cao ({high_line:.1f})")

        for bar, val in zip(bars, scores):
            ax.text(
                min(val + 1.5, 92),
                bar.get_y() + bar.get_height() / 2,
                f"{val:.2f}",
                va="center",
                fontweight="bold",
                color="#0F172A",
            )

        ax.set_xlim(0, 105)
        ax.set_xlabel("Điểm rủi ro (0 - 100)", color="#334155")
        ax.set_title("So sánh nguy cơ Hiện tại vs Mô phỏng", color="#0F172A", fontweight="bold")
        ax.grid(axis="x", linestyle=":", color="#E2E8F0")
        ax.legend(loc="lower right", frameon=True, facecolor="#FFFFFF", edgecolor="#E2E8F0", fontsize=8)
        self.wi_fig.tight_layout()
        self.wi_canvas.draw()

    # =========================================================================
    # TAB 3: THỐNG KÊ, BIỂU ĐỒ THEO THỜI GIAN & LỊCH SỬ (CRUD)
    # =========================================================================
    def _build_history_tab(self) -> QWidget:
        tab = QWidget()
        tab.setObjectName("TabContainer")
        lay = QVBoxLayout(tab)
        lay.setContentsMargins(8, 8, 8, 8)
        lay.setSpacing(12)

        kpi_row = QHBoxLayout()
        kpi_row.setSpacing(12)
        card_count, self.kpi_count = make_kpi_card("Tổng số lần kiểm tra", "0", "#0284C7")
        card_latest, self.kpi_latest = make_kpi_card("Điểm gần nhất", "--", "#0D9488")
        card_min, self.kpi_min = make_kpi_card("Điểm thấp nhất", "--", "#10B981")
        card_max, self.kpi_max = make_kpi_card("Điểm cao nhất", "--", "#EF4444")
        for w in (card_count, card_latest, card_min, card_max):
            kpi_row.addWidget(w)
        lay.addLayout(kpi_row)

        chart_frame = QFrame()
        chart_frame.setObjectName("CardSurface")
        apply_shadow(chart_frame, blur=14, y_offset=2)
        c_lay = QVBoxLayout(chart_frame)
        c_lay.setContentsMargins(12, 10, 12, 10)
        self.hist_fig = Figure(figsize=(8, 3.2), dpi=100, facecolor="#FFFFFF")
        self.hist_canvas = FigureCanvasQTAgg(self.hist_fig)
        c_lay.addWidget(self.hist_canvas)
        lay.addWidget(chart_frame, 5)

        tb = QHBoxLayout()
        lbl_tbl = QLabel("Lịch sử các lần đánh giá đã lưu:")
        lbl_tbl.setStyleSheet("font-weight: bold; font-size: 14px; color: #0F172A;")

        btn_refresh = QPushButton("Làm mới")
        btn_refresh.setObjectName("SecondaryBtn")
        btn_refresh.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_refresh.clicked.connect(self._load_history_and_chart)

        btn_delete = QPushButton("Xóa bản ghi đã chọn")
        btn_delete.setObjectName("DangerBtn")
        btn_delete.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_delete.clicked.connect(self._handle_delete_selected)

        tb.addWidget(lbl_tbl)
        tb.addStretch()
        tb.addWidget(btn_refresh)
        tb.addWidget(btn_delete)
        lay.addLayout(tb)

        self.hist_table = QTableWidget(0, 8)
        self.hist_table.setHorizontalHeaderLabels([
            "ID", "Thời gian", "Tuổi", "BMI", "Ngày Stress", "Tập TD", "Điểm rủi ro", "Mức cảnh báo"
        ])
        self.hist_table.setAlternatingRowColors(True)
        self.hist_table.verticalHeader().setDefaultSectionSize(34)
        self.hist_table.verticalHeader().setVisible(False)
        self.hist_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.hist_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.hist_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        lay.addWidget(self.hist_table, 4)
        return tab

    def _load_history_and_chart(self) -> None:
        try:
            rows = get_user_history(self.user["user_id"])
        except Exception as e:
            QMessageBox.warning(self, "Lỗi MySQL", f"Không tải được lịch sử:\n{e}")
            return

        self.hist_table.setRowCount(len(rows))
        for r_idx, row in enumerate(rows):
            style_info = RISK_STYLES.get(row["risk_level"])
            level_text = style_info[0] if style_info else str(row["risk_level"])
            level_color = style_info[1] if style_info else "#0F172A"
            ex_text = "Có" if row["exercise_30d"] == 1 else "Không"
            dt_str = row["assessed_at"].strftime("%d/%m %H:%M") if hasattr(row["assessed_at"], "strftime") else str(row["assessed_at"])

            vals = [
                str(row["assessment_id"]),
                dt_str,
                str(row["age"]),
                f"{float(row['bmi']):.2f}" if row["bmi"] is not None else "--",
                str(row["ment_bad_days"]),
                ex_text,
                f"{float(row['risk_score']):.2f}",
                level_text,
            ]
            for c_idx, val in enumerate(vals):
                item = QTableWidgetItem(val)
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                if c_idx == 7:
                    item.setForeground(QColor(level_color))
                    f = item.font()
                    f.setBold(True)
                    item.setFont(f)
                self.hist_table.setItem(r_idx, c_idx, item)

        self.hist_fig.clear()
        ax = self.hist_fig.add_subplot(111)
        style_matplotlib_axes(ax)

        if not rows:
            self.kpi_count.setText("0")
            self.kpi_latest.setText("--")
            self.kpi_min.setText("--")
            self.kpi_max.setText("--")
            ax.text(
                0.5, 0.5,
                "Chưa có dữ liệu lịch sử.\nHãy thực hiện kiểm tra ở Tab 1 để bắt đầu theo dõi!",
                ha="center", va="center", fontsize=11, color="#64748B",
            )
            ax.set_axis_off()
        else:
            scores = [float(r["risk_score"]) for r in rows]
            x_labels = [
                r["assessed_at"].strftime("%d/%m\n%H:%M") if hasattr(r["assessed_at"], "strftime") else str(i + 1)
                for i, r in enumerate(rows)
            ]

            self.kpi_count.setText(str(len(scores)))
            self.kpi_latest.setText(f"{scores[-1]:.2f}")
            self.kpi_min.setText(f"{min(scores):.2f}")
            self.kpi_max.setText(f"{max(scores):.2f}")

            low_line = self.predictor.low_threshold * 100
            high_line = self.predictor.high_threshold * 100

            ax.axhspan(0, low_line, color="#ECFDF5", alpha=0.85)
            ax.axhspan(low_line, high_line, color="#FFFBEB", alpha=0.85)
            ax.axhspan(high_line, 105, color="#FEF2F2", alpha=0.85)

            ax.axhline(low_line, color="#F59E0B", linestyle="--", linewidth=1.2, label=f"Ngưỡng TB ({low_line:.1f})")
            ax.axhline(high_line, color="#EF4444", linestyle="--", linewidth=1.2, label=f"Ngưỡng Cao ({high_line:.1f})")

            xs = list(range(len(scores)))
            ax.plot(
                xs, scores,
                marker="o", markersize=7, markerfacecolor="#FFFFFF", markeredgewidth=2,
                linewidth=2.4, color="#0284C7", label="Điểm nguy cơ",
            )
            for x, y in zip(xs, scores):
                ax.annotate(
                    f"{y:.1f}", (x, y),
                    textcoords="offset points", xytext=(0, 8),
                    ha="center", fontsize=9, fontweight="bold", color="#0F172A",
                )

            ax.set_xticks(xs)
            ax.set_xticklabels(x_labels, fontsize=8)
            ax.set_ylim(0, 108)
            ax.set_ylabel("Điểm rủi ro (0 - 100)", color="#334155")
            ax.set_title("Biến động điểm nguy cơ đột quỵ theo thời gian", color="#0F172A", fontweight="bold")
            ax.grid(axis="y", linestyle=":", color="#CBD5E1", alpha=0.7)
            ax.legend(loc="upper right", frameon=True, facecolor="#FFFFFF", edgecolor="#E2E8F0", fontsize=8)

        self.hist_fig.tight_layout()
        self.hist_canvas.draw()

    def _handle_delete_selected(self) -> None:
        selected = self.hist_table.selectedItems()
        if not selected:
            QMessageBox.warning(self, "Chưa chọn dòng", "Vui lòng chọn 1 dòng trong bảng để xóa.")
            return
        row_idx = selected[0].row()
        assessment_id = int(self.hist_table.item(row_idx, 0).text())

        confirm = QMessageBox.question(
            self,
            "Xác nhận xóa",
            f"Bạn có chắc muốn xóa bản ghi kiểm tra ID = {assessment_id} không?",
        )
        if confirm != QMessageBox.StandardButton.Yes:
            return

        try:
            delete_assessment(assessment_id, self.user["user_id"])
            self._load_history_and_chart()
            self._load_whatif_initial_baseline()
        except Exception as e:
            QMessageBox.critical(self, "Lỗi MySQL", f"Không thể xóa bản ghi:\n{e}")

    # =========================================================================
    # TAB 4: ĐIỂM DANH HẰNG TUẦN (WEEKLY STREAK)
    # =========================================================================
    def _build_checkin_tab(self) -> QWidget:
        tab = QWidget()
        tab.setObjectName("TabContainer")
        lay = QVBoxLayout(tab)
        lay.setContentsMargins(8, 8, 8, 8)
        lay.setSpacing(14)

        streak_card = QFrame()
        streak_card.setObjectName("StreakCard")
        streak_card.setStyleSheet(
            "QFrame#StreakCard { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #FFF7ED, stop:1 #FFEDD5);"
            "border: 1.5px solid #FDBA74; border-radius: 14px; padding: 16px; }"
        )
        apply_shadow(streak_card, blur=14, y_offset=2)
        sc_lay = QVBoxLayout(streak_card)
        sc_lay.setSpacing(6)

        self.lbl_streak_big = QLabel("🔥 Chuỗi điểm danh liên tiếp: 0 tuần")
        self.lbl_streak_big.setStyleSheet("font-size: 22px; font-weight: bold; color: #C2410C;")

        self.lbl_streak_sub = QLabel("Trạng thái tuần này: --")
        self.lbl_streak_sub.setStyleSheet("font-size: 13px; color: #9A3412; font-weight: 500;")

        sc_lay.addWidget(self.lbl_streak_big)
        sc_lay.addWidget(self.lbl_streak_sub)
        lay.addWidget(streak_card)

        box = QGroupBox("Điểm danh theo dõi sức khỏe tuần này")
        b_lay = QHBoxLayout(box)
        b_lay.setSpacing(10)
        self.inp_checkin_note = QLineEdit()
        self.inp_checkin_note.setPlaceholderText("Ghi chú mục tiêu tuần này (VD: Chạy bộ 3 buổi, ngủ trước 23h)...")

        self.btn_checkin = QPushButton("Điểm danh tuần này")
        self.btn_checkin.setObjectName("CheckinBtn")
        self.btn_checkin.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_checkin.clicked.connect(self._handle_weekly_checkin)

        b_lay.addWidget(self.inp_checkin_note)
        b_lay.addWidget(self.btn_checkin)
        lay.addWidget(box)

        lbl_hist = QLabel("Nhật ký các tuần đã điểm danh:")
        lbl_hist.setStyleSheet("font-weight: bold; font-size: 14px; color: #0F172A;")
        lay.addWidget(lbl_hist)

        self.checkin_table = QTableWidget(0, 3)
        self.checkin_table.setHorizontalHeaderLabels(["Tuần (ISO)", "Thời gian điểm danh", "Ghi chú thói quen"])
        self.checkin_table.setAlternatingRowColors(True)
        self.checkin_table.verticalHeader().setDefaultSectionSize(34)
        self.checkin_table.verticalHeader().setVisible(False)
        self.checkin_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.checkin_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        lay.addWidget(self.checkin_table)
        return tab

    def _refresh_weekly_checkin_tab(self) -> None:
        try:
            info = get_weekly_streak(self.user["user_id"])
        except Exception as e:
            QMessageBox.warning(self, "Lỗi MySQL", f"Không tải được dữ liệu điểm danh:\n{e}")
            return

        streak = info["current_streak"]
        if streak >= 8:
            badge = "Chiến binh sức khỏe"
        elif streak >= 4:
            badge = "Thói quen vàng"
        elif streak >= 2:
            badge = "Kiên trì"
        else:
            badge = "Khởi đầu"

        self.header_streak_lbl.setText(f"🔥 Chuỗi điểm danh: {streak} tuần")
        self.lbl_streak_big.setText(f"🔥 Chuỗi điểm danh liên tiếp: {streak} tuần  •  {badge}")

        status = "Đã điểm danh tuần này ✅" if info["checked_this_week"] else "Tuần này chưa điểm danh ⏳"
        self.lbl_streak_sub.setText(
            f"Tuần hiện tại: {info['this_week']}  |  {status}  |  Tổng số tuần đã tham gia: {info['total_checkins']}"
        )

        self.btn_checkin.setEnabled(not info["checked_this_week"])
        if info["checked_this_week"]:
            self.btn_checkin.setObjectName("CheckinDoneBtn")
            self.btn_checkin.setText("Đã điểm danh tuần này ✅")
        else:
            self.btn_checkin.setObjectName("CheckinBtn")
            self.btn_checkin.setText("Điểm danh tuần này")
        self.btn_checkin.style().unpolish(self.btn_checkin)
        self.btn_checkin.style().polish(self.btn_checkin)

        rows = info["history"]
        self.checkin_table.setRowCount(len(rows))
        for i, r in enumerate(rows):
            dt = r["checkin_at"].strftime("%d/%m/%Y %H:%M") if hasattr(r["checkin_at"], "strftime") else str(r["checkin_at"])
            for c, val in enumerate([r["year_week"], dt, r["note"] or ""]):
                item = QTableWidgetItem(val)
                item.setTextAlignment(
                    Qt.AlignmentFlag.AlignCenter
                    if c < 2
                    else Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
                )
                self.checkin_table.setItem(i, c, item)

    def _handle_weekly_checkin(self) -> None:
        try:
            ok, msg = checkin_this_week(self.user["user_id"], self.inp_checkin_note.text())
        except Exception as e:
            QMessageBox.critical(self, "Lỗi MySQL", f"Không thể điểm danh:\n{e}")
            return

        if ok:
            self.inp_checkin_note.clear()
            QMessageBox.information(self, "Chúc mừng", msg)
        else:
            QMessageBox.information(self, "Thông báo", msg)
        self._refresh_weekly_checkin_tab()
