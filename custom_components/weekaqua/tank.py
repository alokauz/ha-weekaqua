"""Tank care: dim the light when the water gets too hot, and water change reminders.

Temperature: when the chosen sensor goes above `temp_max`, the light is held at
`temp_dim` % of the schedule's brightness (a factor like the CO₂ fallback: it
only ever lowers the light) until the water is below `temp_back` again. You're
told both times. An unknown or unavailable sensor changes nothing.

Water changes: the **Water changed** button records the date (in a Store). Once
`water_change_days` have passed, a reminder comes every morning until the next
water change is recorded (0 days = no reminders).
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import date
import logging
from typing import Any

from homeassistant.components import persistent_notification
from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers.event import async_track_state_change_event, async_track_time_change
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .texts import format_date, t

_LOGGER = logging.getLogger(__name__)

DEFAULTS: dict[str, Any] = {
    "temp_entity": None,
    "temp_max": 29.0,
    "temp_back": 28.0,
    "temp_dim": 50,
    "water_change_days": 7,
}
REMINDER_HOUR = 10


class Tank:
    def __init__(self, hass: HomeAssistant, device, settings: dict | None) -> None:
        self.hass = hass
        self.device = device
        s = {**DEFAULTS, **(settings or {})}
        self.temp_entity: str | None = s["temp_entity"] or None
        self.temp_max = float(s["temp_max"])
        self.temp_back = min(float(s["temp_back"]), self.temp_max)
        self.temp_dim = int(s["temp_dim"])
        self.water_change_days = int(s["water_change_days"])
        self.hot = False
        self.last_water_change: date | None = None
        self._store: Store = Store(hass, 1, f"weekaqua.tank.{device.unique_base}")
        self._listeners: list[Callable[[], None]] = []
        self._unsubs: list[Callable[[], None]] = []

    # ---- setup ------------------------------------------------------------

    async def async_load(self) -> None:
        data = await self._store.async_load() or {}
        if day := data.get("last_water_change"):
            self.last_water_change = date.fromisoformat(day)
        self.hot = bool(data.get("hot"))

    @callback
    def start(self) -> None:
        if self.temp_entity:
            self._unsubs.append(
                async_track_state_change_event(self.hass, [self.temp_entity], self._temperature_changed)
            )
            self._evaluate()
        self._unsubs.append(
            async_track_time_change(self.hass, self._morning, hour=REMINDER_HOUR, minute=0, second=0)
        )

    @callback
    def stop(self) -> None:
        while self._unsubs:
            self._unsubs.pop()()

    @callback
    def add_listener(self, listener: Callable[[], None]) -> Callable[[], None]:
        self._listeners.append(listener)
        return lambda: self._listeners.remove(listener)

    @callback
    def _notify(self) -> None:
        for listener in list(self._listeners):
            listener()

    async def _save(self) -> None:
        await self._store.async_save({
            "last_water_change": self.last_water_change.isoformat() if self.last_water_change else None,
            "hot": self.hot,
        })

    # ---- temperature ----------------------------------------------------------

    def temperature(self) -> float | None:
        state = self.hass.states.get(self.temp_entity) if self.temp_entity else None
        if state is None or state.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
            return None
        try:
            return float(state.state)
        except ValueError:
            return None

    def factor(self) -> float:
        """Share of the schedule's brightness while the water is too hot (1.0 = normal)."""
        return min(1.0, self.temp_dim / 100) if self.hot else 1.0

    @callback
    def _temperature_changed(self, _event: Event) -> None:
        self._evaluate()

    @callback
    def _evaluate(self) -> None:
        value = self.temperature()
        if value is None:
            return  # unknown: keep what we had
        if not self.hot and value > self.temp_max:
            self.hot = True
            message = t("tank_hot_msg", temp=f"{value:g}", max=f"{self.temp_max:g}", dim=self.temp_dim,
                        back=f"{self.temp_back:g}")
            _LOGGER.warning("Water at %s °C (above %s): light held at %s %%", value, self.temp_max, self.temp_dim)
            self._message(message)
            self.device.alert("hot", t("tank_hot_title"), message)
        elif self.hot and value < self.temp_back:
            self.hot = False
            _LOGGER.info("Water at %s °C (below %s): light back to normal", value, self.temp_back)
            self._message(t("tank_cool_msg", temp=f"{value:g}"))
        else:
            return
        self.hass.async_create_task(self._save())
        self._notify()

    def _message(self, message: str) -> None:
        persistent_notification.async_create(
            self.hass, message, title=t("tank_hot_title"), notification_id=f"weekaqua_temperature_{self.device.unique_base}"
        )

    # ---- water changes ------------------------------------------------------------

    def days_since_water_change(self) -> int | None:
        if self.last_water_change is None:
            return None
        return (dt_util.now().date() - self.last_water_change).days

    def water_change_due(self) -> bool:
        days = self.days_since_water_change()
        return self.water_change_days > 0 and days is not None and days >= self.water_change_days

    def next_water_change(self) -> date | None:
        if self.last_water_change is None or self.water_change_days <= 0:
            return None
        return date.fromordinal(self.last_water_change.toordinal() + self.water_change_days)

    async def async_water_changed(self) -> None:
        self.last_water_change = dt_util.now().date()
        await self._save()
        persistent_notification.async_dismiss(self.hass, f"weekaqua_water_{self.device.unique_base}")
        _LOGGER.info("Water change recorded")
        self._notify()

    @callback
    def _morning(self, _now) -> None:
        self._notify()  # days since the last change went up
        if not self.water_change_due():
            return
        message = t("water_due_msg", days=self.days_since_water_change(), last=format_date(self.last_water_change))
        persistent_notification.async_create(
            self.hass, message, title=t("water_due_title"), notification_id=f"weekaqua_water_{self.device.unique_base}"
        )
        self.device.alert("water", t("water_due_title"), message)
