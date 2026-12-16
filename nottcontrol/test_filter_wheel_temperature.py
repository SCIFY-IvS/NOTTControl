"""Cold filter-wheel temperature on the cryostat temperature panel.

The value is SMD4 ``MOTOR:T`` (degrees Celsius) from the single [FILTERWHEEL]
controller. The panel shows it in kelvin, like the other cryostat sensors.
These tests never open a socket and never construct the live main window.
"""

from __future__ import annotations

import io
import os
import socket
import sys
import time
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as _np

if not hasattr(_np, "in1d"):
    # numpy 2.5 removed np.in1d; astropy 6.1 on this machine still calls it.
    _np.in1d = _np.isin

# ``python -m unittest nottcontrol....`` imports the package first. Running
# this file as a script does not. If package init fails (numpy 2.5 vs
# astropy 6.1 in asgard_db), build the same config object and skip that
# optional bridge so the temperature wiring can still be tested.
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

from PyQt5.QtWidgets import QApplication, QLabel

from nottcontrol import sensor_config_path
from nottcontrol.components.cryo_temp_panel import CryoTemperaturePanel
from nottcontrol.components.filterwheel.SMD_driver_ethernet import (
    FILTER_WHEEL_GUI_READ_TIMEOUT_S,
    SMD_driver_ethernet,
    read_filter_wheel_temperature_c,
)
from nottcontrol.sensors import (
    FILTER_WHEEL_TEMP_TAG,
    align_filter_wheel_temperature,
    filter_temperature_sensors,
    filter_wheel_celsius_to_kelvin,
    is_vote_temperature_tag,
    load_temperature_sensors,
    temperature_display_name,
    temperature_group,
    with_filter_wheel_temperature,
)


_APP: QApplication | None = None


def _qapp() -> QApplication:
    """Keep a process-wide QApplication. A temporary one is collected and Qt aborts."""
    global _APP
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    _APP = app
    return app


class _FakeSocket:
    """One-shot TCP stand-in. Returns a single SMD reply, then EOF."""

    sent: bytes = b""
    instances: list["_FakeSocket"] = []
    reply: bytes = b"0,0,-233.15\r\n"

    def __init__(self, *args, **kwargs):
        self.timeout = None
        self.peer = None
        self._pending = type(self).reply
        _FakeSocket.instances.append(self)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def settimeout(self, timeout):
        self.timeout = timeout

    def connect(self, peer):
        self.peer = peer

    def sendall(self, payload: bytes):
        _FakeSocket.sent += payload

    def recv(self, _size: int) -> bytes:
        chunk, self._pending = self._pending, b""
        return chunk


class FilterWheelTemperatureTests(unittest.TestCase):
    def setUp(self) -> None:
        _FakeSocket.reply = b"0,0,-233.15\r\n"
        _FakeSocket.sent = b""
        _FakeSocket.instances = []
        if SMD_driver_ethernet._io_lock.locked():
            SMD_driver_ethernet._io_lock.release()

    def test_motor_t_is_celsius_and_panel_unit_is_kelvin(self) -> None:
        # -233.15 °C is 40.00 K. The offset is exactly 273.15 K.
        self.assertAlmostEqual(filter_wheel_celsius_to_kelvin(-233.15), 40.0)
        self.assertAlmostEqual(filter_wheel_celsius_to_kelvin("20"), 293.15)
        self.assertIsNone(filter_wheel_celsius_to_kelvin(None))
        self.assertIsNone(filter_wheel_celsius_to_kelvin(float("nan")))

    def test_label_matches_other_cryostat_groups(self) -> None:
        self.assertEqual(temperature_group(FILTER_WHEEL_TEMP_TAG), "Filter wheel")
        self.assertEqual(temperature_display_name(FILTER_WHEEL_TEMP_TAG), "filter wheel")
        self.assertFalse(is_vote_temperature_tag(FILTER_WHEEL_TEMP_TAG))

    def test_sensors_ini_has_no_filter_wheel_opc_node(self) -> None:
        opc, redis_keys, names, tags = load_temperature_sensors(sensor_config_path)
        self.assertNotIn(FILTER_WHEEL_TEMP_TAG, tags)
        _opc, _redis, vote_names, vote_tags = filter_temperature_sensors(
            opc, redis_keys, names, tags, tag_filter=is_vote_temperature_tag
        )
        vote_tags, vote_names = with_filter_wheel_temperature(vote_tags, vote_names)
        self.assertEqual(vote_tags[-1], FILTER_WHEEL_TEMP_TAG)
        self.assertEqual(vote_names[-1], "filter wheel")
        self.assertIn("t_detector_vote", vote_tags)

    def test_opc_values_stay_aligned_when_wheel_reading_is_appended(self) -> None:
        tags = ["t_detector_vote", FILTER_WHEEL_TEMP_TAG]
        aligned = align_filter_wheel_temperature(tags, [81.2], 40.0)
        self.assertEqual(aligned, [81.2, 40.0])
        blank = align_filter_wheel_temperature(tags, [81.2], None)
        self.assertEqual(blank, [81.2, None])
        untouched = align_filter_wheel_temperature(["t_detector_vote"], [81.2], 40.0)
        self.assertEqual(untouched, [81.2])

    def test_motor_t_command_parses_celsius_without_a_status_poll(self) -> None:
        _FakeSocket.sent = b""
        _FakeSocket.instances = []
        with patch(
            "nottcontrol.components.filterwheel.SMD_driver_ethernet.socket.socket",
            _FakeSocket,
        ):
            celsius = read_filter_wheel_temperature_c(
                "192.0.2.10", 11312, timeout_s=3.0
            )
        self.assertEqual(_FakeSocket.sent, b"MOTOR:T\r\n")
        self.assertEqual(len(_FakeSocket.instances), 1)
        self.assertEqual(_FakeSocket.instances[0].timeout, 3.0)
        self.assertEqual(_FakeSocket.instances[0].peer, ("192.0.2.10", 11312))
        self.assertAlmostEqual(celsius, -233.15)
        self.assertAlmostEqual(filter_wheel_celsius_to_kelvin(celsius), 40.0)

    def test_dashboard_label_is_populated_from_the_kelvin_value(self) -> None:
        _qapp()
        opc, redis_keys, names, tags = load_temperature_sensors(sensor_config_path)
        _opc, _redis, dashboard_names, dashboard_tags = filter_temperature_sensors(
            opc, redis_keys, names, tags, tag_filter=is_vote_temperature_tag
        )
        dashboard_tags, dashboard_names = with_filter_wheel_temperature(
            dashboard_tags, dashboard_names
        )
        opc_values = [10.0 + index for index in range(len(dashboard_tags) - 1)]
        values = align_filter_wheel_temperature(dashboard_tags, opc_values, 40.0)
        tag_values = {
            tag: value for tag, value in zip(dashboard_tags, values)
        }

        panel = CryoTemperaturePanel()
        panel.setup(dashboard_tags, dashboard_names, compact=True)
        name_labels = [
            label.text()
            for label in panel.findChildren(QLabel)
            if label not in panel._temp_value_labels.values()
        ]
        self.assertIn("Filter wheel", name_labels)
        self.assertIn("Detector", name_labels)
        self.assertEqual(
            panel._temp_value_labels[FILTER_WHEEL_TEMP_TAG].text(), "—"
        )

        panel.update_values(tag_values)
        wheel = panel._temp_value_labels[FILTER_WHEEL_TEMP_TAG]
        self.assertEqual(wheel.text(), "40.0 K")
        self.assertIn("font:", wheel.styleSheet())
        detector = panel._temp_value_labels["t_detector_vote"]
        self.assertTrue(detector.text().endswith(" K"))

        panel.update_values({FILTER_WHEEL_TEMP_TAG: None})
        self.assertEqual(wheel.text(), "—")

    def test_cryostat_monitor_uses_the_lowercase_display_name(self) -> None:
        _qapp()
        panel = CryoTemperaturePanel()
        panel.setup(
            [FILTER_WHEEL_TEMP_TAG],
            [temperature_display_name(FILTER_WHEEL_TEMP_TAG)],
            dense=True,
        )
        names = [label.text() for label in panel.findChildren(QLabel)]
        self.assertIn("filter wheel", names)
        panel.update_values({FILTER_WHEEL_TEMP_TAG: 40.0})
        self.assertEqual(
            panel._temp_value_labels[FILTER_WHEEL_TEMP_TAG].text(), "40.0 K"
        )

    def test_open_window_driver_is_reused_and_failures_blank_the_value(self) -> None:
        from nottcontrol.scifygui import MainWindow

        class _Driver:
            def __init__(self):
                self.calls = 0

            def get_temperature(self, *, quiet: bool = False):
                self.calls += 1
                self.quiet = quiet
                return -233.15

        driver = _Driver()

        class _Window:
            pass

        window = _Window()
        window.driver = driver
        gui = type("Gui", (), {"filterwheel_window": window})()
        kelvin = MainWindow._read_filter_wheel_temperature_k(gui)
        self.assertAlmostEqual(kelvin, 40.0)
        self.assertEqual(driver.calls, 1)

        def _boom(self, *, quiet: bool = False):
            raise OSError("filter wheel offline")

        driver.get_temperature = _boom.__get__(driver)
        with redirect_stdout(io.StringIO()) as logged:
            self.assertIsNone(MainWindow._read_filter_wheel_temperature_k(gui))
        self.assertNotIn("Filter wheel temperature", logged.getvalue())
        self.assertNotIn("Socket closed", logged.getvalue())

        gui.filterwheel_window = None
        with patch(
            "nottcontrol.scifygui.read_filter_wheel_temperature_c",
            return_value=20.0,
        ) as read:
            kelvin = MainWindow._read_filter_wheel_temperature_k(gui)
        read.assert_called_once()
        self.assertAlmostEqual(kelvin, 293.15)

    def test_constructor_still_checks_status_unless_connect_is_false(self) -> None:
        _FakeSocket.sent = b""
        _FakeSocket.instances = []
        with patch(
            "nottcontrol.components.filterwheel.SMD_driver_ethernet.socket.socket",
            _FakeSocket,
        ):
            quiet = SMD_driver_ethernet("192.0.2.10", 11312, connect=False)
            self.assertEqual(_FakeSocket.sent, b"")
            self.assertAlmostEqual(quiet.get_temperature(), -233.15)
        self.assertIn(b"MOTOR:T\r\n", _FakeSocket.sent)
        self.assertNotIn(b"SYS:FLAGS\r\n", _FakeSocket.sent)

    def _read_celsius(self, reply: bytes) -> float:
        _FakeSocket.sent = b""
        _FakeSocket.instances = []
        _FakeSocket.reply = reply
        with patch(
            "nottcontrol.components.filterwheel.SMD_driver_ethernet.socket.socket",
            _FakeSocket,
        ):
            return read_filter_wheel_temperature_c("192.0.2.10", 11312, quiet=True)

    def test_motor_t_accepts_lf_cr_or_a_close_after_the_payload(self) -> None:
        # Manual body is ``0x0000,0x0000,25`` then CR LF. Ethernet also
        # closes after LF, CR, or the payload alone.
        for reply in (
            b"0x0000,0x0000,25\r\n",
            b"0x0000,0x0000,25\n",
            b"0x0000,0x0000,25\r",
            b"0x0000,0x0000,25",
        ):
            with self.subTest(reply=reply):
                self.assertAlmostEqual(self._read_celsius(reply), 25.0)

    def test_empty_close_is_a_skip_and_does_not_open_a_second_session(self) -> None:
        from nottcontrol.scifygui import MainWindow

        self.assertLessEqual(FILTER_WHEEL_GUI_READ_TIMEOUT_S, 0.5)
        _FakeSocket.reply = b""
        _FakeSocket.sent = b""
        _FakeSocket.instances = []
        gui = type("Gui", (), {"filterwheel_window": None})()
        logged = io.StringIO()
        with patch(
            "nottcontrol.components.filterwheel.SMD_driver_ethernet.socket.socket",
            _FakeSocket,
        ), redirect_stdout(logged):
            self.assertIsNone(MainWindow._read_filter_wheel_temperature_k(gui))
        self.assertEqual(len(_FakeSocket.instances), 1)
        self.assertNotIn("Socket closed before delimiter", logged.getvalue())
        self.assertNotIn("Sending message", logged.getvalue())

        constructed: list[int] = []

        class _MustNotConnect:
            def __init__(self, *args, **kwargs):
                constructed.append(1)
                raise AssertionError("opened a second SMD4 session")

        driver = SMD_driver_ethernet("192.0.2.10", 11312, connect=False)
        self.assertTrue(SMD_driver_ethernet._io_lock.acquire(blocking=False))
        try:
            window = type("Window", (), {"driver": driver})()
            gui = type("Gui", (), {"filterwheel_window": window})()
            with patch(
                "nottcontrol.components.filterwheel.SMD_driver_ethernet.socket.socket",
                _MustNotConnect,
            ):
                self.assertIsNone(MainWindow._read_filter_wheel_temperature_k(gui))
            gui.filterwheel_window = None
            with patch(
                "nottcontrol.components.filterwheel.SMD_driver_ethernet.socket.socket",
                _MustNotConnect,
            ):
                self.assertIsNone(MainWindow._read_filter_wheel_temperature_k(gui))
        finally:
            SMD_driver_ethernet._io_lock.release()
        self.assertEqual(constructed, [])

    def test_refresh_status_returns_when_motor_t_would_block(self) -> None:
        from nottcontrol.scifygui import MainWindow

        class _HangingSocket:
            """Would stall refresh_status if the dashboard timeout were long."""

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
                return None

            def recv(self, _size: int) -> bytes:
                if self.timeout is None or self.timeout > 1.0:
                    time.sleep(5)
                raise socket.timeout("timed out")

        class _Gui:
            filterwheel_window = None
            kelvin = "unset"

            def load_dl_status(self):
                return None

            def load_tt_status(self):
                return None

            def load_shutter_status(self):
                return None

            def load_camera_status(self):
                return None

            def _poll_cryo_opc(self):
                self.kelvin = MainWindow._read_filter_wheel_temperature_k(self)
                return True

            def _apply_cryo_cache_to_display(self):
                return None

            def _refresh_filter_wheel_position(self):
                return None

        gui = _Gui()
        started = time.perf_counter()
        with patch(
            "nottcontrol.components.filterwheel.SMD_driver_ethernet.socket.socket",
            _HangingSocket,
        ), redirect_stdout(io.StringIO()):
            MainWindow.refresh_status(gui)
        elapsed = time.perf_counter() - started
        self.assertIsNone(gui.kelvin)
        self.assertLess(elapsed, 1.0)


if __name__ == "__main__":
    unittest.main()
