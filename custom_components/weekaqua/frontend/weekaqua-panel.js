/*
 * Week Aqua panel: lighting, the day's schedule, acclimation and spectrum controls.
 * Served and registered by the Week Aqua integration (type: custom:weekaqua-panel).
 *
 * Finds its entities itself (platform "weekaqua" + translation key), so it works
 * whatever the entity IDs are. With several lights, set `device_id`.
 */

const I18N = {
  en: {
    brand: "AQUARIUM LIGHTING", connected: "Connected", disconnected: "Connection unavailable",
    unavailable: "Unavailable", fading: "Fading", light_on: "Light on", lights_off: "Lights off",
    output: "{v}% output", turn_on: "Turn light on", turn_off: "Turn light off",
    offline_warning: "The light is not connected. Controls are unavailable; schedule details may be out of date.",
    up_next: "Up next", schedule_paused: "Schedule paused", no_step: "No scheduled step available",
    step_channels: "Step channels", scheduled_spectrum: "Scheduled spectrum", brightness: "Brightness",
    output_short: "Output", step_unavailable: "Step channel data is unavailable.",
    schedule: "Schedule", photo: "Photo", maintenance: "Maintenance", feeding: "Feed", active: "Active", off: "Off",
    stops_co2: "Off also stops CO₂", resume_schedule: "Resume schedule",
    acclimation_day: "Acclimation · day {day} · stage {stage} of {stages}", next_change: "Next change {date}",
    fph_title: "Full-power hours · acclimation", planned_now: "h / day planned now",
    day_stage: "Day {day} · {stage} · Finish {finish}", paused: "Paused", running: "Running", stage: "Stage {n}",
    current: "CURRENT", stage_tip: "Stage {n}: {h} full-power hours/day · {what}", current_plan: "current plan",
    estimate: "estimate", today_accumulated: "Today accumulated",
    fph_note: "Teal = the integration's plan for today. Other stages (≈) are estimates from each stage's brightness and light period, anchored to today's curve.<br>1 full-power hour = 1 hour at 100% output, or 2 hours at 50%. This is relative output, not PAR/DLI. The CO₂ fallback is left out.",
    todays_light: "Today's light", accumulated: "{a} h accumulated · {p} h planned so far",
    comparison_unavailable: "Comparison unavailable", plan_unavailable: "Light plan unavailable", now: "Now",
    full_day_plan: "Full-day plan {h} h · {from}–{until}",
    plan_note: "Relative full-power hours, not measured PAR/DLI. Forecast supplied by the integration; the CO₂ fallback is left out.",
    current_label: "Current", next_label: "Next", in_time: "{h} h {m} min",
    adjust: "Adjust acclimation", finish: "Finish {date}", pause_acc: "Pause acclimation", resume_acc: "Resume acclimation",
    days_to_move: "Days to move", advance: "Advance {n} days", go_back: "Go back {n} days",
    finish_or_today: "Finish {date}, or today if that completes it", finish_stops: "Finish {date} · stops at day 1",
    move_note: "Moves your current day and finish date together. Brightness follows the configured stages. Pause holds the current level and stops counting days.",
    moved_forward: "Acclimation moved forward by {n} day(s).", moved_back: "Acclimation moved back by {n} day(s).",
    choose_days: "Choose 1–60 whole days.", back_to_schedule: "Back to schedule",
    troubleshooting: "Connection & troubleshooting", last_delivered: "Last delivered write: {t}",
    latest_attempt: "Latest attempt: {r} · Failures {f} · Retries {x}",
    delivered_note: "Delivered means the Bluetooth write succeeded; the light can't confirm it applied it.",
    resend: "Re-send state", sync: "Sync clock",
    co2_ready: "CO₂ ready", co2_off: "CO₂ off", co2_warming: "CO₂ warming up", co2_unavailable: "CO₂ plug unavailable",
    too_hot: "The water is {t} °C: the light is held at {dim} % until it's below {back} °C.",
    water_change: "Water change", water_never: "not recorded yet", water_days: "{n} days ago", water_today: "today",
    water_due: "due", water_record: "Record water change", water_date: "Date", water_amount: "Amount (%)", water_avg: "every {n} days on average", water_30_pct: "{p}% changed in the last 30 days", water_30_count: "{n} in the last 30 days", water_history: "Recent water changes", tank_title: "Tank & equipment", tank_volume: "Volume (L)", tank_size: "Size", tank_length: "Length (cm)", tank_width: "Width (cm)", tank_height: "Height (cm)", tank_setup: "Set up on", tank_substrate: "Substrate", tank_notes: "Notes", tank_edit: "Edit tank details", tank_empty: "Add the tank's volume, size and setup date, and its equipment.", age_days: "{n} days", age_months: "{n} mo", age_years: "{y} y {m} mo", equipment: "Equipment", eq_add: "Add equipment", eq_name: "Name", eq_kind: "Kind", eq_model: "Model", eq_installed: "Installed on", eq_entity: "Linked entity (shows its live state)", eq_every: "Service every (days, 0 = no reminder)", eq_serviced: "Serviced", eq_due: "service due", eq_ago: "serviced {n} days ago", eq_today: "serviced today", eq_installed_on: "installed {date}", live_status: "Live status", litres: "{n} L", kind_filter: "Filter", kind_heater: "Heater", kind_co2: "CO₂ system", kind_light: "Light", kind_pump: "Pump", kind_air: "Air pump", kind_sensor: "Sensor", kind_other: "Other", linked_filter: "Filter", linked_co2: "CO₂", linked_temperature: "Water", kind_lily_pipe: "Lily pipe", eq_canister_size: "CO₂ canister size", eq_unit: "Unit", unit_kg: "kg", unit_l: "L", eq_diffuser: "CO₂ diffuser", diff_inline: "Inline diffuser", diff_reactor: "Reactor", diff_in_tank: "In-tank diffuser", canister_info: "{size} {unit} canister", livestock: "Livestock", ls_add: "Add livestock", ls_name: "Name or species", ls_count: "Count", ls_added: "Added on", ls_added_on: "added {date}", lk_fish: "Fish", lk_shrimp: "Shrimp", lk_snail: "Snails", lk_other: "Other", snooze_later: "In 3 hours", snooze_tomorrow: "Tomorrow", snoozed_until: "reminder snoozed until {t}", algae_q: "New algae since the light went up to {b}%?", algae_back_q: "Go back one stage, to {b}%, for {n} days?", answer_yes: "Yes", answer_no: "No",
    edit_schedule: "Edit schedule", add_step: "Add a step", save: "Save", cancel: "Cancel", edit: "Edit",
    remove: "Remove", sure: "Sure?", off_step: "Off", time: "Time", light: "Light", fade_min: "Fade (min)",
    every_day: "every day", sun_note: "Sun-based steps and days are changed under Configure → Schedule.",
    co2_schedule: "CO₂ {s}", spectrum_controls: "Spectrum & manual controls", choose_preset: "Choose a preset…",
    fan: "Fan", manual_note: "Manual changes override the schedule until its next step. Use Back to schedule to return to it now.",
    not_found: "No Week Aqua light found. Is the integration set up?",
    timeline_label: "Daily schedule", siesta: "siesta",
  },
  ru: {
    brand: "ОСВЕЩЕНИЕ АКВАРИУМА", connected: "Подключено", disconnected: "Нет связи",
    unavailable: "Недоступно", fading: "Плавный переход", light_on: "Свет включён", lights_off: "Свет выключен",
    output: "мощность {v}%", turn_on: "Включить свет", turn_off: "Выключить свет",
    offline_warning: "Светильник не подключён. Управление недоступно; данные расписания могут быть устаревшими.",
    up_next: "Далее", schedule_paused: "Расписание на паузе", no_step: "Нет запланированных шагов",
    step_channels: "Каналы шага", scheduled_spectrum: "Спектр по расписанию", brightness: "Яркость",
    output_short: "Мощность", step_unavailable: "Данные о каналах шага недоступны.",
    schedule: "Расписание", photo: "Фото", maintenance: "Обслуживание", feeding: "Кормление", active: "Вкл", off: "Выкл",
    stops_co2: "Выключение останавливает и CO₂", resume_schedule: "Возобновить расписание",
    acclimation_day: "Акклиматизация · день {day} · этап {stage} из {stages}", next_change: "Следующее изменение {date}",
    fph_title: "Часы полной мощности · акклиматизация", planned_now: "ч / день по плану сейчас",
    day_stage: "День {day} · {stage} · Окончание {finish}", paused: "На паузе", running: "Идёт", stage: "Этап {n}",
    current: "СЕЙЧАС", stage_tip: "Этап {n}: {h} ч полной мощности в день · {what}", current_plan: "текущий план",
    estimate: "оценка", today_accumulated: "Накоплено сегодня",
    fph_note: "Бирюзовый — план интеграции на сегодня. Остальные этапы (≈) — оценка по яркости и длине светового дня каждого этапа, от сегодняшней кривой.<br>1 час полной мощности = 1 час на 100% или 2 часа на 50%. Это относительная величина, не PAR/DLI. Запасная яркость при неготовом CO₂ не учитывается.",
    todays_light: "Свет сегодня", accumulated: "Накоплено {a} ч · по плану к этому времени {p} ч",
    comparison_unavailable: "Сравнение недоступно", plan_unavailable: "План освещения недоступен", now: "Сейчас",
    full_day_plan: "План на день {h} ч · {from}–{until}",
    plan_note: "Относительные часы полной мощности, а не измеренные PAR/DLI. Прогноз интеграции; запасная яркость при неготовом CO₂ не учитывается.",
    current_label: "Сейчас", next_label: "Далее", in_time: "{h} ч {m} мин",
    adjust: "Настройка акклиматизации", finish: "Окончание {date}", pause_acc: "Приостановить акклиматизацию", resume_acc: "Возобновить акклиматизацию",
    days_to_move: "Сдвинуть на дней", advance: "Вперёд на {n} дн.", go_back: "Назад на {n} дн.",
    finish_or_today: "Окончание {date}, или сегодня, если это её завершает", finish_stops: "Окончание {date} · не раньше первого дня",
    move_note: "Сдвигает текущий день и дату окончания вместе. Яркость следует настроенным этапам. Пауза сохраняет текущий уровень и не считает дни.",
    moved_forward: "Акклиматизация сдвинута вперёд на {n} дн.", moved_back: "Акклиматизация сдвинута назад на {n} дн.",
    choose_days: "Выберите от 1 до 60 целых дней.", back_to_schedule: "Вернуть расписание",
    troubleshooting: "Связь и устранение неполадок", last_delivered: "Последняя доставленная команда: {t}",
    latest_attempt: "Последняя попытка: {r} · Ошибок {f} · Повторов {x}",
    delivered_note: "«Доставлено» значит, что запись по Bluetooth прошла; светильник не может подтвердить, что применил её.",
    resend: "Отправить заново", sync: "Синхронизировать часы",
    co2_ready: "CO₂ готов", co2_off: "CO₂ выключен", co2_warming: "CO₂ набирается", co2_unavailable: "Розетка CO₂ недоступна",
    too_hot: "Вода {t} °C: свет удерживается на {dim} %, пока она не опустится ниже {back} °C.",
    water_change: "Подмена воды", water_never: "ещё не отмечена", water_days: "{n} дн. назад", water_today: "сегодня",
    water_due: "пора", water_record: "Отметить подмену воды", water_date: "Дата", water_amount: "Объём (%)", water_avg: "в среднем раз в {n} дн.", water_30_pct: "{p}% заменено за последние 30 дней", water_30_count: "{n} за последние 30 дней", water_history: "Последние подмены воды", tank_title: "Аквариум и оборудование", tank_volume: "Объём (л)", tank_size: "Размер", tank_length: "Длина (см)", tank_width: "Ширина (см)", tank_height: "Высота (см)", tank_setup: "Запущен", tank_substrate: "Грунт", tank_notes: "Заметки", tank_edit: "Изменить данные аквариума", tank_empty: "Добавьте объём, размер и дату запуска аквариума, а также его оборудование.", age_days: "{n} дн.", age_months: "{n} мес.", age_years: "{y} г. {m} мес.", equipment: "Оборудование", eq_add: "Добавить оборудование", eq_name: "Название", eq_kind: "Тип", eq_model: "Модель", eq_installed: "Установлено", eq_entity: "Связанный объект (показывает текущее состояние)", eq_every: "Обслуживание каждые (дней, 0 = без напоминаний)", eq_serviced: "Обслужено", eq_due: "пора обслужить", eq_ago: "обслужено {n} дн. назад", eq_today: "обслужено сегодня", eq_installed_on: "установлено {date}", live_status: "Текущее состояние", litres: "{n} л", kind_filter: "Фильтр", kind_heater: "Нагреватель", kind_co2: "Система CO₂", kind_light: "Светильник", kind_pump: "Помпа", kind_air: "Компрессор", kind_sensor: "Датчик", kind_other: "Другое", linked_filter: "Фильтр", linked_co2: "CO₂", linked_temperature: "Вода", kind_lily_pipe: "Лилия (флейта)", eq_canister_size: "Объём баллона CO₂", eq_unit: "Единица", unit_kg: "кг", unit_l: "л", eq_diffuser: "Диффузор CO₂", diff_inline: "Проточный диффузор", diff_reactor: "Реактор", diff_in_tank: "Диффузор в аквариуме", canister_info: "баллон {size} {unit}", livestock: "Обитатели", ls_add: "Добавить обитателей", ls_name: "Название или вид", ls_count: "Количество", ls_added: "Добавлены", ls_added_on: "добавлены {date}", lk_fish: "Рыбы", lk_shrimp: "Креветки", lk_snail: "Улитки", lk_other: "Другое", snooze_later: "Через 3 часа", snooze_tomorrow: "Завтра", snoozed_until: "напоминание отложено до {t}", algae_q: "Появились новые водоросли после повышения света до {b}%?", algae_back_q: "Вернуться на этап назад, к {b}%, на {n} дн.?", answer_yes: "Да", answer_no: "Нет",
    edit_schedule: "Изменить расписание", add_step: "Добавить шаг", save: "Сохранить", cancel: "Отмена", edit: "Изменить",
    remove: "Удалить", sure: "Точно?", off_step: "Выкл", time: "Время", light: "Свет", fade_min: "Переход (мин)",
    every_day: "каждый день", sun_note: "Шаги по солнцу и дни меняются в «Настроить» → «Расписание».",
    co2_schedule: "CO₂ {s}", spectrum_controls: "Спектр и ручное управление", choose_preset: "Выберите пресет…",
    fan: "Вентилятор", manual_note: "Ручные изменения действуют до следующего шага расписания. «Вернуть расписание» возвращает к нему сразу.",
    not_found: "Светильник Week Aqua не найден. Интеграция настроена?",
    timeline_label: "Расписание на день", siesta: "сиеста",
  },
  de: { brand: "AQUARIENBELEUCHTUNG", connected: "Verbunden", disconnected: "Verbindung nicht verfügbar", unavailable: "Nicht verfügbar", fading: "Überblendung", light_on: "Licht an", lights_off: "Licht aus", output: "{v}% Leistung", turn_on: "Licht einschalten", turn_off: "Licht ausschalten", offline_warning: "Die Lampe ist nicht verbunden. Die Bedienelemente sind nicht verfügbar; Zeitplanangaben sind möglicherweise veraltet.", up_next: "Als Nächstes", schedule_paused: "Zeitplan pausiert", no_step: "Kein geplanter Schritt vorhanden", step_channels: "Kanäle des Schritts", scheduled_spectrum: "Geplantes Spektrum", brightness: "Helligkeit", output_short: "Leistung", step_unavailable: "Kanaldaten des Schritts sind nicht verfügbar.", schedule: "Zeitplan", photo: "Foto", maintenance: "Wartung", feeding: "Füttern", active: "Aktiv", off: "Aus", stops_co2: "Aus stoppt auch CO₂", resume_schedule: "Zeitplan fortsetzen", acclimation_day: "Eingewöhnung · Tag {day} · Stufe {stage} von {stages}", next_change: "Nächste Änderung {date}", fph_title: "Volllaststunden · Eingewöhnung", planned_now: "h / Tag aktuell geplant", day_stage: "Tag {day} · {stage} · Ende {finish}", paused: "Pausiert", running: "Läuft", stage: "Stufe {n}", current: "AKTUELL", stage_tip: "Stufe {n}: {h} Volllaststunden/Tag · {what}", current_plan: "aktueller Plan", estimate: "Schätzung", today_accumulated: "Heute erreicht", fph_note: "Türkis = der Plan der Integration für heute. Andere Stufen (≈) sind Schätzungen aus Helligkeit und Beleuchtungsdauer der jeweiligen Stufe, ausgerichtet an der heutigen Kurve.<br>1 Volllaststunde = 1 Stunde bei 100 % Leistung oder 2 Stunden bei 50 %. Das ist relative Leistung, nicht PAR/DLI. Die CO₂-Ersatzhelligkeit ist nicht berücksichtigt.", todays_light: "Licht heute", accumulated: "{a} h erreicht · {p} h bisher geplant", comparison_unavailable: "Vergleich nicht verfügbar", plan_unavailable: "Lichtplan nicht verfügbar", now: "Jetzt", full_day_plan: "Plan für den ganzen Tag {h} h · {from}–{until}", plan_note: "Relative Volllaststunden, kein gemessenes PAR/DLI. Prognose der Integration; die CO₂-Ersatzhelligkeit ist nicht berücksichtigt.", current_label: "Aktuell", next_label: "Nächster", in_time: "{h} h {m} min", adjust: "Eingewöhnung anpassen", finish: "Ende {date}", pause_acc: "Eingewöhnung pausieren", resume_acc: "Eingewöhnung fortsetzen", days_to_move: "Tage verschieben", advance: "{n} Tage vor", go_back: "{n} Tage zurück", finish_or_today: "Ende {date}, oder heute, wenn sie damit abgeschlossen ist", finish_stops: "Ende {date} · hält bei Tag 1", move_note: "Verschiebt deinen aktuellen Tag und das Enddatum gemeinsam. Die Helligkeit folgt den eingestellten Stufen. Pausieren hält die aktuelle Stufe und zählt keine Tage weiter.", moved_forward: "Eingewöhnung um {n} Tag(e) vorgezogen.", moved_back: "Eingewöhnung um {n} Tag(e) zurückgesetzt.", choose_days: "Wähle 1–60 ganze Tage.", back_to_schedule: "Zurück zum Zeitplan", troubleshooting: "Verbindung & Fehlerbehebung", last_delivered: "Letzter zugestellter Schreibvorgang: {t}", latest_attempt: "Letzter Versuch: {r} · Fehler {f} · Wiederholungen {x}", delivered_note: "Zugestellt heißt, das Schreiben über Bluetooth hat geklappt; die Lampe kann nicht bestätigen, dass sie es übernommen hat.", resend: "Zustand erneut senden", sync: "Uhr synchronisieren", co2_ready: "CO₂ bereit", co2_off: "CO₂ aus", co2_warming: "CO₂ läuft an", co2_unavailable: "CO₂-Steckdose nicht verfügbar", too_hot: "Das Wasser hat {t} °C: Die Lampe wird auf {dim} % gehalten, bis es unter {back} °C liegt.", water_change: "Wasserwechsel", water_never: "noch nicht erfasst", water_days: "vor {n} Tagen", water_today: "heute", water_due: "fällig", water_record: "Wasserwechsel erfassen", water_date: "Datum", water_amount: "Menge (%)", water_avg: "im Schnitt alle {n} Tage", water_30_pct: "{p}% in den letzten 30 Tagen gewechselt", water_30_count: "{n} in den letzten 30 Tagen", water_history: "Letzte Wasserwechsel", tank_title: "Aquarium & Technik", tank_volume: "Volumen (L)", tank_size: "Größe", tank_length: "Länge (cm)", tank_width: "Breite (cm)", tank_height: "Höhe (cm)", tank_setup: "Eingerichtet am", tank_substrate: "Bodengrund", tank_notes: "Notizen", tank_edit: "Aquariumdaten bearbeiten", tank_empty: "Trage Volumen, Größe und Einrichtungsdatum des Aquariums sowie seine Technik ein.", age_days: "{n} Tage", age_months: "{n} Mon.", age_years: "{y} J. {m} Mon.", equipment: "Technik", eq_add: "Technik hinzufügen", eq_name: "Name", eq_kind: "Art", eq_model: "Modell", eq_installed: "Installiert am", eq_entity: "Verknüpfte Entität (zeigt ihren aktuellen Zustand)", eq_every: "Wartung alle (Tage, 0 = keine Erinnerung)", eq_serviced: "Gewartet", eq_due: "Wartung fällig", eq_ago: "vor {n} Tagen gewartet", eq_today: "heute gewartet", eq_installed_on: "installiert {date}", live_status: "Aktueller Zustand", litres: "{n} L", kind_filter: "Filter", kind_heater: "Heizer", kind_co2: "CO₂-Anlage", kind_light: "Beleuchtung", kind_pump: "Pumpe", kind_air: "Luftpumpe", kind_sensor: "Sensor", kind_other: "Sonstiges", linked_filter: "Filter", linked_co2: "CO₂", linked_temperature: "Wasser", kind_lily_pipe: "Lily Pipe", eq_canister_size: "CO₂-Flaschengröße", eq_unit: "Einheit", unit_kg: "kg", unit_l: "L", eq_diffuser: "CO₂-Diffusor", diff_inline: "Inline-Diffusor", diff_reactor: "Reaktor", diff_in_tank: "Diffusor im Becken", canister_info: "{size} {unit} Flasche", livestock: "Besatz", ls_add: "Besatz hinzufügen", ls_name: "Name oder Art", ls_count: "Anzahl", ls_added: "Eingesetzt am", ls_added_on: "eingesetzt {date}", lk_fish: "Fische", lk_shrimp: "Garnelen", lk_snail: "Schnecken", lk_other: "Sonstiges", snooze_later: "In 3 Stunden", snooze_tomorrow: "Morgen", snoozed_until: "Erinnerung verschoben bis {t}", algae_q: "Neue Algen, seit das Licht auf {b}% erhöht wurde?", algae_back_q: "Eine Stufe zurück auf {b}% für {n} Tage?", answer_yes: "Ja", answer_no: "Nein", edit_schedule: "Zeitplan bearbeiten", add_step: "Schritt hinzufügen", save: "Speichern", cancel: "Abbrechen", edit: "Bearbeiten", remove: "Entfernen", sure: "Sicher?", off_step: "Aus", time: "Uhrzeit", light: "Licht", fade_min: "Überblendung (min)", every_day: "jeden Tag", sun_note: "Sonnenbasierte Schritte und Tage änderst du unter Konfigurieren → Zeitplan.", co2_schedule: "CO₂ {s}", spectrum_controls: "Spektrum & manuelle Steuerung", choose_preset: "Preset wählen…", fan: "Lüfter", manual_note: "Manuelle Änderungen gelten bis zum nächsten Schritt des Zeitplans. Mit Zurück zum Zeitplan kehrst du sofort zu ihm zurück.", not_found: "Keine Week Aqua Lampe gefunden. Ist die Integration eingerichtet?", timeline_label: "Tageszeitplan", siesta: "Siesta" },
  uz: { brand: "AKVARIUM YORITISHI", connected: "Ulangan", disconnected: "Ulanish mavjud emas", unavailable: "Mavjud emas", fading: "Silliq oʻtish", light_on: "Chiroq yoniq", lights_off: "Chiroq oʻchiq", output: "{v}% quvvat", turn_on: "Chiroqni yoqish", turn_off: "Chiroqni oʻchirish", offline_warning: "Chiroq ulanmagan. Boshqaruv mavjud emas; jadval maʼlumotlari eskirgan boʻlishi mumkin.", up_next: "Keyingisi", schedule_paused: "Jadval pauzada", no_step: "Rejalashtirilgan qadam yoʻq", step_channels: "Qadam kanallari", scheduled_spectrum: "Rejalashtirilgan spektr", brightness: "Yorqinlik", output_short: "Quvvat", step_unavailable: "Qadam kanallari maʼlumotlari mavjud emas.", schedule: "Jadval", photo: "Foto", maintenance: "Texnik xizmat", feeding: "Oziqlantirish", active: "Faol", off: "Oʻchiq", stops_co2: "Oʻchirish CO₂ ni ham toʻxtatadi", resume_schedule: "Jadvalni davom ettirish", acclimation_day: "Moslashtirish · {day}-kun · {stage}/{stages}-pogʻona", next_change: "Keyingi oʻzgarish: {date}", fph_title: "Toʻliq quvvat soatlari · moslashtirish", planned_now: "h / kun hozir rejalashtirilgan", day_stage: "{day}-kun · {stage} · Tugash: {finish}", paused: "Pauzada", running: "Ishlamoqda", stage: "{n}-pogʻona", current: "JORIY", stage_tip: "{n}-pogʻona: kuniga {h} toʻliq quvvat soati · {what}", current_plan: "joriy reja", estimate: "taxmin", today_accumulated: "Bugun toʻplangan", fph_note: "Feruza rang = integratsiyaning bugungi rejasi. Boshqa pogʻonalar (≈) har bir pogʻonaning yorqinligi va yorugʻlik davridan bugungi egri chiziqqa tayanib hisoblangan taxminlar.<br>1 toʻliq quvvat soati = 100% quvvatda 1 soat yoki 50% da 2 soat. Bu nisbiy quvvat, PAR/DLI emas. CO₂ zaxira rejimi hisobga olinmagan.", todays_light: "Bugungi yorugʻlik", accumulated: "{a} h toʻplandi · hozirgacha {p} h rejalashtirilgan", comparison_unavailable: "Taqqoslash mavjud emas", plan_unavailable: "Yorugʻlik rejasi mavjud emas", now: "Hozir", full_day_plan: "Kunlik reja {h} h · {from}–{until}", plan_note: "Nisbiy toʻliq quvvat soatlari, oʻlchangan PAR/DLI emas. Prognozni integratsiya beradi; CO₂ zaxira rejimi hisobga olinmagan.", current_label: "Joriy", next_label: "Keyingi", in_time: "{h} h {m} min", adjust: "Moslashtirishni sozlash", finish: "Tugash: {date}", pause_acc: "Moslashtirishni pauza qilish", resume_acc: "Moslashtirishni davom ettirish", days_to_move: "Surish uchun kunlar", advance: "{n} kun oldinga", go_back: "{n} kun orqaga", finish_or_today: "Tugash: {date} yoki agar shu bilan yakunlansa, bugun", finish_stops: "Tugash: {date} · 1-kunda toʻxtaydi", move_note: "Joriy kun va tugash sanasini birga suradi. Yorqinlik sozlangan pogʻonalarga amal qiladi. Pauza joriy darajani saqlaydi va kunlarni sanashni toʻxtatadi.", moved_forward: "Moslashtirish {n} kun oldinga surildi.", moved_back: "Moslashtirish {n} kun orqaga surildi.", choose_days: "1–60 butun kun tanlang.", back_to_schedule: "Jadvalga qaytish", troubleshooting: "Ulanish va muammolarni bartaraf etish", last_delivered: "Oxirgi yetkazilgan yozish: {t}", latest_attempt: "Oxirgi urinish: {r} · Xatolar {f} · Qayta urinishlar {x}", delivered_note: "Yetkazildi — Bluetooth orqali yozish muvaffaqiyatli boʻldi degani; chiroq uni qoʻllaganini tasdiqlay olmaydi.", resend: "Holatni qayta yuborish", sync: "Soatni sinxronlash", co2_ready: "CO₂ tayyor", co2_off: "CO₂ oʻchiq", co2_warming: "CO₂ tayyorlanmoqda", co2_unavailable: "CO₂ rozetkasi mavjud emas", too_hot: "Suv harorati {t} °C: u {back} °C dan pastga tushmaguncha chiroq {dim} % da ushlab turiladi.", water_change: "Suv almashtirish", water_never: "hali qayd etilmagan", water_days: "{n} kun oldin", water_today: "bugun", water_due: "vaqti keldi", water_record: "Suv almashtirishni qayd etish", water_date: "Sana", water_amount: "Hajm (%)", water_avg: "oʻrtacha har {n} kunda", water_30_pct: "soʻnggi 30 kunda {p}% almashtirildi", water_30_count: "soʻnggi 30 kunda {n} marta", water_history: "Soʻnggi suv almashtirishlar", tank_title: "Akvarium va jihozlar", tank_volume: "Hajm (L)", tank_size: "Oʻlcham", tank_length: "Uzunlik (sm)", tank_width: "Kenglik (sm)", tank_height: "Balandlik (sm)", tank_setup: "Ishga tushirilgan", tank_substrate: "Grunt", tank_notes: "Eslatmalar", tank_edit: "Akvarium maʼlumotlarini tahrirlash", tank_empty: "Akvariumning hajmi, oʻlchami, ishga tushirilgan sanasi va jihozlarini qoʻshing.", age_days: "{n} kun", age_months: "{n} oy", age_years: "{y} yil {m} oy", equipment: "Jihozlar", eq_add: "Jihoz qoʻshish", eq_name: "Nomi", eq_kind: "Turi", eq_model: "Model", eq_installed: "Oʻrnatilgan sana", eq_entity: "Bogʻlangan obyekt (joriy holatini koʻrsatadi)", eq_every: "Xizmat har (kun, 0 = eslatmasiz)", eq_serviced: "Xizmat koʻrsatildi", eq_due: "xizmat vaqti keldi", eq_ago: "{n} kun oldin xizmat koʻrsatilgan", eq_today: "bugun xizmat koʻrsatilgan", eq_installed_on: "{date} da oʻrnatilgan", live_status: "Joriy holat", litres: "{n} L", kind_filter: "Filtr", kind_heater: "Isitgich", kind_co2: "CO₂ tizimi", kind_light: "Chiroq", kind_pump: "Nasos", kind_air: "Kompressor", kind_sensor: "Sensor", kind_other: "Boshqa", linked_filter: "Filtr", linked_co2: "CO₂", linked_temperature: "Suv", kind_lily_pipe: "Lily pipe (shisha naycha)", eq_canister_size: "CO₂ ballon hajmi", eq_unit: "Birlik", unit_kg: "kg", unit_l: "L", eq_diffuser: "CO₂ diffuzori", diff_inline: "Quvurdagi diffuzor", diff_reactor: "Reaktor", diff_in_tank: "Akvarium ichidagi diffuzor", canister_info: "{size} {unit} ballon", livestock: "Akvarium aholisi", ls_add: "Aholi qoʻshish", ls_name: "Nomi yoki turi", ls_count: "Soni", ls_added: "Qoʻshilgan sana", ls_added_on: "{date} da qoʻshilgan", lk_fish: "Baliqlar", lk_shrimp: "Krevetkalar", lk_snail: "Shilliqqurtlar", lk_other: "Boshqa", snooze_later: "3 soatdan keyin", snooze_tomorrow: "Ertaga", snoozed_until: "eslatma {t} gacha qoldirildi", algae_q: "Yorugʻlik {b}% gacha oshirilgandan beri yangi suvoʻtlar paydo boʻldimi?", algae_back_q: "Bir pogʻona orqaga, {b}% ga, {n} kunga qaytilsinmi?", answer_yes: "Ha", answer_no: "Yoʻq", edit_schedule: "Jadvalni tahrirlash", add_step: "Qadam qoʻshish", save: "Saqlash", cancel: "Bekor qilish", edit: "Tahrirlash", remove: "Oʻchirib tashlash", sure: "Ishonchingiz komilmi?", off_step: "Oʻchirish", time: "Vaqt", light: "Yorugʻlik", fade_min: "Silliq oʻtish (min)", every_day: "har kuni", sun_note: "Quyoshga bogʻliq qadamlar va kunlar Sozlash → Jadval boʻlimida oʻzgartiriladi.", co2_schedule: "CO₂ {s}", spectrum_controls: "Spektr va qoʻlda boshqarish", choose_preset: "Andozani tanlang…", fan: "Ventilyator", manual_note: "Qoʻlda qilingan oʻzgarishlar jadvalning keyingi qadamigacha amal qiladi. Hozir jadvalga qaytish uchun Jadvalga qaytish tugmasidan foydalaning.", not_found: "Week Aqua chirogʻi topilmadi. Integratsiya sozlanganmi?", timeline_label: "Kunlik jadval", siesta: "siyesta" }
};

// [domain, translation key] of everything the card uses
const KEYS = {
  light: ["light", null], connection: ["binary_sensor", "connection"], co2_ready: ["binary_sensor", "co2_ready"],
  schedule: ["switch", "schedule"], acclimation_switch: ["switch", "acclimation"],
  maintenance_mode: ["switch", "maintenance_mode"], photo_mode: ["switch", "photo_mode"], feeding_mode: ["switch", "feeding_mode"],
  next_step: ["sensor", "next_step"], current_step: ["sensor", "current_step"], schedule_steps: ["sensor", "schedule_steps"],
  power: ["sensor", "power"], acclimation: ["sensor", "acclimation"], last_command: ["sensor", "last_command"],
  co2_schedule: ["sensor", "co2_schedule"], step_channels: ["sensor", "step_channels"], light_plan: ["sensor", "light_plan"],
  light_today: ["sensor", "light_today"], fade: ["sensor", "fade"],
  red: ["number", "channel_red"], green: ["number", "channel_green"], blue: ["number", "channel_blue"], uv: ["number", "channel_uv"],
  fan: ["number", "fan"], preset: ["select", "preset"],
  back_to_schedule: ["button", "back_to_schedule"], resend: ["button", "resend"], sync_clock: ["button", "sync_clock"],
  water_too_hot: ["binary_sensor", "water_too_hot"], last_water_change: ["sensor", "last_water_change"], tank: ["sensor", "tank"],
  water_changed: ["button", "water_changed"],
};

const STYLE = ':host{display:block}*{box-sizing:border-box}ha-card{overflow:hidden;border-radius:20px;background:var(--ha-card-background,var(--card-background-color));color:var(--primary-text-color);box-shadow:var(--ha-card-box-shadow);border:1px solid var(--divider-color)}button,input,select,textarea{font:inherit}button{cursor:pointer;color:inherit}button:disabled,input:disabled,select:disabled{cursor:default;opacity:.45}button:focus-visible,summary:focus-visible,select:focus-visible{outline:2px solid #55c6b2;outline-offset:3px}ha-icon{--mdc-icon-size:21px;display:inline-flex}.hero{padding:23px 23px 20px;background:linear-gradient(125deg,rgba(38,166,154,.15),rgba(57,116,157,.04));border-bottom:1px solid var(--divider-color)}.top,.line,.channel-label{display:flex;align-items:center;justify-content:space-between;gap:12px}.brand{font-size:11px;letter-spacing:2px;font-weight:700;color:var(--secondary-text-color)}h2{margin:8px 0 7px;font-size:25px;letter-spacing:-.7px;font-weight:650}.subtitle,.muted{font-size:12px;color:var(--secondary-text-color);line-height:1.55}.dot{display:inline-block;width:7px;height:7px;border-radius:50%;background:#62bba2;margin-right:5px}.dot.offline{background:#ed9b63}.power{width:48px;height:48px;border-radius:50%;border:1px solid var(--divider-color);background:var(--card-background-color)}.power.active{background:#237d70;color:white;border-color:transparent}.hero-state{display:flex;align-items:center;gap:8px}.pill{font-size:11px;font-weight:600;padding:5px 9px;border-radius:7px;background:rgba(38,166,154,.12);color:var(--primary-text-color)}.body{padding:20px 23px}.section-label{font-size:10px;letter-spacing:1.5px;text-transform:uppercase;font-weight:700;color:var(--secondary-text-color)}.next{margin:7px 0 17px;font-size:14px;font-weight:600;line-height:1.5}.next time{color:#319f8b;font-variant-numeric:tabular-nums;margin-right:8px}.timeline{display:grid;gap:5px;margin:0 0 20px}.event{min-width:0;border-top:3px solid #67bcb0;padding-top:10px}.event.co2{border-color:#849cc8}.event.end{border-color:#869096}.event.siesta{border-color:#b9a36a}.event b{display:block;font-size:13px;font-variant-numeric:tabular-nums}.event span{display:block;font-size:11px;line-height:1.5;color:var(--secondary-text-color);margin-top:4px}.step-spectrum{margin:0 0 20px;padding:14px;border:1px solid var(--divider-color);border-radius:12px}.step-name{font-size:13px;font-weight:600;margin:8px 0 14px}.step-bars{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:13px 18px}.step-track{height:5px;border-radius:4px;background:var(--divider-color);margin-top:8px;overflow:hidden}.step-track div{height:100%;border-radius:4px;background:var(--channel)}.step-meta{font-size:11px;color:var(--secondary-text-color);line-height:1.6;margin-top:13px}.step-note{font-size:10px;color:var(--secondary-text-color);line-height:1.5;margin-top:5px}.controls{display:grid;grid-template-columns:repeat(auto-fit,minmax(96px,1fr));gap:8px}.control{border:1px solid var(--divider-color);border-radius:12px;background:transparent;display:flex;flex-direction:column;align-items:flex-start;gap:10px;padding:12px;font-size:12px;text-align:left}.control.active{background:rgba(38,166,154,.10);border-color:rgba(38,166,154,.38)}.control small{font-size:10px;color:var(--secondary-text-color);display:block;margin-top:3px}.notice{margin-top:15px;border-radius:11px;padding:11px 12px;background:rgba(111,167,99,.09);font-size:12px;line-height:1.6}.notice strong{font-weight:600}.stats{display:flex;flex-wrap:wrap;gap:7px 16px;margin-top:15px;font-size:11px;color:var(--secondary-text-color)}.stats span{display:flex;gap:5px;align-items:center}.stats ha-icon{--mdc-icon-size:15px}.expand{display:flex;align-items:center;justify-content:space-between;width:100%;border:0;border-top:1px solid var(--divider-color);background:transparent;padding:15px 23px;font-size:12px;text-align:left}.spectrum{padding:3px 23px 22px}.channel{margin-top:16px}.channel-label{font-size:12px}.channel-label span{border-left:3px solid var(--channel);padding-left:8px}.channel-label b{font-size:11px;font-weight:600;color:var(--secondary-text-color)}input[type=range]{width:100%;accent-color:var(--channel,#48ae9c);height:26px;margin:5px 0 0;cursor:pointer}select{width:100%;padding:11px;border:1px solid var(--divider-color);border-radius:9px;background:var(--card-background-color);color:var(--primary-text-color);margin-top:14px}.resume{display:flex;align-items:center;justify-content:center;gap:8px;margin-top:15px;width:100%;padding:11px;background:#237d70;color:white;border:0;border-radius:10px;font-size:12px}.error{margin-top:12px;color:var(--error-color);font-size:12px}.warning{font-size:12px;line-height:1.6;padding:11px;border-radius:9px;background:rgba(224,153,65,.12);margin-bottom:15px}.brightness{margin:15px 0 0}.footer-note{font-size:11px;line-height:1.55;color:var(--secondary-text-color);margin-top:14px}.days{width:75px;margin:10px;padding:8px;background:var(--card-background-color);color:inherit;border:1px solid var(--divider-color);border-radius:7px}@media(max-width:360px){.hero,.body{padding:18px}.spectrum{padding:3px 18px 18px}.control{padding:10px}.event b{font-size:12px}.event span{font-size:10px}}';

const COLORS = { red: "#ed6f7d", green: "#66cfa0", blue: "#78aaff", uv: "#b995ef", power: "#d5ac64" };

class WeekAquaPanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._open = false;
    this._busy = false;
    this._error = "";
    this._notice = "";
    this._days = 1;
    this._schedOpen = false;
    this._form = null;
    this._confirmRemove = null;
    this._waterForm = null;
    this._waterOpen = false;
    this._confirmWater = null;
    this._tankOpen = false;
    this._tankForm = null;
    this._eqForm = null;
    this._confirmEq = null;
    this._lsForm = null;
    this._confirmLs = null;
    this._ids = {};
    this._seen = {};
    this.shadowRoot.addEventListener("click", (e) => this._click(e));
    this.shadowRoot.addEventListener("change", (e) => this._change(e));
    this.shadowRoot.addEventListener("toggle", (e) => { if (e.target.tagName === "DETAILS") this._diag = e.target.open; }, true);
  }

  static getStubConfig() { return {}; }

  setConfig(config) {
    this._config = { ...config };
    this._entitiesRef = null;
    this._seen = {};
    this._render();
  }

  set hass(hass) {
    this._hass = hass;
    if (hass.entities !== this._entitiesRef) this._resolve();
    // Only redraw when one of our entities (or the CO₂ plug, linked equipment, or the language) changed
    const ids = [...Object.values(this._ids), this._co2Plug(), ...this._live().map((l) => l.entity)].filter(Boolean);
    const lang = hass.locale?.language || hass.language;
    const changed = lang !== this._lang || ids.some((id) => hass.states[id] !== this._seen[id]);
    if (!changed) return;
    this._lang = lang;
    for (const id of ids) this._seen[id] = hass.states[id];
    if (!this.shadowRoot.activeElement?.matches("input,select,textarea")) this._render();
  }

  connectedCallback() {
    this._timer = setInterval(() => { if (!this.shadowRoot.activeElement?.matches("input,select")) this._render(); }, 60000);
  }

  disconnectedCallback() { clearInterval(this._timer); clearTimeout(this._noticeTimer); }

  getCardSize() { return this._open ? 12 : 8; }

  getGridOptions() { return { columns: 12, rows: "auto", min_columns: 6 }; }

  // ---- finding our entities ------------------------------------------------

  _resolve() {
    this._entitiesRef = this._hass.entities;
    const ours = Object.values(this._hass.entities || {}).filter((e) => e.platform === "weekaqua");
    const device = this._config.device_id || ours.find((e) => e.entity_id.startsWith("light."))?.device_id;
    this._device = device;
    const mine = ours.filter((e) => e.device_id === device);
    this._ids = {};
    for (const [key, [domain, tkey]] of Object.entries(KEYS)) {
      const found = mine.find((e) => e.entity_id.startsWith(domain + ".") && (tkey === null || e.translation_key === tkey));
      if (found) this._ids[key] = found.entity_id;
    }
    this._seen = {};
  }

  _co2Plug() { return this._attr("co2_ready").co2_entity; }
  _entity(key) { const id = this._ids[key]; return id ? this._hass.states[id] : undefined; }
  _state(key) { return this._entity(key)?.state ?? "unavailable"; }
  _attr(key) { return this._entity(key)?.attributes ?? {}; }
  _valid(key) { return !["unavailable", "unknown"].includes(this._state(key)); }

  // ---- helpers ----------------------------------------------------------------

  _t(key, vars = {}) {
    const code = (this._lang || "en").toLowerCase().split("-")[0];
    const lang = I18N[code] ? code : "en";
    const text = I18N[lang][key] ?? I18N.en[key] ?? key;
    return text.replace(/\{(\w+)\}/g, (_, k) => String(vars[k] ?? ""));
  }

  _esc(v) {
    return String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  }

  _num(v) { return Number.isFinite(Number(v)) ? Math.max(0, Math.min(100, Number(v))) : null; }
  _icon(name) { return '<ha-icon icon="mdi:' + name + '"></ha-icon>'; }

  _clock(value) {
    const d = new Date(value);
    if (isNaN(d)) return "—";
    return new Intl.DateTimeFormat(this._lang || "en", { hour: "2-digit", minute: "2-digit", hour12: false, timeZone: this._hass?.config?.time_zone }).format(d);
  }

  _date(iso, delta = 0) {
    const d = new Date(String(iso) + "T12:00:00Z");
    if (isNaN(d)) return "—";
    d.setUTCDate(d.getUTCDate() + delta);
    return d.toISOString().slice(0, 10);
  }

  _setNotice(text) {
    this._notice = text;
    clearTimeout(this._noticeTimer);
    this._noticeTimer = setTimeout(() => { this._notice = ""; this._render(); }, 8000);
  }

  // ---- actions --------------------------------------------------------------------

  async _call(domain, service, data = {}) {
    if (this._busy) return false;
    this._busy = true;
    this._error = "";
    this._render();
    try {
      await this._hass.callService(domain, service, data);
      return true;
    } catch (e) {
      this._error = e.message || String(e);
      return false;
    } finally {
      this._busy = false;
      this._render();
    }
  }

  _callEntity(domain, service, key, data = {}) {
    const id = this._ids[key];
    return id ? this._call(domain, service, { entity_id: id, ...data }) : false;
  }

  _acclimation(service, data = {}) {
    return this._call("weekaqua", service, { ...(this._device ? { device_id: this._device } : {}), ...data });
  }

  async _shift(direction) {
    const days = Number(this._days || 1);
    if (!Number.isInteger(days) || days < 1 || days > 60) {
      this._error = this._t("choose_days");
      this._render();
      return;
    }
    if (await this._acclimation("acclimation_shift", { days: days * direction })) {
      this._setNotice(this._t(direction > 0 ? "moved_forward" : "moved_back", { n: days }));
      this._render();
    }
  }

  _click(e) {
    const b = e.target.closest("[data-action]");
    if (!b || b.disabled) return;
    const a = b.dataset.action;
    if (a === "acclimation-pause") return this._acclimation("acclimation_pause");
    if (a === "acclimation-resume") return this._acclimation("acclimation_resume");
    if (a === "shift-forward") return this._shift(1);
    if (a === "shift-back") return this._shift(-1);
    if (a === "back-schedule") return this._callEntity("button", "press", "back_to_schedule");
    if (a === "water-open") { this._waterForm = this._waterForm ? null : this._newWaterForm(); this._render(); return; }
    if (a === "water-cancel") { this._waterForm = null; this._render(); return; }
    if (a === "water-save") return this._saveWater();
    if (a === "tank-toggle") { this._tankOpen = !this._tankOpen; this._tankForm = null; this._eqForm = null; this._render(); return; }
    if (a === "tank-edit") { this._tankForm = this._tankForm ? null : this._newTankForm(); this._eqForm = null; this._render(); return; }
    if (a === "tank-cancel") { this._tankForm = null; this._render(); return; }
    if (a === "tank-save") return this._saveTank();
    if (a === "eq-add") { this._eqForm = this._eqForm ? null : { kind: "filter", every_days: "0" }; this._tankForm = null; this._render(); return; }
    if (a === "eq-edit") { this._eqForm = this._eqFormFor(b.dataset.id); this._tankForm = null; this._render(); return; }
    if (a === "eq-cancel") { this._eqForm = null; this._render(); return; }
    if (a === "eq-save") return this._saveEquipment();
    if (a === "eq-serviced") return this._call("weekaqua", "equipment_serviced", { device_id: this._device, id: b.dataset.id });
    if (a === "eq-remove") {
      if (this._confirmEq !== b.dataset.id) { this._confirmEq = b.dataset.id; this._render(); return; }
      this._confirmEq = null;
      return this._call("weekaqua", "remove_equipment", { device_id: this._device, id: b.dataset.id });
    }
    if (a === "ls-add") { this._lsForm = this._lsForm ? null : { kind: "fish", count: "" }; this._render(); return; }
    if (a === "ls-edit") { this._lsForm = this._lsFormFor(b.dataset.id); this._render(); return; }
    if (a === "ls-cancel") { this._lsForm = null; this._render(); return; }
    if (a === "ls-save") return this._saveLivestock();
    if (a === "ls-remove") {
      if (this._confirmLs !== b.dataset.id) { this._confirmLs = b.dataset.id; this._render(); return; }
      this._confirmLs = null;
      return this._call("weekaqua", "remove_livestock", { device_id: this._device, id: b.dataset.id });
    }
    if (a === "snooze") {
      const data = { device_id: this._device, reminder: b.dataset.reminder };
      if (b.dataset.hours) data.hours = Number(b.dataset.hours);
      return this._call("weekaqua", "snooze_reminder", data);
    }
    if (a === "algae-yes" || a === "algae-no") return this._call("weekaqua", "acclimation_answer", { device_id: this._device, answer: a === "algae-yes" ? "yes" : "no" });
    if (a === "water-history") { this._waterOpen = !this._waterOpen; this._render(); return; }
    if (a === "water-remove") {
      if (this._confirmWater !== b.dataset.date) { this._confirmWater = b.dataset.date; this._render(); return; }
      this._confirmWater = null;
      return this._call("weekaqua", "remove_water_change", { device_id: this._device, date: b.dataset.date });
    }
    if (a === "sched-toggle") { this._schedOpen = !this._schedOpen; this._form = null; this._render(); return; }
    if (a === "step-add") { this._form = this._newForm(); this._render(); return; }
    if (a === "step-edit") { this._form = this._formFor(b.dataset.key); this._render(); return; }
    if (a === "step-cancel") { this._form = null; this._render(); return; }
    if (a === "step-save") return this._saveStep();
    if (a === "step-remove") {
      if (this._confirmRemove !== b.dataset.key) { this._confirmRemove = b.dataset.key; this._render(); return; }
      this._confirmRemove = null;
      return this._call("weekaqua", "remove_schedule_step", { device_id: this._device, step: b.dataset.key });
    }
    if (a === "resend") return this._callEntity("button", "press", "resend");
    if (a === "sync") return this._callEntity("button", "press", "sync_clock");
    if (a === "expand") { this._open = !this._open; this._render(); return; }
    if (a === "light") return this._callEntity("light", "toggle", "light");
    if (a === "toggle") return this._callEntity("switch", "toggle", b.dataset.key);
    if (a === "resume") return this._callEntity("switch", "turn_on", "schedule");
  }

  _change(e) {
    const el = e.target;
    if (el.hasAttribute("data-days")) { this._days = el.value; this._render(); return; }
    if (el.dataset.form && this._form) { this._form[el.dataset.form] = el.value; return; }
    if (el.dataset.wform && this._waterForm) { this._waterForm[el.dataset.wform] = el.value; return; }
    if (el.dataset.tform && this._tankForm) { this._tankForm[el.dataset.tform] = el.value; return; }
    if (el.dataset.eform && this._eqForm) {
      this._eqForm[el.dataset.eform] = el.value;
      if (el.dataset.eform === "kind") this._render();  // CO₂ systems have more fields
      return;
    }
    if (el.dataset.lform && this._lsForm) { this._lsForm[el.dataset.lform] = el.value; return; }
    if (el.dataset.number) this._callEntity("number", "set_value", el.dataset.number, { value: Number(el.value) });
    if (el.dataset.brightness) this._callEntity("light", "turn_on", "light", { brightness_pct: Number(el.value) });
    if (el.dataset.preset && el.value) this._callEntity("select", "select_option", "preset", { option: el.value });
  }

  // ---- sections ---------------------------------------------------------------------

  _timelineHtml() {
    const E = (v) => this._esc(v);
    const events = Array.isArray(this._attr("schedule_steps").timeline) ? this._attr("schedule_steps").timeline : [];
    if (!events.length) return "";
    const cls = { co2_on: "co2", co2_off: "co2", off: "end", siesta: "siesta", on: "" };
    return '<div class="timeline" style="grid-template-columns:repeat(' + events.length + ',minmax(0,1fr))" aria-label="' + E(this._t("timeline_label")) + '">' +
      events.map((ev) => {
        const desc = String(ev.text || "").split(" · ").slice(1).join(" · ") + (ev.kind === "siesta" ? " (" + this._t("siesta") + ")" : "");
        return '<div class="event ' + (cls[ev.kind] ?? "") + '"><b>' + E(ev.time) + "</b><span>" + E(desc) + "</span></div>";
      }).join("") + "</div>";
  }

  _stepHtml() {
    const E = (v) => this._esc(v);
    const data = this._attr("step_channels");
    const state = this._state("step_channels");
    const head = '<div class="step-spectrum"><div class="line"><div class="section-label">' + E(this._t("step_channels")) + '</div><span class="subtitle">' + E(data.applies ?? "") + "</span></div>";
    if (!this._valid("step_channels")) return head + '<div class="step-meta">' + E(this._t("step_unavailable")) + "</div></div>";
    // Raw levels (0-235) are language-independent; fall back to the text for older versions
    const raw = data.levels || {};
    const fromText = Object.fromEntries([...state.matchAll(/\b(R|G|B|UV)\s+([\d.]+)%/g)].map((m) => [m[1], Number(m[2])]));
    const labels = [["R", "red"], ["G", "green"], ["B", "blue"], ["UV", "uv"]];
    const bars = labels.map(([label, key]) => {
      const v = Number.isFinite(Number(raw[label])) ? Math.round(Number(raw[label]) / 235 * 100) : this._num(fromText[label]);
      return '<div class="step-value" style="--channel:' + COLORS[key] + '"><div class="channel-label"><span>' + label + "</span><b>" + (v == null ? "—" : E(v) + "%") + '</b></div><div class="step-track"><div style="width:' + (v ?? 0) + '%"></div></div></div>';
    }).join("");
    const meta = (data.brightness ? E(this._t("brightness")) + " " + E(data.brightness) : "") + (data.power ? " · " + E(this._t("output_short")) + " " + E(data.power) : "");
    return head + '<div class="step-name">' + E(data.step ?? this._t("scheduled_spectrum")) + '</div><div class="step-bars">' + bars + '</div><div class="step-meta">' + meta + "</div>" +
      (data.co2_note ? '<div class="step-note">' + E(data.co2_note) + "</div>" : "") + "</div>";
  }

  _acclimationChartHtml() {
    const E = (v) => this._esc(v);
    const ac = this._attr("acclimation");
    const stages = Array.isArray(ac.stages) ? ac.stages : [];
    const plan = Number(this._state("light_plan"));
    if (!(Number(ac.day) > 0) || !stages.length || !Number.isFinite(plan)) return "";
    const p = this._attr("light_plan");
    const index = Math.max(0, Math.min(stages.length - 1, Number(ac.stage_index) || 0));
    const now = stages[index];
    // Hours of light at full brightness today, from today's curve
    const curve = Array.isArray(p.curve) ? p.curve : [];
    const minutes = (t) => { const a = String(t).split(":").map(Number); return a[0] * 60 + a[1]; };
    let lit = 0;
    for (let i = 1; i < curve.length; i++) lit += (minutes(curve[i].t) - minutes(curve[i - 1].t)) * (Number(curve[i].power) + Number(curve[i - 1].power)) / 200;
    const peak = Number(p.peak_power) / 100;
    const effective = peak > 0 ? (lit || plan) / peak : 0;
    const rows = stages.map((s, i) => {
      const hours = i === index ? plan
        : plan * (Number(s.brightness) / Math.max(1, Number(now.brightness))) * Math.max(0, effective + (Number(now.shorter_minutes) - Number(s.shorter_minutes)) / 60) / Math.max(0.01, effective);
      return { i, brightness: Number(s.brightness), hours, date: String(s.from).slice(5, 10) };
    });
    const max = Math.max(1, ...rows.map((r) => r.hours)) * 1.18;
    const bars = rows.map((r) => {
      const x = 45 + r.i * 84, y = 170 - r.hours / max * 132, h = 170 - y, cur = r.i === index;
      const tip = this._t("stage_tip", { n: r.i + 1, h: r.hours.toFixed(2), what: this._t(cur ? "current_plan" : "estimate") });
      return "<g><title>" + E(tip) + '</title><rect x="' + x + '" y="' + y + '" width="52" height="' + h + '" rx="6" fill="' + (cur ? "#44bfa9" : "#8dabc2") + '" opacity="' + (cur ? 1 : 0.5) + '"/>' +
        '<text x="' + (x + 26) + '" y="' + (y - 9) + '" text-anchor="middle" fill="currentColor" font-size="13" font-weight="600">' + (cur ? "" : "≈") + r.hours.toFixed(2) + "</text>" +
        '<text x="' + (x + 26) + '" y="190" text-anchor="middle" fill="currentColor" font-size="11">' + r.brightness + "%</text>" +
        '<text x="' + (x + 26) + '" y="207" text-anchor="middle" fill="currentColor" opacity=".65" font-size="10">' + E(r.date) + "</text>" +
        (cur ? '<text x="' + (x + 26) + '" y="225" text-anchor="middle" fill="#44bfa9" font-size="10">' + E(this._t("current")) + "</text>" : "") + "</g>";
    }).join("");
    const width = Math.max(460, rows.length * 84 + 30);
    const grid = [0, 0.5, 1].map((f) => '<line x1="35" x2="' + (rows.length * 84 + 20) + '" y1="' + (170 - f * 132) + '" y2="' + (170 - f * 132) + '" stroke="currentColor" opacity=".12"/><text x="2" y="' + (174 - f * 132) + '" fill="currentColor" opacity=".65" font-size="10">' + (max * f).toFixed(1) + "</text>").join("");
    const actual = Number(this._state("light_today"));
    const valid = this._valid("light_today") && Number.isFinite(actual);
    const pct = valid && plan > 0 ? Math.min(100, actual / plan * 100) : 0;
    const status = ac.paused ? this._t("paused") : this._t("stage", { n: index + 1 });
    return '<div class="step-spectrum" style="margin-top:18px"><div class="section-label">' + E(this._t("fph_title")) + '</div>' +
      '<div style="display:flex;align-items:baseline;gap:8px;margin:12px 0 4px"><strong style="font-size:30px;font-variant-numeric:tabular-nums">' + plan.toFixed(2) + '</strong><span class="muted">' + E(this._t("planned_now")) + "</span></div>" +
      '<div class="muted">' + E(this._t("day_stage", { day: ac.day, stage: status, finish: ac.back_to_normal ?? "—" })) + "</div>" +
      '<svg viewBox="0 0 ' + width + ' 234" role="img" style="display:block;width:100%;height:auto;margin-top:12px">' + grid + bars + "</svg>" +
      '<div class="line muted"><span>' + E(this._t("today_accumulated")) + "</span><strong>" + E(valid ? actual.toFixed(2) : "—") + " / " + plan.toFixed(2) + " h</strong></div>" +
      '<div style="height:6px;border-radius:6px;background:var(--divider-color);overflow:hidden;margin-top:8px"><div style="width:' + pct + '%;height:100%;background:#44bfa9"></div></div>' +
      '<div class="footer-note">' + this._t("fph_note") + "</div></div>";
  }

  _todayHtml() {
    const E = (v) => this._esc(v);
    const plan = this._attr("light_plan"), today = this._attr("light_today");
    const actual = Number(this._state("light_today")), expected = Number(today.planned_until_now);
    const valid = this._valid("light_today") && Number.isFinite(actual) && Number.isFinite(expected);
    const curve = (plan.curve || []).filter((p) => /^\d{2}:\d{2}$/.test(p.t));
    const x = (t) => { const [h, m] = t.split(":").map(Number); return 28 + (h * 60 + m) / 1440 * 444; };
    const y = (v) => 118 - Math.max(0, Math.min(100, Number(v) || 0)) * 0.95;
    const lines = [["r", COLORS.red, "R"], ["g", COLORS.green, "G"], ["b", COLORS.blue, "B"], ["uv", COLORS.uv, "UV"], ["power", COLORS.power, this._t("output_short")]];
    const local = new Intl.DateTimeFormat("en-GB", { hour: "2-digit", minute: "2-digit", hour12: false, timeZone: this._hass.config.time_zone }).format(new Date());
    const plot = curve.length
      ? '<svg viewBox="0 0 500 150" role="img" style="width:100%;height:auto">' +
        [0, 50, 100].map((v) => '<line x1="28" x2="472" y1="' + y(v) + '" y2="' + y(v) + '" stroke="currentColor" opacity=".12"/><text x="1" y="' + (y(v) + 3) + '" fill="currentColor" font-size="9">' + v + "</text>").join("") +
        lines.map(([k, c]) => '<polyline fill="none" stroke="' + c + '" stroke-width="' + (k === "power" ? 2.5 : 1.4) + '" points="' + curve.map((p) => x(p.t) + "," + y(p[k])).join(" ") + '"/>').join("") +
        [0, 6, 12, 18, 24].map((h) => '<text x="' + (28 + h / 24 * 444) + '" y="139" text-anchor="middle" fill="currentColor" font-size="10">' + String(h).padStart(2, "0") + ":00</text>").join("") +
        '<line x1="' + x(local) + '" x2="' + x(local) + '" y1="15" y2="120" stroke="currentColor" stroke-dasharray="3 3"/><text x="' + Math.min(450, x(local) + 4) + '" y="12" fill="currentColor" font-size="10">' + E(this._t("now")) + "</text></svg>"
      : '<div class="muted">' + E(this._t("plan_unavailable")) + "</div>";
    return '<div class="step-spectrum" style="margin-top:18px"><div class="section-label">' + E(this._t("todays_light")) + '</div><div class="next">' +
      E(valid ? this._t("accumulated", { a: actual.toFixed(2), p: expected.toFixed(2) }) : this._t("comparison_unavailable")) + "</div>" + plot +
      '<div class="stats">' + lines.map(([, c, n]) => '<span style="color:' + c + '">' + E(n) + "</span>").join("") + "</div>" +
      '<div class="footer-note">' + E(this._t("full_day_plan", { h: this._state("light_plan"), from: plan.light_from || "—", until: plan.light_until || "—" })) + "<br>" + E(this._t("plan_note")) + "</div></div>";
  }

  _adjustHtml(busy) {
    const E = (v) => this._esc(v);
    const ac = this._attr("acclimation");
    if (!(Number(ac.day) > 0)) return "";
    const paused = ac.paused === true || this._state("acclimation_switch") === "off";
    const n = Number(this._days || 1), day = Number(ac.day) || 1, back = Math.min(n, Math.max(0, day - 1));
    return '<div class="notice"><div class="line"><strong>' + E(this._t("adjust")) + "</strong><span>" + E(this._t(paused ? "paused" : "running")) + "</span></div>" +
      "<div>" + E(this._t("finish", { date: ac.back_to_normal || "—" })) + "</div>" +
      '<button class="resume" data-action="' + (paused ? "acclimation-resume" : "acclimation-pause") + '" ' + busy + ">" + this._icon(paused ? "play-outline" : "pause") + E(this._t(paused ? "resume_acc" : "pause_acc")) + "</button>" +
      '<label for="wa-days">' + E(this._t("days_to_move")) + '</label><input id="wa-days" class="days" data-days type="number" min="1" max="60" step="1" value="' + E(n) + '" ' + busy + ">" +
      '<div class="controls" style="grid-template-columns:1fr 1fr"><button class="control" data-action="shift-forward" ' + busy + ">" + E(this._t("advance", { n })) + "<small>" + E(this._t("finish_or_today", { date: this._date(ac.back_to_normal, -n) })) + "</small></button>" +
      '<button class="control" data-action="shift-back" ' + (busy || (back === 0 ? "disabled" : "")) + ">" + E(this._t("go_back", { n: back })) + "<small>" + E(this._t("finish_stops", { date: this._date(ac.back_to_normal, back) })) + "</small></button></div>" +
      '<div class="footer-note">' + E(this._t("move_note")) + "</div></div>";
  }

  _diagnosticsHtml(busy) {
    const E = (v) => this._esc(v);
    const d = this._attr("last_command");
    return '<details style="margin-top:18px" ' + (this._diag ? "open" : "") + "><summary>" + E(this._t("troubleshooting")) + '</summary><div class="footer-note">' +
      E(this._t("last_delivered", { t: this._clock(this._state("last_command")) })) + "<br>" +
      E(this._t("latest_attempt", { r: d.last_attempt_result || "—", f: d.failed_since_start ?? "—", x: d.retries_since_start ?? "—" })) + "<br>" + E(this._t("delivered_note")) +
      '</div><div class="controls" style="grid-template-columns:1fr 1fr;margin-top:12px"><button class="control" data-action="resend" ' + busy + ">" + E(this._t("resend")) + '</button><button class="control" data-action="sync" ' + busy + ">" + E(this._t("sync")) + "</button></div></details>";
  }

  _hotHtml() {
    if (this._state("water_too_hot") !== "on") return "";
    const a = this._attr("water_too_hot");
    return '<div class="warning">' + this._icon("thermometer-alert") + " " +
      this._esc(this._t("too_hot", { t: a.temperature ?? "—", dim: a.brightness_while_hot ?? "—", back: a.normal_below ?? "—" })) + "</div>";
  }

  _today() {
    const d = new Date();
    return d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0");
  }

  _newWaterForm() {
    const usual = this._attr("last_water_change").usual_percent;
    return { date: this._today(), percent: usual == null ? "" : String(usual) };
  }

  async _saveWater() {
    const f = this._waterForm;
    if (!f || !/^\d{4}-\d{2}-\d{2}$/.test(String(f.date))) return;
    const data = { device_id: this._device, date: f.date };
    const pct = String(f.percent ?? "").trim();
    if (pct !== "") data.percent = Number(pct);
    if (await this._call("weekaqua", "record_water_change", data)) { this._waterForm = null; this._render(); }
  }

  _day(iso) {
    const [y, m, d] = String(iso).split("-").map(Number);
    try {
      return new Date(y, m - 1, d).toLocaleDateString(this._lang || "en", { day: "numeric", month: "short", year: "numeric" });
    } catch (e) {
      return String(iso);
    }
  }

  _waterHtml(busy) {
    if (!this._entity("last_water_change") || !this._entity("water_changed")) return "";
    const E = (v) => this._esc(v);
    const a = this._attr("last_water_change");
    const days = a.days_since;
    const when = days == null ? this._t("water_never") : days === 0 ? this._t("water_today") : this._t("water_days", { n: days });
    const stats = [];
    if (a.average_interval != null) stats.push(this._t("water_avg", { n: a.average_interval }));
    if (a.percent_30_days) stats.push(this._t("water_30_pct", { p: a.percent_30_days }));
    else if (a.count_30_days) stats.push(this._t("water_30_count", { n: a.count_30_days }));
    let html = '<div class="notice"><div class="line"><strong>' + this._icon("water-sync") + " " + E(this._t("water_change")) + "</strong>" +
      "<span>" + E(when) + (a.last_percent != null && days != null ? " · " + E(a.last_percent) + "%" + E(this._litres(a.last_percent)) : "") + (a.due ? " · " + E(this._t("water_due")) : "") + "</span></div>" +
      (stats.length ? '<div class="muted">' + E(stats.join(" · ")) + "</div>" : "") +
      (a.due ? this._snoozeHtml("water", a.snoozed_until, busy) : "");
    const f = this._waterForm;
    if (f) {
      const input = 'style="width:100%;margin-top:4px;padding:8px;background:var(--card-background-color);color:inherit;border:1px solid var(--divider-color);border-radius:7px"';
      const field = (label, inner) => '<label style="display:block;margin-top:10px;font-size:12px">' + E(label) + inner + "</label>";
      html += '<div class="controls" style="grid-template-columns:1fr 1fr">' +
        field(this._t("water_date"), '<input type="date" data-wform="date" max="' + this._today() + '" value="' + E(f.date) + '" ' + input + ">") +
        field(this._t("water_amount"), '<input type="number" min="1" max="100" step="1" data-wform="percent" value="' + E(f.percent) + '" ' + input + ">") +
        '</div><div class="controls" style="grid-template-columns:1fr 1fr;margin-top:12px"><button class="control" data-action="water-save" ' + busy + ">" + E(this._t("save")) +
        '</button><button class="control" data-action="water-cancel">' + E(this._t("cancel")) + "</button></div>";
    } else {
      html += '<button class="resume" data-action="water-open" ' + busy + ">" + this._icon("water-check") + E(this._t("water_record")) + "</button>";
    }
    const history = Array.isArray(a.history) ? a.history : [];
    if (history.length) {
      html += '<button class="expand" style="padding:12px 0 0;border-top:0" data-action="water-history" aria-expanded="' + !!this._waterOpen + '"><span>' +
        E(this._t("water_history")) + "</span>" + this._icon(this._waterOpen ? "chevron-up" : "chevron-down") + "</button>";
      if (this._waterOpen) {
        html += history.map((h) => {
          const sure = this._confirmWater === h.date;
          return '<div class="line" style="padding:6px 0;border-bottom:1px solid var(--divider-color)"><span>' + E(this._day(h.date)) +
            (h.percent != null ? " · " + E(h.percent) + "%" + E(this._litres(h.percent)) : "") + '</span><button class="control" style="display:inline-flex;padding:6px 10px" data-action="water-remove" data-date="' +
            E(h.date) + '" ' + busy + ">" + E(this._t(sure ? "sure" : "remove")) + "</button></div>";
        }).join("");
      }
    }
    return html + "</div>";
  }

  _litres(percent) {
    const volume = Number(this._state("tank"));
    if (!Number.isFinite(volume) || volume <= 0 || percent == null) return "";
    return " (" + this._t("litres", { n: Math.round(volume * Number(percent) / 100) }) + ")";
  }

  // Snooze buttons for a due reminder, or when it's snoozed until
  _snoozeHtml(reminder, until, busy) {
    const E = (v) => this._esc(v);
    if (until) return '<div class="muted">' + this._icon("alarm-snooze") + " " + E(this._t("snoozed_until", { t: this._when(until) })) + "</div>";
    const small = 'class="control" style="display:inline-flex;padding:6px 10px;margin:6px 6px 0 0"';
    return "<div>" + "<button " + small + ' data-action="snooze" data-reminder="' + E(reminder) + '" data-hours="3" ' + busy + ">" + this._icon("alarm-snooze") + E(this._t("snooze_later")) + "</button>" +
      "<button " + small + ' data-action="snooze" data-reminder="' + E(reminder) + '" ' + busy + ">" + E(this._t("snooze_tomorrow")) + "</button></div>";
  }

  // "14:30" today, otherwise "18.12.2026 10:00"
  _when(iso) {
    const d = new Date(iso);
    if (isNaN(d)) return "—";
    const day = (x) => new Intl.DateTimeFormat("en-CA", { year: "numeric", month: "2-digit", day: "2-digit", timeZone: this._hass?.config?.time_zone }).format(x);
    return (day(d) === day(new Date()) ? "" : this._dmy(day(d)) + " ") + this._clock(iso);
  }

  _algaeHtml(busy) {
    const E = (v) => this._esc(v);
    const ac = this._attr("acclimation");
    if (!ac.question) return "";
    const stages = Array.isArray(ac.stages) ? ac.stages : [];
    const now = stages[Number(ac.stage_index) || 0] || {};
    const text = ac.question === "step_back"
      ? this._t("algae_back_q", { b: ac.previous_brightness ?? "—", n: ac.interval_days ?? "—" })
      : this._t("algae_q", { b: now.brightness ?? ac.brightness ?? "—" });
    return '<div class="warning" style="margin:15px 0 0"><strong>' + this._icon("leaf") + " " + E(text) + "</strong>" +
      '<div class="controls" style="grid-template-columns:1fr 1fr;margin-top:10px"><button class="control" data-action="algae-yes" ' + busy + ">" + E(this._t("answer_yes")) +
      '</button><button class="control" data-action="algae-no" ' + busy + ">" + E(this._t("answer_no")) + "</button></div></div>";
  }

  _dmy(iso) {
    const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(String(iso || ""));
    return m ? m[3] + "." + m[2] + "." + m[1] : String(iso || "");
  }

  _lsFormFor(id) {
    const ls = (this._attr("tank").livestock || []).find((e) => e.id === id);
    if (!ls) return null;
    const v = (x) => (x == null ? "" : String(x));
    return { id, name: v(ls.name), kind: ls.kind || "other", count: v(ls.count), added: v(ls.added), notes: v(ls.notes) };
  }

  async _saveLivestock() {
    const f = this._lsForm;
    if (!f || !String(f.name || "").trim()) return;
    const data = { device_id: this._device, name: f.name.trim(), kind: f.kind || "other",
      count: Math.max(0, Math.round(Number(f.count) || 0)), added: f.added || "", notes: f.notes || "" };
    if (f.id) data.id = f.id;
    if (await this._call("weekaqua", "set_livestock", data)) { this._lsForm = null; this._render(); }
  }

  _age(days) {
    if (days == null) return "";
    if (days < 61) return this._t("age_days", { n: days });
    const months = Math.floor(days / 30.44);
    return months < 12 ? this._t("age_months", { n: months }) : this._t("age_years", { y: Math.floor(months / 12), m: months % 12 });
  }

  // Equipment with a linked entity, plus the filter / CO₂ plug / water sensor set in Configure (unless listed already)
  _live() {
    const a = this._attr("tank");
    const eq = Array.isArray(a.equipment) ? a.equipment : [];
    const live = eq.filter((e) => e.entity).map((e) => ({ entity: e.entity, name: e.name, kind: e.kind || "other" }));
    const linked = a.linked || {};
    for (const [key, kind] of [["filter", "filter"], ["co2", "co2"], ["temperature", "sensor"]]) {
      if (linked[key] && !live.some((l) => l.entity === linked[key])) live.push({ entity: linked[key], name: this._t("linked_" + key), kind });
    }
    return live;
  }

  _liveValue(id) {
    const st = this._hass.states[id];
    if (!st) return "—";
    try {
      if (typeof this._hass.formatEntityState === "function") return this._hass.formatEntityState(st);
    } catch (e) { /* fall back below */ }
    const unit = st.attributes?.unit_of_measurement;
    return st.state + (unit ? " " + unit : "");
  }

  _kindIcon(kind) {
    return { filter: "air-filter", heater: "heating-coil", co2: "molecule-co2", light: "lightbulb-outline", pump: "pump",
      air: "chart-bubble", lily_pipe: "pipe", sensor: "thermometer", other: "cog-outline" }[kind] || "cog-outline";
  }

  _newTankForm() {
    const a = this._attr("tank");
    const v = (x) => (x == null ? "" : String(x));
    return { volume: v(this._valid("tank") ? this._state("tank") : ""), length: v(a.length), width: v(a.width), height: v(a.height),
      setup_date: v(a.setup_date), substrate: v(a.substrate), notes: v(a.notes) };
  }

  async _saveTank() {
    const f = this._tankForm;
    if (!f) return;
    const n = (x) => { const v = Number(String(x ?? "").replace(",", ".")); return Number.isFinite(v) && v > 0 ? v : 0; };
    const data = { device_id: this._device, volume: n(f.volume), length: n(f.length), width: n(f.width), height: n(f.height),
      setup_date: f.setup_date || "", substrate: f.substrate || "", notes: f.notes || "" };
    if (await this._call("weekaqua", "set_tank_info", data)) { this._tankForm = null; this._render(); }
  }

  _eqFormFor(id) {
    const eq = (this._attr("tank").equipment || []).find((e) => e.id === id);
    if (!eq) return null;
    const v = (x) => (x == null ? "" : String(x));
    return { id, name: v(eq.name), kind: eq.kind || "other", model: v(eq.model), installed: v(eq.installed), entity: v(eq.entity),
      every_days: v(eq.every_days || 0), canister_size: v(eq.canister_size), canister_unit: eq.canister_unit || "kg", diffuser: eq.diffuser || "" };
  }

  async _saveEquipment() {
    const f = this._eqForm;
    if (!f || !String(f.name || "").trim()) return;
    const every = Math.max(0, Math.round(Number(f.every_days) || 0));
    const data = { device_id: this._device, name: f.name.trim(), kind: f.kind || "other", model: f.model || "",
      installed: f.installed || "", entity: String(f.entity || "").trim(), every_days: every };
    const co2 = data.kind === "co2";
    data.canister_size = co2 ? Math.max(0, Number(String(f.canister_size ?? "").replace(",", ".")) || 0) : 0;
    data.diffuser = co2 ? f.diffuser || "" : "";
    if (co2) data.canister_unit = f.canister_unit || "kg";
    if (f.id) data.id = f.id;
    if (await this._call("weekaqua", "set_equipment", data)) { this._eqForm = null; this._render(); }
  }

  _tankHtml(busy) {
    if (!this._entity("tank")) return "";
    const E = (v) => this._esc(v);
    const a = this._attr("tank");
    const eq = Array.isArray(a.equipment) ? a.equipment : [];
    const volume = this._valid("tank") ? this._t("litres", { n: Math.round(Number(this._state("tank"))) }) : "";
    const summary = [volume, this._age(a.age_days)].filter(Boolean).join(" · ");
    const live = this._live();
    const due = eq.filter((e) => e.service_due);
    let html = '<div class="step-spectrum" style="margin-top:18px"><button class="expand" style="border-top:0;padding:0" data-action="tank-toggle" aria-expanded="' + this._tankOpen + '"><span>' +
      this._icon("fishbowl-outline") + " " + E(this._t("tank_title")) + '</span><span class="subtitle">' + E(summary) + " " + this._icon(this._tankOpen ? "chevron-up" : "chevron-down") + "</span></button>";
    if (live.length) {
      html += '<div class="stats" style="margin-top:12px">' + live.map((l) => "<span>" + this._icon(this._kindIcon(l.kind)) + E(l.name) + ": <b>" + E(this._liveValue(l.entity)) + "</b></span>").join("") + "</div>";
    }
    if (due.length) {
      html += '<div class="warning" style="margin:12px 0 0">' + this._icon("wrench-clock") + " " + E(due.map((e) => e.name).join(", ")) + ": " + E(this._t("eq_due")) + "</div>";
    }
    if (!this._tankOpen) return html + "</div>";

    const input = 'style="width:100%;margin-top:4px;padding:8px;background:var(--card-background-color);color:inherit;border:1px solid var(--divider-color);border-radius:7px"';
    const field = (label, inner) => '<label style="display:block;margin-top:10px;font-size:12px">' + E(label) + inner + "</label>";
    const row = (label, value) => value ? '<div class="line" style="padding:4px 0"><span class="muted">' + E(label) + "</span><span>" + E(value) + "</span></div>" : "";
    const size = [a.length, a.width, a.height].every((x) => x) ? a.length + " × " + a.width + " × " + a.height + " cm" : "";
    const details = row(this._t("tank_volume"), volume) + row(this._t("tank_size"), size) +
      row(this._t("tank_setup"), a.setup_date ? this._dmy(a.setup_date) + " (" + this._age(a.age_days) + ")" : "") +
      row(this._t("tank_substrate"), a.substrate) + (a.notes ? '<div class="muted" style="white-space:pre-wrap;margin-top:6px">' + E(a.notes) + "</div>" : "");
    html += '<div style="margin-top:12px">' + (details || '<div class="muted">' + E(this._t("tank_empty")) + "</div>");
    if (this._tankForm) {
      const f = this._tankForm;
      const num = (key, label, step) => field(label, '<input type="number" min="0" step="' + step + '" data-tform="' + key + '" value="' + E(f[key]) + '" ' + input + ">");
      html += '<div class="notice">' + num("volume", this._t("tank_volume"), "1") +
        '<div class="controls" style="grid-template-columns:repeat(3,1fr)">' + num("length", this._t("tank_length"), "0.1") + num("width", this._t("tank_width"), "0.1") + num("height", this._t("tank_height"), "0.1") + "</div>" +
        field(this._t("tank_setup"), '<input type="date" data-tform="setup_date" value="' + E(f.setup_date) + '" ' + input + ">") +
        field(this._t("tank_substrate"), '<input type="text" maxlength="200" data-tform="substrate" value="' + E(f.substrate) + '" ' + input + ">") +
        field(this._t("tank_notes"), '<textarea rows="3" maxlength="1000" data-tform="notes" ' + input + ">" + E(f.notes) + "</textarea>") +
        '<div class="controls" style="grid-template-columns:1fr 1fr;margin-top:12px"><button class="control" data-action="tank-save" ' + busy + ">" + E(this._t("save")) +
        '</button><button class="control" data-action="tank-cancel">' + E(this._t("cancel")) + "</button></div></div>";
    } else {
      html += '<button class="control" style="display:inline-flex;margin-top:10px;padding:8px 12px" data-action="tank-edit" ' + busy + ">" + this._icon("pencil-outline") + E(this._t("tank_edit")) + "</button>";
    }

    html += '<div class="section-label" style="margin-top:18px">' + E(this._t("equipment")) + "</div>";
    html += eq.map((e) => {
      const sure = this._confirmEq === e.id;
      const bits = [];
      if (e.model) bits.push(e.model);
      if (e.installed) bits.push(this._t("eq_installed_on", { date: this._dmy(e.installed) }));
      if (e.canister_size) bits.push(this._t("canister_info", { size: e.canister_size, unit: this._t(e.canister_unit === "l" ? "unit_l" : "unit_kg") }));
      if (e.diffuser) bits.push(this._t("diff_" + e.diffuser));
      if (e.serviced) bits.push(e.days_since_service === 0 ? this._t("eq_today") : this._t("eq_ago", { n: e.days_since_service }));
      if (e.service_due) bits.push(this._t("eq_due"));
      const small = 'class="control" style="display:inline-flex;padding:6px 10px"';
      return '<div style="padding:8px 0;border-bottom:1px solid var(--divider-color)"><div class="line"><span>' + this._icon(this._kindIcon(e.kind)) + " <b>" + E(e.name) + "</b>" +
        (e.entity ? " · " + E(this._liveValue(e.entity)) : "") + "</span><span>" +
        (e.every_days ? "<button " + small + ' data-action="eq-serviced" data-id="' + E(e.id) + '" ' + busy + ">" + E(this._t("eq_serviced")) + "</button> " : "") +
        "<button " + small + ' data-action="eq-edit" data-id="' + E(e.id) + '" ' + busy + ">" + E(this._t("edit")) + "</button> " +
        "<button " + small + ' data-action="eq-remove" data-id="' + E(e.id) + '" ' + busy + ">" + E(this._t(sure ? "sure" : "remove")) + "</button></span></div>" +
        (bits.length ? '<div class="muted">' + E(bits.join(" · ")) + "</div>" : "") +
        (e.service_due ? this._snoozeHtml(e.id, e.snoozed_until, busy) : "") + "</div>";
    }).join("");
    if (this._eqForm) {
      const f = this._eqForm;
      const kinds = ["filter", "heater", "co2", "light", "pump", "air", "lily_pipe", "sensor", "other"]
        .map((k) => '<option value="' + k + '"' + (k === f.kind ? " selected" : "") + ">" + E(this._t("kind_" + k)) + "</option>").join("");
      const options = Object.keys(this._hass.states).filter((id) => /^(switch|sensor|binary_sensor|climate|water_heater|fan|light|input_boolean|number)\./.test(id)).sort()
        .map((id) => '<option value="' + E(id) + '">' + E(this._hass.states[id].attributes?.friendly_name || id) + "</option>").join("");
      html += '<div class="notice">' +
        field(this._t("eq_name"), '<input type="text" maxlength="100" data-eform="name" value="' + E(f.name || "") + '" ' + input + ">") +
        '<div class="controls" style="grid-template-columns:1fr 1fr">' +
        field(this._t("eq_kind"), '<select data-eform="kind" style="margin-top:4px;padding:8px">' + kinds + "</select>") +
        field(this._t("eq_model"), '<input type="text" maxlength="100" data-eform="model" value="' + E(f.model || "") + '" ' + input + ">") +
        field(this._t("eq_installed"), '<input type="date" data-eform="installed" value="' + E(f.installed || "") + '" ' + input + ">") +
        field(this._t("eq_every"), '<input type="number" min="0" max="730" step="1" data-eform="every_days" value="' + E(f.every_days ?? "0") + '" ' + input + ">") +
        (f.kind === "co2" ?
          field(this._t("eq_canister_size"), '<input type="number" min="0" max="100" step="0.1" data-eform="canister_size" value="' + E(f.canister_size ?? "") + '" ' + input + ">") +
          field(this._t("eq_unit"), '<select data-eform="canister_unit" style="margin-top:4px;padding:8px">' + ["kg", "l"].map((u) => '<option value="' + u + '"' + ((f.canister_unit || "kg") === u ? " selected" : "") + ">" + E(this._t("unit_" + u)) + "</option>").join("") + "</select>") +
          field(this._t("eq_diffuser"), '<select data-eform="diffuser" style="margin-top:4px;padding:8px"><option value="">—</option>' + ["inline", "reactor", "in_tank"].map((d) => '<option value="' + d + '"' + (f.diffuser === d ? " selected" : "") + ">" + E(this._t("diff_" + d)) + "</option>").join("") + "</select>") : "") +
        "</div>" +
        field(this._t("eq_entity"), '<input type="text" list="weekaqua-entities" data-eform="entity" value="' + E(f.entity || "") + '" ' + input + '><datalist id="weekaqua-entities">' + options + "</datalist>") +
        '<div class="controls" style="grid-template-columns:1fr 1fr;margin-top:12px"><button class="control" data-action="eq-save" ' + busy + ">" + E(this._t("save")) +
        '</button><button class="control" data-action="eq-cancel">' + E(this._t("cancel")) + "</button></div></div>";
    } else {
      html += '<button class="resume" data-action="eq-add" ' + busy + ">" + this._icon("plus") + E(this._t("eq_add")) + "</button>";
    }
    html += this._livestockHtml(busy, input, field);
    return html + "</div></div>";
  }

  _livestockHtml(busy, input, field) {
    const E = (v) => this._esc(v);
    const list = Array.isArray(this._attr("tank").livestock) ? this._attr("tank").livestock : [];
    const icon = (k) => ({ fish: "fish", shrimp: "fish", snail: "snail" }[k] || "paw");
    const small = 'class="control" style="display:inline-flex;padding:6px 10px"';
    let html = '<div class="section-label" style="margin-top:18px">' + E(this._t("livestock")) + "</div>";
    html += list.map((l) => {
      const bits = [this._t("lk_" + (l.kind || "other"))];
      if (l.added) bits.push(this._t("ls_added_on", { date: this._dmy(l.added) }));
      return '<div style="padding:8px 0;border-bottom:1px solid var(--divider-color)"><div class="line"><span>' + this._icon(icon(l.kind)) + " <b>" + E(l.name) + "</b>" +
        (l.count ? " × " + E(l.count) : "") + "</span><span><button " + small + ' data-action="ls-edit" data-id="' + E(l.id) + '" ' + busy + ">" + E(this._t("edit")) + "</button> " +
        "<button " + small + ' data-action="ls-remove" data-id="' + E(l.id) + '" ' + busy + ">" + E(this._t(this._confirmLs === l.id ? "sure" : "remove")) + "</button></span></div>" +
        '<div class="muted">' + E(bits.join(" · ")) + (l.notes ? " · " + E(l.notes) : "") + "</div></div>";
    }).join("");
    if (this._lsForm) {
      const f = this._lsForm;
      const kinds = ["fish", "shrimp", "snail", "other"].map((k) => '<option value="' + k + '"' + (k === f.kind ? " selected" : "") + ">" + E(this._t("lk_" + k)) + "</option>").join("");
      html += '<div class="notice">' +
        field(this._t("ls_name"), '<input type="text" maxlength="100" data-lform="name" value="' + E(f.name || "") + '" ' + input + ">") +
        '<div class="controls" style="grid-template-columns:1fr 1fr">' +
        field(this._t("eq_kind"), '<select data-lform="kind" style="margin-top:4px;padding:8px">' + kinds + "</select>") +
        field(this._t("ls_count"), '<input type="number" min="0" max="10000" step="1" data-lform="count" value="' + E(f.count ?? "") + '" ' + input + ">") + "</div>" +
        field(this._t("ls_added"), '<input type="date" data-lform="added" value="' + E(f.added || "") + '" ' + input + ">") +
        field(this._t("tank_notes"), '<input type="text" maxlength="500" data-lform="notes" value="' + E(f.notes || "") + '" ' + input + ">") +
        '<div class="controls" style="grid-template-columns:1fr 1fr;margin-top:12px"><button class="control" data-action="ls-save" ' + busy + ">" + E(this._t("save")) +
        '</button><button class="control" data-action="ls-cancel">' + E(this._t("cancel")) + "</button></div></div>";
    } else {
      html += '<button class="resume" data-action="ls-add" ' + busy + ">" + this._icon("plus") + E(this._t("ls_add")) + "</button>";
    }
    return html;
  }

  _steps() {
    const s = this._attr("schedule_steps").schedule;
    return Array.isArray(s) ? s : [];
  }

  _newForm() {
    const presets = this._attr("preset").options ?? [];
    return { time: "12:00", target: presets[0] ?? "__off__", brightness: 100, fade: 30, replace: null };
  }

  _formFor(key) {
    const step = this._steps().find((s) => s.key === key);
    if (!step) return null;
    return { time: step.time, target: step.target, brightness: step.brightness ?? 100, fade: step.fade ?? 0, replace: step.key };
  }

  async _saveStep() {
    const f = this._form;
    if (!f || !/^\d{1,2}:\d{2}$/.test(String(f.time))) return;
    const data = { device_id: this._device, time: f.time, target: f.target === "__off__" ? "off" : f.target,
      brightness: Number(f.brightness), fade: Number(f.fade) };
    if (f.replace && f.replace !== f.time) data.replace = f.replace;
    if (await this._call("weekaqua", "set_schedule_step", data)) { this._form = null; this._render(); }
  }

  _scheduleEditorHtml(busy) {
    if (!this._entity("schedule_steps")) return "";
    const E = (v) => this._esc(v);
    const head = '<button class="expand" style="border-top:0;padding:0 0 14px" data-action="sched-toggle" aria-expanded="' + this._schedOpen + '"><span>' +
      this._icon("calendar-edit") + " " + E(this._t("edit_schedule")) + "</span>" + this._icon(this._schedOpen ? "chevron-up" : "chevron-down") + "</button>";
    if (!this._schedOpen) return head;
    const target = (t) => t === "__off__" ? this._t("off_step") : t;
    const rows = this._steps().map((s) => {
      const when = s.anchor ? s.key : s.time;
      const what = target(s.target) + (s.target === "__off__" ? "" : " " + (s.brightness ?? 100) + "%") + (s.fade ? " · " + s.fade + " min" : "");
      const days = Array.isArray(s.days) && s.days.length < 7 ? " · " + s.days.length + "/7" : "";
      const sure = this._confirmRemove === s.key;
      return '<div class="line" style="padding:6px 0;border-bottom:1px solid var(--divider-color)"><span><b>' + E(when) + "</b> " + E(what + days) + "</span><span>" +
        (s.anchor ? "" : '<button class="control" style="display:inline-flex;padding:6px 10px" data-action="step-edit" data-key="' + E(s.key) + '" ' + busy + ">" + E(this._t("edit")) + "</button> ") +
        '<button class="control" style="display:inline-flex;padding:6px 10px" data-action="step-remove" data-key="' + E(s.key) + '" ' + busy + ">" + E(this._t(sure ? "sure" : "remove")) + "</button></span></div>";
    }).join("");
    let form = '<button class="resume" data-action="step-add" ' + busy + ">" + this._icon("plus") + E(this._t("add_step")) + "</button>";
    if (this._form) {
      const f = this._form;
      const presets = this._attr("preset").options ?? [];
      const opts = [["__off__", this._t("off_step")], ...presets.map((p) => [p, p])]
        .map(([v, l]) => '<option value="' + E(v) + '"' + (v === f.target ? " selected" : "") + ">" + E(l) + "</option>").join("");
      const field = (label, html) => '<label style="display:block;margin-top:10px;font-size:12px">' + E(label) + html + "</label>";
      const input = 'style="width:100%;margin-top:4px;padding:8px;background:var(--card-background-color);color:inherit;border:1px solid var(--divider-color);border-radius:7px"';
      form = '<div class="notice">' +
        field(this._t("time"), '<input type="time" data-form="time" value="' + E(f.time) + '" ' + input + ">") +
        field(this._t("light"), '<select data-form="target">' + opts + "</select>") +
        field(this._t("brightness") + " (%)", '<input type="number" min="1" max="100" data-form="brightness" value="' + E(f.brightness) + '" ' + input + ">") +
        field(this._t("fade_min"), '<input type="number" min="0" max="240" data-form="fade" value="' + E(f.fade) + '" ' + input + ">") +
        '<div class="controls" style="grid-template-columns:1fr 1fr;margin-top:12px"><button class="control" data-action="step-save" ' + busy + ">" + E(this._t("save")) +
        '</button><button class="control" data-action="step-cancel">' + E(this._t("cancel")) + "</button></div></div>";
    }
    return head + '<div style="margin:0 0 18px">' + rows + form + '<div class="footer-note">' + E(this._t("sun_note")) + "</div></div>";
  }

  _co2Html() {
    if (!this._entity("co2_ready") || !this._valid("co2_ready")) return "";
    const E = (v) => this._esc(v);
    const plug = this._hass.states[this._co2Plug()];
    let text;
    if (this._state("co2_ready") === "on") text = this._t("co2_ready");
    else if (!plug || ["unavailable", "unknown"].includes(plug.state)) text = this._t("co2_unavailable");
    else if (plug.state === "off") text = this._t("co2_off");
    else text = this._t("co2_warming");
    return "<span>" + this._icon("molecule-co2") + E(text) + "</span>" +
      (this._valid("co2_schedule") ? "<span>" + this._icon("clock-outline") + E(this._t("co2_schedule", { s: this._state("co2_schedule") })) + "</span>" : "");
  }

  _spectrumHtml(disabled) {
    const E = (v) => this._esc(v);
    const light = this._attr("light"), on = this._state("light") === "on";
    const brightness = on ? Math.round((light.brightness ?? 0) / 255 * 100) : 0;
    const slider = (key, label, color) => {
      const n = this._num(this._state(key)), a = this._attr(key);
      if (!this._entity(key)) return "";
      return '<div class="channel" style="--channel:' + color + '"><div class="channel-label"><span>' + E(label) + "</span><b>" + (n === null ? "—" : n + "%") + '</b></div><input aria-label="' + E(label) + '" type="range" min="' + E(a.min ?? 0) + '" max="' + E(a.max ?? 100) + '" step="' + E(a.step ?? 1) + '" value="' + (n ?? 0) + '" data-number="' + key + '" ' + (disabled || (n === null && key !== "fan" ? "disabled" : "")) + "></div>";
    };
    const presets = this._attr("preset").options ?? [];
    return '<div class="spectrum"><div class="brightness"><div class="channel-label"><span>' + E(this._t("brightness")) + "</span><b>" + brightness + '%</b></div><input aria-label="' + E(this._t("brightness")) + '" type="range" min="1" max="100" value="' + Math.max(1, brightness) + '" data-brightness="1" ' + disabled + "></div>" +
      '<select data-preset="1" aria-label="' + E(this._t("choose_preset")) + '" ' + disabled + '><option value="">' + E(this._t("choose_preset")) + "</option>" + presets.map((v) => '<option value="' + E(v) + '">' + E(v) + "</option>").join("") + "</select>" +
      slider("red", "R", COLORS.red) + slider("green", "G", COLORS.green) + slider("blue", "B", COLORS.blue) + slider("uv", "UV", COLORS.uv) + slider("fan", this._t("fan"), "#8a9aa3") +
      '<div class="footer-note">' + E(this._t("manual_note")) + "</div></div>";
  }

  // ---- the card ------------------------------------------------------------------------

  _render() {
    if (!this._hass || !this._config) return;
    const E = (v) => this._esc(v);
    if (!this._ids.light) {
      this.shadowRoot.innerHTML = "<style>" + STYLE + '</style><ha-card><div class="body"><div class="warning">' + E(this._t("not_found")) + "</div></div></ha-card>";
      return;
    }
    const on = this._state("light") === "on";
    const online = this._state("connection") === "on";
    const schedule = this._state("schedule") === "on";
    const light = this._attr("light");
    const ac = this._attr("acclimation");
    const name = this._config.name || this._hass.devices?.[this._device]?.name_by_user || this._hass.devices?.[this._device]?.name || "Week Aqua";
    const next = this._attr("next_step");
    const when = this._clock(this._state("next_step"));
    const disabled = !online || this._busy ? "disabled" : "";
    const busy = this._busy ? "disabled" : "";
    const co2Control = this._valid("co2_schedule");
    const stopsCo2 = co2Control ? '<small>' + E(this._t("stops_co2")) + "</small>" : "";
    const tiles = [["schedule", "calendar-clock", "schedule"], ["feeding_mode", "fish", "feeding"], ["photo_mode", "camera-outline", "photo"], ["maintenance_mode", "tools", "maintenance"]]
      .filter(([key]) => this._entity(key))
      .map(([key, icon, label]) => {
        const active = this._state(key) === "on";
        return '<button class="control ' + (active ? "active" : "") + '" data-action="toggle" data-key="' + key + '" aria-pressed="' + active + '" ' + disabled + ">" + this._icon(icon) +
          "<span>" + E(this._t(label)) + "<small>" + E(this._t(active ? "active" : "off")) + "</small>" + (key === "schedule" && active ? stopsCo2 : "") + "</span></button>";
      }).join("");
    const t = Date.parse(this._state("next_step"));
    const mins = Math.max(0, Math.floor((t - Date.now()) / 60000));
    const stages = Array.isArray(ac.stages) ? ac.stages.length : 0;
    const pill = !online ? this._t("unavailable") : on ? this._t(light.fading ? "fading" : "light_on") : this._t("lights_off");

    this.shadowRoot.innerHTML = "<style>" + STYLE + "</style><ha-card>" +
      '<div class="hero"><div class="top"><div><div class="brand">' + E(this._t("brand")) + "</div><h2>" + E(name) + "</h2></div>" +
      '<button class="power ' + (on ? "active" : "") + '" data-action="light" aria-label="' + E(this._t(on ? "turn_off" : "turn_on")) + '" ' + disabled + ">" + this._icon("power") + "</button></div>" +
      '<div class="line"><div class="subtitle"><span class="dot ' + (online ? "" : "offline") + '"></span>' + E(this._t(online ? "connected" : "disconnected")) + "</div>" +
      '<div class="hero-state"><span class="pill">' + E(pill) + '</span><span class="subtitle">' + E(this._t("output", { v: this._state("power") })) + "</span></div></div></div>" +
      '<div class="body">' +
      (online ? "" : '<div class="warning">' + E(this._t("offline_warning")) + "</div>") +
      this._hotHtml() +
      '<div class="section-label">' + E(this._t(schedule ? "up_next" : "schedule_paused")) + '</div><div class="next"><time>' + E(when) + "</time>" + E(next.step ? next.step.replace(/^\d\d:\d\d\s*·\s*/, "") : this._t("no_step")) + "</div>" +
      this._timelineHtml() + this._scheduleEditorHtml(busy) + this._stepHtml() +
      '<div class="controls">' + tiles + "</div>" +
      (schedule ? "" : '<button class="resume" data-action="resume" ' + disabled + ">" + this._icon("play-outline") + E(this._t("resume_schedule")) + "</button>") +
      (Number(ac.day) > 0 ? '<div class="notice"><strong>' + this._icon("sprout") + " " + E(this._t("acclimation_day", { day: ac.day, stage: (Number(ac.stage_index) || 0) + 1, stages })) + "</strong><br>" +
        E(this._state("acclimation")) + (ac.next_change ? " · " + E(this._t("next_change", { date: ac.next_change })) : "") + "</div>" : "") +
      this._algaeHtml(busy) +
      this._acclimationChartHtml() + this._todayHtml() +
      '<div class="muted"><b>' + E(this._t("current_label")) + ":</b> " + E(this._state("current_step")) + "<br><b>" + E(this._t("next_label")) + ":</b> " +
      (Number.isFinite(t) ? E(this._t("in_time", { h: Math.floor(mins / 60), m: mins % 60 })) : "—") + (this._valid("fade") ? " · " + E(this._state("fade")) : "") + "</div>" +
      this._adjustHtml(busy) + this._waterHtml(busy) + this._tankHtml(busy) +
      '<button class="resume" data-action="back-schedule" ' + busy + ">" + E(this._t("back_to_schedule")) + "</button>" +
      this._diagnosticsHtml(busy) +
      (this._notice ? '<div class="muted" role="status">' + E(this._notice) + "</div>" : "") +
      '<div class="stats">' + this._co2Html() + "</div>" +
      (this._error ? '<div class="error" role="alert">' + E(this._error) + "</div>" : "") +
      '</div><button class="expand" data-action="expand" aria-expanded="' + this._open + '"><span>' + E(this._t("spectrum_controls")) + "</span>" + this._icon(this._open ? "chevron-up" : "chevron-down") + "</button>" +
      (this._open ? this._spectrumHtml(disabled) : "") + "</ha-card>";
  }
}

const TAG = "weekaqua-panel";

// The integration loads this file early, before the frontend has started. In some
// browsers (Firefox) the frontend then installs a new element registry, which drops
// elements defined before it: so check for a while and define the card again if so.
// A new subclass each time, as a constructor can't be defined twice in one registry.
function defineCard() {
  try {
    if (!customElements.get(TAG)) customElements.define(TAG, class extends WeekAquaPanel {});
  } catch (err) {
    console.warn("Week Aqua panel:", err);
  }
}
defineCard();
let defineChecks = 0;
const defineTimer = setInterval(() => {
  defineCard();
  if (++defineChecks >= 120) clearInterval(defineTimer); // 60 s
}, 500);

window.customCards = window.customCards || [];
if (!window.customCards.some((c) => c.type === "weekaqua-panel")) {
  window.customCards.push({
    type: "weekaqua-panel",
    name: "Week Aqua panel",
    description: "Lighting, the day's schedule, acclimation and spectrum controls for a Week Aqua light.",
    preview: false,
  });
}
