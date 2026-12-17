"""Tank care: dim the light when the water gets too hot, and water change reminders.

Temperature: when the chosen sensor goes above `temp_max`, the light is held at
`temp_dim` % of the schedule's brightness (a factor like the CO₂ fallback: it
only ever lowers the light) until the water is below `temp_back` again. You're
told both times. An unknown or unavailable sensor changes nothing.

Water changes: the **Water changed** button records today's date (in a Store,
with every earlier change: `water_changes`, one per day, each with an optional
amount in %). The `record_water_change` action records any earlier date and
the amount (recording a day again changes its amount); `remove_water_change`
takes one back. Once `water_change_days` have passed since the latest, a
reminder comes every morning until the next water change is recorded (0 days =
no reminders).

Tank details and equipment (same Store, edited on the panel or with the
`set_tank_info` / `set_equipment` / `remove_equipment` / `equipment_serviced`
actions): the tank's volume, size, setup date, substrate and notes, and a list
of equipment, each with a kind, model, install date, an optional linked entity
(its live state is shown on the panel) and an optional service interval
(`every_days`): once it has passed since the last service (or the install date),
a reminder comes every morning until it's marked serviced. CO₂ systems may have
a canister size (`canister_size` + `canister_unit` kg/l) and a diffuser type.
Livestock (fish, shrimp, snails…) is a list too: name, kind, count, date added,
notes (`set_livestock` / `remove_livestock`).

Snooze: a due reminder ("water", or "service_<equipment id>") can be put off for some
hours or until the next morning (`async_snooze`, the `snooze_reminder` action, the
panel, or the buttons on the phone alert). While snoozed, the morning reminder skips
it; when the snooze ends, the reminder comes again if it's still due. Recording the
water change / service ends the snooze. Snoozes are kept in the Store.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import date, datetime, timedelta
import logging
import uuid
from typing import Any

from homeassistant.components import persistent_notification
from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers.event import (
    async_track_point_in_time,
    async_track_state_change_event,
    async_track_time_change,
)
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
ACTION_PREFIX = "WEEKAQUA"  # phone alert buttons: WEEKAQUA|<unique_base>|<reminder>|<what>
SNOOZE_LATER_HOURS = 3  # "Later" on the phone and the panel
HISTORY_KEEP = 500  # water changes kept (years of weekly changes)
HISTORY_SHOWN = 10  # in the sensor's history attribute
AVERAGE_OVER = 10  # average interval over the last this many changes
EQUIPMENT_KINDS = ("filter", "heater", "co2", "light", "pump", "air", "lily_pipe", "sensor", "other")
EQUIPMENT_MAX = 50
CO2_DIFFUSERS = ("inline", "reactor", "in_tank")
CANISTER_UNITS = ("kg", "l")
LIVESTOCK_KINDS = ("fish", "shrimp", "snail", "other")
LIVESTOCK_MAX = 100
INFO_FIELDS = ("volume", "length", "width", "height", "setup_date", "substrate", "notes")
EQUIPMENT_FIELDS = ("name", "kind", "model", "installed", "entity", "every_days", "serviced",
                    "canister_size", "canister_unit", "diffuser")
LIVESTOCK_FIELDS = ("name", "kind", "count", "added", "notes")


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
        self.water_changes: list[tuple[date, int | None]] = []  # (day, percent), oldest first, one per day
        self.info: dict[str, Any] = {}  # INFO_FIELDS; dates as ISO strings, only the ones that are set
        self.equipment: list[dict[str, Any]] = []  # each: id + EQUIPMENT_FIELDS that are set
        self.livestock: list[dict[str, Any]] = []  # each: id + LIVESTOCK_FIELDS that are set
        self.snoozed: dict[str, datetime] = {}  # reminder ("water", "service_<id>") -> until
        self._snooze_timers: dict[str, Callable[[], None]] = {}
        self._reminded: dict[str, datetime] = {}  # last reminder per key (a snooze ending at 10:00 meets the morning one)
        self._store: Store = Store(hass, 1, f"weekaqua.tank.{device.unique_base}")
        self._listeners: list[Callable[[], None]] = []
        self._unsubs: list[Callable[[], None]] = []

    # ---- setup ------------------------------------------------------------

    async def async_load(self) -> None:
        data = await self._store.async_load() or {}
        days = data.get("water_changes")
        if days is None:  # saved before 0.13.0b7: only the latest
            days = [data["last_water_change"]] if data.get("last_water_change") else []
        changes: dict[date, int | None] = {}
        for item in days:
            if isinstance(item, str):  # 0.13.0b7 beta: dates only
                item = {"date": item}
            changes[date.fromisoformat(item["date"])] = item.get("percent")
        self.water_changes = sorted(changes.items())[-HISTORY_KEEP:]
        self.hot = bool(data.get("hot"))
        self.info = {k: v for k, v in (data.get("info") or {}).items() if k in INFO_FIELDS and v not in (None, "")}
        self.equipment = [item for item in data.get("equipment") or [] if item.get("id") and item.get("name")]
        self.livestock = [item for item in data.get("livestock") or [] if item.get("id") and item.get("name")]
        self.snoozed = {}
        for key, until in (data.get("snoozed") or {}).items():
            if (when := dt_util.parse_datetime(until)) is not None:
                self.snoozed[key] = when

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
        self._unsubs.append(self.hass.bus.async_listen("mobile_app_notification_action", self._phone_action))
        for key in list(self.snoozed):
            self._arm_snooze(key)

    @callback
    def stop(self) -> None:
        while self._unsubs:
            self._unsubs.pop()()
        while self._snooze_timers:
            self._snooze_timers.popitem()[1]()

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
            "water_changes": [{"date": d.isoformat(), "percent": p} for d, p in self.water_changes],
            "hot": self.hot,
            "info": self.info,
            "equipment": self.equipment,
            "livestock": self.livestock,
            "snoozed": {key: until.isoformat() for key, until in self.snoozed.items()},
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

    @property
    def last_water_change(self) -> date | None:
        return self.water_changes[-1][0] if self.water_changes else None

    @property
    def last_water_percent(self) -> int | None:
        """The amount of the latest change that has one (the panel offers it again)."""
        return next((p for _d, p in reversed(self.water_changes) if p is not None), None)

    def water_change_stats(self) -> dict[str, Any]:
        """Recent changes (newest first) and statistics.

        average_interval: days between changes, over the last AVERAGE_OVER changes.
        average_percent: over the changes among them that have an amount.
        percent_30_days: amounts changed in the last 30 days added up (changes without an amount count 0).
        """
        today = dt_util.now().date()
        recent = self.water_changes[-AVERAGE_OVER:]
        interval = None
        if len(recent) > 1:
            interval = round((recent[-1][0] - recent[0][0]).days / (len(recent) - 1), 1)
        amounts = [p for _d, p in recent if p is not None]
        last_30 = [(d, p) for d, p in self.water_changes if (today - d).days < 30]
        return {
            "history": [{"date": d.isoformat(), "percent": p} for d, p in reversed(self.water_changes[-HISTORY_SHOWN:])],
            "last_percent": self.water_changes[-1][1] if self.water_changes else None,
            "count_30_days": len(last_30),
            "percent_30_days": sum(p or 0 for _d, p in last_30),
            "total": len(self.water_changes),
            "average_interval": interval,
            "average_percent": round(sum(amounts) / len(amounts)) if amounts else None,
            "usual_percent": self.last_water_percent,
        }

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

    async def async_water_changed(self, day: date | None = None, percent: int | None = None) -> None:
        """Record a water change (today, or an earlier date), with the amount in % if known.

        Recording a day again keeps one entry; a new amount replaces the old one.
        """
        day = day or dt_util.now().date()
        old = dict(self.water_changes)
        if percent is None:
            percent = old.get(day)
        old[day] = percent
        self.water_changes = sorted(old.items())[-HISTORY_KEEP:]
        if not self.water_change_due():
            self._end_snooze("water")
        await self._save()
        if not self.water_change_due():
            persistent_notification.async_dismiss(self.hass, f"weekaqua_water_{self.device.unique_base}")
        _LOGGER.info("Water change recorded for %s (%s %%)", day, percent if percent is not None else "?")
        self._notify()

    async def async_remove_water_change(self, day: date) -> bool:
        """Take back a recorded water change. False if there was none that day."""
        if day not in dict(self.water_changes):
            return False
        self.water_changes = [(d, p) for d, p in self.water_changes if d != day]
        await self._save()
        _LOGGER.info("Water change on %s removed", day)
        self._notify()
        return True

    # ---- tank details and equipment ---------------------------------------------------------

    async def async_set_info(self, values: dict[str, Any]) -> None:
        """Change the given tank details; an empty value (None, "", 0) clears one."""
        for key, value in values.items():
            if key not in INFO_FIELDS:
                continue
            if isinstance(value, date):
                value = value.isoformat()
            if isinstance(value, str):
                value = value.strip()
            if value in (None, "", 0):
                self.info.pop(key, None)
            else:
                self.info[key] = value
        await self._save()
        self._notify()

    def find_equipment(self, item_id: str) -> dict[str, Any] | None:
        return next((item for item in self.equipment if item["id"] == item_id), None)

    def find_livestock(self, item_id: str) -> dict[str, Any] | None:
        return next((item for item in self.livestock if item["id"] == item_id), None)

    async def async_set_equipment(self, item_id: str | None, values: dict[str, Any]) -> str:
        """Add equipment (no id) or change the given fields of one; an empty value clears a field.

        Returns the id. The caller checks that the id exists and that new equipment has a name.
        """
        return await self._set_item(self.equipment, EQUIPMENT_FIELDS, item_id, values)

    async def async_set_livestock(self, item_id: str | None, values: dict[str, Any]) -> str:
        """Add livestock (no id) or change the given fields of an entry, like equipment."""
        return await self._set_item(self.livestock, LIVESTOCK_FIELDS, item_id, values)

    async def async_remove_livestock(self, item_id: str) -> bool:
        if self.find_livestock(item_id) is None:
            return False
        self.livestock = [item for item in self.livestock if item["id"] != item_id]
        await self._save()
        self._notify()
        return True

    async def _set_item(self, items: list[dict[str, Any]], fields: tuple[str, ...], item_id: str | None,
                        values: dict[str, Any]) -> str:
        item = next((i for i in items if i["id"] == item_id), None) if item_id else None
        if item is None:
            item = {"id": uuid.uuid4().hex[:8]}
            items.append(item)
        for key, value in values.items():
            if key not in fields:
                continue
            if isinstance(value, date):
                value = value.isoformat()
            if isinstance(value, str):
                value = value.strip()
            if value in (None, "", 0) and key != "name":
                item.pop(key, None)
            elif value not in (None, ""):
                item[key] = value
        await self._save()
        self._notify()
        return item["id"]

    async def async_remove_equipment(self, item_id: str) -> bool:
        if self.find_equipment(item_id) is None:
            return False
        self.equipment = [item for item in self.equipment if item["id"] != item_id]
        self._end_snooze(f"service_{item_id}")
        await self._save()
        self._notify()
        return True

    async def async_equipment_serviced(self, item_id: str, day: date | None = None) -> bool:
        item = self.find_equipment(item_id)
        if item is None:
            return False
        item["serviced"] = (day or dt_util.now().date()).isoformat()
        if not self.equipment_state(item)["service_due"]:
            self._end_snooze(f"service_{item_id}")
        await self._save()
        persistent_notification.async_dismiss(self.hass, f"weekaqua_service_{self.device.unique_base}_{item_id}")
        _LOGGER.info("%s serviced on %s", item["name"], item["serviced"])
        self._notify()
        return True

    def equipment_state(self, item: dict[str, Any]) -> dict[str, Any]:
        """The item with when it's next due and whether it's due now."""
        today = dt_util.now().date()
        since = item.get("serviced") or item.get("installed")
        days = (today - date.fromisoformat(since)).days if since else None
        every = int(item.get("every_days") or 0)
        nxt = date.fromordinal(date.fromisoformat(since).toordinal() + every) if since and every else None
        until = self.snoozed.get(f"service_{item['id']}")
        return {**item, "days_since_service": days, "next_service": nxt.isoformat() if nxt else None,
                "service_due": bool(nxt and nxt <= today), "snoozed_until": until.isoformat() if until else None}

    def tank_age_days(self) -> int | None:
        setup = self.info.get("setup_date")
        return (dt_util.now().date() - date.fromisoformat(setup)).days if setup else None

    @callback
    def _morning(self, _now) -> None:
        self._notify()  # days since the last change went up
        for item in self.equipment:
            if f"service_{item['id']}" not in self.snoozed:  # a snooze reminds when it ends
                self._remind(f"service_{item['id']}")
        if "water" not in self.snoozed:
            self._remind("water")

    def _notification_id(self, key: str) -> str:
        if key == "water":
            return f"weekaqua_water_{self.device.unique_base}"
        return f"weekaqua_service_{self.device.unique_base}_{key.removeprefix('service_')}"

    def _due(self, key: str) -> bool:
        if key == "water":
            return self.water_change_due()
        item = self.find_equipment(key.removeprefix("service_"))
        return bool(item and self.equipment_state(item)["service_due"])

    @callback
    def _remind(self, key: str) -> None:
        """Send the reminder for a water change or an equipment service, if it's due."""
        if not self._due(key):
            return
        now = dt_util.utcnow()
        if (last := self._reminded.get(key)) is not None and now - last < timedelta(minutes=1):
            return
        self._reminded[key] = now
        if key == "water":
            title = t("water_due_title")
            message = t("water_due_msg", days=self.days_since_water_change(), last=format_date(self.last_water_change))
        else:
            item = self.find_equipment(key.removeprefix("service_"))
            state = self.equipment_state(item)
            title = t("service_due_title")
            message = t("service_due_msg", name=item["name"], days=state["days_since_service"],
                        last=format_date(date.fromisoformat(item.get("serviced") or item["installed"])))
        persistent_notification.async_create(self.hass, message, title=title, notification_id=self._notification_id(key))
        action = f"{ACTION_PREFIX}|{self.device.unique_base}|{key}|"
        self.device.alert(key, title, message, actions=[
            {"action": action + "later", "title": t("snooze_later")},
            {"action": action + "tomorrow", "title": t("snooze_tomorrow")},
            {"action": action + "done", "title": t("reminder_done")},
        ])

    # ---- snooze -------------------------------------------------------------------------

    def snooze_until(self, hours: float | None) -> datetime:
        """In `hours`, or (None) the next morning's reminder time."""
        now = dt_util.now()
        if hours:
            return now + timedelta(hours=hours)
        morning = now.replace(hour=REMINDER_HOUR, minute=0, second=0, microsecond=0)
        return morning if morning > now else morning + timedelta(days=1)

    async def async_snooze(self, key: str, hours: float | None = None) -> datetime:
        """Put a reminder off (some hours, or until the next morning)."""
        until = self.snooze_until(hours)
        self.snoozed[key] = until
        self._arm_snooze(key)
        persistent_notification.async_dismiss(self.hass, self._notification_id(key))
        await self._save()
        _LOGGER.info("Reminder %s snoozed until %s", key, until)
        self._notify()
        return until

    @callback
    def _arm_snooze(self, key: str) -> None:
        if (old := self._snooze_timers.pop(key, None)) is not None:
            old()
        # A snooze that ended while Home Assistant was off reminds a minute after the start
        when = max(self.snoozed[key], dt_util.now() + timedelta(minutes=1))
        self._snooze_timers[key] = async_track_point_in_time(self.hass, self._snooze_ended(key), when)

    def _snooze_ended(self, key: str):
        @callback
        def ended(_now) -> None:
            self._snooze_timers.pop(key, None)
            self.snoozed.pop(key, None)
            self.hass.async_create_task(self._save())
            self._notify()
            self._remind(key)
        return ended

    @callback
    def _end_snooze(self, key: str) -> None:
        if (old := self._snooze_timers.pop(key, None)) is not None:
            old()
        self.snoozed.pop(key, None)

    async def _phone_action(self, event: Event) -> None:
        """A button on a phone alert: later (3 hours), tomorrow, or done."""
        parts = str(event.data.get("action") or "").split("|")
        if len(parts) != 4 or parts[0] != ACTION_PREFIX or parts[1] != self.device.unique_base:
            return
        key, what = parts[2], parts[3]
        if key != "water" and self.find_equipment(key.removeprefix("service_")) is None:
            return
        if what == "later":
            await self.async_snooze(key, SNOOZE_LATER_HOURS)
        elif what == "tomorrow":
            await self.async_snooze(key)
        elif what == "done":
            if key == "water":
                await self.async_water_changed()
            else:
                await self.async_equipment_serviced(key.removeprefix("service_"))
