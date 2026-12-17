"""Acclimation program: bring a tank up to its normal schedule over weeks.

Brightness starts at `start_brightness` % of the schedule's own brightness and
rises by `brightness_step` % every `interval_days`. The photoperiod starts
`shorten` minutes shorter (Off steps run earlier) and gets `shorten_step`
minutes longer every interval. Both stop at the normal schedule: when they get
there the program finishes by itself, so forgetting about it is harmless.

Settings live in the config entry options (Configure). Progress (start date,
pauses) lives in a Store, so pausing doesn't reload the integration.

Algae check-in: `ALGAE_CHECK_DAYS` days into each new stage (at the morning
reminder time; on a stage's last day if stages are shorter) you're asked whether
new algae appeared (notification, phone alert with Yes/No, the panel). Yes asks
whether to go back one stage; Yes again steps back (`async_step_back`). The
pending question is `state["question"]` ("algae" / "step_back"); answer it with
`async_answer` (the `acclimation_answer` action, the panel, the phone buttons).
Each climb to a stage is asked once (`state["algae_asked"]` = stage + its date).
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import date, timedelta
import logging
import math
from typing import Any

from homeassistant.components import persistent_notification
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers.event import async_track_time_change
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .texts import format_date, t

_LOGGER = logging.getLogger(__name__)

DEFAULTS: dict[str, Any] = {
    "start_brightness": 60,
    "brightness_step": 10,
    "interval_days": 7,
    "shorten": 120,
    "shorten_step": 30,
    # UV follows the square of the brightness share (60 % -> UV 36 %), so it starts
    # lower and catches up, still reaching normal with everything else.
    "uv_holdback": False,
}
STORE_VERSION = 1
ALGAE_CHECK_DAYS = 3  # days into a new stage
ALGAE_CHECK_HOUR = 10  # same time as the tank's morning reminders
ACTION_PREFIX = "WEEKAQUA"  # phone buttons: WEEKAQUA|<unique_base>|acclimation|yes|no


def describe_minutes(minutes: float) -> str:
    """'1 h 30 min', '2 h', '45 min'"""
    minutes = int(round(minutes))
    hours, rest = divmod(minutes, 60)
    if hours and rest:
        return t("hours_minutes", hours=hours, minutes=rest)
    if hours:
        return t("hours", hours=hours)
    return t("minutes", minutes=rest)


class Acclimation:
    """Where the program is, and what it does to the schedule today."""

    def __init__(self, hass: HomeAssistant, entry_id: str, settings: dict | None) -> None:
        self.hass = hass
        self.entry_id = entry_id
        self.settings: dict[str, Any] = {**DEFAULTS, **(settings or {})}
        self._store: Store = Store(hass, STORE_VERSION, f"weekaqua.acclimation.{entry_id}")
        self.state: dict[str, Any] = {
            "started": None,  # ISO date the program started
            "paused_since": None,  # ISO date, while paused
            "paused_days": 0,  # days spent paused before the current pause
            "finished": None,  # ISO date it finished
            "stage_notified": None,  # last stage a notification was sent for
            "question": None,  # pending algae check-in question: "algae" or "step_back"
            "algae_asked": None,  # "<stage>:<date the stage started>" last asked about
        }
        self._listeners: list[Callable[[], None]] = []
        self._unsub: Callable[[], None] | None = None
        self._unsubs: list[Callable[[], None]] = []
        self.device = None  # set at setup: alerts, light updates after stepping back

    # ---- persistence and listeners -----------------------------------

    async def async_load(self) -> None:
        if data := await self._store.async_load():
            self.state.update(data)

    async def _save(self) -> None:
        await self._store.async_save(self.state)

    @callback
    def add_listener(self, listener: Callable[[], None]) -> Callable[[], None]:
        """Called when the program's effect on the schedule may have changed."""
        self._listeners.append(listener)
        return lambda: self._listeners.remove(listener)

    @callback
    def _notify(self) -> None:
        for listener in list(self._listeners):
            listener()

    @callback
    def start_daily_check(self) -> None:
        self._unsub = async_track_time_change(
            self.hass, self._daily, hour=0, minute=0, second=10
        )
        self._unsubs.append(async_track_time_change(
            self.hass, self._algae_check, hour=ALGAE_CHECK_HOUR, minute=0, second=0
        ))
        self._unsubs.append(self.hass.bus.async_listen("mobile_app_notification_action", self._phone_action))

    @callback
    def stop_daily_check(self) -> None:
        if self._unsub:
            self._unsub()
            self._unsub = None
        while self._unsubs:
            self._unsubs.pop()()

    @callback
    def _daily(self, _now) -> None:
        self.hass.async_create_task(self.async_check())

    # ---- state ------------------------------------------------------

    @property
    def running(self) -> bool:
        """Started and not finished (it may be paused)."""
        return self.state["started"] is not None and self.state["finished"] is None

    @property
    def paused(self) -> bool:
        return self.running and self.state["paused_since"] is not None

    @staticmethod
    def _today() -> date:
        return dt_util.now().date()

    def days(self) -> int:
        """Days the program has been running, not counting pauses."""
        if not self.running:
            return 0
        start = date.fromisoformat(self.state["started"])
        end = date.fromisoformat(self.state["paused_since"]) if self.paused else self._today()
        return max(0, (end - start).days - self.state["paused_days"])

    def total_stages(self) -> int:
        s = self.settings
        need_b = (
            math.ceil((100 - s["start_brightness"]) / s["brightness_step"])
            if s["start_brightness"] < 100 and s["brightness_step"] > 0
            else 0
        )
        need_p = (
            math.ceil(s["shorten"] / s["shorten_step"])
            if s["shorten"] > 0 and s["shorten_step"] > 0
            else 0
        )
        return max(need_b, need_p)

    def stage(self) -> int:
        return min(self.days() // max(1, int(self.settings["interval_days"])), self.total_stages())

    def values(self, stage: int) -> tuple[float, float]:
        """(brightness %, minutes shorter) at a stage."""
        s = self.settings
        brightness = min(100.0, s["start_brightness"] + stage * s["brightness_step"])
        shorter = max(0.0, s["shorten"] - stage * s["shorten_step"])
        return brightness, shorter

    def brightness(self) -> float:
        """Percent of the schedule's brightness to use now (100 = normal)."""
        return self.values(self.stage())[0] if self.running else 100.0

    def uv_brightness(self, brightness: float | None = None) -> float:
        """Percent of the schedule's UV to use (equals brightness() without UV hold-back)."""
        b = self.brightness() if brightness is None else brightness
        return b * b / 100 if self.settings.get("uv_holdback") else b

    def shorter_minutes(self) -> float:
        """How many minutes earlier Off steps run now (0 = normal)."""
        return self.values(self.stage())[1] if self.running else 0.0

    def date_of_stage(self, stage: int) -> date | None:
        if not self.running:
            return None
        start = date.fromisoformat(self.state["started"])
        paused = self.state["paused_days"]
        if self.paused:
            paused += (self._today() - date.fromisoformat(self.state["paused_since"])).days
        return start + timedelta(days=stage * int(self.settings["interval_days"]) + paused)

    def next_change(self) -> date | None:
        if not self.running or self.paused or self.stage() >= self.total_stages():
            return None
        return self.date_of_stage(self.stage() + 1)

    def ends(self) -> date | None:
        return self.date_of_stage(self.total_stages())

    def summary(self) -> str:
        """Short text for the sensor."""
        if self.state["finished"]:
            return t("acc_finished")
        if not self.running:
            return t("acc_not_running")
        brightness, shorter = self.values(self.stage())
        text = f"{brightness:g}%"
        if self.settings.get("uv_holdback") and brightness < 100:
            text += t("acc_uv", percent=f"{round(self.uv_brightness(brightness)):g}")
        if shorter:
            text += t("acc_shorter", minutes=describe_minutes(shorter))
        return (t("acc_paused") if self.paused else "") + text

    # ---- actions ------------------------------------------------------

    async def async_start(self) -> None:
        """Start (or restart) from the beginning today."""
        self.state.update(
            started=self._today().isoformat(),
            paused_since=None,
            paused_days=0,
            finished=None,
            stage_notified=0,
            algae_asked=None,
        )
        self._drop_question()
        await self._save()
        brightness, shorter = self.values(0)
        self._message(
            t("acc_started_title"),
            t(
                "acc_started",
                brightness=f"{brightness:g}",
                shorter=t("acc_started_shorter", minutes=describe_minutes(shorter)) if shorter else "",
                interval=self.settings["interval_days"],
                end=format_date(self.ends(), year=True),
            ),
        )
        self._notify()

    async def async_stop(self) -> None:
        """Stop and go back to the normal schedule."""
        was_running = self.running
        self.state.update(started=None, paused_since=None, paused_days=0, finished=None, stage_notified=None)
        self._drop_question()
        await self._save()
        if was_running:
            self._message(t("acc_stopped_title"), t("acc_stopped"))
        self._notify()

    def plan(self, settings: dict[str, Any] | None = None, start: date | None = None) -> list[str]:
        """One line per stage: 'From 16 Oct: 60% · 2 h shorter'."""
        preview = Acclimation.__new__(Acclimation)
        preview.settings = {**self.settings, **(settings or {})}
        start = start or (
            date.fromisoformat(self.state["started"]) if self.running and settings is None else self._today()
        )
        paused = self.state["paused_days"] if self.running and settings is None else 0
        lines = []
        for stage in range(preview.total_stages() + 1):
            brightness, shorter = preview.values(stage)
            day = start + timedelta(days=stage * int(preview.settings["interval_days"]) + paused)
            uv = (
                t("acc_uv", percent=f"{round(brightness * brightness / 100):g}")
                if preview.settings.get("uv_holdback") and brightness < 100 else ""
            )
            what = t("plan_normal") if stage == preview.total_stages() else (
                f"{brightness:g}%{uv}" + (t("acc_shorter", minutes=describe_minutes(shorter)) if shorter else "")
            )
            mark = t("plan_now") if self.running and settings is None and stage == self.stage() else ""
            lines.append(t("plan_line", date=format_date(day), what=what + mark))
        return lines

    async def async_step_back(self) -> None:
        """Go back to the previous stage (e.g. algae appeared) and stay there a full interval."""
        if not self.running or self.stage() == 0:
            return
        interval = int(self.settings["interval_days"])
        target_days = (self.stage() - 1) * interval
        # Count the extra time as paused: the previous stage now lasts a full interval from today
        self.state["paused_days"] += self.days() - target_days
        self.state["stage_notified"] = self.stage()
        self._drop_question()
        await self._save()
        brightness, shorter = self.values(self.stage())
        self._message(
            t("acc_back_title"),
            t(
                "acc_back",
                brightness=f"{brightness:g}",
                period=t("acc_step_shorter", minutes=describe_minutes(shorter)) if shorter else "",
                next=format_date(self.next_change()),
                end=format_date(self.ends(), year=True),
            ),
        )
        self._notify()

    async def async_shift(self, days: int) -> None:
        """Move the program forward (+) or back (−) by days, e.g. to speed it up.

        Never before day 1; past the end it finishes at the normal schedule.
        """
        if not self.running or not days:
            return
        current = self.days()
        target = max(0, current + int(days))
        # Count the difference as (negative) pause time: dates move with it
        self.state["paused_days"] += current - target
        self.state["stage_notified"] = self.stage()
        await self._save()
        if self.stage() >= self.total_stages():
            await self.async_check()  # finishes and tells the user
            return
        brightness, shorter = self.values(self.stage())
        self._message(
            t("acc_shift_title"),
            t(
                "acc_shift",
                days=f"{int(days):+d}",
                brightness=f"{brightness:g}",
                period=t("acc_step_shorter", minutes=describe_minutes(shorter)) if shorter else "",
                next=format_date(self.next_change()) if self.next_change() else "–",
                end=format_date(self.ends(), year=True),
            ),
        )
        self._notify()

    def keep_stage_with(self, settings: dict[str, Any]) -> None:
        """New settings for a running program: keep the current stage.

        Only the length of the stages from here on changes (e.g. a longer
        interval to slow it down); days already spent in this stage count.
        """
        if not self.running:
            self.settings = {**self.settings, **settings}
            return
        stage = self.stage()
        in_stage = self.days() - stage * int(self.settings["interval_days"])
        self.settings = {**self.settings, **settings}
        new_interval = int(self.settings["interval_days"])
        target = min(stage, self.total_stages()) * new_interval + min(in_stage, new_interval - 1)
        self.state["paused_days"] += self.days() - target

    async def async_save_state(self) -> None:
        await self._save()

    async def async_pause(self) -> None:
        if self.running and not self.paused:
            self.state["paused_since"] = self._today().isoformat()
            await self._save()
            self._notify()

    async def async_resume(self) -> None:
        if self.paused:
            paused_since = date.fromisoformat(self.state["paused_since"])
            self.state["paused_days"] += (self._today() - paused_since).days
            self.state["paused_since"] = None
            await self._save()
            self._notify()

    async def async_check(self) -> None:
        """Daily (and at startup): step up, or finish, and tell the user once."""
        if not self.running:
            return
        stage = self.stage()
        if stage >= self.total_stages():
            self.state["finished"] = self._today().isoformat()
            self._drop_question()
            await self._save()
            self._message(t("acc_finished_title"), t("acc_finished_msg"))
            _LOGGER.info("Acclimation finished")
            self._notify()
            return
        if stage != self.state.get("stage_notified"):
            self.state["stage_notified"] = stage
            self._drop_question()
            await self._save()
            brightness, shorter = self.values(stage)
            nxt = self.next_change()
            self._message(
                t("acc_step_title"),
                t(
                    "acc_step",
                    brightness=f"{brightness:g}",
                    period=t("acc_step_shorter", minutes=describe_minutes(shorter)) if shorter else t("acc_step_normal_period"),
                    next=t("acc_next", date=format_date(nxt)) if nxt else "",
                    end=format_date(self.ends(), year=True),
                ),
            )
            _LOGGER.info("Acclimation stage %s: %s%%, %s min shorter", stage, brightness, shorter)
            self._notify()

    # ---- algae check-in ---------------------------------------------------------------

    def _ask_key(self) -> str:
        return f"{self.stage()}:{self.date_of_stage(self.stage()).isoformat()}"

    def algae_check_due(self) -> bool:
        """Whether to ask about algae now: some days into a stage that raised the light, not asked yet."""
        if not self.running or self.paused or self.stage() == 0 or self.state.get("question"):
            return False
        interval = max(1, int(self.settings["interval_days"]))
        in_stage = self.days() - self.stage() * interval
        return in_stage >= min(ALGAE_CHECK_DAYS, interval - 1) and self.state.get("algae_asked") != self._ask_key()

    @callback
    def _algae_check(self, _now) -> None:
        if self.algae_check_due():
            self.hass.async_create_task(self.async_ask_algae())

    async def async_ask_algae(self) -> None:
        stage = self.stage()
        self.state["question"] = "algae"
        self.state["algae_asked"] = self._ask_key()
        await self._save()
        days = (self._today() - self.date_of_stage(stage)).days
        self._ask(t("algae_title"), t("algae_msg", brightness=f"{self.values(stage)[0]:g}", days=days))
        _LOGGER.info("Acclimation stage %s: asking about algae", stage)
        self._notify()

    async def async_answer(self, yes: bool) -> bool:
        """Answer the pending question. False if there is none."""
        question = self.state.get("question")
        if not question or not self.running:
            return False
        self._drop_question()
        if question == "algae" and yes:
            self.state["question"] = "step_back"
            await self._save()
            previous = self.stage() - 1
            self._ask(t("algae_back_title"), t(
                "algae_back_msg", brightness=f"{self.values(previous)[0]:g}", days=int(self.settings["interval_days"])))
        elif question == "step_back" and yes:
            await self._save()
            await self.async_step_back()
            if self.device is not None:
                await self.device.scheduler.apply_current(min_transition=300, source=t("src_acclimation"))
        else:
            await self._save()
            _LOGGER.info("Acclimation: no algae / staying at this stage")
        self._notify()
        return True

    @callback
    def _drop_question(self) -> None:
        if self.state.get("question"):
            self.state["question"] = None
            persistent_notification.async_dismiss(self.hass, f"weekaqua_algae_{self.entry_id}")

    def _ask(self, title: str, message: str) -> None:
        persistent_notification.async_create(
            self.hass, message, title=title, notification_id=f"weekaqua_algae_{self.entry_id}"
        )
        if self.device is not None:
            action = f"{ACTION_PREFIX}|{self.device.unique_base}|acclimation|"
            self.device.alert("algae", title, message, actions=[
                {"action": action + "yes", "title": t("answer_yes")},
                {"action": action + "no", "title": t("answer_no")},
            ])

    async def _phone_action(self, event: Event) -> None:
        parts = str(event.data.get("action") or "").split("|")
        if (self.device is None or len(parts) != 4 or parts[0] != ACTION_PREFIX
                or parts[1] != self.device.unique_base or parts[2] != "acclimation"):
            return
        await self.async_answer(parts[3] == "yes")

    def _message(self, title: str, message: str) -> None:
        persistent_notification.async_create(
            self.hass,
            message,
            title=f"Week Aqua: {title}",  # title already translated
            notification_id=f"weekaqua_acclimation_{self.entry_id}",
        )
