document.addEventListener("DOMContentLoaded", () => {
    const page = document.getElementById("instructors-page");
    if (!page) return;

    const apiUrl = page.dataset.apiUrl;
    const unavailabilityUrl = page.dataset.unavailabilityUrl;
    const organizationsUrl = page.dataset.organizationsUrl;

    const isSuperuser = page.dataset.isSuperuser === "1";
    const canCreateUsers = page.dataset.canCreateUsers === "1";
    const usersUrl = page.dataset.usersUrl;
    const canChangeInstructor = page.dataset.canChangeInstructor === "1";
    const canChangeMembership = page.dataset.canChangeMembership === "1";
    const canAddMembership = page.dataset.canAddMembership === "1";
    const canViewUnavailability = page.dataset.canViewUnavailability === "1";
    const canAddUnavailability = page.dataset.canAddUnavailability === "1";
    const canChangeUnavailability = page.dataset.canChangeUnavailability === "1";
    const canDeleteUnavailability = page.dataset.canDeleteUnavailability === "1";

    const tableBody = document.getElementById("instructors-table-body");
    const searchInput = document.getElementById("instructor-search");
    const statusFilter = document.getElementById("instructor-status-filter");
    const organizationFilter = document.getElementById("instructor-organization-filter");
    const pageError = document.getElementById("instructors-error");
    const createButton = document.getElementById("create-instructor-button");

    const form = document.getElementById("instructor-form");
    const modalElement = document.getElementById("instructor-modal");
    const modal = modalElement ? new bootstrap.Modal(modalElement) : null;
    const modalTitle = document.getElementById("instructor-modal-title");
    const idInput = document.getElementById("instructor-id");
    const sourceSelect = document.getElementById("instructor-source-type");
    const sourceWrapper = document.getElementById("instructor-source-wrapper");
    const userSelect = document.getElementById("instructor-user-id");
    const userHelp = document.getElementById("instructor-user-help");
    let eligibleUsersRequest = 0;
    const userWrapper = document.getElementById("instructor-user-wrapper");
    const nameWrapper = document.getElementById("instructor-name-wrapper");
    const mobileWrapper = document.getElementById("instructor-mobile-wrapper");
    const fullNameInput = document.getElementById("instructor-full-name");
    const mobileInput = document.getElementById("instructor-mobile");
    const organizationInput = document.getElementById("instructor-organization");
    const organizationWrapper = document.getElementById("instructor-organization-wrapper");
    const formError = document.getElementById("instructor-form-error");

    const addUnavailabilityButton = document.getElementById("add-instructor-unavailability");
    const unavailabilityList = document.getElementById("instructor-unavailability-list");
    const unavailabilityEmpty = document.getElementById("instructor-unavailability-empty");

    const weekdayOptions = [
        [5, "شنبه"],
        [6, "یکشنبه"],
        [0, "دوشنبه"],
        [1, "سه‌شنبه"],
        [2, "چهارشنبه"],
        [3, "پنجشنبه"],
        [4, "جمعه"],
    ];

    let restrictionRows = [];
    let deletedRestrictionIds = [];

    function csrfToken() {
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

    function formatErrors(data) {
        if (typeof data === "string") return data;
        if (data?.detail) return data.detail;

        return Object.values(data || {})
            .flat(Infinity)
            .join(" ");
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
        }

        if (!response.ok) {
            throw new Error(formatErrors(data) || "خطایی رخ داد.");
        }

        return data;
    }

    async function requestAll(url) {
        let next = url;
        const results = [];

        while (next) {
            const data = await apiRequest(next);
            if (Array.isArray(data)) return data;
            results.push(...(data.results || []));
            next = data.next;
        }

        return results;
    }

    async function loadOrganizations() {
        if (!organizationsUrl) return;

        const data = await apiRequest(`${organizationsUrl}?page_size=100`);
        const organizations = data.results || data;

        if (organizationFilter) {
            organizationFilter.innerHTML = '<option value="">همه مجموعه‌ها</option>';
        }
        if (organizationInput) {
            organizationInput.innerHTML = '<option value="">انتخاب کنید</option>';
        }

        organizations.forEach(organization => {
            if (organizationFilter) {
                const option = document.createElement("option");
                option.value = organization.id;
                option.textContent = organization.name;
                organizationFilter.appendChild(option);
            }
            if (organizationInput) {
                const option = document.createElement("option");
                option.value = organization.id;
                option.textContent = organization.name;
                organizationInput.appendChild(option);
            }
        });
        // With only one center, selecting it automatically avoids an empty user dropdown.
        if (isSuperuser && organizationInput && organizations.length === 1) {
            organizationInput.value = String(organizations[0].id);
        }
    }

    async function loadInstructors() {
        hideError(pageError);
        const params = new URLSearchParams();

        if (searchInput.value.trim()) params.set("search", searchInput.value.trim());
        if (statusFilter.value) params.set("is_active", statusFilter.value);
        if (organizationFilter?.value) params.set("organization", organizationFilter.value);
        params.set("page_size", "100");

        try {
            const data = await apiRequest(`${apiUrl}?${params}`);
            renderInstructors(data.results || data);
        } catch (error) {
            showError(pageError, error.message);
        }
    }

    function renderInstructors(instructors) {
        tableBody.innerHTML = "";

        if (!instructors.length) {
            tableBody.innerHTML = `
                <tr>
                    <td colspan="5" class="text-center text-secondary py-4">
                        مربی‌ای پیدا نشد.
                    </td>
                </tr>
            `;
            return;
        }

        instructors.forEach(instructor => {
            const row = document.createElement("tr");
            const membership = instructor.membership;
            const membershipStatus = !membership
                ? (instructor.source_type === "external"
                    ? '<span class="badge text-bg-info">خارج از سامانه</span>'
                    : (instructor.source_type === "user"
                        ? '<span class="badge text-bg-primary">عضو سامانه</span>'
                        : '<span class="text-secondary">—</span>'))
                : membership.is_active
                    ? '<span class="badge text-bg-success">فعال</span>'
                    : '<span class="badge text-bg-secondary">غیرفعال</span>';

            let actions = "";
            if (isSuperuser || canChangeInstructor || canViewUnavailability) {
                actions += `
                    <button
                        type="button"
                        class="btn btn-sm btn-outline-primary edit-instructor"
                        data-id="${instructor.id}"
                    >
                        ${canChangeInstructor || isSuperuser ? "ویرایش" : "محدودیت‌ها"}
                    </button>
                `;
            }

            if (membership && (canChangeMembership || isSuperuser)) {
                actions += `
                    <button
                        type="button"
                        class="btn btn-sm ${membership.is_active ? "btn-outline-danger" : "btn-outline-success"} toggle-membership"
                        data-id="${instructor.id}"
                        data-active="${membership.is_active}"
                    >
                        ${membership.is_active ? "قطع همکاری" : "فعال‌کردن همکاری"}
                    </button>
                `;
            }

            if (isSuperuser) {
                actions += `
                    <button
                        type="button"
                        class="btn btn-sm ${instructor.is_active ? "btn-outline-danger" : "btn-outline-success"} toggle-instructor"
                        data-id="${instructor.id}"
                        data-active="${instructor.is_active}"
                    >
                        ${instructor.is_active ? "غیرفعال‌کردن مربی" : "فعال‌کردن مربی"}
                    </button>
                `;
            }

            row.innerHTML = `
                <td>${escapeHtml(instructor.full_name)}</td>
                <td>${escapeHtml(instructor.mobile || "—")}</td>
                <td>
                    ${instructor.is_active
                        ? '<span class="badge text-bg-success">فعال</span>'
                        : '<span class="badge text-bg-danger">غیرفعال</span>'}
                </td>
                <td>${membershipStatus}</td>
                <td class="text-end">
                    <div class="d-flex gap-2 justify-content-end flex-wrap">${actions}</div>
                </td>
            `;

            tableBody.appendChild(row);
        });
    }

    function emptyRestriction() {
        return {
            id: null,
            date: "",
            start_time: "17:00",
            end_time: "21:00",
            repeat_mode: "once",
            weekday: null,
            note: "",
        };
    }

    function normalizeRestriction(item) {
        return {
            id: item.id || null,
            date: item.date || "",
            start_time: String(item.start_time || "").slice(0, 5),
            end_time: String(item.end_time || "").slice(0, 5),
            repeat_mode: item.repeat_mode || "once",
            weekday: item.weekday ?? null,
            note: item.note || "",
        };
    }

    function restrictionEditable(row) {
        return row.id ? canChangeUnavailability : canAddUnavailability;
    }

    function renderRestrictions() {
        if (!unavailabilityList || !unavailabilityEmpty) return;

        unavailabilityList.innerHTML = "";
        unavailabilityEmpty.classList.toggle("d-none", restrictionRows.length > 0);

        restrictionRows.forEach((row, index) => {
            const editable = restrictionEditable(row);
            const recurring = row.repeat_mode !== "once";
            const card = document.createElement("div");
            card.className = "border rounded p-3 instructor-unavailability-row";
            card.dataset.index = String(index);

            const weekdaySelect = recurring ? `
                <div class="col-md-4">
                    <label class="form-label">روز هفته</label>
                    <select
                        class="form-select"
                        data-restriction-field="weekday"
                        ${editable ? "" : "disabled"}
                        required
                    >
                        <option value="">انتخاب کنید</option>
                        ${weekdayOptions.map(([value, label]) => `
                            <option value="${value}" ${Number(row.weekday) === value ? "selected" : ""}>
                                ${label}
                            </option>
                        `).join("")}
                    </select>
                </div>
            ` : "";

            const canRemove = row.id ? canDeleteUnavailability : canAddUnavailability;

            card.innerHTML = `
                <div class="d-flex justify-content-between align-items-center gap-2 mb-3">
                    <strong class="small">محدودیت ${index + 1}</strong>
                    ${canRemove ? `
                        <button
                            type="button"
                            class="btn btn-sm btn-outline-danger remove-instructor-unavailability"
                        >
                            حذف
                        </button>
                    ` : ""}
                </div>

                <div class="row g-3">
                    <div class="col-md-4">
                        <label class="form-label">نوع محدودیت</label>
                        <select
                            class="form-select"
                            data-restriction-field="repeat_mode"
                            ${editable ? "" : "disabled"}
                        >
                            <option value="once" ${row.repeat_mode === "once" ? "selected" : ""}>فقط در یک روز / ساعت مشخص</option>
                            <option value="weekly" ${row.repeat_mode === "weekly" ? "selected" : ""}>تا پایان ماه</option>
                            <option value="weekly_year" ${row.repeat_mode === "weekly_year" ? "selected" : ""}>تا پایان سال</option>
                        </select>
                        <div class="form-text">
                            ${recurring
                                ? "در روز هفته انتخاب‌شده، از تاریخ شروع تا پایان بازه تکرار می‌شود."
                                : "فقط برای همان تاریخ و بازه ساعت اعمال می‌شود."}
                        </div>
                    </div>

                    <div class="col-md-4">
                        <label class="form-label">${recurring ? "تاریخ شروع" : "تاریخ"}</label>
                        <input
                            type="date"
                            class="form-control"
                            data-restriction-field="date"
                            value="${escapeHtml(row.date)}"
                            ${editable ? "" : "disabled"}
                            required
                        >
                    </div>

                    ${weekdaySelect}

                    <div class="col-md-4">
                        <label class="form-label">از ساعت</label>
                        <input
                            type="time"
                            class="form-control"
                            data-restriction-field="start_time"
                            value="${escapeHtml(row.start_time)}"
                            ${editable ? "" : "disabled"}
                            required
                        >
                    </div>

                    <div class="col-md-4">
                        <label class="form-label">تا ساعت</label>
                        <input
                            type="time"
                            class="form-control"
                            data-restriction-field="end_time"
                            value="${escapeHtml(row.end_time)}"
                            ${editable ? "" : "disabled"}
                            required
                        >
                    </div>

                    <div class="${recurring ? "col-md-4" : "col-md-8"}">
                        <label class="form-label">توضیحات</label>
                        <input
                            type="text"
                            class="form-control"
                            data-restriction-field="note"
                            maxlength="500"
                            value="${escapeHtml(row.note)}"
                            placeholder="مثلاً این زمان امکان حضور ندارد"
                            ${editable ? "" : "disabled"}
                        >
                    </div>
                </div>
            `;

            unavailabilityList.appendChild(card);
        });
    }

    async function loadRestrictions(instructorId) {
        restrictionRows = [];
        deletedRestrictionIds = [];

        if (!canViewUnavailability || !unavailabilityUrl || !instructorId) {
            renderRestrictions();
            return;
        }

        const params = new URLSearchParams({
            instructor: String(instructorId),
            page_size: "100",
            ordering: "date,start_time",
        });

        if (isSuperuser) {
            if (!organizationInput?.value) {
                renderRestrictions();
                return;
            }
            params.set("organization", organizationInput.value);
        }

        const rows = await requestAll(`${unavailabilityUrl}?${params}`);
        restrictionRows = rows.map(normalizeRestriction);
        renderRestrictions();
    }

    function validateRestrictions() {
        for (let index = 0; index < restrictionRows.length; index += 1) {
            const row = restrictionRows[index];
            if (!row.date || !row.start_time || !row.end_time) {
                throw new Error(`اطلاعات محدودیت ${index + 1} کامل نیست.`);
            }
            if (row.end_time <= row.start_time) {
                throw new Error(`در محدودیت ${index + 1} ساعت پایان باید بعد از ساعت شروع باشد.`);
            }
            if (row.repeat_mode !== "once" && (row.weekday === null || row.weekday === "")) {
                throw new Error(`برای محدودیت ${index + 1} روز هفته را انتخاب کنید.`);
            }
        }
    }

    function restrictionPayload(row, instructorId, organizationId, includeOrganization = false) {
        const payload = {
            instructor_id: Number(instructorId),
            date: row.date,
            start_time: row.start_time,
            end_time: row.end_time,
            repeat_mode: row.repeat_mode,
            weekday: row.repeat_mode === "once" ? null : Number(row.weekday),
            note: row.note.trim(),
        };

        if (includeOrganization && organizationId) {
            payload.organization_id = Number(organizationId);
        }

        return payload;
    }

    async function saveRestrictions(instructorId, organizationId) {
        if (!canViewUnavailability || !unavailabilityUrl) return;
        validateRestrictions();

        if (canDeleteUnavailability) {
            for (const id of deletedRestrictionIds) {
                await apiRequest(`${unavailabilityUrl}${id}/`, {
                    method: "DELETE",
                    headers: { "X-CSRFToken": csrfToken() },
                });
            }
        }

        for (const row of restrictionRows) {
            if (row.id) {
                if (!canChangeUnavailability) continue;
                await apiRequest(`${unavailabilityUrl}${row.id}/`, {
                    method: "PATCH",
                    headers: { "X-CSRFToken": csrfToken() },
                    body: JSON.stringify(
                        restrictionPayload(row, instructorId, organizationId)
                    ),
                });
            } else {
                if (!canAddUnavailability) continue;
                await apiRequest(unavailabilityUrl, {
                    method: "POST",
                    headers: { "X-CSRFToken": csrfToken() },
                    body: JSON.stringify(
                        restrictionPayload(
                            row,
                            instructorId,
                            organizationId,
                            isSuperuser
                        )
                    ),
                });
            }
        }
    }

    function setEligibleUserHelp(message, showUsersLink = false) {
        if (!userHelp) return;
        userHelp.replaceChildren();
        if (message) userHelp.appendChild(document.createTextNode(message));
        if (showUsersLink && canCreateUsers && usersUrl) {
            userHelp.appendChild(document.createTextNode(" "));
            const link = document.createElement("a");
            link.href = usersUrl;
            link.textContent = "مدیریت کاربران";
            userHelp.appendChild(link);
        }
    }

    function setUserPlaceholder(label) {
        if (!userSelect) return;
        userSelect.replaceChildren();
        const option = document.createElement("option");
        option.value = "";
        option.textContent = label;
        userSelect.appendChild(option);
        userSelect.value = "";
    }

    async function loadEligibleUsers(selectedUserId = "") {
        if (!userSelect) return;
        const requestId = ++eligibleUsersRequest;
        const organizationId = isSuperuser ? organizationInput?.value : "";
        if (isSuperuser && !organizationId) {
            setUserPlaceholder("ابتدا مجموعه را انتخاب کنید");
            setEligibleUserHelp("برای نمایش کاربران عضو، ابتدا مجموعه را از بالای فرم انتخاب کنید.");
            userSelect.disabled = true;
            return;
        }
        setUserPlaceholder("در حال دریافت کاربران...");
        setEligibleUserHelp("در حال دریافت کاربران فعال مجموعه...");
        userSelect.disabled = true;
        const params = new URLSearchParams();
        if (organizationId) params.set("organization", organizationId);
        try {
            const users = await apiRequest(`${apiUrl}eligible-users/?${params}`);
            if (requestId !== eligibleUsersRequest) return;
            setUserPlaceholder(users.length ? "انتخاب کاربر" : "کاربر قابل انتخابی وجود ندارد");
            users.forEach(user => {
                const option = document.createElement("option");
                option.value = user.id;
                option.textContent = `${user.name} (${user.mobile || user.username})`;
                userSelect.appendChild(option);
            });
            if (selectedUserId) {
                if (!users.some(user => String(user.id) === String(selectedUserId))) {
                    const option = document.createElement("option");
                    option.value = selectedUserId;
                    option.textContent = "کاربر فعلی مربی";
                    userSelect.appendChild(option);
                }
                userSelect.value = String(selectedUserId);
            }
            if (!users.length && !selectedUserId) {
                setEligibleUserHelp(
                    "در این مجموعه کاربر فعالِ بدون پرونده مربی وجود ندارد. " +
                    "برای انتخاب کاربر سایت، ابتدا از بخش کاربران حسابی فعال برای همین مجموعه بسازید؛ " +
                    "یا از حالت «مربی خارج از سامانه» استفاده کنید.",
                    true
                );
            } else {
                setEligibleUserHelp("فقط کاربران فعال همین مجموعه که هنوز مربی نشده‌اند نمایش داده می‌شوند.");
            }
            userSelect.disabled = Boolean(idInput.value) || sourceSelect.value !== "user" || (!users.length && !selectedUserId);
        } catch (error) {
            if (requestId !== eligibleUsersRequest) return;
            setUserPlaceholder("دریافت کاربران ناموفق بود");
            setEligibleUserHelp(`خطا در دریافت کاربران: ${error.message}`);
            userSelect.disabled = true;
        }
    }

    function updateSourceFields() {
        const registered = sourceSelect?.value === "user";
        const editing = Boolean(idInput.value);
        userWrapper?.classList.toggle("d-none", !registered);
        nameWrapper?.classList.toggle("d-none", registered);
        mobileWrapper?.classList.toggle("d-none", registered);
        if (sourceSelect) sourceSelect.disabled = editing;
        if (userSelect) {
            userSelect.required = registered && !editing;
            userSelect.disabled = editing || !registered || !userSelect.querySelector('option[value]:not([value=""])');
        }
        fullNameInput.required = !registered;
        mobileInput.required = false;
        fullNameInput.disabled = registered || (editing && !canChangeInstructor && !isSuperuser);
        mobileInput.disabled = registered || (editing && !canChangeInstructor && !isSuperuser);
    }

    function resetForm() {
        form.reset();
        idInput.value = "";
        sourceSelect.value = (isSuperuser || canAddMembership) ? "user" : "external";
        const registeredOption = sourceSelect.querySelector('option[value="user"]');
        if (registeredOption) registeredOption.disabled = !(isSuperuser || canAddMembership);
        sourceWrapper?.classList.remove("d-none");
        fullNameInput.disabled = false;
        mobileInput.disabled = false;
        userSelect.disabled = false;
        userSelect.value = "";
        if (organizationInput) {
            organizationInput.disabled = false;
            organizationInput.required = true;
        }
        if (organizationWrapper) organizationWrapper.classList.remove("d-none");
        restrictionRows = [];
        deletedRestrictionIds = [];
        renderRestrictions();
        hideError(formError);
        ++eligibleUsersRequest;
        setUserPlaceholder("در حال آماده‌سازی...");
        setEligibleUserHelp("");
        updateSourceFields();
    }

    createButton?.addEventListener("click", () => {
        resetForm();
        modalTitle.textContent = "افزودن مربی";

        if (organizationInput) {
            if (organizationFilter?.value) {
                organizationInput.value = organizationFilter.value;
            } else if (organizationInput.options.length === 2) {
                // One real option plus the placeholder.
                organizationInput.value = organizationInput.options[1].value;
            }
        }

        loadEligibleUsers().catch(error => showError(formError, error.message));
        modal.show();
    });

    sourceSelect?.addEventListener("change", () => {
        updateSourceFields();
        if (sourceSelect.value === "user" && !idInput.value) {
            loadEligibleUsers();
        }
    });
    organizationInput?.addEventListener("change", async () => {
        if (!idInput.value) {
            try { await loadEligibleUsers(); }
            catch (error) { showError(formError, error.message); }
        }
    });

    addUnavailabilityButton?.addEventListener("click", () => {
        restrictionRows.push(emptyRestriction());
        renderRestrictions();
    });

    unavailabilityList?.addEventListener("input", event => {
        const field = event.target.closest("[data-restriction-field]");
        if (!field) return;

        const rowElement = field.closest(".instructor-unavailability-row");
        const index = Number(rowElement?.dataset.index);
        const row = restrictionRows[index];
        if (!row) return;

        const key = field.dataset.restrictionField;
        row[key] = key === "weekday"
            ? (field.value === "" ? null : Number(field.value))
            : field.value;
    });

    unavailabilityList?.addEventListener("change", event => {
        const field = event.target.closest("[data-restriction-field]");
        if (!field) return;

        const rowElement = field.closest(".instructor-unavailability-row");
        const index = Number(rowElement?.dataset.index);
        const row = restrictionRows[index];
        if (!row) return;

        const key = field.dataset.restrictionField;
        row[key] = key === "weekday"
            ? (field.value === "" ? null : Number(field.value))
            : field.value;

        if (key === "repeat_mode") {
            if (row.repeat_mode === "once") row.weekday = null;
            renderRestrictions();
        }
    });

    unavailabilityList?.addEventListener("click", event => {
        const removeButton = event.target.closest(".remove-instructor-unavailability");
        if (!removeButton) return;

        const rowElement = removeButton.closest(".instructor-unavailability-row");
        const index = Number(rowElement?.dataset.index);
        const [removed] = restrictionRows.splice(index, 1);
        if (removed?.id) deletedRestrictionIds.push(removed.id);
        renderRestrictions();
    });

    organizationInput?.addEventListener("change", async () => {
        if (!isSuperuser || !idInput.value || !canViewUnavailability) return;
        try {
            await loadRestrictions(idInput.value);
        } catch (error) {
            showError(formError, error.message);
        }
    });

    tableBody.addEventListener("click", async event => {
        const editButton = event.target.closest(".edit-instructor");
        const membershipButton = event.target.closest(".toggle-membership");
        const instructorButton = event.target.closest(".toggle-instructor");

        if (editButton) {
            try {
                hideError(pageError);
                const query = organizationFilter?.value
                    ? `?organization=${encodeURIComponent(organizationFilter.value)}`
                    : "";
                const instructor = await apiRequest(
                    `${apiUrl}${editButton.dataset.id}/${query}`
                );

                resetForm();
                idInput.value = instructor.id;
                fullNameInput.value = instructor.full_name;
                mobileInput.value = instructor.mobile || "";
                sourceSelect.value = instructor.source_type === "user" ? "user" : "external";
                sourceWrapper?.classList.toggle("d-none", instructor.source_type === "legacy");

                if (!isSuperuser && !canChangeInstructor) {
                    fullNameInput.disabled = true;
                    mobileInput.disabled = true;
                }

                if (isSuperuser && organizationInput) {
                    organizationWrapper?.classList.remove("d-none");
                    organizationInput.value = organizationFilter?.value || String(instructor.owner_organization_id || "");
                    organizationInput.required = false;
                } else if (organizationWrapper) {
                    organizationWrapper.classList.add("d-none");
                }

                modalTitle.textContent = canChangeInstructor || isSuperuser
                    ? "ویرایش مربی"
                    : "محدودیت‌های مربی";
                updateSourceFields();
                if (instructor.source_type === "user") {
                    if (isSuperuser && !organizationInput?.value) {
                        const selectedOption = document.createElement("option");
                        selectedOption.value = instructor.user_id;
                        selectedOption.textContent = instructor.full_name;
                        userSelect.appendChild(selectedOption);
                        userSelect.value = String(instructor.user_id);
                    } else {
                        await loadEligibleUsers(instructor.user_id);
                    }
                }

                await loadRestrictions(instructor.id);
                modal.show();
            } catch (error) {
                showError(pageError, error.message);
            }
            return;
        }

        if (membershipButton) {
            const id = membershipButton.dataset.id;
            const active = membershipButton.dataset.active === "true";
            const action = active ? "deactivate-membership" : "activate-membership";
            const payload = {};

            if (isSuperuser) {
                if (!organizationFilter?.value) {
                    showError(pageError, "ابتدا یک مجموعه را انتخاب کنید.");
                    return;
                }
                payload.organization_id = organizationFilter.value;
            }

            try {
                await apiRequest(`${apiUrl}${id}/${action}/`, {
                    method: "POST",
                    headers: { "X-CSRFToken": csrfToken() },
                    body: JSON.stringify(payload),
                });
                await loadInstructors();
            } catch (error) {
                showError(pageError, error.message);
            }
            return;
        }

        if (instructorButton) {
            const id = instructorButton.dataset.id;
            const active = instructorButton.dataset.active === "true";
            const action = active ? "deactivate" : "activate";

            try {
                await apiRequest(`${apiUrl}${id}/${action}/`, {
                    method: "POST",
                    headers: { "X-CSRFToken": csrfToken() },
                });
                await loadInstructors();
            } catch (error) {
                showError(pageError, error.message);
            }
        }
    });

    form.addEventListener("submit", async event => {
        event.preventDefault();
        hideError(formError);

        const existingId = idInput.value;
        const organizationId = isSuperuser ? organizationInput?.value : null;

        if (
            isSuperuser
            && !organizationId
            && (
                !existingId
                || restrictionRows.length > 0
                || deletedRestrictionIds.length > 0
            )
        ) {
            showError(formError, "برای ثبت یا تغییر محدودیت‌ها ابتدا مجموعه را انتخاب کنید.");
            return;
        }

        try {
            validateRestrictions();

            let instructorId = existingId;

            if (!existingId) {
                if (sourceSelect.value === "user" && !userSelect.value) {
                    showError(formError, "ابتدا یک کاربر فعال از همین مجموعه انتخاب کنید؛ در صورت خالی‌بودن فهرست، از بخش کاربران حساب ایجاد کنید.");
                    return;
                }
                const payload = sourceSelect.value === "user"
                    ? { source_type: "user", user_id: Number(userSelect.value) }
                    : {
                        source_type: "external",
                        full_name: fullNameInput.value.trim(),
                        mobile: mobileInput.value.trim(),
                    };
                if (organizationInput) payload.organization_id = organizationInput.value;

                const instructor = await apiRequest(apiUrl, {
                    method: "POST",
                    headers: { "X-CSRFToken": csrfToken() },
                    body: JSON.stringify(payload),
                });
                instructorId = instructor.id;
                idInput.value = instructor.id;
            } else if ((isSuperuser || canChangeInstructor) && sourceSelect.value !== "user") {
                await apiRequest(`${apiUrl}${existingId}/`, {
                    method: "PATCH",
                    headers: { "X-CSRFToken": csrfToken() },
                    body: JSON.stringify({
                        full_name: fullNameInput.value.trim(),
                        mobile: mobileInput.value.trim() || null,
                    }),
                });
            }

            await saveRestrictions(instructorId, organizationId);
            modal.hide();
            await loadInstructors();
        } catch (error) {
            showError(formError, error.message);
        }
    });

    let searchTimeout;
    searchInput.addEventListener("input", () => {
        clearTimeout(searchTimeout);
        searchTimeout = setTimeout(loadInstructors, 300);
    });
    statusFilter.addEventListener("change", loadInstructors);
    organizationFilter?.addEventListener("change", loadInstructors);

    async function init() {
        try {
            await loadOrganizations();
            await loadInstructors();
            renderRestrictions();
        } catch (error) {
            showError(pageError, error.message);
        }
    }

    init();
});
