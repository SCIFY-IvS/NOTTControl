"""Cold filter-wheel position on the main GUI and in the selector.

Stops, labels, home, and the full-turn count come from
``filterwheel_positions.ini``. Choosing a stop calls
``move_absolute_steps``, which sends ``MCON:RUNA``. These tests never
construct the live main window or the filter-wheel window, and they
never open a real socket.
"""

from __future__ import annotations

import io
import os
import socket
import sys
import tempfile
import textwrap
import time
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as _np

if not hasattr(_np, "in1d"):
    _np.in1d = _np.isin

_REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_REPO))
try:
    import nottcontrol as _nottcontrol
except Exception:
    sys.modules.pop("nottcontrol", None)
    import types

    _pkg_dir = _REPO / "nottcontrol"
    _nottcontrol = types.ModuleType("nottcontrol")
    _nottcontrol.__path__ = [str(_pkg_dir)]
    _nottcontrol.__file__ = str(_pkg_dir / "__init__.py")
    _nottcontrol.__package__ = "nottcontrol"
    sys.modules["nottcontrol"] = _nottcontrol
    from nottcontrol.config import Config

    _config_path = os.path.join(_pkg_dir, "config.ini")
    _nottcontrol.config = Config(
        _config_path,
        inline_comment_prefixes="#",
        comment_prefixes="#",
    )
    _nottcontrol.sensor_config_path = os.path.join(_pkg_dir, "sensors.ini")
    _nottcontrol.cryo_status_config_path = os.path.join(_pkg_dir, "cryo_status.ini")

from PyQt5.QtGui import QColor
from PyQt5.QtWidgets import QApplication, QComboBox, QLabel

from nottcontrol.components.filterwheel.SMD_driver_ethernet import (
    SMD_driver_ethernet,
)
from nottcontrol.components.filterwheel_graphic import (
    CLOSE_COLOUR,
    OPEN_COLOUR,
    PRISM_COLOUR,
    FilterWheelGraphic,
    clockwise_degrees,
    sector_at,
    sectors_for,
    steps_under_pointer,
    wheel_rotation_degrees,
)
from nottcontrol.components.filterwheel_position_panel import (
    FilterWheelPositionPanel,
)
from nottcontrol.filterwheel_positions import (
    load_filter_wheel_positions,
)
from nottcontrol.filterwheel_window import FilterWheelWindow


_APP: QApplication | None = None

EXPECTED_STOPS = (
    ("LR-prism (0)", 0),
    ("OPEN (40)", 40),
    ("CLOSE (80)", 80),
    ("CLOSE (120)", 120),
    ("OPEN (160)", 160),
)


def _qapp() -> QApplication:
    global _APP
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    _APP = app
    return app


class _AckSocket:
    """Accepts one command and returns an empty SMD4 acknowledgement."""

    sent = b""

    def __init__(self, *args, **kwargs):
        self.timeout = None

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def settimeout(self, timeout):
        self.timeout = timeout

    def connect(self, peer):
        self.peer = peer

    def sendall(self, payload: bytes):
        _AckSocket.sent += payload

    def recv(self, _size: int) -> bytes:
        return b"0,0\r\n"


class _Label:
    def __init__(self) -> None:
        self.text = ""

    def setText(self, text: str) -> None:
        self.text = text

    def clear(self) -> None:
        self.text = ""

    def setGeometry(self, *args) -> None:
        return None

    def height(self) -> int:
        return 16

    def x(self) -> int:
        return 0

    def y(self) -> int:
        return 0


class FilterWheelPositionTests(unittest.TestCase):
    def test_config_lists_the_five_stops_and_home(self) -> None:
        wheel = load_filter_wheel_positions()
        self.assertEqual(wheel.full_turn_steps, 200)
        self.assertEqual(wheel.home_steps, -4)
        self.assertEqual(wheel.home_equivalent_steps, 196)
        self.assertEqual(
            [(stop.label, stop.steps) for stop in wheel.stops],
            [
                ("LR-prism", 0),
                ("OPEN", 40),
                ("CLOSE", 80),
                ("CLOSE", 120),
                ("OPEN", 160),
            ],
        )
        self.assertEqual(wheel.selector_entries(), EXPECTED_STOPS)

    def test_home_must_be_the_same_place_as_its_equivalent(self) -> None:
        text = textwrap.dedent(
            """\
            [WHEEL]
            full_turn_steps = 200
            home_steps = -4
            home_equivalent_steps = 10

            [POSITIONS]
            0 = LR-prism
            """
        )
        with tempfile.NamedTemporaryFile("w", suffix=".ini", delete=False) as handle:
            handle.write(text)
            path = handle.name
        try:
            with self.assertRaises(ValueError):
                load_filter_wheel_positions(path)
        finally:
            os.unlink(path)

    def test_position_text_names_stops_and_both_home_counts(self) -> None:
        wheel = load_filter_wheel_positions()
        self.assertEqual(wheel.format_position(None), "—")
        self.assertEqual(wheel.format_position(0), "LR-prism · 0 steps")
        self.assertEqual(wheel.format_position(40), "OPEN · 40 steps")
        self.assertEqual(wheel.format_position(40.2), "OPEN · 40.2 steps")
        self.assertEqual(wheel.format_position(80), "CLOSE · 80 steps")
        self.assertEqual(wheel.format_position(120), "CLOSE · 120 steps")
        self.assertEqual(wheel.format_position(160), "OPEN · 160 steps")
        self.assertEqual(wheel.format_position(-4), "Home · -4 steps")
        self.assertEqual(wheel.format_position(196), "Home · 196 steps")
        self.assertEqual(wheel.format_position(100), "100 steps")

    def test_selector_choice_sends_the_existing_absolute_move(self) -> None:
        _qapp()
        wheel = load_filter_wheel_positions()
        combo = QComboBox()
        for label, steps in wheel.selector_entries():
            combo.addItem(label, steps)
        self.assertEqual(
            [combo.itemText(index) for index in range(combo.count())],
            [label for label, _steps in EXPECTED_STOPS],
        )
        driver = SMD_driver_ethernet("192.0.2.10", 11312, connect=False)
        window = type("Window", (), {})()
        window.ui = type("Ui", (), {"cb_pos": combo, "label_error": _Label()})()
        window.driver = driver
        with patch(
            "nottcontrol.components.filterwheel.SMD_driver_ethernet.socket.socket",
            _AckSocket,
        ):
            for index, (label, steps) in enumerate(EXPECTED_STOPS):
                _AckSocket.sent = b""
                combo.setCurrentIndex(index)
                self.assertEqual(combo.currentText(), label)
                self.assertEqual(combo.currentData(), steps)
                FilterWheelWindow.move(window)
                self.assertEqual(window.ui.label_error.text, "")
                self.assertEqual(_AckSocket.sent, f"MCON:RUNA,{steps}\r\n".encode())

    def test_home_button_still_runs_the_homing_procedure(self) -> None:
        class _Driver:
            def __init__(self) -> None:
                self.homed = False

            def run_homing_procedure(self) -> None:
                self.homed = True

            def move_absolute_steps(self, steps: int) -> None:
                raise AssertionError(f"home must not send RUNA {steps}")

        window = type("Window", (), {})()
        window.driver = _Driver()
        window.ui = type("Ui", (), {"label_error": _Label()})()
        FilterWheelWindow.home(window)
        self.assertTrue(window.driver.homed)

    def test_window_refresh_stores_the_reading_for_the_main_gui(self) -> None:
        class _Driver:
            def get_position(self, *, quiet: bool = False) -> float:
                self.quiet = quiet
                return 196.0

            def is_error_active(self) -> bool:
                return False

        driver = _Driver()
        window = type("Window", (), {})()
        window.driver = driver
        window.wheel = load_filter_wheel_positions()
        window.last_position_steps = None
        window.ui = type(
            "Ui", (), {"lbl_position": _Label(), "label_error": _Label()}
        )()
        FilterWheelWindow.refresh(window)
        self.assertTrue(driver.quiet)
        self.assertEqual(window.last_position_steps, 196.0)
        self.assertEqual(window.ui.lbl_position.text, "Home · 196 steps")

    def test_dashboard_shows_the_name_and_skips_a_second_session(self) -> None:
        _qapp()
        from nottcontrol.scifygui import MainWindow

        wheel = load_filter_wheel_positions()
        panel = FilterWheelPositionPanel(wheel)
        self.assertEqual(panel._value.text(), "—")
        panel.set_steps(80)
        self.assertEqual(panel._value.text(), "CLOSE · 80 steps")
        panel.set_steps(160)
        self.assertEqual(panel._value.text(), "OPEN · 160 steps")
        panel.set_steps(None)
        self.assertEqual(panel._value.text(), "—")

        class _MustNotConnect:
            def __init__(self, *args, **kwargs):
                raise AssertionError("opened a second SMD4 session")

        cached = type(
            "Window",
            (),
            {"last_position_steps": 40, "driver": object()},
        )()
        gui = type("Gui", (), {"filterwheel_window": cached})()
        with patch(
            "nottcontrol.components.filterwheel.SMD_driver_ethernet.socket.socket",
            _MustNotConnect,
        ):
            self.assertEqual(MainWindow._read_filter_wheel_position_steps(gui), 40)

        gui.filterwheel_window = None
        self.assertTrue(SMD_driver_ethernet._io_lock.acquire(blocking=False))
        try:
            with patch(
                "nottcontrol.components.filterwheel.SMD_driver_ethernet.socket.socket",
                _MustNotConnect,
            ):
                self.assertIsNone(MainWindow._read_filter_wheel_position_steps(gui))
        finally:
            SMD_driver_ethernet._io_lock.release()

    def test_refresh_status_does_not_wait_on_a_slow_position_read(self) -> None:
        from nottcontrol.scifygui import MainWindow

        class _HangingSocket:
            def __init__(self, *args, **kwargs):
                self.timeout = None

            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

            def settimeout(self, timeout):
                self.timeout = timeout

            def connect(self, peer):
                return None

            def sendall(self, payload: bytes):
                return None

            def recv(self, _size: int) -> bytes:
                if self.timeout is None or self.timeout > 1.0:
                    time.sleep(5)
                raise socket.timeout("timed out")

        class _Panel:
            def __init__(self) -> None:
                self.steps = "unset"

            def set_steps(self, steps) -> None:
                self.steps = steps

        class _Gui:
            filterwheel_window = None

            def __init__(self) -> None:
                self.filter_wheel_position_panel = _Panel()

            def load_dl_status(self):
                return None

            def load_tt_status(self):
                return None

            def load_shutter_status(self):
                return None

            def load_camera_status(self):
                return None

            def _poll_cryo_opc(self) -> bool:
                return False

            def _apply_cryo_cache_to_display(self):
                return None

            def _refresh_filter_wheel_position(self):
                self.filter_wheel_position_panel.set_steps(
                    MainWindow._read_filter_wheel_position_steps(self)
                )

        gui = _Gui()
        started = time.perf_counter()
        with patch(
            "nottcontrol.components.filterwheel.SMD_driver_ethernet.socket.socket",
            _HangingSocket,
        ), redirect_stdout(io.StringIO()):
            MainWindow.refresh_status(gui)
        self.assertLess(time.perf_counter() - started, 1.0)
        self.assertIsNone(gui.filter_wheel_position_panel.steps)


class WheelGraphicTests(unittest.TestCase):
    """Angle of each named stop. Offscreen only: no main window, no socket."""

    def test_each_stop_rotates_to_the_pointer(self) -> None:
        full = 200
        expected = {
            0: 0.0,
            40: 72.0,
            80: 144.0,
            120: 216.0,
            160: 288.0,
        }
        for steps, clock in expected.items():
            self.assertAlmostEqual(clockwise_degrees(steps, full), clock)
            rotation = wheel_rotation_degrees(steps, full)
            self.assertAlmostEqual(rotation, -clock)
            self.assertAlmostEqual(steps_under_pointer(rotation, full), steps)

    def test_home_counts_share_one_angle_inside_the_prism(self) -> None:
        full = 200
        home = clockwise_degrees(-4, full)
        equivalent = clockwise_degrees(196, full)
        self.assertAlmostEqual(home, 352.8)
        self.assertAlmostEqual(home, equivalent)
        self.assertAlmostEqual(
            wheel_rotation_degrees(-4, full),
            wheel_rotation_degrees(196, full),
        )
        self.assertAlmostEqual(steps_under_pointer(wheel_rotation_degrees(-4, full), full), 196.0)
        wheel = load_filter_wheel_positions()
        sectors = sectors_for(wheel)
        self.assertEqual(
            [sector.label for sector in sectors],
            ["LR-prism", "OPEN", "CLOSE", "CLOSE", "OPEN"],
        )
        self.assertTrue(all(sector.width_steps == 40 for sector in sectors))
        self.assertEqual(sector_at(sectors, -4, full).label, "LR-prism")
        self.assertEqual(sector_at(sectors, 196, full).label, "LR-prism")
        self.assertEqual(sector_at(sectors, 40, full).label, "OPEN")
        self.assertEqual(sector_at(sectors, 80, full).label, "CLOSE")
        self.assertEqual(sector_at(sectors, 120, full).label, "CLOSE")
        self.assertEqual(sector_at(sectors, 160, full).label, "OPEN")

    def test_drawn_wheel_puts_the_named_stop_under_the_pointer(self) -> None:
        _qapp()
        wheel = load_filter_wheel_positions()
        graphic = FilterWheelGraphic(wheel)
        graphic.resize(180, 210)
        colours = {
            0: PRISM_COLOUR,
            40: OPEN_COLOUR,
            80: CLOSE_COLOUR,
            120: CLOSE_COLOUR,
            160: OPEN_COLOUR,
            -4: PRISM_COLOUR,
            196: PRISM_COLOUR,
        }
        panel = FilterWheelPositionPanel(wheel)
        for steps, colour in colours.items():
            panel.set_steps(steps)
            self.assertEqual(panel._graphic.steps(), float(steps))
            self.assertAlmostEqual(
                panel._graphic.rotation_degrees(),
                wheel_rotation_degrees(steps, wheel.full_turn_steps),
            )
            graphic.set_steps(steps)
            image = graphic.grab()
            cx, cy, radius = graphic.dial_geometry()
            # Inside the slice, clear of the hub and the rim.
            x = int(round(cx))
            y = int(round(cy - 0.62 * radius))
            painted = QColor(image.toImage().pixel(x, y))
            for channel, expected in (
                (painted.red(), colour.red()),
                (painted.green(), colour.green()),
                (painted.blue(), colour.blue()),
            ):
                self.assertAlmostEqual(channel, expected, delta=8, msg=f"steps {steps}")


class LargeWheelWindowTests(unittest.TestCase):
    """The filter-wheel window's large disc. Offscreen, and no motor socket."""

    def test_large_wheel_matches_each_named_stop(self) -> None:
        _qapp()
        wheel = load_filter_wheel_positions()
        graphic = FilterWheelGraphic(wheel, span=440)
        graphic.resize(graphic.sizeHint())
        self.assertGreaterEqual(graphic.width(), 400)
        colours = {
            0: PRISM_COLOUR,
            40: OPEN_COLOUR,
            80: CLOSE_COLOUR,
            120: CLOSE_COLOUR,
            160: OPEN_COLOUR,
            -4: PRISM_COLOUR,
            196: PRISM_COLOUR,
        }
        expected_clock = {
            0: 0.0,
            40: 72.0,
            80: 144.0,
            120: 216.0,
            160: 288.0,
            -4: 352.8,
            196: 352.8,
        }
        for steps, colour in colours.items():
            graphic.set_steps(steps)
            self.assertAlmostEqual(
                graphic.rotation_degrees(),
                -expected_clock[steps],
            )
            self.assertAlmostEqual(
                steps_under_pointer(graphic.rotation_degrees(), wheel.full_turn_steps)
                % wheel.full_turn_steps,
                float(steps) % wheel.full_turn_steps,
            )
            image = graphic.grab().toImage()
            cx, cy, radius = graphic.dial_geometry()
            # Between the hub and the sector name, clear of the rim.
            x = int(round(cx))
            y = int(round(cy - 0.42 * radius))
            painted = QColor(image.pixel(x, y))
            for channel, expected in (
                (painted.red(), colour.red()),
                (painted.green(), colour.green()),
                (painted.blue(), colour.blue()),
            ):
                self.assertAlmostEqual(channel, expected, delta=8, msg=f"steps {steps}")

    def test_window_uses_the_large_wheel_and_keeps_move_and_home(self) -> None:
        _qapp()

        class _QuietDriver:
            def __init__(self, *args, **kwargs):
                self.moved = None
                self.homed = False

            def move_absolute_steps(self, steps: int) -> None:
                self.moved = steps

            def run_homing_procedure(self) -> None:
                self.homed = True

            def get_position(self, *, quiet: bool = False) -> float:
                raise AssertionError("position poll must not run in this test")

        with patch(
            "nottcontrol.filterwheel_window.SMD_driver_ethernet",
            _QuietDriver,
        ):
            window = FilterWheelWindow(None, None)
        try:
            window.t.stop()
            graphic = window.ui.wheel_graphic
            self.assertGreaterEqual(graphic.minimumWidth(), 400)
            self.assertEqual(window.ui.btn_move.text(), "Move to stop")
            self.assertEqual(window.ui.btn_home.text(), "Home")
            self.assertEqual(window.ui.btn_move.size(), window.ui.btn_home.size())
            self.assertEqual(window.ui.btn_move.width(), 168)
            self.assertEqual(window.ui.btn_move.height(), 40)
            self.assertIn("color: white", window.ui.btn_move.styleSheet())
            self.assertIn("border: 1px solid", window.ui.btn_home.styleSheet())
            self.assertTrue(window.ui.lbl_status.isHidden())

            window.ui.cb_pos.setCurrentIndex(1)
            window.ui.btn_move.click()
            self.assertEqual(window.driver.moved, 40)
            window.ui.btn_home.click()
            self.assertTrue(window.driver.homed)

            window.driver = type(window.driver)()
            window.driver.get_position = lambda quiet=False: 120.0
            window.driver.is_error_active = lambda: False
            FilterWheelWindow.refresh(window)
            self.assertEqual(graphic.steps(), 120.0)
            self.assertAlmostEqual(graphic.rotation_degrees(), -216.0)
            self.assertEqual(window.ui.lbl_position.text(), "CLOSE · 120 steps")
        finally:
            window.t.stop()
            window.close()


if __name__ == "__main__":
    unittest.main()
