(() => {
    "use strict";

    const MONTH_NAMES = [
        "فروردین",
        "اردیبهشت",
        "خرداد",
        "تیر",
        "مرداد",
        "شهریور",
        "مهر",
        "آبان",
        "آذر",
        "دی",
        "بهمن",
        "اسفند",
    ];

    const faDigits = "۰۱۲۳۴۵۶۷۸۹";
    const arDigits = "٠١٢٣٤٥٦٧٨٩";

    function div(a, b) {
        return Math.trunc(a / b);
    }

    function mod(a, b) {
        return a - Math.trunc(a / b) * b;
    }

    function toEnglishDigits(value) {
        return String(value ?? "")
            .replace(/[۰-۹]/g, char => String(faDigits.indexOf(char)))
            .replace(/[٠-٩]/g, char => String(arDigits.indexOf(char)));
    }

    function toPersianDigits(value) {
        return String(value ?? "").replace(/[0-9]/g, char => faDigits[Number(char)]);
    }

    function gregorianToJalali(gy, gm, gd) {
        const gDayNo = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334];
        let jy;

        if (gy > 1600) {
            jy = 979;
            gy -= 1600;
        } else {
            jy = 0;
            gy -= 621;
        }

        const gy2 = gm > 2 ? gy + 1 : gy;
        let days = (
            365 * gy
            + div(gy2 + 3, 4)
            - div(gy2 + 99, 100)
            + div(gy2 + 399, 400)
            - 80
            + gd
            + gDayNo[gm - 1]
        );

        jy += 33 * div(days, 12053);
        days = mod(days, 12053);

        jy += 4 * div(days, 1461);
        days = mod(days, 1461);

        if (days > 365) {
            jy += div(days - 1, 365);
            days = mod(days - 1, 365);
        }

        let jm;
        let jd;

        if (days < 186) {
            jm = 1 + div(days, 31);
            jd = 1 + mod(days, 31);
        } else {
            jm = 7 + div(days - 186, 30);
            jd = 1 + mod(days - 186, 30);
        }

        return { jy, jm, jd };
    }

    function jalaliToGregorian(jy, jm, jd) {
        jy += 1595;

        let days = (
            -355668
            + 365 * jy
            + div(jy, 33) * 8
            + div(mod(jy, 33) + 3, 4)
            + jd
            + (jm < 7
                ? (jm - 1) * 31
                : (jm - 7) * 30 + 186)
        );

        let gy = 400 * div(days, 146097);
        days = mod(days, 146097);

        if (days > 36524) {
            gy += 100 * div(--days, 36524);
            days = mod(days, 36524);
            if (days >= 365) {
                days++;
            }
        }

        gy += 4 * div(days, 1461);
        days = mod(days, 1461);

        if (days > 365) {
            gy += div(days - 1, 365);
            days = mod(days - 1, 365);
        }

        let gd = days + 1;
        const leap = (
            (gy % 4 === 0 && gy % 100 !== 0)
            || gy % 400 === 0
        );
        const monthDays = [
            0,
            31,
            leap ? 29 : 28,
            31,
            30,
            31,
            30,
            31,
            31,
            30,
            31,
            30,
            31,
        ];

        let gm = 0;
        while (gm < 13 && gd > monthDays[gm]) {
            gd -= monthDays[gm];
            gm++;
        }

        return { gy, gm, gd };
    }

    function jalaliMonthLength(jy, jm) {
        if (jm >= 1 && jm <= 6) {
            return 31;
        }
        if (jm >= 7 && jm <= 11) {
            return 30;
        }
        if (jm !== 12) {
            return 0;
        }

        const thisYear = jalaliToGregorian(jy, 1, 1);
        const nextYear = jalaliToGregorian(jy + 1, 1, 1);
        const days = (
            Date.UTC(nextYear.gy, nextYear.gm - 1, nextYear.gd)
            - Date.UTC(thisYear.gy, thisYear.gm - 1, thisYear.gd)
        ) / 86400000;
        return days === 366 ? 30 : 29;
    }

    function parseJalali(value) {
        const normalized = toEnglishDigits(value)
            .trim()
            .replace(/[-.]/g, "/")
            .replace(/\s+/g, "");

        const match = normalized.match(/^(\d{3,4})\/(\d{1,2})\/(\d{1,2})$/);
        if (!match) {
            return null;
        }

        const jy = Number(match[1]);
        const jm = Number(match[2]);
        const jd = Number(match[3]);

        if (
            jy < 1
            || jm < 1
            || jm > 12
            || jd < 1
            || jd > jalaliMonthLength(jy, jm)
        ) {
            return null;
        }

        return { jy, jm, jd };
    }

    function parseJalaliDateTime(value) {
        const normalized = toEnglishDigits(value).trim();
        const match = normalized.match(
            /^(\d{3,4}[\/-]\d{1,2}[\/-]\d{1,2})(?:[ T]+(\d{1,2}):(\d{2}))?$/
        );

        if (!match) {
            return null;
        }

        const date = parseJalali(match[1]);
        if (!date) {
            return null;
        }

        const hour = match[2] === undefined ? 0 : Number(match[2]);
        const minute = match[3] === undefined ? 0 : Number(match[3]);

        if (hour < 0 || hour > 23 || minute < 0 || minute > 59) {
            return null;
        }

        return { ...date, hour, minute };
    }

    function pad(value) {
        return String(value).padStart(2, "0");
    }

    function gregorianIsoToJalali(value, persian = true) {
        if (!value) {
            return "";
        }

        const match = String(value).match(/^(\d{4})-(\d{2})-(\d{2})/);
        if (!match) {
            return "";
        }

        const j = gregorianToJalali(
            Number(match[1]),
            Number(match[2]),
            Number(match[3])
        );
        const text = `${j.jy}/${pad(j.jm)}/${pad(j.jd)}`;
        return persian ? toPersianDigits(text) : text;
    }

    function jalaliToGregorianIso(value) {
        const j = parseJalali(value);
        if (!j) {
            return null;
        }

        const g = jalaliToGregorian(j.jy, j.jm, j.jd);
        return `${g.gy}-${pad(g.gm)}-${pad(g.gd)}`;
    }

    function gregorianLocalDateTimeToJalali(value) {
        if (!value) {
            return "";
        }

        const match = String(value).match(
            /^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})/
        );
        if (!match) {
            return "";
        }

        const j = gregorianToJalali(
            Number(match[1]),
            Number(match[2]),
            Number(match[3])
        );
        return toPersianDigits(
            `${j.jy}/${pad(j.jm)}/${pad(j.jd)} ${match[4]}:${match[5]}`
        );
    }

    function jalaliLocalDateTimeToGregorian(value) {
        const j = parseJalaliDateTime(value);
        if (!j) {
            return null;
        }

        const g = jalaliToGregorian(j.jy, j.jm, j.jd);
        return `${g.gy}-${pad(g.gm)}-${pad(g.gd)}T${pad(j.hour)}:${pad(j.minute)}`;
    }

    function fromDate(date) {
        return gregorianToJalali(
            date.getFullYear(),
            date.getMonth() + 1,
            date.getDate()
        );
    }

    function toDate(jy, jm, jd, hour = 0, minute = 0, second = 0, ms = 0) {
        const g = jalaliToGregorian(jy, jm, jd);
        return new Date(
            g.gy,
            g.gm - 1,
            g.gd,
            hour,
            minute,
            second,
            ms
        );
    }

    function formatDate(value) {
        if (!value) {
            return "—";
        }

        if (value instanceof Date) {
            const j = fromDate(value);
            return toPersianDigits(`${j.jy}/${pad(j.jm)}/${pad(j.jd)}`);
        }

        const direct = gregorianIsoToJalali(value, true);
        if (direct) {
            return direct;
        }

        const date = new Date(value);
        if (Number.isNaN(date.getTime())) {
            return "—";
        }
        return formatDate(date);
    }

    function formatDateTime(value) {
        if (!value) {
            return "—";
        }

        const date = new Date(value);
        if (Number.isNaN(date.getTime())) {
            return "—";
        }

        return new Intl.DateTimeFormat("fa-IR-u-ca-persian", {
            year: "numeric",
            month: "2-digit",
            day: "2-digit",
            hour: "2-digit",
            minute: "2-digit",
            hourCycle: "h23",
        }).format(date);
    }

    function monthTitle(jy, jm) {
        return `${MONTH_NAMES[jm - 1]} ${toPersianDigits(jy)}`;
    }

    function previousMonth(jy, jm) {
        return jm === 1
            ? { jy: jy - 1, jm: 12 }
            : { jy, jm: jm - 1 };
    }

    function nextMonth(jy, jm) {
        return jm === 12
            ? { jy: jy + 1, jm: 1 }
            : { jy, jm: jm + 1 };
    }

    const WEEKDAY_NAMES = [
        "ش",
        "ی",
        "د",
        "س",
        "چ",
        "پ",
        "ج",
    ];

    function normalizeTimeValue(value) {
        let normalized = toEnglishDigits(value)
            .trim()
            .replace(/[.٫]/g, ":")
            .replace(/\s+/g, "");

        if (/^\d{3,4}$/.test(normalized)) {
            normalized = normalized.padStart(4, "0");
            normalized = `${normalized.slice(0, 2)}:${normalized.slice(2)}`;
        }

        const match = normalized.match(/^(\d{1,2}):(\d{1,2})$/);
        if (!match) {
            return null;
        }

        const hour = Number(match[1]);
        const minute = Number(match[2]);
        if (hour < 0 || hour > 23 || minute < 0 || minute > 59) {
            return null;
        }

        return `${pad(hour)}:${pad(minute)}`;
    }

    function dispatchTemporalEvents(input) {
        input.dispatchEvent(new Event("input", { bubbles: true }));
        input.dispatchEvent(new Event("change", { bubbles: true }));
    }

    function updateLabels(input, visible) {
        if (!input.id) {
            return;
        }

        visible.id = `${input.id}-jalali`;
        document.querySelectorAll(`label[for="${input.id}"]`).forEach(label => {
            label.htmlFor = visible.id;
        });
    }

    function createCalendarPicker({
        anchor,
        trigger,
        getSelected,
        onSelect,
        onClear,
        canOpen,
    }) {
        const portal = anchor.closest(".modal") || document.body;
        const popup = document.createElement("div");
        popup.className = "jalali-picker";
        popup.hidden = true;
        popup.setAttribute("role", "dialog");
        popup.setAttribute("aria-label", "تقویم شمسی");

        const header = document.createElement("div");
        header.className = "jalali-picker-header";

        const previousButton = document.createElement("button");
        previousButton.type = "button";
        previousButton.className = "jalali-picker-nav";
        previousButton.setAttribute("aria-label", "ماه قبل");
        previousButton.textContent = "‹";

        const monthSelect = document.createElement("select");
        monthSelect.className = "form-select form-select-sm jalali-picker-month";
        monthSelect.setAttribute("aria-label", "ماه شمسی");
        MONTH_NAMES.forEach((name, index) => {
            const option = document.createElement("option");
            option.value = String(index + 1);
            option.textContent = name;
            monthSelect.appendChild(option);
        });

        const yearSelect = document.createElement("select");
        yearSelect.className = "form-select form-select-sm jalali-picker-year";
        yearSelect.setAttribute("aria-label", "سال شمسی");

        const nextButton = document.createElement("button");
        nextButton.type = "button";
        nextButton.className = "jalali-picker-nav";
        nextButton.setAttribute("aria-label", "ماه بعد");
        nextButton.textContent = "›";

        header.append(previousButton, monthSelect, yearSelect, nextButton);

        const weekdays = document.createElement("div");
        weekdays.className = "jalali-picker-weekdays";
        WEEKDAY_NAMES.forEach(name => {
            const item = document.createElement("span");
            item.textContent = name;
            weekdays.appendChild(item);
        });

        const days = document.createElement("div");
        days.className = "jalali-picker-days";

        const footer = document.createElement("div");
        footer.className = "jalali-picker-footer";

        const todayButton = document.createElement("button");
        todayButton.type = "button";
        todayButton.className = "btn btn-sm btn-outline-primary";
        todayButton.textContent = "امروز";

        const clearButton = document.createElement("button");
        clearButton.type = "button";
        clearButton.className = "btn btn-sm btn-outline-secondary";
        clearButton.textContent = "پاک کردن";

        footer.append(todayButton, clearButton);
        popup.append(header, weekdays, days, footer);
        portal.appendChild(popup);

        const today = fromDate(new Date());
        let view = { jy: today.jy, jm: today.jm };
        let isOpen = false;

        function fillYearOptions(selectedYear) {
            const start = Math.min(1300, selectedYear - 100);
            const end = Math.max(1500, selectedYear + 30);
            yearSelect.replaceChildren();

            for (let year = start; year <= end; year += 1) {
                const option = document.createElement("option");
                option.value = String(year);
                option.textContent = toPersianDigits(year);
                yearSelect.appendChild(option);
            }
            yearSelect.value = String(selectedYear);
        }

        function positionPopup() {
            if (!isOpen) {
                return;
            }

            const rect = anchor.getBoundingClientRect();
            const margin = 8;
            const viewportWidth = document.documentElement.clientWidth;
            const viewportHeight = document.documentElement.clientHeight;
            const width = Math.min(340, viewportWidth - margin * 2);

            popup.style.width = `${width}px`;
            popup.style.maxHeight = `${Math.max(260, viewportHeight - margin * 2)}px`;

            let left = rect.right - width;
            left = Math.max(margin, Math.min(left, viewportWidth - width - margin));

            const popupHeight = popup.offsetHeight || 390;
            let top = rect.bottom + 6;
            if (top + popupHeight > viewportHeight - margin) {
                top = Math.max(margin, rect.top - popupHeight - 6);
            }

            popup.style.left = `${left}px`;
            popup.style.top = `${top}px`;
        }

        function render() {
            const selected = getSelected();
            monthSelect.value = String(view.jm);
            fillYearOptions(view.jy);

            days.replaceChildren();

            const firstGregorian = toDate(view.jy, view.jm, 1);
            const leading = (firstGregorian.getDay() + 1) % 7;
            for (let i = 0; i < leading; i += 1) {
                const empty = document.createElement("span");
                empty.className = "jalali-picker-empty";
                days.appendChild(empty);
            }

            const count = jalaliMonthLength(view.jy, view.jm);
            for (let day = 1; day <= count; day += 1) {
                const button = document.createElement("button");
                button.type = "button";
                button.className = "jalali-picker-day";
                button.textContent = toPersianDigits(day);
                button.setAttribute(
                    "aria-label",
                    `${toPersianDigits(day)} ${MONTH_NAMES[view.jm - 1]} ${toPersianDigits(view.jy)}`
                );

                if (
                    selected
                    && selected.jy === view.jy
                    && selected.jm === view.jm
                    && selected.jd === day
                ) {
                    button.classList.add("is-selected");
                }

                if (
                    today.jy === view.jy
                    && today.jm === view.jm
                    && today.jd === day
                ) {
                    button.classList.add("is-today");
                }

                button.addEventListener("click", () => {
                    onSelect({ jy: view.jy, jm: view.jm, jd: day });
                    close();
                    anchor.focus();
                });
                days.appendChild(button);
            }

            requestAnimationFrame(positionPopup);
        }

        function open() {
            if (!canOpen()) {
                return;
            }

            const selected = getSelected();
            if (selected) {
                view = { jy: selected.jy, jm: selected.jm };
            } else {
                const now = fromDate(new Date());
                view = { jy: now.jy, jm: now.jm };
            }

            popup.hidden = false;
            isOpen = true;
            render();
            anchor.setAttribute("aria-expanded", "true");
        }

        function close() {
            if (!isOpen) {
                return;
            }
            isOpen = false;
            popup.hidden = true;
            anchor.setAttribute("aria-expanded", "false");
        }

        function toggle() {
            if (isOpen) {
                close();
            } else {
                open();
            }
        }

        previousButton.addEventListener("click", () => {
            view = previousMonth(view.jy, view.jm);
            render();
        });

        nextButton.addEventListener("click", () => {
            view = nextMonth(view.jy, view.jm);
            render();
        });

        monthSelect.addEventListener("change", () => {
            view.jm = Number(monthSelect.value);
            render();
        });

        yearSelect.addEventListener("change", () => {
            view.jy = Number(yearSelect.value);
            render();
        });

        todayButton.addEventListener("click", () => {
            const now = fromDate(new Date());
            onSelect(now);
            close();
            anchor.focus();
        });

        clearButton.addEventListener("click", () => {
            onClear();
            close();
            anchor.focus();
        });

        anchor.addEventListener("click", open);
        trigger.addEventListener("click", toggle);
        anchor.addEventListener("keydown", event => {
            if (["Enter", " ", "ArrowDown"].includes(event.key)) {
                event.preventDefault();
                open();
            }
        });
        anchor.addEventListener("beforeinput", event => event.preventDefault());
        anchor.addEventListener("paste", event => event.preventDefault());

        document.addEventListener("pointerdown", event => {
            if (
                isOpen
                && !popup.contains(event.target)
                && event.target !== anchor
                && !trigger.contains(event.target)
            ) {
                close();
            }
        }, true);

        document.addEventListener("keydown", event => {
            if (event.key === "Escape" && isOpen) {
                close();
                anchor.focus();
            }
        });

        document.addEventListener("scroll", positionPopup, true);
        window.addEventListener("resize", positionPopup);
        anchor.closest(".modal")?.addEventListener("hidden.bs.modal", close);

        return { open, close, render };
    }

    function createTimePicker({
        anchor,
        trigger,
        getSelected,
        onSelect,
        onClear,
        canOpen,
    }) {
        const portal = anchor.closest(".modal") || document.body;
        const popup = document.createElement("div");
        popup.className = "time-picker";
        popup.hidden = true;
        popup.setAttribute("role", "dialog");
        popup.setAttribute("aria-label", "انتخاب ساعت ۲۴ ساعته");

        const columns = document.createElement("div");
        columns.className = "time-picker-columns";

        function makeColumn(title, max) {
            const column = document.createElement("div");
            column.className = "time-picker-column";

            const label = document.createElement("div");
            label.className = "time-picker-label";
            label.textContent = title;

            const list = document.createElement("div");
            list.className = "time-picker-list";
            list.setAttribute("role", "listbox");
            list.setAttribute("aria-label", title);

            for (let value = 0; value <= max; value += 1) {
                const button = document.createElement("button");
                button.type = "button";
                button.className = "time-picker-option";
                button.dataset.value = String(value);
                button.setAttribute("role", "option");
                button.textContent = pad(value);
                list.appendChild(button);
            }

            column.append(label, list);
            return { column, list };
        }

        const hour = makeColumn("ساعت", 23);
        const minute = makeColumn("دقیقه", 59);
        // In RTL grids the first item is placed on the right: minute belongs on the right, hour on the left.
        columns.append(minute.column, hour.column);

        const footer = document.createElement("div");
        footer.className = "time-picker-footer";

        const secondaryActions = document.createElement("div");
        secondaryActions.className = "d-flex gap-2";

        const nowButton = document.createElement("button");
        nowButton.type = "button";
        nowButton.className = "btn btn-sm btn-outline-primary";
        nowButton.textContent = "اکنون";

        const clearButton = document.createElement("button");
        clearButton.type = "button";
        clearButton.className = "btn btn-sm btn-outline-secondary";
        clearButton.textContent = "پاک کردن";

        const confirmButton = document.createElement("button");
        confirmButton.type = "button";
        confirmButton.className = "btn btn-sm btn-primary";
        confirmButton.textContent = "تأیید";

        secondaryActions.append(nowButton, clearButton);
        footer.append(secondaryActions, confirmButton);
        popup.append(columns, footer);
        portal.appendChild(popup);

        let selectedHour = 0;
        let selectedMinute = 0;
        let isOpen = false;

        function parseSelected() {
            const normalized = normalizeTimeValue(getSelected() || "");
            if (!normalized) {
                return null;
            }
            const [hours, minutes] = normalized.split(":").map(Number);
            return { hours, minutes };
        }

        function markSelection(list, value) {
            list.querySelectorAll(".time-picker-option").forEach(option => {
                const selected = Number(option.dataset.value) === value;
                option.classList.toggle("is-selected", selected);
                option.setAttribute("aria-selected", selected ? "true" : "false");
            });
        }

        function scrollSelectionIntoView(list, value) {
            const option = list.querySelector(`[data-value="${value}"]`);
            option?.scrollIntoView({ block: "center" });
        }

        function render({ scroll = false } = {}) {
            markSelection(hour.list, selectedHour);
            markSelection(minute.list, selectedMinute);
            if (scroll) {
                requestAnimationFrame(() => {
                    scrollSelectionIntoView(hour.list, selectedHour);
                    scrollSelectionIntoView(minute.list, selectedMinute);
                });
            }
        }

        function positionPopup() {
            if (!isOpen) {
                return;
            }

            const rect = anchor.getBoundingClientRect();
            const margin = 8;
            const viewportWidth = document.documentElement.clientWidth;
            const viewportHeight = document.documentElement.clientHeight;
            const width = Math.min(310, viewportWidth - margin * 2);

            popup.style.width = `${width}px`;
            popup.style.maxHeight = `${Math.max(250, viewportHeight - margin * 2)}px`;

            let left = rect.right - width;
            left = Math.max(margin, Math.min(left, viewportWidth - width - margin));

            const popupHeight = popup.offsetHeight || 360;
            let top = rect.bottom + 6;
            if (top + popupHeight > viewportHeight - margin) {
                top = Math.max(margin, rect.top - popupHeight - 6);
            }

            popup.style.left = `${left}px`;
            popup.style.top = `${top}px`;
        }

        function open() {
            if (!canOpen()) {
                return;
            }

            const selected = parseSelected();
            const now = new Date();
            selectedHour = selected?.hours ?? now.getHours();
            selectedMinute = selected?.minutes ?? now.getMinutes();

            popup.hidden = false;
            isOpen = true;
            anchor.setAttribute("aria-expanded", "true");
            render({ scroll: true });
            requestAnimationFrame(positionPopup);
        }

        function close() {
            if (!isOpen) {
                return;
            }
            isOpen = false;
            popup.hidden = true;
            anchor.setAttribute("aria-expanded", "false");
        }

        function toggle() {
            if (isOpen) {
                close();
            } else {
                open();
            }
        }

        function chooseFromList(event, kind) {
            const option = event.target.closest(".time-picker-option");
            if (!option) {
                return;
            }
            const value = Number(option.dataset.value);
            if (kind === "hour") {
                selectedHour = value;
                markSelection(hour.list, selectedHour);
            } else {
                selectedMinute = value;
                markSelection(minute.list, selectedMinute);
            }
        }

        hour.list.addEventListener("click", event => chooseFromList(event, "hour"));
        minute.list.addEventListener("click", event => chooseFromList(event, "minute"));

        confirmButton.addEventListener("click", () => {
            onSelect(`${pad(selectedHour)}:${pad(selectedMinute)}`);
            close();
            anchor.focus();
        });

        nowButton.addEventListener("click", () => {
            const now = new Date();
            selectedHour = now.getHours();
            selectedMinute = now.getMinutes();
            render({ scroll: true });
        });

        clearButton.addEventListener("click", () => {
            onClear();
            close();
            anchor.focus();
        });

        anchor.addEventListener("click", open);
        trigger.addEventListener("click", toggle);
        anchor.addEventListener("keydown", event => {
            if (["Enter", " ", "ArrowDown"].includes(event.key)) {
                event.preventDefault();
                open();
            }
        });
        anchor.addEventListener("beforeinput", event => event.preventDefault());
        anchor.addEventListener("paste", event => event.preventDefault());

        document.addEventListener("pointerdown", event => {
            if (
                isOpen
                && !popup.contains(event.target)
                && event.target !== anchor
                && !trigger.contains(event.target)
            ) {
                close();
            }
        }, true);

        document.addEventListener("keydown", event => {
            if (event.key === "Escape" && isOpen) {
                close();
                anchor.focus();
            }
        });

        document.addEventListener("scroll", positionPopup, true);
        window.addEventListener("resize", positionPopup);
        anchor.closest(".modal")?.addEventListener("hidden.bs.modal", close);

        return { open, close, render };
    }

    function enhanceDateInput(input) {
        if (input.dataset.jalaliEnhanced === "1") {
            return;
        }

        const originalType = input.type;
        if (!["date", "datetime-local"].includes(originalType)) {
            return;
        }

        input.dataset.jalaliEnhanced = "1";

        const nativeValue = Object.getOwnPropertyDescriptor(
            HTMLInputElement.prototype,
            "value"
        );
        const originalReadOnly = input.readOnly;

        const wrapper = document.createElement("div");
        wrapper.className = originalType === "date"
            ? "jalali-date-control"
            : "jalali-datetime-control";

        const datePart = document.createElement("div");
        datePart.className = "jalali-date-part";

        const visible = document.createElement("input");
        visible.type = "text";
        visible.className = input.className;
        visible.autocomplete = "off";
        visible.dir = "ltr";
        visible.placeholder = "انتخاب تاریخ";
        visible.required = input.required;
        visible.setAttribute("aria-haspopup", "dialog");
        visible.setAttribute("aria-expanded", "false");
        visible.dataset.jalaliMirrorFor = input.id || "";
        updateLabels(input, visible);

        const trigger = document.createElement("button");
        trigger.type = "button";
        trigger.className = "jalali-date-trigger";
        trigger.setAttribute("aria-label", "باز کردن تقویم شمسی");
        trigger.innerHTML = `
            <svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">
                <path d="M7 2v3M17 2v3M3.5 9h17M5 4h14a2 2 0 0 1 2 2v13a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2Z"/>
            </svg>
        `;

        datePart.append(visible, trigger);
        wrapper.appendChild(datePart);

        let timeVisible = null;
        let timeTrigger = null;
        let timePart = null;
        if (originalType === "datetime-local") {
            timePart = document.createElement("div");
            timePart.className = "jalali-time-part";

            timeVisible = document.createElement("input");
            timeVisible.type = "text";
            timeVisible.className = `${input.className} jalali-time-field`;
            timeVisible.autocomplete = "off";
            timeVisible.dir = "ltr";
            timeVisible.placeholder = "انتخاب ساعت";
            timeVisible.required = input.required;
            timeVisible.readOnly = true;
            timeVisible.setAttribute("aria-label", "انتخاب ساعت ۲۴ ساعته");
            timeVisible.setAttribute("aria-haspopup", "dialog");
            timeVisible.setAttribute("aria-expanded", "false");
            if (input.id) {
                timeVisible.id = `${input.id}-time-24h`;
            }

            timeTrigger = document.createElement("button");
            timeTrigger.type = "button";
            timeTrigger.className = "jalali-time-trigger";
            timeTrigger.setAttribute("aria-label", "باز کردن انتخاب‌گر ساعت");
            timeTrigger.innerHTML = `
                <svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">
                    <circle cx="12" cy="12" r="9"/>
                    <path d="M12 7v5l3 2"/>
                </svg>
            `;

            timePart.append(timeVisible, timeTrigger);
            wrapper.appendChild(timePart);
        }

        function machineDateToVisible(value) {
            return gregorianIsoToJalali(value, true);
        }

        function machineTimeToVisible(value) {
            const match = String(value || "").match(/T(\d{2}):(\d{2})/);
            return match ? `${match[1]}:${match[2]}` : "";
        }

        function selectedJalali() {
            return parseJalali(visible.value);
        }

        function syncVisible() {
            const value = nativeValue.get.call(input);
            visible.value = machineDateToVisible(value);
            if (timeVisible) {
                timeVisible.value = machineTimeToVisible(value);
            }
            visible.setCustomValidity("");
            timeVisible?.setCustomValidity("");
        }

        function syncMachine({ dispatch = true, report = false } = {}) {
            const dateText = visible.value.trim();
            const timeText = timeVisible?.value.trim() || "";

            if (!dateText && !timeText) {
                nativeValue.set.call(input, "");
                visible.setCustomValidity(
                    visible.required ? "انتخاب تاریخ الزامی است." : ""
                );
                timeVisible?.setCustomValidity(
                    timeVisible.required ? "انتخاب ساعت الزامی است." : ""
                );
                if (report) {
                    (visible.validationMessage ? visible : timeVisible)?.reportValidity();
                }
                return !visible.required && !timeVisible?.required;
            }

            const gregorianDate = jalaliToGregorianIso(dateText);
            if (!gregorianDate) {
                visible.setCustomValidity("یک تاریخ معتبر از تقویم شمسی انتخاب کنید.");
                if (report) {
                    visible.reportValidity();
                }
                return false;
            }
            visible.setCustomValidity("");

            let machine = gregorianDate;
            if (timeVisible) {
                const normalizedTime = normalizeTimeValue(timeText);
                if (!normalizedTime) {
                    timeVisible.setCustomValidity(
                        "یک ساعت معتبر انتخاب کنید."
                    );
                    if (report) {
                        timeVisible.reportValidity();
                    }
                    return false;
                }
                timeVisible.value = normalizedTime;
                timeVisible.setCustomValidity("");
                machine = `${gregorianDate}T${normalizedTime}`;
            }

            nativeValue.set.call(input, machine);
            if (dispatch) {
                dispatchTemporalEvents(input);
            }
            return true;
        }

        Object.defineProperty(input, "value", {
            configurable: true,
            enumerable: true,
            get() {
                return nativeValue.get.call(input);
            },
            set(value) {
                nativeValue.set.call(input, value ?? "");
                syncVisible();
            },
        });

        input.type = "hidden";
        input.insertAdjacentElement("afterend", wrapper);
        syncVisible();

        const picker = createCalendarPicker({
            anchor: visible,
            trigger,
            getSelected: selectedJalali,
            canOpen: () => !input.disabled && !input.readOnly,
            onSelect(jalali) {
                visible.value = toPersianDigits(
                    `${jalali.jy}/${pad(jalali.jm)}/${pad(jalali.jd)}`
                );
                visible.setCustomValidity("");
                syncMachine();
            },
            onClear() {
                visible.value = "";
                if (timeVisible) {
                    timeVisible.value = "";
                }
                nativeValue.set.call(input, "");
                visible.setCustomValidity("");
                timeVisible?.setCustomValidity("");
                dispatchTemporalEvents(input);
            },
        });

        let timePicker = null;
        if (timeVisible && timeTrigger) {
            timePicker = createTimePicker({
                anchor: timeVisible,
                trigger: timeTrigger,
                getSelected: () => timeVisible.value,
                canOpen: () => !input.disabled && !input.readOnly,
                onSelect(value) {
                    timeVisible.value = value;
                    timeVisible.setCustomValidity("");
                    syncMachine();
                },
                onClear() {
                    timeVisible.value = "";
                    timeVisible.setCustomValidity("");
                    syncMachine();
                },
            });
        }

        const observer = new MutationObserver(() => {
            visible.disabled = input.disabled;
            visible.required = input.required;
            visible.readOnly = originalReadOnly || input.readOnly;
            trigger.disabled = input.disabled || originalReadOnly || input.readOnly;
            if (timeVisible) {
                timeVisible.disabled = input.disabled;
                timeVisible.required = input.required;
                timeVisible.readOnly = true;
            }
            if (timeTrigger) {
                timeTrigger.disabled = input.disabled || input.readOnly;
            }
            if (input.disabled || input.readOnly) {
                picker.close();
                timePicker?.close();
            }
        });
        observer.observe(input, {
            attributes: true,
            attributeFilter: ["disabled", "readonly", "required"],
        });
        observer.takeRecords();
        visible.disabled = input.disabled;
        visible.readOnly = originalReadOnly;
        trigger.disabled = input.disabled || originalReadOnly;
        if (timeVisible) {
            timeVisible.disabled = input.disabled;
            timeVisible.readOnly = true;
        }
        if (timeTrigger) {
            timeTrigger.disabled = input.disabled || originalReadOnly;
        }

        if (input.form) {
            input.form.addEventListener("reset", () => {
                setTimeout(syncVisible, 0);
            });

            input.form.addEventListener("submit", event => {
                if (!syncMachine({ dispatch: false, report: true })) {
                    event.preventDefault();
                    event.stopImmediatePropagation();
                }
            }, true);
        }
    }

    function enhanceTimeInput(input) {
        if (input.dataset.time24Enhanced === "1") {
            return;
        }
        if (input.type !== "time") {
            return;
        }

        input.dataset.time24Enhanced = "1";
        const nativeValue = Object.getOwnPropertyDescriptor(
            HTMLInputElement.prototype,
            "value"
        );

        const wrapper = document.createElement("div");
        wrapper.className = "jalali-time-part";

        const visible = document.createElement("input");
        visible.type = "text";
        visible.className = `${input.className} jalali-time-field`;
        visible.autocomplete = "off";
        visible.dir = "ltr";
        visible.placeholder = "انتخاب ساعت";
        visible.required = input.required;
        visible.readOnly = true;
        visible.dataset.time24MirrorFor = input.id || "";
        visible.setAttribute("aria-label", "انتخاب ساعت ۲۴ ساعته");
        visible.setAttribute("aria-haspopup", "dialog");
        visible.setAttribute("aria-expanded", "false");
        updateLabels(input, visible);

        const trigger = document.createElement("button");
        trigger.type = "button";
        trigger.className = "jalali-time-trigger";
        trigger.setAttribute("aria-label", "باز کردن انتخاب‌گر ساعت");
        trigger.innerHTML = `
            <svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">
                <circle cx="12" cy="12" r="9"/>
                <path d="M12 7v5l3 2"/>
            </svg>
        `;
        wrapper.append(visible, trigger);

        function syncVisible() {
            visible.value = String(nativeValue.get.call(input) || "").slice(0, 5);
            visible.setCustomValidity("");
        }

        function syncMachine({ dispatch = true, report = false } = {}) {
            const raw = visible.value.trim();
            if (!raw) {
                nativeValue.set.call(input, "");
                visible.setCustomValidity(
                    visible.required ? "انتخاب ساعت الزامی است." : ""
                );
                if (report && visible.validationMessage) {
                    visible.reportValidity();
                }
                if (dispatch) {
                    dispatchTemporalEvents(input);
                }
                return !visible.required;
            }

            const normalized = normalizeTimeValue(raw);
            if (!normalized) {
                visible.setCustomValidity("یک ساعت معتبر انتخاب کنید.");
                if (report) {
                    visible.reportValidity();
                }
                return false;
            }

            visible.value = normalized;
            visible.setCustomValidity("");
            nativeValue.set.call(input, normalized);
            if (dispatch) {
                dispatchTemporalEvents(input);
            }
            return true;
        }

        Object.defineProperty(input, "value", {
            configurable: true,
            enumerable: true,
            get() {
                return nativeValue.get.call(input);
            },
            set(value) {
                nativeValue.set.call(input, value ?? "");
                syncVisible();
            },
        });

        input.type = "hidden";
        input.insertAdjacentElement("afterend", wrapper);
        syncVisible();

        const picker = createTimePicker({
            anchor: visible,
            trigger,
            getSelected: () => visible.value,
            canOpen: () => !input.disabled && !input.readOnly,
            onSelect(value) {
                visible.value = value;
                visible.setCustomValidity("");
                syncMachine();
            },
            onClear() {
                visible.value = "";
                visible.setCustomValidity("");
                syncMachine();
            },
        });

        const observer = new MutationObserver(() => {
            visible.disabled = input.disabled;
            visible.required = input.required;
            visible.readOnly = true;
            trigger.disabled = input.disabled || input.readOnly;
            if (input.disabled || input.readOnly) {
                picker.close();
            }
        });
        observer.observe(input, {
            attributes: true,
            attributeFilter: ["disabled", "readonly", "required"],
        });
        visible.disabled = input.disabled;
        visible.readOnly = true;
        trigger.disabled = input.disabled || input.readOnly;

        if (input.form) {
            input.form.addEventListener("reset", () => {
                setTimeout(syncVisible, 0);
            });
            input.form.addEventListener("submit", event => {
                if (!syncMachine({ dispatch: false, report: true })) {
                    event.preventDefault();
                    event.stopImmediatePropagation();
                }
            }, true);
        }
    }

    function enhanceAllDateInputs(root = document) {
        root.querySelectorAll('input[type="date"], input[type="datetime-local"]')
            .forEach(enhanceDateInput);
    }

    function enhanceAllTimeInputs(root = document) {
        root.querySelectorAll('input[type="time"]')
            .forEach(enhanceTimeInput);
    }

    function enhanceAllTemporalInputs(root = document) {
        enhanceAllDateInputs(root);
        enhanceAllTimeInputs(root);
    }

    window.PileJalali = {
        MONTH_NAMES,
        toEnglishDigits,
        toPersianDigits,
        gregorianToJalali,
        jalaliToGregorian,
        jalaliMonthLength,
        parseJalali,
        parseJalaliDateTime,
        gregorianIsoToJalali,
        jalaliToGregorianIso,
        gregorianLocalDateTimeToJalali,
        jalaliLocalDateTimeToGregorian,
        fromDate,
        toDate,
        formatDate,
        formatDateTime,
        monthTitle,
        previousMonth,
        nextMonth,
        normalizeTimeValue,
        enhanceAllDateInputs,
        enhanceAllTimeInputs,
        enhanceAllTemporalInputs,
    };

    document.addEventListener("DOMContentLoaded", () => {
        enhanceAllTemporalInputs();

        const observer = new MutationObserver(mutations => {
            mutations.forEach(mutation => {
                mutation.addedNodes.forEach(node => {
                    if (!(node instanceof Element)) {
                        return;
                    }
                    if (node.matches?.('input[type="date"], input[type="datetime-local"], input[type="time"]')) {
                        enhanceAllTemporalInputs(node.parentElement || document);
                    } else {
                        enhanceAllTemporalInputs(node);
                    }
                });
            });
        });
        observer.observe(document.body, { childList: true, subtree: true });
    });
})();