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

        const visible = document.createElement("input");
        visible.type = "text";
        visible.className = input.className;
        visible.autocomplete = "off";
        visible.dir = "ltr";
        visible.inputMode = "numeric";
        visible.dataset.jalaliMirrorFor = input.id || "";
        if (input.id) {
            visible.id = `${input.id}-jalali`;
            document.querySelectorAll(`label[for="${input.id}"]`).forEach(label => {
                label.htmlFor = visible.id;
            });
        }
        visible.placeholder = originalType === "date"
            ? "۱۴۰۵/۰۶/۳۰"
            : "۱۴۰۵/۰۶/۳۰ ۱۴:۳۰";

        if (input.disabled) {
            visible.disabled = true;
        }
        if (input.readOnly) {
            visible.readOnly = true;
        }
        if (input.required) {
            visible.required = true;
        }

        function machineToVisible(value) {
            return originalType === "date"
                ? gregorianIsoToJalali(value, true)
                : gregorianLocalDateTimeToJalali(value);
        }

        function visibleToMachine(value) {
            return originalType === "date"
                ? jalaliToGregorianIso(value)
                : jalaliLocalDateTimeToGregorian(value);
        }

        function syncVisible() {
            visible.value = machineToVisible(nativeValue.get.call(input));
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
        input.insertAdjacentElement("afterend", visible);
        syncVisible();

        function validateAndSync() {
            if (!visible.value.trim()) {
                nativeValue.set.call(input, "");
                visible.setCustomValidity(
                    visible.required ? "تاریخ الزامی است." : ""
                );
                return;
            }

            const machine = visibleToMachine(visible.value);
            if (!machine) {
                visible.setCustomValidity(
                    originalType === "date"
                        ? "تاریخ شمسی معتبر وارد کنید؛ مثل ۱۴۰۵/۰۶/۳۰."
                        : "تاریخ و ساعت شمسی معتبر وارد کنید؛ مثل ۱۴۰۵/۰۶/۳۰ ۱۴:۳۰."
                );
                return;
            }

            visible.setCustomValidity("");
            nativeValue.set.call(input, machine);
            syncVisible();

            input.dispatchEvent(new Event("input", { bubbles: true }));
            input.dispatchEvent(new Event("change", { bubbles: true }));
        }

        visible.addEventListener("change", validateAndSync);
        visible.addEventListener("blur", validateAndSync);
        visible.addEventListener("input", () => visible.setCustomValidity(""));

        const observer = new MutationObserver(() => {
            visible.disabled = input.disabled;
            visible.readOnly = input.readOnly;
            visible.required = input.required;
        });
        observer.observe(input, {
            attributes: true,
            attributeFilter: ["disabled", "readonly", "required"],
        });

        if (input.form) {
            input.form.addEventListener("reset", () => {
                setTimeout(syncVisible, 0);
            });

            input.form.addEventListener("submit", event => {
                validateAndSync();
                if (!visible.checkValidity()) {
                    event.preventDefault();
                    visible.reportValidity();
                }
            }, true);
        }
    }

    function enhanceAllDateInputs(root = document) {
        root.querySelectorAll('input[type="date"], input[type="datetime-local"]')
            .forEach(enhanceDateInput);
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
        enhanceAllDateInputs,
    };

    document.addEventListener("DOMContentLoaded", () => {
        enhanceAllDateInputs();
    });
})();