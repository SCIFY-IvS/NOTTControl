"""Named stops for the cold filter wheel.

Steps are motor counts on the SMD4. A full turn is 200 steps. Home is
-4, the same place on the wheel as 196. Positions are read from
``filterwheel_positions.ini`` so the GUI does not hardcode the stops.
"""

from __future__ import annotations

import configparser
from dataclasses import dataclass
from pathlib import Path

DEFAULT_POSITIONS_PATH = Path(__file__).with_name("filterwheel_positions.ini")

# A reading within this many steps of a stop, around the circle, uses that name.
MATCH_TOLERANCE_STEPS = 0.5


@dataclass(frozen=True)
class WheelStop:
    steps: int
    label: str

    @property
    def selector_label(self) -> str:
        """Unique combo text. OPEN and CLOSE each occur twice."""
        return f"{self.label} ({self.steps})"


@dataclass(frozen=True)
class FilterWheelPositions:
    full_turn_steps: int
    home_steps: int
    home_equivalent_steps: int
    stops: tuple[WheelStop, ...]
    match_tolerance_steps: float = MATCH_TOLERANCE_STEPS

    def selector_entries(self) -> tuple[tuple[str, int], ...]:
        return tuple((stop.selector_label, stop.steps) for stop in self.stops)

    def format_position(self, steps: float | None) -> str:
        if steps is None:
            return "—"
        matched = self.match(steps)
        shown = format_step_count(steps)
        if matched is None:
            return f"{shown} steps"
        if matched == "Home":
            return f"Home · {shown} steps"
        return f"{matched.label} · {shown} steps"

    def match(self, steps: float) -> WheelStop | str | None:
        """Return the named stop, ``\"Home\"``, or None when nothing is close."""
        best_stop: WheelStop | None = None
        best_distance = self.match_tolerance_steps + 1.0
        for stop in self.stops:
            distance = circular_distance(steps, stop.steps, self.full_turn_steps)
            if distance < best_distance:
                best_distance = distance
                best_stop = stop
        home_distance = circular_distance(
            steps, self.home_steps, self.full_turn_steps
        )
        stop_matches = best_stop is not None and best_distance <= self.match_tolerance_steps
        home_matches = home_distance <= self.match_tolerance_steps
        if stop_matches and (not home_matches or best_distance <= home_distance):
            return best_stop
        if home_matches:
            return "Home"
        return None


def format_step_count(steps: float) -> str:
    rounded = round(steps)
    if abs(steps - rounded) < 1e-6:
        return str(int(rounded))
    return f"{steps:.1f}"


def circular_distance(steps: float, target: float, full_turn_steps: int) -> float:
    """Shortest distance around a wheel of ``full_turn_steps``."""
    if full_turn_steps <= 0:
        raise ValueError("full_turn_steps must be positive")
    delta = (float(steps) - float(target)) % full_turn_steps
    return min(delta, full_turn_steps - delta)


def load_filter_wheel_positions(
    path: Path | str = DEFAULT_POSITIONS_PATH,
) -> FilterWheelPositions:
    parser = configparser.ConfigParser()
    read = parser.read(path, encoding="utf-8")
    if not read:
        raise FileNotFoundError(f"Filter-wheel positions file not found: {path}")
    wheel = parser["WHEEL"]
    full_turn = int(wheel["full_turn_steps"])
    home = int(wheel["home_steps"])
    home_equivalent = int(wheel["home_equivalent_steps"])
    if full_turn <= 0:
        raise ValueError("full_turn_steps must be positive")
    if (home_equivalent - home) % full_turn != 0:
        raise ValueError(
            "home_equivalent_steps is not the same place as home_steps "
            f"on a {full_turn}-step wheel"
        )
    stops: list[WheelStop] = []
    for key, label in parser["POSITIONS"].items():
        name = label.strip()
        if not name:
            raise ValueError(f"Position {key} has an empty label")
        stops.append(WheelStop(steps=int(key), label=name))
    if not stops:
        raise ValueError("No filter-wheel positions configured")
    stops.sort(key=lambda stop: stop.steps)
    return FilterWheelPositions(
        full_turn_steps=full_turn,
        home_steps=home,
        home_equivalent_steps=home_equivalent,
        stops=tuple(stops),
    )
