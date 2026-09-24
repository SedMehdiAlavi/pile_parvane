document.addEventListener("DOMContentLoaded", () => {
    const page = document.getElementById("services-page");
    if (!page) return;

    const apiUrl = page.dataset.apiUrl;
    const roomsUrl = page.dataset.roomsUrl;
    const programTypesUrl = page.dataset.programTypesUrl;
    const organizationsUrl = page.dataset.organizationsUrl;
    const canChange = page.dataset.canChange === "1";

    const tableBody = document.getElementById("services-table-body");
    const searchInput = document.getElementById("service-search");
    const statusFilter = document.getElementById("service-status-filter");
    const pageError = document.getElementById("services-error");
    const form = document.getElementById("service-form");
    const modalElement = document.getElementById("service-modal");
    const modal = modalElement ? new bootstrap.Modal(modalElement) : null;
    const createButton = document.getElementById("create-service-button");
    const idInput = document.getElementById("service-id");
    const titleInput = document.getElementById("service-title");
    const programTypeInput = document.getElementById("service-program-type");
    const capacityInput = document.getElementById("service-capacity");
    const descriptionInput = document.getElementById("service-description");
    const organizationInput = document.getElementById("service-organization");
    const ageMinValueInput = document.getElementById("service-age-min-value");
    const ageMinUnitInput = document.getElementById("service-age-min-unit");
    const ageMaxValueInput = document.getElementById("service-age-max-value");
    const ageMaxUnitInput = document.getElementById("service-age-max-unit");
    const tuitionInput = document.getElementById("service-tuition");
    const roomsOptions = document.getElementById("service-rooms-options");
    const schedulesContainer = document.getElementById("service-schedules");
    const addScheduleButton = document.getElementById("add-service-schedule");
    const formError = document.getElementById("service-form-error");
    const modalTitle = document.getElementById("service-modal-title");

    let rooms = [];
    let programTypes = [];

    const WEEKDAYS = [
        [5, "شنبه"],
        [6, "یکشنبه"],
        [0, "دوشنبه"],
        [1, "سه‌شنبه"],
        [2, "چهارشنبه"],
        [3, "پنجشنبه"],
        [4, "جمعه"],
    ];

    function getCsrfToken() {
        return document.querySelector("[name=csrfmiddlewaretoken]")?.value;
    }

    function showError(element, message) {
        if (!element) return;
        element.textContent = message;
        element.classList.remove("d-none");
    }

    function hideError(element) {
        if (!element) return;
        element.textContent = "";
        element.classList.add("d-none");
    }

    function escapeHtml(value) {
        const div = document.createElement("div");
        div.textContent = value ?? "";
        return div.innerHTML;
    }

    function escapeAttribute(value) {
        return escapeHtml(value)
            .replaceAll('"', "&quot;")
            .replaceAll("'", "&#39;");
    }

    function collectErrorMessages(value) {
        if (value == null) return [];
        if (typeof value === "string") return [value];
        if (Array.isArray(value)) return value.flatMap(collectErrorMessages);
        if (typeof value === "object") {
            return Object.values(value).flatMap(collectErrorMessages);
        }
        return [String(value)];
    }

    function formatErrors(data) {
        return collectErrorMessages(data).join(" ");
    }

    function extractResults(data) {
        return Array.isArray(data) ? data : (data.results || []);
    }

    async function apiRequest(url, options = {}) {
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
            // پاسخ بدون JSON
        }

        if (!response.ok) {
            throw new Error(formatErrors(data) || "خطایی رخ داد.");
        }

        return data;
    }

    function ageValueToMonths(value, unit) {
        const number = Number(value || 0);
        return unit === "year" ? number * 12 : number;
    }

    function setAgeInput(months, valueInput, unitInput, allowEmpty = false) {
        if ((months === null || months === "") && allowEmpty) {
            valueInput.value = "";
            unitInput.value = "year";
            return;
        }

        const number = Number(months || 0);
        if (number % 12 === 0) {
            valueInput.value = number / 12;
            unitInput.value = "year";
        } else {
            valueInput.value = number;
            unitInput.value = "month";
        }
    }

    function formatAge(months) {
        if (months == null || months === "") return "بدون محدودیت";
        const number = Number(months);
        if (number % 12 === 0) return `${number / 12} سال`;
        return `${number} ماه`;
    }

    function formatAgeRange(service) {
        return `${formatAge(service.age_min_months)} تا ${formatAge(service.age_max_months)}`;
    }

    function currentOrganizationId() {
        return organizationInput?.value || null;
    }

    function selectedRoomIds() {
        return Array.from(
            roomsOptions?.querySelectorAll(".service-room-checkbox:checked") || []
        ).map(input => Number(input.value));
    }

    function renderRoomOptions(selectedIds = []) {
        if (!roomsOptions) return;

        const organizationId = currentOrganizationId();
        const selected = new Set(selectedIds.map(Number));
        const availableRooms = rooms.filter(room => {
            if (!organizationId) return true;
            return String(room.organization?.id) === String(organizationId);
        });

        if (!availableRooms.length) {
            roomsOptions.innerHTML = '<div class="small text-secondary">اتاق فعالی وجود ندارد.</div>';
            return;
        }

        roomsOptions.innerHTML = availableRooms.map(room => `
            <label class="d-flex align-items-center gap-2 mb-1">
                <input
                    type="checkbox"
                    class="form-check-input service-room-checkbox mt-0"
                    value="${room.id}"
                    ${selected.has(Number(room.id)) ? "checked" : ""}
                >
                <span>${escapeHtml(room.title)}</span>
                <span class="small text-secondary">(ظرفیت ${room.capacity})</span>
            </label>
        `).join("");
    }

    function scheduleWeekdayHtml(selected = []) {
        const selectedSet = new Set((selected || []).map(Number));
        return WEEKDAYS.map(([value, label]) => `
            <label class="d-flex align-items-center gap-1 small">
                <input
                    type="checkbox"
                    class="form-check-input service-schedule-weekday mt-0"
                    value="${value}"
                    ${selectedSet.has(value) ? "checked" : ""}
                >
                ${label}
            </label>
        `).join("");
    }

    function addScheduleRow(schedule = {}) {
        if (!schedulesContainer) return;

        const row = document.createElement("div");
        row.className = "card service-schedule-row";
        row.innerHTML = `
            <div class="card-body py-3">
                <input
                    type="hidden"
                    class="service-schedule-id"
                    value="${schedule.id || ""}"
                >
                <div class="d-flex justify-content-between align-items-start gap-2 mb-3">
                    <strong>سانس</strong>
                    <button
                        type="button"
                        class="btn btn-sm btn-outline-danger remove-service-schedule"
                    >
                        حذف سانس
                    </button>
                </div>
                <div class="row g-3">
                    <div class="col-lg-4">
                        <label class="form-label">نام سانس</label>
                        <input
                            type="text"
                            class="form-control service-schedule-title"
                            maxlength="100"
                            placeholder="مثلاً سانس اول"
                            value="${escapeAttribute(schedule.title || "")}"
                        >
                    </div>
                    <div class="col-lg-4 col-md-6">
                        <label class="form-label">ساعت شروع</label>
                        <input
                            type="time"
                            class="form-control service-schedule-time"
                            value="${escapeAttribute((schedule.start_time || "17:00").slice(0, 5))}"
                            required
                        >
                    </div>
                    <div class="col-lg-4 col-md-6">
                        <label class="form-label">مدت (دقیقه)</label>
                        <input
                            type="number"
                            min="1"
                            class="form-control service-schedule-duration"
                            value="${Number(schedule.duration_minutes || 60)}"
                            required
                        >
                    </div>
                    <div class="col-12">
                        <label class="form-label d-block">روزهای هفته</label>
                        <div class="d-flex flex-wrap gap-3">
                            ${scheduleWeekdayHtml(schedule.weekdays || [])}
                        </div>
                    </div>
                </div>
            </div>
        `;

        row.querySelector(".remove-service-schedule")?.addEventListener("click", () => {
            row.remove();
            refreshScheduleLabels();
        });

        schedulesContainer.appendChild(row);
        refreshScheduleLabels();
    }

    function refreshScheduleLabels() {
        schedulesContainer?.querySelectorAll(".service-schedule-row").forEach((row, index) => {
            const title = row.querySelector("strong");
            if (title) title.textContent = `سانس ${index + 1}`;
        });
    }

    function collectSchedules() {
        return Array.from(
            schedulesContainer?.querySelectorAll(".service-schedule-row") || []
        ).map((row, index) => {
            const weekdays = Array.from(
                row.querySelectorAll(".service-schedule-weekday:checked")
            ).map(input => Number(input.value));

            if (!weekdays.length) {
                throw new Error(`برای سانس ${index + 1} حداقل یک روز هفته انتخاب کنید.`);
            }

            const result = {
                title: row.querySelector(".service-schedule-title").value.trim(),
                weekdays,
                start_time: row.querySelector(".service-schedule-time").value,
                duration_minutes: Number(
                    row.querySelector(".service-schedule-duration").value
                ),
            };

            const id = row.querySelector(".service-schedule-id").value;
            if (id) result.id = Number(id);
            return result;
        });
    }

    async function loadOrganizations() {
        if (!organizationsUrl || !organizationInput) return;

        const data = await apiRequest(`${organizationsUrl}?page_size=100`);
        organizationInput.innerHTML = '<option value="">انتخاب کنید</option>';

        extractResults(data).forEach(organization => {
            const option = document.createElement("option");
            option.value = organization.id;
            option.textContent = organization.name;
            organizationInput.appendChild(option);
        });
    }

    function renderProgramTypeOptions(selectedId = null) {
        if (!programTypeInput) return;
        const organizationId = currentOrganizationId();
        const available = programTypes.filter(item => {
            if (!item.is_active && Number(item.id) !== Number(selectedId)) return false;
            if (!organizationId) return true;
            return String(item.organization?.id) === String(organizationId);
        });
        programTypeInput.innerHTML = '<option value="">بدون نوع پیش‌فرض</option>' + available.map(item =>
            `<option value="${item.id}" ${Number(item.id) === Number(selectedId) ? "selected" : ""}>${escapeHtml(item.name)}</option>`
        ).join("");
    }

    async function loadProgramTypes() {
        if (!programTypesUrl) return;
        const data = await apiRequest(`${programTypesUrl}?page_size=100`);
        programTypes = extractResults(data);
        renderProgramTypeOptions(programTypeInput?.value || null);
    }

    async function loadRooms() {
        if (!roomsUrl) return;
        const data = await apiRequest(`${roomsUrl}?page_size=100&is_active=true`);
        rooms = extractResults(data);
        renderRoomOptions(selectedRoomIds());
    }

    async function loadServices() {
        hideError(pageError);
        const params = new URLSearchParams();

        if (searchInput.value.trim()) params.set("search", searchInput.value.trim());
        if (statusFilter.value) params.set("is_active", statusFilter.value);
        params.set("page_size", "100");

        try {
            const data = await apiRequest(`${apiUrl}?${params.toString()}`);
            renderServices(extractResults(data));
        } catch (error) {
            showError(pageError, error.message);
        }
    }

    function renderServices(services) {
        tableBody.innerHTML = "";

        if (!services.length) {
            const columns = organizationsUrl ? 10 : 9;
            tableBody.innerHTML = `
                <tr>
                    <td colspan="${columns}" class="text-center text-secondary py-4">
                        خدمتی پیدا نشد.
                    </td>
                </tr>
            `;
            return;
        }

        services.forEach(service => {
            const row = document.createElement("tr");
            const organizationColumn = organizationsUrl ? `
                <td>${escapeHtml(service.organization?.name || "—")}</td>
            ` : "";

            let actions = "";
            if (canChange) {
                actions = `
                    <button
                        type="button"
                        class="btn btn-sm btn-outline-primary edit-service"
                        data-id="${service.id}"
                    >ویرایش</button>
                    <button
                        type="button"
                        class="btn btn-sm ${service.is_active ? "btn-outline-danger" : "btn-outline-success"} toggle-service"
                        data-id="${service.id}"
                        data-active="${service.is_active}"
                        data-programs="${service.active_program_count || 0}"
                        data-sessions="${service.future_session_count || 0}"
                    >${service.is_active ? "غیرفعال" : "فعال"}</button>
                `;
            }

            const roomTitles = (service.rooms || []).map(room => room.title).join("، ") || "—";

            row.innerHTML = `
                ${organizationColumn}
                <td>${escapeHtml(service.title)}</td>
                <td>${escapeHtml(service.program_type?.name || "—")}</td>
                <td>${escapeHtml(formatAgeRange(service))}</td>
                <td>${Number(service.tuition || 0).toLocaleString("fa-IR")}</td>
                <td>${service.capacity}</td>
                <td>${service.shift_count ?? (service.schedules || []).length}</td>
                <td>${escapeHtml(roomTitles)}</td>
                <td>
                    ${service.is_active
                        ? '<span class="badge text-bg-success">فعال</span>'
                        : '<span class="badge text-bg-secondary">غیرفعال</span>'}
                </td>
                <td class="text-end">
                    <div class="d-flex gap-2 justify-content-end flex-wrap">${actions}</div>
                </td>
            `;

            tableBody.appendChild(row);
        });
    }

    function resetForm() {
        form?.reset();
        if (idInput) idInput.value = "";
        if (organizationInput) organizationInput.disabled = false;
        if (ageMinValueInput) ageMinValueInput.value = "0";
        if (ageMinUnitInput) ageMinUnitInput.value = "year";
        if (ageMaxValueInput) ageMaxValueInput.value = "";
        if (ageMaxUnitInput) ageMaxUnitInput.value = "year";
        if (tuitionInput) tuitionInput.value = "0";
        if (schedulesContainer) schedulesContainer.innerHTML = "";
        renderRoomOptions([]);
        renderProgramTypeOptions(null);
        hideError(formError);
    }

    createButton?.addEventListener("click", () => {
        resetForm();
        addScheduleRow();
        modalTitle.textContent = "افزودن خدمت";
        modal?.show();
    });

    addScheduleButton?.addEventListener("click", () => addScheduleRow());

    organizationInput?.addEventListener("change", () => { renderRoomOptions([]); renderProgramTypeOptions(null); });

    tableBody.addEventListener("click", async event => {
        const editButton = event.target.closest(".edit-service");
        const toggleButton = event.target.closest(".toggle-service");

        if (editButton) {
            hideError(pageError);
            try {
                const service = await apiRequest(`${apiUrl}${editButton.dataset.id}/`);
                resetForm();

                idInput.value = service.id;
                titleInput.value = service.title;
                capacityInput.value = service.capacity;
                descriptionInput.value = service.description;
                tuitionInput.value = service.tuition ?? 0;
                renderProgramTypeOptions(service.program_type?.id || null);

                setAgeInput(service.age_min_months, ageMinValueInput, ageMinUnitInput);
                setAgeInput(
                    service.age_max_months,
                    ageMaxValueInput,
                    ageMaxUnitInput,
                    true
                );

                if (organizationInput) {
                    organizationInput.value = service.organization.id;
                    organizationInput.disabled = true;
                }

                renderRoomOptions((service.rooms || []).map(room => room.id));
                (service.schedules || []).forEach(addScheduleRow);

                modalTitle.textContent = "ویرایش خدمت";
                modal?.show();
            } catch (error) {
                showError(pageError, error.message);
            }
            return;
        }

        if (toggleButton) {
            hideError(pageError);
            const id = toggleButton.dataset.id;
            const active = toggleButton.dataset.active === "true";
            const action = active ? "deactivate" : "activate";

            if (active) {
                const programCount = Number(toggleButton.dataset.programs || 0);
                const sessionCount = Number(toggleButton.dataset.sessions || 0);
                const warning = programCount || sessionCount
                    ? `با غیرفعال‌کردن این خدمت، ثبت‌نام بسته می‌شود و ${programCount.toLocaleString("fa-IR")} برنامهٔ جاری و ${sessionCount.toLocaleString("fa-IR")} جلسهٔ آینده لغو خواهند شد. سوابق حذف نمی‌شوند. ادامه می‌دهید؟`
                    : "این خدمت غیرفعال و ثبت‌نام آن بسته شود؟";
                if (!window.confirm(warning)) return;
            }

            try {
                await apiRequest(`${apiUrl}${id}/${action}/`, {
                    method: "POST",
                    headers: { "X-CSRFToken": getCsrfToken() },
                });
                await loadServices();
            } catch (error) {
                showError(pageError, error.message);
            }
        }
    });

    form?.addEventListener("submit", async event => {
        event.preventDefault();
        hideError(formError);

        try {
            const ageMinMonths = ageValueToMonths(
                ageMinValueInput.value,
                ageMinUnitInput.value
            );
            const ageMaxMonths = ageMaxValueInput.value === ""
                ? null
                : ageValueToMonths(ageMaxValueInput.value, ageMaxUnitInput.value);

            if (ageMaxMonths !== null && ageMaxMonths < ageMinMonths) {
                throw new Error("حداکثر سن نمی‌تواند کمتر از حداقل سن باشد.");
            }

            const id = idInput.value;
            const payload = {
                title: titleInput.value.trim(),
                program_type_id: programTypeInput?.value ? Number(programTypeInput.value) : null,
                description: descriptionInput.value.trim(),
                capacity: Number(capacityInput.value),
                age_min_months: ageMinMonths,
                age_max_months: ageMaxMonths,
                tuition: Number(tuitionInput.value || 0),
                room_ids: selectedRoomIds(),
                schedules: collectSchedules(),
            };

            if (!id && organizationInput) {
                payload.organization_id = Number(organizationInput.value);
            }

            await apiRequest(id ? `${apiUrl}${id}/` : apiUrl, {
                method: id ? "PATCH" : "POST",
                headers: { "X-CSRFToken": getCsrfToken() },
                body: JSON.stringify(payload),
            });

            modal?.hide();
            await loadServices();
        } catch (error) {
            showError(formError, error.message);
        }
    });

    let searchTimeout;
    searchInput.addEventListener("input", () => {
        clearTimeout(searchTimeout);
        searchTimeout = setTimeout(loadServices, 300);
    });
    statusFilter.addEventListener("change", loadServices);

    async function init() {
        try {
            await Promise.all([loadOrganizations(), loadRooms(), loadProgramTypes()]);
            await loadServices();
        } catch (error) {
            showError(pageError, error.message);
        }
    }

    init();
});
