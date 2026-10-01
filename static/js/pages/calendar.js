document.addEventListener("DOMContentLoaded", () => {
    const page = document.getElementById("calendar-page");

    if (!page) {
        return;
    }

    const sessionsUrl = page.dataset.sessionsUrl;
    const programsUrl = page.dataset.programsUrl;
    const roomsUrl = page.dataset.roomsUrl;
    const instructorsUrl = page.dataset.instructorsUrl;
    const sessionInstructorsTemplate = page.dataset.sessionInstructorsTemplate;
    const sessionInstructorReplaceTemplate = page.dataset.sessionInstructorReplaceTemplate;
    const attendanceUrl = page.dataset.attendanceUrl;
    const officialHolidaysUrl = page.dataset.officialHolidaysUrl;

    const canViewPrograms = page.dataset.canViewPrograms === "1";
    const canViewRooms = page.dataset.canViewRooms === "1";
    const canViewInstructors = page.dataset.canViewInstructors === "1";
    const canChangeSession = page.dataset.canChangeSession === "1";
    const canOverrideSession = page.dataset.canOverrideSession === "1";
    const canViewAttendance = page.dataset.canViewAttendance === "1";
    const canViewInstructorDirectory = page.dataset.canViewInstructorDirectory === "1";
    const canAddSessionInstructor = page.dataset.canAddSessionInstructor === "1";
    const canReplaceSessionInstructor = page.dataset.canReplaceSessionInstructor === "1";
    const isSuperuser = page.dataset.isSuperuser === "1";

    const grid = document.getElementById("calendar-grid");
    const title = document.getElementById("calendar-title");
    const programFilter = document.getElementById("calendar-program");
    const roomFilter = document.getElementById("calendar-room");
    const statusFilter = document.getElementById("calendar-status");
    const errorBox = document.getElementById("calendar-error");

    const drawer = document.getElementById("calendar-detail-drawer");
    const drawerBackdrop = document.getElementById("calendar-drawer-backdrop");
    const drawerTitle = document.getElementById("calendar-drawer-title");
    const drawerCloseButton = document.getElementById("calendar-drawer-close");
    const drawerBody = drawer.querySelector(".calendar-detail-drawer-body");
    const daySessionsContainer = document.getElementById("calendar-day-sessions");

    const todayJalali = PileJalali.fromDate(new Date());

    let currentJalali = {
        jy: todayJalali.jy,
        jm: todayJalali.jm,
    };

    let sessions = [];
    let officialHolidays = [];
    let selectedDay = null;
    let selectedDaySessions = [];
    const instructorCache = new Map();
    const roomCache = new Map();

    function csrfToken() {
        return document.querySelector("[name=csrfmiddlewaretoken]")?.value || "";
    }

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

    function formatErrors(data) {
        if (!data) {
            return "خطایی رخ داد.";
        }

        if (typeof data === "string") {
            return data;
        }

        if (data.detail) {
            return Array.isArray(data.detail)
                ? data.detail.join(" ")
                : data.detail;
        }

        return Object.values(data)
            .flat(Infinity)
            .filter((value) => typeof value === "string")
            .join(" ") || "خطایی رخ داد.";
    }

    async function request(url, options = {}) {
        const response = await fetch(url, {
            credentials: "same-origin",
            ...options,
            headers: {
                "Content-Type": "application/json",
                ...options.headers,
            },
        });

        let data = {};

        try {
            data = await response.json();
        } catch {
        }

        if (!response.ok) {
            const error = new Error(formatErrors(data));
            error.status = response.status;
            error.data = data;
            throw error;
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

    function showDrawer() {
        drawer.classList.add("show");
        drawer.setAttribute("aria-hidden", "false");
        drawerBackdrop.hidden = false;
        requestAnimationFrame(() => {
            drawerBackdrop.classList.add("show");
        });
        document.body.classList.add("calendar-drawer-open");
    }

    function closeDrawer() {
        drawer.classList.remove("show");
        drawer.setAttribute("aria-hidden", "true");
        drawerBackdrop.classList.remove("show");
        document.body.classList.remove("calendar-drawer-open");

        window.setTimeout(() => {
            if (!drawer.classList.contains("show")) {
                drawerBackdrop.hidden = true;
            }
        }, 200);
    }

    function showDayView() {
        drawerTitle.textContent = selectedDay
            ? `خدمات ${PileJalali.formatDate(selectedDay)}`
            : "خدمات روز";
        drawerBody.scrollTop = 0;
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

    function machineTime(value) {
        const date = new Date(value);
        return `${String(date.getHours()).padStart(2, "0")}:${String(date.getMinutes()).padStart(2, "0")}`;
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
            const serviceTitle = service.title || "بدون دسته‌بندی خدمات";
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

        const holidayParams = new URLSearchParams();
        holidayParams.set("date_from", dateKey(monthStart()));
        holidayParams.set("date_to", dateKey(monthEnd()));
        holidayParams.set("page_size", "100");

        [sessions, officialHolidays] = await Promise.all([
            requestAll(`${sessionsUrl}?${params}`),
            requestAll(`${officialHolidaysUrl}?${holidayParams}`),
        ]);
        renderCalendar();
    }

    function renderOfficialHoliday(cell, holiday) {
        if (!holiday) {
            return;
        }

        const wrapper = document.createElement("div");
        wrapper.className = "calendar-official-holiday";
        wrapper.innerHTML = `
            <span class="calendar-official-holiday-badge">تعطیل رسمی</span>
            <span class="calendar-official-holiday-title">${escapeHtml(holiday.title)}</span>
        `;
        cell.appendChild(wrapper);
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

    function sessionNumberLabel(session) {
        if (!session.session_number) {
            return session.session_type === "makeup"
                ? "جلسه جبرانی"
                : "—";
        }

        const number = Number(session.session_number).toLocaleString("fa-IR");
        const total = Number(session.session_total || 0).toLocaleString("fa-IR");
        const prefix = session.session_type === "makeup" ? "جبرانیِ " : "";
        return `${prefix}جلسه ${number} از ${total}`;
    }

    function attendanceHref(sessionId) {
        const separator = attendanceUrl.includes("?") ? "&" : "?";
        return `${attendanceUrl}${separator}session=${encodeURIComponent(sessionId)}`;
    }

    function timeEditorHtml(session) {
        if (!canChangeSession || session.status !== "scheduled") {
            return "";
        }

        const overrideHtml = canOverrideSession
            ? `
                <div class="calendar-session-override d-none">
                    <div class="form-check mb-2">
                        <input
                            class="form-check-input calendar-time-allow-override"
                            type="checkbox"
                            id="calendar-time-override-${session.id}"
                        >
                        <label
                            class="form-check-label"
                            for="calendar-time-override-${session.id}"
                        >
                            عبور از تداخل
                        </label>
                    </div>
                    <textarea
                        class="form-control form-control-sm calendar-time-override-reason"
                        rows="2"
                        placeholder="دلیل عبور از تداخل"
                    ></textarea>
                </div>
            `
            : "";

        return `
            <div
                class="calendar-session-inline-editor d-none"
                data-editor="time"
                data-session-id="${session.id}"
            >
                <div class="fw-semibold mb-2">تغییر ساعت جلسه</div>
                <div class="row g-2">
                    <div class="col-6">
                        <label class="form-label small">ساعت شروع</label>
                        <input
                            type="time"
                            class="form-control form-control-sm calendar-session-start-time"
                            value="${escapeHtml(machineTime(session.starts_at))}"
                            required
                        >
                    </div>
                    <div class="col-6">
                        <label class="form-label small">ساعت پایان</label>
                        <input
                            type="time"
                            class="form-control form-control-sm calendar-session-end-time"
                            value="${escapeHtml(machineTime(session.ends_at))}"
                            required
                        >
                    </div>
                </div>

                <div class="alert alert-warning py-2 mt-2 mb-2 d-none calendar-session-edit-conflict"></div>
                ${overrideHtml}

                <div class="d-flex gap-2 mt-3">
                    <button
                        type="button"
                        class="btn btn-primary btn-sm calendar-save-session-time"
                        data-session-id="${session.id}"
                    >
                        ذخیره ساعت
                    </button>
                    <button
                        type="button"
                        class="btn btn-outline-secondary btn-sm calendar-close-editor"
                    >
                        انصراف
                    </button>
                </div>
            </div>
        `;
    }

    function canManageSessionInstructor(session) {
        if (
            session.status !== "scheduled"
            || !canViewInstructors
            || !canViewInstructorDirectory
        ) {
            return false;
        }

        const assignments = session.instructors || [];
        return assignments.length
            ? canReplaceSessionInstructor
            : canAddSessionInstructor;
    }

    function canCreateMakeup(session) {
        return (
            canChangeSession
            && session.status === "cancelled"
            && session.session_type !== "makeup"
            && ["not_required", "pending", "proposed"].includes(
                session.makeup_status
            )
        );
    }

    function makeupEditorHtml(session) {
        if (!canCreateMakeup(session)) {
            return "";
        }

        const roomField = canViewRooms
            ? `
                <div class="mb-2">
                    <label class="form-label small">اتاق جلسه جبرانی</label>
                    <select class="form-select form-select-sm calendar-makeup-room" required>
                        <option value="${session.room?.id || ""}">${escapeHtml(session.room?.title || "اتاق فعلی")}</option>
                    </select>
                </div>
            `
            : `
                <input
                    type="hidden"
                    class="calendar-makeup-room"
                    value="${session.room?.id || ""}"
                >
                <div class="small text-secondary mb-2">
                    اتاق: ${escapeHtml(session.room?.title || "—")}
                </div>
            `;

        const overrideHtml = canOverrideSession
            ? `
                <div class="calendar-makeup-override d-none">
                    <div class="form-check mb-2">
                        <input
                            class="form-check-input calendar-makeup-allow-override"
                            type="checkbox"
                            id="calendar-makeup-override-${session.id}"
                        >
                        <label
                            class="form-check-label"
                            for="calendar-makeup-override-${session.id}"
                        >
                            عبور از تداخل
                        </label>
                    </div>
                    <textarea
                        class="form-control form-control-sm calendar-makeup-override-reason"
                        rows="2"
                        placeholder="دلیل عبور از تداخل"
                    ></textarea>
                </div>
            `
            : "";

        return `
            <div
                class="calendar-session-inline-editor d-none"
                data-editor="makeup"
                data-session-id="${session.id}"
            >
                <div class="fw-semibold mb-2">افزودن جلسه جبرانی</div>

                <div class="mb-2">
                    <label class="form-label small">تاریخ</label>
                    <input
                        type="date"
                        class="form-control form-control-sm calendar-makeup-date"
                        required
                    >
                </div>

                ${roomField}

                <div class="row g-2">
                    <div class="col-6">
                        <label class="form-label small">ساعت شروع</label>
                        <input
                            type="time"
                            class="form-control form-control-sm calendar-makeup-start-time"
                            value="${escapeHtml(machineTime(session.starts_at))}"
                            required
                        >
                    </div>
                    <div class="col-6">
                        <label class="form-label small">ساعت پایان</label>
                        <input
                            type="time"
                            class="form-control form-control-sm calendar-makeup-end-time"
                            value="${escapeHtml(machineTime(session.ends_at))}"
                            required
                        >
                    </div>
                </div>

                <div class="alert alert-warning py-2 mt-2 mb-2 d-none calendar-makeup-conflict"></div>
                ${overrideHtml}

                <div class="d-flex gap-2 mt-3">
                    <button
                        type="button"
                        class="btn btn-primary btn-sm calendar-save-makeup"
                        data-session-id="${session.id}"
                    >
                        ثبت جلسه جبرانی
                    </button>
                    <button
                        type="button"
                        class="btn btn-outline-secondary btn-sm calendar-close-editor"
                    >
                        انصراف
                    </button>
                </div>
            </div>
        `;
    }

    function instructorEditorHtml(session) {
        if (!canManageSessionInstructor(session)) {
            return "";
        }

        const assignments = session.instructors || [];
        const canAddPrimary = !assignments.length && canAddSessionInstructor;
        const canReplace = assignments.length && canReplaceSessionInstructor;

        if (!canAddPrimary && !canReplace) {
            return "";
        }

        const assignmentSelect = assignments.length
            ? `
                <div class="mb-2">
                    <label class="form-label small">مربی فعلی</label>
                    <select class="form-select form-select-sm calendar-current-assignment">
                        ${assignments.map((item) => `
                            <option
                                value="${item.assignment_id}"
                                data-instructor-id="${item.id}"
                            >
                                ${escapeHtml(item.full_name)} — ${escapeHtml(item.role_display || "مربی")}
                            </option>
                        `).join("")}
                    </select>
                </div>
            `
            : `
                <div class="alert alert-info py-2 small">
                    هنوز مربی‌ای برای این جلسه ثبت نشده است؛ مربی انتخابی به‌عنوان مربی اصلی ثبت می‌شود.
                </div>
            `;

        const overrideHtml = canOverrideSession
            ? `
                <div class="calendar-instructor-override d-none">
                    <div class="form-check mb-2">
                        <input
                            class="form-check-input calendar-instructor-allow-override"
                            type="checkbox"
                            id="calendar-instructor-override-${session.id}"
                        >
                        <label
                            class="form-check-label"
                            for="calendar-instructor-override-${session.id}"
                        >
                            عبور از تداخل مربی
                        </label>
                    </div>
                    <textarea
                        class="form-control form-control-sm calendar-instructor-override-reason"
                        rows="2"
                        placeholder="دلیل عبور از تداخل"
                    ></textarea>
                </div>
            `
            : "";

        return `
            <div
                class="calendar-session-inline-editor d-none"
                data-editor="instructor"
                data-session-id="${session.id}"
                data-organization-id="${session.organization_id || ""}"
            >
                <div class="fw-semibold mb-2">تغییر مربی جلسه</div>
                ${assignmentSelect}
                <div class="mb-2">
                    <label class="form-label small">مربی جدید</label>
                    <select class="form-select form-select-sm calendar-new-instructor" required>
                        <option value="">در حال بارگذاری...</option>
                    </select>
                </div>

                <div class="alert alert-warning py-2 mt-2 mb-2 d-none calendar-instructor-conflict"></div>
                ${overrideHtml}

                <div class="d-flex gap-2 mt-3">
                    <button
                        type="button"
                        class="btn btn-primary btn-sm calendar-save-session-instructor"
                        data-session-id="${session.id}"
                    >
                        ذخیره مربی
                    </button>
                    <button
                        type="button"
                        class="btn btn-outline-secondary btn-sm calendar-close-editor"
                    >
                        انصراف
                    </button>
                </div>
            </div>
        `;
    }

    function sessionDetailsHtml(session) {
        const roomRow = canViewRooms
            ? `
                <dt class="col-4">اتاق</dt>
                <dd class="col-8">${escapeHtml(session.room?.title || "—")}</dd>
            `
            : "";

        const instructorRow = canViewInstructors
            ? `
                <dt class="col-4">مربی</dt>
                <dd class="col-8">${escapeHtml(formatInstructors(session.instructors))}</dd>
            `
            : "";

        const canEditTime = canChangeSession && session.status === "scheduled";
        const canEditInstructor = canManageSessionInstructor(session);

        const actions = [];

        if (canEditTime) {
            actions.push(`
                <button
                    type="button"
                    class="btn btn-outline-primary btn-sm calendar-open-editor"
                    data-editor-target="time"
                >
                    تغییر ساعت
                </button>
            `);
        }

        if (canEditInstructor) {
            actions.push(`
                <button
                    type="button"
                    class="btn btn-outline-primary btn-sm calendar-open-editor"
                    data-editor-target="instructor"
                >
                    تغییر مربی
                </button>
            `);
        }

        if (canChangeSession && session.status === "scheduled") {
            actions.push(`
                <button
                    type="button"
                    class="btn btn-outline-danger btn-sm calendar-cancel-session"
                    data-session-id="${session.id}"
                >
                    لغو جلسه
                </button>
            `);
        }

        if (canCreateMakeup(session)) {
            actions.push(`
                <button
                    type="button"
                    class="btn btn-outline-warning btn-sm calendar-open-editor"
                    data-editor-target="makeup"
                >
                    افزودن جلسه جبرانی
                </button>
            `);
        }

        if (canViewAttendance) {
            actions.push(`
                <a
                    href="${escapeHtml(attendanceHref(session.id))}"
                    class="btn btn-outline-success btn-sm"
                >
                    حضور و غیاب این جلسه
                </a>
            `);
        }

        return `
            <dl class="row mb-0 calendar-session-details">
                <dt class="col-4">شماره جلسه</dt>
                <dd class="col-8 fw-semibold">${escapeHtml(sessionNumberLabel(session))}</dd>

                <dt class="col-4">دسته‌بندی خدمات</dt>
                <dd class="col-8">${escapeHtml(session.service?.title || "—")}</dd>

                <dt class="col-4">تاریخ</dt>
                <dd class="col-8">${escapeHtml(formatDate(session.starts_at))}</dd>

                <dt class="col-4">ساعت</dt>
                <dd class="col-8">
                    ${escapeHtml(formatTime(session.starts_at))}
                    تا
                    ${escapeHtml(formatTime(session.ends_at))}
                </dd>

                ${roomRow}
                ${instructorRow}

                <dt class="col-4">وضعیت</dt>
                <dd class="col-8">${escapeHtml(session.status_display || "—")}</dd>

                <dt class="col-4">تداخل</dt>
                <dd class="col-8">
                    ${session.is_conflict_overridden ? "Override شده" : "ندارد"}
                </dd>
            </dl>

            ${actions.length ? `
                <div class="calendar-session-actions d-flex flex-wrap gap-2 mt-3">
                    ${actions.join("")}
                </div>
            ` : ""}

            ${timeEditorHtml(session)}
            ${instructorEditorHtml(session)}
            ${makeupEditorHtml(session)}
        `;
    }

    function collapseDayProgram(item) {
        const button = item.querySelector(".calendar-day-program");
        const details = item.querySelector(".calendar-day-program-details");
        if (!button || !details) {
            return;
        }

        button.classList.remove("is-expanded");
        button.setAttribute("aria-expanded", "false");
        details.hidden = true;
    }

    function expandDayProgram(item) {
        const button = item.querySelector(".calendar-day-program");
        const details = item.querySelector(".calendar-day-program-details");
        if (!button || !details) {
            return;
        }

        button.classList.add("is-expanded");
        button.setAttribute("aria-expanded", "true");
        details.hidden = false;
    }

    function openDay(date, daySessions, expandSessionId = null, officialHoliday = null) {
        selectedDay = date;
        selectedDaySessions = sortSessions(daySessions);

        daySessionsContainer.innerHTML = "";

        if (officialHoliday) {
            const holidayBox = document.createElement("div");
            holidayBox.className = "calendar-official-holiday-detail";
            holidayBox.innerHTML = `
                <div class="fw-semibold">تعطیل رسمی کشور</div>
                <div>${escapeHtml(officialHoliday.title)}</div>
            `;
            daySessionsContainer.appendChild(holidayBox);
        }

        if (!selectedDaySessions.length) {
            const empty = document.createElement("div");
            empty.className = "calendar-day-empty-state";
            empty.textContent = "برای این روز خدمتی ثبت نشده است.";
            daySessionsContainer.appendChild(empty);
            showDayView();
            showDrawer();
            return;
        }

        const list = document.createElement("div");
        list.className = "calendar-day-program-list";

        selectedDaySessions.forEach((session) => {
            const item = document.createElement("div");
            item.className = "calendar-day-program-item";
            item.dataset.sessionId = String(session.id);

            const detailsId = `calendar-session-details-${session.id}`;
            const button = document.createElement("button");
            button.type = "button";
            button.className = `calendar-day-program ${statusClass(session.status)}`;
            button.setAttribute("aria-expanded", "false");
            button.setAttribute("aria-controls", detailsId);

            button.innerHTML = `
                <span class="calendar-day-program-title">
                    ${escapeHtml(session.program.title)}
                </span>
                <span class="calendar-day-program-time">
                    ساعت ${formatTime(session.starts_at)}
                </span>
            `;

            const details = document.createElement("div");
            details.id = detailsId;
            details.className = "calendar-day-program-details";
            details.hidden = true;
            details.innerHTML = sessionDetailsHtml(session);

            item.appendChild(button);
            item.appendChild(details);
            list.appendChild(item);
        });

        daySessionsContainer.appendChild(list);
        showDayView();
        showDrawer();

        if (expandSessionId) {
            const target = list.querySelector(
                `.calendar-day-program-item[data-session-id="${CSS.escape(String(expandSessionId))}"]`
            );

            if (target) {
                expandDayProgram(target);
                requestAnimationFrame(() => {
                    target.scrollIntoView({
                        block: "nearest",
                        behavior: "smooth",
                    });
                });
            }
        }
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

        const leadingEmptyCells = (firstDay.getDay() + 1) % 7;

        for (let i = 0; i < leadingEmptyCells; i++) {
            const empty = document.createElement("div");
            empty.className = "calendar-day calendar-day-empty";
            grid.appendChild(empty);
        }

        const sessionsByDate = {};
        const holidaysByDate = {};

        officialHolidays.forEach((holiday) => {
            holidaysByDate[holiday.date] = holiday;
        });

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
            const officialHoliday = holidaysByDate[key] || null;

            const cell = document.createElement("div");
            cell.className = "calendar-day calendar-day-clickable";
            cell.tabIndex = 0;
            cell.setAttribute("role", "button");
            cell.setAttribute(
                "aria-label",
                `مشاهده خدمات ${PileJalali.formatDate(date)}`
            );

            if (key === todayKey) {
                cell.classList.add("calendar-day-today");
            }

            if (officialHoliday) {
                cell.classList.add("calendar-day-official-holiday");
            }

            const number = document.createElement("div");
            number.className = "calendar-day-number";
            number.textContent = day.toLocaleString("fa-IR");
            cell.appendChild(number);

            renderOfficialHoliday(cell, officialHoliday);
            renderServiceSummary(cell, daySessions);

            cell.addEventListener("click", () => {
                openDay(date, daySessions, null, officialHoliday);
            });

            cell.addEventListener("keydown", (event) => {
                if (event.key !== "Enter" && event.key !== " ") {
                    return;
                }

                event.preventDefault();
                openDay(date, daySessions, null, officialHoliday);
            });

            grid.appendChild(cell);
        }
    }

    function sessionById(sessionId) {
        return sessions.find(
            (item) => String(item.id) === String(sessionId)
        );
    }

    function closeInlineEditors(item, except = null) {
        item.querySelectorAll(".calendar-session-inline-editor")
            .forEach((editor) => {
                if (editor !== except) {
                    editor.classList.add("d-none");
                }
            });
    }

    async function loadAvailableInstructors(session) {
        const organizationKey = String(session.organization_id || "default");

        if (instructorCache.has(organizationKey)) {
            return instructorCache.get(organizationKey);
        }

        const params = new URLSearchParams({
            is_active: "true",
            membership_active: "true",
            page_size: "100",
        });

        if (isSuperuser && session.organization_id) {
            params.set("organization", session.organization_id);
        }

        const instructors = await requestAll(`${instructorsUrl}?${params}`);
        instructorCache.set(organizationKey, instructors);
        return instructors;
    }

    async function loadAvailableRooms(session) {
        const organizationKey = String(session.organization_id || "default");

        if (roomCache.has(organizationKey)) {
            return roomCache.get(organizationKey);
        }

        const params = new URLSearchParams({
            is_active: "true",
            page_size: "100",
        });

        let rooms = await requestAll(`${roomsUrl}?${params}`);

        if (session.organization_id) {
            rooms = rooms.filter(
                (room) => String(room.organization?.id || "") === String(session.organization_id)
            );
        }

        roomCache.set(organizationKey, rooms);
        return rooms;
    }

    async function prepareMakeupEditor(item, session) {
        if (!canViewRooms) {
            return;
        }

        const editor = item.querySelector(
            '.calendar-session-inline-editor[data-editor="makeup"]'
        );
        const select = editor?.querySelector(".calendar-makeup-room");

        if (!editor || !select) {
            return;
        }

        const currentRoomId = String(session.room?.id || "");
        select.innerHTML = '<option value="">در حال بارگذاری...</option>';

        try {
            const rooms = await loadAvailableRooms(session);
            select.innerHTML = '<option value="">انتخاب اتاق</option>';

            rooms.forEach((room) => {
                const option = document.createElement("option");
                option.value = room.id;
                option.textContent = room.title;
                select.appendChild(option);
            });

            if (currentRoomId) {
                select.value = currentRoomId;
            }
        } catch (error) {
            select.innerHTML = '<option value="">خطا در دریافت اتاق‌ها</option>';
            throw error;
        }
    }

    function sessionInstructorListUrl(sessionId) {
        return sessionInstructorsTemplate.replace(
            "/0/",
            `/${sessionId}/`
        );
    }

    function sessionInstructorReplaceUrl(sessionId, assignmentId) {
        let url = sessionInstructorReplaceTemplate.replace(
            "/0/",
            `/${sessionId}/`
        );
        url = url.replace(
            "/0/",
            `/${assignmentId}/`
        );
        return url;
    }

    async function prepareInstructorEditor(item, session) {
        const editor = item.querySelector(
            '.calendar-session-inline-editor[data-editor="instructor"]'
        );

        if (!editor) {
            return;
        }

        const select = editor.querySelector(".calendar-new-instructor");
        select.innerHTML = '<option value="">در حال بارگذاری...</option>';

        try {
            const instructors = await loadAvailableInstructors(session);
            select.innerHTML = '<option value="">انتخاب مربی</option>';

            instructors.forEach((instructor) => {
                const option = document.createElement("option");
                option.value = instructor.id;
                option.textContent = instructor.full_name;
                select.appendChild(option);
            });
        } catch (error) {
            select.innerHTML = '<option value="">خطا در دریافت مربیان</option>';
            throw error;
        }
    }

    function combineSessionDateWithTime(baseValue, timeValue) {
        const match = String(timeValue || "").match(/^(\d{2}):(\d{2})$/);

        if (!match) {
            throw new Error("ساعت انتخاب‌شده معتبر نیست.");
        }

        const date = new Date(baseValue);
        date.setHours(Number(match[1]), Number(match[2]), 0, 0);
        return date.toISOString();
    }

    function combineDateAndTime(dateValue, timeValue) {
        if (!/^\d{4}-\d{2}-\d{2}$/.test(String(dateValue || ""))) {
            throw new Error("تاریخ جلسه جبرانی را انتخاب کنید.");
        }

        if (!/^\d{2}:\d{2}$/.test(String(timeValue || ""))) {
            throw new Error("ساعت جلسه جبرانی معتبر نیست.");
        }

        const date = new Date(`${dateValue}T${timeValue}:00`);

        if (Number.isNaN(date.getTime())) {
            throw new Error("تاریخ یا ساعت جلسه جبرانی معتبر نیست.");
        }

        return date.toISOString();
    }

    function renderConflictMessage(box, data, fallback) {
        const conflicts = data?.conflicts || [];
        const details = conflicts.map((conflict) => (
            conflict.resource_name
            || conflict.note
            || conflict.type
            || "تداخل زمانی"
        ));

        box.textContent = details.length
            ? `${fallback}: ${details.join("، ")}`
            : fallback;
        box.classList.remove("d-none");

        return conflicts.some(
            (conflict) => conflict.overridable === false
        );
    }

    async function refreshSelectedDay(expandSessionId = null) {
        await loadSessions();

        if (!selectedDay) {
            return;
        }

        const key = dateKey(selectedDay);
        const daySessions = sessions.filter(
            (session) => dateKey(new Date(session.starts_at)) === key
        );
        const officialHoliday = officialHolidays.find(
            (holiday) => holiday.date === key
        ) || null;
        openDay(selectedDay, daySessions, expandSessionId, officialHoliday);
    }

    async function saveSessionTime(button) {
        const item = button.closest(".calendar-day-program-item");
        const editor = button.closest(".calendar-session-inline-editor");
        const session = sessionById(button.dataset.sessionId);

        if (!item || !editor || !session) {
            return;
        }

        const startInput = editor.querySelector(".calendar-session-start-time");
        const endInput = editor.querySelector(".calendar-session-end-time");
        const conflictBox = editor.querySelector(".calendar-session-edit-conflict");
        const overrideBox = editor.querySelector(".calendar-session-override");
        const allowOverride = editor.querySelector(".calendar-time-allow-override");
        const overrideReason = editor.querySelector(".calendar-time-override-reason");

        conflictBox?.classList.add("d-none");

        let startsAt;
        let endsAt;

        try {
            startsAt = combineSessionDateWithTime(
                session.starts_at,
                startInput.value
            );
            endsAt = combineSessionDateWithTime(
                session.starts_at,
                endInput.value
            );
        } catch (error) {
            showError(error.message);
            return;
        }

        button.disabled = true;

        try {
            await request(`${sessionsUrl}${session.id}/reschedule/`, {
                method: "POST",
                headers: {
                    "X-CSRFToken": csrfToken(),
                },
                body: JSON.stringify({
                    room_id: session.room.id,
                    starts_at: startsAt,
                    ends_at: endsAt,
                    allow_override: allowOverride?.checked || false,
                    override_reason: overrideReason?.value.trim() || "",
                }),
            });

            await refreshSelectedDay(session.id);
        } catch (error) {
            if (error.status === 409 && conflictBox) {
                const hardConflict = renderConflictMessage(
                    conflictBox,
                    error.data,
                    "ساعت انتخاب‌شده تداخل دارد"
                );

                if (canOverrideSession && !hardConflict) {
                    overrideBox?.classList.remove("d-none");
                } else {
                    overrideBox?.classList.add("d-none");
                }
                return;
            }

            showError(error.message);
        } finally {
            button.disabled = false;
        }
    }

    async function saveSessionInstructor(button) {
        const item = button.closest(".calendar-day-program-item");
        const editor = button.closest(".calendar-session-inline-editor");
        const session = sessionById(button.dataset.sessionId);

        if (!item || !editor || !session) {
            return;
        }

        const newInstructor = editor.querySelector(".calendar-new-instructor");
        const assignmentSelect = editor.querySelector(".calendar-current-assignment");
        const conflictBox = editor.querySelector(".calendar-instructor-conflict");
        const overrideBox = editor.querySelector(".calendar-instructor-override");
        const allowOverride = editor.querySelector(".calendar-instructor-allow-override");
        const overrideReason = editor.querySelector(".calendar-instructor-override-reason");

        conflictBox?.classList.add("d-none");

        if (!newInstructor?.value) {
            showError("یک مربی جدید انتخاب کنید.");
            return;
        }

        button.disabled = true;

        try {
            if (assignmentSelect?.value) {
                await request(
                    sessionInstructorReplaceUrl(
                        session.id,
                        assignmentSelect.value
                    ),
                    {
                        method: "POST",
                        headers: {
                            "X-CSRFToken": csrfToken(),
                        },
                        body: JSON.stringify({
                            new_instructor_id: Number(newInstructor.value),
                            allow_override: allowOverride?.checked || false,
                            override_reason: overrideReason?.value.trim() || "",
                        }),
                    }
                );
            } else {
                await request(
                    sessionInstructorListUrl(session.id),
                    {
                        method: "POST",
                        headers: {
                            "X-CSRFToken": csrfToken(),
                        },
                        body: JSON.stringify({
                            instructor_id: Number(newInstructor.value),
                            role: "primary",
                            notes: "",
                            allow_override: allowOverride?.checked || false,
                            override_reason: overrideReason?.value.trim() || "",
                        }),
                    }
                );
            }

            await refreshSelectedDay(session.id);
        } catch (error) {
            if (error.status === 409 && conflictBox) {
                const hardConflict = renderConflictMessage(
                    conflictBox,
                    error.data,
                    "مربی انتخاب‌شده تداخل دارد"
                );

                if (canOverrideSession && !hardConflict) {
                    overrideBox?.classList.remove("d-none");
                } else {
                    overrideBox?.classList.add("d-none");
                }
                return;
            }

            showError(error.message);
        } finally {
            button.disabled = false;
        }
    }

    async function saveMakeup(button) {
        const item = button.closest(".calendar-day-program-item");
        const editor = button.closest(".calendar-session-inline-editor");
        const session = sessionById(button.dataset.sessionId);

        if (!item || !editor || !session) {
            return;
        }

        const dateInput = editor.querySelector(".calendar-makeup-date");
        const roomInput = editor.querySelector(".calendar-makeup-room");
        const startInput = editor.querySelector(".calendar-makeup-start-time");
        const endInput = editor.querySelector(".calendar-makeup-end-time");
        const conflictBox = editor.querySelector(".calendar-makeup-conflict");
        const overrideBox = editor.querySelector(".calendar-makeup-override");
        const allowOverride = editor.querySelector(".calendar-makeup-allow-override");
        const overrideReason = editor.querySelector(".calendar-makeup-override-reason");

        conflictBox?.classList.add("d-none");

        if (!roomInput?.value) {
            showError("اتاق جلسه جبرانی را انتخاب کنید.");
            return;
        }

        let startsAt;
        let endsAt;

        try {
            startsAt = combineDateAndTime(dateInput?.value, startInput?.value);
            endsAt = combineDateAndTime(dateInput?.value, endInput?.value);
        } catch (error) {
            showError(error.message);
            return;
        }

        if (new Date(endsAt) <= new Date(startsAt)) {
            showError("ساعت پایان جلسه جبرانی باید بعد از ساعت شروع باشد.");
            return;
        }

        button.disabled = true;

        try {
            await request(`${sessionsUrl}${session.id}/create-makeup/`, {
                method: "POST",
                headers: {
                    "X-CSRFToken": csrfToken(),
                },
                body: JSON.stringify({
                    room_id: Number(roomInput.value),
                    starts_at: startsAt,
                    ends_at: endsAt,
                    allow_override: allowOverride?.checked || false,
                    override_reason: overrideReason?.value.trim() || "",
                }),
            });

            await refreshSelectedDay(session.id);
        } catch (error) {
            if (error.status === 409 && conflictBox) {
                const hardConflict = renderConflictMessage(
                    conflictBox,
                    error.data,
                    "زمان جلسه جبرانی تداخل دارد"
                );

                if (canOverrideSession && !hardConflict) {
                    overrideBox?.classList.remove("d-none");
                } else {
                    overrideBox?.classList.add("d-none");
                }
                return;
            }

            showError(error.message);
        } finally {
            button.disabled = false;
        }
    }

    async function cancelSession(button) {
        const session = sessionById(button.dataset.sessionId);

        if (!session) {
            return;
        }

        const confirmed = window.confirm(
            `جلسه «${session.program.title}» در ساعت ${formatTime(session.starts_at)} لغو شود؟`
        );

        if (!confirmed) {
            return;
        }

        button.disabled = true;

        try {
            await request(`${sessionsUrl}${session.id}/cancel/`, {
                method: "POST",
                headers: {
                    "X-CSRFToken": csrfToken(),
                },
                body: JSON.stringify({}),
            });

            await refreshSelectedDay(session.id);
        } catch (error) {
            showError(error.message);
        } finally {
            button.disabled = false;
        }
    }

    daySessionsContainer.addEventListener("click", async (event) => {
        const item = event.target.closest(".calendar-day-program-item");

        if (!item) {
            return;
        }

        const programButton = event.target.closest(".calendar-day-program");

        if (programButton) {
            const wasExpanded = programButton.getAttribute("aria-expanded") === "true";
            const list = item.closest(".calendar-day-program-list");

            list.querySelectorAll(".calendar-day-program-item")
                .forEach((otherItem) => {
                    if (otherItem !== item) {
                        collapseDayProgram(otherItem);
                    }
                });

            if (wasExpanded) {
                collapseDayProgram(item);
                return;
            }

            expandDayProgram(item);

            requestAnimationFrame(() => {
                item.scrollIntoView({
                    block: "nearest",
                    behavior: "smooth",
                });
            });
            return;
        }

        const openEditorButton = event.target.closest(".calendar-open-editor");

        if (openEditorButton) {
            const editor = item.querySelector(
                `.calendar-session-inline-editor[data-editor="${openEditorButton.dataset.editorTarget}"]`
            );

            if (!editor) {
                return;
            }

            const shouldOpen = editor.classList.contains("d-none");
            closeInlineEditors(item, shouldOpen ? editor : null);
            editor.classList.toggle("d-none", !shouldOpen);

            if (shouldOpen) {
                try {
                    if (openEditorButton.dataset.editorTarget === "instructor") {
                        await prepareInstructorEditor(
                            item,
                            sessionById(item.dataset.sessionId)
                        );
                    } else if (openEditorButton.dataset.editorTarget === "makeup") {
                        await prepareMakeupEditor(
                            item,
                            sessionById(item.dataset.sessionId)
                        );
                    }
                } catch (error) {
                    showError(error.message);
                }
            }
            return;
        }

        if (event.target.closest(".calendar-close-editor")) {
            event.target
                .closest(".calendar-session-inline-editor")
                ?.classList.add("d-none");
            return;
        }

        const saveTimeButton = event.target.closest(".calendar-save-session-time");
        if (saveTimeButton) {
            await saveSessionTime(saveTimeButton);
            return;
        }

        const saveInstructorButton = event.target.closest(".calendar-save-session-instructor");
        if (saveInstructorButton) {
            await saveSessionInstructor(saveInstructorButton);
            return;
        }

        const saveMakeupButton = event.target.closest(".calendar-save-makeup");
        if (saveMakeupButton) {
            await saveMakeup(saveMakeupButton);
            return;
        }

        const cancelButton = event.target.closest(".calendar-cancel-session");
        if (cancelButton) {
            await cancelSession(cancelButton);
        }
    });

    drawerCloseButton.addEventListener("click", closeDrawer);
    drawerBackdrop.addEventListener("click", closeDrawer);

    document.addEventListener("keydown", (event) => {
        if (event.key === "Escape" && drawer.classList.contains("show")) {
            closeDrawer();
        }
    });

    document.getElementById("calendar-prev").addEventListener("click", async () => {
        currentJalali = PileJalali.previousMonth(
            currentJalali.jy,
            currentJalali.jm
        );

        try {
            await loadSessions();
        } catch (error) {
            showError(error.message);
        }
    });

    document.getElementById("calendar-next").addEventListener("click", async () => {
        currentJalali = PileJalali.nextMonth(
            currentJalali.jy,
            currentJalali.jm
        );

        try {
            await loadSessions();
        } catch (error) {
            showError(error.message);
        }
    });

    document.getElementById("calendar-today").addEventListener("click", async () => {
        const now = PileJalali.fromDate(new Date());
        currentJalali = {
            jy: now.jy,
            jm: now.jm,
        };

        try {
            await loadSessions();
        } catch (error) {
            showError(error.message);
        }
    });

    [programFilter, roomFilter, statusFilter]
        .filter(Boolean)
        .forEach((element) => {
            element.addEventListener("change", async () => {
                try {
                    await loadSessions();
                } catch (error) {
                    showError(error.message);
                }
            });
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
