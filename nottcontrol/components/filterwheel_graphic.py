"""Drawn cold-filter wheel for the main-window position readout.

Steps increase clockwise from 12 o'clock. One full turn is the
``full_turn_steps`` count in ``filterwheel_positions.ini`` (200). The
wheel is rotated so the current step count sits under a fixed pointer
at the top. Home is -4, the same place as 196, four steps before the
LR-prism stop, so both counts use one angle.

Sector edges are the midpoints between the configured stops. The two
OPEN stops share a colour, and the two CLOSE stops share another.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from PyQt5.QtCore import QPointF, Qt
from PyQt5.QtGui import QColor, QPainter, QPen
from PyQt5.QtWidgets import QWidget

from nottcontrol.filterwheel_positions import FilterWheelPositions

OPEN_COLOUR = QColor(0, 140, 70)
CLOSE_COLOUR = QColor(50, 129, 140)
PRISM_COLOUR = QColor(196, 123, 43)
HOME_COLOUR = QColor(80, 70, 150)
POINTER_COLOUR = QColor(30, 30, 30)


@dataclass(frozen=True)
class WheelSector:
    """One painted slice. ``start_steps`` is its clockwise edge."""

    label: str
    start_steps: float
    width_steps: float


def clockwise_degrees(steps: float, full_turn_steps: int) -> float:
    """Clockwise angle from 12 o'clock, in degrees, on ``[0, 360)``."""
    if full_turn_steps <= 0:
        raise ValueError("full_turn_steps must be positive")
    wrapped = float(steps) % full_turn_steps
    return wrapped / full_turn_steps * 360.0


def wheel_rotation_degrees(steps: float, full_turn_steps: int) -> float:
    """Painter rotation, in degrees, that brings ``steps`` to 12 o'clock.

    Qt rotates the coordinate system clockwise for a positive angle, which
    carries the drawing clockwise. A negative rotation of the step's own
    clockwise angle puts that step under the pointer.
    """
    return -clockwise_degrees(steps, full_turn_steps)


def steps_under_pointer(rotation_degrees: float, full_turn_steps: int) -> float:
    """Step count that a rotation leaves at 12 o'clock."""
    if full_turn_steps <= 0:
        raise ValueError("full_turn_steps must be positive")
    clock = (-rotation_degrees) % 360.0
    return clock / 360.0 * full_turn_steps


def sectors_for(wheel: FilterWheelPositions) -> tuple[WheelSector, ...]:
    """Slices running from midpoint to midpoint around the configured stops."""
    stops = wheel.stops
    if not stops:
        return ()
    full = wheel.full_turn_steps
    sectors: list[WheelSector] = []
    count = len(stops)
    for index, stop in enumerate(stops):
        previous = stops[(index - 1) % count]
        following = stops[(index + 1) % count]
        gap_before = (stop.steps - previous.steps) % full
        gap_after = (following.steps - stop.steps) % full
        start = (stop.steps - gap_before / 2.0) % full
        width = gap_before / 2.0 + gap_after / 2.0
        sectors.append(WheelSector(stop.label, start, width))
    return tuple(sectors)


def sector_at(sectors: tuple[WheelSector, ...], steps: float, full_turn_steps: int) -> WheelSector | None:
    """Return the slice that contains ``steps``, or None on an exact far edge."""
    wrapped = float(steps) % full_turn_steps
    for sector in sectors:
        travelled = (wrapped - sector.start_steps) % full_turn_steps
        if travelled < sector.width_steps:
            return sector
    return None


def sector_colour(label: str) -> QColor:
    name = label.strip().upper()
    if name == "OPEN":
        return OPEN_COLOUR
    if name == "CLOSE":
        return CLOSE_COLOUR
    return PRISM_COLOUR


def _pie_sixteenths(start_steps: float, width_steps: float, full_turn_steps: int) -> tuple[int, int]:
    """Qt ``drawPie`` start and span. Zero is 3 o'clock and positive is counter-clockwise."""
    start_clock = clockwise_degrees(start_steps, full_turn_steps)
    width_degrees = width_steps / full_turn_steps * 360.0
    start_qt = int(round((90.0 - start_clock) * 16.0))
    span_qt = int(round(-width_degrees * 16.0))
    return start_qt, span_qt


class FilterWheelGraphic(QWidget):
    """The wheel, rotated to the same step count the position label shows."""

    def __init__(self, wheel: FilterWheelPositions, parent=None):
        super().__init__(parent)
        self._wheel = wheel
        self._sectors = sectors_for(wheel)
        self._steps: float | None = None
        self.setMinimumSize(248, 196)

    def set_steps(self, steps: float | None) -> None:
        self._steps = None if steps is None else float(steps)
        self.update()

    def steps(self) -> float | None:
        return self._steps

    def rotation_degrees(self) -> float:
        if self._steps is None:
            return 0.0
        return wheel_rotation_degrees(self._steps, self._wheel.full_turn_steps)

    def dial_geometry(self) -> tuple[float, float, float]:
        """Center and radius of the disc, in widget pixels."""
        side = min(self.width(), max(self.height() - 22, 1))
        return self.width() / 2.0, side / 2.0, side * 0.40

    def sizeHint(self):
        from PyQt5.QtCore import QSize

        return QSize(248, 196)

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        cx, cy, radius = self.dial_geometry()
        painter.translate(cx, cy)
        painter.rotate(self.rotation_degrees())
        self._paint_sectors(painter, radius)
        self._paint_home_mark(painter, radius)
        painter.resetTransform()
        if self._steps is not None:
            self._paint_pointer(painter, cx, cy, radius)
        self._paint_legend(painter)

    def _paint_sectors(self, painter: QPainter, radius: float) -> None:
        full = self._wheel.full_turn_steps
        rect = (-radius, -radius, 2 * radius, 2 * radius)
        for sector in self._sectors:
            start, span = _pie_sixteenths(sector.start_steps, sector.width_steps, full)
            colour = sector_colour(sector.label)
            painter.setPen(QPen(QColor(255, 255, 255), 1.5))
            painter.setBrush(colour)
            painter.drawPie(
                int(round(rect[0])),
                int(round(rect[1])),
                int(round(rect[2])),
                int(round(rect[3])),
                start,
                span,
            )
        hub = radius * 0.28
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(248, 248, 248))
        painter.drawEllipse(QPointF(0, 0), hub, hub)

    def _paint_home_mark(self, painter: QPainter, radius: float) -> None:
        clock = math.radians(
            clockwise_degrees(self._wheel.home_equivalent_steps, self._wheel.full_turn_steps)
        )
        inner = radius * 0.78
        outer = radius * 0.98
        painter.setPen(QPen(HOME_COLOUR, 2.5))
        painter.drawLine(
            QPointF(inner * math.sin(clock), -inner * math.cos(clock)),
            QPointF(outer * math.sin(clock), -outer * math.cos(clock)),
        )

    def _paint_pointer(self, painter: QPainter, cx: float, cy: float, radius: float) -> None:
        tip_y = cy - radius - 1
        painter.setPen(Qt.NoPen)
        painter.setBrush(POINTER_COLOUR)
        painter.drawPolygon(
            QPointF(cx, tip_y),
            QPointF(cx - 6, tip_y - 11),
            QPointF(cx + 6, tip_y - 11),
        )

    def _paint_legend(self, painter: QPainter) -> None:
        painter.setPen(QColor(40, 40, 40))
        font = painter.font()
        font.setPointSize(8)
        painter.setFont(font)
        entries = (
            (PRISM_COLOUR, "LR-prism"),
            (OPEN_COLOUR, "OPEN"),
            (CLOSE_COLOUR, "CLOSE"),
        )
        y = self.height() - 16
        metrics = painter.fontMetrics()
        widths = [10 + 4 + metrics.horizontalAdvance(label) for _colour, label in entries]
        total = sum(widths) + 12 * (len(entries) - 1)
        x = max(4.0, (self.width() - total) / 2.0)
        for (colour, label), width in zip(entries, widths):
            painter.setBrush(colour)
            painter.setPen(Qt.NoPen)
            painter.drawRect(int(x), y, 10, 10)
            painter.setPen(QColor(40, 40, 40))
            painter.drawText(int(x) + 14, y + 9, label)
            x += width + 12
