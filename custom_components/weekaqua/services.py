"""Actions for scripts, automations and dashboard cards.

The acclimation actions work on the running program directly (its progress
lives in a Store). The schedule actions save the schedule like Configure →
Schedule does; it takes effect without a reload. The water change actions add
or take back a date in the tank's history (a Store); the tank and equipment
actions change the tank's details and equipment list (same Store).
"""

from __future__ import annotations

from datetime import date

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigEntryState
from homeassistant.core import HomeAssistant, ServiceCall, callback
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv, device_registry as dr
from homeassistant.util import dt as dt_util

from .const import CONF_SCHEDULE, DOMAIN
from .device import WeekAquaDevice
from .schedule import ALL_DAYS, OFF_TARGET, step_key
from .tank import (
    CANISTER_UNITS,
    CO2_DIFFUSERS,
    EQUIPMENT_KINDS,
    EQUIPMENT_MAX,
    LIVESTOCK_KINDS,
    LIVESTOCK_MAX,
)
from .texts import t

SERVICE_ACCLIMATION_SHIFT = "acclimation_shift"
SERVICE_ACCLIMATION_PAUSE = "acclimation_pause"
SERVICE_ACCLIMATION_RESUME = "acclimation_resume"
SERVICE_SET_STEP = "set_schedule_step"
SERVICE_REMOVE_STEP = "remove_schedule_step"
SERVICE_RECORD_WATER = "record_water_change"
SERVICE_REMOVE_WATER = "remove_water_change"
SERVICE_SET_TANK_INFO = "set_tank_info"
SERVICE_SET_EQUIPMENT = "set_equipment"
SERVICE_REMOVE_EQUIPMENT = "remove_equipment"
SERVICE_EQUIPMENT_SERVICED = "equipment_serviced"
SERVICE_SET_LIVESTOCK = "set_livestock"
SERVICE_REMOVE_LIVESTOCK = "remove_livestock"
SERVICE_SNOOZE = "snooze_reminder"
SERVICE_ACCLIMATION_ANSWER = "acclimation_answer"

ATTR_CONFIG_ENTRY_ID = "config_entry_id"
ATTR_DEVICE_ID = "device_id"
ATTR_DAYS = "days"

# Which light: a config entry or a device; neither = the only Week Aqua light
TARGET = {
    vol.Optional(ATTR_CONFIG_ENTRY_ID): cv.string,
    vol.Optional(ATTR_DEVICE_ID): cv.string,
}
TARGET_SCHEMA = vol.Schema(TARGET)
SHIFT_SCHEMA = vol.Schema(
    {**TARGET, vol.Required(ATTR_DAYS): vol.All(vol.Coerce(int), vol.Range(min=-60, max=60))}
)
SET_STEP_SCHEMA = vol.Schema({
    **TARGET,
    vol.Required("time"): cv.time,
    vol.Required("target"): cv.string,  # a preset, or "off"
    vol.Optional("brightness", default=100): vol.All(vol.Coerce(int), vol.Range(min=1, max=100)),
    vol.Optional("fade", default=0): vol.All(vol.Coerce(int), vol.Range(min=0, max=240)),
    vol.Optional("days"): [vol.All(vol.Coerce(int), vol.Range(min=0, max=6))],
    vol.Optional("replace"): cv.string,  # the step being edited (its time, or e.g. "sunset-30")
})
REMOVE_STEP_SCHEMA = vol.Schema({**TARGET, vol.Required("step"): cv.string})
RECORD_WATER_SCHEMA = vol.Schema({
    **TARGET,
    vol.Optional("date"): cv.date,
    vol.Optional("percent"): vol.All(vol.Coerce(int), vol.Range(min=1, max=100)),
})
REMOVE_WATER_SCHEMA = vol.Schema({**TARGET, vol.Required("date"): cv.date})
EARLIEST_WATER_CHANGE = date(2000, 1, 1)
OPTIONAL_DATE = vol.Any(None, "", cv.date)  # empty clears it
SIZE = vol.All(vol.Coerce(float), vol.Range(min=0, max=1000))
TANK_INFO_SCHEMA = vol.Schema({
    **TARGET,
    vol.Optional("volume"): vol.All(vol.Coerce(float), vol.Range(min=0, max=100000)),
    vol.Optional("length"): SIZE,
    vol.Optional("width"): SIZE,
    vol.Optional("height"): SIZE,
    vol.Optional("setup_date"): OPTIONAL_DATE,
    vol.Optional("substrate"): vol.All(cv.string, vol.Length(max=200)),
    vol.Optional("notes"): vol.All(cv.string, vol.Length(max=1000)),
})
SET_EQUIPMENT_SCHEMA = vol.Schema({
    **TARGET,
    vol.Optional("id"): cv.string,  # the equipment to change; none = add new
    vol.Optional("name"): vol.All(cv.string, vol.Length(max=100)),
    vol.Optional("kind"): vol.In(EQUIPMENT_KINDS),
    vol.Optional("model"): vol.All(cv.string, vol.Length(max=100)),
    vol.Optional("installed"): OPTIONAL_DATE,
    vol.Optional("entity"): vol.Any(None, "", cv.entity_id),
    vol.Optional("every_days"): vol.All(vol.Coerce(int), vol.Range(min=0, max=730)),
    # CO₂ systems
    vol.Optional("canister_size"): vol.All(vol.Coerce(float), vol.Range(min=0, max=100)),
    vol.Optional("canister_unit"): vol.In(CANISTER_UNITS),
    vol.Optional("diffuser"): vol.Any("", vol.In(CO2_DIFFUSERS)),
})
SET_LIVESTOCK_SCHEMA = vol.Schema({
    **TARGET,
    vol.Optional("id"): cv.string,  # the entry to change; none = add new
    vol.Optional("name"): vol.All(cv.string, vol.Length(max=100)),
    vol.Optional("kind"): vol.In(LIVESTOCK_KINDS),
    vol.Optional("count"): vol.All(vol.Coerce(int), vol.Range(min=0, max=10000)),
    vol.Optional("added"): OPTIONAL_DATE,
    vol.Optional("notes"): vol.All(cv.string, vol.Length(max=500)),
})
EQUIPMENT_ID_SCHEMA = vol.Schema({**TARGET, vol.Required("id"): cv.string})
ANSWER_SCHEMA = vol.Schema({**TARGET, vol.Required("answer"): vol.In(["yes", "no"])})
SNOOZE_SCHEMA = vol.Schema({
    **TARGET,
    vol.Required("reminder"): cv.string,  # "water", or an equipment id
    vol.Optional("hours"): vol.All(vol.Coerce(float), vol.Range(min=0.25, max=168)),  # none = next morning
})
SERVICED_SCHEMA = vol.Schema({**TARGET, vol.Required("id"): cv.string, vol.Optional("date"): cv.date})


def _error(key: str, **placeholders: str) -> ServiceValidationError:
    return ServiceValidationError(
        translation_domain=DOMAIN, translation_key=key, translation_placeholders=placeholders or None
    )


@callback
def _device(hass: HomeAssistant, call: ServiceCall) -> WeekAquaDevice:
    return _entry(hass, call).runtime_data


@callback
def _entry(hass: HomeAssistant, call: ServiceCall) -> ConfigEntry:
    entry_id = call.data.get(ATTR_CONFIG_ENTRY_ID)
    if device_id := call.data.get(ATTR_DEVICE_ID):
        dev = dr.async_get(hass).async_get(device_id)
        ours = [
            e for e in (dev.config_entries if dev else ())
            if (ce := hass.config_entries.async_get_entry(e)) is not None and ce.domain == DOMAIN
        ]
        if not ours:
            raise _error("unknown_device", device_id=device_id)
        entry_id = ours[0]
    if entry_id is None:
        loaded = hass.config_entries.async_loaded_entries(DOMAIN)
        if len(loaded) != 1:
            raise _error("which_light")
        return loaded[0]
    entry = hass.config_entries.async_get_entry(entry_id)
    if entry is None or entry.domain != DOMAIN or entry.state is not ConfigEntryState.LOADED:
        raise _error("not_loaded", entry_id=entry_id)
    return entry


@callback
def async_setup_services(hass: HomeAssistant) -> None:
    """Register the actions (once, for all lights)."""

    def running(call: ServiceCall) -> WeekAquaDevice:
        device = _device(hass, call)
        if not device.acclimation.running:
            raise _error("acclimation_not_running")
        return device

    async def shift(call: ServiceCall) -> None:
        device = running(call)
        await device.acclimation.async_shift(call.data[ATTR_DAYS])
        # Same as Configure → Acclimation → Move: ease into the new level
        await device.scheduler.apply_current(min_transition=300, source=t("src_acclimation"))

    async def pause(call: ServiceCall) -> None:
        await running(call).acclimation.async_pause()

    async def resume(call: ServiceCall) -> None:
        await running(call).acclimation.async_resume()

    hass.services.async_register(DOMAIN, SERVICE_ACCLIMATION_SHIFT, shift, schema=SHIFT_SCHEMA)
    hass.services.async_register(DOMAIN, SERVICE_ACCLIMATION_PAUSE, pause, schema=TARGET_SCHEMA)
    hass.services.async_register(DOMAIN, SERVICE_ACCLIMATION_RESUME, resume, schema=TARGET_SCHEMA)

    async def set_step(call: ServiceCall) -> None:
        """Add a step at a fixed time, or change one (replace = the step being edited)."""
        entry = _entry(hass, call)
        device = entry.runtime_data
        data = call.data
        target = OFF_TARGET if data["target"].strip().lower() in ("off", OFF_TARGET) else data["target"]
        if target != OFF_TARGET and target not in device.presets:
            raise _error("unknown_preset", preset=target)
        at = data["time"].strftime("%H:%M")
        steps = list(entry.options.get(CONF_SCHEDULE, []))
        replaced = {at, data.get("replace") or at}
        old = next((s for s in steps if step_key(s) == (data.get("replace") or at)), None)
        days = data.get("days") if data.get("days") is not None else (old.get("days", ALL_DAYS) if old else ALL_DAYS)
        if not days:
            raise _error("no_days")
        if target == OFF_TARGET and data["fade"] > data["time"].hour * 60 + data["time"].minute:
            raise _error("fade_before_midnight")
        step = {"time": at, "target": target, "brightness": data["brightness"], "fade": data["fade"],
                "days": sorted(set(days))}
        for kept in ("curve", "smoothness"):  # set under Configure; keep them when editing
            if old and old.get(kept):
                step[kept] = old[kept]
        steps = [s for s in steps if step_key(s) not in replaced] + [step]
        steps.sort(key=lambda s: s.get("time") or "")
        hass.config_entries.async_update_entry(entry, options={**entry.options, CONF_SCHEDULE: steps})

    async def remove_step(call: ServiceCall) -> None:
        entry = _entry(hass, call)
        steps = list(entry.options.get(CONF_SCHEDULE, []))
        kept = [s for s in steps if step_key(s) != call.data["step"]]
        if len(kept) == len(steps):
            raise _error("unknown_step", step=call.data["step"])
        hass.config_entries.async_update_entry(entry, options={**entry.options, CONF_SCHEDULE: kept})

    hass.services.async_register(DOMAIN, SERVICE_SET_STEP, set_step, schema=SET_STEP_SCHEMA)
    hass.services.async_register(DOMAIN, SERVICE_REMOVE_STEP, remove_step, schema=REMOVE_STEP_SCHEMA)

    async def record_water(call: ServiceCall) -> None:
        """Record a water change: today or an earlier date (to fill in the history), with the amount in %."""
        day = call.data.get("date") or dt_util.now().date()
        if day > dt_util.now().date() or day < EARLIEST_WATER_CHANGE:
            raise _error("water_change_date", date=day.isoformat())
        await _device(hass, call).tank.async_water_changed(day, call.data.get("percent"))

    async def remove_water(call: ServiceCall) -> None:
        day = call.data["date"]
        if not await _device(hass, call).tank.async_remove_water_change(day):
            raise _error("unknown_water_change", date=day.isoformat())

    hass.services.async_register(DOMAIN, SERVICE_RECORD_WATER, record_water, schema=RECORD_WATER_SCHEMA)
    hass.services.async_register(DOMAIN, SERVICE_REMOVE_WATER, remove_water, schema=REMOVE_WATER_SCHEMA)

    async def set_tank_info(call: ServiceCall) -> None:
        values = {k: v for k, v in call.data.items() if k not in TARGET}
        await _device(hass, call).tank.async_set_info(values)

    async def set_equipment(call: ServiceCall) -> None:
        tank = _device(hass, call).tank
        item_id = call.data.get("id")
        if item_id and tank.find_equipment(item_id) is None:
            raise _error("unknown_equipment", id=item_id)
        if not item_id and not str(call.data.get("name") or "").strip():
            raise _error("equipment_name_required")
        if not item_id and len(tank.equipment) >= EQUIPMENT_MAX:
            raise _error("equipment_full", max=str(EQUIPMENT_MAX))
        if item_id and "name" in call.data and not str(call.data["name"]).strip():
            raise _error("equipment_name_required")
        values = {k: v for k, v in call.data.items() if k not in TARGET and k != "id"}
        await tank.async_set_equipment(item_id, values)

    async def remove_equipment(call: ServiceCall) -> None:
        if not await _device(hass, call).tank.async_remove_equipment(call.data["id"]):
            raise _error("unknown_equipment", id=call.data["id"])

    async def equipment_serviced(call: ServiceCall) -> None:
        day = call.data.get("date") or dt_util.now().date()
        if day > dt_util.now().date() or day < EARLIEST_WATER_CHANGE:
            raise _error("service_date", date=day.isoformat())
        if not await _device(hass, call).tank.async_equipment_serviced(call.data["id"], day):
            raise _error("unknown_equipment", id=call.data["id"])

    async def set_livestock(call: ServiceCall) -> None:
        tank = _device(hass, call).tank
        item_id = call.data.get("id")
        if item_id and tank.find_livestock(item_id) is None:
            raise _error("unknown_livestock", id=item_id)
        if (not item_id or "name" in call.data) and not str(call.data.get("name") or "").strip():
            raise _error("livestock_name_required")
        if not item_id and len(tank.livestock) >= LIVESTOCK_MAX:
            raise _error("equipment_full", max=str(LIVESTOCK_MAX))
        values = {k: v for k, v in call.data.items() if k not in TARGET and k != "id"}
        await tank.async_set_livestock(item_id, values)

    async def remove_livestock(call: ServiceCall) -> None:
        if not await _device(hass, call).tank.async_remove_livestock(call.data["id"]):
            raise _error("unknown_livestock", id=call.data["id"])

    async def snooze(call: ServiceCall) -> None:
        tank = _device(hass, call).tank
        reminder = call.data["reminder"].strip()
        if reminder != "water":
            item_id = reminder.removeprefix("service_")
            if tank.find_equipment(item_id) is None:
                raise _error("unknown_equipment", id=item_id)
            reminder = f"service_{item_id}"
        await tank.async_snooze(reminder, call.data.get("hours"))

    hass.services.async_register(DOMAIN, SERVICE_SNOOZE, snooze, schema=SNOOZE_SCHEMA)

    async def answer(call: ServiceCall) -> None:
        if not await _device(hass, call).acclimation.async_answer(call.data["answer"] == "yes"):
            raise _error("no_question")

    hass.services.async_register(DOMAIN, SERVICE_ACCLIMATION_ANSWER, answer, schema=ANSWER_SCHEMA)
    hass.services.async_register(DOMAIN, SERVICE_SET_LIVESTOCK, set_livestock, schema=SET_LIVESTOCK_SCHEMA)
    hass.services.async_register(DOMAIN, SERVICE_REMOVE_LIVESTOCK, remove_livestock, schema=EQUIPMENT_ID_SCHEMA)
    hass.services.async_register(DOMAIN, SERVICE_SET_TANK_INFO, set_tank_info, schema=TANK_INFO_SCHEMA)
    hass.services.async_register(DOMAIN, SERVICE_SET_EQUIPMENT, set_equipment, schema=SET_EQUIPMENT_SCHEMA)
    hass.services.async_register(DOMAIN, SERVICE_REMOVE_EQUIPMENT, remove_equipment, schema=EQUIPMENT_ID_SCHEMA)
    hass.services.async_register(DOMAIN, SERVICE_EQUIPMENT_SERVICED, equipment_serviced, schema=SERVICED_SCHEMA)
