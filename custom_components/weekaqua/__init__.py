"""Week Aqua aquarium light integration."""

from __future__ import annotations

import logging
from pathlib import Path

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_ADDRESS, CONF_NAME, Platform
from homeassistant.core import CoreState, HomeAssistant
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.start import async_at_started
from homeassistant.helpers.typing import ConfigType
from homeassistant.loader import async_get_integration

from .const import (
    DOMAIN,
    CONF_ACCLIMATION,
    CONF_ALERTS,
    CONF_TANK,
    DEFAULT_ALERTS,
    CONF_CO2,
    CONF_FILTER,
    CONF_MODES,
    DEFAULT_MODES,
    CONF_FADE_CURVE,
    CONF_FADE_INTERVAL,
    CONF_INPUT_MODE,
    CONF_POWER_LIMIT,
    CONF_PRESETS,
    CONF_SCHEDULE,
    DEFAULT_FADE_INTERVAL,
)
from .acclimation import Acclimation
from .co2 import CO2Interlock
from .co2_control import CO2Control
from .device import WeekAquaDevice
from .services import async_setup_services
from .tank import Tank
from .texts import set_language, t
from .schedule import WeekAquaScheduler

PLATFORMS = [
    Platform.LIGHT,
    Platform.NUMBER,
    Platform.SELECT,
    Platform.BUTTON,
    Platform.SWITCH,
    Platform.SENSOR,
    Platform.BINARY_SENSOR,
]

type WeekAquaConfigEntry = ConfigEntry[WeekAquaDevice]

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)
_LOGGER = logging.getLogger(__name__)

# The dashboard card (custom:weekaqua-panel), served from this integration
CARD_URL = "/weekaqua/weekaqua-panel.js"
CARD_FILE = Path(__file__).parent / "frontend" / "weekaqua-panel.js"


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register the actions (acclimation shift/pause/resume) and the dashboard card."""
    async_setup_services(hass)
    await _async_register_card(hass)
    return True


async def _async_register_card(hass: HomeAssistant) -> None:
    """Serve the card and load it on every frontend page, so it's in the card picker.

    The version in its URL makes browsers load a new card after an update.
    """
    if getattr(hass, "http", None) is None or "frontend" not in hass.config.components:
        return  # e.g. in tests; the frontend is always there in a real installation
    from homeassistant.components.frontend import add_extra_js_url
    from homeassistant.components.http import StaticPathConfig

    version = (await async_get_integration(hass, DOMAIN)).version
    await hass.http.async_register_static_paths([StaticPathConfig(CARD_URL, str(CARD_FILE), False)])
    add_extra_js_url(hass, f"{CARD_URL}?v={version}")


async def async_setup_entry(hass: HomeAssistant, entry: WeekAquaConfigEntry) -> bool:
    """Set up a light from a config entry."""
    # Texts the integration writes itself follow Home Assistant's language
    set_language(hass.config.language)
    address = entry.data[CONF_ADDRESS]
    name = entry.data.get(CONF_NAME) or entry.title
    device = WeekAquaDevice(hass, address, name, entry.options.get(CONF_PRESETS, {}))
    device.unique_base = entry.unique_id or address
    device.input_mode = entry.options.get(CONF_INPUT_MODE, "slider")
    device.fade_interval = float(entry.options.get(CONF_FADE_INTERVAL, DEFAULT_FADE_INTERVAL))
    device.fade_curve = entry.options.get(CONF_FADE_CURVE, "perceptual")
    device.power_limit = entry.options.get(CONF_POWER_LIMIT, True)
    device.scheduler = WeekAquaScheduler(hass, device, entry.options.get(CONF_SCHEDULE, []))
    # Acclimation program: scales On steps and moves Off steps earlier until it
    # reaches the normal schedule, then finishes by itself.
    device.acclimation = Acclimation(hass, entry.entry_id, entry.options.get(CONF_ACCLIMATION))
    await device.acclimation.async_load()
    device.scheduler.acclimation = device.acclimation
    device.acclimation.device = device
    # Remember whether HA is starting up before entities restore their state.
    starting = hass.state is not CoreState.running
    # CO₂ interlock: holds On steps at a fallback brightness until CO₂ is ready
    device.co2 = CO2Interlock(hass, entry.options.get(CONF_CO2), starting)
    device.scheduler.co2 = device.co2
    # CO₂ control: switches the CO₂ plug from the light schedule (optional)
    device.co2_control = CO2Control(hass, device.scheduler, entry.options.get(CONF_CO2), starting)
    device.scheduler.co2_control = device.co2_control
    # Maintenance / photo mode settings
    device.modes = {**DEFAULT_MODES, **entry.options.get(CONF_MODES, {})}
    device.filter_entity = entry.options.get(CONF_FILTER)
    device.alerts = {**DEFAULT_ALERTS, **entry.options.get(CONF_ALERTS, {})}
    # Tank care: dims the light when the water is too hot; water change reminders
    device.tank = Tank(hass, device, entry.options.get(CONF_TANK))
    await device.tank.async_load()
    device.scheduler.tank = device.tank
    # A mode or held filter/CO₂ from before a restart or reload (before CO₂ control catches up)
    await device.scheduler.async_load_modes()
    entry.runtime_data = device
    # What the device runs with now: saving Configure compares against it (see _async_options_updated)
    device.applied_options = dict(entry.options)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    device.scheduler.start()
    entry.async_on_unload(device.scheduler.stop)
    entry.async_on_unload(device.acclimation.add_listener(device.scheduler.reschedule))
    await device.acclimation.async_check()  # step up / finish if days passed while off
    device.acclimation.start_daily_check()
    entry.async_on_unload(device.acclimation.stop_daily_check)
    entry.async_on_unload(device.co2.add_listener(device.scheduler.co2_changed))
    device.co2.start()
    entry.async_on_unload(device.co2.stop)
    device.co2_control.start()
    entry.async_on_unload(device.co2_control.stop)
    entry.async_on_unload(device.scheduler._cancel_override_timer)
    entry.async_on_unload(device.scheduler._cancel_held_reminder)
    entry.async_on_unload(device.tank.add_listener(device.scheduler.temperature_changed))
    device.tank.start()
    entry.async_on_unload(device.tank.stop)
    # Notice a light that stops advertising (e.g. lost power) without sending it anything
    device.start_tracking()
    entry.async_on_unload(device.stop_tracking)
    if starting:
        # After a restart, put the light where the schedule says it should be
        # (continuing a fade that was in progress). Not on reloads, so saving a
        # preset doesn't undo a manual change.
        async def _catch_up(_hass: HomeAssistant) -> None:
            await device.co2_control.catch_up()
            # A maintenance/photo mode continues (or ends, if its time ran out meanwhile)
            if not await device.scheduler.async_resume_modes(after_restart=True):
                await device.scheduler.apply_current(source=t("src_catchup"))

        entry.async_on_unload(async_at_started(hass, _catch_up))
    else:
        hass.async_create_task(device.scheduler.async_resume_modes(after_restart=False))
    entry.async_on_unload(entry.add_update_listener(_async_options_updated))
    return True


# Settings that can change while running; anything else (presets, CO₂, input mode)
# changes entities or their listeners, so the integration reloads for those.
LIVE_OPTIONS = {
    CONF_SCHEDULE, CONF_FADE_INTERVAL, CONF_FADE_CURVE, CONF_POWER_LIMIT,
    CONF_MODES, CONF_FILTER, CONF_ACCLIMATION, CONF_ALERTS,
}


async def _async_options_updated(hass: HomeAssistant, entry: WeekAquaConfigEntry) -> None:
    """Apply saved settings without a reload where possible (a reload interrupts fades)."""
    device = entry.runtime_data
    old, new = device.applied_options, dict(entry.options)
    changed = {key for key in old.keys() | new.keys() if old.get(key) != new.get(key)}
    if not changed:
        return
    if not changed <= LIVE_OPTIONS:
        await hass.config_entries.async_reload(entry.entry_id)
        return
    _LOGGER.info("Applying changed settings without a reload: %s", ", ".join(sorted(changed)))
    device.fade_interval = float(new.get(CONF_FADE_INTERVAL, DEFAULT_FADE_INTERVAL))
    device.fade_curve = new.get(CONF_FADE_CURVE, "perceptual")
    device.power_limit = new.get(CONF_POWER_LIMIT, True)
    device.modes = {**DEFAULT_MODES, **new.get(CONF_MODES, {})}
    device.filter_entity = new.get(CONF_FILTER)
    device.alerts = {**DEFAULT_ALERTS, **new.get(CONF_ALERTS, {})}
    sched = device.scheduler
    if CONF_ACCLIMATION in changed:
        # Configure → Acclimation has already updated the running program (keep_stage_with)
        device.acclimation.settings = {**device.acclimation.settings, **new.get(CONF_ACCLIMATION, {})}
    if CONF_SCHEDULE in changed:
        sched.config_steps = list(new.get(CONF_SCHEDULE, []))
        sched.resolve()
    device.applied_options = new
    sched.reschedule()  # new step times (also for acclimation), and tells the entities
    device.notify_changed()


async def async_unload_entry(hass: HomeAssistant, entry: WeekAquaConfigEntry) -> bool:
    """Unload a config entry."""
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        await entry.runtime_data.async_shutdown()
    return unloaded
