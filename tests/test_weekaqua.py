from unittest.mock import AsyncMock, MagicMock, patch

import pytest
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.const import CONF_ADDRESS, CONF_NAME
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.weekaqua.const import DOMAIN

ADDR = "C8:47:81:04:CB:24"


def fake_client():
    char = MagicMock()
    char.uuid = "0000fff2-0000-1000-8000-00805f9b34fb"
    char.properties = ["write-without-response"]
    other = MagicMock(); other.uuid = "0000fff1-0000-1000-8000-00805f9b34fb"
    service = MagicMock(); service.characteristics = [other, char]
    client = MagicMock()
    client.services = [service]
    client.is_connected = True
    client.write_gatt_char = AsyncMock()
    client.disconnect = AsyncMock()
    return client


@pytest.fixture
def client():
    c = fake_client()
    with patch("custom_components.weekaqua.device.establish_connection", AsyncMock(return_value=c)), \
         patch("custom_components.weekaqua.device.bluetooth.async_ble_device_from_address", return_value=MagicMock()), \
         patch("custom_components.weekaqua.device.asyncio.sleep", AsyncMock()):
        yield c


async def let_loop_run(times: int = 5) -> None:
    """Give the event loop real turns, so state-change events get delivered.

    The client fixture fakes asyncio.sleep (also used by block_till_done),
    which would otherwise never yield to the loop.
    """
    import asyncio
    loop = asyncio.get_running_loop()
    for _ in range(times):
        fut = loop.create_future()
        loop.call_soon(fut.set_result, None)
        await fut


def sent(client):
    return [call.args[1].hex().upper() for call in client.write_gatt_char.call_args_list]


async def setup(hass):
    entry = MockConfigEntry(domain=DOMAIN, unique_id=ADDR, title="B3.0-L600pro-71",
                            data={CONF_ADDRESS: ADDR, CONF_NAME: "B3.0-L600pro-71"})
    entry.add_to_hass(hass)
    with patch("homeassistant.components.bluetooth.async_setup", return_value=True), \
         patch("homeassistant.components.bluetooth_adapters.async_setup", return_value=True, create=True):
        assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def test_entities_and_commands(hass, client):
    entry = await setup(hass)
    ids = sorted(e.entity_id for e in er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id))
    print(ids)
    light = "light.b3_0_l600pro_71"
    fan = "number.b3_0_l600pro_71_5_fan"
    red, blue = "number.b3_0_l600pro_71_1_r", "number.b3_0_l600pro_71_3_b"
    preset = "select.b3_0_l600pro_71_preset"
    simple = "button.b3_0_l600pro_71_resume_simple_schedule"
    call = hass.services.async_call

    await call("light", "turn_on", {"entity_id": light, "rgbw_color": [255, 102, 161, 255], "brightness": 255}, blocking=True)
    assert hass.states.get(preset).state == "Colorful"          # matches the app preset exactly
    await call("light", "turn_on", {"entity_id": light, "brightness": 128}, blocking=True)
    await call("select", "select_option", {"entity_id": preset, "option": "Nature"}, blocking=True)
    assert hass.states.get(red).state == "51"                     # 0x77 / 235
    assert hass.states.get(light).state == "on"
    await call("number", "set_value", {"entity_id": blue, "value": 70}, blocking=True)
    assert hass.states.get(preset).state == "unknown"
    await call("light", "turn_off", {"entity_id": light}, blocking=True)
    assert hass.states.get(red).state == "0" and hass.states.get(light).state == "off"
    await call("light", "turn_on", {"entity_id": light}, blocking=True)   # restores last color
    await call("number", "set_value", {"entity_id": fan, "value": 50}, blocking=True)
    await call("button", "press", {"entity_id": simple}, blocking=True)
    out = sent(client)
    print(out)
    assert out == ["FBF9EB5E94EB5555", "FBF9762F4A765555", "FBF977EB77005555", "FBF977EBA4005555",
                   "FBF9000000005555", "FBF977EBA4005555", "FC76555555555555", out[7], "FDF1555555555555"]
    assert out[7].startswith("FF") and out[7].endswith("55555555")
    print(hass.states.get(preset).attributes["options"])
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_user_flow_finds_light(hass):
    info = MagicMock()
    info.address = ADDR; info.name = "B3.0-L600pro-71"
    info.manufacturer_data = {0x4657: bytes.fromhex("0001c8478104cb24")}
    with patch("custom_components.weekaqua.config_flow.async_discovered_service_info", return_value=[info]):
        result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
        assert result["type"] is FlowResultType.FORM
        with patch("custom_components.weekaqua.async_setup_entry", return_value=True):
            result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_ADDRESS: ADDR})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "B3.0-L600pro-71"


async def test_numbers_are_configuration(hass, client):
    entry = await setup(hass)
    reg = er.async_get(hass)
    nums = sorted((e.original_name, e.entity_category) for e in er.async_entries_for_config_entry(reg, entry.entry_id) if e.domain == "number")
    print(nums)
    assert [n for n, _ in nums] == ["1. R", "2. G", "3. B", "4. UV", "5. Fan"]
    assert all(c == "config" for _, c in nums)


async def test_fades(hass, client):
    entry = await setup(hass)
    light = "light.b3_0_l600pro_71"
    call = hass.services.async_call

    # Fade from off into the "Nature" preset over 60 s
    await call("light", "turn_on", {"entity_id": light, "effect": "Nature", "transition": 60}, blocking=True)
    await hass.async_block_till_done(wait_background_tasks=True)
    out = sent(client)
    print(len(out), out[:3], out[-1])
    assert out[-1] == "FBF977EB77005555"
    assert 5 <= len(out) <= 7                     # Medium (default): one step per 10 s
    assert out[0] != out[-1]
    st = hass.states.get(light)
    assert st.state == "on" and st.attributes["effect"] == "Nature" and st.attributes["fading"] is False

    # Fade out over 30 s, then a plain turn_on comes back at full Nature (not dim)
    client.write_gatt_char.reset_mock()
    await call("light", "turn_off", {"entity_id": light, "transition": 30}, blocking=True)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert sent(client)[-1] == "FBF9000000005555"
    assert hass.states.get(light).state == "off"
    client.write_gatt_char.reset_mock()
    await call("light", "turn_on", {"entity_id": light}, blocking=True)
    assert sent(client) == ["FBF977EB77005555"]

    # Brightness + effect: preset at 50 %
    client.write_gatt_char.reset_mock()
    await call("light", "turn_on", {"entity_id": light, "effect": "White", "brightness": 128}, blocking=True)
    print(sent(client))
    assert sent(client) == ["FBF93F76350055 55".replace(" ", "")]
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_slider_cancels_fade(hass, client):
    import asyncio
    gate = asyncio.Event()
    quick_sleep = asyncio.sleep  # the fixture's instant sleep

    async def slow_sleep(delay):
        if delay > 1:  # only the fade's step waits are frozen
            await gate.wait()
        else:
            await quick_sleep(delay)

    entry = await setup(hass)
    with patch("custom_components.weekaqua.device.asyncio.sleep", slow_sleep):
        await hass.services.async_call("light", "turn_on",
            {"entity_id": "light.b3_0_l600pro_71", "effect": "Nature", "transition": 600}, blocking=True)
        for _ in range(5):
            await asyncio.sleep(0)
        assert hass.states.get("light.b3_0_l600pro_71").attributes["fading"] is True
        await hass.services.async_call("number", "set_value",
            {"entity_id": "number.b3_0_l600pro_71_1_r", "value": 100}, blocking=True)
        for _ in range(5):
            await asyncio.sleep(0)
        st = hass.states.get("light.b3_0_l600pro_71")
        assert st.attributes["fading"] is False
        assert sent(client) == ["FBF9EB0000005555"]
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_custom_presets(hass, client):
    entry = await setup(hass)
    call = hass.services.async_call
    sel, fan = "select.b3_0_l600pro_71_preset", "number.b3_0_l600pro_71_5_fan"

    # Dial in a look with the sliders and fan, then open Configure -> Add preset
    await call("select", "select_option", {"entity_id": sel, "option": "Nature"}, blocking=True)
    await call("number", "set_value", {"entity_id": "number.b3_0_l600pro_71_4_uv", "value": 30}, blocking=True)
    await call("number", "set_value", {"entity_id": fan, "value": 40}, blocking=True)
    flow = await hass.config_entries.options.async_init(entry.entry_id)
    assert flow["type"] is FlowResultType.MENU and flow["menu_options"] == ["presets", "schedule", "acclimation", "co2", "modes", "tank", "alerts", "light_settings"]
    flow = await hass.config_entries.options.async_configure(flow["flow_id"], {"next_step_id": "presets"})
    assert flow["menu_options"] == ["add_preset"]                  # no own presets yet
    flow = await hass.config_entries.options.async_configure(flow["flow_id"], {"next_step_id": "add_preset"})
    defaults = {str(k): k.default() for k in flow["data_schema"].schema if hasattr(k, "default") and callable(k.default)}
    print(defaults)
    assert defaults["red"] == 51 and defaults["green"] == 100 and defaults["uv"] == 30

    # A built-in name is rejected
    bad = await hass.config_entries.options.async_configure(flow["flow_id"],
        {"name": "Nature", "red": 51, "green": 100, "blue": 51, "uv": 30, "fan": 40})
    assert bad["errors"] == {"name": "name_builtin"}
    done = await hass.config_entries.options.async_configure(bad["flow_id"],
        {"name": "My Reef", "red": 51, "green": 100, "blue": 51, "uv": 30, "fan": 40})
    assert done["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    print(entry.options)
    assert entry.options["presets"]["My Reef"] == {"levels": [120, 235, 120, 70], "fan": 40}

    # After the automatic reload: in the dropdown and the effect list
    assert "My Reef" in hass.states.get(sel).attributes["options"]
    assert hass.states.get("light.b3_0_l600pro_71").attributes["effect_list"][0] == "My Reef"
    assert hass.states.get(sel).state == "unknown" or hass.states.get(sel).state == "My Reef"

    # Pick something else, change fan, then choose My Reef: fan first, then colors
    await call("select", "select_option", {"entity_id": sel, "option": "White"}, blocking=True)
    await call("number", "set_value", {"entity_id": fan, "value": 100}, blocking=True)
    client.write_gatt_char.reset_mock()
    await call("select", "select_option", {"entity_id": sel, "option": "My Reef"}, blocking=True)
    assert sent(client) == ["FC5E555555555555", "FBF978EB78465555"]
    assert hass.states.get(sel).state == "My Reef" and hass.states.get(fan).state == "40.0"

    # Fade into it as an effect
    await call("light", "turn_off", {"entity_id": "light.b3_0_l600pro_71"}, blocking=True)
    client.write_gatt_char.reset_mock()
    await call("light", "turn_on", {"entity_id": "light.b3_0_l600pro_71", "effect": "My Reef", "transition": 20}, blocking=True)
    await hass.async_block_till_done(wait_background_tasks=True)
    out = sent(client)
    assert out[-1] == "FBF978EB78465555" and len(out) >= 2
    assert hass.states.get("light.b3_0_l600pro_71").attributes["effect"] == "My Reef"

    # Remove it
    flow = await hass.config_entries.options.async_init(entry.entry_id)
    flow = await hass.config_entries.options.async_configure(flow["flow_id"], {"next_step_id": "presets"})
    assert flow["menu_options"] == ["add_preset", "edit_preset", "remove_preset"]
    flow = await hass.config_entries.options.async_configure(flow["flow_id"], {"next_step_id": "remove_preset"})
    await hass.config_entries.options.async_configure(flow["flow_id"], {"remove": ["My Reef"]})
    await hass.async_block_till_done()
    assert "My Reef" not in hass.states.get(sel).attributes["options"]
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_schedule(hass, client, freezer):
    from datetime import datetime
    from homeassistant.util import dt as dt_util
    from pytest_homeassistant_custom_component.common import async_fire_time_changed

    tz = dt_util.get_default_time_zone()
    freezer.move_to(datetime(2026, 10, 14, 7, 59, 0, tzinfo=tz))
    steps = [
        {"time": "08:00", "target": "Nature", "brightness": 80, "fade": 30, "days": [0, 1, 2, 3, 4, 5, 6]},
        {"time": "21:00", "target": "__off__", "brightness": 100, "fade": 60, "days": [0, 1, 2, 3, 4, 5, 6]},
        {"time": "12:00", "target": "White", "brightness": 100, "fade": 0, "days": [5, 6]},   # weekends only
    ]
    entry = MockConfigEntry(domain=DOMAIN, unique_id=ADDR, title="B3.0-L600pro-71",
                            data={CONF_ADDRESS: ADDR, CONF_NAME: "B3.0-L600pro-71"},
                            options={"schedule": steps})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    sw, nxt = "switch.b3_0_l600pro_71_schedule", "sensor.b3_0_l600pro_71_next_step"
    assert hass.states.get(sw).state == "on"
    print(hass.states.get(nxt).state, hass.states.get(nxt).attributes)
    assert hass.states.get(nxt).attributes["step"] == "08:00 · On · Nature 80% · fade 30 min · every day"

    # 08:00 fires: fade to Nature at 80 %
    freezer.move_to(datetime(2026, 10, 14, 8, 0, 0, tzinfo=tz))
    async_fire_time_changed(hass)
    await hass.async_block_till_done(wait_background_tasks=True)
    out = sent(client)
    assert out[-1] == "FBF95FBC5F005555" and len(out) > 10          # 0x77*.8, 0xEB*.8
    # Wednesday: the weekend-only 12:00 step is skipped, next is the 21:00 Off,
    # whose 60-min sunset starts at 20:00 so the light is off at 21:00
    assert hass.states.get(nxt).attributes["step"] == "21:00 · Off · fade 60 min from 20:00 · every day"
    assert dt_util.as_local(dt_util.parse_datetime(hass.states.get(nxt).state)).strftime("%H:%M") == "20:00"

    # Schedule switched off: the 20:00 sunset start does nothing
    await hass.services.async_call("switch", "turn_off", {"entity_id": sw}, blocking=True)
    client.write_gatt_char.reset_mock()
    freezer.move_to(datetime(2026, 10, 14, 20, 0, 0, tzinfo=tz))
    async_fire_time_changed(hass)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert sent(client) == []
    assert hass.states.get(nxt).state == "unknown"

    # Switched back on at 20:30: catches up, continuing the sunset (30 min left, off at 21:00)
    freezer.move_to(datetime(2026, 10, 14, 20, 30, 0, tzinfo=tz))
    await hass.services.async_call("switch", "turn_on", {"entity_id": sw}, blocking=True)
    await hass.async_block_till_done(wait_background_tasks=True)
    out = sent(client)
    print(len(out), out[-1])
    assert out[-1] == "FBF9000000005555" and len(out) > 10
    assert hass.states.get("light.b3_0_l600pro_71").state == "off"
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_schedule_and_display_forms(hass, client):
    entry = await setup(hass)
    flow = await hass.config_entries.options.async_init(entry.entry_id)
    assert flow["menu_options"] == ["presets", "schedule", "acclimation", "co2", "modes", "tank", "alerts", "light_settings"]
    flow = await hass.config_entries.options.async_configure(flow["flow_id"], {"next_step_id": "schedule"})
    assert flow["menu_options"] == ["add_schedule"]
    flow = await hass.config_entries.options.async_configure(flow["flow_id"], {"next_step_id": "add_schedule"})
    bad = await hass.config_entries.options.async_configure(flow["flow_id"],
        {"time": "09:30:00", "target": "Fresh", "brightness": 60, "fade": 45, "days": []})
    assert bad["errors"] == {"days": "no_days"}
    await hass.config_entries.options.async_configure(bad["flow_id"],
        {"time": "09:30:00", "target": "Fresh", "brightness": 60, "fade": 45, "days": ["0", "1", "2", "3", "4"]})
    await hass.async_block_till_done()
    assert entry.options["schedule"] == [{"time": "09:30", "target": "Fresh", "brightness": 60, "fade": 45.0, "days": [0, 1, 2, 3, 4]}]
    st = hass.states.get("switch.b3_0_l600pro_71_schedule")
    assert st.attributes["steps"] == ["09:30 · On · Fresh 60% · fade 45 min · Mon–Fri"]

    flow = await hass.config_entries.options.async_init(entry.entry_id)
    flow = await hass.config_entries.options.async_configure(flow["flow_id"], {"next_step_id": "schedule"})
    assert flow["menu_options"] == ["add_schedule", "remove_schedule"]
    assert "09:30 · On · Fresh 60%" in flow["description_placeholders"]["steps"]
    flow = await hass.config_entries.options.async_configure(flow["flow_id"], {"next_step_id": "remove_schedule"})
    await hass.config_entries.options.async_configure(flow["flow_id"], {"remove": ["09:30"]})
    await hass.async_block_till_done()
    assert entry.options["schedule"] == []

    # Number input style
    assert hass.states.get("number.b3_0_l600pro_71_1_r").attributes["mode"] == "slider"
    flow = await hass.config_entries.options.async_init(entry.entry_id)
    flow = await hass.config_entries.options.async_configure(flow["flow_id"], {"next_step_id": "light_settings"})
    flow = await hass.config_entries.options.async_configure(flow["flow_id"], {"next_step_id": "display"})
    await hass.config_entries.options.async_configure(flow["flow_id"], {"input_mode": "box"})
    await hass.async_block_till_done()
    assert hass.states.get("number.b3_0_l600pro_71_1_r").attributes["mode"] == "box"
    assert hass.states.get("number.b3_0_l600pro_71_5_fan").attributes["mode"] == "box"
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_startup_catch_up(hass, client, freezer):
    """HA starting up: the schedule must put the light where it should be."""
    from datetime import datetime
    from homeassistant.const import EVENT_HOMEASSISTANT_STARTED
    from homeassistant.core import CoreState
    from homeassistant.util import dt as dt_util

    tz = dt_util.get_default_time_zone()
    freezer.move_to(datetime(2026, 10, 14, 23, 13, 0, tzinfo=tz))
    hass.set_state(CoreState.not_running)
    steps = [{"time": "15:30", "target": "Nature", "brightness": 100, "fade": 30, "days": [0, 1, 2, 3, 4, 5, 6]},
             {"time": "22:00", "target": "__off__", "brightness": 100, "fade": 45, "days": [0, 1, 2, 3, 4, 5, 6]}]
    entry = MockConfigEntry(domain=DOMAIN, unique_id=ADDR, title="B3.0-L600pro-71",
                            data={CONF_ADDRESS: ADDR, CONF_NAME: "B3.0-L600pro-71"}, options={"schedule": steps})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert sent(client) == []
    hass.set_state(CoreState.running)
    hass.bus.async_fire(EVENT_HOMEASSISTANT_STARTED)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert sent(client) == ["FBF9000000005555"]      # 22:00 Off is the current step
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_schedule_step_retries(hass, client, freezer, caplog):
    """Light unreachable at step time (phone app connected): keep retrying."""
    import logging
    from datetime import datetime
    from homeassistant.util import dt as dt_util
    from pytest_homeassistant_custom_component.common import async_fire_time_changed
    from bleak.exc import BleakError

    caplog.set_level(logging.INFO, logger="custom_components.weekaqua")
    tz = dt_util.get_default_time_zone()
    freezer.move_to(datetime(2026, 10, 14, 23, 34, 0, tzinfo=tz))
    steps = [{"time": "23:35", "target": "__off__", "brightness": 100, "fade": 0, "days": [0, 1, 2, 3, 4, 5, 6]},
             {"time": "15:30", "target": "Nature", "brightness": 100, "fade": 15, "days": [0, 1, 2, 3, 4, 5, 6]}]
    entry = MockConfigEntry(domain=DOMAIN, unique_id=ADDR, title="B3.0-L600pro-71",
                            data={CONF_ADDRESS: ADDR, CONF_NAME: "B3.0-L600pro-71"}, options={"schedule": steps})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    await hass.services.async_call("select", "select_option",
        {"entity_id": "select.b3_0_l600pro_71_preset", "option": "Nature"}, blocking=True)

    # First 3 writes fail (2 tries each: send() retries once internally), then it works
    fails = {"n": 0}
    orig = client.write_gatt_char.side_effect
    async def flaky(*args, **kwargs):
        if fails["n"] < 6:
            fails["n"] += 1
            raise BleakError("device busy")
    client.write_gatt_char.side_effect = flaky
    client.write_gatt_char.reset_mock()
    freezer.move_to(datetime(2026, 10, 14, 23, 35, 0, tzinfo=tz))
    async_fire_time_changed(hass)
    await hass.async_block_till_done(wait_background_tasks=True)
    out = sent(client)
    print(out[-2:], [r.getMessage() for r in caplog.records if "weekaqua" in r.name][-4:])
    assert out[-1] == "FBF9000000005555"
    assert hass.states.get("light.b3_0_l600pro_71").state == "off"
    assert "Running schedule step 23:35 (every day): from R 51% G 100% B 51% UV 0% to Off, instantly" in caplog.text
    assert "retrying in 30 s" in caplog.text and "succeeded after retrying" in caplog.text

    # A fade whose last steps can't be sent still ends at its target
    fails["n"] = -10**9
    async def fail_late(*args, **kwargs):
        data = args[1]
        if data == bytes.fromhex("FBF977EB77005555") and fails["n"] < -10**9 + 4:
            fails["n"] += 1
            raise BleakError("busy at the end")
    client.write_gatt_char.side_effect = fail_late
    client.write_gatt_char.reset_mock()
    await hass.services.async_call("light", "turn_on",
        {"entity_id": "light.b3_0_l600pro_71", "effect": "Nature", "transition": 30}, blocking=True)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert hass.states.get("select.b3_0_l600pro_71_preset").state == "Nature"
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_fade_curve_smoothness_and_state_updates(hass, client):
    """Fake clock: check the curve, the command count per smoothness, and throttled states."""
    import asyncio
    entry = await setup(hass)
    light = "light.b3_0_l600pro_71"
    clock = {"t": 0.0}
    loop = asyncio.get_running_loop()
    real_time = loop.time

    async def fake_sleep(delay):          # advance a fake clock instead of waiting
        clock["t"] += max(0.0, delay)

    states = []
    hass.bus.async_listen("state_changed", lambda e: states.append(e.data["entity_id"]) if e.data["entity_id"] == light else None)

    async def run_fade(seconds, options=None):
        if options:
            flow = await hass.config_entries.options.async_init(entry.entry_id)
            flow = await hass.config_entries.options.async_configure(flow["flow_id"], {"next_step_id": "light_settings"})
            flow = await hass.config_entries.options.async_configure(flow["flow_id"], {"next_step_id": "fade"})
            await hass.config_entries.options.async_configure(flow["flow_id"], options)
            await hass.async_block_till_done()
        await hass.services.async_call("light", "turn_off", {"entity_id": light}, blocking=True)
        client.write_gatt_char.reset_mock(); states.clear(); clock["t"] = 0.0
        with patch("custom_components.weekaqua.device.asyncio.sleep", fake_sleep), \
             patch.object(loop, "time", lambda: clock["t"]):
            await hass.services.async_call("light", "turn_on",
                {"entity_id": light, "effect": "White", "transition": seconds}, blocking=True)
            await hass.async_block_till_done(wait_background_tasks=True)
        return sent(client)

    # New setups default to Medium smoothness and the Natural curve
    assert entry.runtime_data.fade_interval == 10.0 and entry.runtime_data.fade_curve == "perceptual"
    out = await run_fade(2700)
    assert out[-1] == "FBF97EEB69005555" and len(out) <= 2700 / 10 + 1
    # Fine + natural curve, 45-minute sunrise into White (7E EB 69 00)
    out = await run_fade(2700, {"fade_interval": "fine", "fade_curve": "perceptual"})
    levels = [bytes.fromhex(c)[3] for c in out]           # green channel
    print("fine/natural:", len(out), "commands,", len(states), "light state updates; first greens", levels[:8])
    assert out[-1] == "FBF97EEB69005555"
    assert all(b - a >= 0 and b - a <= 1 for a, b in zip(levels, levels[1:]))   # never more than 1 level per step
    assert len(states) <= 2700 / 30 + 3                     # states every 30 s, not every step
    mid = bytes.fromhex(out[len(out) // 2])[3]
    assert mid < 235 / 2                                    # natural curve: dim for longer

    # Coarse: at most one command per 30 s
    out = await run_fade(2700, {"fade_interval": "coarse", "fade_curve": "perceptual"})
    print("coarse:", len(out), "commands")
    assert len(out) <= 2700 / 30 + 1 and out[-1] == "FBF97EEB69005555"

    # Linear + medium
    out = await run_fade(600, {"fade_interval": "medium", "fade_curve": "linear"})
    greens = [bytes.fromhex(c)[3] for c in out]
    print("linear/medium:", len(out), "commands, half-way green", greens[len(greens)//2])
    assert len(out) <= 61 and abs(greens[len(greens) // 2] - 118) <= 5
    assert entry.options["fade_interval"] == "10" and entry.options["fade_curve"] == "linear"   # stored as seconds
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_schedule_step_fade_overrides(hass, client, freezer):
    import asyncio
    from datetime import datetime
    from homeassistant.util import dt as dt_util
    from pytest_homeassistant_custom_component.common import async_fire_time_changed

    tz = dt_util.get_default_time_zone()
    freezer.move_to(datetime(2026, 10, 14, 7, 0, 0, tzinfo=tz))
    entry = await setup(hass)

    async def add(values):
        flow = await hass.config_entries.options.async_init(entry.entry_id)
        flow = await hass.config_entries.options.async_configure(flow["flow_id"], {"next_step_id": "schedule"})
        flow = await hass.config_entries.options.async_configure(flow["flow_id"], {"next_step_id": "add_schedule"})
        labels = [o["label"] for o in next(v for k, v in flow["data_schema"].schema.items() if str(k) == "curve").config["options"]]
        labels.append(flow["description_placeholders"]["general"])
        await hass.config_entries.options.async_configure(flow["flow_id"], values)
        await hass.async_block_till_done()
        return labels

    base = {"target": "White", "brightness": 100, "fade": 45, "days": [str(i) for i in range(7)]}
    labels = await add({**base, "time": "08:00:00", "curve": "linear", "smoothness": "coarse"})
    assert labels[0] == "Use general setting"
    assert labels[-1] == "General setting now: curve natural, smoothness medium."   # shown in the description
    await add({**base, "time": "09:00:00", "target": "__off__", "curve": "default", "smoothness": "default"})
    steps = entry.options["schedule"]
    assert steps[0] == {"time": "08:00", "target": "White", "brightness": 100, "fade": 45.0,
                        "days": [0, 1, 2, 3, 4, 5, 6], "curve": "linear", "smoothness": "30"}
    assert "curve" not in steps[1] and "smoothness" not in steps[1]
    st = hass.states.get("switch.b3_0_l600pro_71_schedule").attributes["steps"]
    print(st)
    assert st[0] == "08:00 · On · White 100% · fade 45 min (linear, coarse) · every day"
    assert st[1] == "09:00 · Off · fade 45 min from 08:15 · every day"

    # Run the 08:00 step on a fake clock: coarse => <= 91 commands, linear => half-way ~ half
    clock = {"t": 0.0}
    loop = asyncio.get_running_loop()
    async def fake_sleep(delay):
        clock["t"] += max(0.0, delay)
    client.write_gatt_char.reset_mock()
    with patch("custom_components.weekaqua.device.asyncio.sleep", fake_sleep), \
         patch("custom_components.weekaqua.schedule.asyncio.sleep", fake_sleep), \
         patch.object(loop, "time", lambda: clock["t"]):
        scheduler = entry.runtime_data.scheduler
        await scheduler._run(scheduler.steps[0], 45 * 60)
        await hass.async_block_till_done(wait_background_tasks=True)
    out = sent(client)
    greens = [bytes.fromhex(c)[3] for c in out]
    print(len(out), greens[len(greens) // 2])
    assert out[-1] == "FBF97EEB69005555" and len(out) <= 91
    assert abs(greens[len(greens) // 2] - 118) <= 6     # linear, not the natural curve
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_recent_presets_sensors_and_logs(hass, client, freezer, caplog):
    import logging
    from datetime import datetime
    from homeassistant.util import dt as dt_util

    caplog.set_level(logging.INFO, logger="custom_components.weekaqua")
    tz = dt_util.get_default_time_zone()
    freezer.move_to(datetime(2026, 10, 15, 0, 58, 30, tzinfo=tz))
    options = {
        "presets": {"Chat GPT": {"levels": [120, 235, 120, 70], "fan": 40},
                    "Night": {"levels": [0, 0, 40, 20], "fan": None},
                    "Reef": {"levels": [50, 80, 235, 235], "fan": None}},
        "schedule": [
            {"time": "00:59", "target": "Chat GPT", "brightness": 100, "fade": 60, "days": [0, 1, 2, 3, 4, 5, 6]},
            {"time": "15:00", "target": "Green", "brightness": 100, "fade": 60, "days": [0, 1, 2, 3, 4, 5, 6], "curve": "linear", "smoothness": "30"},
            {"time": "21:00", "target": "__off__", "brightness": 100, "fade": 60, "days": [0, 1, 2, 3, 4, 5, 6]},
        ],
    }
    entry = MockConfigEntry(domain=DOMAIN, unique_id=ADDR, title="B3.0-L600pro-71",
                            data={CONF_ADDRESS: ADDR, CONF_NAME: "B3.0-L600pro-71"}, options=options)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    sel = "select.b3_0_l600pro_71_preset"
    opts = hass.states.get(sel).attributes["options"]
    assert opts[:4] == ["Chat GPT", "Night", "Reef", "Green"]          # own presets first

    await hass.services.async_call("select", "select_option", {"entity_id": sel, "option": "Reef"}, blocking=True)
    await hass.services.async_call("light", "turn_on", {"entity_id": "light.b3_0_l600pro_71", "effect": "Night"}, blocking=True)
    await hass.services.async_call("select", "select_option", {"entity_id": sel, "option": "White"}, blocking=True)  # built-in: no reorder
    assert hass.states.get(sel).attributes["options"][:4] == ["Night", "Reef", "Chat GPT", "Green"]
    assert hass.states.get("light.b3_0_l600pro_71").attributes["effect_list"][:3] == ["Night", "Reef", "Chat GPT"]

    # Order survives a reload (e.g. after saving a preset)
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get(sel).attributes["options"][:3] == ["Night", "Reef", "Chat GPT"]

    # Sensors
    steps = hass.states.get("sensor.b3_0_l600pro_71_all_steps")
    print(steps.state, steps.attributes)
    assert steps.state == "00:59 · On · Chat GPT | 15:00 · On · Green | 21:00 · Off"
    assert steps.attributes["step_2"] == "15:00 · On · Green 100% · fade 60 min (linear, coarse) · every day"
    cur = hass.states.get("sensor.b3_0_l600pro_71_current_step")
    print(cur.state)
    assert cur.state == "21:00 · Off · fade 60 min from 20:00 · every day"

    # Run the 00:59 step and check the log explains everything
    await hass.services.async_call("light", "turn_off", {"entity_id": "light.b3_0_l600pro_71"}, blocking=True)
    caplog.clear()
    scheduler = entry.runtime_data.scheduler
    await scheduler._run(scheduler.steps[0], 3600)
    await hass.async_block_till_done(wait_background_tasks=True)
    lines = [r.getMessage() for r in caplog.records if r.name.startswith("custom_components.weekaqua")]
    for line in lines:
        print(line)
    text = "\n".join(lines)
    assert "Running schedule step 00:59 (every day): from R 0% G 0% B 0% UV 0% to preset 'Chat GPT' at 100% (R 51% G 100% B 51% UV 30%), fan 40%, fading over 60 min, curve natural (general setting), smoothness medium (general setting)" in text
    assert "Fade started: R 0% G 0% B 0% UV 0% -> R 51% G 100% B 51% UV 30% over 60 min, curve natural, smoothness medium" in text
    assert "Fade finished after" in text and "commands sent, now at R 51% G 100% B 51% UV 30%" in text
    assert hass.states.get(sel).attributes["options"][0] == "Chat GPT"     # schedule use counts too
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_power_limit(hass, client):
    entry = await setup(hass)
    call = hass.services.async_call
    light, power = "light.b3_0_l600pro_71", "sensor.b3_0_l600pro_71_power"
    g, b = "number.b3_0_l600pro_71_2_g", "number.b3_0_l600pro_71_3_b"

    # Full white with every channel at 100 % (144 %) is scaled down to <= 100 %
    await call("light", "turn_on", {"entity_id": light, "rgbw_color": [255, 255, 255, 255], "brightness": 255}, blocking=True)
    print(sent(client)[-1], hass.states.get(power).state)
    assert sent(client)[-1] == "FBF9A3A3A3A35555"            # 163 each = same color, 99.9 %
    assert float(hass.states.get(power).state) <= 100

    # App preset Gorgeous (101.8 %) is scaled slightly to stay within 100 %, and still recognised
    await call("select", "select_option", {"entity_id": "select.b3_0_l600pro_71_preset", "option": "Gorgeous"}, blocking=True)
    assert sent(client)[-1] == "FBF9BD5CB8E65555"
    assert float(hass.states.get(power).state) <= 100
    assert hass.states.get("select.b3_0_l600pro_71_preset").state == "Gorgeous"
    # ...and lowering a channel from there is allowed
    await call("number", "set_value", {"entity_id": b, "value": 70}, blocking=True)

    # A single slider that would push past 100 % is refused, like the app
    await call("select", "select_option", {"entity_id": "select.b3_0_l600pro_71_preset", "option": "Colorful"}, blocking=True)
    client.write_gatt_char.reset_mock()
    with pytest.raises(Exception, match="Total power would be 1"):
        await call("number", "set_value", {"entity_id": g, "value": 100}, blocking=True)
    assert sent(client) == []

    # Custom preset over 100 % can't be saved
    flow = await hass.config_entries.options.async_init(entry.entry_id)
    flow = await hass.config_entries.options.async_configure(flow["flow_id"], {"next_step_id": "presets"})
    flow = await hass.config_entries.options.async_configure(flow["flow_id"], {"next_step_id": "add_preset"})
    res = await hass.config_entries.options.async_configure(flow["flow_id"],
        {"name": "Blinding", "red": 100, "green": 100, "blue": 100, "uv": 100})
    # Not a dead end: the total is shown, with "scale down" or "go back"
    assert res["type"] is FlowResultType.MENU and res["step_id"] == "power_over"
    assert res["description_placeholders"]["power"] == "144"
    assert res["description_placeholders"]["scaled"] == "R 69% G 69% B 69% UV 69%"
    back = await hass.config_entries.options.async_configure(res["flow_id"], {"next_step_id": "power_back"})
    assert back["step_id"] == "add_preset"
    vals = {str(k): k.default() for k in back["data_schema"].schema if callable(getattr(k, "default", None))}
    assert vals["name"] == "Blinding" and vals["red"] == 100           # your values are kept
    res = await hass.config_entries.options.async_configure(back["flow_id"],
        {"name": "Blinding", "red": 100, "green": 100, "blue": 100, "uv": 100})
    done = await hass.config_entries.options.async_configure(res["flow_id"], {"next_step_id": "power_scale"})
    assert done["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert entry.options["presets"]["Blinding"]["levels"] == [163, 163, 163, 163]

    # Turning the limit off (Configure -> Power limit) allows it
    flow = await hass.config_entries.options.async_init(entry.entry_id)
    flow = await hass.config_entries.options.async_configure(flow["flow_id"], {"next_step_id": "light_settings"})
    assert flow["menu_options"] == ["fade", "power", "display"]
    flow = await hass.config_entries.options.async_configure(flow["flow_id"], {"next_step_id": "power"})
    await hass.config_entries.options.async_configure(flow["flow_id"], {"power_limit": False})
    await hass.async_block_till_done()
    await call("light", "turn_on", {"entity_id": light, "rgbw_color": [255, 255, 255, 255], "brightness": 255}, blocking=True)
    assert sent(client)[-1] == "FBF9EBEBEBEB5555"
    assert hass.states.get(power).state == "144.0"
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_step_icons(hass, client, freezer):
    """Current/Next step icons: sunrise (on after off), change (on while on), sunset (off)."""
    from datetime import datetime
    from homeassistant.util import dt as dt_util

    tz = dt_util.get_default_time_zone()
    every = [0, 1, 2, 3, 4, 5, 6]
    steps = [
        {"time": "08:00", "target": "Nature", "brightness": 100, "fade": 30, "days": every},
        {"time": "13:00", "target": "White", "brightness": 100, "fade": 30, "days": every},
        {"time": "21:00", "target": "__off__", "brightness": 100, "fade": 60, "days": every},
    ]
    freezer.move_to(datetime(2026, 10, 15, 10, 0, 0, tzinfo=tz))
    entry = MockConfigEntry(domain=DOMAIN, unique_id=ADDR, title="B3.0-L600pro-71",
                            data={CONF_ADDRESS: ADDR, CONF_NAME: "B3.0-L600pro-71"}, options={"schedule": steps})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    cur, nxt = "sensor.b3_0_l600pro_71_current_step", "sensor.b3_0_l600pro_71_next_step"

    def icons():
        return hass.states.get(cur).attributes.get("icon"), hass.states.get(nxt).attributes.get("icon")

    assert icons() == ("mdi:weather-sunset-up", "mdi:palette")              # 10:00
    assert hass.states.get(cur).attributes["kind"] == "sunrise"
    for when, expected in [
        ((14, 0), ("mdi:palette", "mdi:weather-sunset-down")),              # after the midday change
        ((22, 0), ("mdi:weather-sunset-down", "mdi:weather-sunset-up")),    # night: next is tomorrow's sunrise
    ]:
        freezer.move_to(datetime(2026, 10, 15, *when, 0, tzinfo=tz))
        entry.runtime_data.scheduler._notify()
        await hass.async_block_till_done()
        assert icons() == expected, when

    await hass.services.async_call("switch", "turn_off", {"entity_id": "switch.b3_0_l600pro_71_schedule"}, blocking=True)
    assert icons() == ("mdi:calendar-remove", "mdi:calendar-arrow-right")
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_edit_preset(hass, client):
    options = {
        "presets": {"Chat GPT": {"levels": [120, 235, 120, 70], "fan": 40},
                    "Night": {"levels": [0, 0, 40, 20], "fan": None}},
        "schedule": [{"time": "15:00", "target": "Chat GPT", "brightness": 100, "fade": 60, "days": [0, 1, 2, 3, 4, 5, 6]},
                     {"time": "21:00", "target": "__off__", "brightness": 100, "fade": 60, "days": [0, 1, 2, 3, 4, 5, 6]}],
    }
    entry = MockConfigEntry(domain=DOMAIN, unique_id=ADDR, title="B3.0-L600pro-71",
                            data={CONF_ADDRESS: ADDR, CONF_NAME: "B3.0-L600pro-71"}, options=options)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    flow = await hass.config_entries.options.async_init(entry.entry_id)
    flow = await hass.config_entries.options.async_configure(flow["flow_id"], {"next_step_id": "presets"})
    assert flow["menu_options"] == ["add_preset", "edit_preset", "remove_preset"]
    flow = await hass.config_entries.options.async_configure(flow["flow_id"], {"next_step_id": "edit_preset"})
    labels = [o["label"] for o in next(iter(flow["data_schema"].schema.values())).config["options"]]
    print(labels)
    assert labels[0] == "Chat GPT — R 51% G 100% B 51% UV 30% · fan 40% · power 91%"
    assert labels[1] == "Night — R 0% G 0% B 17% UV 9% · power 10%"

    # Pick Chat GPT: the form shows its values, name included
    flow = await hass.config_entries.options.async_configure(flow["flow_id"], {"preset": "Chat GPT"})
    assert flow["step_id"] == "edit_preset_values"
    defaults = {str(k): k.default() for k in flow["data_schema"].schema if callable(getattr(k, "default", None))}
    assert defaults["name"] == "Chat GPT" and defaults["red"] == 51 and defaults["green"] == 100 and defaults["uv"] == 30
    assert flow["description_placeholders"]["used_by"] == "15:00"

    # Renaming to an existing preset is refused
    bad = await hass.config_entries.options.async_configure(flow["flow_id"],
        {"name": "Night", "red": 51, "green": 100, "blue": 51, "uv": 30, "fan": 40})
    assert bad["errors"] == {"name": "name_exists"}

    # Rename + change UV + show on the light now
    client.write_gatt_char.reset_mock()
    done = await hass.config_entries.options.async_configure(bad["flow_id"],
        {"name": "Afternoon", "red": 51, "green": 100, "blue": 51, "uv": 10, "fan": 40, "apply": True})
    assert done["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    print(sent(client))
    assert sent(client) == ["FC5E555555555555", "FBF978EB78185555"]
    assert list(entry.options["presets"]) == ["Afternoon", "Night"]          # same place, new name
    assert entry.options["presets"]["Afternoon"] == {"levels": [120, 235, 120, 24], "fan": 40}
    assert entry.options["schedule"][0]["target"] == "Afternoon"              # schedule followed the rename
    assert "Afternoon" in hass.states.get("select.b3_0_l600pro_71_preset").attributes["options"]

    # Adding a preset with an existing name is refused (edit is for that)
    flow = await hass.config_entries.options.async_init(entry.entry_id)
    flow = await hass.config_entries.options.async_configure(flow["flow_id"], {"next_step_id": "presets"})
    flow = await hass.config_entries.options.async_configure(flow["flow_id"], {"next_step_id": "add_preset"})
    bad = await hass.config_entries.options.async_configure(flow["flow_id"],
        {"name": "Night", "red": 0, "green": 0, "blue": 20, "uv": 10})
    assert bad["errors"] == {"name": "name_exists"}

    # Remove list shows values too
    flow = await hass.config_entries.options.async_init(entry.entry_id)
    flow = await hass.config_entries.options.async_configure(flow["flow_id"], {"next_step_id": "presets"})
    flow = await hass.config_entries.options.async_configure(flow["flow_id"], {"next_step_id": "remove_preset"})
    labels = [o["label"] for o in next(iter(flow["data_schema"].schema.values())).config["options"]]
    assert labels[0].startswith("Afternoon — R 51% G 100% B 51% UV 10%")
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_acclimation(hass, client, freezer):
    """60 % -> 100 % in 10 % steps and 2 h -> normal in 30 min steps, every 7 days; pause; finish."""
    from datetime import datetime, timedelta
    from homeassistant.util import dt as dt_util
    from pytest_homeassistant_custom_component.common import async_fire_time_changed

    tz = dt_util.get_default_time_zone()
    every = [0, 1, 2, 3, 4, 5, 6]
    steps = [{"time": "15:00", "target": "Nature", "brightness": 100, "fade": 0, "days": every},
             {"time": "21:00", "target": "__off__", "brightness": 100, "fade": 0, "days": every}]
    day0 = datetime(2026, 10, 1, 10, 0, 0, tzinfo=tz)
    freezer.move_to(day0)
    entry = MockConfigEntry(domain=DOMAIN, unique_id=ADDR, title="B3.0-L600pro-71",
                            data={CONF_ADDRESS: ADDR, CONF_NAME: "B3.0-L600pro-71"}, options={"schedule": steps})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    sensor, switch = "sensor.b3_0_l600pro_71_acclimation", "switch.b3_0_l600pro_71_acclimation"
    nxt = "sensor.b3_0_l600pro_71_next_step"
    assert hass.states.get(sensor).state == "Not running"

    # Configure -> Acclimation: preview, then start
    flow = await hass.config_entries.options.async_init(entry.entry_id)
    flow = await hass.config_entries.options.async_configure(flow["flow_id"], {"next_step_id": "acclimation"})
    print(flow["description_placeholders"]["plan"])
    assert flow["description_placeholders"]["plan"] == "60% → 100% brightness, light period 2 h shorter → normal: 4 steps, back to normal after 28 days."
    bad = await hass.config_entries.options.async_configure(flow["flow_id"],
        {"start_brightness": 60, "brightness_step": 0, "interval_days": 7, "shorten": 120, "shorten_step": 30, "action": "start"})
    assert bad["errors"] == {"brightness_step": "step_zero"}
    await hass.config_entries.options.async_configure(bad["flow_id"],
        {"start_brightness": 60, "brightness_step": 10, "interval_days": 7, "shorten": 120, "shorten_step": 30, "action": "start"})
    await hass.async_block_till_done()
    st = hass.states.get(sensor)
    print(st.state, st.attributes)
    assert st.state == "60% · 2 h shorter"
    assert st.attributes["next_change"] == "2026-10-08" and st.attributes["back_to_normal"] == "2026-10-29"
    assert hass.states.get(switch).state == "on"
    # Off step moved 2 h earlier
    assert hass.states.get(nxt).attributes["step"].startswith("15:00 · On")
    sched = entry.runtime_data.scheduler
    assert sched.effective_time(steps[1]).strftime("%H:%M") == "19:00"

    async def run_on_step():
        client.write_gatt_char.reset_mock()
        await sched._run(sched.steps[0], 0)
        await hass.async_block_till_done()
        return sent(client)[-1]

    # On step at 60 %: Nature (77 EB 77 00) * 0.6 = 47 8D 47 00
    assert await run_on_step() == "FBF9478D47005555"

    # One week later at midnight: 70 %, 1 h 30 min shorter
    freezer.move_to(datetime(2026, 10, 8, 0, 0, 10, tzinfo=tz)); async_fire_time_changed(hass); await hass.async_block_till_done()
    assert hass.states.get(sensor).state == "70% · 1 h 30 min shorter"
    assert sched.effective_time(steps[1]).strftime("%H:%M") == "19:30"
    freezer.move_to(datetime(2026, 10, 8, 16, 0, 0, tzinfo=tz)); sched._notify(); await hass.async_block_till_done()
    assert hass.states.get(nxt).attributes["step"] == "19:30 (acclimation, normally 21:00) · Off · every day"
    # Every step sensor shows what actually happens, not the normal schedule
    assert hass.states.get("sensor.b3_0_l600pro_71_current_step").state == "15:00 · On · Nature 70% (acclimation, normally 100%) · every day"
    assert hass.states.get("sensor.b3_0_l600pro_71_all_steps").state == "15:00 · On · Nature 70% | 19:30 · Off (acclimation)"
    assert hass.states.get("sensor.b3_0_l600pro_71_all_steps").attributes["step_2"] == "19:30 (acclimation, normally 21:00) · Off · every day"
    assert await run_on_step() == "FBF953A453005555"     # 0.7

    # Pause for 3 days: level held, dates move by 3 days
    await hass.services.async_call("switch", "turn_off", {"entity_id": switch}, blocking=True)
    freezer.move_to(datetime(2026, 10, 18, 0, 0, 10, tzinfo=tz)); async_fire_time_changed(hass); await hass.async_block_till_done()
    assert hass.states.get(sensor).state.startswith("Paused · 70%")
    freezer.move_to(datetime(2026, 10, 11, 12, 0, 0, tzinfo=tz))   # back to the 11th: paused 3 days (8th -> 11th)
    await hass.services.async_call("switch", "turn_on", {"entity_id": switch}, blocking=True)
    assert hass.states.get(sensor).attributes["back_to_normal"] == "2026-11-01"

    # Long after the end: finishes by itself, normal schedule again
    freezer.move_to(datetime(2026, 11, 2, 0, 0, 10, tzinfo=tz)); async_fire_time_changed(hass); await hass.async_block_till_done()
    assert hass.states.get(sensor).state == "Finished"
    assert hass.states.get(switch).state == "off"
    assert sched.effective_time(steps[1]).strftime("%H:%M") == "21:00"
    assert await run_on_step() == "FBF977EB77005555"     # 100 % again
    assert hass.states.get("sensor.b3_0_l600pro_71_all_steps").state == "15:00 · On · Nature | 21:00 · Off"
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_preset_headroom_and_live_editing(hass, client):
    options = {"presets": {"Chat GPT": {"levels": [120, 235, 120, 70], "fan": 40}}}
    entry = MockConfigEntry(domain=DOMAIN, unique_id=ADDR, title="B3.0-L600pro-71",
                            data={CONF_ADDRESS: ADDR, CONF_NAME: "B3.0-L600pro-71"}, options=options)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    async def open_edit():
        flow = await hass.config_entries.options.async_init(entry.entry_id)
        flow = await hass.config_entries.options.async_configure(flow["flow_id"], {"next_step_id": "presets"})
        return await hass.config_entries.options.async_configure(flow["flow_id"], {"next_step_id": "edit_preset"})

    # Edit here: headroom for each channel, from the preset's values
    flow = await open_edit()
    flow = await hass.config_entries.options.async_configure(flow["flow_id"], {"preset": "Chat GPT", "how": "form"})
    print(flow["description_placeholders"]["headroom"])
    assert flow["description_placeholders"]["headroom"] == "With the other channels as shown, R up to 73%, G up to 100%, B up to 67%, UV up to 100%."

    # Load onto the light -> adjust live with a slider -> save the light into the preset
    flow = await open_edit()
    client.write_gatt_char.reset_mock()
    res = await hass.config_entries.options.async_configure(flow["flow_id"], {"preset": "Chat GPT", "how": "load"})
    assert res["type"] is FlowResultType.ABORT and res["reason"] == "loaded"
    assert sent(client) == ["FC5E555555555555", "FBF978EB78465555"]
    assert hass.states.get("sensor.b3_0_l600pro_71_power").state == "91.3"
    await hass.services.async_call("number", "set_value", {"entity_id": "number.b3_0_l600pro_71_4_uv", "value": 60}, blocking=True)
    assert hass.states.get("sensor.b3_0_l600pro_71_power").state == "94.6"   # live
    flow = await open_edit()
    res = await hass.config_entries.options.async_configure(flow["flow_id"], {"preset": "Chat GPT", "how": "save_light"})
    assert res["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert entry.options["presets"]["Chat GPT"] == {"levels": [120, 235, 120, 141], "fan": 40}
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_off_time_is_end_and_acclimation_channels(hass, client, freezer):
    from datetime import datetime
    from homeassistant.util import dt as dt_util

    tz = dt_util.get_default_time_zone()
    every = [0, 1, 2, 3, 4, 5, 6]
    steps = [{"time": "15:00", "target": "Nature", "brightness": 100, "fade": 60, "days": every},
             {"time": "21:00", "target": "__off__", "brightness": 100, "fade": 60, "days": every}]
    freezer.move_to(datetime(2026, 10, 16, 17, 0, 0, tzinfo=tz))
    entry = MockConfigEntry(domain=DOMAIN, unique_id=ADDR, title="B3.0-L600pro-71",
        data={CONF_ADDRESS: ADDR, CONF_NAME: "B3.0-L600pro-71"},
        options={"schedule": steps, "acclimation": {"start_brightness": 70, "brightness_step": 10, "interval_days": 7, "shorten": 60, "shorten_step": 30}})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    sched = entry.runtime_data.scheduler

    # Normal schedule: Off at 21:00 means the sunset runs 20:00-21:00
    assert sched.run_time(steps[1]).strftime("%H:%M") == "20:00" and sched.run_fade(steps[1]) == 60

    await entry.runtime_data.acclimation.async_start()
    await hass.async_block_till_done()
    # Acclimation 1 h shorter: off at 20:00, sunset from 19:00
    assert sched.effective_time(steps[1]).strftime("%H:%M") == "20:00"
    assert sched.run_time(steps[1]).strftime("%H:%M") == "19:00"
    nxt = hass.states.get("sensor.b3_0_l600pro_71_next_step")
    assert nxt.attributes["step"] == "20:00 (acclimation, normally 21:00) · Off · fade 60 min from 19:00 · every day"
    assert dt_util.as_local(dt_util.parse_datetime(nxt.state)).strftime("%H:%M") == "19:00"

    # The actual channel values of the current iteration
    cur = hass.states.get("sensor.b3_0_l600pro_71_current_step")
    print(cur.attributes)
    assert cur.attributes["channels"] == "R 35% G 70% B 35% UV 0% · power 61%"
    acc = hass.states.get("sensor.b3_0_l600pro_71_acclimation")
    assert acc.attributes["on_steps"] == {"15:00 Nature 70%": "R 35% G 70% B 35% UV 0% · power 61%"}

    # An Off step whose sunset would overlap the sunrise is shortened, still ending on time
    overlap = [{"time": "15:00", "target": "Nature", "brightness": 100, "fade": 60, "days": every},
               {"time": "16:30", "target": "__off__", "brightness": 100, "fade": 60, "days": every}]
    await entry.runtime_data.acclimation.async_stop()
    sched.steps = overlap
    assert sched.run_window(overlap[1]) == (16 * 60, 30)       # starts after the sunrise ends, 30 min
    assert sched.describe(overlap[1]) == "16:30 · Off · fade 30 min from 16:00 · every day"

    # The form refuses an Off fade that would start before midnight
    flow = await hass.config_entries.options.async_init(entry.entry_id)
    flow = await hass.config_entries.options.async_configure(flow["flow_id"], {"next_step_id": "schedule"})
    flow = await hass.config_entries.options.async_configure(flow["flow_id"], {"next_step_id": "add_schedule"})
    bad = await hass.config_entries.options.async_configure(flow["flow_id"],
        {"time": "00:30:00", "target": "__off__", "brightness": 100, "fade": 60, "curve": "default", "smoothness": "default", "days": [str(i) for i in every]})
    assert bad["errors"] == {"fade": "fade_before_midnight"}
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_connection_diagnostics_and_repairs(hass, client, freezer):
    from datetime import datetime, timedelta
    from bleak.exc import BleakError
    from homeassistant.helpers import issue_registry as ir
    from homeassistant.util import dt as dt_util
    from custom_components.weekaqua.diagnostics import async_get_config_entry_diagnostics

    tz = dt_util.get_default_time_zone()
    freezer.move_to(datetime(2026, 10, 16, 12, 0, 0, tzinfo=tz))
    entry = await setup(hass)
    conn, last = "binary_sensor.b3_0_l600pro_71_connection", "sensor.b3_0_l600pro_71_last_command"
    assert hass.states.get(conn).state == "unknown"             # nothing sent yet
    await hass.services.async_call("select", "select_option", {"entity_id": "select.b3_0_l600pro_71_preset", "option": "Nature"}, blocking=True)
    assert hass.states.get(conn).state == "on"
    assert hass.states.get(last).state.startswith("2026-10-16T")

    # The light becomes unreachable: off at once, Repairs notice after 3 failures over 10 min
    client.write_gatt_char.side_effect = BleakError("busy")
    for minutes in (0, 5, 11):
        freezer.move_to(datetime(2026, 10, 16, 12, minutes, 30, tzinfo=tz))
        with pytest.raises(Exception):
            await hass.services.async_call("select", "select_option", {"entity_id": "select.b3_0_l600pro_71_preset", "option": "White"}, blocking=True)
        if minutes == 5:
            assert ir.async_get(hass).async_get_issue(DOMAIN, f"unreachable_{ADDR}") is None
    assert hass.states.get(conn).state == "off"
    assert hass.states.get(conn).attributes["failed_in_a_row"] == 3
    issue = ir.async_get(hass).async_get_issue(DOMAIN, f"unreachable_{ADDR}")
    assert issue is not None and issue.translation_key == "light_unreachable"

    diag = await async_get_config_entry_diagnostics(hass, entry)
    assert diag["entry"]["data"]["address"] == "**REDACTED**"
    assert diag["connection"]["failed_in_a_row"] == 3 and "busy" in diag["connection"]["last_error"]
    assert diag["light"]["levels"] == [0x77, 0xEB, 0x77, 0]

    # Back in range: notice disappears by itself
    client.write_gatt_char.side_effect = None
    await hass.services.async_call("select", "select_option", {"entity_id": "select.b3_0_l600pro_71_preset", "option": "White"}, blocking=True)
    assert hass.states.get(conn).state == "on"
    assert ir.async_get(hass).async_get_issue(DOMAIN, f"unreachable_{ADDR}") is None
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_maintenance_mode(hass, client, freezer):
    from datetime import datetime
    from homeassistant.util import dt as dt_util
    from pytest_homeassistant_custom_component.common import async_fire_time_changed

    tz = dt_util.get_default_time_zone()
    every = [0, 1, 2, 3, 4, 5, 6]
    steps = [{"time": "15:00", "target": "Nature", "brightness": 100, "fade": 0, "days": every},
             {"time": "16:00", "target": "Fresh", "brightness": 100, "fade": 0, "days": every}]
    freezer.move_to(datetime(2026, 10, 16, 15, 30, 0, tzinfo=tz))
    entry = MockConfigEntry(domain=DOMAIN, unique_id=ADDR, title="B3.0-L600pro-71",
        data={CONF_ADDRESS: ADDR, CONF_NAME: "B3.0-L600pro-71"},
        options={"schedule": steps, "modes": {"maintenance": {"preset": "White", "minutes": 45}, "photo": {"preset": "Colorful", "minutes": 30}}})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    sw = "switch.b3_0_l600pro_71_maintenance_mode"

    client.write_gatt_char.reset_mock()
    await hass.services.async_call("switch", "turn_on", {"entity_id": sw}, blocking=True)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert sent(client)[-1] == "FBF97EEB69005555"                       # White
    assert len(sent(client)) > 1                                        # 20 s ramp by default
    st = hass.states.get(sw)
    assert st.state == "on" and st.attributes["ends_at"].startswith("2026-10-16T16:15")

    # The 16:00 step is skipped while maintenance mode is on
    client.write_gatt_char.reset_mock()
    freezer.move_to(datetime(2026, 10, 16, 16, 0, 0, tzinfo=tz)); async_fire_time_changed(hass)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert sent(client) == []

    # At 16:15 it ends by itself and fades back to where the schedule is (16:00 Fresh)
    freezer.move_to(datetime(2026, 10, 16, 16, 15, 1, tzinfo=tz)); async_fire_time_changed(hass)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert hass.states.get(sw).state == "off"
    assert sent(client)[-1] == "FBF959EB60005555"                       # Fresh
    assert len(sent(client)) > 1                                        # faded, not jumped

    # Photo mode can be ended early
    await hass.services.async_call("switch", "turn_on", {"entity_id": "switch.b3_0_l600pro_71_photo_mode"}, blocking=True)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert sent(client)[-1] == "FBF9EB5E94EB5555"                       # Colorful
    await hass.services.async_call("switch", "turn_off", {"entity_id": "switch.b3_0_l600pro_71_photo_mode"}, blocking=True)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert sent(client)[-1] == "FBF959EB60005555"
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_maintenance_switches_filter_and_co2(hass, client, freezer):
    from datetime import datetime
    from homeassistant.util import dt as dt_util
    from pytest_homeassistant_custom_component.common import async_fire_time_changed, async_mock_service

    tz = dt_util.get_default_time_zone()
    on_calls = async_mock_service(hass, "homeassistant", "turn_on")
    off_calls = async_mock_service(hass, "homeassistant", "turn_off")
    every = [0, 1, 2, 3, 4, 5, 6]
    steps = [{"time": "15:00", "target": "Nature", "brightness": 100, "fade": 0, "days": every},
             {"time": "21:00", "target": "__off__", "brightness": 100, "fade": 0, "days": every}]
    co2 = {"enabled": True, "entity_id": "switch.co2_plug", "lead": 60, "fallback": 50,
           "control": True, "on_before": 60, "off_before": 60, "max_hours": 10}   # CO₂ 14:00-20:00
    modes = {"maintenance": {"preset": "White", "minutes": 60, "filter_off": True, "co2_off": True},
             "photo": {"preset": "Colorful", "minutes": 30}}
    freezer.move_to(datetime(2026, 10, 16, 16, 0, 0, tzinfo=tz))
    hass.states.async_set("switch.fluval", "on")
    hass.states.async_set("switch.co2_plug", "on")
    entry = MockConfigEntry(domain=DOMAIN, unique_id=ADDR, title="B3.0-L600pro-71",
        data={CONF_ADDRESS: ADDR, CONF_NAME: "B3.0-L600pro-71"},
        options={"schedule": steps, "co2": co2, "modes": modes, "filter_entity": "switch.fluval"})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    sched = entry.runtime_data.scheduler
    sw = "switch.b3_0_l600pro_71_maintenance_mode"
    call = hass.services.async_call

    async def at(h, m, s=0, day=16):
        freezer.move_to(datetime(2026, 10, day, h, m, s, tzinfo=tz))
        async_fire_time_changed(hass)
        await let_loop_run()
        await hass.async_block_till_done(wait_background_tasks=True)

    def plugs(calls):
        return [c.data["entity_id"] for c in calls]

    def mirror(entity_id, state):  # the mocked service doesn't change the plug, so do it here
        hass.states.async_set(entity_id, state)

    # On: filter and CO₂ off
    await call("switch", "turn_on", {"entity_id": sw}, blocking=True)
    assert plugs(off_calls) == ["switch.fluval", "switch.co2_plug"]
    assert hass.states.get(sw).attributes["filter_off"] and hass.states.get(sw).attributes["co2_off"]
    mirror("switch.fluval", "off"); mirror("switch.co2_plug", "off")

    # Ends by itself after 60 min: light back to the schedule, filter and CO₂ stay off
    client.write_gatt_char.reset_mock()
    await at(17, 0, 1)
    assert hass.states.get(sw).state == "off" and sent(client) != []
    assert on_calls == [] and sched.held == {"filter": True, "co2": True}
    # ... even when the next day's CO₂ hours start
    await at(14, 0, day=17)
    await entry.runtime_data.co2_control.catch_up()
    assert on_calls == []

    # Back to schedule brings both back (CO₂ is inside its 14:00-20:00 hours)
    await at(14, 30, day=17)
    await call("button", "press", {"entity_id": "button.b3_0_l600pro_71_back_to_schedule"}, blocking=True)
    assert plugs(on_calls) == ["switch.fluval", "switch.co2_plug"] and sched.held == {}
    mirror("switch.fluval", "on"); mirror("switch.co2_plug", "on")

    # Turned off by hand: both back at once
    on_calls.clear(); off_calls.clear()
    await call("switch", "turn_on", {"entity_id": sw}, blocking=True)
    mirror("switch.fluval", "off"); mirror("switch.co2_plug", "off")
    await call("switch", "turn_off", {"entity_id": sw}, blocking=True)
    assert plugs(on_calls) == ["switch.fluval", "switch.co2_plug"]
    mirror("switch.fluval", "on"); mirror("switch.co2_plug", "on")

    # Outside the CO₂ hours (after 20:00): CO₂ off already, held off; by hand back -> filter only
    await at(20, 30, day=17)
    mirror("switch.co2_plug", "off")
    on_calls.clear(); off_calls.clear()
    await call("switch", "turn_on", {"entity_id": sw}, blocking=True)
    assert plugs(off_calls) == ["switch.fluval"]
    mirror("switch.fluval", "off")
    await call("switch", "turn_off", {"entity_id": sw}, blocking=True)
    assert plugs(on_calls) == ["switch.fluval"]

    # A filter that was already off (e.g. feeding pause) isn't switched on by the mode
    mirror("switch.fluval", "off")
    on_calls.clear()
    await call("switch", "turn_on", {"entity_id": sw}, blocking=True)
    await call("switch", "turn_off", {"entity_id": sw}, blocking=True)
    assert on_calls == []
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_photo_mode_own_levels_and_back_at_once(hass, client, freezer):
    from datetime import datetime
    from homeassistant.util import dt as dt_util
    from pytest_homeassistant_custom_component.common import async_fire_time_changed, async_mock_service
    from custom_components.weekaqua.lightplan import plan_minutes

    tz = dt_util.get_default_time_zone()
    on_calls = async_mock_service(hass, "homeassistant", "turn_on")
    off_calls = async_mock_service(hass, "homeassistant", "turn_off")
    every = [0, 1, 2, 3, 4, 5, 6]
    steps = [{"time": "15:00", "target": "Nature", "brightness": 100, "fade": 60, "days": every, "curve": "linear"},
             {"time": "21:00", "target": "__off__", "brightness": 100, "fade": 0, "days": every}]
    modes = {"maintenance": {"preset": "White", "minutes": 60},
             "photo": {"preset": "__custom__", "levels": [100, 50, 25, 0], "minutes": 30,
                       "filter_off": True, "co2_off": True}}             # no CO₂ control: CO₂ box does nothing
    freezer.move_to(datetime(2026, 10, 16, 15, 30, 0, tzinfo=tz))     # halfway through the sunrise
    hass.states.async_set("switch.fluval", "on")
    entry = MockConfigEntry(domain=DOMAIN, unique_id=ADDR, title="B3.0-L600pro-71",
        data={CONF_ADDRESS: ADDR, CONF_NAME: "B3.0-L600pro-71"},
        options={"schedule": steps, "modes": modes, "filter_entity": "switch.fluval"})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    sw = "switch.b3_0_l600pro_71_photo_mode"
    call = hass.services.async_call

    client.write_gatt_char.reset_mock()
    await call("switch", "turn_on", {"entity_id": sw}, blocking=True)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert sent(client)[-1] == "FBF9643219005555" and len(sent(client)) > 1   # own levels, 20 s ramp
    assert [c.data["entity_id"] for c in off_calls] == ["switch.fluval"]
    st = hass.states.get(sw).attributes
    assert st["preset"] is None and st["levels"] == "R 43% G 21% B 11% UV 0%" and st["co2_off"] is False
    hass.states.async_set("switch.fluval", "off")

    # Turned off at 15:40: at once to where the sunrise is now, then the sunrise continues
    freezer.move_to(datetime(2026, 10, 16, 15, 40, 0, tzinfo=tz))
    client.write_gatt_char.reset_mock()
    await call("switch", "turn_off", {"entity_id": sw}, blocking=True)
    await hass.async_block_till_done(wait_background_tasks=True)
    now_levels = bytes(plan_minutes(entry.runtime_data.scheduler)[15 * 60 + 40])
    assert bytes.fromhex(sent(client)[0])[2:6] == now_levels
    assert sent(client)[-1] == "FBF977EB77005555"                       # sunrise continues to Nature
    assert [c.data["entity_id"] for c in on_calls] == ["switch.fluval"]
    hass.states.async_set("switch.fluval", "on")

    # Photo mode ending by itself also switches the filter back on (unlike maintenance)
    on_calls.clear()
    await call("switch", "turn_on", {"entity_id": sw}, blocking=True)
    hass.states.async_set("switch.fluval", "off")
    freezer.move_to(datetime(2026, 10, 16, 16, 10, 1, tzinfo=tz)); async_fire_time_changed(hass)
    await let_loop_run()
    await hass.async_block_till_done(wait_background_tasks=True)
    assert hass.states.get(sw).state == "off"
    assert [c.data["entity_id"] for c in on_calls] == ["switch.fluval"]
    assert sent(client)[-1] == "FBF977EB77005555"
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_modes_form(hass, client):
    entry = await setup(hass)
    flow = await hass.config_entries.options.async_init(entry.entry_id)
    flow = await hass.config_entries.options.async_configure(flow["flow_id"], {"next_step_id": "modes"})
    assert flow["step_id"] == "modes"
    # Photo levels start from the photo preset (Colorful = EB 5E 94 EB)
    defaults = {str(k): k.default() for k in flow["data_schema"].schema if hasattr(k, "default") and callable(k.default)}
    assert defaults["photo_red"] == 100 and defaults["photo_green"] == 40
    assert defaults["photo_ramp"] == 20 and defaults["maintenance_ramp"] == 20
    await hass.config_entries.options.async_configure(flow["flow_id"], {
        "filter_entity": "switch.fluval",
        "maintenance_preset": "White", "maintenance_ramp": 0, "maintenance_minutes": 45, "maintenance_filter_off": True, "maintenance_co2_off": False,
        "photo_preset": "__custom__", "photo_red": 100, "photo_green": 100, "photo_blue": 100, "photo_uv": 100,
        "photo_ramp": 45, "photo_minutes": 20, "photo_filter_off": False, "photo_co2_off": False,
    })
    await hass.async_block_till_done()
    options = entry.options
    assert options["filter_entity"] == "switch.fluval"
    assert options["modes"]["maintenance"] == {"preset": "White", "minutes": 45, "filter_off": True, "co2_off": False, "ramp": 0}
    photo = options["modes"]["photo"]
    assert photo["preset"] == "__custom__" and photo["minutes"] == 20 and photo["ramp"] == 45
    from custom_components.weekaqua.const import total_power
    assert total_power(photo["levels"]) <= 100                          # 144 % scaled down to the limit
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_co2_interlock(hass, client, freezer, caplog):
    import logging
    caplog.set_level(logging.INFO, logger="custom_components.weekaqua")
    """CO₂ plug off at the On step -> fallback; on for the lead time -> full; off during the day -> fallback."""
    from datetime import datetime
    from homeassistant.util import dt as dt_util
    from pytest_homeassistant_custom_component.common import async_fire_time_changed

    tz = dt_util.get_default_time_zone()
    every = [0, 1, 2, 3, 4, 5, 6]
    steps = [{"time": "15:00", "target": "Nature", "brightness": 100, "fade": 0, "days": every},
             {"time": "21:00", "target": "__off__", "brightness": 100, "fade": 0, "days": every}]
    freezer.move_to(datetime(2026, 10, 16, 14, 50, 0, tzinfo=tz))
    hass.states.async_set("switch.co2_plug", "off")
    entry = MockConfigEntry(domain=DOMAIN, unique_id=ADDR, title="B3.0-L600pro-71",
        data={CONF_ADDRESS: ADDR, CONF_NAME: "B3.0-L600pro-71"},
        options={"schedule": steps, "co2": {"enabled": True, "entity_id": "switch.co2_plug", "lead": 60, "fallback": 50}})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    ready = "binary_sensor.b3_0_l600pro_71_co2_ready"
    assert hass.states.get(ready).state == "off"
    assert hass.states.get(ready).attributes["reason"].startswith("CO₂ is off")

    # 15:00 On step while CO₂ is off: Nature at 50 % (77 EB 77 * 0.5 = 3C 76 3C), notification
    client.write_gatt_char.reset_mock()
    freezer.move_to(datetime(2026, 10, 16, 15, 0, 0, tzinfo=tz)); async_fire_time_changed(hass)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert sent(client)[-1] == "FBF93C763C005555"
    cur = hass.states.get("sensor.b3_0_l600pro_71_current_step")
    assert cur.state == "15:00 · On · Nature 50% (CO₂ not ready, normally 100%) · every day"
    assert "to preset 'Nature' at 50% (CO₂ not ready: CO₂ is off (since 14:50), fallback 50%; normally 100%)" in caplog.text

    # CO₂ switched on at 15:10: not ready yet (60 min lead), light stays at 50 %
    freezer.move_to(datetime(2026, 10, 16, 15, 10, 0, tzinfo=tz))
    client.write_gatt_char.reset_mock()
    hass.states.async_set("switch.co2_plug", "on")
    await let_loop_run()
    await hass.async_block_till_done(wait_background_tasks=True)
    assert sent(client) == []
    assert hass.states.get(ready).attributes["ready_at"].startswith("2026-10-16T16:10")

    # 16:10: ready -> back to full over 5 minutes
    freezer.move_to(datetime(2026, 10, 16, 16, 10, 1, tzinfo=tz)); async_fire_time_changed(hass)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert hass.states.get(ready).state == "on"
    assert sent(client)[-1] == "FBF977EB77005555" and len(sent(client)) > 1

    # 18:00 CO₂ plug goes unavailable: light lowers to 50 % again
    client.write_gatt_char.reset_mock()
    freezer.move_to(datetime(2026, 10, 16, 18, 0, 0, tzinfo=tz))
    hass.states.async_set("switch.co2_plug", "unavailable")
    await let_loop_run()
    await hass.async_block_till_done(wait_background_tasks=True)
    assert sent(client)[-1] == "FBF93C763C005555"
    assert hass.states.get(ready).attributes["reason"] == "the CO₂ plug is unavailable"

    # Off steps are never affected
    client.write_gatt_char.reset_mock()
    freezer.move_to(datetime(2026, 10, 16, 21, 0, 0, tzinfo=tz)); async_fire_time_changed(hass)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert sent(client)[-1] == "FBF9000000005555"
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_co2_on_at_restart_counts_as_ready(hass, client, freezer):
    """After an HA restart every entity looks freshly changed; a plug already on must not dim the light for an hour."""
    from datetime import datetime
    from homeassistant.const import EVENT_HOMEASSISTANT_STARTED
    from homeassistant.core import CoreState
    from homeassistant.util import dt as dt_util

    tz = dt_util.get_default_time_zone()
    every = [0, 1, 2, 3, 4, 5, 6]
    steps = [{"time": "15:00", "target": "Nature", "brightness": 100, "fade": 0, "days": every},
             {"time": "21:00", "target": "__off__", "brightness": 100, "fade": 0, "days": every}]
    freezer.move_to(datetime(2026, 10, 16, 17, 0, 0, tzinfo=tz))
    hass.set_state(CoreState.not_running)
    hass.states.async_set("switch.co2_plug", "on")
    entry = MockConfigEntry(domain=DOMAIN, unique_id=ADDR, title="B3.0-L600pro-71",
        data={CONF_ADDRESS: ADDR, CONF_NAME: "B3.0-L600pro-71"},
        options={"schedule": steps, "co2": {"enabled": True, "entity_id": "switch.co2_plug", "lead": 60, "fallback": 50}})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    hass.set_state(CoreState.running)
    hass.bus.async_fire(EVENT_HOMEASSISTANT_STARTED)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert hass.states.get("binary_sensor.b3_0_l600pro_71_co2_ready").state == "on"
    assert sent(client)[-1] == "FBF977EB77005555"                   # full Nature, not 50 %
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_acclimation_step_back_and_plan(hass, client, freezer):
    from datetime import datetime
    from homeassistant.util import dt as dt_util

    tz = dt_util.get_default_time_zone()
    every = [0, 1, 2, 3, 4, 5, 6]
    steps = [{"time": "15:00", "target": "Nature", "brightness": 100, "fade": 0, "days": every},
             {"time": "21:00", "target": "__off__", "brightness": 100, "fade": 0, "days": every}]
    freezer.move_to(datetime(2026, 10, 1, 10, 0, 0, tzinfo=tz))
    entry = MockConfigEntry(domain=DOMAIN, unique_id=ADDR, title="B3.0-L600pro-71",
        data={CONF_ADDRESS: ADDR, CONF_NAME: "B3.0-L600pro-71"},
        options={"schedule": steps, "acclimation": {"start_brightness": 60, "brightness_step": 10, "interval_days": 7, "shorten": 120, "shorten_step": 30}})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    acc = entry.runtime_data.acclimation
    await acc.async_start()
    freezer.move_to(datetime(2026, 10, 16, 10, 0, 0, tzinfo=tz))          # day 15: stage 3 (80 %)
    await acc.async_check()
    assert acc.summary() == "80% · 1 h shorter"

    flow = await hass.config_entries.options.async_init(entry.entry_id)
    flow = await hass.config_entries.options.async_configure(flow["flow_id"], {"next_step_id": "acclimation"})
    lines = flow["description_placeholders"]["plan_lines"]
    print(lines)
    assert "15 Oct: 80% · 1 h shorter ← now" in lines and "29 Oct: normal schedule" in lines
    values = {k: acc.settings[k] for k in ("start_brightness", "brightness_step", "interval_days", "shorten", "shorten_step")}
    await hass.config_entries.options.async_configure(flow["flow_id"], {**values, "action": "back"})
    await hass.async_block_till_done(wait_background_tasks=True)
    acc = entry.runtime_data.acclimation          # reloaded
    assert acc.summary() == "70% · 1 h 30 min shorter"
    assert acc.next_change().isoformat() == "2026-10-23"                 # a full week at 70 % from today
    assert acc.ends().isoformat() == "2026-11-06"
    assert await hass.config_entries.async_unload(entry.entry_id)


def _co2_entry(hass, extra=None, schedule=None):
    every = [0, 1, 2, 3, 4, 5, 6]
    steps = schedule or [
        {"time": "15:00", "target": "Nature", "brightness": 100, "fade": 60, "days": every},
        {"time": "21:00", "target": "__off__", "brightness": 100, "fade": 60, "days": every},
    ]
    co2 = {"enabled": True, "entity_id": "switch.co2_plug", "lead": 60, "fallback": 50,
           "control": True, "on_before": 60, "off_before": 60, "max_hours": 10, **(extra or {})}
    entry = MockConfigEntry(domain=DOMAIN, unique_id=ADDR, title="B3.0-L600pro-71",
                            data={CONF_ADDRESS: ADDR, CONF_NAME: "B3.0-L600pro-71"},
                            options={"schedule": steps, "co2": co2})
    entry.add_to_hass(hass)
    return entry


async def test_co2_control_day(hass, client, freezer):
    from datetime import datetime
    from homeassistant.util import dt as dt_util
    from pytest_homeassistant_custom_component.common import async_fire_time_changed, async_mock_service

    tz = dt_util.get_default_time_zone()
    on_calls = async_mock_service(hass, "homeassistant", "turn_on")
    off_calls = async_mock_service(hass, "homeassistant", "turn_off")
    freezer.move_to(datetime(2026, 10, 16, 12, 0, 0, tzinfo=tz))
    hass.states.async_set("switch.co2_plug", "off")
    entry = _co2_entry(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    sensor = "sensor.b3_0_l600pro_71_co2_schedule"
    # CO₂ 60 min before the 15:00 On step, off 60 min before the light is fully off at 21:00
    assert hass.states.get(sensor).state == "14:00–20:00 (6 h)"
    # CO₂ switches are part of the timeline, and the next thing to happen is CO₂ on at 14:00
    assert hass.states.get("sensor.b3_0_l600pro_71_all_steps").state == "14:00 · CO₂ on | 15:00 · On · Nature | 20:00 · CO₂ off | 21:00 · Off"
    nxt = hass.states.get("sensor.b3_0_l600pro_71_next_step")
    assert nxt.attributes["step"] == "14:00 · CO₂ on (60 min before the first On step)"
    assert nxt.attributes["kind"] == "co2_on" and nxt.attributes["icon"] == "mdi:molecule-co2"
    assert dt_util.as_local(dt_util.parse_datetime(nxt.state)).strftime("%H:%M") == "14:00"

    async def at(h, m):
        freezer.move_to(datetime(2026, 10, 16, h, m, 0, tzinfo=tz))
        async_fire_time_changed(hass)
        await let_loop_run()
        await hass.async_block_till_done(wait_background_tasks=True)

    await at(13, 59); assert len(on_calls) == 0
    await at(14, 0);  assert len(on_calls) == 1 and on_calls[0].data["entity_id"] == "switch.co2_plug"
    hass.states.async_set("switch.co2_plug", "on"); await let_loop_run()
    await hass.async_block_till_done()
    # After CO₂ on, the next thing is the 15:00 sunrise
    assert hass.states.get("sensor.b3_0_l600pro_71_next_step").attributes["step"].startswith("15:00 · On · Nature")
    # Interlock: CO₂ on since 14:00 -> ready at 15:00, so the 15:00 sunrise goes to full Nature
    await at(15, 0)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert hass.states.get("binary_sensor.b3_0_l600pro_71_co2_ready").state == "on"
    assert sent(client)[-1] == "FBF977EB77005555"
    # The sunset starts at 20:00, the same minute CO₂ goes off: both are shown
    nxt = hass.states.get("sensor.b3_0_l600pro_71_next_step").attributes
    assert nxt["step"] == "21:00 · Off · fade 60 min from 20:00 · every day" and nxt["also"] == "20:00 · CO₂ off"
    await at(19, 59); assert len(off_calls) == 0
    await at(20, 0);  assert len(off_calls) == 1
    hass.states.async_set("switch.co2_plug", "off"); await let_loop_run()

    # Someone turns CO₂ on at night: switched off within a minute, with a warning
    hass.states.async_set("switch.co2_plug", "on"); await let_loop_run()
    await at(23, 0)
    assert len(off_calls) == 2
    assert await hass.config_entries.async_unload(entry.entry_id)


SIESTA = [
    {"time": "14:00", "target": "Nature", "brightness": 100, "fade": 60, "days": [0, 1, 2, 3, 4, 5, 6]},
    {"time": "17:30", "target": "__off__", "brightness": 100, "fade": 15, "days": [0, 1, 2, 3, 4, 5, 6]},
    {"time": "18:30", "target": "Nature", "brightness": 100, "fade": 15, "days": [0, 1, 2, 3, 4, 5, 6]},
    {"time": "22:00", "target": "__off__", "brightness": 100, "fade": 60, "days": [0, 1, 2, 3, 4, 5, 6]},
]


async def test_siesta_and_acclimation(hass, client, freezer):
    """Acclimation shortens the light day at its end only, not the siesta."""
    from datetime import datetime
    from homeassistant.util import dt as dt_util

    tz = dt_util.get_default_time_zone()
    freezer.move_to(datetime(2026, 10, 16, 10, 0, 0, tzinfo=tz))
    entry = MockConfigEntry(domain=DOMAIN, unique_id=ADDR, title="B3.0-L600pro-71",
        data={CONF_ADDRESS: ADDR, CONF_NAME: "B3.0-L600pro-71"},
        options={"schedule": SIESTA, "acclimation": {"start_brightness": 70, "brightness_step": 10, "interval_days": 7,
                                                      "shorten": 90, "shorten_step": 30, "uv_holdback": False}})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    sched = entry.runtime_data.scheduler
    await entry.runtime_data.acclimation.async_start()
    siesta_off, evening_off = sched.steps[1], sched.steps[3]
    assert sched.is_siesta_off(siesta_off) and not sched.is_siesta_off(evening_off)
    assert sched.effective_time(siesta_off).strftime("%H:%M") == "17:30"      # siesta unchanged
    assert sched.effective_time(evening_off).strftime("%H:%M") == "20:30"     # 90 min earlier
    await hass.async_block_till_done()
    attrs = hass.states.get("sensor.b3_0_l600pro_71_acclimation").attributes
    assert attrs["stage_index"] == 0
    assert attrs["stages"] == [
        {"from": "2026-10-16", "brightness": 70, "shorter_minutes": 90},
        {"from": "2026-10-23", "brightness": 80, "shorter_minutes": 60},
        {"from": "2026-10-30", "brightness": 90, "shorter_minutes": 30},
        {"from": "2026-11-06", "brightness": 100, "shorter_minutes": 0},
    ]
    # A siesta on other days only doesn't count for a day without one
    other = {**SIESTA[2], "days": [5, 6]}
    sched.steps = [SIESTA[0], {**SIESTA[1], "days": [0, 1, 2, 3, 4]}, other, SIESTA[3]]
    assert not sched.is_siesta_off(sched.steps[1])
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_co2_control_siesta(hass, client, freezer):
    from datetime import datetime
    from homeassistant.util import dt as dt_util
    from pytest_homeassistant_custom_component.common import async_fire_time_changed, async_mock_service

    tz = dt_util.get_default_time_zone()
    on_calls = async_mock_service(hass, "homeassistant", "turn_on")
    off_calls = async_mock_service(hass, "homeassistant", "turn_off")
    freezer.move_to(datetime(2026, 10, 16, 12, 0, 0, tzinfo=tz))
    hass.states.async_set("switch.co2_plug", "off")
    entry = _co2_entry(hass, schedule=SIESTA)                                  # default: CO₂ off in a siesta
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    ctl = entry.runtime_data.co2_control
    # On 60 min before 14:00, off 60 min before 22:00; paused from the siesta's fade (17:15)
    # until 30 min before the light comes back (18:30)
    assert hass.states.get("sensor.b3_0_l600pro_71_co2_schedule").state == "13:00–21:00, off 17:15–18:00 for the siesta (7.2 h)"
    assert hass.states.get("sensor.b3_0_l600pro_71_co2_schedule").attributes["siesta_pauses"] == ["17:15–18:00"]
    timeline = hass.states.get("sensor.b3_0_l600pro_71_all_steps").state
    assert "17:15 · CO₂ off" in timeline and "18:00 · CO₂ on" in timeline
    # The same timeline for cards, with each entry's kind
    kinds = [(e["time"], e["kind"]) for e in hass.states.get("sensor.b3_0_l600pro_71_all_steps").attributes["timeline"]]
    assert kinds == [("13:00", "co2_on"), ("14:00", "on"), ("17:15", "co2_off"), ("17:30", "siesta"),
                     ("18:00", "co2_on"), ("18:30", "on"), ("21:00", "co2_off"), ("22:00", "off")]

    async def at(h, m):
        freezer.move_to(datetime(2026, 10, 16, h, m, 0, tzinfo=tz))
        async_fire_time_changed(hass)
        await let_loop_run()
        await hass.async_block_till_done(wait_background_tasks=True)

    await at(13, 0); assert len(on_calls) == 1
    hass.states.async_set("switch.co2_plug", "on"); await let_loop_run()
    await at(17, 0)
    nxt = hass.states.get("sensor.b3_0_l600pro_71_next_step").attributes
    assert nxt["step"].startswith("17:30 · Off") and nxt["also"] == "17:15 · CO₂ off"
    await at(17, 15); assert len(off_calls) == 1                               # siesta: CO₂ off, no warning
    hass.states.async_set("switch.co2_plug", "off"); await let_loop_run()
    assert not ctl.in_window()
    await at(17, 50)
    nxt = hass.states.get("sensor.b3_0_l600pro_71_next_step").attributes
    assert nxt["step"] == "18:00 · CO₂ on (30 min before the light comes back after the siesta)"
    await at(17, 59); assert len(on_calls) == 1
    await at(18, 0); assert len(on_calls) == 2                                 # back on 30 min before 18:30
    hass.states.async_set("switch.co2_plug", "on"); await let_loop_run()
    await hass.async_block_till_done()
    # The interlock needs only those 30 min, not its 60 min lead: full light at 18:30
    ready = hass.states.get("binary_sensor.b3_0_l600pro_71_co2_ready")
    assert ready.state == "off" and ready.attributes["ready_at"].startswith("2026-10-16T18:30")
    await at(18, 30)
    assert hass.states.get("binary_sensor.b3_0_l600pro_71_co2_ready").state == "on"
    await at(21, 0); assert len(off_calls) == 2                                # evening: CO₂ off
    assert await hass.config_entries.async_unload(entry.entry_id)

    # "Keep CO₂ on during a siesta": one window as before
    await hass.config_entries.async_remove(entry.entry_id)
    entry2 = _co2_entry(hass, {"siesta": "keep"}, schedule=SIESTA)
    assert await hass.config_entries.async_setup(entry2.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get("sensor.b3_0_l600pro_71_co2_schedule").state == "13:00–21:00 (8 h)"
    assert entry2.runtime_data.co2_control.pauses() == []
    assert await hass.config_entries.async_unload(entry2.entry_id)


async def test_co2_control_limits(hass, client, freezer):
    from datetime import datetime
    from homeassistant.const import EVENT_HOMEASSISTANT_STARTED
    from homeassistant.core import CoreState
    from homeassistant.util import dt as dt_util
    from pytest_homeassistant_custom_component.common import async_fire_time_changed, async_mock_service

    tz = dt_util.get_default_time_zone()
    on_calls = async_mock_service(hass, "homeassistant", "turn_on")
    off_calls = async_mock_service(hass, "homeassistant", "turn_off")

    # HA starts at 16:00 with CO₂ off (it was down at 14:00): catch up, CO₂ on
    freezer.move_to(datetime(2026, 10, 16, 16, 0, 0, tzinfo=tz))
    hass.set_state(CoreState.not_running)
    hass.states.async_set("switch.co2_plug", "off")
    entry = _co2_entry(hass, {"max_hours": 4})
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    hass.set_state(CoreState.running)
    hass.bus.async_fire(EVENT_HOMEASSISTANT_STARTED)
    await hass.async_block_till_done(wait_background_tasks=True)
    # The 4 h maximum shortens the window: 16:00-20:00
    assert hass.states.get("sensor.b3_0_l600pro_71_co2_schedule").state == "16:00–20:00 (shortened to the 4 h maximum) (4 h)"
    assert len(on_calls) == 1
    hass.states.async_set("switch.co2_plug", "on"); await let_loop_run()

    # Schedule switched off: CO₂ off too
    await hass.services.async_call("switch", "turn_off", {"entity_id": "switch.b3_0_l600pro_71_schedule"}, blocking=True)
    assert len(off_calls) == 1
    assert hass.states.get("sensor.b3_0_l600pro_71_co2_schedule").state == "Off today (the schedule is switched off)"
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_co2_control_form_safety(hass, client):
    entry = await setup(hass)
    flow = await hass.config_entries.options.async_init(entry.entry_id)
    flow = await hass.config_entries.options.async_configure(flow["flow_id"], {"next_step_id": "co2"})
    base = {"enabled": True, "entity_id": "switch.co2_plug", "lead": 60, "fallback": 50,
            "control": True, "on_before": 60, "off_before": 60, "max_hours": 9}
    res = await hass.config_entries.options.async_configure(flow["flow_id"], {**base, "backstop": False})
    assert res["errors"] == {"backstop": "co2_backstop_required"}
    res = await hass.config_entries.options.async_configure(res["flow_id"], {**base, "entity_id": "binary_sensor.co2", "backstop": True})
    assert res["errors"] == {"entity_id": "co2_not_switchable"}
    res = await hass.config_entries.options.async_configure(res["flow_id"], {**base, "backstop": True})
    assert res["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert entry.options["co2"]["control"] is True and entry.options["co2"]["max_hours"] == 9
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_step_channels_sensor(hass, client, freezer):
    from datetime import datetime
    from homeassistant.util import dt as dt_util
    from pytest_homeassistant_custom_component.common import async_fire_time_changed

    tz = dt_util.get_default_time_zone()
    every = [0, 1, 2, 3, 4, 5, 6]
    steps = [{"time": "14:00", "target": "Nature", "brightness": 100, "fade": 0, "days": every},
             {"time": "21:00", "target": "__off__", "brightness": 100, "fade": 0, "days": every}]
    freezer.move_to(datetime(2026, 10, 16, 23, 0, 0, tzinfo=tz))           # night
    hass.states.async_set("switch.co2_plug", "off")
    entry = MockConfigEntry(domain=DOMAIN, unique_id=ADDR, title="B3.0-L600pro-71",
        data={CONF_ADDRESS: ADDR, CONF_NAME: "B3.0-L600pro-71"},
        options={"schedule": steps,
                 "acclimation": {"start_brightness": 60, "brightness_step": 10, "interval_days": 7, "shorten": 60, "shorten_step": 30},
                 "co2": {"enabled": True, "entity_id": "switch.co2_plug", "lead": 60, "fallback": 50}})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    await entry.runtime_data.acclimation.async_start()
    await hass.async_block_till_done()
    ch = "sensor.b3_0_l600pro_71_step_channels"

    # Night: tomorrow's 14:00 step at 60 % (Nature 77 EB 77 00 -> 47 8D 47 00), CO₂ fallback not counted
    st = hass.states.get(ch)
    print(st.state, st.attributes)
    assert st.state == "R 30% G 60% B 30% UV 0%"
    assert st.attributes["applies"] == "next On step" and st.attributes["step"] == "14:00 · Nature"
    assert st.attributes["brightness"] == "60% (acclimation 60% of 100%)"
    assert st.attributes["levels"] == {"R": 71, "G": 141, "B": 71, "UV": 0}
    assert "co2_note" in st.attributes

    # 14:00 with CO₂ still off: the current step at 60 % x 50 % fallback = 30 %
    freezer.move_to(datetime(2026, 10, 17, 14, 0, 0, tzinfo=tz)); async_fire_time_changed(hass)
    await hass.async_block_till_done(wait_background_tasks=True)
    st = hass.states.get(ch)
    assert st.attributes["applies"] == "current step"
    assert st.attributes["brightness"] == "30% (acclimation 60%, CO₂ fallback 50% of 100%)"
    assert st.attributes["levels"] == {"R": 36, "G": 70, "B": 36, "UV": 0}
    assert sent(client)[-1] == "FBF9244624005555"                          # what the light got
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_resend_and_attempt_diagnostics(hass, client):
    from bleak.exc import BleakError
    from custom_components.weekaqua.device import describe_command
    from custom_components.weekaqua.const import clock_cmd, fan_cmd, levels_cmd, CMD_SIMPLE_SCHEDULE

    # Commands in words
    assert describe_command(levels_cmd((120, 235, 120, 70))) == "R 51% G 100% B 51% UV 30%"
    assert describe_command(fan_cmd(40)) == "fan 40%"
    assert describe_command(clock_cmd(14, 30, 5)) == "clock 14:30:05"
    assert describe_command(CMD_SIMPLE_SCHEDULE) == "light's own simple schedule"

    entry = await setup(hass)
    call = hass.services.async_call
    last = "sensor.b3_0_l600pro_71_last_command"
    await call("select", "select_option", {"entity_id": "select.b3_0_l600pro_71_preset", "option": "Nature"}, blocking=True)
    await call("number", "set_value", {"entity_id": "number.b3_0_l600pro_71_5_fan", "value": 40}, blocking=True)
    a = hass.states.get(last).attributes
    assert a["last_attempt_command"] == "fan 40%" and a["last_attempt_result"] == "delivered"
    assert a["delivered_since_start"] == 2 and a["failed_since_start"] == 0 and a["retries_since_start"] == 0

    # Re-send: fan, then channels, exactly what HA believes; nothing else changes
    client.write_gatt_char.reset_mock()
    await call("button", "press", {"entity_id": "button.b3_0_l600pro_71_re_send_current_state"}, blocking=True)
    assert sent(client) == ["FC5E555555555555", "FBF977EB77005555"]
    assert hass.states.get(last).attributes["last_attempt_command"] == "fan 40% + R 51% G 100% B 51% UV 0%"
    assert hass.states.get("select.b3_0_l600pro_71_preset").state == "Nature"

    # A write that fails once and succeeds on the retry: delivered, 1 retry
    fails = {"n": 1}
    async def flaky(*args, **kwargs):
        if fails["n"]:
            fails["n"] -= 1
            raise BleakError("busy")
    client.write_gatt_char.side_effect = flaky
    await call("button", "press", {"entity_id": "button.b3_0_l600pro_71_re_send_current_state"}, blocking=True)
    a = hass.states.get(last).attributes
    assert a["last_attempt_result"] == "delivered" and a["retries_since_start"] == 1

    # A command that doesn't get through at all
    client.write_gatt_char.side_effect = BleakError("out of range")
    with pytest.raises(Exception):
        await call("select", "select_option", {"entity_id": "select.b3_0_l600pro_71_preset", "option": "White"}, blocking=True)
    a = hass.states.get(last).attributes
    assert a["last_attempt_command"] == "R 54% G 100% B 45% UV 0%"
    assert a["last_attempt_result"].startswith("failed:") and "out of range" in a["last_attempt_result"]
    assert a["failed_since_start"] == 1 and a["delivered_since_start"] == 4
    client.write_gatt_char.side_effect = None
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_acclimation_uv_holdback(hass, client, freezer):
    from datetime import datetime
    from homeassistant.util import dt as dt_util

    tz = dt_util.get_default_time_zone()
    every = [0, 1, 2, 3, 4, 5, 6]
    steps = [{"time": "14:00", "target": "Colorful", "brightness": 100, "fade": 0, "days": every},
             {"time": "21:00", "target": "__off__", "brightness": 100, "fade": 0, "days": every}]
    freezer.move_to(datetime(2026, 10, 1, 15, 0, 0, tzinfo=tz))
    entry = MockConfigEntry(domain=DOMAIN, unique_id=ADDR, title="B3.0-L600pro-71",
        data={CONF_ADDRESS: ADDR, CONF_NAME: "B3.0-L600pro-71"},
        options={"schedule": steps, "acclimation": {"start_brightness": 60, "brightness_step": 20, "interval_days": 7,
                                                    "shorten": 0, "shorten_step": 0, "uv_holdback": True}})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    acc, sched = entry.runtime_data.acclimation, entry.runtime_data.scheduler
    await acc.async_start()
    await hass.async_block_till_done()

    # Colorful = EB 5E 94 EB. At 60 %: R/G/B x 0.6, UV x 0.36 (0.6 squared)
    assert acc.summary() == "60% (UV 36%)"
    assert sched.step_levels(steps[0]) == (141, 56, 89, 85)
    client.write_gatt_char.reset_mock()
    await sched._run(sched.steps[0], 0)
    assert bytes.fromhex(sent(client)[-1])[2:6] == bytes([141, 56, 89, 85])
    st = hass.states.get("sensor.b3_0_l600pro_71_step_channels")
    assert st.attributes["brightness"] == "60% (acclimation 60%, UV held back to 36% of 100%)"
    assert hass.states.get("sensor.b3_0_l600pro_71_current_step").state == "14:00 · On · Colorful 60% (acclimation, UV 36%, normally 100%) · every day"

    # The plan shows UV per stage, and the last stage is the normal schedule (UV 100 % too)
    lines = acc.plan()
    assert lines[0].startswith("01 Oct: 60% (UV 36%)") and lines[1].startswith("08 Oct: 80% (UV 64%)")
    assert lines[-1] == "15 Oct: normal schedule"
    freezer.move_to(datetime(2026, 10, 15, 15, 0, 0, tzinfo=tz))
    await acc.async_check()
    assert acc.summary() == "Finished"
    assert sched.step_levels(steps[0]) == (0xEB, 0x5E, 0x94, 0xEB)
    assert await hass.config_entries.async_unload(entry.entry_id)


def test_no_lambdas_as_timer_callbacks():
    """A plain lambda passed to HA's event/timer helpers runs in a thread: twice a real bug here."""
    import pathlib, re
    root = pathlib.Path(__file__).parent.parent / "custom_components" / "weekaqua"
    bad = []
    for path in root.glob("*.py"):
        text = path.read_text()
        for m in re.finditer(r"(async_track_\w+|async_at_started|async_call_later)\([^\n]*lambda", text):
            bad.append(f"{path.name}: {m.group(0)}")
    assert not bad, bad


async def test_light_plan_and_light_today(hass, client, freezer):
    from datetime import datetime
    from homeassistant.util import dt as dt_util
    from pytest_homeassistant_custom_component.common import async_fire_time_changed

    tz = dt_util.get_default_time_zone()
    every = [0, 1, 2, 3, 4, 5, 6]
    steps = [{"time": "14:00", "target": "Nature", "brightness": 100, "fade": 0, "days": every},
             {"time": "21:00", "target": "__off__", "brightness": 100, "fade": 60, "days": every, "curve": "linear"}]
    freezer.move_to(datetime(2026, 10, 16, 10, 0, 0, tzinfo=tz))
    entry = MockConfigEntry(domain=DOMAIN, unique_id=ADDR, title="B3.0-L600pro-71",
        data={CONF_ADDRESS: ADDR, CONF_NAME: "B3.0-L600pro-71"}, options={"schedule": steps})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    # Plan: Nature (87.6 % power) 14:00-20:00, then a linear 1 h sunset to off at 21:00
    plan = hass.states.get("sensor.b3_0_l600pro_71_light_plan")
    print(plan.state, {k: v for k, v in plan.attributes.items() if k != "curve"})
    assert abs(float(plan.state) - (6 * 0.876 + 0.876 / 2)) < 0.03
    assert plan.attributes["light_from"] == "14:00" and plan.attributes["light_until"] == "21:00"
    assert plan.attributes["light_hours"] == 7.0 and plan.attributes["peak_power"] == 87.6
    curve = {p["t"]: p for p in plan.attributes["curve"]}
    assert curve["13:55"]["power"] == 0 and curve["15:00"]["power"] == 87.6
    assert curve["15:00"]["g"] == 100.0 and curve["15:00"]["r"] == 50.6
    assert 40 < curve["20:30"]["power"] < 47                       # halfway through the sunset
    assert len(plan.attributes["curve"]) == 289

    # Light today: 2 h of Nature = 1.75 full-power hours
    freezer.move_to(datetime(2026, 10, 16, 14, 0, 0, tzinfo=tz)); async_fire_time_changed(hass)
    await hass.async_block_till_done(wait_background_tasks=True)
    freezer.move_to(datetime(2026, 10, 16, 16, 0, 0, tzinfo=tz)); async_fire_time_changed(hass)
    await hass.async_block_till_done()
    today = hass.states.get("sensor.b3_0_l600pro_71_light_today")
    assert abs(float(today.state) - 2 * 0.876) < 0.01
    assert abs(today.attributes["planned_until_now"] - 2 * 0.876) < 0.02   # on plan

    # Survives a reload (e.g. saving a preset)
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    freezer.move_to(datetime(2026, 10, 16, 17, 0, 0, tzinfo=tz)); async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert abs(float(hass.states.get("sensor.b3_0_l600pro_71_light_today").state) - 3 * 0.876) < 0.01

    # New day: starts from 0 again
    await hass.services.async_call("light", "turn_off", {"entity_id": "light.b3_0_l600pro_71"}, blocking=True)
    freezer.move_to(datetime(2026, 10, 17, 9, 0, 0, tzinfo=tz)); async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert float(hass.states.get("sensor.b3_0_l600pro_71_light_today").state) == 0
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_light_plan_with_acclimation(hass, client, freezer):
    from datetime import datetime
    from homeassistant.util import dt as dt_util

    tz = dt_util.get_default_time_zone()
    every = [0, 1, 2, 3, 4, 5, 6]
    steps = [{"time": "14:00", "target": "Nature", "brightness": 100, "fade": 0, "days": every},
             {"time": "21:00", "target": "__off__", "brightness": 100, "fade": 0, "days": every}]
    freezer.move_to(datetime(2026, 10, 16, 10, 0, 0, tzinfo=tz))
    entry = MockConfigEntry(domain=DOMAIN, unique_id=ADDR, title="B3.0-L600pro-71",
        data={CONF_ADDRESS: ADDR, CONF_NAME: "B3.0-L600pro-71"},
        options={"schedule": steps, "acclimation": {"start_brightness": 60, "brightness_step": 10, "interval_days": 7, "shorten": 60, "shorten_step": 30}})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    plan = "sensor.b3_0_l600pro_71_light_plan"
    normal = float(hass.states.get(plan).state)
    await entry.runtime_data.acclimation.async_start()
    await hass.async_block_till_done()
    st = hass.states.get(plan)
    # 6 h (off 1 h earlier) at 60 %: about 6/7 x 0.6 of the normal amount
    assert st.attributes["light_until"] == "20:00"
    assert abs(float(st.state) - normal * 6 / 7 * 0.6) < 0.05
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_sun_based_steps(hass, client, freezer):
    from datetime import date, datetime, timedelta
    from homeassistant.helpers.sun import get_astral_event_date
    from homeassistant.util import dt as dt_util
    from pytest_homeassistant_custom_component.common import async_fire_time_changed

    tz = dt_util.get_default_time_zone()
    every = [0, 1, 2, 3, 4, 5, 6]

    def expected(event, day, offset):
        t = dt_util.as_local(get_astral_event_date(hass, event, day)) + timedelta(minutes=offset)
        return f"{t.hour:02d}:{t.minute:02d}"

    steps = [{"time": "14:00", "target": "Nature", "brightness": 100, "fade": 0, "days": every},
             {"anchor": "sunset", "offset": -30, "target": "__off__", "brightness": 100, "fade": 0, "days": every}]
    freezer.move_to(datetime(2026, 10, 16, 10, 0, 0, tzinfo=tz))
    entry = MockConfigEntry(domain=DOMAIN, unique_id=ADDR, title="B3.0-L600pro-71",
        data={CONF_ADDRESS: ADDR, CONF_NAME: "B3.0-L600pro-71"}, options={"schedule": steps})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    sched = entry.runtime_data.scheduler

    off_today = expected("sunset", date(2026, 10, 16), -30)
    assert sched.steps[1]["time"] == off_today
    nxt = hass.states.get("sensor.b3_0_l600pro_71_next_step").attributes["step"]
    assert nxt.startswith("14:00 · On")
    steps_txt = hass.states.get("sensor.b3_0_l600pro_71_all_steps").attributes["step_2"]
    print(off_today, steps_txt)
    assert steps_txt == f"{off_today} (sunset −30 min) · Off · every day"

    # It fires at today's computed time
    await hass.services.async_call("select", "select_option", {"entity_id": "select.b3_0_l600pro_71_preset", "option": "Nature"}, blocking=True)
    client.write_gatt_char.reset_mock()
    hh, mm = (int(x) for x in off_today.split(":"))
    freezer.move_to(datetime(2026, 10, 16, hh, mm, 0, tzinfo=tz)); async_fire_time_changed(hass)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert sent(client)[-1] == "FBF9000000005555"

    # Next day it moves with the sun (in October, sunset gets earlier)
    freezer.move_to(datetime(2026, 10, 17, 0, 0, 1, tzinfo=tz)); async_fire_time_changed(hass)
    await hass.async_block_till_done()
    off_tomorrow = expected("sunset", date(2026, 10, 17), -30)
    assert sched.steps[1]["time"] == off_tomorrow and off_tomorrow < off_today

    # Configure: add a sunrise step; the same anchor+offset replaces it; remove by its key
    async def add(values):
        flow = await hass.config_entries.options.async_init(entry.entry_id)
        flow = await hass.config_entries.options.async_configure(flow["flow_id"], {"next_step_id": "schedule"})
        flow = await hass.config_entries.options.async_configure(flow["flow_id"], {"next_step_id": "add_schedule"})
        res = await hass.config_entries.options.async_configure(flow["flow_id"], values)
        await hass.async_block_till_done()
        return res
    base = {"time": "08:00:00", "target": "White", "brightness": 100, "fade": 30, "curve": "default",
            "smoothness": "default", "days": [str(i) for i in every]}
    await add({**base, "when": "sunrise", "offset": 60})
    await add({**base, "when": "sunrise", "offset": 60, "brightness": 80})
    sun = [s for s in entry.options["schedule"] if s.get("anchor") == "sunrise"]
    assert len(sun) == 1 and sun[0]["offset"] == 60 and sun[0]["brightness"] == 80 and "time" not in sun[0]
    flow = await hass.config_entries.options.async_init(entry.entry_id)
    flow = await hass.config_entries.options.async_configure(flow["flow_id"], {"next_step_id": "schedule"})
    flow = await hass.config_entries.options.async_configure(flow["flow_id"], {"next_step_id": "remove_schedule"})
    keys = [o["value"] for o in next(iter(flow["data_schema"].schema.values())).config["options"]]
    assert "sunrise+60" in keys and "sunset-30" in keys and "14:00" in keys
    await hass.config_entries.options.async_configure(flow["flow_id"], {"remove": ["sunrise+60"]})
    await hass.async_block_till_done()
    assert not any(s.get("anchor") == "sunrise" for s in entry.options["schedule"])
    assert await hass.config_entries.async_unload(entry.entry_id)


def test_translations_match():
    """Every translation has exactly the English keys and the same {placeholders}."""
    import json, pathlib, re
    folder = pathlib.Path(__file__).parent.parent / "custom_components" / "weekaqua" / "translations"
    en = json.loads((folder / "en.json").read_text())
    strings = json.loads((folder.parent / "strings.json").read_text())
    assert strings == en

    def flat(x, p=""):
        if isinstance(x, dict):
            for k, v in x.items():
                yield from flat(v, f"{p}.{k}" if p else k)
        else:
            yield p, x

    en_flat = dict(flat(en))
    for path in folder.glob("*.json"):
        other = dict(flat(json.loads(path.read_text())))
        assert set(other) == set(en_flat), f"{path.name}: keys differ: {set(other) ^ set(en_flat)}"
        for key, text in en_flat.items():
            assert set(re.findall(r"{\w+}", text)) == set(re.findall(r"{\w+}", other[key])), f"{path.name} {key}"


def test_generated_texts_complete():
    """Every generated text exists in every language, with the same {placeholders}."""
    import re
    from custom_components.weekaqua.texts import TEXTS
    for lang, texts in TEXTS.items():
        assert set(texts) == set(TEXTS["en"]), f"{lang}: {set(texts) ^ set(TEXTS['en'])}"
        for key, text in TEXTS["en"].items():
            assert set(re.findall(r"{\w+}", text)) == set(re.findall(r"{\w+}", texts[key])), f"{lang} {key}"
        assert len(texts["days"].split(",")) == 7 and len(texts["months"].split(",")) == 12


async def test_russian(hass, client, freezer):
    from datetime import datetime
    from homeassistant.util import dt as dt_util
    from custom_components.weekaqua.texts import set_language

    hass.config.language = "ru"
    tz = dt_util.get_default_time_zone()
    every = [0, 1, 2, 3, 4, 5, 6]
    steps = [{"time": "14:00", "target": "Nature", "brightness": 100, "fade": 60, "days": every},
             {"time": "21:00", "target": "__off__", "brightness": 100, "fade": 60, "days": every},
             {"anchor": "sunset", "offset": -30, "target": "White", "brightness": 50, "fade": 0, "days": [5, 6]}]
    freezer.move_to(datetime(2026, 10, 16, 16, 0, 0, tzinfo=tz))
    hass.states.async_set("switch.co2_plug", "off")
    entry = MockConfigEntry(domain=DOMAIN, unique_id=ADDR, title="B3.0-L600pro-71",
        data={CONF_ADDRESS: ADDR, CONF_NAME: "B3.0-L600pro-71"},
        options={"schedule": steps,
                 "acclimation": {"start_brightness": 60, "brightness_step": 10, "interval_days": 7, "shorten": 90, "shorten_step": 30, "uv_holdback": True},
                 "co2": {"enabled": True, "entity_id": "switch.co2_plug", "lead": 60, "fallback": 50}})
    entry.add_to_hass(hass)
    try:
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        await entry.runtime_data.acclimation.async_start()
        await hass.async_block_till_done()
        st = lambda e: hass.states.get(f"sensor.b3_0_l600pro_71_{e}")  # noqa: E731
        print(st("all_steps").state); print(st("current_step").state); print(st("acclimation").state)
        # the sunset step (17:44 here) sorts before the 21:00 Off step
        assert "(закат −30 мин) · Вкл · White 15%" in st("all_steps").attributes["step_2"]
        assert st("all_steps").attributes["step_2"].endswith("· Сб–Вс")
        assert st("all_steps").attributes["step_3"] == "19:30 (акклиматизация, обычно 21:00) · Выкл · переход 60 мин с 18:30 · каждый день"
        assert st("current_step").state.startswith("14:00 · Вкл · Nature 30% (акклиматизация, UV 18%, CO₂ не готов, обычно 100%)")
        assert st("acclimation").state == "60% (UV 36%) · короче на 1 ч 30 мин"
        assert st("step_channels").attributes["applies"] == "текущий шаг"
        assert hass.states.get("binary_sensor.b3_0_l600pro_71_co2_ready").attributes["reason"] == "CO₂ выключен (с 16:00)"
        assert st("light_plan").attributes["note"].startswith("часы полной мощности")

        # Configure: the acclimation plan with Russian dates; the schedule form's general setting
        flow = await hass.config_entries.options.async_init(entry.entry_id)
        flow = await hass.config_entries.options.async_configure(flow["flow_id"], {"next_step_id": "acclimation"})
        print(flow["description_placeholders"]["plan_lines"])
        assert flow["description_placeholders"]["plan_lines"].startswith("16 окт: 60% (UV 36%) · короче на 1 ч 30 мин ← сейчас")
        assert "обычное расписание" in flow["description_placeholders"]["plan_lines"]
        assert "обычное расписание с 13 ноя 2026" in flow["description_placeholders"]["status"]
        flow = await hass.config_entries.options.async_init(entry.entry_id)
        flow = await hass.config_entries.options.async_configure(flow["flow_id"], {"next_step_id": "schedule"})
        flow = await hass.config_entries.options.async_configure(flow["flow_id"], {"next_step_id": "add_schedule"})
        assert flow["description_placeholders"]["general"] == "Общая настройка сейчас: кривая естественная, плавность средне."

        # An error message in Russian (slider over the power limit)
        await hass.services.async_call("select", "select_option", {"entity_id": "select.b3_0_l600pro_71_preset", "option": "Colorful"}, blocking=True)
        with pytest.raises(Exception, match="Общая мощность была бы"):
            await hass.services.async_call("number", "set_value", {"entity_id": "number.b3_0_l600pro_71_2_g", "value": 100}, blocking=True)
        assert await hass.config_entries.async_unload(entry.entry_id)
    finally:
        set_language("en")


async def test_back_to_schedule_after_manual_change(hass, client, freezer):
    """Picking a preset during a sunrise stops it; Back to schedule continues it for the remaining time."""
    from datetime import datetime
    from homeassistant.util import dt as dt_util
    from pytest_homeassistant_custom_component.common import async_fire_time_changed

    tz = dt_util.get_default_time_zone()
    every = [0, 1, 2, 3, 4, 5, 6]
    steps = [{"time": "14:00", "target": "Nature", "brightness": 100, "fade": 60, "days": every},
             {"time": "21:00", "target": "__off__", "brightness": 100, "fade": 60, "days": every}]
    freezer.move_to(datetime(2026, 10, 16, 13, 59, 0, tzinfo=tz))
    entry = MockConfigEntry(domain=DOMAIN, unique_id=ADDR, title="B3.0-L600pro-71",
        data={CONF_ADDRESS: ADDR, CONF_NAME: "B3.0-L600pro-71"}, options={"schedule": steps})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    import asyncio
    gate = asyncio.Event()
    quick = asyncio.sleep
    async def slow(delay):          # freeze the fade's long waits so it's "running"
        if delay > 1:
            await gate.wait()
        else:
            await quick(delay)
    with patch("custom_components.weekaqua.device.asyncio.sleep", slow):
        freezer.move_to(datetime(2026, 10, 16, 14, 0, 0, tzinfo=tz)); async_fire_time_changed(hass)
        for _ in range(5):
            await asyncio.sleep(0)
        assert entry.runtime_data.fading
        # 14:20: the user tries another preset -> the sunrise stops, White stays
        freezer.move_to(datetime(2026, 10, 16, 14, 20, 0, tzinfo=tz))
        await hass.services.async_call("select", "select_option", {"entity_id": "select.b3_0_l600pro_71_preset", "option": "White"}, blocking=True)
        for _ in range(5):
            await asyncio.sleep(0)
        assert not entry.runtime_data.fading
        assert sent(client)[-1] == "FBF97EEB69005555"
        # Back to schedule: the sunrise continues towards Nature for the remaining 40 min
        await hass.services.async_call("button", "press", {"entity_id": "button.b3_0_l600pro_71_back_to_schedule"}, blocking=True)
        for _ in range(5):
            await asyncio.sleep(0)
        assert entry.runtime_data.fading
        assert entry.runtime_data.target == (0x77, 0xEB, 0x77, 0)
        gate.set()
    await hass.async_block_till_done(wait_background_tasks=True)
    assert sent(client)[-1] == "FBF977EB77005555"
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_fade_sensor(hass, client, freezer):
    import asyncio
    from datetime import datetime
    from homeassistant.util import dt as dt_util
    from pytest_homeassistant_custom_component.common import async_fire_time_changed

    tz = dt_util.get_default_time_zone()
    every = [0, 1, 2, 3, 4, 5, 6]
    steps = [{"time": "14:00", "target": "Nature", "brightness": 100, "fade": 60, "days": every, "smoothness": "30"},
             {"time": "21:00", "target": "__off__", "brightness": 100, "fade": 60, "days": every}]
    freezer.move_to(datetime(2026, 10, 16, 13, 59, 0, tzinfo=tz))
    entry = MockConfigEntry(domain=DOMAIN, unique_id=ADDR, title="B3.0-L600pro-71",
        data={CONF_ADDRESS: ADDR, CONF_NAME: "B3.0-L600pro-71"}, options={"schedule": steps})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    fade = "sensor.b3_0_l600pro_71_fade"
    assert hass.states.get(fade).state == "No fade"
    gate = asyncio.Event()
    quick = asyncio.sleep
    async def slow(delay):
        if delay > 1:
            await gate.wait()
        else:
            await quick(delay)
    with patch("custom_components.weekaqua.device.asyncio.sleep", slow):
        freezer.move_to(datetime(2026, 10, 16, 14, 0, 0, tzinfo=tz)); async_fire_time_changed(hass)
        for _ in range(5):
            await asyncio.sleep(0)
        freezer.move_to(datetime(2026, 10, 16, 14, 37, 0, tzinfo=tz))
        entry.runtime_data._notify(); await asyncio.sleep(0)
        st = hass.states.get(fade)
        print(st.state, st.attributes)
        assert st.state == "Sunrise to Nature · 23 min left"
        a = st.attributes
        assert a["active"] and a["from"] == "R 0% G 0% B 0% UV 0%" and a["to"] == "R 51% G 100% B 51% UV 0%"
        assert a["duration_minutes"] == 60.0 and a["progress"] == "62%"
        assert a["curve"] == "natural" and a["smoothness"] == "coarse" and a["step_every_seconds"] == 30.0
        assert a["source"] == "schedule step 14:00"
        assert a["ends"].startswith("2026-10-16T15:00")
        # Interrupted by picking a preset
        await hass.services.async_call("select", "select_option", {"entity_id": "select.b3_0_l600pro_71_preset", "option": "White"}, blocking=True)
        for _ in range(5):
            await asyncio.sleep(0)
        st = hass.states.get(fade)
        assert st.state == "No fade" and st.attributes["last_fade"] == "Nature, started by schedule step 14:00, interrupted at 14:37"
        # Back to schedule: a new fade, started by the button
        await hass.services.async_call("button", "press", {"entity_id": "button.b3_0_l600pro_71_back_to_schedule"}, blocking=True)
        for _ in range(5):
            await asyncio.sleep(0)
        st = hass.states.get(fade)
        assert st.state == "Change to Nature · 23 min left" and st.attributes["source"] == "Back to schedule"
        gate.set()
    await hass.async_block_till_done(wait_background_tasks=True)
    st = hass.states.get(fade)
    assert st.state == "No fade" and st.attributes["last_fade"].startswith("Nature, started by Back to schedule, completed")
    # A sunset reads without "to Off"
    with patch("custom_components.weekaqua.device.asyncio.sleep", slow):
        gate.clear()
        await hass.services.async_call("light", "turn_off", {"entity_id": "light.b3_0_l600pro_71", "transition": 600}, blocking=True)
        for _ in range(5):
            await asyncio.sleep(0)
        st = hass.states.get(fade)
        assert st.state == "Sunset · 10 min left" and st.attributes["source"] == "the light (automation or controls)"
        gate.set()
    await hass.async_block_till_done(wait_background_tasks=True)
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_acclimation_move_and_slow_down(hass, client, freezer):
    from datetime import datetime
    from homeassistant.util import dt as dt_util

    tz = dt_util.get_default_time_zone()
    every = [0, 1, 2, 3, 4, 5, 6]
    steps = [{"time": "14:00", "target": "Nature", "brightness": 100, "fade": 0, "days": every},
             {"time": "21:00", "target": "__off__", "brightness": 100, "fade": 0, "days": every}]
    settings = {"start_brightness": 60, "brightness_step": 10, "interval_days": 7, "shorten": 0, "shorten_step": 0, "uv_holdback": False}
    freezer.move_to(datetime(2026, 10, 1, 10, 0, 0, tzinfo=tz))
    entry = MockConfigEntry(domain=DOMAIN, unique_id=ADDR, title="B3.0-L600pro-71",
        data={CONF_ADDRESS: ADDR, CONF_NAME: "B3.0-L600pro-71"}, options={"schedule": steps, "acclimation": settings})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    await entry.runtime_data.acclimation.async_start()
    freezer.move_to(datetime(2026, 10, 5, 10, 0, 0, tzinfo=tz))             # day 5 of stage 1 (60 %)

    async def configure(action, **extra):
        flow = await hass.config_entries.options.async_init(entry.entry_id)
        flow = await hass.config_entries.options.async_configure(flow["flow_id"], {"next_step_id": "acclimation"})
        await hass.config_entries.options.async_configure(flow["flow_id"], {**settings, "shift_days": 0, **extra, "action": action})
        await hass.async_block_till_done(wait_background_tasks=True)
        return entry.runtime_data.acclimation

    acc = entry.runtime_data.acclimation
    assert acc.summary() == "60%" and acc.next_change().isoformat() == "2026-10-08"

    # +5 days: into stage 2 (70 %) now, and the whole plan is 5 days earlier
    acc = await configure("shift", shift_days=5)
    assert acc.summary() == "70%" and acc.next_change().isoformat() == "2026-10-10" and acc.ends().isoformat() == "2026-10-24"
    # −3 days: back into stage 1
    acc = await configure("shift", shift_days=-3)
    assert acc.summary() == "60%" and acc.next_change().isoformat() == "2026-10-06"
    # −30 days: never before day 1
    acc = await configure("shift", shift_days=-30)
    assert acc.days() == 0 and acc.summary() == "60%"

    # Slow down: 7 → 14 days per stage while running keeps the current stage
    freezer.move_to(datetime(2026, 10, 15, 10, 0, 0, tzinfo=tz))            # now stage 2 (70 %), 3 days into it
    await acc.async_check()
    assert acc.summary() == "70%"
    acc = await configure("save", interval_days=14)
    assert acc.summary() == "70%"                                            # same stage
    assert acc.next_change().isoformat() == "2026-10-26"                    # 14-day stage, 3 days already done
    assert acc.ends().isoformat() == "2026-11-23"

    # Past the end: finishes at the normal schedule
    acc = await configure("shift", interval_days=14, shift_days=60)
    assert acc.summary() == "Finished"
    assert entry.runtime_data.scheduler.step_levels(steps[0]) == (0x77, 0xEB, 0x77, 0)
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_acclimation_services(hass, client, freezer):
    from datetime import datetime
    from homeassistant.exceptions import ServiceValidationError
    from homeassistant.helpers import device_registry as dr
    from homeassistant.util import dt as dt_util

    tz = dt_util.get_default_time_zone()
    every = [0, 1, 2, 3, 4, 5, 6]
    steps = [{"time": "14:00", "target": "Nature", "brightness": 100, "fade": 0, "days": every},
             {"time": "21:00", "target": "__off__", "brightness": 100, "fade": 0, "days": every}]
    settings = {"start_brightness": 60, "brightness_step": 10, "interval_days": 7, "shorten": 0, "shorten_step": 0, "uv_holdback": False}
    freezer.move_to(datetime(2026, 10, 1, 15, 0, 0, tzinfo=tz))
    entry = MockConfigEntry(domain=DOMAIN, unique_id=ADDR, title="B3.0-L600pro-71",
        data={CONF_ADDRESS: ADDR, CONF_NAME: "B3.0-L600pro-71"}, options={"schedule": steps, "acclimation": settings})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    device = entry.runtime_data
    acc = device.acclimation
    call = hass.services.async_call

    # Nothing running yet: a clear error, nothing changes
    with pytest.raises(ServiceValidationError) as err:
        await call(DOMAIN, "acclimation_shift", {"days": 7}, blocking=True)
    assert err.value.translation_key == "acclimation_not_running"

    await acc.async_start()
    await hass.async_block_till_done()
    assert acc.summary() == "60%"

    # Move +7 days (only one light, so no target needed): next stage, sent to the light, no reload
    client.write_gatt_char.reset_mock()
    await call(DOMAIN, "acclimation_shift", {"days": 7}, blocking=True)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert acc.summary() == "70%"
    assert entry.runtime_data is device                                        # not reloaded
    assert bytes.fromhex(sent(client)[-1])[2:6] == bytes(device.scheduler.step_levels(steps[0]))
    assert device.scheduler.step_levels(steps[0])[1] == round(0xEB * 0.7)

    # Pause / resume by config entry and by device; the paused days don't count
    await call(DOMAIN, "acclimation_pause", {"config_entry_id": entry.entry_id}, blocking=True)
    assert acc.paused and hass.states.get("switch.b3_0_l600pro_71_acclimation").state == "off"
    freezer.move_to(datetime(2026, 10, 11, 15, 0, 0, tzinfo=tz))
    dev = dr.async_get(hass).async_get_device(connections={(dr.CONNECTION_BLUETOOTH, ADDR)})
    await call(DOMAIN, "acclimation_resume", {"device_id": dev.id}, blocking=True)
    assert not acc.paused and hass.states.get("switch.b3_0_l600pro_71_acclimation").state == "on"
    assert acc.days() == 7 and acc.summary() == "70%"
    assert acc.next_change().isoformat() == "2026-10-18"                       # 7 + 10 paused days

    # Back is allowed, never before day 1, and the schema limits the days
    await call(DOMAIN, "acclimation_shift", {"days": -30}, blocking=True)
    assert acc.days() == 0 and acc.summary() == "60%"
    with pytest.raises((vol.Invalid, ServiceValidationError)):
        await call(DOMAIN, "acclimation_shift", {"days": 61}, blocking=True)
    assert acc.days() == 0

    # Wrong targets
    with pytest.raises(ServiceValidationError) as err:
        await call(DOMAIN, "acclimation_pause", {"config_entry_id": "nope"}, blocking=True)
    assert err.value.translation_key == "not_loaded"
    with pytest.raises(ServiceValidationError) as err:
        await call(DOMAIN, "acclimation_pause", {"device_id": "nope"}, blocking=True)
    assert err.value.translation_key == "unknown_device"
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_connection_restores_last_state(hass, client):
    from homeassistant.core import State
    from pytest_homeassistant_custom_component.common import mock_restore_cache

    conn = "binary_sensor.b3_0_l600pro_71_connection"
    # After a restart: the last known result, until the first command
    mock_restore_cache(hass, [State(conn, "off", {"failed_in_a_row": 3, "failing_since": "2026-10-29T19:00:00+05:00",
                                                  "last_error": "timeout"})])
    entry = await setup(hass)
    st = hass.states.get(conn)
    assert st.state == "off"
    assert st.attributes["failed_in_a_row"] == 3 and st.attributes["last_error"] == "timeout"

    # A command gets through: live values take over
    await hass.services.async_call("light", "turn_on", {"entity_id": "light.b3_0_l600pro_71"}, blocking=True)
    st = hass.states.get(conn)
    assert st.state == "on" and st.attributes["failed_in_a_row"] == 0 and st.attributes["last_error"] is None

    # A reload (e.g. after saving Configure) keeps it, instead of "unknown"
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.runtime_data.last_success is None
    assert hass.states.get(conn).state == "on"
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_last_command_restores_last_value(hass, client):
    from homeassistant.core import State
    from pytest_homeassistant_custom_component.common import mock_restore_cache

    sensor = "sensor.b3_0_l600pro_71_last_command"
    before = "2026-10-29T15:30:00+00:00"
    mock_restore_cache(hass, [State(sensor, before, {"last_attempt": "2026-10-29T20:30:00+05:00",
                                                     "last_attempt_command": "R 0% G 0% B 0% UV 0%",
                                                     "last_attempt_result": "delivered"})])
    entry = await setup(hass)
    st = hass.states.get(sensor)
    assert st.state == before
    assert st.attributes["last_attempt"] == "2026-10-29T20:30:00+05:00"
    assert st.attributes["last_attempt_command"] == "R 0% G 0% B 0% UV 0%"
    assert st.attributes["delivered_since_start"] == 0                      # counters are per start

    # A new command takes over
    await hass.services.async_call("light", "turn_on", {"entity_id": "light.b3_0_l600pro_71"}, blocking=True)
    st = hass.states.get(sensor)
    assert st.state != before and st.attributes["last_attempt"] != "2026-10-29T20:30:00+05:00"
    assert st.attributes["delivered_since_start"] == 1
    latest = st.state

    # A reload keeps it, instead of "unknown"
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    st = hass.states.get(sensor)
    assert st.state == latest and st.attributes["delivered_since_start"] == 0
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_connection_unknown_without_history(hass, client):
    entry = await setup(hass)
    assert hass.states.get("binary_sensor.b3_0_l600pro_71_connection").state == "unknown"
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_card_is_served_and_registered(hass):
    """The dashboard card is served from the integration and loaded in the frontend."""
    import sys, types
    from custom_components.weekaqua import CARD_FILE, CARD_URL, _async_register_card

    assert CARD_FILE.is_file()
    hass.http = MagicMock(async_register_static_paths=AsyncMock())
    hass.config.components.add("frontend")
    added = []
    frontend = types.ModuleType("homeassistant.components.frontend")
    frontend.add_extra_js_url = lambda _hass, url: added.append(url)
    with patch.dict(sys.modules, {"homeassistant.components.frontend": frontend}):
        await _async_register_card(hass)
    (paths,), _ = hass.http.async_register_static_paths.call_args
    assert paths[0].url_path == CARD_URL and paths[0].path == str(CARD_FILE)
    assert len(added) == 1 and added[0].startswith(CARD_URL + "?v=")


def test_card_javascript_is_valid():
    import shutil, subprocess
    from custom_components.weekaqua import CARD_FILE

    node = shutil.which("node")
    if node is None:
        pytest.skip("Node.js isn't installed")
    result = subprocess.run([node, "--check", str(CARD_FILE)], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr


async def test_light_not_seen_over_bluetooth(hass, client, freezer, bluetooth_tracking):
    """A light that stops advertising turns Connection off, with a Repairs notice after 10 min."""
    from datetime import datetime
    from homeassistant.helpers import issue_registry as ir
    from homeassistant.util import dt as dt_util
    from pytest_homeassistant_custom_component.common import async_fire_time_changed

    tz = dt_util.get_default_time_zone()
    freezer.move_to(datetime(2026, 12, 2, 10, 0, 0, tzinfo=tz))
    entry = await setup(hass)
    conn = "binary_sensor.b3_0_l600pro_71_connection"
    issue = f"not_seen_{ADDR}"
    await hass.services.async_call("light", "turn_on", {"entity_id": "light.b3_0_l600pro_71"}, blocking=True)
    assert hass.states.get(conn).state == "on"
    assert hass.states.get(conn).attributes["seen_over_bluetooth"] is True

    bluetooth_tracking.lose()                                          # e.g. the light lost power
    await hass.async_block_till_done()
    st = hass.states.get(conn)
    assert st.state == "off" and st.attributes["seen_over_bluetooth"] is False
    assert st.attributes["not_seen_since"].startswith("2026-12-02T10:00")
    assert ir.async_get(hass).async_get_issue(DOMAIN, issue) is None   # not yet

    freezer.move_to(datetime(2026, 12, 2, 10, 10, 1, tzinfo=tz)); async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert ir.async_get(hass).async_get_issue(DOMAIN, issue) is not None

    bluetooth_tracking.see()                                           # back: notice gone, Connection on
    await hass.async_block_till_done()
    assert hass.states.get(conn).state == "on"
    assert ir.async_get(hass).async_get_issue(DOMAIN, issue) is None
    assert await hass.config_entries.async_unload(entry.entry_id)
    assert bluetooth_tracking.gone == [] and bluetooth_tracking.advertised == []   # tracking stopped


async def test_light_never_seen_after_start(hass, client, freezer, bluetooth_tracking):
    from datetime import datetime
    from homeassistant.util import dt as dt_util
    from pytest_homeassistant_custom_component.common import async_fire_time_changed

    tz = dt_util.get_default_time_zone()
    freezer.move_to(datetime(2026, 12, 2, 10, 0, 0, tzinfo=tz))
    bluetooth_tracking.present = False                                 # already off when HA started
    entry = await setup(hass)
    assert entry.runtime_data.seen is True                             # a few minutes of grace
    freezer.move_to(datetime(2026, 12, 2, 10, 5, 1, tzinfo=tz)); async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert entry.runtime_data.seen is False
    assert hass.states.get("binary_sensor.b3_0_l600pro_71_connection").state == "off"
    assert await hass.config_entries.async_unload(entry.entry_id)


def _modes_entry(hass):
    every = [0, 1, 2, 3, 4, 5, 6]
    steps = [{"time": "15:00", "target": "Nature", "brightness": 100, "fade": 0, "days": every},
             {"time": "21:00", "target": "__off__", "brightness": 100, "fade": 0, "days": every}]
    modes = {"maintenance": {"preset": "White", "minutes": 60, "filter_off": True, "ramp": 0},
             "photo": {"preset": "Colorful", "minutes": 30, "ramp": 0}}
    entry = MockConfigEntry(domain=DOMAIN, unique_id=ADDR, title="B3.0-L600pro-71",
        data={CONF_ADDRESS: ADDR, CONF_NAME: "B3.0-L600pro-71"},
        options={"schedule": steps, "modes": modes, "filter_entity": "switch.fluval"})
    entry.add_to_hass(hass)
    return entry


async def _restart(hass, entry):
    """Unload, then set up again the way Home Assistant starts."""
    from homeassistant.const import EVENT_HOMEASSISTANT_STARTED
    from homeassistant.core import CoreState

    assert await hass.config_entries.async_unload(entry.entry_id)
    hass.set_state(CoreState.not_running)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    hass.set_state(CoreState.running)
    hass.bus.async_fire(EVENT_HOMEASSISTANT_STARTED)
    await let_loop_run()
    await hass.async_block_till_done(wait_background_tasks=True)


async def test_modes_survive_reload_and_restart(hass, client, freezer):
    from datetime import datetime
    from homeassistant.util import dt as dt_util
    from pytest_homeassistant_custom_component.common import async_fire_time_changed, async_mock_service
    from custom_components.weekaqua.schedule import WeekAquaScheduler

    tz = dt_util.get_default_time_zone()
    on_calls = async_mock_service(hass, "homeassistant", "turn_on")
    async_mock_service(hass, "homeassistant", "turn_off")
    freezer.move_to(datetime(2026, 12, 2, 16, 0, 0, tzinfo=tz))
    hass.states.async_set("switch.fluval", "on")
    entry = _modes_entry(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    sw = "switch.b3_0_l600pro_71_maintenance_mode"
    await hass.services.async_call("switch", "turn_on", {"entity_id": sw}, blocking=True)
    hass.states.async_set("switch.fluval", "off")

    # A reload (e.g. saving Configure) keeps the mode, its end time and the held filter
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    sched = entry.runtime_data.scheduler
    assert hass.states.get(sw).state == "on" and sched.held == {"filter": True}
    assert hass.states.get(sw).attributes["ends_at"].startswith("2026-12-02T17:00")

    # A restart: the mode continues and its light is sent again (the light may have lost power)
    client.write_gatt_char.reset_mock()
    await _restart(hass, entry)
    assert hass.states.get(sw).state == "on"
    assert sent(client)[-1] == "FBF97EEB69005555"                       # White again

    # It still ends on time, by itself: the filter stays off
    freezer.move_to(datetime(2026, 12, 2, 17, 0, 1, tzinfo=tz)); async_fire_time_changed(hass)
    await let_loop_run()
    await hass.async_block_till_done(wait_background_tasks=True)
    assert hass.states.get(sw).state == "off" and entry.runtime_data.scheduler.held == {"filter": True}
    assert on_calls == []

    # After another restart: a reminder that the filter is still off (notifications are lost on restart)
    with patch.object(WeekAquaScheduler, "_equipment_message") as message:
        await _restart(hass, entry)
    assert "filter" in message.call_args.args[0]
    # ... and Back to schedule still switches it back on
    await hass.services.async_call("button", "press", {"entity_id": "button.b3_0_l600pro_71_back_to_schedule"}, blocking=True)
    assert [c.data["entity_id"] for c in on_calls] == ["switch.fluval"]
    assert entry.runtime_data.scheduler.held == {}
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_mode_ran_out_while_home_assistant_was_down(hass, client, freezer):
    from datetime import datetime
    from homeassistant.util import dt as dt_util
    from pytest_homeassistant_custom_component.common import async_mock_service

    tz = dt_util.get_default_time_zone()
    on_calls = async_mock_service(hass, "homeassistant", "turn_on")
    async_mock_service(hass, "homeassistant", "turn_off")
    freezer.move_to(datetime(2026, 12, 2, 16, 0, 0, tzinfo=tz))
    hass.states.async_set("switch.fluval", "on")
    entry = _modes_entry(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    sw = "switch.b3_0_l600pro_71_maintenance_mode"
    await hass.services.async_call("switch", "turn_on", {"entity_id": sw}, blocking=True)
    hass.states.async_set("switch.fluval", "off")

    # Down from 16:00 to 17:30: maintenance ended at 17:00 meanwhile
    freezer.move_to(datetime(2026, 12, 2, 17, 30, 0, tzinfo=tz))
    client.write_gatt_char.reset_mock()
    await _restart(hass, entry)
    assert hass.states.get(sw).state == "off"
    assert entry.runtime_data.scheduler.held == {"filter": True}       # like ending by itself
    assert on_calls == []
    assert sent(client)[-1] == "FBF977EB77005555"                       # back to the schedule (Nature)
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_reconfigure_new_address_keeps_entities(hass, client):
    from homeassistant.helpers import device_registry as dr

    entry = await setup(hass)
    reg = er.async_get(hass)
    before = {e.unique_id: e.entity_id for e in er.async_entries_for_config_entry(reg, entry.entry_id)}
    device_before = dr.async_get(hass).async_get_device(identifiers={(DOMAIN, ADDR)})
    assert device_before is not None

    new_addr = "C8:47:81:04:CB:99"
    info = MagicMock(address=new_addr, manufacturer_data={0x4657: b"\x00\x01"})
    info.name = "B3.0-L600pro-99"
    with patch("custom_components.weekaqua.config_flow.async_discovered_service_info", return_value=[info]):
        flow = await entry.start_reconfigure_flow(hass)
        assert flow["step_id"] == "reconfigure"
        result = await hass.config_entries.flow.async_configure(flow["flow_id"], {CONF_ADDRESS: new_addr})
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.ABORT and result["reason"] == "reconfigure_successful"
    assert entry.data[CONF_ADDRESS] == new_addr and entry.unique_id == ADDR
    assert entry.runtime_data.address == new_addr
    after = {e.unique_id: e.entity_id for e in er.async_entries_for_config_entry(reg, entry.entry_id)}
    assert after == before                                              # same entities, same IDs
    device_after = dr.async_get(hass).async_get_device(identifiers={(DOMAIN, ADDR)})
    assert device_after.id == device_before.id
    assert (dr.CONNECTION_BLUETOOTH, new_addr) in device_after.connections

    # Discovering the light at its new address doesn't offer it as a new light
    with patch("custom_components.weekaqua.async_setup_entry", return_value=True):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_BLUETOOTH}, data=info)
    assert result["type"] is FlowResultType.ABORT and result["reason"] == "already_configured"
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_settings_apply_without_reload(hass, client):
    entry = await setup(hass)
    device = entry.runtime_data
    every = [0, 1, 2, 3, 4, 5, 6]

    # Fade, power limit and schedule: applied in place
    hass.config_entries.async_update_entry(entry, options={
        **entry.options, "fade_curve": "linear", "power_limit": False,
        "schedule": [{"time": "15:00", "target": "Nature", "brightness": 100, "fade": 0, "days": every}],
    })
    await hass.async_block_till_done()
    assert entry.runtime_data is device                                 # not reloaded
    assert device.fade_curve == "linear" and device.power_limit is False
    assert [s["time"] for s in device.scheduler.steps] == ["15:00"]
    assert hass.states.get("sensor.b3_0_l600pro_71_all_steps").state.startswith("15:00 · On · Nature")

    # Presets change the preset list and light effects: that still reloads
    hass.config_entries.async_update_entry(entry, options={
        **entry.options, "presets": {"Mine": {"levels": [100, 100, 100, 0], "fan": None}}})
    await hass.async_block_till_done()
    assert entry.runtime_data is not device
    assert "Mine" in hass.states.get("select.b3_0_l600pro_71_preset").attributes["options"]
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_alerts_go_to_the_phone(hass, client, freezer, bluetooth_tracking):
    from datetime import datetime
    from homeassistant.util import dt as dt_util
    from pytest_homeassistant_custom_component.common import async_fire_time_changed, async_mock_service

    tz = dt_util.get_default_time_zone()
    phone = async_mock_service(hass, "notify", "mobile_app_test_phone")
    freezer.move_to(datetime(2026, 12, 2, 10, 0, 0, tzinfo=tz))
    entry = await setup(hass)

    # Configure → Alerts lists the notify actions and saves the choice
    flow = await hass.config_entries.options.async_init(entry.entry_id)
    flow = await hass.config_entries.options.async_configure(flow["flow_id"], {"next_step_id": "alerts"})
    notify_field = next(k for k in flow["data_schema"].schema if str(k) == "notify")
    options = [o["value"] for o in flow["data_schema"].schema[notify_field].config["options"]]
    assert options[0] == "none" and "notify.mobile_app_test_phone" in options
    await hass.config_entries.options.async_configure(
        flow["flow_id"], {"notify": "notify.mobile_app_test_phone", "held_reminder": 30})
    await hass.async_block_till_done()
    assert entry.options["alerts"] == {"notify": "notify.mobile_app_test_phone", "held_reminder": 30}

    # Not seen for 10 minutes: Repairs notice and an alert on the phone
    bluetooth_tracking.lose()
    freezer.move_to(datetime(2026, 12, 2, 10, 10, 1, tzinfo=tz)); async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert len(phone) == 1
    assert "B3.0-L600pro-71" in phone[0].data["title"]
    assert phone[0].data["data"]["tag"] == f"weekaqua_not_seen_{ADDR}"
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_held_filter_reminder_repeats(hass, client, freezer):
    from datetime import datetime
    from homeassistant.util import dt as dt_util
    from pytest_homeassistant_custom_component.common import async_fire_time_changed, async_mock_service

    tz = dt_util.get_default_time_zone()
    phone = async_mock_service(hass, "notify", "mobile_app_test_phone")
    async_mock_service(hass, "homeassistant", "turn_on")
    async_mock_service(hass, "homeassistant", "turn_off")
    freezer.move_to(datetime(2026, 12, 2, 16, 0, 0, tzinfo=tz))
    hass.states.async_set("switch.fluval", "on")
    entry = _modes_entry(hass)
    hass.config_entries.async_update_entry(entry, options={
        **entry.options, "alerts": {"notify": "notify.mobile_app_test_phone", "held_reminder": 30}})
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    sw = "switch.b3_0_l600pro_71_maintenance_mode"

    async def at(h, m, s=0):
        freezer.move_to(datetime(2026, 12, 2, h, m, s, tzinfo=tz)); async_fire_time_changed(hass)
        await let_loop_run()
        await hass.async_block_till_done(wait_background_tasks=True)

    await hass.services.async_call("switch", "turn_on", {"entity_id": sw}, blocking=True)
    hass.states.async_set("switch.fluval", "off")
    await at(17, 0, 1)                                                  # ends by itself, filter stays off
    assert len(phone) == 1 and "filter" in phone[0].data["message"]
    await at(17, 29)
    assert len(phone) == 1
    await at(17, 30, 2)                                                 # 30 minutes later: again
    assert len(phone) == 2
    await at(18, 0, 3)
    assert len(phone) == 3
    # Back to schedule: filter on, reminders stop
    await hass.services.async_call("button", "press", {"entity_id": "button.b3_0_l600pro_71_back_to_schedule"}, blocking=True)
    await at(19, 0)
    assert len(phone) == 3
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_no_alert_target_sends_nothing(hass, client, freezer, bluetooth_tracking):
    from datetime import datetime
    from homeassistant.util import dt as dt_util
    from pytest_homeassistant_custom_component.common import async_fire_time_changed, async_mock_service

    tz = dt_util.get_default_time_zone()
    phone = async_mock_service(hass, "notify", "mobile_app_test_phone")
    freezer.move_to(datetime(2026, 12, 2, 10, 0, 0, tzinfo=tz))
    entry = await setup(hass)                                           # alerts not set (default)
    bluetooth_tracking.lose()
    freezer.move_to(datetime(2026, 12, 2, 10, 10, 1, tzinfo=tz)); async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert phone == []
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_feeding_mode(hass, client, freezer):
    """Feeding: filter off for 5 minutes, light as it is, then the filter comes back on by itself."""
    from datetime import datetime
    from homeassistant.util import dt as dt_util
    from pytest_homeassistant_custom_component.common import async_fire_time_changed, async_mock_service

    tz = dt_util.get_default_time_zone()
    on_calls = async_mock_service(hass, "homeassistant", "turn_on")
    off_calls = async_mock_service(hass, "homeassistant", "turn_off")
    freezer.move_to(datetime(2026, 12, 2, 16, 0, 0, tzinfo=tz))
    hass.states.async_set("switch.fluval", "on")
    entry = _modes_entry(hass)                                         # feeding settings: the defaults
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    await entry.runtime_data.scheduler.apply_current()
    sw = "switch.b3_0_l600pro_71_feeding"
    st = hass.states.get(sw)
    assert st.state == "off" and st.attributes["minutes"] == 5 and st.attributes["preset"] is None
    assert st.attributes["filter_off"] is True

    client.write_gatt_char.reset_mock()
    await hass.services.async_call("switch", "turn_on", {"entity_id": sw}, blocking=True)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert [c.data["entity_id"] for c in off_calls] == ["switch.fluval"]
    assert sent(client) == []                                           # the light stays as it is
    assert hass.states.get(sw).attributes["ends_at"].startswith("2026-12-02T16:05")
    hass.states.async_set("switch.fluval", "off")

    freezer.move_to(datetime(2026, 12, 2, 16, 5, 1, tzinfo=tz)); async_fire_time_changed(hass)
    await let_loop_run()
    await hass.async_block_till_done(wait_background_tasks=True)
    assert hass.states.get(sw).state == "off"
    assert [c.data["entity_id"] for c in on_calls] == ["switch.fluval"]  # back on by itself
    assert entry.runtime_data.scheduler.held == {}
    assert await hass.config_entries.async_unload(entry.entry_id)


def _tank_entry(hass, tank=None, alerts=None):
    every = [0, 1, 2, 3, 4, 5, 6]
    steps = [{"time": "15:00", "target": "Nature", "brightness": 100, "fade": 0, "days": every},
             {"time": "21:00", "target": "__off__", "brightness": 100, "fade": 0, "days": every}]
    options = {"schedule": steps, "tank": {"temp_entity": "sensor.water", **(tank or {})}}
    if alerts:
        options["alerts"] = alerts
    entry = MockConfigEntry(domain=DOMAIN, unique_id=ADDR, title="B3.0-L600pro-71",
        data={CONF_ADDRESS: ADDR, CONF_NAME: "B3.0-L600pro-71"}, options=options)
    entry.add_to_hass(hass)
    return entry


async def test_water_too_hot_dims_the_light(hass, client, freezer):
    from datetime import datetime
    from homeassistant.util import dt as dt_util
    from pytest_homeassistant_custom_component.common import async_mock_service

    tz = dt_util.get_default_time_zone()
    phone = async_mock_service(hass, "notify", "mobile_app_test_phone")
    freezer.move_to(datetime(2026, 12, 2, 16, 0, 0, tzinfo=tz))
    hass.states.async_set("sensor.water", "25.4")
    entry = _tank_entry(hass, alerts={"notify": "notify.mobile_app_test_phone"})
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    sched = entry.runtime_data.scheduler
    await sched.apply_current()
    hot = "binary_sensor.b3_0_l600pro_71_water_too_hot"
    assert hass.states.get(hot).state == "off"
    full = sched.step_levels(sched.steps[0])

    hass.states.async_set("sensor.water", "29.4")                      # above 29 °C
    await let_loop_run()
    await hass.async_block_till_done(wait_background_tasks=True)
    assert hass.states.get(hot).state == "on"
    assert hass.states.get(hot).attributes["temperature"] == 29.4
    dimmed = sched.step_levels(sched.steps[0])
    assert dimmed == tuple(round(v * 0.5) for v in full)
    assert bytes.fromhex(sent(client)[-1])[2:6] == bytes(dimmed)
    assert len(phone) == 1 and "29.4" in phone[0].data["message"]

    hass.states.async_set("sensor.water", "28.5")                      # between 28 and 29: still held
    await let_loop_run()
    await hass.async_block_till_done(wait_background_tasks=True)
    assert hass.states.get(hot).state == "on"
    hass.states.async_set("sensor.water", "unavailable")               # unknown changes nothing
    await let_loop_run()
    assert hass.states.get(hot).state == "on"
    hass.states.async_set("sensor.water", "27.8")                      # below 28 °C: back to normal
    await let_loop_run()
    await hass.async_block_till_done(wait_background_tasks=True)
    assert hass.states.get(hot).state == "off"
    assert bytes.fromhex(sent(client)[-1])[2:6] == bytes(full)
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_water_change_reminder(hass, client, freezer):
    from datetime import datetime
    from homeassistant.util import dt as dt_util
    from pytest_homeassistant_custom_component.common import async_fire_time_changed, async_mock_service

    tz = dt_util.get_default_time_zone()
    phone = async_mock_service(hass, "notify", "mobile_app_test_phone")
    freezer.move_to(datetime(2026, 12, 2, 18, 0, 0, tzinfo=tz))
    entry = _tank_entry(hass, alerts={"notify": "notify.mobile_app_test_phone"})
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    last = "sensor.b3_0_l600pro_71_last_water_change"
    assert hass.states.get(last).state == "unknown"
    await hass.services.async_call("button", "press", {"entity_id": "button.b3_0_l600pro_71_water_changed"}, blocking=True)
    st = hass.states.get(last)
    assert st.state == "2026-12-02" and st.attributes["next_due"] == "2026-12-09" and st.attributes["due"] is False

    async def morning(day):
        freezer.move_to(datetime(2026, 12, day, 10, 0, 0, tzinfo=tz)); async_fire_time_changed(hass)
        await hass.async_block_till_done(wait_background_tasks=True)

    await morning(8)                                                    # 6 days: not yet
    assert phone == []
    await morning(9)                                                    # 7 days: reminder
    assert len(phone) == 1 and phone[0].data["data"]["tag"] == f"weekaqua_water_{ADDR}"
    assert hass.states.get(last).attributes["due"] is True
    await morning(10)                                                   # every morning until done
    assert len(phone) == 2
    await hass.services.async_call("button", "press", {"entity_id": "button.b3_0_l600pro_71_water_changed"}, blocking=True)
    await morning(11)
    assert len(phone) == 2
    # The date survives a restart
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get(last).state == "2026-12-10"
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_water_change_history(hass, client, freezer, hass_storage):
    from datetime import datetime
    from homeassistant.exceptions import ServiceValidationError
    from homeassistant.util import dt as dt_util

    tz = dt_util.get_default_time_zone()
    freezer.move_to(datetime(2026, 12, 4, 18, 0, 0, tzinfo=tz))
    # Saved before the history existed: only the latest date
    hass_storage[f"weekaqua.tank.{ADDR}"] = {"version": 1, "key": f"weekaqua.tank.{ADDR}",
                                              "data": {"last_water_change": "2026-11-20", "hot": False}}
    entry = _tank_entry(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    last = "sensor.b3_0_l600pro_71_last_water_change"
    a = hass.states.get(last).attributes
    assert hass.states.get(last).state == "2026-11-20"
    assert a["history"] == [{"date": "2026-11-20", "percent": None}] and a["total"] == 1
    assert a["average_interval"] is None and a["average_percent"] is None and a["usual_percent"] is None

    async def record(**data):
        await hass.services.async_call(DOMAIN, "record_water_change", data, blocking=True)
        await hass.async_block_till_done()
        return hass.states.get(last)

    await record(date="2026-11-27", percent=30)
    st = await record(percent=25)                                       # today
    assert st.state == "2026-12-04"
    a = st.attributes
    assert [h["date"] for h in a["history"]] == ["2026-12-04", "2026-11-27", "2026-11-20"]
    assert a["last_percent"] == 25 and a["usual_percent"] == 25
    assert a["average_interval"] == 7.0 and a["average_percent"] == 28  # (30 + 25) / 2 rounded
    assert a["count_30_days"] == 3 and a["percent_30_days"] == 55
    # Recording a day again changes its amount, keeps one entry
    st = await record(date="2026-11-27", percent=40)
    assert st.attributes["total"] == 3 and st.attributes["history"][1] == {"date": "2026-11-27", "percent": 40}
    # Without an amount the old one stays
    st = await record(date="2026-11-27")
    assert st.attributes["history"][1]["percent"] == 40
    # The button records today without changing today's amount
    await hass.services.async_call("button", "press", {"entity_id": "button.b3_0_l600pro_71_water_changed"}, blocking=True)
    assert hass.states.get(last).attributes["last_percent"] == 25
    # Not in the future; removing an unknown day fails
    with pytest.raises(ServiceValidationError):
        await record(date="2026-12-05")
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(DOMAIN, "remove_water_change", {"date": "2026-10-01"}, blocking=True)
    await hass.services.async_call(DOMAIN, "remove_water_change", {"date": "2026-12-04"}, blocking=True)
    await hass.async_block_till_done()
    st = hass.states.get(last)
    assert st.state == "2026-11-27" and st.attributes["total"] == 2 and st.attributes["days_since"] == 7
    # Kept across a reload, in the new format
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get(last).attributes["history"] == [{"date": "2026-11-27", "percent": 40},
                                                           {"date": "2026-11-20", "percent": None}]
    assert hass_storage[f"weekaqua.tank.{ADDR}"]["data"]["water_changes"][0] == {"date": "2026-11-20", "percent": None}
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_tank_details_and_equipment(hass, client, freezer, hass_storage):
    from datetime import datetime
    from homeassistant.exceptions import ServiceValidationError
    from homeassistant.util import dt as dt_util
    from pytest_homeassistant_custom_component.common import async_fire_time_changed, async_mock_service

    tz = dt_util.get_default_time_zone()
    phone = async_mock_service(hass, "notify", "mobile_app_test_phone")
    freezer.move_to(datetime(2026, 12, 4, 18, 0, 0, tzinfo=tz))
    hass.states.async_set("switch.fluval", "on")
    entry = _tank_entry(hass, alerts={"notify": "notify.mobile_app_test_phone"})
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    tank = "sensor.b3_0_l600pro_71_tank"
    st = hass.states.get(tank)
    assert st.state == "unknown" and st.attributes["equipment"] == []
    assert st.attributes["linked"] == {"filter": None, "co2": None, "temperature": "sensor.water"}

    async def call(service, **data):
        await hass.services.async_call(DOMAIN, service, data, blocking=True)
        await hass.async_block_till_done()
        return hass.states.get(tank)

    st = await call("set_tank_info", volume=120, length=100, width=40, height=45, setup_date="2025-12-04",
                    substrate=" Aqua soil ", notes="Plants")
    assert st.state == "120.0" and st.attributes["unit_of_measurement"] == "L"
    a = st.attributes
    assert (a["length"], a["width"], a["height"]) == (100.0, 40.0, 45.0)
    assert a["setup_date"] == "2025-12-04" and a["age_days"] == 365 and a["substrate"] == "Aqua soil"
    # Only the fields given change; empty / 0 clears one
    st = await call("set_tank_info", substrate="", height=0)
    assert st.attributes["substrate"] is None and st.attributes["height"] is None and st.attributes["notes"] == "Plants"

    with pytest.raises(ServiceValidationError):
        await call("set_equipment", kind="filter")                      # new equipment needs a name
    await call("set_equipment", name="Fluval 307", kind="filter", model="307", installed="2026-10-01",
               entity="switch.fluval", every_days=30)
    await call("set_equipment", name="Heater", kind="heater")
    eq = hass.states.get(tank).attributes["equipment"]
    assert [e["name"] for e in eq] == ["Fluval 307", "Heater"]
    fluval = eq[0]
    assert fluval["entity"] == "switch.fluval" and fluval["every_days"] == 30
    assert fluval["days_since_service"] == 64 and fluval["next_service"] == "2026-10-31" and fluval["service_due"] is True
    assert eq[1]["service_due"] is False and eq[1]["next_service"] is None
    with pytest.raises(ServiceValidationError):
        await call("set_equipment", id="nope", name="x")
    # Change one field of an existing item; clear another
    st = await call("set_equipment", id=eq[1]["id"], model="Eheim 100", entity="")
    assert st.attributes["equipment"][1]["model"] == "Eheim 100" and st.attributes["equipment"][1]["name"] == "Heater"

    async def morning(day):
        freezer.move_to(datetime(2026, 12, day, 10, 0, 0, tzinfo=tz)); async_fire_time_changed(hass)
        await hass.async_block_till_done(wait_background_tasks=True)

    await morning(5)                                                    # filter overdue: reminder
    service = [c for c in phone if "Fluval 307" in c.data["message"]]
    assert len(service) == 1 and service[0].data["data"]["tag"] == f"weekaqua_service_{fluval['id']}_{ADDR}"
    await call("equipment_serviced", id=fluval["id"])
    eq = hass.states.get(tank).attributes["equipment"]
    assert eq[0]["serviced"] == "2026-12-05" and eq[0]["service_due"] is False and eq[0]["next_service"] == "2027-01-04"
    await morning(6)
    assert len([c for c in phone if "Fluval 307" in c.data["message"]]) == 1
    with pytest.raises(ServiceValidationError):
        await call("equipment_serviced", id=fluval["id"], date="2026-12-31")   # not in the future

    # Kept across a reload
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    st = hass.states.get(tank)
    assert st.state == "120.0" and [e["name"] for e in st.attributes["equipment"]] == ["Fluval 307", "Heater"]
    await call("remove_equipment", id=fluval["id"])
    assert [e["name"] for e in hass.states.get(tank).attributes["equipment"]] == ["Heater"]
    with pytest.raises(ServiceValidationError):
        await call("remove_equipment", id=fluval["id"])
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_livestock_and_co2_details(hass, client):
    import voluptuous as vol
    from homeassistant.exceptions import ServiceValidationError

    entry = _tank_entry(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    tank = "sensor.b3_0_l600pro_71_tank"

    async def call(service, **data):
        await hass.services.async_call(DOMAIN, service, data, blocking=True)
        await hass.async_block_till_done()
        return hass.states.get(tank).attributes

    # CO₂ system: canister size and diffuser; lily pipe as a kind
    a = await call("set_equipment", name="CO2", kind="co2", canister_size=2.5, canister_unit="l", diffuser="inline")
    co2 = a["equipment"][0]
    assert (co2["canister_size"], co2["canister_unit"], co2["diffuser"]) == (2.5, "l", "inline")
    a = await call("set_equipment", id=co2["id"], diffuser="", canister_size=0)
    assert "diffuser" not in a["equipment"][0] and "canister_size" not in a["equipment"][0]
    a = await call("set_equipment", name="Outflow", kind="lily_pipe")
    assert a["equipment"][1]["kind"] == "lily_pipe"
    with pytest.raises(vol.Invalid):
        await call("set_equipment", id=co2["id"], diffuser="bubbles")

    # Livestock
    with pytest.raises(ServiceValidationError):
        await call("set_livestock", kind="fish", count=3)              # needs a name
    a = await call("set_livestock", name="Neon tetra", kind="fish", count=12, added="2025-04-02", notes="school")
    neon = a["livestock"][0]
    assert (neon["name"], neon["kind"], neon["count"], neon["added"], neon["notes"]) == ("Neon tetra", "fish", 12, "2025-04-02", "school")
    a = await call("set_livestock", id=neon["id"], count=15, notes="")
    assert a["livestock"][0]["count"] == 15 and "notes" not in a["livestock"][0]
    await call("set_livestock", name="Nerite", kind="snail")
    with pytest.raises(ServiceValidationError):
        await call("set_livestock", id=neon["id"], name=" ")           # can't clear the name
    with pytest.raises(ServiceValidationError):
        await call("set_livestock", id="nope", count=1)

    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert [l["name"] for l in hass.states.get(tank).attributes["livestock"]] == ["Neon tetra", "Nerite"]
    a = await call("remove_livestock", id=neon["id"])
    assert [l["name"] for l in a["livestock"]] == ["Nerite"]
    with pytest.raises(ServiceValidationError):
        await call("remove_livestock", id=neon["id"])
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_reminder_snooze(hass, client, freezer):
    from datetime import datetime
    from homeassistant.exceptions import ServiceValidationError
    from homeassistant.util import dt as dt_util
    from pytest_homeassistant_custom_component.common import async_fire_time_changed, async_mock_service

    tz = dt_util.get_default_time_zone()
    phone = async_mock_service(hass, "notify", "mobile_app_test_phone")
    freezer.move_to(datetime(2026, 12, 1, 18, 0, 0, tzinfo=tz))
    entry = _tank_entry(hass, alerts={"notify": "notify.mobile_app_test_phone"})
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    tank = entry.runtime_data.tank
    await hass.services.async_call(DOMAIN, "record_water_change", {"date": "2026-11-20"}, blocking=True)
    last = "sensor.b3_0_l600pro_71_last_water_change"
    water = lambda: [c for c in phone if c.data["data"]["tag"] == f"weekaqua_water_{ADDR}"]

    async def at(day, hour, minute=0):
        freezer.move_to(datetime(2026, 12, day, hour, minute, 0, tzinfo=tz)); async_fire_time_changed(hass)
        await hass.async_block_till_done(wait_background_tasks=True)

    await at(2, 10)                                                     # due: reminder with buttons
    assert len(water()) == 1
    buttons = water()[0].data["data"]["actions"]
    assert [b["title"] for b in buttons] == ["In 3 hours", "Tomorrow", "Done"]
    assert buttons[0]["action"] == f"WEEKAQUA|{ADDR}|water|later"

    # "In 3 hours" on the phone
    hass.bus.async_fire("mobile_app_notification_action", {"action": buttons[0]["action"]})
    await hass.async_block_till_done(wait_background_tasks=True)
    until = hass.states.get(last).attributes["snoozed_until"]
    assert until.startswith("2026-12-02T13:00")
    await at(2, 12, 59)
    assert len(water()) == 1
    await at(2, 13, 0)                                                  # snooze over: reminded again
    assert len(water()) == 2 and hass.states.get(last).attributes["snoozed_until"] is None

    # Tomorrow (the action): the next morning's reminder comes once, not twice
    await hass.services.async_call(DOMAIN, "snooze_reminder", {"reminder": "water"}, blocking=True)
    assert hass.states.get(last).attributes["snoozed_until"].startswith("2026-12-03T10:00")
    await at(2, 18)
    assert len(water()) == 2
    await at(3, 10)
    assert len(water()) == 3

    # A snooze is kept across a reload
    await hass.services.async_call(DOMAIN, "snooze_reminder", {"reminder": "water", "hours": 2}, blocking=True)
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get(last).attributes["snoozed_until"].startswith("2026-12-03T12:00")
    await at(3, 12, 0)
    assert len(water()) == 4

    # "Done" on the phone records today's water change and ends the reminders
    hass.bus.async_fire("mobile_app_notification_action", {"action": f"WEEKAQUA|{ADDR}|water|done"})
    await hass.async_block_till_done(wait_background_tasks=True)
    assert hass.states.get(last).state == "2026-12-03" and hass.states.get(last).attributes["due"] is False
    # Another light's button is ignored
    hass.bus.async_fire("mobile_app_notification_action", {"action": "WEEKAQUA|AA:BB|water|later"})
    await hass.async_block_till_done(wait_background_tasks=True)
    assert hass.states.get(last).attributes["snoozed_until"] is None

    # Equipment service reminders snooze the same way
    tank = entry.runtime_data.tank
    await hass.services.async_call(DOMAIN, "set_equipment", {"name": "Fluval", "kind": "filter", "installed": "2026-10-01", "every_days": 30}, blocking=True)
    fluval = tank.equipment[0]["id"]
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(DOMAIN, "snooze_reminder", {"reminder": "nope"}, blocking=True)
    await hass.services.async_call(DOMAIN, "snooze_reminder", {"reminder": fluval, "hours": 1}, blocking=True)
    await hass.async_block_till_done()
    eq = hass.states.get("sensor.b3_0_l600pro_71_tank").attributes["equipment"][0]
    assert eq["service_due"] is True and eq["snoozed_until"].startswith("2026-12-03T13:00")
    service = lambda: [c for c in phone if c.data["data"]["tag"] == f"weekaqua_service_{fluval}_{ADDR}"]
    await at(3, 13, 0)
    assert len(service()) == 1
    # Serviced ends it
    await hass.services.async_call(DOMAIN, "snooze_reminder", {"reminder": fluval}, blocking=True)
    await hass.services.async_call(DOMAIN, "equipment_serviced", {"id": fluval}, blocking=True)
    assert fluval not in str(tank.snoozed)
    await at(4, 10)
    assert len(service()) == 1
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_acclimation_algae_check(hass, client, freezer):
    from datetime import datetime
    from homeassistant.exceptions import ServiceValidationError
    from homeassistant.util import dt as dt_util
    from pytest_homeassistant_custom_component.common import async_fire_time_changed, async_mock_service

    tz = dt_util.get_default_time_zone()
    phone = async_mock_service(hass, "notify", "mobile_app_test_phone")
    every = [0, 1, 2, 3, 4, 5, 6]
    steps = [{"time": "09:00", "target": "Nature", "brightness": 100, "fade": 0, "days": every},
             {"time": "21:00", "target": "__off__", "brightness": 100, "fade": 0, "days": every}]
    freezer.move_to(datetime(2026, 10, 1, 9, 30, 0, tzinfo=tz))
    entry = MockConfigEntry(domain=DOMAIN, unique_id=ADDR, title="B3.0-L600pro-71",
        data={CONF_ADDRESS: ADDR, CONF_NAME: "B3.0-L600pro-71"},
        options={"schedule": steps, "alerts": {"notify": "notify.mobile_app_test_phone"},
                 "acclimation": {"start_brightness": 60, "brightness_step": 10, "interval_days": 7, "shorten": 0, "shorten_step": 30}})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    acc = entry.runtime_data.acclimation
    await acc.async_start()
    sensor = "sensor.b3_0_l600pro_71_acclimation"
    algae = lambda: [c for c in phone if c.data["data"]["tag"] == f"weekaqua_algae_{ADDR}"]

    async def morning(month, day):
        freezer.move_to(datetime(2026, month, day, 10, 0, 0, tzinfo=tz)); async_fire_time_changed(hass)
        await hass.async_block_till_done(wait_background_tasks=True)

    await morning(10, 4)                                                # stage 0: never asked
    assert algae() == []
    await morning(10, 9)                                                # stage 1 (70 %) since 8 Oct: day 1
    await acc.async_check()
    assert algae() == []
    await morning(10, 11)                                               # 3 days into the stage: asked
    assert len(algae()) == 1 and "70 %" in algae()[0].data["message"]
    assert [b["title"] for b in algae()[0].data["data"]["actions"]] == ["Yes", "No"]
    assert hass.states.get(sensor).attributes["question"] == "algae"
    await morning(10, 12)                                               # asked once
    assert len(algae()) == 1
    await hass.services.async_call(DOMAIN, "acclimation_answer", {"answer": "no"}, blocking=True)
    await hass.async_block_till_done()
    assert hass.states.get(sensor).attributes["question"] is None
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(DOMAIN, "acclimation_answer", {"answer": "no"}, blocking=True)
    await morning(10, 13)
    assert len(algae()) == 1                                            # "no" for this stage: not asked again

    await morning(10, 18)                                               # stage 2 (80 %) since 15 Oct, 3 days in
    assert len(algae()) == 2 and "80 %" in algae()[1].data["message"]
    # Yes on the phone: asks whether to go back one stage
    hass.bus.async_fire("mobile_app_notification_action", {"action": f"WEEKAQUA|{ADDR}|acclimation|yes"})
    await hass.async_block_till_done(wait_background_tasks=True)
    assert hass.states.get(sensor).attributes["question"] == "step_back"
    assert hass.states.get(sensor).attributes["previous_brightness"] == 70
    assert len(algae()) == 3 and "70 %" in algae()[2].data["message"] and "7" in algae()[2].data["message"]
    before = len(sent(client))
    hass.bus.async_fire("mobile_app_notification_action", {"action": f"WEEKAQUA|{ADDR}|acclimation|yes"})
    await hass.async_block_till_done(wait_background_tasks=True)
    assert acc.brightness() == 70 and acc.next_change().isoformat() == "2026-10-25"
    assert hass.states.get(sensor).attributes["question"] is None
    assert len(sent(client)) > before                                   # the light follows
    # Back at 70 % for a week; 80 % again from 25 Oct, and asked about again 3 days later
    await morning(10, 27)
    assert acc.brightness() == 80 and len(algae()) == 3
    await morning(10, 28)
    assert len(algae()) == 4
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_tank_form(hass, client):
    entry = await setup(hass)
    flow = await hass.config_entries.options.async_init(entry.entry_id)
    flow = await hass.config_entries.options.async_configure(flow["flow_id"], {"next_step_id": "tank"})
    assert flow["step_id"] == "tank"
    bad = await hass.config_entries.options.async_configure(flow["flow_id"], {
        "temp_entity": "sensor.water", "temp_max": 29, "temp_back": 29.5, "temp_dim": 50, "water_change_days": 7})
    assert bad["errors"] == {"temp_back": "temp_back_high"}
    await hass.config_entries.options.async_configure(flow["flow_id"], {
        "temp_entity": "sensor.water", "temp_max": 29, "temp_back": 28, "temp_dim": 40, "water_change_days": 14})
    await hass.async_block_till_done()
    assert entry.options["tank"] == {"temp_entity": "sensor.water", "temp_max": 29.0, "temp_back": 28.0,
                                     "temp_dim": 40, "water_change_days": 14}
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_schedule_step_actions(hass, client):
    from homeassistant.exceptions import ServiceValidationError

    entry = await setup(hass)
    device = entry.runtime_data
    call = hass.services.async_call
    all_steps = "sensor.b3_0_l600pro_71_all_steps"

    await call(DOMAIN, "set_schedule_step", {"time": "14:00", "target": "Nature", "fade": 60}, blocking=True)
    await call(DOMAIN, "set_schedule_step", {"time": "21:00", "target": "off", "fade": 60, "days": [0, 1, 2, 3, 4]}, blocking=True)
    await hass.async_block_till_done()
    assert entry.runtime_data is device                                 # applied without a reload
    steps = entry.options["schedule"]
    assert [(s["time"], s["target"], s["days"]) for s in steps] == [
        ("14:00", "Nature", [0, 1, 2, 3, 4, 5, 6]), ("21:00", "__off__", [0, 1, 2, 3, 4])]
    schedule = hass.states.get(all_steps).attributes["schedule"]
    assert [s["key"] for s in schedule] == ["14:00", "21:00"]

    # Edit: move 14:00 to 15:30 at 80 %; its days stay
    await call(DOMAIN, "set_schedule_step",
               {"time": "15:30", "target": "Nature", "brightness": 80, "fade": 30, "replace": "14:00"}, blocking=True)
    await hass.async_block_till_done()
    steps = entry.options["schedule"]
    assert [(s["time"], s.get("brightness")) for s in steps] == [("15:30", 80), ("21:00", 100)]
    assert [s["time"] for s in device.scheduler.steps] == ["15:30", "21:00"]

    # Errors
    for data, key in (
        ({"time": "16:00", "target": "Nope"}, "unknown_preset"),
        ({"time": "00:30", "target": "off", "fade": 60}, "fade_before_midnight"),
        ({"time": "16:00", "target": "Nature", "days": []}, "no_days"),
    ):
        with pytest.raises(ServiceValidationError) as err:
            await call(DOMAIN, "set_schedule_step", data, blocking=True)
        assert err.value.translation_key == key
    with pytest.raises(ServiceValidationError) as err:
        await call(DOMAIN, "remove_schedule_step", {"step": "09:00"}, blocking=True)
    assert err.value.translation_key == "unknown_step"

    await call(DOMAIN, "remove_schedule_step", {"step": "21:00"}, blocking=True)
    await hass.async_block_till_done()
    assert [s["time"] for s in entry.options["schedule"]] == ["15:30"]
    assert entry.runtime_data is device
    assert await hass.config_entries.async_unload(entry.entry_id)


def test_translation_files_complete():
    """Every translations/*.json has the same keys and {placeholders} as en.json, and no angle brackets."""
    import json, pathlib, re

    folder = pathlib.Path(__file__).parent.parent / "custom_components" / "weekaqua" / "translations"

    def walk(d, prefix=""):
        for k, v in d.items():
            yield from walk(v, f"{prefix}{k}.") if isinstance(v, dict) else [(f"{prefix}{k}", v)]

    en = dict(walk(json.loads((folder / "en.json").read_text(encoding="utf-8"))))
    files = sorted(folder.glob("*.json"))
    assert {f.stem for f in files} >= {"en", "ru"}
    for path in files:
        other = dict(walk(json.loads(path.read_text(encoding="utf-8"))))
        assert set(other) == set(en), f"{path.name}: {sorted(set(other) ^ set(en))[:10]}"
        for key, text in en.items():
            assert set(re.findall(r"{\w+}", text)) == set(re.findall(r"{\w+}", other[key])), f"{path.name} {key}"
            assert "<" not in other[key] and ">" not in other[key], f"{path.name} {key}"
