"""When the next schedule step runs, and what it does."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.const import PERCENTAGE, EntityCategory, UnitOfVolume
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.event import async_track_time_change, async_track_time_interval
from homeassistant.helpers.restore_state import RestoreEntity
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from homeassistant.util import dt as dt_util

from . import WeekAquaConfigEntry
from .entity import WeekAquaEntity

from .const import total_power
from .texts import t
from .schedule import OFF_TARGET, describe_step, step_key

# Icons for what a step does: sun rising, sun setting, or a color change
STEP_ICONS = {
    "sunrise": "mdi:weather-sunset-up",
    "sunset": "mdi:weather-sunset-down",
    "change": "mdi:palette",
}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: WeekAquaConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    device = entry.runtime_data
    async_add_entities(
        [
            WeekAquaPower(device),
            WeekAquaNextStep(device),
            WeekAquaCurrentStep(device),
            WeekAquaScheduleSteps(device),
            WeekAquaAcclimationSensor(device),
            WeekAquaLastCommand(device),
            WeekAquaCO2Schedule(device),
            WeekAquaStepChannels(device),
            WeekAquaLightPlan(device),
            WeekAquaLightToday(device),
            WeekAquaFade(device),
            WeekAquaLastWaterChange(device),
            WeekAquaTank(device),
        ]
    )


class WeekAquaNextStep(WeekAquaEntity, SensorEntity):
    _attr_translation_key = "next_step"
    _attr_device_class = SensorDeviceClass.TIMESTAMP

    def __init__(self, device) -> None:
        super().__init__(device, "next_step")
        self._scheduler = device.scheduler

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self.async_on_remove(self._scheduler.add_listener(self.async_write_ha_state))

    def _next(self):
        """('step', step, when) or ('co2', 'on'/'off', when), whichever comes first."""
        if not self._scheduler.enabled:
            return None
        step, when = self._scheduler.next_step()
        co2 = self._device.co2_control.next_event() if self._device.co2_control else None
        if co2 and (when is None or co2[0] < when):
            return ("co2", co2[1], co2[0], co2[2])
        return ("step", step, when) if step is not None else None

    @property
    def native_value(self) -> datetime | None:
        nxt = self._next()
        return nxt[2] if nxt else None

    @property
    def icon(self) -> str:
        nxt = self._next()
        if nxt is None:
            return "mdi:calendar-arrow-right"
        if nxt[0] == "co2":
            return "mdi:molecule-co2"
        return STEP_ICONS[self._scheduler.step_kind(nxt[1], nxt[2])]

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        nxt = self._next()
        if nxt is None:
            return {}
        if nxt[0] == "co2":
            control = self._device.co2_control
            what = t("co2_on") if nxt[1] == "on" else t("co2_off")
            when = nxt[2].strftime("%H:%M")
            if nxt[3]:  # a siesta pause starts or ends
                detail = (
                    t("co2_siesta_on_detail", minutes=control.siesta_on_before)
                    if nxt[1] == "on" else t("co2_siesta_off_detail")
                )
            else:
                detail = (
                    t("co2_on_detail", minutes=control.on_before)
                    if nxt[1] == "on" else t("co2_off_detail", minutes=control.off_before)
                )
            return {"step": f"{when} · {what} ({detail})", "kind": f"co2_{nxt[1]}"}
        step, when = nxt[1], nxt[2]
        attrs = {"step": self._scheduler.describe(step), "kind": self._scheduler.step_kind(step, when)}
        if step["target"] != OFF_TARGET:
            attrs["channels"] = self._scheduler.describe_levels(step)
        # A CO₂ switch at the same minute is mentioned alongside the light step
        co2 = self._device.co2_control.next_event() if self._device.co2_control else None
        if co2 and co2[0] == when:
            attrs["also"] = f"{when:%H:%M} · {t('co2_on') if co2[1] == 'on' else t('co2_off')}"
        return attrs


class WeekAquaCurrentStep(WeekAquaEntity, SensorEntity):
    """The schedule step that's in effect now (the last one that ran)."""

    _attr_translation_key = "current_step"

    def __init__(self, device) -> None:
        super().__init__(device, "current_step")
        self._scheduler = device.scheduler

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self.async_on_remove(self._scheduler.add_listener(self.async_write_ha_state))

    @property
    def native_value(self) -> str | None:
        if not self._scheduler.enabled:
            return t("schedule_off")
        step, _ = self._scheduler.last_step()
        if step is None:
            return None
        return self._scheduler.describe(step)[:255]

    @property
    def icon(self) -> str:
        if not self._scheduler.enabled:
            return "mdi:calendar-remove"
        step, when = self._scheduler.last_step()
        if step is None:
            return "mdi:calendar-check"
        return STEP_ICONS[self._scheduler.step_kind(step, when)]

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        step, when = self._scheduler.last_step()
        if not self._scheduler.enabled or step is None:
            return {}
        attrs = {"started": when.isoformat(), "kind": self._scheduler.step_kind(step, when)}
        if step["target"] != OFF_TARGET:
            attrs["channels"] = self._scheduler.describe_levels(step)
        return attrs


class WeekAquaScheduleSteps(WeekAquaEntity, SensorEntity):
    """The whole schedule: the state is a short summary, each step is an attribute."""

    _attr_translation_key = "schedule_steps"

    def __init__(self, device) -> None:
        super().__init__(device, "schedule_steps")
        self._scheduler = device.scheduler

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self.async_on_remove(self._scheduler.add_listener(self.async_write_ha_state))

    def _timeline(self) -> list[dict[str, Any]]:
        """Today's light steps and CO₂ switches in order: {"time", "kind", "text"}.

        kind: "on", "off", "siesta" (an Off step with an On step later), "co2_on", "co2_off".
        """
        sched = self._scheduler
        factor = sched.acclimation_factor()
        # (time, order at the same minute, kind, text): CO₂ on before a light step, CO₂ off after it
        timed = []
        for step in sched.steps:
            at = sched.effective_time(step).strftime("%H:%M")
            if step["target"] == OFF_TARGET:
                kind = "siesta" if sched.is_siesta_off(step) else "off"
                timed.append((at, 1, kind, f"{at} · {t('off')}"))
            elif factor < 1:
                timed.append((at, 1, "on", f"{at} · {t('on')} · {step['target']} {step.get('brightness', 100) * factor:g}%"))
            else:
                timed.append((at, 1, "on", f"{at} · {t('on')} · {step['target']}"))
        control = self._device.co2_control
        if control is not None and control.enabled:
            for on, off, _after_siesta in control.intervals():
                timed.append((f"{on:%H:%M}", 0, "co2_on", f"{on:%H:%M} · {t('co2_on')}"))
                timed.append((f"{off:%H:%M}", 2, "co2_off", f"{off:%H:%M} · {t('co2_off')}"))
        return [
            {"time": at, "kind": kind, "text": text}
            for at, _, kind, text in sorted(timed, key=lambda x: (x[0], x[1]))
        ]

    @property
    def native_value(self) -> str:
        if not self._scheduler.steps:
            return t("no_steps")
        summary = " | ".join(e["text"] for e in self._timeline())
        acc = self._device.acclimation
        if acc is not None and acc.running:
            summary += f" {t('with_acclimation')}"
        return summary if len(summary) <= 255 else summary[:252] + "..."

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        attrs: dict[str, Any] = {
            f"step_{i + 1}": self._scheduler.describe(step)
            for i, step in enumerate(self._scheduler.steps)
        }
        # For cards: the same timeline as the state, with each entry's kind, and the steps as configured
        attrs["timeline"] = self._timeline()
        attrs["schedule"] = [{**s, "key": step_key(s)} for s in self._scheduler.config_steps]
        control = self._device.co2_control
        if control is not None and control.enabled:
            on, off, why = control.window()
            attrs["co2"] = why if on is None else t("co2_window_attr", on=f"{on:%H:%M}", off=f"{off:%H:%M}")
        return attrs


class WeekAquaPower(WeekAquaEntity, SensorEntity):
    """Total power like the app's 'Total power' slider (100 % = maximum)."""

    _attr_translation_key = "power"
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_suggested_display_precision = 0

    def __init__(self, device) -> None:
        super().__init__(device, "power")

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self.async_on_remove(self._device.add_listener(self.async_write_ha_state))

    @property
    def native_value(self) -> float:
        return round(total_power(self._device.levels), 1)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {"limit_active": self._device.power_limit}


class WeekAquaAcclimationSensor(WeekAquaEntity, SensorEntity):
    """'70% · 1 h 30 min shorter', 'Paused · …', 'Not running' or 'Finished'."""

    _attr_translation_key = "acclimation"

    def __init__(self, device) -> None:
        super().__init__(device, "acclimation_status")
        self._acc = device.acclimation

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self.async_on_remove(self._acc.add_listener(self.async_write_ha_state))

    @property
    def native_value(self) -> str:
        return self._acc.summary()

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        acc = self._acc
        if not acc.running:
            return {"finished": acc.state["finished"]} if acc.state["finished"] else {}
        nxt, ends = acc.next_change(), acc.ends()
        return {
            "brightness": acc.brightness(),
            "light_period_shorter_minutes": acc.shorter_minutes(),
            "day": acc.days() + 1,
            "stage": f"{acc.stage() + 1} of {acc.total_stages() + 1}",
            "next_change": nxt.isoformat() if nxt else None,
            "back_to_normal": ends.isoformat() if ends else None,
            "started": acc.state["started"],
            "paused": acc.paused,
            # Pending algae check-in ("algae" / "step_back"), with the brightness of the stage before
            "question": acc.state.get("question"),
            "previous_brightness": acc.values(acc.stage() - 1)[0] if acc.stage() > 0 else None,
            "interval_days": int(acc.settings["interval_days"]),
            # For cards: every stage with the date it starts (moves with pauses), the last one = normal
            "stage_index": acc.stage(),
            "stages": [
                {
                    "from": acc.date_of_stage(i).isoformat(),
                    "brightness": acc.values(i)[0],
                    "shorter_minutes": acc.values(i)[1],
                }
                for i in range(acc.total_stages() + 1)
            ],
            # What each On step uses now, e.g. "15:00 Nature 70%": "R 36% G 70% B 36% UV 0% · power 61%"
            "on_steps": {
                f"{s['time']} {s['target']} {s.get('brightness', 100) * acc.brightness() / 100:g}%":
                    self._device.scheduler.describe_levels(s)
                for s in self._device.scheduler.steps
                if s["target"] != OFF_TARGET
            },
        }


class WeekAquaLastCommand(WeekAquaEntity, SensorEntity, RestoreEntity):
    """When a command last reached the light (diagnostic).

    After a restart or reload it keeps the last time and the last attempt
    until there's a newer one; the *_since_start counters start from zero.
    """

    _attr_translation_key = "last_command"
    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _ATTEMPT_ATTRS = ("last_attempt", "last_attempt_command", "last_attempt_result")

    def __init__(self, device) -> None:
        super().__init__(device, "last_command")
        self._restored_value: datetime | None = None
        self._restored_attempt: dict[str, Any] = {}

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        if (last := await self.async_get_last_state()) is not None:
            self._restored_value = dt_util.parse_datetime(last.state)
            self._restored_attempt = {k: last.attributes.get(k) for k in self._ATTEMPT_ATTRS}
        self.async_on_remove(self._device.add_connection_listener(self.async_write_ha_state))

    @property
    def native_value(self):
        return self._device.last_success or self._restored_value

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        d = self._device
        if d.last_attempt is None and self._restored_attempt:
            attempt = self._restored_attempt
        else:
            attempt = {
                "last_attempt": dt_util.as_local(d.last_attempt).isoformat() if d.last_attempt else None,
                "last_attempt_command": d.last_attempt_what,
                "last_attempt_result": None if d.last_attempt_ok is None else (t("delivered") if d.last_attempt_ok else t("failed", error=d.last_error)),
            }
        return {
            **attempt,
            "delivered_since_start": d.sent_ok,
            "failed_since_start": d.sent_failed,
            "retries_since_start": d.retries,
            "note": t("delivered_note"),
        }


class WeekAquaCO2Schedule(WeekAquaEntity, SensorEntity):
    """Today's CO₂ window when CO₂ control is on, e.g. '14:00–20:00 (6 h)'."""

    _attr_translation_key = "co2_schedule"

    def __init__(self, device) -> None:
        super().__init__(device, "co2_schedule")
        self._control = device.co2_control

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self.async_on_remove(self._device.scheduler.add_listener(self.async_write_ha_state))

    @property
    def available(self) -> bool:
        return self._control.enabled

    @property
    def native_value(self) -> str:
        return self._control.summary()

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        on, off, _ = self._control.window()
        return {
            "on_at": on.isoformat() if on else None,
            "off_at": off.isoformat() if off else None,
            "on_before_first_on_step_minutes": self._control.on_before,
            "off_before_last_off_step_minutes": self._control.off_before,
            "max_hours": self._control.max_hours,
            "siesta": "off" if self._control.siesta_off else "keep",
            "siesta_on_before_minutes": self._control.siesta_on_before,
            "siesta_pauses": [f"{a:%H:%M}–{b:%H:%M}" for a, b in self._control.pauses()],
            "co2_entity": self._control.entity_id,
        }


class WeekAquaStepChannels(WeekAquaEntity, SensorEntity):
    """The channel values of the current On step (or the next one), e.g. 'R 31% G 60% B 31% UV 0%'.

    Includes the step's brightness, acclimation, the CO₂ fallback (current step
    only) and the power limit: exactly what the light gets.
    """

    _attr_translation_key = "step_channels"

    def __init__(self, device) -> None:
        super().__init__(device, "step_channels")
        self._scheduler = device.scheduler

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self.async_on_remove(self._scheduler.add_listener(self.async_write_ha_state))
        if self._device.acclimation is not None:
            self.async_on_remove(self._device.acclimation.add_listener(self.async_write_ha_state))

    def _pick(self):
        """(step, 'now' or 'next', when) for the On step to show."""
        sched = self._scheduler
        if not sched.steps:
            return None
        step, when = sched.last_step()
        if step is not None and step["target"] != OFF_TARGET:
            return step, "now", when
        # During an Off step (or before the first step): the next On step
        for nstep, nwhen in sched._occurrences(dt_util.now(), False):
            if nstep["target"] != OFF_TARGET:
                return nstep, "next", nwhen
        return None

    @property
    def native_value(self) -> str | None:
        picked = self._pick()
        if picked is None:
            return None
        from .device import describe_levels

        step, which, _ = picked
        return describe_levels(self._scheduler.step_levels(step, include_co2=which == "now"))

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        picked = self._pick()
        if picked is None:
            return {}
        sched = self._scheduler
        step, which, when = picked
        levels = sched.step_levels(step, include_co2=which == "now")
        normal = step.get("brightness", 100)
        acc = sched.acclimation_factor()
        co2 = sched.co2_factor() if which == "now" else 1.0
        reasons = []
        if acc < 1:
            uv = sched.acclimation_uv_factor()
            reasons.append(t("reason_acclimation", percent=f"{acc * 100:g}") + (t("reason_uv_held", percent=f"{round(uv * 100):g}") if uv < acc else ""))
        if co2 < 1:
            reasons.append(t("reason_co2", percent=self._device.co2.fallback))
        brightness = f"{round(normal * acc * co2, 1):g}%"
        if reasons:
            brightness = t("brightness_with_reasons", brightness=brightness, reasons=", ".join(reasons), normal=normal)
        attrs = {
            "applies": t("applies_now") if which == "now" else t("applies_next"),
            "step": f"{step['time']} · {step['target']}",
            "starts": dt_util.as_local(when).isoformat(),
            "brightness": brightness,
            "power": f"{total_power(levels):.0f}%",
            "levels": {"R": levels[0], "G": levels[1], "B": levels[2], "UV": levels[3]},
            "levels_note": t("levels_note"),
        }
        if which == "next" and sched.co2 is not None and sched.co2.enabled:
            attrs["co2_note"] = t("co2_note")
        return attrs


class WeekAquaLightPlan(WeekAquaEntity, SensorEntity):
    """Today's planned light in full-power hours, with the day's curve for charts."""

    _attr_translation_key = "light_plan"
    _attr_native_unit_of_measurement = "h"
    _attr_suggested_display_precision = 1
    # The curve is large and only useful for today: keep it out of the database
    _unrecorded_attributes = frozenset({"curve"})

    def __init__(self, device) -> None:
        super().__init__(device, "light_plan")
        self._scheduler = device.scheduler
        self._summary: dict[str, Any] = {}

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self.async_on_remove(self._scheduler.add_listener(self._refresh))
        if self._device.acclimation is not None:
            self.async_on_remove(self._device.acclimation.add_listener(self._refresh))
        # A new day can have other steps (weekdays) and acclimation stages
        self.async_on_remove(
            async_track_time_change(self.hass, self._new_day, hour=0, minute=0, second=30)
        )
        self._refresh()

    @callback
    def _new_day(self, _now) -> None:
        self._refresh()

    @callback
    def _refresh(self) -> None:
        from .lightplan import summary

        self._summary = summary(self._scheduler)
        self.async_write_ha_state()

    @property
    def native_value(self) -> float | None:
        return self._summary.get("planned_full_power_hours")

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        s = dict(self._summary)
        s.pop("planned_full_power_hours", None)
        s["note"] = t("plan_note")
        return s


class WeekAquaLightToday(WeekAquaEntity, SensorEntity, RestoreEntity):
    """Light actually delivered today, in full-power hours (resets at midnight)."""

    _attr_translation_key = "light_today"
    _attr_native_unit_of_measurement = "h"
    _attr_suggested_display_precision = 2
    _attr_state_class = SensorStateClass.TOTAL_INCREASING

    def __init__(self, device) -> None:
        super().__init__(device, "light_today")

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        if (last := await self.async_get_last_state()) is not None:
            try:
                self._device.restore_light(float(last.state), last.attributes.get("date"))
            except ValueError:
                pass
        self.async_on_remove(self._device.add_listener(self.async_write_ha_state))
        # Keep counting while the light stays the same
        self.async_on_remove(
            async_track_time_interval(self.hass, self._tick, timedelta(minutes=5))
        )

    @callback
    def _tick(self, _now) -> None:
        self.async_write_ha_state()

    @property
    def native_value(self) -> float:
        return round(self._device.light_so_far(), 3)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        from .lightplan import planned_until_now

        return {
            "date": dt_util.now().date().isoformat(),
            "planned_until_now": round(planned_until_now(self._device.scheduler), 2),
            "note": t("today_note"),
        }


class WeekAquaFade(WeekAquaEntity, SensorEntity):
    """The running fade: 'Sunrise to Nature · 23 min left', or 'No fade'."""

    _attr_translation_key = "fade"

    def __init__(self, device) -> None:
        super().__init__(device, "fade")

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self.async_on_remove(self._device.add_listener(self.async_write_ha_state))
        # Time left and progress change by themselves
        self.async_on_remove(async_track_time_interval(self.hass, self._tick, timedelta(seconds=30)))

    @callback
    def _tick(self, _now) -> None:
        if self._device.fade_info is not None:
            self.async_write_ha_state()

    def _label(self, levels) -> str:
        if not any(levels):
            return t("off")
        return self._device.preset_for(levels) or t("fade_custom")

    def _kind(self, info) -> str:
        if not any(info["to"]):
            return t("fade_sunset")
        if not any(info["from"]):
            return t("fade_sunrise")
        return t("fade_change")

    @property
    def native_value(self) -> str:
        info = self._device.fade_info
        if info is None or not self._device.fading:
            return t("fade_none")
        left = max(0.0, info["duration"] - (dt_util.utcnow() - info["began"]).total_seconds())
        from .acclimation import describe_minutes

        left_text = describe_minutes(left / 60) if left >= 60 else t("fade_under_minute")
        if not any(info["to"]):
            return t("fade_state_off", kind=self._kind(info), left=left_text)
        return t("fade_state", kind=self._kind(info), target=self._label(info["to"]), left=left_text)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        from .device import describe_levels

        info = self._device.fade_info
        if info is None or not self._device.fading:
            last = self._device.last_fade
            if not last:
                return {"active": False}
            return {
                "active": False,
                "last_fade": t(
                    "fade_last",
                    target=self._label(last["to"]),
                    source=last["source"],
                    ended=f"{dt_util.as_local(last['ended']):%H:%M}",
                    how=t("fade_completed") if last["completed"] else t("fade_interrupted"),
                ),
            }
        elapsed = (dt_util.utcnow() - info["began"]).total_seconds()
        smooth = {0.5: "smooth_fine", 10.0: "smooth_medium", 30.0: "smooth_coarse", 60.0: "smooth_very_coarse"}
        steps = max(1, int(info["duration"] / max(0.5, info["interval"])))
        return {
            "active": True,
            "from": describe_levels(info["from"]),
            "to": describe_levels(info["to"]),
            "target": self._label(info["to"]),
            "started": dt_util.as_local(info["began"]).isoformat(),
            "ends": dt_util.as_local(info["began"] + timedelta(seconds=info["duration"])).isoformat(),
            "duration_minutes": round(info["duration"] / 60, 1),
            "progress": f"{min(100, round(elapsed / info['duration'] * 100))}%",
            "curve": t("curve_perceptual" if info["curve"] == "perceptual" else "curve_linear"),
            "smoothness": t(smooth.get(float(info["interval"]), "smooth_medium")),
            "step_every_seconds": round(info["duration"] / steps, 1),
            "source": info["source"],
        }


class WeekAquaLastWaterChange(WeekAquaEntity, SensorEntity):
    """The date of the last water change (the Water changed button), with when the next is due."""

    _attr_translation_key = "last_water_change"
    _attr_device_class = SensorDeviceClass.DATE
    _unrecorded_attributes = frozenset({"history"})

    def __init__(self, device) -> None:
        super().__init__(device, "last_water_change")
        self._tank = device.tank

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self.async_on_remove(self._tank.add_listener(self.async_write_ha_state))

    @property
    def native_value(self):
        return self._tank.last_water_change

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        tank = self._tank
        nxt = tank.next_water_change()
        return {
            "days_since": tank.days_since_water_change(),
            "every_days": tank.water_change_days or None,
            "next_due": nxt.isoformat() if nxt else None,
            "due": tank.water_change_due(),
            "snoozed_until": tank.snoozed["water"].isoformat() if "water" in tank.snoozed else None,
            **tank.water_change_stats(),
        }


class WeekAquaTank(WeekAquaEntity, SensorEntity):
    """The tank's volume, with its details, equipment and the entities linked to it (for the panel)."""

    _attr_translation_key = "tank"
    _attr_device_class = SensorDeviceClass.VOLUME_STORAGE
    _attr_native_unit_of_measurement = UnitOfVolume.LITERS
    _attr_suggested_display_precision = 0
    _unrecorded_attributes = frozenset({
        "length", "width", "height", "setup_date", "age_days", "substrate", "notes", "equipment", "livestock", "linked",
    })

    def __init__(self, device) -> None:
        super().__init__(device, "tank")
        self._tank = device.tank

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self.async_on_remove(self._tank.add_listener(self.async_write_ha_state))

    @property
    def native_value(self):
        return self._tank.info.get("volume")

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        tank = self._tank
        info = tank.info
        device = self._device
        return {
            "length": info.get("length"),
            "width": info.get("width"),
            "height": info.get("height"),
            "setup_date": info.get("setup_date"),
            "age_days": tank.tank_age_days(),
            "substrate": info.get("substrate"),
            "notes": info.get("notes"),
            "equipment": [tank.equipment_state(item) for item in tank.equipment],
            "livestock": list(tank.livestock),
            # Entities set elsewhere in Configure (filter, CO₂ plug, water temperature), shown with the equipment
            "linked": {
                "filter": getattr(device, "filter_entity", None),
                "co2": device.co2.entity_id if device.co2.enabled else None,
                "temperature": tank.temp_entity,
            },
        }
