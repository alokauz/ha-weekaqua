# Changelog

Key changes in each version. Betas (e.g. 0.9.1b1) are pre-releases for testing.

## 0.14.0b1

- **Snooze reminders**: a due water change or equipment service reminder can wait **3 hours** or until **tomorrow** morning: buttons on the Week Aqua panel, and on the phone alert (with **Done** too, which records the water change or service). When the snooze ends, the reminder comes again if it's still due. New action **`weekaqua.snooze_reminder`**; **Last water change** and the Tank sensor's equipment show `snoozed_until`. Home Assistant's own notification can't have buttons: it now points to the panel.
- **Algae check during acclimation**: 3 days after the light goes up a stage, you're asked whether new algae appeared (notification, phone alert with Yes/No, the panel). Yes asks whether to go back one stage; Yes again goes back and stays there a full interval. New action **`weekaqua.acclimation_answer`**; the Acclimation sensor shows the pending `question`.

## 0.13.0

Everything since 0.12.0 (betas 0.12.1b1 and 0.13.0b1–b9). Week Aqua is now in the HACS default list: search for it, no custom repository needed.

**Safety**
- Maintenance and photo modes survive restarts and reloads, including the filter and CO₂ they switched off (you're reminded after a restart, and **Back to schedule** still switches them back on).
- A light that isn't seen over Bluetooth turns **Connection** off within minutes; after 10 minutes a notice appears under Settings → Repairs. Both clear by themselves.
- **Water temperature safety** (Configure → Tank care): above 29 °C the light is held at 50 % until the water is below 28 °C again (adjustable). New **Water too hot** sensor.
- **Alerts to your phone** (Configure → Alerts): the light can't be reached, filter or CO₂ still off after maintenance mode (repeated every 30 minutes by default), CO₂ switched off outside its hours, a plug didn't respond, water too hot, water change or equipment service due.

**New features**
- **Feeding mode**: a **Feeding** switch and a **Feed** tile on the panel switch the filter off for 5 minutes and back on by itself (light, duration, ramp and what it switches off under Configure).
- **Edit the schedule on the panel** (fixed-time steps: add, change, remove), with actions `weekaqua.set_schedule_step` / `weekaqua.remove_schedule_step`.
- **Water changes**: reminders after 7 days (adjustable), and a history with the amount changed (%, and litres with the tank's volume), average interval and last 30 days. **Record water change** on the panel takes any earlier date too. Actions `weekaqua.record_water_change` / `weekaqua.remove_water_change`.
- **Tank & equipment** on the panel: the tank's volume, size, setup date, substrate and notes; equipment with model, install date, CO₂ canister size and diffuser type, live status of linked entities, and service intervals with reminders; livestock with count and date added. New **Tank** sensor and actions `weekaqua.set_tank_info`, `weekaqua.set_equipment`, `weekaqua.remove_equipment`, `weekaqua.equipment_serviced`, `weekaqua.set_livestock`, `weekaqua.remove_livestock`.
- **German and Uzbek** (Latin script), besides English and Russian.

**Other changes**
- Saving the schedule, fades, power limit, modes or acclimation under Configure takes effect without reloading the integration, so a running sunrise or sunset carries on.
- **Reconfigure** moves the integration to a replaced light or board at a new Bluetooth address; entity IDs, settings and automations stay.
- Entity icons from `icons.json`.
- **Needs Home Assistant 2026.2 or newer** (the oldest version it's tested with); HACS now says so instead of installing it on older versions, where it would fail.

## 0.13.0b9

- **Livestock** in Tank & equipment: fish, shrimp, snails and others with count, date added and notes (**Add livestock**, Edit, Remove). New actions **`weekaqua.set_livestock`** and **`weekaqua.remove_livestock`**; the Tank sensor has a `livestock` attribute.
- **CO₂ system details**: canister size (kg or litres) and diffuser type (inline, reactor, in-tank) for equipment of the kind CO₂ system.
- New equipment kind **Lily pipe**.
- Dates in Tank & equipment (setup date, install dates, date added) are shown as dd.mm.yyyy.

## 0.13.0b8

- **Tank & equipment** on the Week Aqua panel: the tank's volume, size, setup date (its age), substrate and notes, and a list of equipment (filter, heater, CO₂ system, pump…) with model and install date. **Edit tank details** and **Add equipment** fill them in; each item has Edit and Remove.
- **Live status**: equipment linked to an entity shows its current state (on/off, temperature…); the filter, CO₂ plug and water temperature sensor set in Configure are shown too.
- **Service reminders**: give equipment a service interval (e.g. clean the filter every 30 days) and press **Serviced** after each service. When it's due, the panel says so and a reminder comes every morning at 10:00 (and to your phone with Configure → Alerts).
- With the tank's volume set, water changes also show litres.
- New **Tank** sensor (the volume, with the details and equipment as attributes) and actions **`weekaqua.set_tank_info`**, **`weekaqua.set_equipment`**, **`weekaqua.remove_equipment`**, **`weekaqua.equipment_serviced`**.

## 0.13.0b7

- **Water change history**: every water change is kept, with how much water was changed (%, optional). On the panel, **Record water change** asks for the date (today, or an earlier day to fill in past changes) and the amount (the last one used is filled in); **Recent water changes** lists them with Remove. The panel and **Last water change** show the average interval, the amount of the last change and how much was changed in the last 30 days (attributes `history`, `last_percent`, `average_interval`, `average_percent`, `count_30_days`, `percent_30_days`, `total`).
- New actions **`weekaqua.record_water_change`** (date, amount) and **`weekaqua.remove_water_change`**. Recording a day again changes its amount. The **Water changed** button still records today.

## 0.13.0b6

- **German and Uzbek** (Latin script): menus, forms, entity names, actions, notifications, everything the integration writes itself and the Week Aqua panel follow Home Assistant's language. Corrections from native speakers are welcome (GitHub issues or pull requests).

## 0.13.0b5

- **Edit the schedule on the panel**: **Edit schedule** (under the day's timeline) lists the steps with Edit and Remove (asks once more before removing), and adds or changes steps at a fixed time: time, preset or Off, brightness and fade. Changes take effect at once. Sun-based steps and weekdays stay under Configure → Schedule (they're kept when you edit).
- New actions **`weekaqua.set_schedule_step`** and **`weekaqua.remove_schedule_step`** for scripts and automations; **All steps** has a `schedule` attribute with the steps as configured.

## 0.13.0b4

- **Water temperature safety** (Configure → Tank care): choose your water temperature sensor; above 29 °C the light is held at 50 % of the schedule (lights add heat) and you're told (also on the phone, with Alerts), until the water is below 28 °C again. Only ever lowers the light, like the CO₂ interlock; an unknown sensor changes nothing. New **Water too hot** sensor.
- **Water change reminders**: press the new **Water changed** button (or **Done** on the panel) after each water change; once 7 days have passed (adjustable, 0 = off), you're reminded every morning at 10:00. New **Last water change** sensor with `days_since`, `next_due` and `due`.
- The panel shows a too-hot warning and the water change line with its button.

## 0.13.0b3

- **Feeding mode**: a **Feeding** switch (and a **Feed** tile on the panel) switches the filter off for 5 minutes, leaves the light as it is (or shows a preset), then switches the filter back on by itself — also after a restart in between. Set its light, duration, ramp and what it switches off under Configure → Maintenance, photo and feeding modes (the filter switch is set there too). It replaces a feeding script or automation of your own.

## 0.13.0b2

- **Alerts to your phone** (Configure → Alerts): important warnings also go to a notify action, e.g. the Home Assistant app on your phone. The light can't be reached or isn't seen over Bluetooth; the filter or CO₂ is still off after maintenance mode (also after a restart); CO₂ control had to switch CO₂ off outside its hours; a plug didn't respond. Each kind replaces its previous alert on the phone instead of piling up. Off until you choose a target.
- **Repeated reminder** while the filter or CO₂ stays off after maintenance mode: every 30 minutes by default (Configure → Alerts, 0 = only once), until you press Back to schedule.

## 0.13.0b1

- **Fewer reloads**: saving the schedule, fade settings, power limit, maintenance/photo modes or acclimation under Configure now takes effect without restarting the integration, so a running sunrise or sunset carries on. Presets, CO₂ settings and the slider/number choice still reload it.
- **Reconfigure** (Settings → Devices & services → Week Aqua → ⋮ → Reconfigure): use the integration with a replaced light (or board) at a new Bluetooth address. Entity IDs, settings, schedule, acclimation and automations stay as they are.
- Entity icons come from `icons.json` (Home Assistant's way); the Schedule and Acclimation switches show a different icon when off.

## 0.12.1b1

- **Maintenance and photo modes survive restarts and reloads**: a mode that is on continues until its end time (after a restart its light is sent again), and one whose time ran out while Home Assistant was down ends the usual way. The filter and CO₂ a mode switched off are remembered too: after a restart you're reminded that they're still off, and **Back to schedule** still switches them back on. Before, a restart forgot them, with no reminder.
- **A light that isn't seen over Bluetooth** (no power, out of range, or the phone app stays connected) now turns **Connection** off within a few minutes, without waiting for the next command; after 10 minutes a notice appears under Settings → Repairs. Both clear by themselves when the light is seen again. **Connection** shows `seen_over_bluetooth` and `not_seen_since`.

## 0.12.0

Everything since 0.11.0 (the 0.12.0 betas), now as a normal release.

- **Week Aqua panel**: a dashboard card that comes with the integration. Add it with **Add card → Week Aqua panel** (`type: custom:weekaqua-panel`), no separate install. It finds its own entities whatever their IDs, redraws only when the light's entities change, and is in English and Russian: light and brightness, presets, schedule timeline (incl. siesta and CO₂ switches), step channels, today's light plan, acclimation with its stages, modes, fan and channel sliders, and connection details.
- **All steps** has a `timeline` attribute and **Acclimation** has `stages` and `stage_index`, for cards.
- **Marketplace**: the README has an *Open in the Marketplace* button and install steps for the Marketplace (Home Assistant 2026.11 and newer) and HACS (2026.10 and older); the HACS check passes without exceptions, using the integration's own `brand/` icon.

**⚠️ When upgrading from 0.11.0:**
- The YAML dashboard cards (`dashboard/` folder, incl. the ApexCharts chart and the `make-*.jinja` generators) are removed; the Week Aqua panel replaces them. Cards you already added keep working, but won't get updates.
- If you used the hand-installed `custom:week-aqua-panel-v2` card: change the card's type to `custom:weekaqua-panel` and remove its resource (Settings → Dashboards → ⋮ → Resources).

## 0.12.0b3

- The YAML dashboard cards and their generators (`dashboard/` folder: the standard-cards card, the ApexCharts chart, their Russian versions and `make-*.jinja`) are removed: the **Week Aqua panel** replaces them. Cards you already added to a dashboard keep working (they're in your dashboard, not loaded from here), but they won't get updates.

## 0.12.0b2

- **Week Aqua panel** now also appears in Firefox ("Custom element doesn't exist: weekaqua-panel"): the card loads before the frontend has started, and Firefox's element registry is replaced at that point, which dropped the card. It now defines itself again when that happens.

## 0.12.0b1

- **Week Aqua panel**, a dashboard card that comes with the integration: add it with **Add card → Week Aqua panel** (`type: custom:weekaqua-panel`), no separate install. It finds its own entities whatever their IDs, redraws only when the light's entities change, and is in English and Russian. Compared with the earlier hand-installed version: a fan slider, the timeline uses the integration's step kinds (works in every language, shows a siesta), "CO₂ plug unavailable" instead of "warming up", notices disappear by themselves, the Schedule tile says that switching it off also stops CO₂, and the acclimation chart uses your real stages.
- **All steps** has a `timeline` attribute (time, kind, text of each light step and CO₂ switch), and **Acclimation** has `stages` (start date, brightness and how much shorter the light period is, per stage) and `stage_index`, for cards.
- If you used the hand-installed `custom:week-aqua-panel-v2` card: change the card's type to `custom:weekaqua-panel` and remove its resource (Settings → Dashboards → ⋮ → Resources).

## 0.11.0

Everything since 0.9.0 (the 0.10.0 and 0.11.0 betas), now as a normal release.

**⚠️ When upgrading from 0.9.0:** Off steps with a fade now **end** at their time (`22:00 · Off · fade 60 min` = fully off at 22:00, the sunset starts at 21:00). Move such Off steps later by their fade time to keep your old timing.

**Schedule and light**
- Schedule steps at a fixed time or **relative to sunrise/sunset** (e.g. sunset −30 min). **Siesta** (an Off step followed by an On step the same day) is supported.
- **Back to schedule** button (continues an interrupted fade), **Re-send current state** button.
- Presets: **edit** (incl. renaming, loading onto the light and saving what the light shows), headroom per channel, and a choice to scale down when over the power limit. The app's *Gorgeous* preset now also stays within the limit.
- **Maintenance** and **photo modes**: a light for a set time, fading in (20 s by default), then back to the schedule (photo mode at once). They can switch the **filter** and **CO₂** off; when maintenance mode ends by itself they stay off until **Back to schedule**. Photo mode can use its own R/G/B/UV levels.

**Acclimation** for new tanks, plants or livestock: starts dimmer with a shorter light period and steps up to your normal schedule, then finishes by itself. Plan by date, go back one step, move by days, pause, optional UV hold-back, notifications, and actions (`weekaqua.acclimation_shift`, `_pause`, `_resume`) that work without reloading.

**CO₂**
- **Interlock**: holds the light at a fallback brightness until the CO₂ plug has been on for a lead time.
- **CO₂ control** (optional): switches the CO₂ plug from the light schedule, with a daily maximum and a watchdog; pauses CO₂ during a siesta by default. Needs a backstop in the plug itself.

**Sensors and diagnostics**
- **Current / Next / All steps** with icons and CO₂ events, **Step channels**, **Fade**, **Light plan** and **Light today** (full-power hours), **CO₂ ready**, **CO₂ schedule**, **Acclimation**.
- **Connection** and **Last command** (keep their last state through restarts), a Repairs notice when the light is unreachable, and **Download diagnostics**.

**Other**: a grouped **Configure** menu, a full **Russian** translation (incl. the integration's own texts), an integration icon, and dashboard cards (with generators that fill in your own entity IDs) plus a daily light chart.

## 0.11.0rc2

- **Siesta support**: a midday pause (an Off step followed by an On step the same day) now works with acclimation, which shortens only the end of the light day and leaves the siesta alone (before, it moved every Off step earlier, making a siesta longer and the light day shorter twice).
- **CO₂ during a siesta** (Configure → CO₂): by default CO₂ control switches CO₂ off when the siesta's fade starts and back on 30 min (adjustable) before the light comes back; the interlock then needs only that time, not its full lead. Or keep CO₂ on. The CO₂ schedule sensor, All steps and Next step show the pause.

## 0.11.0rc1

- **Maintenance mode ramp**: maintenance mode now fades into its light too, 20 s by default (Configure → Maintenance and photo modes → *Maintenance: ramp*, 0 = at once). Going back to the schedule afterwards still fades over a minute.

## 0.11.0b9

- **Photo mode ramp**: photo mode now fades into its light over a set time, 20 s by default (Configure → Maintenance and photo modes → *Photo: ramp*, 0 = at once). Going back to the schedule afterwards stays at once.

## 0.11.0b8

- **Maintenance and photo modes can switch the filter and CO₂ off** (Configure → Maintenance and photo modes: choose the filter's switch, then tick the boxes per mode; CO₂ needs CO₂ control). Turning a mode off by hand or pressing **Back to schedule** switches the filter back on, and CO₂ if it's inside its working hours; photo mode does this whenever it ends. When maintenance mode ends by itself, they stay off until you press Back to schedule, and you get a notification.
- **Photo mode can use its own R/G/B/UV levels** (*Own levels below*) instead of a preset.
- **Photo mode goes back to the schedule at once** when it ends, instead of fading over a minute (during a sunrise or sunset, straight to where it is now, then it continues).
- The mode switches show `levels`, `filter_off` and `co2_off` as attributes.

## 0.11.0b7

- **Last command** sensor keeps the time of the last delivered command and the last attempt after a restart or reload, instead of showing *unknown* until the next command. The *since start* counters still start from zero.

## 0.11.0b6

- **Acclimation actions** for scripts, automations and dashboard cards: `weekaqua.acclimation_shift` (move the running program by ± days), `weekaqua.acclimation_pause` and `weekaqua.acclimation_resume`. They work immediately, without reloading the integration (unlike Configure → Acclimation). Choose the light by config entry or device, or leave it empty if you have only one.
- **Connection** sensor keeps its last state after a restart or reload, instead of showing *unknown* until the next command.

## 0.11.0b5

- **Acclimation: move the program by days** (Configure → Acclimation → *Move by (days)* with the action *Move the program*): + skips ahead to speed it up, − goes back to slow it down. Never before day 1; moving past the end finishes it at the normal schedule. You get a notification with the new dates.
- **Changing the interval of a running program** (e.g. 7 → 14 days to slow it down) keeps the current stage; only the stages from here on get longer or shorter.

## 0.11.0b4

- **Fade** sensor: shows the running fade, e.g. `Sunrise to Nature · 23 min left`, with its start and end channel values, start and end times, duration, progress, curve, smoothness, time between steps and what started it (a schedule step, Back to schedule, the light/an automation, CO₂ interlock, a mode ending, acclimation, catch-up after a restart). When no fade runs: `No fade`, with a note about the last fade (completed or interrupted, and when).
- The dashboard cards' *Today* summary shows a **Fading** line while a fade runs.

## 0.11.0b3

- **Back to schedule** button: after a manual change (e.g. picking a preset during a sunrise, which stops the fade), puts the light where the schedule says it should be now — continuing an interrupted fade for its remaining time, otherwise fading there over a minute. Also ends maintenance/photo mode. On both dashboard cards.

## 0.11.0b2

- **Russian is complete**: besides menus and forms, all list choices (when, curve, smoothness, days, acclimation actions, …) and everything the integration writes itself — sensor values (e.g. `14:00 · Вкл · Nature 60%`), acclimation plans and dates, CO₂ reasons, notifications and error messages — follow Home Assistant's language (Settings → System → General → Language). Log lines stay English for bug reports.
- Russian dashboard cards: `dashboard/weekaqua-card.ru.yaml` and `dashboard/weekaqua-chart.ru.yaml`.
- The schedule form shows the general fade setting in its description (the list option is now simply "Use general setting"); *Edit a preset* shows the light's current values in its description.

## 0.11.0b1

- **Light plan** sensor: today's planned light in *full-power hours* (1 h at 100 % power = 1; a relative measure, not PAR/DLI), the light period and peak power, and the whole day's R/G/B/UV/power curve for charts. Follows the schedule as it runs today, incl. fades, acclimation and the power limit.
- **Light today** sensor: the light actually delivered so far today in full-power hours, with the planned amount until now for comparison. Resets at midnight, survives restarts.
- **Daily light chart**: [`dashboard/weekaqua-chart.yaml`](dashboard/weekaqua-chart.yaml) for the ApexCharts card (HACS). The main card's *Today* summary shows a **Light** line.
- **Sunrise/sunset-based schedule steps**: Configure → Schedule → *When*: at a fixed time, or relative to sunrise or sunset (e.g. sunset −30 min), recalculated every day from your Home Assistant location.
- **Hold back UV** during acclimation (Configure → Acclimation): UV follows the square of the brightness (60 % → UV 36 %, 80 % → UV 64 %) and reaches normal with everything else.
- **Russian translation** of the settings, menus, entity names and the Repairs notice (some list choices, sensor values and notifications are still in English).
- Bug report form on GitHub; the release workflow refuses a version without a changelog entry.

## 0.10.0rc2

- **Re-send current state** button: sends the fan speed and channel levels Home Assistant believes the light has, e.g. after the phone app changed the light or when a command may have been missed. Also on the dashboard card.
- **Last command** sensor details: the last *attempted* command in words (e.g. `R 51% G 100% B 51% UV 0%`, `fan 40%`), whether it was delivered or failed (and why), and how many commands were delivered, failed and retried since Home Assistant started. "Delivered" means the Bluetooth write went through; the light can't confirm it applied it.

## 0.10.0rc1

- Release candidate for 0.10.0, with everything from the 0.10.0 betas. Same code as 0.10.0b10, renumbered: GitHub and HACS sort release names character by character, so "b10" was listed before "b2" and HACS didn't offer it.

## 0.10.0b10

- New **Step channels** sensor: the actual channel values of the current On step, e.g. `R 30% G 60% B 30% UV 0%`, including acclimation, the CO₂ fallback and the power limit. During an Off step (at night) it shows the next On step. Its details show the step, the brightness with the reason (e.g. `60% (acclimation 60% of 100%)`), the total power and the raw values sent to the light.

## 0.10.0b9

- With CO₂ control on, the CO₂ switches are part of the schedule sensors: **All steps** shows them in the timeline (e.g. `11:00 · CO₂ on | 14:00 · On · Chat GPT Max 60% | 20:00 · CO₂ off | 21:00 · Off`), and **Next step** shows a CO₂ switch when it comes next (with a CO₂ icon). If a CO₂ switch and a light step happen in the same minute, the light step is shown with the CO₂ switch in its `also` attribute.

## 0.10.0b8

- **Configure** is grouped: **Presets** (add, edit, remove), **Schedule** (add or update a step, remove steps; shows the current schedule), **Acclimation**, **CO₂**, **Maintenance and photo modes**, and **Light settings** (fade smoothness and curve, power limit, slider or number input).

## 0.10.0b7

- **CO₂ control** (Configure → CO₂, optional): switches the CO₂ plug from the light schedule. On a set time before the day's first On step, off a set time before the last Off step, never longer than a daily maximum. A watchdog switches CO₂ off within a minute whenever it is on outside that window (at night, with the schedule switched off, or turned on by hand) and notifies you. If Home Assistant wasn't running when the window started, CO₂ is switched on when it starts.
- Requires confirming a **backstop in the plug itself** (an off-only schedule or auto-off), because Home Assistant can't switch the plug while it isn't running. CO₂ is deliberately not switched off on restarts.
- New **CO₂ schedule** sensor, e.g. `14:00–20:00 (6 h)`.

## 0.10.0b6

- **CO₂ interlock** (Configure): choose the entity that switches your CO₂ (e.g. the solenoid's smart plug). If it hasn't been on for the lead time when an On step runs, or turns off or becomes unavailable while the light is on, the light is held at a fallback brightness and you get a notification; it comes back up by itself once CO₂ is ready. A plug that is already on when Home Assistant restarts counts as ready. New **CO₂ ready** sensor with the reason.
- **Maintenance mode** and **Photo mode** switches: a preset for a set time (Configure: preset and minutes), skipping schedule steps, then back to the schedule by itself.
- **Connection diagnostics**: **Connection** and **Last command** sensors (Diagnostic section), a notice under Settings → Repairs when the light has been unreachable for 10 minutes (it disappears by itself), and **Download diagnostics** for bug reports.
- **Acclimation**: a date-by-date plan in Configure → Acclimation, and **Go back one step** (e.g. if algae appear), which repeats the previous stage for a full interval.
- The app's *Gorgeous* preset (101.8 %) is now scaled slightly to stay within the power limit, like everything else.

## 0.10.0b5

- **Off steps now end at their time**: `21:00 · Off · fade 60 min` means the light is fully off at 21:00, and the sunset starts at 20:00. On steps still start fading in at their time, so a light period runs from the On time to the Off time, like most aquarium lights. **If you have Off steps with a fade, they now finish earlier than before**: move them later by the fade time to keep the old timing.
- Off steps show when their fade starts (`fade 60 min from 20:00`). A sunset that would overlap the previous step's fade is shortened so it still ends on time. The form refuses an Off fade that would have to start before midnight.
- The actual channel values of each On step are shown: **Current step** and **Next step** have a `channels` attribute (e.g. `R 35% G 70% B 35% UV 0% · power 61%`), and during acclimation the **Acclimation** sensor and **Configure → Acclimation** list what each On step uses in the current iteration.

## 0.10.0b4

- While acclimation runs, **Current step** and **All steps** show what actually happens, like **Next step** already did: the moved Off time and the reduced brightness, with the normal values alongside, e.g. `15:00 · On · Nature 70% (acclimation, normally 100%)`.
- The schedule form notes when acclimation is running (it lists your normal values).

## 0.10.0b3

- Preset forms show how far each channel can go up before reaching the power limit, e.g. "R up to 73%, G up to 100%, B up to 67%, UV up to 100%".
- Going over the power limit is no longer a dead end: you see the total (e.g. 114 %) and can **scale all channels down to 100 %** (same colour, slightly dimmer) or **go back** with your values kept.
- **Edit a preset** can **load the preset onto the light**, so you can adjust it live on the device page while the **Power** sensor shows the total, and then **save what the light shows** into the preset.

## 0.10.0b2

- **Acclimation** (Configure): for a new tank, new plants or new livestock. The schedule starts at lower brightness (e.g. 60 %) and a shorter light period (Off steps up to e.g. 2 h earlier), and steps up every few days until it's back at your normal schedule. It never goes beyond your normal schedule and finishes by itself.
- A notification at every step, an **Acclimation** sensor (current level, next step, end date) and an **Acclimation** switch to pause it (holds the level and stops the day count).

## 0.10.0b1

- **Edit a preset** (Configure): pick a preset from a list that shows its values (channels, fan, total power), then change them in a form filled with that preset, including its name. Renaming keeps schedule steps that use the preset working. **Show on the light now** sends the new values to the light when you save.
- **Add a preset** is only for new presets now and warns about an existing name instead of overwriting it.
- **Remove presets** shows each preset's values.
- Includes everything from the 0.9.1 betas (0.9.1 itself won't be released separately).

## 0.9.1b5

- New integration icon: an aquarium with the light bar on its rim, shining its red, green, blue and UV channels onto a plant (Home Assistant 2026.3 or newer). The HACS list doesn't show integration icons of this kind yet.

## 0.9.1b4

- First integration icon: the light bar with its four channels shining into the water.

## 0.9.1b3

- **Current step** and **Next step** show what a step does with their icon: sunrise (on after off), palette (colour change while on) or sunset (off).
- New `kind` attribute on both sensors (`sunrise`, `change` or `sunset`) for automations.

## 0.9.1b2

- **All steps** sensor is easier to read: `15:00 · On · Chat GPT | 21:00 · Off`.

## 0.9.1b1

- **Medium** is now the default fade smoothness (at most one command every 10 s). A smoothness you chose yourself is kept.
- Schedule step descriptions show **On** for steps that turn the light on, like **Off** for the others: `15:00 · On · Chat GPT 100% · fade 60 min · every day`.

## 0.9.0

First public release.

- Light with brightness and colour (R, G, B and UV as the white channel), the app's 12 presets as effects, and smooth fades (`transition`).
- Sliders for each channel and the fan, a preset picker with your own presets on top.
- Your own presets with name, channels and fan speed.
- Built-in schedule: fade to a preset or off at set times on chosen days, with per-step fade curve and smoothness, retries when the light can't be reached, and catch-up after a restart.
- Natural (perceptual) fade curve and adjustable fade smoothness.
- Power limit like the app (total power at most 100 %), with a **Power** sensor.
- Sensors for the schedule: **All steps**, **Current step**, **Next step**.
