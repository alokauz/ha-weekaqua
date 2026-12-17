# Week Aqua for Home Assistant

Control Week Aqua Bluetooth aquarium lights from Home Assistant, locally, using Home Assistant's own Bluetooth (a built-in adapter, a USB dongle, or an ESPHome Bluetooth proxy). No cloud, no ESP32 firmware to write.

Made by Flint. Not affiliated with or endorsed by Week Aqua.

<!-- ha-marketplace:exclude-start -->
[![Open your Home Assistant instance and open this repository in the Marketplace.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=alokauz&repository=ha-weekaqua&category=integration)
<!-- ha-marketplace:exclude-end -->

## Supported lights

Lights that advertise **model code 5746** ("WEK" protocol) with a 4-channel R / G / B / UV spectrum and a fan. Tested with:

| Light | Bluetooth board | Status |
|---|---|---|
| L600 Pro | B3.0 (`B3.0-L600pro-…`) | Working |

Other Week Aqua lights use different protocols (model codes 5745 and 5747–5752) and are **not supported yet**. If you have one, please open an issue with your light's model and the Bluetooth name it advertises.

## Features

- **Light** with brightness and color. The "white" channel is the **UV** channel.
- **Smooth fades** (`transition`) of any length, for sunrise and sunset automations.
- The app's presets as light **effects**, so automations can fade straight into a preset.
- **A built-in schedule** set up under *Configure*: fade to a preset (or off) at set times on chosen days, with an on/off switch and a *Next step* sensor.
- **Slider or number input** for the channel and fan controls.
- **Your own presets** with a name, all four channels and optionally a fan speed. They appear in the Preset picker and as effects.
- **1. R, 2. G, 3. B, 4. UV** sliders (0–100 %) and **5. Fan**, in the device page's Configuration section.
- **Preset** picker with the app's 12 presets: Green, Red, Mixed, Gorgeous, Colorful, Algae, Nature, Elegant, Brisk, Fresh, Enjoy, White.
- **Resume simple schedule** / **Resume advanced schedule**: sync the light's clock and hand control back to the schedule stored on the light (the app's *Mode* or *Advanced* tab).
- **Sync clock** button.
- Automatic Bluetooth discovery.

## Installation

Needs Home Assistant 2026.2 or newer.

<!-- ha-marketplace:exclude-start -->
### Marketplace (Home Assistant 2026.11 and newer)

Click the button above (**Open this repository in the Marketplace**) and choose **Download**. Or, in Home Assistant: **Settings → Marketplace**, search for **Week Aqua**, open it and choose **Download**. The setup opens by itself; no restart needed.

### HACS (Home Assistant 2026.10 and older)

1. In HACS, search for **Week Aqua** (it's in the HACS default list; no custom repository needed).
2. Open it, choose **Download**, and restart Home Assistant.

When you update Home Assistant to 2026.11 or newer, the integration moves to the Marketplace by itself.

### Manual

Copy `custom_components/weekaqua` into your Home Assistant `config/custom_components/` folder and restart.
<!-- ha-marketplace:exclude-end -->

## Setup

1. Close the WEEK AQUA phone app (the light accepts only one Bluetooth connection).
2. The light should appear under **Settings → Devices & services → Discovered**. If not, click **Add integration** and search for **Week Aqua**.

**Replaced the light (or its board)?** Settings → Devices & services → Week Aqua → ⋮ → **Reconfigure**, and choose the new one. Only the Bluetooth address changes: entity IDs, presets, schedule, acclimation and your automations stay as they are.

## Good to know

- The light can't report its state, so Home Assistant shows the last values *it* sent. Changes made by the light's own schedule or the phone app aren't visible.
- Setting a color or preset overrides the light's schedule until you press one of the **Resume** buttons.
- Home Assistant disconnects 30 seconds after the last command, so the phone app can still be used in between.
- Saving the schedule, fades, power limit, modes or acclimation under **Configure** takes effect at once, without restarting the integration (a running sunrise or sunset isn't interrupted). Presets, CO₂ settings and the slider/number choice still reload it.

## Power limit

Like the app's *Total power* slider, the integration keeps the light's total power at or below 100 %. Each channel counts differently at full: R 39 %, G 41 %, B 53 %, UV 11 % — so all four at 100 % would be 144 %, which the light isn't designed for.

- Colors, presets, schedules and fades above 100 % are scaled down proportionally (same color, slightly dimmer); the log says when this happens.
- A single channel slider refuses a change that would exceed 100 %, like the app. Lowering is always allowed.
- Custom presets above 100 % can't be saved.
- The **Power** sensor shows the current total power.
- **Configure → Light settings → Power limit** can turn it off. Only do this if you know your light can handle it.

## Your own presets

Under **Settings → Devices & services → Week Aqua → Configure → Presets**:

- **Add a preset**: the values start at what the light shows now, so the easiest way is to set the light up on the device page first, then save it with a name. Leave *Fan* empty if the preset shouldn't change the fan.
- **Edit a preset**: pick a preset (the list shows its channels, fan and total power), then either change its values or name in the form (schedule steps follow a renamed preset; tick **Show on the light now** to see the result), or **load it onto the light**, adjust it live on the device page while the **Power** sensor shows the total, and **save what the light shows** back into the preset.
- The forms show how far each channel can go up before the power limit. If you go over it anyway, you can scale all channels down to 100 % or go back.
- **Remove presets**: pick the ones to delete.

Your presets appear at the top of the **Preset** picker (most recently used first) and as light effects (`effect: My Reef`), including with `transition`.

## Built-in schedule

Under **Configure → Schedule → Add or update a step**, choose when (a fixed time, or relative to **sunrise** or **sunset**, e.g. sunset −30 min, recalculated daily from your Home Assistant location), a preset (or *Off*), a brightness, a fade duration and the days. **On** steps start fading in at their time; **Off** steps are fully off at their time, with the fade starting earlier, so the light period runs from the On time to the Off time. Each step can also use its own fade curve and smoothness instead of the general fade settings. Saving a step at an existing time replaces it. Example photoperiod:

| Time | Preset | Fade | Days |
|---|---|---|---|
| 08:00 | Nature 80 % | 45 min | every day |
| 13:00 | White 100 % | 30 min | every day |
| 21:00 | Off | 60 min | every day |

- Sensors **All steps**, **Current step** and **Next step** show the schedule on the device page, including the actual channel values of On steps (`channels` attribute). The **Step channels** sensor shows those values directly: the current On step's channels (or the next one's at night), with acclimation, the CO₂ fallback and the power limit applied. The step sensors' icons show what a step does: sunrise (on after off), palette (color change while on) or sunset (off).
- With `info` logging (see Troubleshooting), every step logs what it does: preset and channel values, fan, fade duration, curve, smoothness, number of steps and the time between them.
- The **Schedule** switch pauses it. Turning it back on puts the light where the schedule should be right now (continuing a fade in progress).
- After a Home Assistant restart the light is also brought back in line with the schedule.
- Manual changes (sliders, presets, the light) stop a running fade and stay until the next step runs. **Back to schedule** returns to the schedule right away, continuing an interrupted fade.
- If the light can't be reached when a step runs (e.g. the phone app is connected), the step is retried every 30 s for up to 10 minutes. Every step is written to the log.
- For steps tied to the real sunrise/sunset, use automations (below).
- **Siesta** (a midday pause): add an Off step and a later On step, e.g. Off at 17:30 and On at 18:30, each with a short fade. Acclimation leaves the siesta alone, and CO₂ control pauses CO₂ during it (see CO₂ control). A siesta mainly helps tanks *without* CO₂ injection; in a CO₂-injected tank it isn't needed.

To let the integration (not the light) control timing, set the light's own schedule (app → *Mode* tab) to 00:00–23:59 with no ramp and press **Resume simple schedule** once.

## Acclimation

For a new tank, new plants or new livestock, **Configure → Acclimation** brings the light up slowly:

- **Brightness** starts at a share of your schedule's brightness (e.g. 60 %) and rises by a step (e.g. 10 %) at each interval (e.g. 7 days).
- **Light period** starts shorter (the Off step that ends the day runs e.g. 2 h earlier, never before the previous step's fade has ended; a siesta's Off step isn't moved) and gets longer by a step (e.g. 30 min) at each interval.
- **Hold back UV** (optional): UV starts lower and catches up, following the square of the brightness (60 % → UV 36 %), and reaches normal with everything else.
- **Faster or slower**: *Move by (days)* with the action *Move the program* skips ahead (+) or goes back (−); changing *Step every* on a running program keeps the current stage and only changes the stages from here on.
- **Configure → Acclimation** shows the plan date by date. **Go back one step** (e.g. if algae appear) repeats the previous stage for a full interval.
- **Algae check**: 3 days after each step up you're asked whether new algae appeared (notification, phone alert with Yes/No, and the panel). Answer Yes and you're asked whether to go back one stage. For automations: `weekaqua.acclimation_answer` (`answer`: yes/no).
- It stops at your normal schedule and **finishes by itself**, so it can't run away if you forget about it.
- You get a **notification** at every step. The **Acclimation** sensor shows the current level, the next step and the end date. The **Acclimation** switch pauses it (the level is held and the days don't count) and resumes it.
- **Actions** for scripts, automations and dashboard buttons: `weekaqua.acclimation_shift` (`days`: + forward, − back), `weekaqua.acclimation_pause`, `weekaqua.acclimation_resume`. They take effect at once without reloading the integration. With one Week Aqua light no target is needed; otherwise pass `config_entry_id` or `device_id`.

## CO₂ interlock

For CO₂-injected tanks, **Configure → CO₂** keeps the plants from getting full light without CO₂. Choose the entity that switches your CO₂ (e.g. the solenoid's smart plug), a **lead time** and a **fallback brightness**:

- If CO₂ hasn't been on for the lead time when an On step runs, or turns off or becomes unavailable while the light is on, the light is held at the fallback brightness (a share of the step's brightness) and you get a notification.
- When CO₂ has been on for the lead time, the light comes back up by itself over a few minutes.
- The **CO₂ ready** sensor shows whether CO₂ is ready, and why not.

The interlock only checks that the plug is on, not how much CO₂ is in the water (use a drop checker for that) and only ever lowers the light.

### CO₂ control (optional)

The same screen can also **switch the CO₂ plug** from the light schedule: on a set time before the day's first On step, off a set time before the last Off step (the time the light is fully off), never longer than a daily maximum. Every minute, CO₂ is switched off if it's on outside that window, e.g. at night, with the schedule switched off, or turned on by hand. The **CO₂ schedule** sensor shows today's window, and the CO₂ switches also appear in **All steps** and **Next step**.

**Siesta**: plants use no CO₂ in the dark, so CO₂ that keeps flowing during a siesta builds up and can harm fish. By default CO₂ control switches CO₂ **off when the siesta's fade starts** and back on a set time (30 min by default) before the light comes back. Because CO₂ was only paused, the interlock then waits that time instead of its full lead time, so the light comes back at full brightness. *CO₂ during a siesta → Keep CO₂ on* turns this off.

⚠️ **CO₂ left on without light can kill fish**, and Home Assistant can only switch the plug while it's running. Before enabling CO₂ control, set a **backstop in the plug itself**, e.g. an off-only schedule in the plug's own app shortly after the CO₂ off time (Sonoff/eWeLink: *Schedule*), or auto-off. Also set the plug's power-on state to *Off*. CO₂ isn't switched off when Home Assistant restarts, so CO₂ doesn't drop out (and the interlock doesn't dim the light) after every restart.

## Maintenance, photo and feeding modes

**Feeding mode** (the **Feeding** switch, or **Feed** on the panel) switches the filter off for 5 minutes so the food isn't sucked in, leaves the light as it is (or shows a preset of your choice), then switches the filter back on by itself. Its light, duration and what it switches off are set in the same place as the other modes.

### Maintenance and photo modes

The **Maintenance mode** and **Photo mode** switches show a preset for a set time, skipping schedule steps, then go back to the schedule by themselves: maintenance mode fades back over a minute, photo mode goes back at once (in the middle of a sunrise or sunset, straight to where it is now). Choose each mode's light and duration under **Configure → Maintenance and photo modes**; photo mode can also use its own R/G/B/UV levels (*Own levels below*). Both modes fade into their light over a set time (*Maintenance: ramp*, *Photo: ramp*: 20 s by default, 0 = at once).

Each mode can also **switch the filter and CO₂ off** (choose the filter's switch or smart plug there too; CO₂ needs CO₂ control under Configure → CO₂):

- Turning a mode off by hand, or pressing **Back to schedule**, switches the filter back on, and CO₂ too if it's inside its working hours.
- Photo mode always switches them back on when it ends, also by itself.
- When **maintenance mode ends by itself**, the filter and CO₂ **stay off** (e.g. the filter is still open) and you get a notification. Press **Back to schedule** to switch them back on. Until then, CO₂ control won't switch CO₂ on, not even when the next day's CO₂ hours start.
- While they stay off, you're reminded again every 30 minutes (Configure → **Alerts**; 0 = only once).
- A mode and the equipment it switched off are remembered through restarts and reloads: a mode continues until its end time, and after a restart you're reminded if the filter or CO₂ is still off.
- A filter that was already off when the mode started isn't switched on afterwards.
- After CO₂ comes back on, the CO₂ interlock keeps the light at its fallback brightness for the lead time, as usual.

## Tank care

Under **Configure → Tank care**:

- **Water temperature safety**: choose your water temperature sensor. Above 29 °C (adjustable) the light is held at 50 % of the schedule, because lights add heat, and you're told; below 28 °C it goes back to normal. It only ever lowers the light; an unknown or unavailable sensor changes nothing. The **Water too hot** sensor shows it.
- **Water change reminders and history**: after each water change, press **Record water change** on the panel (pick the date and how much water you changed, in %) or the **Water changed** button on the device page (today, no amount). Once 7 days have passed (adjustable, 0 = off), a reminder comes every morning at 10:00 until the next one. **Last water change** shows the date, the days since, when the next is due, and the history: recent changes with their amounts, the average interval and how much was changed in the last 30 days. **Recent water changes** on the panel lists them with Remove; earlier changes can be filled in with an earlier date. For automations: `weekaqua.record_water_change` (optional `date`, `percent`) and `weekaqua.remove_water_change` (`date`).
- **Tank & equipment**: on the Week Aqua panel, **Tank & equipment** keeps the tank's volume, size, setup date, substrate and notes, its equipment (kind, model, install date; for a CO₂ system also the canister size and diffuser type) and its livestock (fish, shrimp, snails… with count and date added). Link equipment to its switch or sensor to see its live state; the filter, CO₂ plug and water temperature sensor from Configure are shown automatically. Give equipment a service interval (e.g. filter every 30 days) and press **Serviced** after each service: when it's due, a reminder comes every morning. Due reminders (water change and service) can be snoozed for 3 hours or until tomorrow, on the panel or with the buttons on the phone alert (`weekaqua.snooze_reminder`). With the volume set, water changes show litres too. The **Tank** sensor has it all as attributes; actions: `weekaqua.set_tank_info`, `weekaqua.set_equipment`, `weekaqua.remove_equipment`, `weekaqua.equipment_serviced`, `weekaqua.set_livestock`, `weekaqua.remove_livestock`.

## Alerts

Under **Configure → Alerts**, choose where important warnings also go, e.g. `notify.mobile_app_<your phone>` (the Home Assistant app). Alerts are sent when the light can't be reached or isn't seen over Bluetooth, when the filter or CO₂ is still off after maintenance mode (and again every 30 minutes, adjustable), when CO₂ control had to switch CO₂ off outside its hours, and when a plug didn't respond. Each kind replaces its previous alert on the phone. Everything also appears in Home Assistant (notifications or Settings → Repairs), with or without alerts.

## Daily light

- **Light plan**: today's planned light in *full-power hours* (1 h at 100 % total power = 1 full-power hour, 2 h at 50 % too), the light period and the peak power. Its `curve` attribute has the whole day's R/G/B/UV/power curve (every 5 min). It follows the schedule as it would run today, including fades, acclimation (and UV hold-back) and the power limit, not a CO₂ fallback.
- **Light today**: the light actually delivered so far today, with `planned_until_now` to compare. Resets at midnight.

Full-power hours are a *relative* measure for comparing days, schedules and acclimation weeks. They are not PAR or DLI, which would need a PAR meter.

The **Week Aqua panel** card (below) draws today's planned channels and power with a *now* line.

## Dashboard card: Week Aqua panel

The integration brings its own card, **Week Aqua panel**: the light and its connection, what's next and the day's timeline (with CO₂ and a siesta), the channels of the current step, Schedule / Photo / Maintenance tiles, acclimation progress with a full-power-hours chart and buttons to pause it or move it by days, today's light curve, Back to schedule, diagnostics, and a fold-out section with brightness, preset, channel and fan sliders. English and Russian, following your Home Assistant language.

Nothing to install: after updating the integration (and reloading the browser page), open your dashboard → **Edit dashboard** → **Add card** and search for **Week Aqua panel**, or add it in YAML:

```yaml
type: custom:weekaqua-panel
# name: Living room tank   # optional, default: the light's name
# device_id: ...           # only needed with more than one Week Aqua light
```

**Edit schedule** (under the day's timeline) adds, changes and removes steps at a fixed time right on the card; sun-based steps and weekdays are set under Configure → Schedule. The same is available as the actions `weekaqua.set_schedule_step` (time, preset or `off`, brightness, fade, optional days and `replace` for the step being changed) and `weekaqua.remove_schedule_step` (the step's time, or e.g. `sunset-30`).

It finds its entities by itself, whatever their entity IDs are. It looks best full width: in a Sections view, set the card's width to full under **Layout**, or put it in a view of type **Panel (single card)**.

Prefer Home Assistant's standard cards? Everything the panel shows is also in the entities: e.g. a tile card for the light, the Schedule / Maintenance / Photo / Acclimation switches, and a markdown card with **Current step**, **Next step**, **Step channels** and **All steps** (its `timeline` attribute lists each step and CO₂ switch with its kind).

## Sunrise and sunset with automations

Automations give the most flexibility (e.g. following the real sun). Use them like this:

```yaml
automation:
  - alias: Aquarium sunrise
    triggers:
      - trigger: time
        at: "08:00:00"
    actions:
      - action: light.turn_on
        target:
          entity_id: light.b3_0_l600pro_71
        data:
          effect: Nature        # any preset, or use rgbw_color / brightness
          transition: 2700      # 45 minutes

  - alias: Aquarium sunset
    triggers:
      - trigger: time
        at: "21:00:00"
    actions:
      - action: light.turn_off
        target:
          entity_id: light.b3_0_l600pro_71
        data:
          transition: 3600      # 1 hour
```

### How fades work

The **Fade** sensor shows the running fade (e.g. *Sunrise to Nature · 23 min left*) with its curve, smoothness, progress and what started it; when none runs, its details say how the last one ended.

The light can't fade on command, so the integration sends a series of small level changes. Under **Configure → Light settings → Fade smoothness and curve**:

- **Curve** – *Natural* (default) moves evenly in *perceived* brightness (gamma 2.2), so sunrises don't seem to jump up at the start and sunsets don't drop off at the end. *Linear* moves in equal steps of LED power.
- **Smoothness** – *Fine* sends a command for every level change (never more than ~0.4 % per step, at most twice a second). *Medium*, *Coarse* and *Very coarse* send at most one command every 10, 30 or 60 s.

During a fade, entity states are updated every 30 s and at the end (not every step), which keeps the recorder database small. Touching any slider, preset or the light during a fade stops it. If Home Assistant restarts mid-fade, the built-in schedule continues it after startup.

## Languages

English, Russian, German and Uzbek (Latin script): menus, forms, list choices, entity names, actions and everything the integration writes itself (sensor values, plans, notifications, errors) follow Home Assistant's language (**Settings → System → General → Language**), and so does the **Week Aqua panel** card. Log lines stay English. German and Uzbek were translated without a native speaker: corrections are welcome.

## Troubleshooting

Please report problems with the **Bug report** form under *Issues* on GitHub.

The **Connection** and **Last command** sensors (Diagnostic section of the device page) show whether commands reach the light; the light can't confirm it applied them. **Last command**'s details show the last attempted command in words and counters of delivered, failed and retried commands. If the light doesn't look like what Home Assistant shows (e.g. after using the phone app), press **Re-send current state**. If the light has been unreachable for 10 minutes, a notice appears under **Settings → Repairs** and disappears by itself once a command gets through. **Connection** also turns off when the light isn't seen over Bluetooth for a few minutes (no power, out of range, or the phone app stays connected), even if nothing was sent; after 10 minutes that gets its own Repairs notice too. For bug reports, use **⋮ → Download diagnostics** on the integration.


Enable debug logging and include the `weekaqua` log lines when opening an issue:

```yaml
logger:
  logs:
    custom_components.weekaqua: info   # or debug for even more detail
```

## Protocol

Commands are 8 bytes written to characteristic `FFF2` (service `FFF0`; older boards use `FFE1`), padded with `0x55`:

| Command | Bytes |
|---|---|
| Color | `FB F9 R G B UV 55 55` (each `00`–`EB`, `EB` = 100 %) |
| Fan | `FC XX 55 55 55 55 55 55` |
| Clock | `FF HH MM SS 55 55 55 55` (decimal digits written as hex) |
| Simple / advanced schedule | `FD F1 55…` / `FD F2 55…` |

## Icon

The integration ships its own icon (`custom_components/weekaqua/brand/`, Home Assistant 2026.3 or newer): an aquarium with the light bar on its rim, its four channels (red, green, blue, UV) shining into the water onto a plant. Source: `assets/icon.svg`. The HACS dashboard doesn't show icons of this kind yet (a HACS limitation); Home Assistant itself does.

## Development

Planned features and ideas: `BACKLOG.md`.


`CLAUDE.md` describes the protocol, the code layout and the design decisions. Tests: `python -m pip install -r requirements_test.txt`, then `python -m pytest` (Python 3.13; on Windows use WSL). Pushing a new `version` in `manifest.json` to `main` runs the tests and publishes the release automatically.
