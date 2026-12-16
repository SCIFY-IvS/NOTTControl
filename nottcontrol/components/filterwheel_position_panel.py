"""Main-window readout for the cold filter-wheel position."""

from __future__ import annotations

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QGridLayout, QGroupBox, QLabel, QVBoxLayout, QWidget

from nottcontrol.components.delay_lines_panel import PANEL_STYLE, _name_style
from nottcontrol.filterwheel_positions import FilterWheelPositions, WheelStop


def _position_style(matched: WheelStop | str | None, *, missing: bool) -> str:
    if missing or matched is None:
        color = "rgb(140, 140, 140)"
    elif matched == "Home":
        color = "rgb(80, 70, 150)"
    else:
        name = matched.label.upper()
        if name == "OPEN":
            color = "rgb(0, 140, 70)"
        elif name == "CLOSE":
            color = "rgb(50, 129, 140)"
        else:
            color = "rgb(40, 40, 40)"
    return f'font: 700 10pt "Segoe UI"; color: {color};'


class FilterWheelPositionPanel(QWidget):
    """One row: the named stop and the encoder steps, or an em dash."""

    def __init__(self, wheel: FilterWheelPositions, parent=None):
        super().__init__(parent)
        self._wheel = wheel
        self.setStyleSheet(PANEL_STYLE)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(4, 4, 4, 4)
        outer.setSpacing(4)

        box = QGroupBox("Cold filter wheel")
        grid = QGridLayout(box)
        grid.setColumnStretch(1, 1)
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(4)

        name = QLabel("Position")
        name.setStyleSheet(_name_style())
        self._value = QLabel("—")
        self._value.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        self._value.setStyleSheet(_position_style(None, missing=True))
        grid.addWidget(name, 0, 0)
        grid.addWidget(self._value, 0, 1)
        outer.addWidget(box)
        self.set_steps(None)

    def set_steps(self, steps: float | None) -> None:
        self._value.setText(self._wheel.format_position(steps))
        matched = None if steps is None else self._wheel.match(steps)
        self._value.setStyleSheet(_position_style(matched, missing=steps is None))
