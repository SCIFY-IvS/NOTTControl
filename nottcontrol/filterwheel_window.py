from pathlib import Path

from PyQt5.QtWidgets import QMainWindow
from PyQt5.QtCore import QTimer, pyqtSignal
from PyQt5.uic import loadUi
from nottcontrol import config
from nottcontrol.app_icon import install_nott_logo_header

from nottcontrol.components.filterwheel.SMD_driver_ethernet import SMD_driver_ethernet
from nottcontrol.filterwheel_positions import (
    FilterWheelPositions,
    load_filter_wheel_positions,
)

_UI_PATH = Path(__file__).with_name("filterwheel.ui")


class FilterWheelWindow(QMainWindow):
    closing = pyqtSignal()

    def __init__(self, parent, redis_client):
            super(FilterWheelWindow, self).__init__()

            self.parent = parent
            self.last_position_steps: float | None = None
            self.wheel: FilterWheelPositions = load_filter_wheel_positions()

            self.ui = loadUi(str(_UI_PATH), self)
            install_nott_logo_header(self, title="Filter wheel")
            self._prepare_selector()

            ip = config["FILTERWHEEL"]["ip"]
            port = int(config["FILTERWHEEL"]["port"])

            self.driver = SMD_driver_ethernet(ip, port)

            self.ui.btn_move.clicked.connect(self.move)
            self.ui.btn_home.clicked.connect(self.home)

            self.t = QTimer()
            self.t.timeout.connect(self.refresh)
            self.t.start(1000)

    def _prepare_selector(self) -> None:
        """List each configured stop. The step count is the item data."""
        combo = self.ui.cb_pos
        combo.clear()
        for label, steps in self.wheel.selector_entries():
            combo.addItem(label, steps)
        combo.setGeometry(combo.x(), combo.y(), 280, max(combo.height(), 32))
        position = self.ui.lbl_position
        position.setGeometry(
            position.x(), position.y(), 360, max(position.height(), 22)
        )
        position.setText(self.wheel.format_position(None))

    def refresh(self):
        try:
            position = self.driver.get_position(quiet=True)
            self.last_position_steps = position
            self.ui.lbl_position.setText(self.wheel.format_position(position))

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
