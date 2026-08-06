from __future__ import annotations

from pathlib import Path
import json
import tempfile
import traceback
import webbrowser

import pandas as pd
from PySide6.QtCore import Qt, QAbstractTableModel, QModelIndex, QUrl, QSize
from PySide6.QtGui import QAction, QFont, QColor
from PySide6.QtWidgets import (
    QAbstractItemView, QApplication, QComboBox, QDialog, QDialogButtonBox,
    QDoubleSpinBox, QFileDialog, QFormLayout, QFrame, QGridLayout, QHBoxLayout,
    QHeaderView, QLabel, QLineEdit, QListWidget, QListWidgetItem, QMainWindow,
    QMessageBox, QPushButton, QProgressDialog, QScrollArea, QSizePolicy, QSpinBox, QStackedWidget,
    QTableView, QTableWidget, QTableWidgetItem, QTextEdit, QVBoxLayout, QWidget, QTreeWidget, QTreeWidgetItem,
    QGraphicsDropShadowEffect
)

try:
    from PySide6.QtWebEngineWidgets import QWebEngineView
    WEBENGINE_AVAILABLE = True
except Exception:
    QWebEngineView = None
    WEBENGINE_AVAILABLE = False

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure

from solarshare.advanced import (BatteryConfig, EVConfig, InvestmentConfig, MemberLocation,
    apply_batteries, apply_ev_profiles, financial_metrics, optimize_coefficients, build_consultant,
    draw_sankey_like, draw_member_map)
from solarshare.storage import (
    save_simulation, list_simulations, load_simulation, delete_simulation,
    create_client, create_project, add_document, list_tree, delete_project,
    delete_client, delete_document, get_client_summary, get_project_document_count,
)
from solarshare.reports.professional_pdf import export_professional_pdf
from solarshare.engineering import recommend_pv_scale, recommend_battery, recommend_contracted_power, build_cashflow, compare_investments

from solarshare.core import (
    DISTRICT_LATITUDES, MemberTariff, NetworkAccess, SimulationConfig,
    annual_profile, production_annual_profile, read_energy_file, run_simulation
)


LIGHT_STYLE = """
QMainWindow, QWidget {
    background: #F6F8FB;
    color: #15202B;
    font-family: 'Segoe UI Variable', 'Segoe UI';
    font-size: 10pt;
}
QToolTip {
    background: #111827;
    color: white;
    border: none;
    padding: 7px 10px;
    border-radius: 6px;
}
#Sidebar {
    background: #101C26;
    min-width: 270px;
    max-width: 270px;
    border: none;
}
#Brand {
    color: white;
    font-size: 23pt;
    font-weight: 800;
    padding: 14px 20px 4px 20px;
    letter-spacing: -0.5px;
}
#BrandSub {
    color: #F47C20;
    font-size: 11pt;
    font-weight: 800;
    padding: 0 22px 8px 22px;
    letter-spacing: 0.3px;
}
QListWidget#Nav {
    background: transparent;
    border: none;
    color: #C9D4DC;
    outline: 0;
    padding: 0 8px;
}
QListWidget#Nav::item {
    padding: 7px 12px;
    border-radius: 9px;
    margin: 1px 5px;
    font-weight: 550;
}
QListWidget#Nav::item:selected {
    background: #F47C20;
    color: white;
}
QListWidget#Nav::item:hover:!selected {
    background: #1D3140;
    color: white;
}
#TopBar {
    background: rgba(255,255,255,0.98);
    border-bottom: 1px solid #E5EAF0;
    min-height: 72px;
}
#PageTitle {
    font-size: 21pt;
    font-weight: 760;
    color: #111827;
}
#StatusPill {
    background: #EEF3F7;
    color: #536474;
    border: 1px solid #DEE6EC;
    border-radius: 16px;
    padding: 7px 12px;
    font-size: 9pt;
}
QFrame#Card {
    background: white;
    border: 1px solid #E5EAF0;
    border-radius: 14px;
}
QLabel#KpiValue {
    font-size: 22pt;
    font-weight: 800;
    color: #102A3A;
}
QLabel#KpiTitle {
    color: #71808D;
    font-size: 9pt;
    font-weight: 600;
}
QLabel#KpiTrend {
    color: #1F9D68;
    font-size: 8.5pt;
    font-weight: 600;
}
QPushButton {
    background: #F47C20;
    color: white;
    border: none;
    border-radius: 9px;
    padding: 9px 16px;
    font-weight: 700;
    min-height: 18px;
}
QPushButton:hover { background: #E36E14; }
QPushButton:pressed { background: #C95E0E; }
QPushButton:disabled { background: #C9D1D8; color: #F7F9FA; }
QPushButton[secondary='true'] {
    background: #EEF2F5;
    color: #253542;
    border: 1px solid #DCE4EA;
}
QPushButton[secondary='true']:hover { background: #E2E9EE; }
QPushButton[theme='true'] {
    background: transparent;
    color: #344553;
    border: 1px solid #DCE4EA;
    border-radius: 16px;
    padding: 6px 12px;
}
QLineEdit, QComboBox, QDoubleSpinBox, QSpinBox, QTextEdit {
    background: white;
    border: 1px solid #CDD7DF;
    border-radius: 8px;
    padding: 7px 9px;
    selection-background-color: #F47C20;
}
QLineEdit:focus, QComboBox:focus, QDoubleSpinBox:focus, QSpinBox:focus, QTextEdit:focus {
    border: 1px solid #F47C20;
}
QComboBox::drop-down { border: none; width: 28px; }
QTableView, QTableWidget, QTreeWidget {
    background: white;
    border: 1px solid #E3E9EE;
    border-radius: 12px;
    gridline-color: #EDF1F4;
    alternate-background-color: #F8FAFC;
    selection-background-color: #FFF0E5;
    selection-color: #19232C;
}
QHeaderView::section {
    background: #F0F4F7;
    color: #425463;
    padding: 10px 8px;
    border: none;
    border-right: 1px solid #DFE6EB;
    border-bottom: 1px solid #DFE6EB;
    font-weight: 700;
}
QScrollBar:vertical {
    background: transparent;
    width: 12px;
    margin: 2px;
}
QScrollBar::handle:vertical {
    background: #C9D3DB;
    min-height: 36px;
    border-radius: 6px;
}
QScrollBar::handle:vertical:hover { background: #AEBCC7; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar:horizontal {
    background: transparent;
    height: 12px;
    margin: 2px;
}
QScrollBar::handle:horizontal {
    background: #C9D3DB;
    min-width: 36px;
    border-radius: 6px;
}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; }
QProgressBar {
    background: #E8EDF1;
    border: none;
    border-radius: 8px;
    text-align: center;
    min-height: 16px;
    color: #344553;
    font-weight: 700;
}
QProgressBar::chunk { background: #F47C20; border-radius: 8px; }
QGroupBox {
    background: white;
    border: 1px solid #E5EAF0;
    border-radius: 12px;
    margin-top: 14px;
    padding-top: 10px;
    font-weight: 700;
}
QGroupBox::title { subcontrol-origin: margin; left: 14px; padding: 0 6px; }
"""

DARK_STYLE = """
QMainWindow, QWidget {
    background: #0F1720;
    color: #E7EDF2;
    font-family: 'Segoe UI Variable', 'Segoe UI';
    font-size: 10pt;
}
#Sidebar { background: #081018; min-width: 270px; max-width: 270px; }
#Brand { color: white; font-size: 23pt; font-weight: 800; padding: 26px 20px 18px 20px; }
#BrandSub { color: #F47C20; font-size: 11pt; font-weight: 800; padding: 0 22px 8px 22px; letter-spacing: 0.3px; }
QListWidget#Nav { background: transparent; border: none; color: #B6C4CE; outline: 0; padding: 0 8px; }
QListWidget#Nav::item { padding: 7px 12px; border-radius: 9px; margin: 1px 5px; font-weight: 550; }
QListWidget#Nav::item:selected { background: #F47C20; color: white; }
QListWidget#Nav::item:hover:!selected { background: #182B39; color: white; }
#TopBar { background: #111C25; border-bottom: 1px solid #24323D; min-height: 72px; }
#PageTitle { font-size: 21pt; font-weight: 760; color: #F4F7F9; }
#StatusPill { background: #172631; color: #AFC0CC; border: 1px solid #293946; border-radius: 16px; padding: 7px 12px; }
QFrame#Card { background: #14212B; border: 1px solid #253642; border-radius: 14px; }
QLabel#KpiValue { font-size: 22pt; font-weight: 800; color: #F1F5F8; }
QLabel#KpiTitle { color: #91A4B2; font-size: 9pt; font-weight: 600; }
QPushButton { background: #F47C20; color: white; border: none; border-radius: 9px; padding: 9px 16px; font-weight: 700; }
QPushButton:hover { background: #FF8B36; }
QPushButton[secondary='true'] { background: #20313D; color: #E0E8ED; border: 1px solid #304653; }
QPushButton[theme='true'] { background: transparent; color: #D4DFE6; border: 1px solid #304653; border-radius: 16px; padding: 6px 12px; }
QLineEdit, QComboBox, QDoubleSpinBox, QSpinBox, QTextEdit {
    background: #111C25; color: #E7EDF2; border: 1px solid #334653; border-radius: 8px; padding: 7px 9px;
}
QLineEdit:focus, QComboBox:focus, QDoubleSpinBox:focus, QSpinBox:focus, QTextEdit:focus { border: 1px solid #F47C20; }
QTableView, QTableWidget, QTreeWidget {
    background: #111C25; color: #E7EDF2; border: 1px solid #263743; border-radius: 12px;
    gridline-color: #24343F; alternate-background-color: #14232D; selection-background-color: #4A2B18;
}
QHeaderView::section { background: #1A2A35; color: #BFD0DB; padding: 10px 8px; border: none; border-right: 1px solid #2A3D49; border-bottom: 1px solid #2A3D49; font-weight: 700; }
QScrollBar:vertical { background: transparent; width: 12px; margin: 2px; }
QScrollBar::handle:vertical { background: #3A4D59; min-height: 36px; border-radius: 6px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar:horizontal { background: transparent; height: 12px; margin: 2px; }
QScrollBar::handle:horizontal { background: #3A4D59; min-width: 36px; border-radius: 6px; }
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; }
QProgressBar { background: #263640; border: none; border-radius: 8px; text-align: center; color: #DCE6EC; font-weight: 700; }
QProgressBar::chunk { background: #F47C20; border-radius: 8px; }
QToolTip { background: #172631; color: #F4F7F9; border: 1px solid #334653; padding: 7px 10px; }
QGroupBox { background: #14212B; border: 1px solid #253642; border-radius: 12px; margin-top: 14px; padding-top: 10px; font-weight: 700; }
QGroupBox::title { subcontrol-origin: margin; left: 14px; padding: 0 6px; color: #DCE6EC; }
QComboBox QAbstractItemView { background: #111C25; color: #E7EDF2; border: 1px solid #334653; selection-background-color: #F47C20; selection-color: white; outline: 0; }
QComboBox::drop-down { border: none; width: 28px; }
QMenu { background: #111C25; color: #E7EDF2; border: 1px solid #334653; }
QMenu::item:selected { background: #F47C20; color: white; }
QDialog { background: #0F1720; color: #E7EDF2; }
QTabWidget::pane { border: 1px solid #263743; background: #111C25; border-radius: 8px; }
QTabBar::tab { background: #172631; color: #AFC0CC; padding: 8px 14px; border: 1px solid #293946; }
QTabBar::tab:selected { background: #F47C20; color: white; }
QCheckBox, QRadioButton { color: #DCE6EC; spacing: 7px; }
QScrollArea { border: none; background: #0F1720; }
QScrollBar::handle:vertical:hover, QScrollBar::handle:horizontal:hover { background: #526875; }
"""

APP_STYLE = DARK_STYLE


class PandasTableModel(QAbstractTableModel):
    """Modelo leve para mostrar DataFrames completos sem criar um widget por célula."""

    def __init__(self, dataframe: pd.DataFrame | None = None, parent=None):
        super().__init__(parent)
        self._df = dataframe.copy() if dataframe is not None else pd.DataFrame()

    def set_dataframe(self, dataframe: pd.DataFrame | None):
        self.beginResetModel()
        self._df = dataframe.copy() if dataframe is not None else pd.DataFrame()
        self.endResetModel()

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self._df.index)

    def columnCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self._df.columns)

    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid():
            return None

        value = self._df.iat[index.row(), index.column()]

        if role == Qt.DisplayRole:
            if pd.isna(value):
                return ""
            if isinstance(value, float):
                return f"{value:,.3f}"
            if isinstance(value, pd.Timestamp):
                return value.strftime("%Y-%m-%d %H:%M")
            return str(value)

        if role == Qt.TextAlignmentRole and isinstance(value, (int, float)):
            return int(Qt.AlignRight | Qt.AlignVCenter)

        return None

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if role != Qt.DisplayRole:
            return None
        if orientation == Qt.Horizontal:
            return str(self._df.columns[section])
        return str(self._df.index[section])


class DataTable(QTableView):
    def __init__(self):
        super().__init__()
        self._model = PandasTableModel()
        self.setModel(self._model)
        self.setAlternatingRowColors(True)
        self.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.setSelectionMode(QAbstractItemView.SingleSelection)
        self.setSortingEnabled(False)
        self.verticalHeader().setDefaultSectionSize(36)
        self.verticalHeader().setVisible(False)
        self.setShowGrid(False)
        self.setCornerButtonEnabled(False)
        self.horizontalHeader().setMinimumHeight(42)
        self.horizontalHeader().setSectionResizeMode(QHeaderView.Interactive)
        self.horizontalHeader().setStretchLastSection(True)

    def set_dataframe(self, df: pd.DataFrame | None):
        self._model.set_dataframe(df)
        if df is not None and len(df.columns) <= 12:
            self.resizeColumnsToContents()
            # Evita colunas excessivamente largas em ficheiros com texto longo.
            for column in range(len(df.columns)):
                if self.columnWidth(column) > 320:
                    self.setColumnWidth(column, 320)


class KpiCard(QFrame):
    def __init__(self, title: str):
        super().__init__()
        self.setObjectName("Card")
        self.setMinimumHeight(122)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(7)
        top = QHBoxLayout()
        t = QLabel(title)
        t.setObjectName("KpiTitle")
        dot = QLabel("●")
        dot.setStyleSheet("color:#F47C20;font-size:11pt;")
        top.addWidget(t)
        top.addStretch()
        top.addWidget(dot)
        self.value = QLabel("—")
        self.value.setObjectName("KpiValue")
        self.value.setWordWrap(True)
        layout.addLayout(top)
        layout.addWidget(self.value)
        layout.addStretch()


class AnnualMemberDialog(QDialog):
    def __init__(self, members: list[str], parent=None):
        super().__init__(parent)
        self.setWindowTitle("Adicionar ou completar membro")
        self.resize(520, 520)
        form = QFormLayout(self)

        self.name = QComboBox(); self.name.setEditable(True); self.name.addItems(members)
        self.operation = QComboBox(); self.operation.addItems(["Consumo anual", "Produção anual", "Consumo e produção"])
        self.consumption = QDoubleSpinBox(); self.consumption.setRange(0, 1e12); self.consumption.setDecimals(2); self.consumption.setSuffix(" kWh")
        self.production = QDoubleSpinBox(); self.production.setRange(0, 1e12); self.production.setDecimals(2); self.production.setSuffix(" kWh")
        self.profile = QComboBox(); self.profile.addItems(["Residencial", "Indústria", "Escola", "Hotel", "Uniforme"])

        self.production_profile = QComboBox()
        self.production_profile.addItems([
            "Perfil local por distrito",
            "Solar simplificado",
            "Distribuição manual diária",
            "Uniforme",
        ])
        self.district = QComboBox(); self.district.addItems(list(DISTRICT_LATITUDES.keys())); self.district.setCurrentText("Braga")

        self.morning = QDoubleSpinBox(); self.morning.setRange(0, 100); self.morning.setValue(20); self.morning.setSuffix(" %")
        self.midday = QDoubleSpinBox(); self.midday.setRange(0, 100); self.midday.setValue(50); self.midday.setSuffix(" %")
        self.afternoon = QDoubleSpinBox(); self.afternoon.setRange(0, 100); self.afternoon.setValue(30); self.afternoon.setSuffix(" %")
        self.night = QDoubleSpinBox(); self.night.setRange(0, 100); self.night.setValue(0); self.night.setSuffix(" %")
        self.manual_hint = QLabel("A distribuição manual deve totalizar 100%: manhã 06–10h, meio-dia 10–15h, tarde 15–19h e noite 19–06h.")
        self.manual_hint.setWordWrap(True)

        form.addRow("Membro", self.name)
        form.addRow("Operação", self.operation)
        form.addRow("Consumo anual", self.consumption)
        form.addRow("Produção anual", self.production)
        form.addRow("Perfil de consumo", self.profile)
        form.addRow("Perfil de produção FV", self.production_profile)
        form.addRow("Distrito/localização", self.district)
        form.addRow("Manhã", self.morning)
        form.addRow("Meio-dia", self.midday)
        form.addRow("Tarde", self.afternoon)
        form.addRow("Noite", self.night)
        form.addRow(self.manual_hint)

        self.buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        self.buttons.accepted.connect(self._validate_and_accept)
        self.buttons.rejected.connect(self.reject)
        form.addRow(self.buttons)

        self.operation.currentTextChanged.connect(self._update_visibility)
        self.production_profile.currentTextChanged.connect(self._update_visibility)
        self._update_visibility()

    def _set_row_visible(self, field, visible: bool):
        field.setVisible(visible)
        label = self.layout().labelForField(field)
        if label is not None:
            label.setVisible(visible)

    def _update_visibility(self):
        operation = self.operation.currentText()
        use_consumption = operation in ("Consumo anual", "Consumo e produção")
        use_production = operation in ("Produção anual", "Consumo e produção")
        manual = use_production and self.production_profile.currentText() == "Distribuição manual diária"
        district = use_production and self.production_profile.currentText() == "Perfil local por distrito"

        self._set_row_visible(self.consumption, use_consumption)
        self._set_row_visible(self.profile, use_consumption)
        self._set_row_visible(self.production, use_production)
        self._set_row_visible(self.production_profile, use_production)
        self._set_row_visible(self.district, district)
        for widget in (self.morning, self.midday, self.afternoon, self.night):
            self._set_row_visible(widget, manual)
        self.manual_hint.setVisible(manual)

    def manual_distribution(self):
        return {
            "Manhã": self.morning.value(),
            "Meio-dia": self.midday.value(),
            "Tarde": self.afternoon.value(),
            "Noite": self.night.value(),
        }

    def _validate_and_accept(self):
        if not self.name.currentText().strip():
            QMessageBox.warning(self, "Dados em falta", "Indique o nome do membro.")
            return
        operation = self.operation.currentText()
        if operation in ("Produção anual", "Consumo e produção") and self.production_profile.currentText() == "Distribuição manual diária":
            total = sum(self.manual_distribution().values())
            if abs(total - 100) > 0.01:
                QMessageBox.warning(self, "Distribuição inválida", f"A distribuição FV deve somar 100%. Soma atual: {total:.2f}%.")
                return
        self.accept()


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__(); self.setWindowTitle("SolarShare — Gestão de Comunidades de Energia"); self.resize(1500, 900)
        self.consumption = None; self.production = None; self.results = None
        self.tariffs = {}; self.fixed_coefficients = {}
        # Configuração de acesso às redes por membro (BT/MT e respetiva TAR).
        # Tem de existir antes de refresh_members(), que pode ser chamado logo
        # após o carregamento do primeiro ficheiro.
        self.network_access = {}
        self.batteries = {}; self.ev_configs = {}; self.locations = {}
        self.google_maps_api_key = ""
        self.dark_mode = True
        self.battery_log = pd.DataFrame(); self.consultant = pd.DataFrame(); self.optimization = pd.DataFrame()
        QApplication.instance().setStyleSheet(APP_STYLE)
        self._build()

    def _build(self):
        root = QWidget(); self.setCentralWidget(root); outer = QHBoxLayout(root); outer.setContentsMargins(0,0,0,0); outer.setSpacing(0)
        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sl = QVBoxLayout(sidebar)
        sl.setContentsMargins(0, 0, 0, 14)
        sl.setSpacing(0)
        brand = QLabel("SolarShare")
        brand.setObjectName("Brand")
        sl.addWidget(brand)
        brand_sub = QLabel("dstsolar")
        brand_sub.setObjectName("BrandSub")
        sl.addWidget(brand_sub)
        self.nav = QListWidget()
        self.nav.setObjectName("Nav")
        # Menu lateral compacto: todos os módulos ficam visíveis sem barra de deslocamento.
        self.nav.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.nav.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.nav.setSpacing(0)
        pages = [
            "▦  Projetos CER", "◫  Visão geral", "↥  Dados energéticos",
            "◎  Membros e tarifas", "⌖  Ativos e mapa", "▶  Simulação",
            "⇄  Fluxos de energia", "◇  Cenários", "✦  Otimização avançada",
            "€  Engenharia financeira", "☼  Dicas de otimização",
            "◈  Consultor IA", "◷  Histórico", "▤  Relatórios"
        ]
        # Forçar uma altura compacta e uniforme em cada opção. Isto evita que
        # o estilo do sistema aumente implicitamente os itens e corte as últimas
        # opções do menu.
        self.nav.setUniformItemSizes(True)
        item_height = 37
        for p in pages:
            item = QListWidgetItem(p)
            item.setSizeHint(QSize(0, item_height))
            self.nav.addItem(item)

        # O menu tem exatamente a altura necessária para todos os módulos e não
        # apresenta barras de deslocamento.
        self.nav.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.nav.setFixedHeight(self.nav.count() * item_height + 4)
        sl.addWidget(self.nav)
        sl.addStretch(1)
        version = QLabel("v1.2  •  Desktop")
        version.setStyleSheet("color:#718493;padding:6px 22px;font-size:8.5pt;")
        sl.addWidget(version)
        outer.addWidget(sidebar)

        body = QWidget()
        bl = QVBoxLayout(body)
        bl.setContentsMargins(0, 0, 0, 0)
        bl.setSpacing(0)
        top = QFrame()
        top.setObjectName("TopBar")
        tl = QHBoxLayout(top)
        tl.setContentsMargins(30, 14, 28, 14)
        self.page_title = QLabel("Visão geral")
        self.page_title.setObjectName("PageTitle")
        tl.addWidget(self.page_title)
        tl.addStretch()
        self.status = QLabel("Carregue os dados para começar")
        self.status.setObjectName("StatusPill")
        tl.addWidget(self.status)
        bl.addWidget(top)
        self.stack = QStackedWidget(); bl.addWidget(self.stack); outer.addWidget(body, 1)

        self._page_projects(); self._page_overview(); self._page_data(); self._page_members(); self._page_assets(); self._page_simulation(); self._page_flows(); self._page_scenarios(); self._page_optimization(); self._page_engineering(); self._page_tips(); self._page_consultant(); self._page_history(); self._page_reports()
        self._refresh_plot_theme()
        self._apply_card_shadows()
        self.nav.currentRowChanged.connect(self._navigate)
        self.nav.setCurrentRow(0)
        self.refresh_projects_tree()

    def _page(self):
        page = QWidget(); scroll = QScrollArea(); scroll.setWidgetResizable(True); scroll.setFrameShape(QFrame.NoFrame); scroll.setWidget(page)
        self.stack.addWidget(scroll); layout = QVBoxLayout(page); layout.setContentsMargins(30,24,30,30); layout.setSpacing(18); return layout

    def _navigate(self, row):
        self.stack.setCurrentIndex(row)
        title = self.nav.item(row).text()
        self.page_title.setText(title.split("  ", 1)[-1])


    def _refresh_plot_theme(self):
        """Aplica permanentemente o tema escuro a todos os gráficos Matplotlib."""
        face = "#14212B"
        text_color = "#DCE6EC"
        grid_color = "#2D3E49"
        for figure_name in ("figure", "map_figure", "scenario_figure", "optimization_figure"):
            fig = getattr(self, figure_name, None)
            if fig is None:
                continue
            fig.set_facecolor(face)
            for ax in fig.axes:
                ax.set_facecolor(face)
                ax.tick_params(colors=text_color)
                ax.xaxis.label.set_color(text_color)
                ax.yaxis.label.set_color(text_color)
                ax.title.set_color(text_color)
                legend = ax.get_legend()
                if legend is not None:
                    legend.get_frame().set_facecolor("#111C25")
                    legend.get_frame().set_edgecolor("#334653")
                    for label in legend.get_texts():
                        label.set_color(text_color)
                for spine in ax.spines.values():
                    spine.set_color(grid_color)
                ax.grid(True, color=grid_color, alpha=0.45)
            canvas = getattr(self, figure_name.replace("figure", "canvas"), None)
            if canvas is not None:
                canvas.draw_idle()

    def _apply_card_shadows(self):
        for card in self.findChildren(QFrame, "Card"):
            shadow = QGraphicsDropShadowEffect(card)
            shadow.setBlurRadius(24)
            shadow.setOffset(0, 5)
            shadow.setColor(QColor(18, 32, 43, 28))
            card.setGraphicsEffect(shadow)

    def _page_projects(self):
        l = self._page()
        card = QFrame(); card.setObjectName("Card"); form = QFormLayout(card)
        self.project_client = QLineEdit(); self.project_client.setPlaceholderText("Nome do cliente")
        self.project_nif = QLineEdit(); self.project_nif.setPlaceholderText("NIF")
        self.project_name = QLineEdit(); self.project_name.setPlaceholderText("Nome da CER/projeto")
        self.project_location = QLineEdit(); self.project_location.setPlaceholderText("Local")
        self.project_district = QComboBox(); self.project_district.addItems(list(DISTRICT_LATITUDES.keys()))
        self.project_egac = QLineEdit(); self.project_egac.setPlaceholderText("EGAC")
        self.project_notes = QTextEdit(); self.project_notes.setMaximumHeight(80)
        form.addRow("Cliente", self.project_client); form.addRow("NIF", self.project_nif)
        form.addRow("Projeto/CER", self.project_name); form.addRow("Local", self.project_location)
        form.addRow("Distrito", self.project_district); form.addRow("EGAC", self.project_egac); form.addRow("Observações", self.project_notes)
        row = QHBoxLayout(); b=QPushButton("Criar projeto"); b.clicked.connect(self.create_project_record); row.addWidget(b)
        doc=QPushButton("Anexar documento ao projeto selecionado"); doc.setProperty("secondary", True); doc.clicked.connect(self.attach_project_document); row.addWidget(doc)
        delete=QPushButton("Eliminar selecionado"); delete.setProperty("secondary", True); delete.clicked.connect(self.delete_selected_project); row.addWidget(delete); row.addStretch(); form.addRow(row)
        l.addWidget(card)
        self.projects_tree = QTreeWidget(); self.projects_tree.setHeaderLabels(["Cliente / projeto / documento", "Tipo", "Local / caminho"]); l.addWidget(self.projects_tree, 1)
        note=QLabel("Os projetos e documentos ficam guardados em ~/.solarshare/projects.sqlite3. Os documentos são referenciados pelo caminho original; não são copiados."); note.setWordWrap(True); l.addWidget(note)

    def refresh_projects_tree(self):
        if not hasattr(self, "projects_tree"): return
        self.projects_tree.clear(); clients, projects, documents = list_tree()
        project_items={}
        for c in clients:
            ci=QTreeWidgetItem([c["name"], "Cliente", c.get("nif","")]); ci.setData(0, Qt.UserRole, ("client", c["id"])); self.projects_tree.addTopLevelItem(ci)
            for p in [x for x in projects if x["client_id"]==c["id"]]:
                pi=QTreeWidgetItem([p["name"], "Projeto CER", p.get("location","")]); pi.setData(0, Qt.UserRole, ("project", p["id"])); ci.addChild(pi); project_items[p["id"]]=pi
                for d in [x for x in documents if x["project_id"]==p["id"]]:
                    di=QTreeWidgetItem([d["title"], d.get("category","Documento"), d["path"]]); di.setData(0, Qt.UserRole, ("document", d["id"])); pi.addChild(di)
        self.projects_tree.expandAll()

    def create_project_record(self):
        if not self.project_client.text().strip() or not self.project_name.text().strip():
            QMessageBox.warning(self,"Dados em falta","Indique o cliente e o nome do projeto."); return
        cid=create_client(self.project_client.text(), self.project_nif.text())
        create_project(cid, self.project_name.text(), self.project_location.text(), self.project_district.currentText(), self.project_egac.text(), self.project_notes.toPlainText())
        self.refresh_projects_tree(); QMessageBox.information(self,"Projeto","Projeto CER criado.")

    def _selected_project_id(self):
        item=self.projects_tree.currentItem() if hasattr(self,"projects_tree") else None
        while item is not None:
            data=item.data(0,Qt.UserRole)
            if data and data[0]=="project": return int(data[1])
            item=item.parent()
        return None

    def attach_project_document(self):
        pid=self._selected_project_id()
        if pid is None: QMessageBox.warning(self,"Projeto","Selecione um projeto na árvore."); return
        path,_=QFileDialog.getOpenFileName(self,"Selecionar documento")
        if not path: return
        add_document(pid, Path(path).name, path, "Documento"); self.refresh_projects_tree()

    def delete_selected_project(self):
        """Elimina o item selecionado: cliente, projeto ou documento.

        A eliminação de um cliente remove também todos os seus projetos e referências
        documentais. Os ficheiros originais no disco nunca são apagados.
        """
        item = self.projects_tree.currentItem() if hasattr(self, "projects_tree") else None
        if item is None:
            QMessageBox.warning(self, "Eliminar", "Selecione um cliente, projeto ou documento.")
            return

        data = item.data(0, Qt.UserRole)
        if not data:
            QMessageBox.warning(self, "Eliminar", "O item selecionado não pode ser eliminado.")
            return

        item_type, item_id = data[0], int(data[1])
        name = item.text(0)

        if item_type == "client":
            project_count, document_count = get_client_summary(item_id)
            message = (
                f"Eliminar definitivamente o cliente '{name}'?\n\n"
                f"Serão também eliminados da base de dados:\n"
                f"• {project_count} projeto(s)\n"
                f"• {document_count} referência(s) documental(is)\n\n"
                "Os ficheiros originais no computador não serão apagados."
            )
            if QMessageBox.question(self, "Eliminar cliente", message,
                                    QMessageBox.Yes | QMessageBox.No,
                                    QMessageBox.No) == QMessageBox.Yes:
                try:
                    delete_client(item_id)
                except Exception as exc:
                    QMessageBox.critical(
                        self,
                        "Erro ao eliminar cliente",
                        f"Não foi possível eliminar o cliente.\n\nDetalhe: {exc}",
                    )
                    return
                QMessageBox.information(
                    self,
                    "Cliente eliminado",
                    f"O cliente '{name}' e os seus dados associados foram eliminados.",
                )

        elif item_type == "project":
            document_count = get_project_document_count(item_id)
            message = (
                f"Eliminar o projeto '{name}'?\n\n"
                f"Serão removidas {document_count} referência(s) documental(is).\n"
                "Os ficheiros originais no computador não serão apagados."
            )
            if QMessageBox.question(self, "Eliminar projeto", message,
                                    QMessageBox.Yes | QMessageBox.No,
                                    QMessageBox.No) == QMessageBox.Yes:
                delete_project(item_id)

        elif item_type == "document":
            message = (
                f"Remover a referência ao documento '{name}'?\n\n"
                "O ficheiro original no computador não será apagado."
            )
            if QMessageBox.question(self, "Eliminar documento", message,
                                    QMessageBox.Yes | QMessageBox.No,
                                    QMessageBox.No) == QMessageBox.Yes:
                delete_document(item_id)
        else:
            QMessageBox.warning(self, "Eliminar", "Tipo de item desconhecido.")
            return

        self.refresh_projects_tree()

    def _page_overview(self):
        l = self._page(); grid = QGridLayout(); self.kpis = {}
        titles = ["Consumo total", "Produção total", "Autoconsumo", "Energia partilhada", "Importação da rede", "Cobertura do consumo"]
        for i,t in enumerate(titles):
            card = KpiCard(t); self.kpis[t] = card; grid.addWidget(card, i//3, i%3)
        l.addLayout(grid)
        card = QFrame(); card.setObjectName("Card"); cl = QVBoxLayout(card); cl.addWidget(QLabel("Evolução mensal"))
        self.figure = Figure(figsize=(9,4)); self.canvas = FigureCanvas(self.figure); cl.addWidget(self.canvas); l.addWidget(card); l.addStretch()

    def _page_data(self):
        l = self._page(); row = QHBoxLayout()
        for text, fn in [("Carregar consumos", self.load_consumption), ("Carregar produção", self.load_production), ("Adicionar membro anual", self.add_annual_member)]:
            b=QPushButton(text); b.clicked.connect(fn); row.addWidget(b)
        row.addStretch(); l.addLayout(row)
        self.data_info = QLabel("Nenhum ficheiro carregado."); l.addWidget(self.data_info)
        self.preview = DataTable(); l.addWidget(self.preview, 1)

    def _page_members(self):
        l = self._page()

        actions = QHBoxLayout()
        delete_member_button = QPushButton("Eliminar membro selecionado")
        delete_member_button.setProperty("danger", True)
        delete_member_button.clicked.connect(self.delete_selected_member)
        actions.addWidget(delete_member_button)
        actions.addStretch()
        l.addLayout(actions)

        self.members_table = DataTable()
        l.addWidget(self.members_table)
        hint = QLabel(
            "Selecione um membro na tabela acima para o eliminar. "
            "A eliminação remove os respetivos dados de consumo, produção, tarifas, ativos e localização. "
            "Depois poderá voltar a calcular a simulação."
        )
        hint.setWordWrap(True)
        l.addWidget(hint)
        tariff_hint = QLabel("Edite as tarifas na tabela abaixo. Os horários são classificados automaticamente a partir da Data/Hora.")
        l.addWidget(tariff_hint)
        self.tariff_table = QTableWidget(); self.tariff_table.setAlternatingRowColors(True)
        self.tariff_table.setColumnCount(11); self.tariff_table.setHorizontalHeaderLabels([
            "Membro", "Nível tensão", "TAR €/kWh", "Tipo", "Simples", "Vazio",
            "Fora vazio", "Super vazio", "Vazio normal", "Cheias", "Ponta"
        ])
        self.tariff_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch); l.addWidget(self.tariff_table)

    def _page_assets(self):
        l = self._page()

        card = QFrame(); card.setObjectName("Card")
        form = QFormLayout(card)
        self.asset_member = QComboBox()
        self.battery_capacity = QDoubleSpinBox(); self.battery_capacity.setRange(0, 1e6); self.battery_capacity.setSuffix(" kWh")
        self.battery_power = QDoubleSpinBox(); self.battery_power.setRange(0, 1e6); self.battery_power.setSuffix(" kW")
        self.ev_vehicles = QSpinBox(); self.ev_vehicles.setRange(0, 10000)
        self.ev_daily = QDoubleSpinBox(); self.ev_daily.setRange(0, 1000); self.ev_daily.setValue(8); self.ev_daily.setSuffix(" kWh/dia")
        self.member_lat = QDoubleSpinBox(); self.member_lat.setRange(-90, 90); self.member_lat.setDecimals(6); self.member_lat.setValue(41.15)
        self.member_lon = QDoubleSpinBox(); self.member_lon.setRange(-180, 180); self.member_lon.setDecimals(6); self.member_lon.setValue(-8.61)
        form.addRow("Membro", self.asset_member)
        form.addRow("Bateria — capacidade", self.battery_capacity)
        form.addRow("Bateria — potência", self.battery_power)
        form.addRow("Veículos elétricos", self.ev_vehicles)
        form.addRow("Consumo diário por VE", self.ev_daily)
        form.addRow("Latitude", self.member_lat)
        form.addRow("Longitude", self.member_lon)
        b = QPushButton("Guardar ativos e localização")
        b.clicked.connect(self.save_assets)
        form.addRow(b)
        l.addWidget(card)

        self.assets_table = DataTable()
        l.addWidget(self.assets_table)

        map_settings = QFrame(); map_settings.setObjectName("Card")
        mf = QFormLayout(map_settings)
        self.map_provider = QComboBox()
        self.map_provider.addItems(["OpenStreetMap — sem chave/API"])
        self.map_provider.setEnabled(False)
        self.map_show_flows = QComboBox()
        self.map_show_flows.addItems(["Mostrar membros", "Mostrar membros e fluxos"])
        buttons = QHBoxLayout()
        refresh_btn = QPushButton("Atualizar mapa")
        refresh_btn.clicked.connect(self.refresh_interactive_map)
        external_btn = QPushButton("Abrir no navegador")
        external_btn.setProperty("secondary", True)
        external_btn.clicked.connect(self.open_map_in_browser)
        buttons.addWidget(refresh_btn); buttons.addWidget(external_btn); buttons.addStretch()
        mf.addRow("Mapa", self.map_provider)
        mf.addRow("Visualização", self.map_show_flows)
        mf.addRow(buttons)
        note = QLabel(
            "O mapa usa OpenStreetMap e não necessita de API Key nem de conta Google. "
            "É necessária ligação à Internet apenas para descarregar os mosaicos do mapa. "
            "Os fluxos aparecem depois de calcular uma simulação."
        )
        note.setWordWrap(True)
        mf.addRow(note)
        l.addWidget(map_settings)

        map_card = QFrame(); map_card.setObjectName("Card")
        ml = QVBoxLayout(map_card)
        if WEBENGINE_AVAILABLE:
            self.map_view = QWebEngineView()
            self.map_view.setMinimumHeight(520)
            ml.addWidget(self.map_view)
            self.map_figure = None
            self.map_canvas = None
        else:
            self.map_view = None
            warning = QLabel(
                "O componente Qt WebEngine não está disponível. Será usado o mapa técnico simples."
            )
            warning.setWordWrap(True)
            ml.addWidget(warning)
            self.map_figure = Figure(figsize=(8, 4))
            self.map_canvas = FigureCanvas(self.map_figure)
            ml.addWidget(self.map_canvas)
        l.addWidget(map_card)

    def save_assets(self):
        m = self.asset_member.currentText().strip()
        if not m:
            QMessageBox.warning(self, "Aviso", "Selecione um membro.")
            return
        self.batteries[m] = BatteryConfig(self.battery_capacity.value(), self.battery_power.value())
        self.ev_configs[m] = EVConfig(self.ev_vehicles.value(), self.ev_daily.value())
        self.locations[m] = MemberLocation(self.member_lat.value(), self.member_lon.value())
        self.refresh_assets()
        QMessageBox.information(self, "Guardado", f"Ativos de {m} atualizados.")

    def refresh_assets(self):
        rows = []
        for m in self.members():
            b = self.batteries.get(m, BatteryConfig())
            ev = self.ev_configs.get(m, EVConfig())
            loc = self.locations.get(m, MemberLocation())
            rows.append({
                "Membro": m,
                "Bateria kWh": b.capacity_kwh,
                "Potência bateria kW": b.power_kw,
                "VE": ev.vehicles,
                "kWh/dia por VE": ev.daily_kwh_per_vehicle,
                "Latitude": loc.latitude,
                "Longitude": loc.longitude,
            })
        self.assets_table.set_dataframe(pd.DataFrame(rows))
        self.refresh_interactive_map()

    @staticmethod
    def _normalizar_nome_membro(valor):
        """Normaliza nomes para cruzar localização, resultados e fluxos."""
        import unicodedata
        texto = "" if valor is None else str(valor)
        texto = " ".join(texto.strip().split()).casefold()
        return "".join(
            c for c in unicodedata.normalize("NFKD", texto)
            if not unicodedata.combining(c)
        )

    def _map_members_payload(self):
        result_by_member = {}
        if self.results is not None and self.results.members is not None and not self.results.members.empty:
            for _, row in self.results.members.iterrows():
                chave = self._normalizar_nome_membro(row.get("Membro", ""))
                if chave:
                    result_by_member[chave] = row.to_dict()

        payload = []
        for member, location in self.locations.items():
            if not (-90 <= location.latitude <= 90 and -180 <= location.longitude <= 180):
                continue
            data = result_by_member.get(self._normalizar_nome_membro(member), {})
            sent = float(data.get("Energia enviada kWh", 0) or 0)
            received = float(data.get("Energia recebida kWh", 0) or 0)
            if sent > received and sent > 0:
                role = "Fornecedor"
            elif received > sent and received > 0:
                role = "Recetor"
            elif sent > 0 or received > 0:
                role = "Misto"
            else:
                role = "Sem fluxo"
            payload.append({
                "name": str(member),
                "key": self._normalizar_nome_membro(member),
                "lat": float(location.latitude),
                "lon": float(location.longitude),
                "role": role,
                "sent": sent,
                "received": received,
                "balance": float(data.get("Balanço CER €", 0) or 0),
            })
        return payload

    def _map_flows_payload(self):
        """Devolve fluxos agregados, cruzando nomes de forma tolerante."""
        if self.results is None or self.results.flows is None or self.results.flows.empty:
            return []

        df = self.results.flows.copy()
        candidates = [
            ("Origem", "Destino", "Energia kWh"),
            ("Membro de origem", "Membro de destino", "Energia enviada kWh"),
        ]
        columns = next((item for item in candidates if set(item).issubset(df.columns)), None)
        if columns is None:
            return []

        origin_col, destination_col, energy_col = columns
        location_by_key = {
            self._normalizar_nome_membro(nome): nome
            for nome in self.locations
        }
        df[energy_col] = pd.to_numeric(df[energy_col], errors="coerce").fillna(0.0)
        grouped = df.groupby([origin_col, destination_col], as_index=False)[energy_col].sum()

        flows = []
        for _, row in grouped.iterrows():
            origin_key = self._normalizar_nome_membro(row[origin_col])
            destination_key = self._normalizar_nome_membro(row[destination_col])
            if origin_key not in location_by_key or destination_key not in location_by_key:
                continue
            value = float(row[energy_col] or 0)
            if value <= 1e-9:
                continue
            flows.append({
                "origin": location_by_key[origin_key],
                "destination": location_by_key[destination_key],
                "origin_key": origin_key,
                "destination_key": destination_key,
                "value": value,
            })
        return flows

    def _build_map_html(self, provider: str = "OpenStreetMap"):
        """Constrói um mapa Leaflet/OpenStreetMap sem API Key."""
        members = self._map_members_payload()
        flows = (
            self._map_flows_payload()
            if self.map_show_flows.currentText() == "Mostrar membros e fluxos"
            else []
        )
        if members:
            center_lat = sum(item["lat"] for item in members) / len(members)
            center_lon = sum(item["lon"] for item in members) / len(members)
        else:
            center_lat, center_lon = 39.6, -8.0

        members_json = json.dumps(members, ensure_ascii=False)
        flows_json = json.dumps(flows, ensure_ascii=False)

        common_css = """
        html, body, #map { height: 100%; margin: 0; padding: 0; }
        .info { font-family: Segoe UI, Arial; min-width: 220px; line-height: 1.45; }
        .legend { position:absolute; z-index:9999; left:12px; bottom:12px; background:white;
                  padding:9px 12px; border-radius:7px; box-shadow:0 1px 5px rgba(0,0,0,.25);
                  font-family:Segoe UI,Arial; font-size:12px; }
        .empty { position:absolute; z-index:9999; top:12px; left:50%; transform:translateX(-50%);
                 background:white; padding:9px 14px; border-radius:7px;
                 box-shadow:0 1px 5px rgba(0,0,0,.25); font-family:Segoe UI,Arial; }
        """
        empty_message = (
            "" if members else
            "<div class='empty'>Adicione latitude e longitude aos membros para os mostrar no mapa.</div>"
        )

        return f"""<!DOCTYPE html><html><head><meta charset='utf-8'>
        <meta name='viewport' content='width=device-width, initial-scale=1.0'>
        <link rel='stylesheet' href='https://unpkg.com/leaflet@1.9.4/dist/leaflet.css'/>
        <style>{common_css}</style></head><body><div id='map'></div>{empty_message}<div class='legend'>
        <b>SolarShare — OpenStreetMap</b><br>Verde: fornecedor<br>Vermelho: recetor<br>Azul: misto<br>Cinzento: sem fluxo
        </div><script src='https://unpkg.com/leaflet@1.9.4/dist/leaflet.js'></script><script src='https://unpkg.com/leaflet-polylinedecorator@1.6.0/dist/leaflet.polylineDecorator.js'></script><script>
        const members={members_json}; const flows={flows_json};
        const colors={{'Fornecedor':'#2E8B57','Recetor':'#D9534F','Misto':'#2878B5','Sem fluxo':'#7A858D'}};
        const map=L.map('map',{{zoomControl:true}}).setView([{center_lat},{center_lon}],8);
        L.tileLayer('https://{{s}}.basemaps.cartocdn.com/dark_all/{{z}}/{{x}}/{{y}}{{r}}.png',{{
          maxZoom:19,
          attribution:'&copy; OpenStreetMap contributors &copy; CARTO'
        }}).addTo(map);
        const byName={{}}; const bounds=[];
        members.forEach(m=>{{
          const pos=[m.lat,m.lon]; byName[m.key]=pos; bounds.push(pos);
          L.circleMarker(pos,{{radius:9,color:'#fff',weight:2,fillColor:colors[m.role],fillOpacity:1}})
           .addTo(map)
           .bindPopup(`<div class='info'><b>${{m.name}}</b><br>Papel: ${{m.role}}<br>Energia enviada: ${{m.sent.toLocaleString('pt-PT',{{maximumFractionDigits:1}})}} kWh<br>Energia recebida: ${{m.received.toLocaleString('pt-PT',{{maximumFractionDigits:1}})}} kWh<br>Balanço CER: ${{m.balance.toLocaleString('pt-PT',{{maximumFractionDigits:2}})}} €</div>`);
        }});
        // Curvas separadas para evitar que vários fluxos fiquem sobrepostos.
        // Cada ligação recebe um desvio perpendicular diferente. Fluxos em
        // sentidos opostos são desenhados em lados opostos da linha direta.
        const maxFlow=Math.max(...flows.map(f=>f.value),1);
        const pairCounter={{}};
        const pairTotals={{}};
        flows.forEach(f=>{{
          const pair=[f.origin_key,f.destination_key].sort().join('||');
          pairTotals[pair]=(pairTotals[pair]||0)+1;
        }});

        function curvedPoints(origin, destination, slot, totalSlots, directionSign) {{
          const lat1=origin[0], lon1=origin[1], lat2=destination[0], lon2=destination[1];
          const dLat=lat2-lat1, dLon=lon2-lon1;
          const length=Math.sqrt(dLat*dLat+dLon*dLon)||0.0001;
          // Perpendicular unitária em coordenadas geográficas aproximadas.
          const pLat=-dLon/length, pLon=dLat/length;
          const centered=slot-(totalSlots-1)/2;
          const baseOffset=Math.min(Math.max(length*0.16,0.035),0.30);
          const offset=(centered*0.65+directionSign*0.75)*baseOffset;
          const midLat=(lat1+lat2)/2+pLat*offset;
          const midLon=(lon1+lon2)/2+pLon*offset;
          // Vários pontos dão uma curva visualmente suave sem plugins adicionais.
          const points=[];
          for(let i=0;i<=24;i++){{
            const t=i/24;
            const u=1-t;
            points.push([
              u*u*lat1+2*u*t*midLat+t*t*lat2,
              u*u*lon1+2*u*t*midLon+t*t*lon2
            ]);
          }}
          return points;
        }}

        flows.forEach(f=>{{
          if(!byName[f.origin_key]||!byName[f.destination_key])return;
          const pair=[f.origin_key,f.destination_key].sort().join('||');
          const slot=pairCounter[pair]||0; pairCounter[pair]=slot+1;
          const directionSign=(f.origin_key < f.destination_key)?1:-1;
          const path=curvedPoints(
            byName[f.origin_key],byName[f.destination_key],
            slot,pairTotals[pair]||1,directionSign
          );
          const weight=2+8*Math.sqrt(f.value/maxFlow);
          const line=L.polyline(path,{{
            color:'#F47C20',opacity:.82,weight:weight,lineCap:'round',lineJoin:'round'
          }}).addTo(map)
           .bindTooltip(`<b>${{f.origin}} → ${{f.destination}}</b><br>${{f.value.toLocaleString('pt-PT',{{maximumFractionDigits:1}})}} kWh`,{{sticky:true}});
          if (L.polylineDecorator) {{
            L.polylineDecorator(line,{{patterns:[{{offset:'58%',repeat:0,symbol:L.Symbol.arrowHead({{pixelSize:11,polygon:false,pathOptions:{{stroke:true,color:'#9C3E00',weight:3,opacity:.95}}}})}}]}}).addTo(map);
          }}
        }});
        if(flows.length===0 && members.length>0){{
          L.control({{position:'topright'}}).onAdd=function(){{
            const div=L.DomUtil.create('div','empty');
            div.innerHTML='Sem fluxos para mostrar. Calcule uma simulação e selecione “Mostrar membros e fluxos”.';
            return div;
          }}.addTo(map);
        }}
        if(bounds.length>1) map.fitBounds(bounds,{{padding:[30,30]}});
        else if(bounds.length===1) map.setView(bounds[0],13);
        </script></body></html>"""

    def refresh_interactive_map(self):
        if not hasattr(self, "map_provider"):
            return
        if self.map_view is not None:
            html = self._build_map_html()
            self.map_view.setHtml(html, QUrl("https://localhost/"))
        elif self.map_figure is not None:
            self.map_figure.clear()
            ax = self.map_figure.add_subplot(111)
            draw_member_map(ax, self.locations, self.results.members if self.results is not None else None)
            self.map_figure.tight_layout()
            self.map_canvas.draw()

    def open_map_in_browser(self):
        html = self._build_map_html()
        path = Path(tempfile.gettempdir()) / "solarshare_mapa.html"
        path.write_text(html, encoding="utf-8")
        webbrowser.open(path.as_uri())

    def _page_simulation(self):
        l = self._page(); card=QFrame(); card.setObjectName("Card"); form=QFormLayout(card)
        self.method=QComboBox(); self.method.addItems(["Proporcional","Fixo"])
        self.tar=QDoubleSpinBox(); self.tar.setRange(0,10); self.tar.setDecimals(5); self.tar.setValue(.05)
        self.grid_sale=QDoubleSpinBox(); self.grid_sale.setRange(0,10); self.grid_sale.setDecimals(5); self.grid_sale.setValue(.04)
        self.internal=QDoubleSpinBox(); self.internal.setRange(0,10); self.internal.setDecimals(5); self.internal.setValue(.10)
        form.addRow("Método de partilha", self.method); form.addRow("TAR €/kWh", self.tar); form.addRow("Venda à rede €/kWh", self.grid_sale); form.addRow("Venda interna €/kWh", self.internal)
        run=QPushButton("Calcular simulação"); run.clicked.connect(self.calculate); form.addRow(run); l.addWidget(card)
        self.member_results=DataTable(); l.addWidget(self.member_results)

    def _page_flows(self):
        l=self._page(); self.flow_summary=DataTable(); l.addWidget(QLabel("Matriz origem → destino")); l.addWidget(self.flow_summary)
        self.flow_detail=DataTable(); l.addWidget(QLabel("Fluxos detalhados por intervalo")); l.addWidget(self.flow_detail)
        sankey_card=QFrame(); sankey_card.setObjectName("Card"); sl=QVBoxLayout(sankey_card); self.sankey_figure=Figure(figsize=(10,5)); self.sankey_canvas=FigureCanvas(self.sankey_figure); sl.addWidget(self.sankey_canvas); l.addWidget(sankey_card)

    def _page_scenarios(self):
        l = self._page()

        card = QFrame(); card.setObjectName("Card")
        form = QFormLayout(card)

        self.scenario_type = QComboBox()
        self.scenario_type.addItems([
            "Alterar produção de um membro",
            "Saída de um membro",
        ])
        self.scenario_member = QComboBox()
        self.scenario_factor = QDoubleSpinBox()
        self.scenario_factor.setRange(0, 500)
        self.scenario_factor.setDecimals(1)
        self.scenario_factor.setValue(150)
        self.scenario_factor.setSuffix(" %")

        self.scenario_help = QLabel(
            "Selecione o cenário a comparar com a simulação base. "
            "Na saída de um membro, os respetivos consumos e produções são removidos da CER."
        )
        self.scenario_help.setWordWrap(True)

        form.addRow("Tipo de cenário", self.scenario_type)
        form.addRow("Membro", self.scenario_member)
        form.addRow("Produção no cenário", self.scenario_factor)
        form.addRow(self.scenario_help)

        b = QPushButton("Comparar cenário")
        b.clicked.connect(self.run_scenario)
        form.addRow(b)
        l.addWidget(card)

        self.scenario_type.currentTextChanged.connect(self._update_scenario_controls)

        l.addWidget(QLabel("Comparação de KPIs"))
        self.scenario_table = DataTable(); l.addWidget(self.scenario_table)

        l.addWidget(QLabel("Impacto por membro"))
        self.scenario_members_table = DataTable(); l.addWidget(self.scenario_members_table)

        self._update_scenario_controls()

    def _update_scenario_controls(self):
        is_production = self.scenario_type.currentText() == "Alterar produção de um membro"
        self.scenario_factor.setEnabled(is_production)
        self.scenario_factor.setVisible(is_production)
        label = self.scenario_factor.parentWidget().layout().labelForField(self.scenario_factor)
        if label is not None:
            label.setVisible(is_production)

        if is_production:
            self.scenario_help.setText(
                "Altera apenas a produção do membro selecionado. "
                "Exemplo: 150% representa um aumento de 50%."
            )
        else:
            self.scenario_help.setText(
                "Remove o membro da comunidade no cenário: consumo, produção, "
                "tarifa e fluxos deixam de participar no cálculo alternativo. "
                "Os dados base não são apagados."
            )

    def _page_optimization(self):
        l=self._page(); card=QFrame(); card.setObjectName("Card"); form=QFormLayout(card)
        self.opt_objective=QComboBox(); self.opt_objective.addItems(["Equilíbrio","Maximizar energia partilhada","Maximizar poupança"])
        self.investment=QDoubleSpinBox(); self.investment.setRange(0,1e12); self.investment.setSuffix(" €")
        self.opex=QDoubleSpinBox(); self.opex.setRange(0,1e9); self.opex.setSuffix(" €/ano")
        self.discount=QDoubleSpinBox(); self.discount.setRange(0,100); self.discount.setValue(5); self.discount.setSuffix(" %")
        form.addRow("Objetivo",self.opt_objective); form.addRow("Investimento",self.investment); form.addRow("OPEX anual",self.opex); form.addRow("Taxa de desconto",self.discount)
        b=QPushButton("Otimizar e avaliar investimento"); b.clicked.connect(self.run_advanced_optimization); form.addRow(b); l.addWidget(card)
        self.optimization_table=DataTable(); l.addWidget(self.optimization_table); self.financial_table=DataTable(); l.addWidget(self.financial_table)

    def run_advanced_optimization(self):
        if self.results is None: QMessageBox.warning(self,"Aviso","Calcule primeiro a simulação."); return
        self.optimization=optimize_coefficients(self.results.detail,self.members(),self.opt_objective.currentText())
        self.optimization_table.set_dataframe(self.optimization)
        annual_benefit=float(self.results.members.get("Poupança na compra €",pd.Series(dtype=float)).sum()+self.results.members.get("Balanço CER €",pd.Series(dtype=float)).sum())
        self.financial_result=financial_metrics(InvestmentConfig(self.investment.value(),self.opex.value(),20,self.discount.value()),annual_benefit)
        self.financial_table.set_dataframe(pd.DataFrame([self.financial_result]))

    def _page_consultant(self):
        l=self._page(); intro=QLabel("Consultor IA transparente: recomendações baseadas em regras e nos KPIs calculados, sem enviar dados para serviços externos."); intro.setWordWrap(True); l.addWidget(intro)
        self.consultant_table=DataTable(); l.addWidget(self.consultant_table)

    def _page_history(self):
        l = self._page()
        row = QHBoxLayout()
        self.history_name = QLineEdit()
        self.history_name.setPlaceholderText("Nome da simulação")

        save_button = QPushButton("Guardar simulação atual")
        save_button.clicked.connect(self.save_history)
        open_button = QPushButton("Abrir simulação selecionada")
        open_button.setProperty("secondary", True)
        open_button.clicked.connect(self.open_history)
        delete_button = QPushButton("Eliminar selecionada")
        delete_button.setProperty("secondary", True)
        delete_button.clicked.connect(self.delete_history)
        refresh_button = QPushButton("Atualizar histórico")
        refresh_button.setProperty("secondary", True)
        refresh_button.clicked.connect(self.refresh_history)

        row.addWidget(self.history_name)
        row.addWidget(save_button)
        row.addWidget(open_button)
        row.addWidget(delete_button)
        row.addWidget(refresh_button)
        l.addLayout(row)

        note = QLabel(
            "Guardar simulação atual conserva os ficheiros carregados, membros, tarifas, "
            "TAR BT/MT, ativos, coordenadas, configurações e resultados. "
            "No dia seguinte, selecione uma linha e clique em Abrir simulação selecionada."
        )
        note.setWordWrap(True)
        l.addWidget(note)

        self.history_table = DataTable()
        self.history_table.doubleClicked.connect(lambda _index: self.open_history())
        l.addWidget(self.history_table)
        self.refresh_history()

    def _history_selected_id(self):
        index = self.history_table.currentIndex()
        if not index.isValid():
            QMessageBox.warning(self, "Histórico", "Selecione uma simulação na tabela.")
            return None
        model = self.history_table.model()
        try:
            return int(model._df.iloc[index.row()]["ID"])
        except Exception:
            QMessageBox.warning(self, "Histórico", "Não foi possível identificar a simulação selecionada.")
            return None

    def _capture_workspace_state(self):
        # Ler as alterações que o utilizador possa ter feito diretamente na tabela.
        self._read_tariffs()
        return {
            "consumption": self.consumption,
            "production": self.production,
            "results": self.results,
            "tariffs": self.tariffs,
            "fixed_coefficients": self.fixed_coefficients,
            "network_access": self.network_access,
            "batteries": self.batteries,
            "ev_configs": self.ev_configs,
            "locations": self.locations,
            "battery_log": self.battery_log,
            "consultant": self.consultant,
            "optimization": self.optimization,
            "financial_result": getattr(self, "financial_result", None),
            "simulation_controls": {
                "method": self.method.currentText(),
                "default_tar": self.tar.value(),
                "grid_sale": self.grid_sale.value(),
                "internal_sale": self.internal.value(),
                "scenario_type": self.scenario_type.currentText(),
                "scenario_member": self.scenario_member.currentText(),
                "scenario_factor": self.scenario_factor.value(),
                "opt_objective": self.opt_objective.currentText(),
                "investment": self.investment.value(),
                "opex": self.opex.value(),
                "discount": self.discount.value(),
                "selected_page": self.nav.currentRow(),
            },
        }

    def save_history(self):
        if self.results is None:
            QMessageBox.warning(self, "Aviso", "Calcule primeiro uma simulação.")
            return
        try:
            name = self.history_name.text().strip() or "Simulação"
            ident = save_simulation(name, self.results.kpis, self._capture_workspace_state())
            self.refresh_history()
            QMessageBox.information(
                self,
                "Simulação guardada",
                f"A simulação '{name}' foi guardada com o ID {ident}.\n"
                "Pode fechar a aplicação e retomá-la mais tarde a partir do Histórico.",
            )
        except Exception as exc:
            QMessageBox.critical(self, "Erro ao guardar", f"{exc}\n\n{traceback.format_exc()}")

    def _restore_workspace_state(self, state):
        self.consumption = state.get("consumption")
        self.production = state.get("production")
        self.results = state.get("results")
        self.tariffs = state.get("tariffs", {})
        self.fixed_coefficients = state.get("fixed_coefficients", {})
        self.network_access = state.get("network_access", {})
        self.batteries = state.get("batteries", {})
        self.ev_configs = state.get("ev_configs", {})
        self.locations = state.get("locations", {})
        self.battery_log = state.get("battery_log", pd.DataFrame())
        self.consultant = state.get("consultant", pd.DataFrame())
        self.optimization = state.get("optimization", pd.DataFrame())
        if state.get("financial_result") is not None:
            self.financial_result = state.get("financial_result")

        controls = state.get("simulation_controls", {})
        self.method.setCurrentText(controls.get("method", "Proporcional"))
        self.tar.setValue(float(controls.get("default_tar", 0.05)))
        self.grid_sale.setValue(float(controls.get("grid_sale", 0.04)))
        self.internal.setValue(float(controls.get("internal_sale", 0.10)))
        self.scenario_type.setCurrentText(controls.get("scenario_type", self.scenario_type.currentText()))
        self.scenario_factor.setValue(float(controls.get("scenario_factor", 150.0)))
        self.opt_objective.setCurrentText(controls.get("opt_objective", self.opt_objective.currentText()))
        self.investment.setValue(float(controls.get("investment", 0.0)))
        self.opex.setValue(float(controls.get("opex", 0.0)))
        self.discount.setValue(float(controls.get("discount", 5.0)))

        self.refresh_members()
        scenario_member = controls.get("scenario_member", "")
        if scenario_member:
            self.scenario_member.setCurrentText(scenario_member)

        preview_df = self.consumption if self.consumption is not None else self.production
        if preview_df is not None:
            self.preview.set_dataframe(preview_df.reset_index())
            self.data_info.setText(
                f"Sessão recuperada: {len(preview_df):,} intervalos, {len(self.members())} membros"
            )
        else:
            self.preview.set_dataframe(pd.DataFrame())
            self.data_info.setText("A sessão guardada não contém dados energéticos.")

        if self.results is not None:
            self.update_results()
            self.status.setText("Simulação recuperada do histórico")
        else:
            self.status.setText("Dados e configurações recuperados do histórico")

        selected_page = int(controls.get("selected_page", 0))
        if 0 <= selected_page < self.nav.count():
            self.nav.setCurrentRow(selected_page)

    def open_history(self):
        ident = self._history_selected_id()
        if ident is None:
            return
        try:
            state = load_simulation(ident)
            if state is None:
                QMessageBox.warning(
                    self,
                    "Registo antigo",
                    "Esta simulação foi criada por uma versão anterior e contém apenas KPIs. "
                    "Não possui o estado completo necessário para retomar o trabalho.",
                )
                return
            self._restore_workspace_state(state)
            QMessageBox.information(self, "Simulação aberta", "A sessão foi recuperada com sucesso.")
        except Exception as exc:
            QMessageBox.critical(self, "Erro ao abrir", f"{exc}\n\n{traceback.format_exc()}")

    def delete_history(self):
        ident = self._history_selected_id()
        if ident is None:
            return
        answer = QMessageBox.question(
            self,
            "Eliminar simulação",
            f"Pretende eliminar definitivamente a simulação ID {ident}?",
        )
        if answer == QMessageBox.Yes:
            delete_simulation(ident)
            self.refresh_history()

    def refresh_history(self):
        rows = []
        for ident, created, name, kpis, has_state in list_simulations():
            data = json.loads(kpis)
            rows.append({
                "ID": ident,
                "Data": created,
                "Nome": name,
                "Retomável": "Sim" if has_state else "Não (só KPIs)",
                **data,
            })
        self.history_table.set_dataframe(pd.DataFrame(rows))


    def _page_engineering(self):
        l=self._page()
        card=QFrame(); card.setObjectName("Card"); form=QFormLayout(card)
        self.eng_target_coverage=QDoubleSpinBox(); self.eng_target_coverage.setRange(0,150); self.eng_target_coverage.setValue(70); self.eng_target_coverage.setSuffix(" %")
        self.eng_autonomy=QDoubleSpinBox(); self.eng_autonomy.setRange(0.25,24); self.eng_autonomy.setValue(2); self.eng_autonomy.setSuffix(" h")
        self.eng_investment=QDoubleSpinBox(); self.eng_investment.setRange(0,1e9); self.eng_investment.setValue(100000); self.eng_investment.setSuffix(" €")
        self.eng_opex=QDoubleSpinBox(); self.eng_opex.setRange(0,1e8); self.eng_opex.setValue(1000); self.eng_opex.setSuffix(" €/ano")
        self.eng_lifetime=QSpinBox(); self.eng_lifetime.setRange(1,50); self.eng_lifetime.setValue(20)
        self.eng_discount=QDoubleSpinBox(); self.eng_discount.setRange(0,30); self.eng_discount.setValue(5); self.eng_discount.setSuffix(" %")
        form.addRow("Cobertura FV alvo",self.eng_target_coverage); form.addRow("Autonomia bateria alvo",self.eng_autonomy)
        form.addRow("Investimento de referência",self.eng_investment); form.addRow("OPEX anual",self.eng_opex); form.addRow("Vida útil",self.eng_lifetime); form.addRow("Taxa de desconto",self.eng_discount)
        row=QHBoxLayout(); b=QPushButton("Dimensionar e comparar"); b.clicked.connect(self.run_engineering_analysis); row.addWidget(b); row.addStretch(); form.addRow(row); l.addWidget(card)
        self.engineering_summary=QTextEdit(); self.engineering_summary.setReadOnly(True); self.engineering_summary.setMaximumHeight(130); l.addWidget(self.engineering_summary)
        self.engineering_tabs=QComboBox(); self.engineering_tabs.addItems(["Dimensionamento FV","Dimensionamento bateria","Potência contratada","Cash-flow","Comparação de investimentos"]); self.engineering_tabs.currentTextChanged.connect(self.show_engineering_table); l.addWidget(self.engineering_tabs)
        self.engineering_table=DataTable(); l.addWidget(self.engineering_table,1)
        self.engineering_results={}

    def run_engineering_analysis(self):
        if self.consumption is None or self.production is None or self.results is None:
            QMessageBox.warning(self,"Engenharia","Carregue os dados e calcule primeiro uma simulação."); return
        members=self.members()
        pv=recommend_pv_scale(self.consumption,self.production,self.eng_target_coverage.value())
        battery=recommend_battery(self.results.detail,members,self.eng_autonomy.value())
        power=recommend_contracted_power(self.consumption)
        annual_benefit=float(self.results.members.get("Poupança na compra €",pd.Series(dtype=float)).sum()+self.results.members.get("Balanço CER €",pd.Series(dtype=float)).sum())
        cash,metrics=build_cashflow(self.eng_investment.value(),annual_benefit,self.eng_opex.value(),self.eng_lifetime.value(),self.eng_discount.value())
        comparison=compare_investments(annual_benefit,self.eng_investment.value()*0.6,self.eng_investment.value()*0.45,self.eng_investment.value(),self.eng_lifetime.value(),self.eng_discount.value())
        self.engineering_results={"Dimensionamento FV":pv,"Dimensionamento bateria":battery,"Potência contratada":power,"Cash-flow":cash,"Comparação de investimentos":comparison}
        self.engineering_summary.setPlainText("Pré-dimensionamento concluído. VAL: {0:,.2f} € | Payback simples: {1} | Benefício anual de referência: {2:,.2f} €. Validar os resultados com estudos elétricos, PVsyst/PVSOL, contratos e preços reais.".format(metrics["VAL €"],metrics["Payback simples anos"],annual_benefit))
        self.show_engineering_table()

    def show_engineering_table(self):
        if hasattr(self,"engineering_table"):
            self.engineering_table.set_dataframe(getattr(self,"engineering_results",{}).get(self.engineering_tabs.currentText(),pd.DataFrame()))

    def _page_tips(self):
        l = self._page()

        intro = QFrame(); intro.setObjectName("Card")
        il = QVBoxLayout(intro)
        title = QLabel("Como aumentar a energia partilhada e o autoconsumo")
        title.setStyleSheet("font-size: 15pt; font-weight: 650;")
        description = QLabel(
            "As recomendações abaixo são atualizadas após cada simulação. "
            "A energia partilhada aumenta quando existe excedente num membro ao mesmo tempo "
            "que existe défice noutro. O autoconsumo aumenta quando a produção é utilizada "
            "dentro da comunidade, localmente ou através da partilha."
        )
        description.setWordWrap(True)
        il.addWidget(title); il.addWidget(description)
        l.addWidget(intro)

        l.addWidget(QLabel("Recomendações prioritárias para os dados atuais"))
        self.tips_table = DataTable()
        self.tips_table.set_dataframe(pd.DataFrame([{
            "Prioridade": "—",
            "Condição": "Calcule primeiro uma simulação",
            "Ação recomendada": "Carregue consumos e produção e clique em Calcular simulação.",
            "Objetivo": "Diagnóstico",
            "Impacto esperado": "—",
            "Atenção": "As recomendações dependem da simultaneidade dos perfis de 15 minutos.",
        }]))
        l.addWidget(self.tips_table)

        principles = QFrame(); principles.setObjectName("Card")
        pl = QVBoxLayout(principles)
        principles_title = QLabel("Regras práticas")
        principles_title.setStyleSheet("font-size: 13pt; font-weight: 650;")
        principles_text = QLabel(
            "<b>Para aumentar a energia partilhada:</b><br>"
            "• criar excedente nos produtores nos mesmos intervalos em que outros membros têm défice;<br>"
            "• integrar consumidores com carga diurna, como indústria, comércio, escolas ou carregamento de veículos;<br>"
            "• deslocar consumos flexíveis para as horas de maior produção solar;<br>"
            "• dimensionar novas UPAC com base no défice simultâneo da comunidade e não apenas no consumo anual;<br>"
            "• usar armazenamento quando o excedente ocorre antes do défice que se pretende satisfazer.<br><br>"
            "<b>Para aumentar o autoconsumo:</b><br>"
            "• fazer funcionar bombas, climatização, processos, AQS e carregamento de veículos durante as horas solares;<br>"
            "• evitar sobredimensionar a produção quando já existe muita exportação à rede;<br>"
            "• instalar armazenamento quando existe excedente frequente e consumo posterior;<br>"
            "• melhorar a previsão e o controlo dos equipamentos flexíveis.<br><br>"
            "<b>Nota:</b> uma bateria instalada num produtor pode aumentar o autoconsumo local, mas também pode reduzir "
            "a energia disponível para partilhar. A estratégia deve ser escolhida conforme o objetivo da CER."
        )
        principles_text.setWordWrap(True)
        pl.addWidget(principles_title); pl.addWidget(principles_text)
        l.addWidget(principles)
        l.addStretch()

    def _build_tips(self):
        if self.results is None:
            return

        r = self.results
        k = r.kpis
        detail = r.detail
        recommendations = []

        production = float(k.get("Produção total kWh", 0))
        consumption = float(k.get("Consumo total kWh", 0))
        self_consumption_rate = float(k.get("Taxa de autoconsumo %", 0))
        coverage = float(k.get("Cobertura do consumo %", 0))
        shared = float(k.get("Energia partilhada kWh", 0))
        exported = float(k.get("Exportação à rede kWh", 0))
        imported = float(k.get("Importação da rede kWh", 0))
        max_possible = float(detail["Energia Máxima Possível"].sum()) if "Energia Máxima Possível" in detail else 0.0
        share_utilization = shared / max_possible * 100 if max_possible > 0 else 0.0
        export_rate = exported / production * 100 if production > 0 else 0.0
        import_rate = imported / consumption * 100 if consumption > 0 else 0.0

        def add(priority, condition, action, objective, impact, caution):
            recommendations.append({
                "Prioridade": priority,
                "Condição": condition,
                "Ação recomendada": action,
                "Objetivo": objective,
                "Impacto esperado": impact,
                "Atenção": caution,
            })

        if production <= 0:
            add(
                "Alta", "Não existe produção registada",
                "Adicionar uma ou mais UPAC e simular a potência por localização e perfil de carga.",
                "Autoconsumo e partilha", "Cria a energia renovável necessária para qualquer partilha.",
                "Dimensionar com perfis de 15 minutos; o consumo anual isolado não é suficiente."
            )
        else:
            if export_rate >= 20:
                add(
                    "Alta", f"{export_rate:.1f}% da produção é exportada à rede",
                    "Adicionar ou captar membros com consumo nas horas de excedente; deslocar cargas flexíveis para essas horas; avaliar armazenamento.",
                    "Energia partilhada e autoconsumo",
                    "Converte excedente exportado em consumo interno da CER.",
                    "A bateria pode reduzir a partilha imediata se for usada apenas para autoconsumo do produtor."
                )
            elif export_rate >= 5:
                add(
                    "Média", f"Existe exportação à rede equivalente a {export_rate:.1f}% da produção",
                    "Analisar os intervalos de maior exportação e programar consumos flexíveis nesses períodos.",
                    "Autoconsumo", "Reduz a energia não aproveitada dentro da comunidade.",
                    "Confirmar limites operacionais e disponibilidade das cargas."
                )

            if import_rate >= 40:
                add(
                    "Alta", f"{import_rate:.1f}% do consumo continua a ser importado da rede",
                    "Avaliar aumento de potência FV, mas apenas nos horários em que existe défice coletivo; comparar também uma solução com armazenamento.",
                    "Cobertura do consumo", "Reduz a compra à rede e pode aumentar a partilha.",
                    "Mais FV fora dos horários de défice pode apenas aumentar a exportação."
                )

            if max_possible > 0 and share_utilization < 95:
                add(
                    "Alta", f"Só {share_utilization:.1f}% da energia máxima simultaneamente partilhável foi distribuída",
                    "Rever coeficientes fixos e testar o método proporcional ou coeficientes otimizados.",
                    "Energia partilhada", "Aproxima a partilha do limite físico disponível em cada intervalo.",
                    "Os coeficientes devem respeitar as regras regulamentares e contratuais aplicáveis."
                )

            if shared <= 0 and exported > 0:
                add(
                    "Alta", "Existe excedente, mas não há energia partilhada",
                    "Procurar membros com défice simultâneo, ajustar horários de consumo ou integrar armazenamento para deslocar o excedente.",
                    "Energia partilhada", "Cria coincidência temporal entre oferta e procura.",
                    "A mera existência de consumo anual não garante simultaneidade."
                )

            if self_consumption_rate < 60:
                add(
                    "Alta", f"A taxa de autoconsumo da CER é {self_consumption_rate:.1f}%",
                    "Deslocar cargas para o período solar, rever o dimensionamento FV e avaliar bateria ou controlo inteligente de cargas.",
                    "Autoconsumo", "Aumenta a parcela da produção utilizada dentro da CER.",
                    "Priorizar primeiro alterações operacionais de baixo custo."
                )
            elif self_consumption_rate < 85:
                add(
                    "Média", f"A taxa de autoconsumo é {self_consumption_rate:.1f}%",
                    "Otimizar os horários das cargas flexíveis e identificar os membros com maior excedente não partilhado.",
                    "Autoconsumo", "Melhoria incremental do aproveitamento da produção.",
                    "Medir o efeito por intervalo de 15 minutos."
                )

            if coverage < 50:
                add(
                    "Média", f"A produção interna cobre apenas {coverage:.1f}% do consumo",
                    "Simular novas UPAC nos membros com espaço disponível e perfis complementares.",
                    "Cobertura do consumo", "Aumenta a autonomia energética da comunidade.",
                    "Não escolher a potência apenas pelo consumo anual."
                )

        if not r.diagnostics.empty:
            suppliers = r.diagnostics[r.diagnostics["Papel"] == "Fornecedor"]
            receivers = r.diagnostics[r.diagnostics["Papel"] == "Recetor"]
            no_flow = r.diagnostics[r.diagnostics["Papel"] == "Sem fluxo"]

            if len(suppliers) > 0 and len(receivers) > 0:
                supplier_names = ", ".join(suppliers["Membro"].astype(str).head(3))
                receiver_names = ", ".join(receivers["Membro"].astype(str).head(3))
                add(
                    "Informativa", f"Fornecedores: {supplier_names}; recetores: {receiver_names}",
                    "Comparar os seus perfis horários e deslocar consumo dos recetores para os períodos de excedente dos fornecedores.",
                    "Energia partilhada", "Melhora a simultaneidade entre membros.",
                    "A análise deve ser feita por mês, dia e intervalo de 15 minutos."
                )

            if len(no_flow) > 0:
                names = ", ".join(no_flow["Membro"].astype(str).head(4))
                add(
                    "Baixa", f"Membros sem fluxo de partilha: {names}",
                    "Confirmar se têm séries válidas, consumo/produção suficientes e coincidência temporal com os restantes membros.",
                    "Qualidade dos dados", "Evita membros inativos por erro ou perfil inadequado.",
                    "Um membro pode legitimamente não ter fluxo em determinados cenários."
                )

        if not recommendations:
            add(
                "Informativa", "Os principais indicadores estão equilibrados",
                "Criar cenários com alteração de potência, saída/entrada de membros e armazenamento antes de decidir investimentos.",
                "Otimização contínua", "Permite identificar melhorias marginais.",
                "Validar sempre tarifas, restrições técnicas e regras da CER."
            )

        order = {"Alta": 0, "Média": 1, "Baixa": 2, "Informativa": 3}
        recommendations.sort(key=lambda item: order.get(item["Prioridade"], 9))
        self.tips_table.set_dataframe(pd.DataFrame(recommendations))

    def _page_reports(self):
        l=self._page(); row=QHBoxLayout()
        b1=QPushButton("Exportar Excel"); b1.clicked.connect(self.export_excel); row.addWidget(b1)
        b2=QPushButton("Gerar PDF de KPIs"); b2.clicked.connect(self.export_pdf); row.addWidget(b2); row.addStretch(); l.addLayout(row)
        self.diagnostics=DataTable(); l.addWidget(QLabel("Diagnóstico por membro")); l.addWidget(self.diagnostics)

    def export_professional_report(self):
        if self.results is None: QMessageBox.warning(self,"Aviso","Calcule primeiro uma simulação."); return
        path,_=QFileDialog.getSaveFileName(self,"Guardar relatório profissional","relatorio_solarshare.pdf","PDF (*.pdf)")
        if not path:return
        try:
            export_professional_pdf(path,self.results,self.consultant,getattr(self,"financial_result",None)); QMessageBox.information(self,"Concluído","Relatório PDF criado.")
        except Exception as e: QMessageBox.critical(self,"Erro",str(e))

    def members(self):
        cols=[]
        for df in (self.consumption,self.production):
            if df is not None: cols += [c for c in df.columns if c != "Período Tarifário"]
        return list(dict.fromkeys(cols))

    def load_consumption(self): self._load("consumption")
    def load_production(self): self._load("production")
    def _load(self, target):
        path,_=QFileDialog.getOpenFileName(self,"Selecionar ficheiro","","Energia (*.xlsx *.xls *.csv)")
        if not path:return
        try:
            df=read_energy_file(path); setattr(self,target,df); self.preview.set_dataframe(df.reset_index()); self.refresh_members(); self.data_info.setText(f"{Path(path).name}: {len(df):,} intervalos, {len(df.columns)-1} membros"); self.status.setText("Dados carregados")
        except Exception as e: QMessageBox.critical(self,"Erro",str(e))

    def _canonical_member_name(self, typed_name: str) -> str:
        """Reutiliza o nome já existente, evitando duplicados por espaços/maiúsculas."""
        candidate = " ".join(str(typed_name).strip().split())
        normalized = candidate.casefold()
        for existing in self.members():
            if " ".join(str(existing).strip().split()).casefold() == normalized:
                return existing
        return candidate

    def _ensure_energy_tables(self, index: pd.DatetimeIndex):
        """Garante que consumo e produção usam exatamente a mesma grelha temporal."""
        index = pd.DatetimeIndex(index)
        if self.consumption is None:
            self.consumption = pd.DataFrame(index=index)
            self.consumption["Período Tarifário"] = "Simples"
        else:
            self.consumption = self.consumption.reindex(index)
            if "Período Tarifário" not in self.consumption.columns:
                self.consumption["Período Tarifário"] = "Simples"
            else:
                self.consumption["Período Tarifário"] = self.consumption["Período Tarifário"].fillna("Simples")

        if self.production is None:
            self.production = pd.DataFrame(index=index)
            self.production["Período Tarifário"] = "Simples"
        else:
            self.production = self.production.reindex(index)
            if "Período Tarifário" not in self.production.columns:
                self.production["Período Tarifário"] = "Simples"
            else:
                self.production["Período Tarifário"] = self.production["Período Tarifário"].fillna("Simples")

    def add_annual_member(self):
        idx = (
            self.consumption.index
            if self.consumption is not None
            else self.production.index
            if self.production is not None
            else None
        )
        if idx is None:
            QMessageBox.warning(
                self,
                "Aviso",
                "Carregue primeiro um ficheiro para definir o período temporal.",
            )
            return

        d = AnnualMemberDialog(self.members(), self)
        if d.exec() != QDialog.Accepted:
            return

        name = self._canonical_member_name(d.name.currentText())
        if not name:
            return

        idx = pd.DatetimeIndex(idx)
        self._ensure_energy_tables(idx)
        operation = d.operation.currentText()
        updated = []

        if operation in ("Consumo anual", "Consumo e produção"):
            consumption_values = annual_profile(
                idx,
                d.consumption.value(),
                d.profile.currentText(),
                False,
            )
            self.consumption.loc[:, name] = pd.Series(
                consumption_values,
                index=idx,
                dtype=float,
            )
            updated.append("consumo")

        if operation in ("Produção anual", "Consumo e produção"):
            production_values = production_annual_profile(
                idx,
                d.production.value(),
                profile=d.production_profile.currentText(),
                district=d.district.currentText(),
                manual_distribution=d.manual_distribution(),
            )
            self.production.loc[:, name] = pd.Series(
                production_values,
                index=idx,
                dtype=float,
            )
            updated.append("produção")

        # Verificação explícita antes de atualizar a interface.
        if "consumo" in updated and name not in self.consumption.columns:
            QMessageBox.critical(self, "Erro", "Não foi possível criar a série de consumo.")
            return
        if "produção" in updated and name not in self.production.columns:
            QMessageBox.critical(self, "Erro", "Não foi possível criar a série de produção.")
            return

        self.refresh_members()

        # Mostra imediatamente a tabela que acabou de ser alterada.
        preview_df = self.production if "produção" in updated else self.consumption
        self.preview.set_dataframe(preview_df.reset_index())
        self.data_info.setText(
            f"Membro '{name}' atualizado manualmente: {', '.join(updated)}. "
            f"{len(idx):,} intervalos."
        )
        self.status.setText(f"Membro '{name}' atualizado")
        QApplication.processEvents()

        totals = []
        if "consumo" in updated:
            totals.append(f"Consumo no período: {self.consumption[name].sum():,.2f} kWh")
        if "produção" in updated:
            totals.append(f"Produção no período: {self.production[name].sum():,.2f} kWh")
        QMessageBox.information(
            self,
            "Concluído",
            f"Membro '{name}' atualizado com sucesso.\n" + "\n".join(totals),
        )

    def delete_selected_member(self):
        """Remove definitivamente um membro da sessão de trabalho atual."""
        selection = self.members_table.selectionModel().selectedRows()
        if not selection:
            QMessageBox.warning(
                self,
                "Eliminar membro",
                "Selecione primeiro uma linha na tabela de membros.",
            )
            return

        row = selection[0].row()
        model_df = getattr(self.members_table._model, "_df", pd.DataFrame())
        if model_df.empty or row < 0 or row >= len(model_df):
            QMessageBox.warning(self, "Eliminar membro", "Não foi possível identificar o membro selecionado.")
            return

        member = str(model_df.iloc[row].get("Membro", "")).strip()
        if not member:
            QMessageBox.warning(self, "Eliminar membro", "O membro selecionado não é válido.")
            return

        has_consumption = self.consumption is not None and member in self.consumption.columns
        has_production = self.production is not None and member in self.production.columns
        message = (
            f"Eliminar o membro '{member}' da simulação atual?\n\n"
            f"Consumo associado: {'Sim' if has_consumption else 'Não'}\n"
            f"Produção associada: {'Sim' if has_production else 'Não'}\n\n"
            "Serão também removidas as tarifas, o nível de tensão, os coeficientes, "
            "a bateria, os veículos elétricos e a localização deste membro.\n"
            "Esta operação não altera os ficheiros Excel originais."
        )
        if QMessageBox.question(
            self,
            "Confirmar eliminação",
            message,
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        ) != QMessageBox.Yes:
            return

        if has_consumption:
            self.consumption = self.consumption.drop(columns=[member])
        if has_production:
            self.production = self.production.drop(columns=[member])

        self.tariffs.pop(member, None)
        self.network_access.pop(member, None)
        self.batteries.pop(member, None)
        self.ev_configs.pop(member, None)
        self.locations.pop(member, None)
        self.fixed_coefficients.pop(member, None)

        # Mantém coeficientes fixos válidos depois da saída do membro.
        coefficient_sum = sum(float(v) for v in self.fixed_coefficients.values())
        if coefficient_sum > 0:
            self.fixed_coefficients = {
                name: float(value) / coefficient_sum
                for name, value in self.fixed_coefficients.items()
            }

        # Os resultados anteriores deixam de representar a comunidade atual.
        self.results = None
        self.battery_log = pd.DataFrame()
        self.consultant = pd.DataFrame()
        self.optimization = pd.DataFrame()

        for table_name in (
            "member_results", "flow_summary", "flow_detail", "diagnostics",
            "consultant_table", "scenario_members_table"
        ):
            table = getattr(self, table_name, None)
            if table is not None:
                table.set_dataframe(pd.DataFrame())

        self.refresh_members()

        # Atualiza a pré-visualização com os dados restantes.
        preview_df = self.consumption if self.consumption is not None else self.production
        if preview_df is not None:
            self.preview.set_dataframe(preview_df.reset_index())
            self.data_info.setText(
                f"Membro '{member}' eliminado. Restam {len(self.members())} membro(s) e "
                f"{len(preview_df):,} intervalos."
            )
        else:
            self.preview.set_dataframe(pd.DataFrame())
            self.data_info.setText("Não existem dados energéticos carregados.")

        self.status.setText("Dados alterados — volte a calcular a simulação")
        QMessageBox.information(
            self,
            "Membro eliminado",
            f"O membro '{member}' foi eliminado da sessão atual.\n"
            "Pode agora voltar à página Simulação e calcular novamente.",
        )

    def refresh_members(self):
        members = self.members()
        self.scenario_member.clear(); self.scenario_member.addItems(members)
        self.asset_member.clear(); self.asset_member.addItems(members)

        consumption_columns = set(self.consumption.columns) if self.consumption is not None else set()
        production_columns = set(self.production.columns) if self.production is not None else set()
        availability = pd.DataFrame({
            "Membro": members,
            "Consumo disponível": [m in consumption_columns for m in members],
            "Produção disponível": [m in production_columns for m in members],
        })
        self.members_table.set_dataframe(availability)
        self.members_table.viewport().update()
        old={m:self.tariffs.get(m,MemberTariff()) for m in members}; self.tariffs=old
        self.tariff_table.setRowCount(len(members))
        for r,m in enumerate(members):
            self.tariff_table.setItem(r, 0, QTableWidgetItem(m))
            network = self.network_access.get(m, NetworkAccess("BT", self.tar.value()))
            voltage_combo = QComboBox(); voltage_combo.addItems(["BT", "MT"]); voltage_combo.setCurrentText(network.voltage_level)
            self.tariff_table.setCellWidget(r, 1, voltage_combo)
            self.tariff_table.setItem(r, 2, QTableWidgetItem(str(network.tar_eur_kwh)))
            combo = QComboBox(); combo.addItems(["Simples", "Bi-horário", "Tetra-horário"]); combo.setCurrentText(old[m].tariff_type)
            self.tariff_table.setCellWidget(r, 3, combo)
            for c, key in enumerate(["Simples", "Vazio", "Fora de vazio", "Super vazio", "Vazio normal", "Cheias", "Ponta"], start=4):
                self.tariff_table.setItem(r, c, QTableWidgetItem(str(old[m].prices.get(key, .20))))
        self.refresh_assets()

    def _read_tariffs(self):
        tariffs = {}
        network_access = {}
        for r in range(self.tariff_table.rowCount()):
            member = self.tariff_table.item(r, 0).text()
            voltage_combo = self.tariff_table.cellWidget(r, 1)
            try:
                tar_value = float(self.tariff_table.item(r, 2).text().replace(",", "."))
            except Exception:
                tar_value = self.tar.value()
            tariff_combo = self.tariff_table.cellWidget(r, 3)
            prices = {}
            for c, key in enumerate(["Simples", "Vazio", "Fora de vazio", "Super vazio", "Vazio normal", "Cheias", "Ponta"], start=4):
                try:
                    prices[key] = float(self.tariff_table.item(r, c).text().replace(",", "."))
                except Exception:
                    prices[key] = .20
            tariffs[member] = MemberTariff(tariff_combo.currentText(), prices)
            network_access[member] = NetworkAccess(voltage_combo.currentText(), tar_value)
        self.tariffs = tariffs
        self.network_access = network_access

    def config(self):
        self._read_tariffs()
        return SimulationConfig(
            method=self.method.currentText(),
            fixed_coefficients=self.fixed_coefficients,
            default_tar_eur_kwh=self.tar.value(),
            grid_sale_eur_kwh=self.grid_sale.value(),
            internal_sale_eur_kwh=self.internal.value(),
            tariffs=self.tariffs,
            network_access=self.network_access,
        )

    def calculate(self):
        if self.consumption is None or self.production is None:
            QMessageBox.warning(self, "Aviso", "Carregue consumos e produção.")
            return

        progress = QProgressDialog(
            "A preparar a simulação... 0%",
            "",
            0,
            100,
            self
        )
        progress.setWindowTitle("Calcular simulação")
        progress.setWindowModality(Qt.WindowModal)
        progress.setCancelButton(None)
        progress.setMinimumDuration(0)
        progress.setAutoClose(False)
        progress.setAutoReset(False)
        progress.setValue(0)
        progress.show()
        QApplication.processEvents()

        def atualizar_progresso(percentagem, atual, total):
            percentagem = max(0, min(int(percentagem), 100))
            progress.setValue(percentagem)
            progress.setLabelText(
                f"A calcular a simulação... {percentagem}%\n"
                f"Intervalo {atual:,} de {total:,}"
            )
            self.status.setText(
                f"Simulação em curso: {percentagem}% ({atual:,}/{total:,})"
            )
            QApplication.processEvents()

        try:
            consumption_sim = apply_ev_profiles(self.consumption, self.ev_configs)
            consumption_sim, production_sim, self.battery_log = apply_batteries(consumption_sim, self.production, self.batteries)
            self.results = run_simulation(
                consumption_sim,
                production_sim,
                self.config(),
                progress_callback=atualizar_progresso
            )
            progress.setLabelText("A atualizar resultados... 100%")
            progress.setValue(100)
            QApplication.processEvents()
            self.update_results()
            self.status.setText("Simulação concluída — 100%")
            self.nav.setCurrentRow(0)
        except Exception as e:
            self.status.setText("Erro na simulação")
            QMessageBox.critical(self, "Erro", f"{e}\n\n{traceback.format_exc()}")
        finally:
            progress.close()

    def update_results(self):
        r=self.results; mapping={"Consumo total":"Consumo total kWh","Produção total":"Produção total kWh","Autoconsumo":"Autoconsumo kWh","Energia partilhada":"Energia partilhada kWh","Importação da rede":"Importação da rede kWh","Cobertura do consumo":"Cobertura do consumo %"}
        for title,key in mapping.items(): self.kpis[title].value.setText(f"{r.kpis[key]:,.1f}" + (" %" if "%" in key else " kWh"))
        self.member_results.set_dataframe(r.members); self.flow_summary.set_dataframe(r.flow_matrix); self.flow_detail.set_dataframe(r.flows); self.diagnostics.set_dataframe(r.diagnostics); self._build_tips()
        self.consultant=build_consultant(r,r.members); self.consultant_table.set_dataframe(self.consultant)
        self.sankey_figure.clear(); sax=self.sankey_figure.add_subplot(111); draw_sankey_like(sax,r.flow_matrix); self.sankey_figure.tight_layout(); self.sankey_canvas.draw(); self.refresh_assets()
        self.figure.clear()
        ax = self.figure.add_subplot(111)
        m = r.monthly
        ax.plot(m["Mês"], m["Consumo Total"], label="Consumo")
        ax.plot(m["Mês"], m["Produção Total"], label="Produção")
        ax.plot(m["Mês"], m["Energia Partilhada Total"], label="Partilha")
        ax.legend()
        ax.tick_params(axis="x", rotation=45)
        self.figure.tight_layout()
        self.canvas.draw()

    def run_scenario(self):
        if self.results is None:
            QMessageBox.warning(self, "Aviso", "Calcule primeiro o cenário base.")
            return

        member = self.scenario_member.currentText().strip()
        if not member:
            QMessageBox.warning(self, "Aviso", "Selecione um membro.")
            return

        scenario_type = self.scenario_type.currentText()
        consumption_alt = self.consumption.copy()
        production_alt = self.production.copy()

        try:
            if scenario_type == "Saída de um membro":
                remaining = [m for m in self.members() if m != member]
                if not remaining:
                    QMessageBox.warning(
                        self,
                        "Cenário inválido",
                        "Não é possível remover o único membro da comunidade."
                    )
                    return

                if member in consumption_alt.columns:
                    consumption_alt = consumption_alt.drop(columns=[member])
                if member in production_alt.columns:
                    production_alt = production_alt.drop(columns=[member])

                scenario_name = f"Saída de {member}"
            else:
                factor = self.scenario_factor.value() / 100.0
                if member not in production_alt.columns:
                    QMessageBox.warning(
                        self,
                        "Sem produção",
                        f"O membro '{member}' não tem uma série de produção para alterar."
                    )
                    return
                production_alt[member] = production_alt[member] * factor
                scenario_name = f"Produção de {member} a {self.scenario_factor.value():.1f}%"

            alt = run_simulation(consumption_alt, production_alt, self.config())

            keys = [
                "Consumo total kWh",
                "Produção total kWh",
                "Autoconsumo kWh",
                "Energia partilhada kWh",
                "Importação da rede kWh",
                "Exportação à rede kWh",
                "Taxa de autoconsumo %",
                "Cobertura do consumo %",
                "TAR EGAC €",
            ]
            rows = []
            for key in keys:
                base = float(self.results.kpis.get(key, 0))
                scenario = float(alt.kpis.get(key, 0))
                difference = scenario - base
                variation = difference / base * 100 if abs(base) > 1e-12 else 0.0
                rows.append({
                    "Cenário": scenario_name,
                    "KPI": key,
                    "Base": base,
                    "Cenário alternativo": scenario,
                    "Diferença": difference,
                    "Variação %": variation,
                })
            self.scenario_table.set_dataframe(pd.DataFrame(rows))

            base_members = self.results.members.set_index("Membro")
            alt_members = alt.members.set_index("Membro")
            member_rows = []
            all_members = list(dict.fromkeys(list(base_members.index) + list(alt_members.index)))
            metrics = ["Energia recebida kWh", "Energia enviada kWh", "Balanço CER €"]
            for m in all_members:
                status = "Saiu da comunidade" if m not in alt_members.index else "Permanece"
                row = {"Membro": m, "Estado no cenário": status}
                for metric in metrics:
                    base_value = float(base_members.at[m, metric]) if m in base_members.index else 0.0
                    alt_value = float(alt_members.at[m, metric]) if m in alt_members.index else 0.0
                    row[f"{metric} - Base"] = base_value
                    row[f"{metric} - Cenário"] = alt_value
                    row[f"{metric} - Diferença"] = alt_value - base_value
                member_rows.append(row)
            self.scenario_members_table.set_dataframe(pd.DataFrame(member_rows))

            self.status.setText(f"Cenário calculado: {scenario_name}")
        except Exception as e:
            QMessageBox.critical(self, "Erro", f"{e}\n\n{traceback.format_exc()}")

    def export_excel(self):
        if self.results is None: QMessageBox.warning(self,"Aviso","Calcule primeiro."); return
        path,_=QFileDialog.getSaveFileName(self,"Guardar Excel","solarshare_resultados.xlsx","Excel (*.xlsx)")
        if not path:return
        with pd.ExcelWriter(path,engine="openpyxl") as w:
            self.results.members.to_excel(w,index=False,sheet_name="Membros"); self.results.monthly.to_excel(w,index=False,sheet_name="Mensal"); self.results.flow_matrix.to_excel(w,index=False,sheet_name="Matriz Fluxos"); self.results.flows.to_excel(w,index=False,sheet_name="Fluxos"); self.results.diagnostics.to_excel(w,index=False,sheet_name="Diagnostico"); self.results.detail.to_excel(w,index=False,sheet_name="Detalhe")
        QMessageBox.information(self,"Concluído","Excel exportado.")

    def export_pdf(self):
        if self.results is None: QMessageBox.warning(self,"Aviso","Calcule primeiro."); return
        path,_=QFileDialog.getSaveFileName(self,"Guardar PDF","solarshare_kpis.pdf","PDF (*.pdf)")
        if not path:return
        try:
            from reportlab.lib import colors
            from reportlab.lib.pagesizes import A4, landscape
            from reportlab.lib.styles import getSampleStyleSheet
            from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
            styles=getSampleStyleSheet(); doc=SimpleDocTemplate(path,pagesize=landscape(A4),rightMargin=28,leftMargin=28,topMargin=28,bottomMargin=28)
            story=[Paragraph("SolarShare — Relatório de KPIs",styles["Title"]),Spacer(1,12)]
            data=[["KPI","Valor"]]+[[k,f"{v:,.2f}"] for k,v in self.results.kpis.items()]
            table=Table(data,colWidths=[260,160]); table.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#15232E")),("TEXTCOLOR",(0,0),(-1,0),colors.white),("GRID",(0,0),(-1,-1),.4,colors.grey),("PADDING",(0,0),(-1,-1),7)])); story += [table,Spacer(1,18),Paragraph("Resultados por membro",styles["Heading2"])]
            m=self.results.members.round(2); rows=[list(m.columns)]+m.values.tolist(); mt=Table(rows,repeatRows=1); mt.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#EDF2F5")),("GRID",(0,0),(-1,-1),.25,colors.grey),("FONTSIZE",(0,0),(-1,-1),7)])); story.append(mt); doc.build(story)
            QMessageBox.information(self,"Concluído","PDF criado.")
        except Exception as e: QMessageBox.critical(self,"Erro PDF",str(e))
