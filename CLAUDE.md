# Week Aqua for Home Assistant — notes for Claude Code

Custom Home Assistant integration (`custom_components/weekaqua`) that controls a
Week Aqua L600 Pro aquarium light over Bluetooth LE, using Home Assistant's own
Bluetooth stack (a Raspberry Pi's built-in adapter in the owner's setup).
Installed by users through HACS from this repository. Owner: Flint.

## The light's protocol (reverse-engineered from the WEEK AQUA Android app 3.0.28)

- Advertises service `FFF0` and a model code in the advertisement. This
  integration supports model code **5746** ("WEK" protocol): manufacturer data
  key `0x4657`, Bluetooth name `B3.0-L600pro-…`. Other model codes (5745,
  5747–5752) use *different* protocols and are not supported.
- Commands are written to characteristic **`FFF2`** (write without response) on
  B3.0 boards; older boards use `FFE1`. 8 bytes, padded with `0x55`. No checksum,
  no encryption, no responses — the light's state **cannot be read back**.

| Command | Bytes |
|---|---|
| Channels | `FB F9 R G B UV 55 55` — each `00`–`EB` (235 = 100 %) |
| Fan | `FC XX 55 55 55 55 55 55` (`00`–`EB`) |
| Clock | `FF HH MM SS 55 55 55 55` — decimal digits written as hex (14:30 → `14 30`) |
| Light's own simple schedule | `FD F1 55…` |
| Light's own advanced schedule | `FD F2 55…` |

- The light accepts **one** Bluetooth connection at a time. The integration
  connects on demand and disconnects 30 s after the last command so the phone
  app can still connect.
- The app's 12 presets (names and raw levels) are in `const.py` → `PRESETS`.
- **Power limit**: the app computes total power = 0.39·R + 0.41·G + 0.53·B +
  0.11·UV (each as a fraction of 235) and never allows more than 100 %. All four
  channels at 100 % would be 144 %. The app's own *Gorgeous* preset is 101.8 %
  and is sent unchanged by the app, so app presets are exempt here too.
- The owner sets the light's *own* schedule (in the app) to 00:00–23:59 with no
  ramp, so this integration controls all timing.

## Code layout

| File | What it does |
|---|---|
| `const.py` | Protocol constants, command builders, presets, power formula, option keys |
| `device.py` | `WeekAquaDevice`: BLE connection, channel state (`levels`, `target`), fades, fan, presets, power limit, listeners |
| `schedule.py` | `WeekAquaScheduler`: schedule steps from options, firing, retries, startup catch-up, log text |
| `acclimation.py` | Acclimation program: ramps brightness and light period up to the normal schedule, then finishes; progress in a `Store`, notifications; algae check-in 3 days into each stage (`state["question"]` algae → step_back, answered by `async_answer`: action, panel, phone buttons) |
| `co2.py` | CO₂ interlock: watches the CO₂ plug entity, ready after the lead time, fallback factor; treats a plug already on at HA start as ready |
| `co2_control.py` | Optional CO₂ control: plug on before the first On step, off before the last Off step, daily maximum, per-minute watchdog switching it off outside the window |
| `tank.py` | Tank care: water temperature safety (a brightness factor while too hot, with hysteresis) and water change reminders and history (`water_changes` = (date, percent) list in a Store, one per day; stats in the Last water change sensor's attributes; record/remove actions in services.py; reminder every morning when due); tank details (`info`) and equipment list (`equipment`, ids, optional linked entity and service interval with morning reminders; CO₂ systems: canister size/unit, diffuser) and livestock list (`livestock`) in the same Store, shown by the Tank sensor and the panel's Tank & equipment section; reminders (`_remind(key)`, key `water` / `service_<id>`) can be snoozed (`snoozed` in the Store, a timer reminds again when it ends) |
| `lightplan.py` | Simulates the day minute by minute (fades, curves, acclimation, UV hold-back, power limit) for the Light plan sensor; full-power hours = integral of total power |
| `binary_sensor.py` | Connection, CO₂ ready |
| `diagnostics.py` | Download diagnostics |
| `light.py` | RGBW light (white = UV), transitions, presets as effects |
| `number.py` | Sliders 1. R / 2. G / 3. B / 4. UV / 5. Fan (Configuration section, slider or box) |
| `select.py` | Preset picker (own presets first, most recently used on top) |
| `button.py` | Sync clock, resume the light's own simple/advanced schedule |
| `switch.py` | Schedule on/off |
| `sensor.py` | Power, Next step, Current step, All steps, Last water change, Tank |
| `config_flow.py` | Bluetooth discovery + the **Configure** menu (options flow) |
| `strings.json` + `translations/en.json` | UI texts — **keep both identical** |
| `texts.py` | Texts the integration writes itself (sensor values, plans, notifications, errors) in every language, chosen from `hass.config.language` at setup; use `t("key", ...)`, `day_name()`, `format_date()`. Tests check all languages have the same keys and placeholders. Log messages stay English |
| `translations/ru.json`, `de.json`, `uz.json` | Russian, German, Uzbek (Latin): same keys and `{placeholders}` as English, no `<` `>` (tests enforce it); add every new text to each, also in `texts.py` and the panel's `I18N` table. Add every new text here too. List choices use `translation_key` with a `selector` section (option keys: lowercase letters, digits, `_`/`-`, not starting or ending with `_`; smoothness is offered as fine/medium/coarse/very_coarse and stored as seconds). List options can't contain changing values: put those in description placeholders. The panel card's texts are in its own EN/RU table in `frontend/weekaqua-panel.js` |
| `frontend/weekaqua-panel.js` | The **Week Aqua panel** card (`custom:weekaqua-panel`), plain JS without a build step. Served at `/weekaqua/weekaqua-panel.js` and loaded via `add_extra_js_url` in `async_setup` (`after_dependencies`: frontend, http; skipped when they aren't loaded, e.g. in tests). Finds entities from `hass.entities` by platform + `translation_key` (never by ID), redraws only when its own states change, texts in its own EN/RU table. It re-defines itself for 60 s after loading: it loads before the frontend starts, and Firefox's scoped-registry polyfill then replaces `window.customElements`, dropping it (each define uses a new subclass). Uses the `timeline` / `stages` / `schedule` attributes, not translated text. Its **Edit schedule** section calls the `set_schedule_step` / `remove_schedule_step` actions (services.py), which save `options["schedule"]` like Configure and apply without a reload (schedule is in `LIVE_OPTIONS`) |
| `brand/icon.png`, `brand/icon@2x.png` | Integration icon (256 / 512 px), rendered from `assets/icon.svg` |

## Design decisions to keep

- Fades are done by the integration (the light can't fade on command): steps
  follow the clock; *Natural* curve = gamma 2.2 in perceived brightness;
  *smoothness* = shortest time between commands; entity states update at most
  every 30 s during a fade (recorder database size). Any manual change cancels
  a fade. A fade retries its final level if the last steps failed.
- Step timing: On steps start fading in at their time; Off steps are fully off at their time (fade starts `fade` minutes earlier, shortened if it would overlap the previous step's fade). `Scheduler.effective_time` = target time (with acclimation), `run_window`/`run_time`/`run_fade` = when and how long it actually runs.
- Sun-based steps: options store `anchor` (sunrise/sunset) + `offset` and no `time`; `Scheduler.config_steps` keeps them as configured, `Scheduler.steps` has today's resolved `time` (re-resolved at midnight). Identify steps with `step_key()` (time, or e.g. `sunset-30`), never by `time` alone.
- Schedule steps are keyed by time (saving the same time replaces a step).
  Failed steps retry every 30 s for 10 min. After HA starts, the light is put
  where the schedule says (continuing a fade). Not on reloads.
- Options (presets, schedule, settings) live in the config entry's `options`. Saving applies `LIVE_OPTIONS` (schedule, fades, power limit, modes, filter, acclimation) in place (`_async_options_updated` compares with `device.applied_options`); anything else (presets, CO₂, input mode) reloads the entry. Add a key to `LIVE_OPTIONS` only if everything that reads it picks up the new value without a reload.
- Entity unique IDs and the device identifier are built from `device.unique_base` (the config entry's unique ID = the address the light was added with), not the current address: **Reconfigure** only changes `data["address"]`. Saved state keyed per light uses `unique_base` too. Entity icons are in `icons.json` (only the step sensors compute theirs).
- Brightness factors multiply: step brightness × acclimation × CO₂ fallback × too-hot factor. The CO₂ interlock, the temperature safety and acclimation only ever lower the light; `include_co2=False` leaves out both momentary factors (CO₂, temperature). Maintenance/photo mode (`Scheduler.override`) skips steps and goes back to the schedule when it ends (maintenance fades over a minute; photo at once, jumping into a running fade via `lightplan.plan_minutes`). Photo mode may use own levels (`preset` = `CUSTOM_LEVELS` + `levels`); feeding mode may keep the light (`KEEP_LIGHT`). Modes in `RESTORE_ON_END` (photo, feeding) switch held equipment back on when they end by themselves; maintenance doesn't.
- Modes can switch the filter (`filter_entity` option) and CO₂ (only with CO₂ control) off; `Scheduler.held` remembers what a mode switched off. Back on (CO₂ only inside its window) when a mode is ended by hand, by Back to schedule, or when photo mode ends; when maintenance mode ends by itself they stay off (notification) until Back to schedule — the owner's choice (filter may still be open). While CO₂ is held, CO₂ control must not switch it on (window start, catch-up). Equipment that was already off isn't switched on afterwards. The mode (`override`) and `held` are saved in a Store (`weekaqua.modes.<address>`) on every change and restored at setup (`async_load_modes`, before CO₂ control catches up); `async_resume_modes` re-arms the timer, ends a mode whose time ran out (as if it ended by itself), and after a restart re-sends the mode's light and reminds about held equipment.
- Alerts: `device.alert(tag, title, message, actions=None)` sends to the notify action in `options["alerts"]["notify"]` (none by default) with `data.tag` so the phone replaces older alerts of the same kind; it never raises. Use it only for warnings that need action. `actions` are phone buttons; their ids are `WEEKAQUA|<unique_base>|<key>|<what>`, handled from the `mobile_app_notification_action` event (tank.py: later/tomorrow/done; acclimation.py: yes/no). `Scheduler._arm_held_reminder()` repeats the held-equipment reminder every `held_reminder` minutes while `held` is set and no mode runs.
- Presence: `device.start_tracking()` follows Home Assistant's Bluetooth advertisements (`async_track_unavailable` / `async_register_callback`, plus a 5-minute check at start). Not seen = **Connection** off; a Repairs issue `not_seen_<address>` after 10 more minutes; both clear on the next advertisement. Tests drive it with the `bluetooth_tracking` fixture in `conftest.py`.
- CO₂ control safety: CO₂ may only be on inside the day's window (watchdog every minute switches it off otherwise, incl. schedule off). It must never be switched off on restart/reload (would cut CO₂ and make the interlock dim the light). The Configure form requires confirming a backstop in the plug itself. With control disabled, nothing CO₂-control-related may run.
- The power limit applies to everything, app presets included (no exemptions). Single channel sliders refuse changes above the power limit (like the app);
  everything else scales down proportionally. Lowering is always allowed.
- Siesta = an Off step with an On step later on one of its days (`Scheduler.is_siesta_off`). Acclimation moves only the day's final Off step earlier, never a siesta's. CO₂ control (`siesta` = "off", default) pauses CO₂ from the siesta Off step's run time until `siesta_on_before` min before the next On step (`CO2Control.pauses()`/`intervals()`; `window()` stays the overall day span); switching it back on calls `CO2Interlock.short_lead()` so the interlock needs only that time.
- Acclimation never goes beyond the normal schedule (brightness ≤ 100 % of each step, Off steps only ever earlier, never before the previous step's fade ends) and always finishes by itself. Keep it that way.
- Never change entity `unique_id`s (users' entity IDs and automations depend on
  them). Device manufacturer stays "Week Aqua".
- `async_at_started` and similar callbacks must be `async def` or `@callback`
  functions — a plain lambda runs in a thread (this was a real bug, see
  `test_startup_catch_up`).

## Tests

```
python -m pip install -r requirements_test.txt   # Python 3.13
python -m pytest
```

`requirements_test.txt` also pins the requirements of HA's `bluetooth`,
`bluetooth_adapters` and `usb` components (the test package doesn't include
them). When bumping `pytest-homeassistant-custom-component`, update those pins
from the new HA version's `components/<name>/manifest.json`.

Home Assistant's test tools are made for Linux/macOS; on Windows run them in WSL
(`wsl`, then the commands above) if they won't install natively. GitHub Actions
also runs them on every push (`.github/workflows/release.yml`).

Test notes: the `client` fixture fakes `asyncio.sleep` (also inside `block_till_done`), so state-change events need `await let_loop_run()` to be delivered. `conftest.py` mocks the setup of HA's bluetooth/bluetooth_adapters/usb components (they depend on the machine and broke when GitHub's runner image changed); CI is pinned to `ubuntu-24.04`. Tests fake the Bluetooth client (`fake_client`) and check the exact
bytes sent. Patching `asyncio.sleep` in `device` patches it globally — only
freeze long waits. Fake clocks via `loop.time` must not be active while waiting
for HA's own time triggers.

## Dashboard card

The only card is the **Week Aqua panel** (`custom_components/weekaqua/frontend/weekaqua-panel.js`, see Code layout); the YAML/Jinja dashboard cards were removed in 0.12.0b3. It reads structured attributes (`timeline`, `stages`, `levels`, …) rather than translated sensor text, so wording changes don't break it; when you add, rename or remove an entity or such an attribute, update the card's `KEYS` and texts. `tests/test_weekaqua.py` checks that it's served and registered and that it parses (`node --check`, when Node.js is installed). No Node.js build step: keep it one plain JS file.

## Backlog

`BACKLOG.md` lists planned features, items waiting for a decision, and ideas. When an item ships, remove it there and describe it in `CHANGELOG.md`. Items under "Waiting for a decision" need the owner's answer first.

## Versions and releases

Semantic versioning: MAJOR.MINOR.PATCH (patch = fixes and small adjustments,
minor = new features, major = breaking changes for existing users, e.g. entity
IDs or option formats). Still 0.x: go to 1.0.0 once the owner says it has
proven itself in daily use.

Changes are tested by the owner as **betas** before a real release:

1. Make the change, add or adjust tests, run `python -m pytest`.
2. Add a section for the new version at the top of `CHANGELOG.md`
   (`## 0.9.2b1`, then short bullet points of the user-visible changes). The
   release workflow puts that section into the release notes, which Home
   Assistant shows in the update dialog, plus a full-changelog link. For a
   final release (e.g. `## 0.9.2`), summarise all of its betas in one section.
3. Set `version` in `custom_components/weekaqua/manifest.json` to the next
   version with a beta suffix, e.g. `0.9.1b1` (next beta of the same version:
   `0.9.1b2`). Push to `main`. The workflow runs the tests and publishes a
   **pre-release** `v0.9.1b1`; HACS only shows it with "Show beta versions".
4. The owner installs it (HACS → Week Aqua → Redownload → Show beta versions)
   and tests it.
5. When the owner approves, set the version to `0.9.1` (no suffix) and push:
   that becomes the normal release everyone gets.

**Never use a pre-release number above 9** (b10, rc10): GitHub lists releases by name, character by character, and HACS follows that order, so b10 sorts before b2. After b9 go to rc1 ("r" sorts after "b"), or to the next patch version. The release workflow refuses two-digit numbers.

Several changes can be collected in one beta. Commits without a version change
are not released. Update `README.md` when users see a difference. Never push
with failing tests. Don't create releases by hand.
