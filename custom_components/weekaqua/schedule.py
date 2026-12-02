"""Schedule steps defined under Configure, run by the integration itself.

A step: {"time": "HH:MM", "target": preset name or OFF_TARGET,
         "brightness": 1-100, "fade": minutes, "days": [0-6],  (0 = Monday)
         "curve": "perceptual"/"linear" (optional), "smoothness": seconds (optional)}
Missing curve/smoothness = use the general fade settings.
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from datetime import datetime, time, timedelta
from functools import partial
import logging
from typing import Any

from homeassistant.components import persistent_notification
from homeassistant.const import STATE_ON
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.event import (
    async_call_later,
    async_track_point_in_utc_time,
    async_track_time_change,
)
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import limit_power, total_power
from .texts import day_name, t

from .device import WeekAquaDevice

_LOGGER = logging.getLogger(__name__)

OFF_TARGET = "__off__"
# A step that can't reach the light (phone app connected, Bluetooth hiccup)
# is retried this often, for this long.
RETRY_INTERVAL = 30
RETRY_FOR = 600
ALL_DAYS = [0, 1, 2, 3, 4, 5, 6]
SMOOTHNESS_KEYS = {"0.5": "smooth_fine", "10": "smooth_medium", "30": "smooth_coarse", "60": "smooth_very_coarse"}
DAY_NAMES = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def step_key(step: dict[str, Any]) -> str:
    """What identifies a step: its fixed time, or its sun anchor and offset ('sunset-30')."""
    if step.get("anchor"):
        return f"{step['anchor']}{int(step.get('offset', 0)):+d}"
    return step["time"]


def describe_anchor(step: dict[str, Any]) -> str:
    """'sunset −30 min', 'sunrise +15 min', 'sunset'."""
    offset = int(step.get("offset", 0))
    anchor = t(step["anchor"])
    if not offset:
        return anchor
    return t("anchor_offset", anchor=anchor, sign="+" if offset > 0 else "−", minutes=abs(offset))


def resolve_sun_time(hass: HomeAssistant, step: dict[str, Any], day) -> str | None:
    """HH:MM of a sun-based step on a day (None if the sun doesn't rise/set there)."""
    from homeassistant.helpers.sun import get_astral_event_date

    event = get_astral_event_date(hass, step["anchor"], day)
    if event is None:
        return None
    local = dt_util.as_local(event) + timedelta(minutes=int(step.get("offset", 0)))
    # An offset that crosses midnight is kept on the day itself
    if local.date() > day:
        return "23:59"
    if local.date() < day:
        return "00:00"
    return f"{local.hour:02d}:{local.minute:02d}"


def step_time(step: dict[str, Any]) -> time:
    hour, minute = (int(part) for part in step["time"].split(":")[:2])
    return time(hour, minute)


def describe_step(step: dict[str, Any], presets: dict | None = None) -> str:
    """Human-readable summary, e.g. '08:00 · On · Nature 80% · fade 45 min · Mon–Fri'."""
    anchor = f" ({describe_anchor(step)})" if step.get("anchor") else ""
    if step["target"] == OFF_TARGET:
        what = t("off")
    else:
        what = f"{t('on')} · {step['target']} {step.get('brightness', 100)}%"
        if presets is not None and step["target"] not in presets:
            what += f" {t('preset_missing')}"
    fade = ""
    if step.get("fade"):
        curve_key = {"perceptual": "curve_perceptual", "linear": "curve_linear"}.get(step.get("curve") or "")
        smooth_key = SMOOTHNESS_KEYS.get(str(step.get("smoothness") or ""))
        extras = [t(key) for key in (curve_key, smooth_key) if key]
        minutes = f"{step['fade']:g}"
        fade = f" · {t('fade', minutes=minutes)}" + (f" ({', '.join(extras)})" if extras else "")
        if step["target"] == OFF_TARGET:
            # Off steps are fully off at their time; the fade starts earlier
            at = step_time(step)
            start = max(0, at.hour * 60 + at.minute - int(round(step["fade"])))
            fade += f" {t('fade_from', time=f'{start // 60:02d}:{start % 60:02d}')}"
    days = sorted(step.get("days", ALL_DAYS))
    if days == ALL_DAYS:
        day_text = t("every_day")
    elif days == [0, 1, 2, 3, 4]:
        day_text = t("mon_fri")
    elif days == [5, 6]:
        day_text = t("sat_sun")
    else:
        day_text = ", ".join(day_name(d) for d in days)
    return f"{step.get('time', '--:--')}{anchor} · {what}{fade} · {day_text}"


class WeekAquaScheduler:
    """Fires schedule steps and can catch up to where the schedule should be."""

    def __init__(
        self, hass: HomeAssistant, device: WeekAquaDevice, steps: list[dict[str, Any]]
    ) -> None:
        self.hass = hass
        self.device = device
        # As configured (sun steps without a time) and as they run today
        self.config_steps = list(steps)
        self.steps: list[dict[str, Any]] = []
        self.resolve()
        self.enabled = True
        self.acclimation = None  # set in __init__.py
        self.co2 = None  # set in __init__.py
        self.co2_control = None  # set in __init__.py
        self.tank = None  # set in __init__.py
        # Maintenance / photo mode: {"mode", "preset", "until"} while active
        self.override: dict[str, Any] | None = None
        # What a mode switched off and hasn't switched back on: {"filter": True, "co2": True}.
        # Outlives maintenance mode when it ends by itself (until Back to schedule).
        self.held: dict[str, bool] = {}
        self._override_timer: Callable[[], None] | None = None
        # The mode and held equipment survive restarts and reloads
        self._modes_store: Store = Store(hass, 1, f"weekaqua.modes.{device.unique_base}")
        # Repeats the reminder while a mode's filter/CO₂ stays off after the mode ended
        self._held_reminder: Callable[[], None] | None = None
        self._co2_factor_applied = 1.0
        self._unsubs: list[Callable[[], None]] = []
        self._listeners: list[Callable[[], None]] = []
        # Bumped whenever a newer step starts, so a retrying older step gives up.
        self._generation = 0

    @callback
    def resolve(self, day=None) -> None:
        """Today's steps: sun-based steps get today's time (skipped if the sun doesn't rise/set)."""
        day = day or dt_util.now().date()
        resolved = []
        for step in self.config_steps:
            if step.get("anchor"):
                at = resolve_sun_time(self.hass, step, day)
                if at is None:
                    _LOGGER.warning("No %s on %s: skipping step %s", step["anchor"], day, step_key(step))
                    continue
                step = {**step, "time": at}
            resolved.append(step)
        self.steps = sorted(resolved, key=step_time)

    @callback
    def add_listener(self, listener: Callable[[], None]) -> Callable[[], None]:
        self._listeners.append(listener)
        return lambda: self._listeners.remove(listener)

    @callback
    def _notify(self) -> None:
        for listener in list(self._listeners):
            listener()

    @staticmethod
    def _minutes(t: time) -> int:
        return t.hour * 60 + t.minute

    def _previous(self, step: dict[str, Any]) -> dict[str, Any] | None:
        earlier = [s for s in self.steps if step_time(s) < step_time(step)]
        return earlier[-1] if earlier else None

    def is_siesta_off(self, step: dict[str, Any]) -> bool:
        """An Off step with an On step later on one of its days: a midday pause, not the evening."""
        if step["target"] != OFF_TARGET:
            return False
        days = set(step.get("days", ALL_DAYS))
        return any(
            s["target"] != OFF_TARGET and step_time(s) > step_time(step) and days & set(s.get("days", ALL_DAYS))
            for s in self.steps
        )

    def effective_time(self, step: dict[str, Any]) -> time:
        """The step's time today: when an On step starts, when an Off step is fully off.

        Acclimation moves the Off step that ends the light day earlier (not a
        siesta's Off step), but never so early that the light would be off
        before the previous step's fade has ended.
        """
        normal = step_time(step)
        acc = self.acclimation
        if acc is None or step["target"] != OFF_TARGET or not acc.shorter_minutes() or self.is_siesta_off(step):
            return normal
        minutes = self._minutes(normal) - acc.shorter_minutes()
        if (prev := self._previous(step)) is not None:
            prev_start, prev_fade = self.run_window(prev)
            minutes = max(minutes, prev_start + prev_fade + 1)
        minutes = max(0, min(int(minutes), self._minutes(normal)))
        return time(minutes // 60, minutes % 60)

    def run_window(self, step: dict[str, Any]) -> tuple[int, int]:
        """(start minute of the day, fade minutes) as the step actually runs.

        On steps start fading in at their time. Off steps start fading out
        `fade` minutes before their time, so the light is off at that time; if
        that would overlap the previous step's fade, the fade is shortened.
        """
        target = self._minutes(self.effective_time(step))
        fade = int(round(step.get("fade", 0)))
        if step["target"] != OFF_TARGET or not fade:
            return target, fade
        start = target - fade
        if (prev := self._previous(step)) is not None:
            prev_start, prev_fade = self.run_window(prev)
            start = max(start, prev_start + prev_fade)
        start = max(0, min(start, target))
        return start, target - start

    def run_time(self, step: dict[str, Any]) -> time:
        start, _ = self.run_window(step)
        return time(start // 60, start % 60)

    def run_fade(self, step: dict[str, Any]) -> float:
        """Fade in minutes as the step actually runs."""
        return float(self.run_window(step)[1]) if step["target"] == OFF_TARGET else float(step.get("fade", 0))

    def step_levels(self, step: dict[str, Any], include_co2: bool = True) -> tuple[int, int, int, int]:
        """The channel levels the step ends at (brightness, acclimation, CO₂ fallback, power limit).

        include_co2=False leaves out the CO₂ fallback (for a step later on, CO₂
        readiness then isn't known yet).
        """
        if step["target"] == OFF_TARGET or step["target"] not in self.device.presets:
            return (0, 0, 0, 0)
        scales = self.channel_scales(step, include_co2)
        levels = tuple(round(v * f) for v, f in zip(self.device.presets[step["target"]], scales))
        if self.device.power_limit and total_power(levels) > 100.05:
            levels = limit_power(levels)
        return levels

    def describe_levels(self, step: dict[str, Any], include_co2: bool = True) -> str:
        """'R 36% G 70% B 36% UV 0% · power 61%' for an On step."""
        from .device import describe_levels

        levels = self.step_levels(step, include_co2)
        return f"{describe_levels(levels)} · {t('power')} {total_power(levels):.0f}%"

    @callback
    def reschedule(self) -> None:
        """Re-register step times (acclimation changed the Off times)."""
        self.stop()
        self.start()
        self._notify()

    @callback
    def start(self) -> None:
        if any(s.get("anchor") for s in self.config_steps):
            self._unsubs.append(
                async_track_time_change(self.hass, self._new_day, hour=0, minute=0, second=1)
            )
        for step in self.steps:
            at = self.run_time(step)
            self._unsubs.append(
                async_track_time_change(
                    self.hass, partial(self._fire, step), hour=at.hour, minute=at.minute, second=0
                )
            )

    @callback
    def _new_day(self, _now: datetime) -> None:
        """Sun-based steps move a little every day."""
        self.resolve()
        self.reschedule()

    @callback
    def stop(self) -> None:
        while self._unsubs:
            self._unsubs.pop()()

    @callback
    def _fire(self, step: dict[str, Any], now: datetime) -> None:
        if not self.enabled:
            _LOGGER.info("Schedule is switched off, skipping step %s", step["time"])
        elif self.override:
            _LOGGER.info(
                "%s mode is on, skipping step %s (the schedule resumes when it ends)",
                self.override["mode"].capitalize(), step["time"],
            )
        elif now.weekday() in step.get("days", ALL_DAYS):
            self.hass.async_create_background_task(
                self._run(step, self.run_fade(step) * 60),
                f"weekaqua schedule {step['time']}",
            )
        self._notify()  # the next step has moved on

    async def _run(self, step: dict[str, Any], transition: float, source: str | None = None) -> None:
        """Run a step; if the light can't be reached, keep retrying for a while."""
        source = source or t("src_schedule", time=step["time"])
        self._generation += 1
        generation = self._generation
        loop = asyncio.get_running_loop()
        started = loop.time()
        _LOGGER.info("Running schedule step %s", self._explain(step, transition))
        for attempt in range(RETRY_FOR // RETRY_INTERVAL + 1):
            elapsed = loop.time() - started
            try:
                await self._apply_step(step, max(0.0, transition - elapsed), source)
            except HomeAssistantError as err:
                if attempt == RETRY_FOR // RETRY_INTERVAL:
                    _LOGGER.warning(
                        "Schedule step at %s failed, giving up after %s min: %s",
                        step["time"], RETRY_FOR // 60, err,
                    )
                    return
                _LOGGER.warning(
                    "Schedule step at %s failed (%s), retrying in %s s",
                    step["time"], err, RETRY_INTERVAL,
                )
                target_before = self.device.target
                await asyncio.sleep(RETRY_INTERVAL)
                if (
                    generation != self._generation
                    or not self.enabled
                    or self.device.target != target_before
                ):
                    _LOGGER.info(
                        "Not retrying step at %s: something newer happened", step["time"]
                    )
                    return
                continue
            if attempt:
                _LOGGER.info("Schedule step at %s succeeded after retrying", step["time"])
            return

    def _explain(self, step: dict[str, Any], transition: float) -> str:
        """Everything the step will do, for the log."""
        from .device import SMOOTHNESS_NAMES, describe_duration, describe_levels

        dev = self.device
        if step["target"] == OFF_TARGET:
            what = "to Off"
        elif step["target"] in dev.presets:
            acc, co2 = self.acclimation_factor(), self.co2_factor()
            normal = step.get("brightness", 100)
            levels = self.step_levels(step)
            what = f"to preset {step['target']!r} at {round(normal * acc * co2, 1):g}%"
            notes = []
            if acc < 1:
                uv = self.acclimation_uv_factor()
                notes.append(f"acclimation {acc * 100:g}%" + (f", UV {round(uv * 100):g}%" if uv < acc else ""))
            if co2 < 1:
                notes.append(f"CO₂ not ready: {self.co2.ready()[1]}, fallback {self.co2.fallback}%")
            if notes:
                what += f" ({'; '.join(notes)}; normally {normal}%)"
            what += f" ({describe_levels(levels)})"
            if (fan := dev.preset_fans.get(step["target"])) is not None:
                what += f", fan {fan:g}%"
        else:
            what = f"to missing preset {step['target']!r}"
        if not transition:
            fade = "instantly"
        else:
            curve = step.get("curve")
            smooth = step.get("smoothness")
            curve_text = (
                f"{'natural' if curve == 'perceptual' else 'linear'} (this step)"
                if curve
                else f"{'natural' if dev.fade_curve == 'perceptual' else 'linear'} (general setting)"
            )
            interval = float(smooth) if smooth else dev.fade_interval
            smooth_text = SMOOTHNESS_NAMES.get(interval, f"{interval:g} s") + (
                " (this step)" if smooth else " (general setting)"
            )
            planned = self.run_fade(step) * 60
            fade = f"fading over {describe_duration(transition)}"
            if abs(planned - transition) > 1:
                fade += f" (remaining of {describe_duration(planned)})"
            fade += f", curve {curve_text}, smoothness {smooth_text}"
        days = describe_step(step).rsplit(" · ", 1)[-1]
        at = self.effective_time(step).strftime("%H:%M")
        when = step["time"] if at == step["time"] else f"{at} (acclimation, normally {step['time']})"
        return (
            f"{when} ({days}): from {describe_levels(dev.levels)} {what}, {fade}"
        )

    def describe(self, step: dict[str, Any]) -> str:
        """describe_step with what actually happens today (acclimation, shortened fades)."""
        at = self.effective_time(step).strftime("%H:%M")
        actual = {**step, "time": at}
        if step["target"] == OFF_TARGET and step.get("fade"):
            actual["fade"] = self.run_fade(step)
        parts = describe_step(actual, self.device.presets).split(" · ")
        if at != step["time"]:
            parts[0] = t("acclimated_time", time=at, normal=step["time"])
        acc, co2 = self.acclimation_factor(), self.co2_factor()
        if step["target"] != OFF_TARGET and (acc < 1 or co2 < 1) and len(parts) > 2:
            normal = step.get("brightness", 100)
            missing = f" {t('preset_missing')}" if parts[2].endswith(t("preset_missing")) else ""
            uv = self.acclimation_uv_factor()
            acc_text = t("acclimated_uv", uv=f"{round(normal * uv * co2):g}") if uv < acc else t("acclimation")
            why = [w for w, f in ((acc_text, acc), (t("co2_not_ready_short"), co2)) if f < 1]
            parts[2] = t(
                "brightness_why",
                target=step["target"],
                brightness=f"{round(normal * acc * co2, 1):g}",
                missing=missing,
                why=", ".join(why),
                normal=normal,
            )
        return " · ".join(parts)

    def co2_factor(self) -> float:
        return self.co2.factor() if self.co2 else 1.0

    def tank_factor(self) -> float:
        return self.tank.factor() if self.tank else 1.0

    def acclimation_factor(self) -> float:
        return (self.acclimation.brightness() / 100) if self.acclimation else 1.0

    def acclimation_uv_factor(self) -> float:
        return (self.acclimation.uv_brightness() / 100) if self.acclimation else 1.0

    def channel_scales(self, step: dict[str, Any], include_co2: bool = True) -> tuple[float, float, float, float]:
        """Factor per channel (R, G, B, UV): step brightness x acclimation (UV may be held back) x CO₂ x temperature.

        include_co2=False leaves out the factors that depend on the moment (CO₂ fallback, water too hot).
        """
        live = self.co2_factor() * self.tank_factor() if include_co2 else 1.0
        base = step.get("brightness", 100) / 100 * live
        rgb = base * self.acclimation_factor()
        uv = base * self.acclimation_uv_factor()
        return (rgb, rgb, rgb, uv)

    async def _apply_step(self, step: dict[str, Any], transition: float, source: str | None = None) -> None:
        interval = float(step["smoothness"]) if step.get("smoothness") else None
        curve = step.get("curve") or None
        if step["target"] == OFF_TARGET:
            await self.device.set_levels((0, 0, 0, 0), transition, interval, curve, source=source)
        elif step["target"] in self.device.presets:
            co2 = self.co2_factor()
            scale = self.channel_scales(step)
            self._co2_factor_applied = co2
            if co2 < 1:
                self._co2_message(
                    t("co2_fallback_msg", reason=self.co2.ready()[1], time=step["time"],
                      fallback=self.co2.fallback, lead=self.co2.lead)
                )
            await self.device.apply_preset(step["target"], transition, scale, interval, curve, source=source)
        else:
            _LOGGER.warning(
                "Schedule step at %s uses preset %r, which no longer exists",
                step["time"],
                step["target"],
            )

    def _occurrences(self, now: datetime, backwards: bool):
        """Step datetimes going back (or forward) from now, up to 8 days."""
        day_range = range(0, -8, -1) if backwards else range(0, 8)
        for offset in day_range:
            day = now.date() + timedelta(days=offset)
            steps = reversed(self.steps) if backwards else self.steps
            for step in steps:
                if day.weekday() not in step.get("days", ALL_DAYS):
                    continue
                when = datetime.combine(day, self.run_time(step), tzinfo=now.tzinfo)
                if (backwards and when <= now) or (not backwards and when > now):
                    yield step, when

    def last_step(self, now: datetime | None = None):
        return next(self._occurrences(now or dt_util.now(), True), (None, None))

    def next_step(self, now: datetime | None = None):
        return next(self._occurrences(now or dt_util.now(), False), (None, None))

    def step_kind(self, step: dict[str, Any], when: datetime) -> str:
        """'sunset' (to Off), 'sunrise' (On after Off) or 'change' (On while on)."""
        if step["target"] == OFF_TARGET:
            return "sunset"
        previous, _ = self.last_step(when - timedelta(seconds=1))
        if previous is None or previous["target"] == OFF_TARGET:
            return "sunrise"
        return "change"

    async def apply_current(
        self, min_transition: float = 0, source: str | None = None, jump: bool = False
    ) -> None:
        """Put the light where the schedule says it should be now.

        If the last step's fade is still running, continue it for the remaining
        time; otherwise go there over `min_transition` seconds (0 = instantly).
        jump=True first jumps to where a running fade is now, then continues it.
        """
        if not self.enabled or not self.steps or self.override:
            return
        step, when = self.last_step()
        if step is None:
            return
        remaining = self.run_fade(step) * 60 - (dt_util.now() - when).total_seconds()
        _LOGGER.info("Catching up with the schedule (step at %s)", step["time"])
        if jump and remaining > 1:
            from .lightplan import plan_minutes

            now = dt_util.now()
            await self.device.set_levels(plan_minutes(self)[now.hour * 60 + now.minute], 0, source=source)
        await self._run(step, max(remaining if remaining > 1 else 0.0, min_transition), source)

    # ---- maintenance / photo mode ------------------------------------

    def override_info(self) -> dict[str, Any] | None:
        if not self.override:
            return None
        return {**self.override, "until": dt_util.as_local(self.override["until"]).isoformat()}

    async def start_override(self, mode: str, settings: dict[str, Any]) -> None:
        """Show the mode's light for its minutes, skipping schedule steps; then back to the schedule.

        settings: {"preset" (or CUSTOM_LEVELS with "levels"), "minutes", "filter_off", "co2_off",
        "ramp" (seconds to fade into its light)}
        """
        from .const import CUSTOM_LEVELS, DEFAULT_MODE_RAMP, KEEP_LIGHT

        self._cancel_override_timer()
        preset, minutes = settings["preset"], settings["minutes"]
        until = dt_util.utcnow() + timedelta(minutes=minutes)
        self.override = {"mode": mode, "preset": preset, "until": until}
        self._override_timer = async_track_point_in_utc_time(self.hass, self._override_expired, until)
        _LOGGER.info("%s mode: %s for %g min", mode.capitalize(), preset, minutes)
        self._notify()
        self._cancel_held_reminder()
        await self._hold_equipment(settings)  # saves the mode too
        ramp = float(settings.get("ramp", DEFAULT_MODE_RAMP))
        if preset == KEEP_LIGHT:
            self.device.cancel_fade()  # hold the light where it is; the schedule waits
        elif preset == CUSTOM_LEVELS and settings.get("levels"):
            await self.device.set_levels(tuple(settings["levels"]), ramp, source=t(f"src_{mode}"))
        elif preset in self.device.presets:
            await self.device.apply_preset(preset, ramp, source=t(f"src_{mode}"))

    async def end_override(self, manual: bool = True) -> None:
        """Back to the schedule: photo mode at once, maintenance mode fading over a minute.

        Equipment the mode switched off comes back on, except when maintenance
        mode ends by itself (manual=False): then it stays off until Back to
        schedule is pressed, and the user is told.
        """
        if not self.override:
            return
        mode = self.override["mode"]
        self._cancel_override_timer()
        self.override = None
        _LOGGER.info("%s mode ended (%s), back to the schedule", mode.capitalize(), "manually" if manual else "time up")
        self._notify()
        await self._save_modes()
        from .const import RESTORE_ON_END

        if manual or mode in RESTORE_ON_END:
            await self.restore_equipment()
        elif self.held:
            self._equipment_message(t("held_after_maintenance", what=self._held_names()), alert=True)
            self._arm_held_reminder()
        if mode in RESTORE_ON_END:
            await self.apply_current(source=t("src_mode_end"), jump=True)
        else:
            await self.apply_current(min_transition=60, source=t("src_mode_end"))

    # ---- surviving restarts and reloads -----------------------------------

    async def _save_modes(self) -> None:
        await self._modes_store.async_save({
            "override": {**self.override, "until": self.override["until"].isoformat()} if self.override else None,
            "held": self.held,
        })

    async def async_load_modes(self) -> None:
        """Read the mode and held equipment saved before a restart or reload (at setup)."""
        data = await self._modes_store.async_load() or {}
        self.held = {k: True for k, v in (data.get("held") or {}).items() if v}
        saved = data.get("override")
        until = dt_util.parse_datetime(saved["until"]) if saved and saved.get("until") else None
        if saved and until:
            self.override = {"mode": saved["mode"], "preset": saved["preset"], "until": until}

    async def async_resume_modes(self, after_restart: bool) -> bool:
        """Continue a mode that's still on, or end one whose time ran out meanwhile.

        Returns True if there was a mode (its light is taken care of).

        After a restart the mode's light is sent again (the light may have lost
        power) and the user is reminded of equipment that's still held off
        (notifications don't survive restarts).
        """
        from .const import CUSTOM_LEVELS

        if self.override:
            if self.override["until"] <= dt_util.utcnow():
                _LOGGER.info("%s mode ran out while Home Assistant was down or reloading", self.override["mode"].capitalize())
                await self.end_override(manual=False)
                return True
            mode = self.override["mode"]
            self._override_timer = async_track_point_in_utc_time(self.hass, self._override_expired, self.override["until"])
            _LOGGER.info("%s mode continues until %s", mode.capitalize(), dt_util.as_local(self.override["until"]).strftime("%H:%M"))
            self._notify()
            if after_restart:
                settings = self.device.modes[mode]
                if self.override["preset"] == CUSTOM_LEVELS and settings.get("levels"):
                    await self.device.set_levels(tuple(settings["levels"]), 0, source=t(f"src_{mode}"))
                elif self.override["preset"] in self.device.presets:
                    await self.device.apply_preset(self.override["preset"], 0, source=t(f"src_{mode}"))
            return True
        if self.held and after_restart:
            self._equipment_message(t("held_after_restart", what=self._held_names()), alert=True)
        if self.held:
            self._arm_held_reminder()
        return False

    @callback
    def _override_expired(self, _now: datetime) -> None:
        self._override_timer = None
        self.hass.async_create_task(self.end_override(manual=False))

    # ---- filter and CO₂ during a mode ----------------------------------

    async def _hold_equipment(self, settings: dict[str, Any]) -> None:
        """Switch the filter and/or CO₂ off for the mode, as set under Configure."""
        if settings.get("filter_off") and self.device.filter_entity and not self.held.get("filter"):
            state = self.hass.states.get(self.device.filter_entity)
            if state is not None and state.state == STATE_ON:
                if await self._switch_equipment(self.device.filter_entity, False, t("filter_word")):
                    self.held["filter"] = True
        # CO₂ only with CO₂ control: it knows when CO₂ may be on again. Held even
        # when it's off now, so the CO₂ window can't switch it on meanwhile.
        ctl = self.co2_control
        if settings.get("co2_off") and ctl is not None and ctl.enabled and not self.held.get("co2"):
            self.held["co2"] = True
            state = self.hass.states.get(ctl.entity_id)
            if state is not None and state.state == STATE_ON:
                await self._switch_equipment(ctl.entity_id, False, "CO₂")
        self._notify()
        await self._save_modes()

    async def restore_equipment(self) -> None:
        """Filter back on; CO₂ back on if it's inside today's CO₂ window."""
        held, self.held = self.held, {}
        self._cancel_held_reminder()
        if not held:
            return
        if held.get("filter") and self.device.filter_entity:
            await self._switch_equipment(self.device.filter_entity, True, t("filter_word"))
        ctl = self.co2_control
        if held.get("co2") and ctl is not None and ctl.enabled and ctl.in_window():
            await self._switch_equipment(ctl.entity_id, True, "CO₂")
        persistent_notification.async_dismiss(self.hass, self._equipment_notification_id)
        self._notify()
        await self._save_modes()

    def _held_names(self) -> str:
        names = [t("filter_word")] if self.held.get("filter") else []
        return ", ".join(names + (["CO₂"] if self.held.get("co2") else []))

    @property
    def _equipment_notification_id(self) -> str:
        return f"weekaqua_equipment_{self.device.address}"

    def _equipment_message(self, message: str, alert: bool = False) -> None:
        persistent_notification.async_create(
            self.hass, message, title=t("equipment_title"), notification_id=self._equipment_notification_id
        )
        if alert:
            self.device.alert("equipment", t("equipment_title"), message)

    @callback
    def _arm_held_reminder(self) -> None:
        """Remind again every few minutes (Configure → Alerts) while equipment stays off."""
        self._cancel_held_reminder()
        minutes = int(self.device.alerts.get("held_reminder") or 0)
        if minutes > 0 and self.held and not self.override:
            self._held_reminder = async_call_later(self.hass, timedelta(minutes=minutes), self._held_reminder_due)

    @callback
    def _cancel_held_reminder(self) -> None:
        if self._held_reminder:
            self._held_reminder()
            self._held_reminder = None

    @callback
    def _held_reminder_due(self, _now) -> None:
        self._held_reminder = None
        if not self.held or self.override:
            return
        self._equipment_message(t("held_reminder", what=self._held_names()), alert=True)
        self._arm_held_reminder()

    async def _switch_equipment(self, entity_id: str, turn_on: bool, what: str) -> bool:
        _LOGGER.info("%s %s for maintenance/photo mode", what, "on" if turn_on else "off")
        try:
            await self.hass.services.async_call(
                "homeassistant", "turn_on" if turn_on else "turn_off", {"entity_id": entity_id}, blocking=True
            )
        except Exception as err:  # noqa: BLE001 - tell the user instead of failing the mode
            _LOGGER.error("Couldn't switch %s %s: %s", what, "on" if turn_on else "off", err)
            self._equipment_message(
                t("equipment_failed", what=what, action=t("on_word") if turn_on else t("off_word"), error=err),
                alert=True,
            )
            return False
        return True

    @callback
    def _cancel_override_timer(self) -> None:
        if self._override_timer:
            self._override_timer()
            self._override_timer = None

    # ---- CO₂ interlock ------------------------------------------------

    @callback
    def co2_changed(self) -> None:
        """CO₂ became ready or stopped being ready: adjust the light if it's on a step."""
        self._notify()
        if not self.co2 or not self.co2.enabled or not self.enabled or self.override:
            return
        factor = self.co2_factor()
        step, _when = self.last_step()
        if step is None or step["target"] == OFF_TARGET or factor == self._co2_factor_applied:
            return
        if factor < 1:
            _LOGGER.info("CO₂ no longer ready (%s): lowering the light", self.co2.ready()[1])
        else:
            _LOGGER.info("CO₂ ready again: back to normal brightness")
            self._co2_message(t("co2_ready_msg", reason=self.co2.ready()[1]))
        # Gently, over 5 minutes (or the rest of a running fade)
        self.hass.async_create_task(self.apply_current(min_transition=300, source=t("src_co2")))

    @callback
    def temperature_changed(self) -> None:
        """The water got too hot, or cooled down again: adjust the light if it's on a step."""
        self._notify()
        if not self.enabled or self.override:
            return
        step, _when = self.last_step()
        if step is None or step["target"] == OFF_TARGET:
            return
        self.hass.async_create_task(self.apply_current(min_transition=300, source=t("src_temperature")))

    def _co2_message(self, message: str) -> None:
        from homeassistant.components import persistent_notification

        persistent_notification.async_create(
            self.hass, message, title=t("co2_title"),
            notification_id=f"weekaqua_co2_{self.device.address}",
        )

    async def set_enabled(self, enabled: bool) -> None:
        self.enabled = enabled
        self._notify()
        if not enabled and self.co2_control:
            await self.co2_control.schedule_switched_off()
        if enabled:
            await self.apply_current()
