from pathlib import Path

from PyQt5.QtCore import Qt, QTimer, pyqtSignal
from PyQt5.QtWidgets import (
    QGridLayout,
    QHBoxLayout,
    QMainWindow,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)
from PyQt5.uic import loadUi
from nottcontrol import config
from nottcontrol.app_icon import install_nott_logo_header

from nottcontrol.components.filterwheel.SMD_driver_ethernet import SMD_driver_ethernet
from nottcontrol.components.filterwheel_graphic import FilterWheelGraphic
from nottcontrol.filterwheel_positions import (
    FilterWheelPositions,
    load_filter_wheel_positions,
)
from nottcontrol.theme import (
    ERROR_LABEL_STYLE,
    PANEL_BUTTON_SECONDARY_STYLE,
    PANEL_BUTTON_STYLE,
    PANEL_FIELD_STYLE,
    PANEL_LABEL_BOLD_STYLE,
    VALUE_READOUT_STYLE,
)

_UI_PATH = Path(__file__).with_name("filterwheel.ui")

# Disc box for this window. The main-window wheel keeps the compact default.
_LARGE_WHEEL_SPAN = 440
_BUTTON_SIZE = (168, 40)


class FilterWheelWindow(QMainWindow):
    closing = pyqtSignal()

    def __init__(self, parent, redis_client):
        super(FilterWheelWindow, self).__init__()

        self.parent = parent
        self.last_position_steps: float | None = None
        self.wheel: FilterWheelPositions = load_filter_wheel_positions()

        self.ui = loadUi(str(_UI_PATH), self)
        self._arrange_controls()
        install_nott_logo_header(self, title="Filter wheel")
        self._prepare_selector()
        self.setMinimumSize(880, 560)
        self.resize(960, 640)

        ip = config["FILTERWHEEL"]["ip"]
        port = int(config["FILTERWHEEL"]["port"])

        self.driver = SMD_driver_ethernet(ip, port)

        self.ui.btn_move.clicked.connect(self.move)
        self.ui.btn_home.clicked.connect(self.home)

        self.t = QTimer()
        self.t.timeout.connect(self.refresh)
        self.t.start(1000)

    def _arrange_controls(self) -> None:
        """Put the large wheel beside the move and home controls."""
        root = self.ui.centralwidget
        for name in ("label_2", "label_5", "lbl_status"):
            widget = root.findChild(QWidget, name)
            if widget is not None:
                widget.hide()

        self.ui.label.setText("Current position")
        self.ui.label.setStyleSheet(PANEL_LABEL_BOLD_STYLE)
        self.ui.label_3.setText("Stop")
        self.ui.label_3.setStyleSheet(PANEL_LABEL_BOLD_STYLE)
        self.ui.lbl_position.setStyleSheet(VALUE_READOUT_STYLE)
        self.ui.lbl_position.setMinimumHeight(32)
        self.ui.cb_pos.setStyleSheet(PANEL_FIELD_STYLE)
        self.ui.cb_pos.setMinimumHeight(36)
        self.ui.cb_pos.setMinimumWidth(240)

        self.ui.btn_move.setText("Move to stop")
        self.ui.btn_home.setText("Home")
        self.ui.btn_move.setStyleSheet(PANEL_BUTTON_STYLE)
        self.ui.btn_home.setStyleSheet(PANEL_BUTTON_SECONDARY_STYLE)
        # The shared theme's min-height and border otherwise give the two
        # buttons different boxes. Both actions use one size.
        self.ui.btn_move.setFixedSize(*_BUTTON_SIZE)
        self.ui.btn_home.setFixedSize(*_BUTTON_SIZE)
        self.ui.btn_move.setCursor(Qt.PointingHandCursor)
        self.ui.btn_home.setCursor(Qt.PointingHandCursor)

        self.ui.label_error.setStyleSheet(ERROR_LABEL_STYLE)
        self.ui.label_error.setWordWrap(True)
        self.ui.label_error.setMinimumHeight(36)

        form = QWidget(root)
        grid = QGridLayout(form)
        grid.setContentsMargins(8, 8, 8, 8)
        grid.setHorizontalSpacing(16)
        grid.setVerticalSpacing(14)
        grid.addWidget(self.ui.label, 0, 0, Qt.AlignLeft)
        grid.addWidget(self.ui.lbl_position, 0, 1)
        grid.addWidget(self.ui.label_3, 1, 0, Qt.AlignLeft)
        grid.addWidget(self.ui.cb_pos, 1, 1)
        buttons = QHBoxLayout()
        buttons.setSpacing(12)
        buttons.addWidget(self.ui.btn_move)
        buttons.addWidget(self.ui.btn_home)
        buttons.addStretch(1)
        grid.addLayout(buttons, 2, 0, 1, 2)
        grid.addWidget(self.ui.label_error, 3, 0, 1, 2)
        grid.setColumnStretch(1, 1)
        grid.setRowStretch(4, 1)

        graphic = FilterWheelGraphic(self.wheel, root, span=_LARGE_WHEEL_SPAN)
        graphic.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        self.ui.wheel_graphic = graphic

        column = QVBoxLayout()
        column.setSpacing(0)
        column.addWidget(form)
        column.addStretch(1)

        outer = QHBoxLayout(root)
        outer.setContentsMargins(28, 12, 28, 20)
        outer.setSpacing(32)
        outer.addLayout(column, 1)
        outer.addWidget(graphic, 0, Qt.AlignTop)

    def _prepare_selector(self) -> None:
        """List each configured stop. The step count is the item data."""
        combo = self.ui.cb_pos
        combo.clear()
        for label, steps in self.wheel.selector_entries():
            combo.addItem(label, steps)
        self.ui.lbl_position.setText(self.wheel.format_position(None))

    def refresh(self):
        try:
            position = self.driver.get_position(quiet=True)
            self.last_position_steps = position
            self.ui.lbl_position.setText(self.wheel.format_position(position))
            graphic = getattr(self.ui, "wheel_graphic", None)
            if graphic is not None:
                graphic.set_steps(position)

            if self.driver.is_error_active():
                self.ui.label_error.setText(
                    f"Filterwheel reports error: {self.driver.estatus}"
                )
            else:
                self.ui.label_error.clear()
        except Exception as e:
            self.ui.label_error.setText(str(e))

    def move(self):
        try:
            steps = self.ui.cb_pos.currentData()
            if steps is None:
                raise ValueError("No filter-wheel position selected")
            # Same command the driver already sends: MCON:RUNA,<steps>.
            self.driver.move_absolute_steps(int(steps))
        except Exception as e:
            print(e)
            self.ui.label_error.setText(str(e))

    def home(self):
        try:
            self.driver.run_homing_procedure()
        except Exception as e:
            print(e)
            self.ui.label_error.setText(str(e))

    def closeEvent(self, *args):
        self.t.stop()
        self.closing.emit()
        super().closeEvent(*args)
