document.addEventListener("DOMContentLoaded", () => {
    const page = document.getElementById("calendar-page");

    if (!page) {
        return;
    }

    const sessionsUrl = page.dataset.sessionsUrl;
    const programsUrl = page.dataset.programsUrl;
    const roomsUrl = page.dataset.roomsUrl;

    const canViewPrograms = page.dataset.canViewPrograms === "1";
    const canViewRooms = page.dataset.canViewRooms === "1";
    const canViewInstructors = page.dataset.canViewInstructors === "1";

    const grid = document.getElementById("calendar-grid");
    const title = document.getElementById("calendar-title");
    const programFilter = document.getElementById("calendar-program");
    const roomFilter = document.getElementById("calendar-room");
    const statusFilter = document.getElementById("calendar-status");
    const errorBox = document.getElementById("calendar-error");

    const dayModalElement = document.getElementById("calendar-day-modal");
    const sessionModalElement = document.getElementById("calendar-session-modal");

    const dayModal = new bootstrap.Modal(dayModalElement);
    const sessionModal = new bootstrap.Modal(sessionModalElement);

    const dayModalTitle = document.getElementById("calendar-day-title");
    const daySessionsContainer = document.getElementById("calendar-day-sessions");
    const detailBackButton = document.getElementById("calendar-detail-back");

    const todayJalali = PileJalali.fromDate(new Date());

    let currentJalali = {
        jy: todayJalali.jy,
        jm: todayJalali.jm,
    };

    let sessions = [];
    let selectedDay = null;
    let selectedDaySessions = [];

    function showError(message) {
        errorBox.textContent = message;
        errorBox.classList.remove("d-none");
    }

    function hideError() {
        errorBox.textContent = "";
        errorBox.classList.add("d-none");
    }

    function escapeHtml(value) {
        const div = document.createElement("div");
        div.textContent = value ?? "";
        return div.innerHTML;
    }

    async function request(url) {
        const response = await fetch(url, {
            credentials: "same-origin",
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || "خطایی رخ داد.");
        }

        return data;
    }

    async function requestAll(url) {
        let next = url;
        const results = [];

        while (next) {
            const data = await request(next);

            if (Array.isArray(data)) {
                return data;
            }

            results.push(...(data.results || []));
            next = data.next;
        }

        return results;
    }

    function monthStart() {
        return PileJalali.toDate(
            currentJalali.jy,
            currentJalali.jm,
            1,
            0,
            0,
            0,
            0
        );
    }

    function monthEnd() {
        const next = PileJalali.nextMonth(
            currentJalali.jy,
            currentJalali.jm
        );

        return new Date(
            PileJalali.toDate(
                next.jy,
                next.jm,
                1
            ).getTime() - 1
        );
    }

    function dateKey(date) {
        const year = date.getFullYear();
        const month = String(date.getMonth() + 1).padStart(2, "0");
        const day = String(date.getDate()).padStart(2, "0");
        return `${year}-${month}-${day}`;
    }

    function formatTime(value) {
        return new Intl.DateTimeFormat("fa-IR", {
            hour: "2-digit",
            minute: "2-digit",
            hourCycle: "h23",
        }).format(new Date(value));
    }

    function formatDate(value) {
        return PileJalali.formatDate(new Date(value));
    }

    function statusClass(status) {
        switch (status) {
            case "scheduled":
                return "calendar-session-scheduled";
            case "completed":
                return "calendar-session-completed";
            case "cancelled":
                return "calendar-session-cancelled";
            default:
                return "";
        }
    }

    function sortSessions(items) {
        return [...items].sort(
            (a, b) => new Date(a.starts_at) - new Date(b.starts_at)
        );
    }

    function groupSessionsByService(items) {
        const groups = new Map();

        sortSessions(items).forEach((session) => {
            const service = session.service || {};
            const serviceTitle = service.title || "بدون خدمت";
            const key = service.id ? `id:${service.id}` : `title:${serviceTitle}`;

            if (!groups.has(key)) {
                groups.set(key, {
                    title: serviceTitle,
                    count: 0,
                    firstStart: new Date(session.starts_at).getTime(),
                });
            }

            groups.get(key).count += 1;
        });

        return [...groups.values()].sort(
            (a, b) => a.firstStart - b.firstStart
        );
    }

    async function loadFilters() {
        const tasks = [];

        if (canViewPrograms && programFilter) {
            tasks.push(
                requestAll(`${programsUrl}?page_size=100`).then((programs) => {
                    programs.forEach((program) => {
                        const option = document.createElement("option");
                        option.value = program.id;
                        option.textContent = program.title;
                        programFilter.appendChild(option);
                    });
                })
            );
        }

        if (canViewRooms && roomFilter) {
            tasks.push(
                requestAll(`${roomsUrl}?page_size=100`).then((rooms) => {
                    rooms.forEach((room) => {
                        const option = document.createElement("option");
                        option.value = room.id;
                        option.textContent = room.title;
                        roomFilter.appendChild(option);
                    });
                })
            );
        }

        await Promise.all(tasks);
    }

    async function loadSessions() {
        hideError();

        const params = new URLSearchParams();
        params.set("starts_after", monthStart().toISOString());
        params.set("starts_before", monthEnd().toISOString());
        params.set("ordering", "starts_at");
        params.set("page_size", "100");

        if (programFilter?.value) {
            params.set("program", programFilter.value);
        }

        if (roomFilter?.value) {
            params.set("room", roomFilter.value);
        }

        if (statusFilter?.value) {
            params.set("status", statusFilter.value);
        }

        try {
            sessions = await requestAll(`${sessionsUrl}?${params}`);
            renderCalendar();
        } catch (error) {
            showError(error.message);
        }
    }

    function renderServiceSummary(cell, daySessions) {
        const summary = document.createElement("div");
        summary.className = "calendar-service-summary";

        groupSessionsByService(daySessions).forEach((group) => {
            const line = document.createElement("div");
            line.className = "calendar-service-summary-item";

            line.innerHTML = `
                <span class="calendar-service-count">
                    ${group.count.toLocaleString("fa-IR")}
                </span>
                <span class="calendar-service-title">
                    ${escapeHtml(group.title)}
                </span>
            `;

            summary.appendChild(line);
        });

        cell.appendChild(summary);
    }

    function openDay(date, daySessions) {
        selectedDay = date;
        selectedDaySessions = sortSessions(daySessions);

        dayModalTitle.textContent = `برنامه‌های ${PileJalali.formatDate(date)}`;
        daySessionsContainer.innerHTML = "";

        if (!selectedDaySessions.length) {
            const empty = document.createElement("div");
            empty.className = "calendar-day-empty-state";
            empty.textContent = "برای این روز برنامه‌ای ثبت نشده است.";
            daySessionsContainer.appendChild(empty);
            dayModal.show();
            return;
        }

        const list = document.createElement("div");
        list.className = "calendar-day-program-list";

        selectedDaySessions.forEach((session) => {
            const button = document.createElement("button");
            button.type = "button";
            button.className = `calendar-day-program ${statusClass(session.status)}`;

            button.innerHTML = `
                <span class="calendar-day-program-title">
                    ${escapeHtml(session.program.title)}
                </span>
                <span class="calendar-day-program-time">
                    ساعت ${formatTime(session.starts_at)}
                </span>
            `;

            button.addEventListener("click", () => {
                openSessionFromDay(session);
            });

            list.appendChild(button);
        });

        daySessionsContainer.appendChild(list);
        dayModal.show();
    }

    function renderCalendar() {
        grid.innerHTML = "";

        title.textContent = PileJalali.monthTitle(
            currentJalali.jy,
            currentJalali.jm
        );

        const firstDay = monthStart();
        const daysInMonth = PileJalali.jalaliMonthLength(
            currentJalali.jy,
            currentJalali.jm
        );

        // شنبه = اولین ستون
        const leadingEmptyCells = (firstDay.getDay() + 1) % 7;

        for (let i = 0; i < leadingEmptyCells; i++) {
            const empty = document.createElement("div");
            empty.className = "calendar-day calendar-day-empty";
            grid.appendChild(empty);
        }

        const sessionsByDate = {};

        sessions.forEach((session) => {
            const key = dateKey(new Date(session.starts_at));

            if (!sessionsByDate[key]) {
                sessionsByDate[key] = [];
            }

            sessionsByDate[key].push(session);
        });

        const todayKey = dateKey(new Date());

        for (let day = 1; day <= daysInMonth; day++) {
            const date = PileJalali.toDate(
                currentJalali.jy,
                currentJalali.jm,
                day
            );
            const key = dateKey(date);
            const daySessions = sessionsByDate[key] || [];

            const cell = document.createElement("div");
            cell.className = "calendar-day calendar-day-clickable";
            cell.tabIndex = 0;
            cell.setAttribute("role", "button");
            cell.setAttribute(
                "aria-label",
                `مشاهده برنامه‌های ${PileJalali.formatDate(date)}`
            );

            if (key === todayKey) {
                cell.classList.add("calendar-day-today");
            }

            const number = document.createElement("div");
            number.className = "calendar-day-number";
            number.textContent = day.toLocaleString("fa-IR");
            cell.appendChild(number);

            renderServiceSummary(cell, daySessions);

            cell.addEventListener("click", () => {
                openDay(date, daySessions);
            });

            cell.addEventListener("keydown", (event) => {
                if (event.key !== "Enter" && event.key !== " ") {
                    return;
                }

                event.preventDefault();
                openDay(date, daySessions);
            });

            grid.appendChild(cell);
        }
    }

    function formatInstructors(instructors) {
        if (instructors === null) {
            return "عدم دسترسی";
        }

        if (!instructors?.length) {
            return "تخصیص داده نشده";
        }

        return instructors
            .map((item) => {
                if (!item.role_display) {
                    return item.full_name;
                }
                return `${item.full_name} (${item.role_display})`;
            })
            .join("، ");
    }

    function populateSessionDetails(session) {
        document.getElementById("calendar-detail-program").textContent =
            session.program.title;

        document.getElementById("calendar-detail-service").textContent =
            session.service?.title || "—";

        document.getElementById("calendar-detail-date").textContent =
            formatDate(session.starts_at);

        document.getElementById("calendar-detail-time").textContent =
            `${formatTime(session.starts_at)} تا ${formatTime(session.ends_at)}`;

        const roomElement = document.getElementById("calendar-detail-room");
        if (roomElement) {
            roomElement.textContent = session.room?.title || "—";
        }

        const instructorsElement = document.getElementById(
            "calendar-detail-instructors"
        );
        if (instructorsElement && canViewInstructors) {
            instructorsElement.textContent = formatInstructors(session.instructors);
        }

        document.getElementById("calendar-detail-status").textContent =
            session.status_display;

        document.getElementById("calendar-detail-conflict").textContent =
            session.is_conflict_overridden ? "Override شده" : "ندارد";
    }

    function openSessionFromDay(session) {
        populateSessionDetails(session);
        detailBackButton.classList.remove("d-none");

        dayModalElement.addEventListener(
            "hidden.bs.modal",
            () => sessionModal.show(),
            { once: true }
        );
        dayModal.hide();
    }

    detailBackButton.addEventListener("click", () => {
        sessionModalElement.addEventListener(
            "hidden.bs.modal",
            () => {
                if (selectedDay) {
                    dayModal.show();
                }
            },
            { once: true }
        );
        sessionModal.hide();
    });

    document.getElementById("calendar-prev").addEventListener("click", () => {
        currentJalali = PileJalali.previousMonth(
            currentJalali.jy,
            currentJalali.jm
        );
        loadSessions();
    });

    document.getElementById("calendar-next").addEventListener("click", () => {
        currentJalali = PileJalali.nextMonth(
            currentJalali.jy,
            currentJalali.jm
        );
        loadSessions();
    });

    document.getElementById("calendar-today").addEventListener("click", () => {
        const now = PileJalali.fromDate(new Date());
        currentJalali = {
            jy: now.jy,
            jm: now.jm,
        };
        loadSessions();
    });

    [programFilter, roomFilter, statusFilter]
        .filter(Boolean)
        .forEach((element) => {
            element.addEventListener("change", loadSessions);
        });

    async function init() {
        try {
            await loadFilters();
            await loadSessions();
        } catch (error) {
            showError(error.message);
        }
    }

    init();
});
