document.addEventListener(
    "DOMContentLoaded",
    () => {
        const page =
            document.getElementById(
                "programs-page"
            );

        if (!page) {
            return;
        }


        const apiUrl =
            page.dataset.apiUrl;

        const servicesUrl =
            page.dataset.servicesUrl;

        const roomsUrl =
            page.dataset.roomsUrl;

        const instructorsUrl =
            page.dataset.instructorsUrl;

        const assignmentTemplate =
            page.dataset.programInstructorsTemplate;

        const organizationsUrl =
            page.dataset.organizationsUrl;


        const isSuperuser =
            page.dataset.isSuperuser === "1";

        const canChange =
            page.dataset.canChange === "1";

        const canViewInstructors =
            page.dataset.canViewInstructors
            === "1";

        const canAddInstructor =
            page.dataset.canAddInstructor
            === "1";

        const canChangeInstructor =
            page.dataset.canChangeInstructor
            === "1";

        const canDeleteInstructor =
            page.dataset.canDeleteInstructor
            === "1";


        let services = [];
        let rooms = [];
        let availableInstructors = [];
        let programAssignments = [];
        let originalAssignments = [];
        let programStatus = "draft";
        let temporaryAssignmentId = 0;

        const WEEKDAYS = [
            [5, "شنبه"],
            [6, "یکشنبه"],
            [0, "دوشنبه"],
            [1, "سه‌شنبه"],
            [2, "چهارشنبه"],
            [3, "پنجشنبه"],
            [4, "جمعه"],
        ];


        const tableBody =
            document.getElementById(
                "programs-table-body"
            );

        const searchInput =
            document.getElementById(
                "program-search"
            );

        const scheduleTypeFilter =
            document.getElementById(
                "program-schedule-type-filter"
            );

        const statusFilter =
            document.getElementById(
                "program-status-filter"
            );

        const pageError =
            document.getElementById(
                "programs-error"
            );

        const createButton =
            document.getElementById(
                "create-program-button"
            );

        const form =
            document.getElementById(
                "program-form"
            );

        const modalElement =
            document.getElementById(
                "program-modal"
            );

        const modal =
            modalElement
                ? new bootstrap.Modal(
                    modalElement
                )
                : null;

        const modalTitle =
            document.getElementById(
                "program-modal-title"
            );

        const idInput =
            document.getElementById(
                "program-id"
            );

        const organizationInput =
            document.getElementById(
                "program-organization"
            );

        const titleInput =
            document.getElementById(
                "program-title"
            );

        const serviceInput =
            document.getElementById(
                "program-service"
            );

        const roomInput =
            document.getElementById(
                "program-room"
            );

        const activeEditNotice =
            document.getElementById(
                "program-active-edit-notice"
            );

        const scheduleTypeInput =
            document.getElementById(
                "program-schedule-type"
            );

        const repeatModeInput =
            document.getElementById(
                "program-repeat-mode"
            );

        const repeatModeWrapper =
            document.getElementById(
                "program-repeat-mode-wrapper"
            );

        const sessionCountInput =
            document.getElementById(
                "program-session-count"
            );

        const sessionCountWrapper =
            document.getElementById(
                "program-session-count-wrapper"
            );

        const startDateInput =
            document.getElementById(
                "program-start-date"
            );

        const capacityInput =
            document.getElementById(
                "program-capacity"
            );

        const tuitionInput =
            document.getElementById(
                "program-tuition"
            );

        const ageMinValueInput =
            document.getElementById(
                "program-age-min-value"
            );

        const ageMinUnitInput =
            document.getElementById(
                "program-age-min-unit"
            );

        const ageMaxValueInput =
            document.getElementById(
                "program-age-max-value"
            );

        const ageMaxUnitInput =
            document.getElementById(
                "program-age-max-unit"
            );

        const notifyScheduleChangesInput =
            document.getElementById(
                "program-notify-schedule-changes"
            );

        const reminderEnabledInput =
            document.getElementById(
                "program-reminder-enabled"
            );

        const reminderMinutesInput =
            document.getElementById(
                "program-reminder-minutes"
            );

        const reminderNoteInput =
            document.getElementById(
                "program-reminder-note"
            );

        const schedulesContainer =
            document.getElementById(
                "program-schedules"
            );

        const addScheduleButton =
            document.getElementById(
                "add-program-schedule"
            );

        const formError =
            document.getElementById(
                "program-form-error"
            );

        const instructorEditorBody =
            document.getElementById(
                "program-instructor-editor-body"
            );

        const instructorEditorError =
            document.getElementById(
                "program-instructor-editor-error"
            );

        const instructorEditorStatus =
            document.getElementById(
                "program-instructor-editor-status"
            );

        const instructorAddRow =
            document.getElementById(
                "program-instructor-add-row"
            );

        const assignmentInstructorInput =
            document.getElementById(
                "program-assignment-instructor"
            );

        const assignmentRoleInput =
            document.getElementById(
                "program-assignment-role"
            );

        const assignmentNotesInput =
            document.getElementById(
                "program-assignment-notes"
            );

        const addInstructorButton =
            document.getElementById(
                "add-program-instructor-button"
            );


        function getCsrfToken() {
            return document.querySelector(
                "[name=csrfmiddlewaretoken]"
            )?.value;
        }


        function showError(
            element,
            message
        ) {
            if (!element) {
                return;
            }

            element.textContent =
                message;

            element.classList.remove(
                "d-none"
            );
        }


        function hideError(element) {
            if (!element) {
                return;
            }

            element.textContent = "";

            element.classList.add(
                "d-none"
            );
        }


        function escapeHtml(value) {
            const div =
                document.createElement(
                    "div"
                );

            div.textContent =
                value ?? "";

            return div.innerHTML;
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


        function escapeAttribute(value) {
            return escapeHtml(value)
                .replaceAll('"', "&quot;")
                .replaceAll("'", "&#39;");
        }


        function formatErrors(data) {
            if (!data) {
                return "";
            }

            if (typeof data === "string") {
                return data;
            }

            if (data.detail) {
                return data.detail;
            }

            return Object.values(data)
                .flat(Infinity)
                .join(" ");
        }


        function extractResults(data) {
            if (Array.isArray(data)) {
                return data;
            }

            return data.results || [];
        }


        async function apiRequest(
            url,
            options = {}
        ) {
            const response =
                await fetch(
                    url,
                    {
                        credentials:
                            "same-origin",

                        ...options,

                        headers: {
                            "Content-Type":
                                "application/json",

                            ...options.headers,
                        },
                    }
                );


            if (
                response.status === 204
            ) {
                return null;
            }


            let data = {};

            try {
                data =
                    await response.json();
            } catch {
            }


            if (!response.ok) {
                throw new Error(
                    formatErrors(data)
                    || "خطایی رخ داد."
                );
            }


            return data;
        }


        function assignmentUrl(programId) {
            return assignmentTemplate?.replace(
                "/0/",
                `/${programId}/`
            );
        }


        function cloneAssignments(items) {
            return items.map(item => ({
                ...item,
            }));
        }


        function roleLabel(role) {
            return {
                primary: "مربی اصلی",
                assistant: "دستیار",
                substitute: "جایگزین",
                guest: "مهمان",
            }[role] || role;
        }


        function currentOrganizationId() {
            if (isSuperuser) {
                return organizationInput?.value || "";
            }

            return "";
        }


        function setInstructorEditorMessage(message = "") {
            if (!instructorEditorStatus) {
                return;
            }

            instructorEditorStatus.textContent = message;
            instructorEditorStatus.classList.toggle(
                "d-none",
                !message
            );
        }


        function renderAvailableInstructors() {
            if (!assignmentInstructorInput) {
                return;
            }

            if (
                isSuperuser
                && !currentOrganizationId()
            ) {
                assignmentInstructorInput.innerHTML = `
                    <option value="">
                        ابتدا مجموعه را انتخاب کنید
                    </option>
                `;
                assignmentInstructorInput.disabled = true;
                return;
            }

            assignmentInstructorInput.disabled = false;
            assignmentInstructorInput.innerHTML = `
                <option value="">
                    انتخاب مربی
                </option>
            `;

            const selectedIds = new Set(
                programAssignments.map(
                    assignment => String(
                        assignment.instructor_id
                    )
                )
            );

            availableInstructors.forEach(instructor => {
                if (selectedIds.has(String(instructor.id))) {
                    return;
                }

                const option = document.createElement("option");
                option.value = instructor.id;
                option.textContent = instructor.full_name;
                assignmentInstructorInput.appendChild(option);
            });
        }


        async function loadAvailableInstructors() {
            if (
                !canViewInstructors
                || !instructorsUrl
                || !assignmentInstructorInput
            ) {
                return;
            }

            if (
                isSuperuser
                && !currentOrganizationId()
            ) {
                availableInstructors = [];
                renderAvailableInstructors();
                return;
            }

            const params = new URLSearchParams({
                is_active: "true",
                membership_active: "true",
                page_size: "100",
            });

            if (isSuperuser) {
                params.set(
                    "organization",
                    currentOrganizationId()
                );
            }

            const data = await apiRequest(
                `${instructorsUrl}?${params.toString()}`
            );

            availableInstructors = extractResults(data);
            renderAvailableInstructors();
        }


        function renderInstructorAssignments() {
            if (!instructorEditorBody) {
                return;
            }

            hideError(instructorEditorError);
            instructorEditorBody.innerHTML = "";

            const editable = programStatus === "draft";

            if (instructorAddRow) {
                instructorAddRow.classList.toggle(
                    "d-none",
                    !editable || !canAddInstructor
                );
            }

            setInstructorEditorMessage(
                editable
                    ? ""
                    : "مربیان برنامهٔ فعال از این بخش فقط نمایش داده می‌شوند؛ تغییر مربی جلسات فعال از مدیریت همان جلسات انجام می‌شود."
            );

            if (!programAssignments.length) {
                instructorEditorBody.innerHTML = `
                    <tr>
                        <td colspan="4" class="text-center text-secondary py-3">
                            هنوز مربی‌ای به این برنامه تخصیص داده نشده است.
                        </td>
                    </tr>
                `;
                renderAvailableInstructors();
                return;
            }

            programAssignments.forEach(assignment => {
                const row = document.createElement("tr");
                row.dataset.key = assignment.key;

                const canEditSaved = (
                    editable
                    && (
                        assignment.id
                            ? canChangeInstructor
                            : canAddInstructor
                    )
                );

                const canRemove = (
                    editable
                    && (
                        assignment.id
                            ? canDeleteInstructor
                            : canAddInstructor
                    )
                );

                const roleField = canEditSaved
                    ? `
                        <select class="form-select form-select-sm program-assignment-role" data-key="${assignment.key}">
                            ${["primary", "assistant", "substitute", "guest"].map(role => `
                                <option value="${role}" ${assignment.role === role ? "selected" : ""}>
                                    ${roleLabel(role)}
                                </option>
                            `).join("")}
                        </select>
                    `
                    : escapeHtml(roleLabel(assignment.role));

                const notesField = canEditSaved
                    ? `
                        <input
                            type="text"
                            class="form-control form-control-sm program-assignment-notes"
                            data-key="${assignment.key}"
                            value="${escapeHtml(assignment.notes || "")}"
                        >
                    `
                    : escapeHtml(assignment.notes || "—");

                row.innerHTML = `
                    <td>${escapeHtml(assignment.instructor_name)}</td>
                    <td>${roleField}</td>
                    <td>${notesField}</td>
                    <td class="text-end">
                        ${canRemove ? `
                            <button
                                type="button"
                                class="btn btn-sm btn-outline-danger remove-program-instructor"
                                data-key="${assignment.key}"
                            >
                                حذف
                            </button>
                        ` : ""}
                    </td>
                `;

                instructorEditorBody.appendChild(row);
            });

            renderAvailableInstructors();
        }


        async function loadProgramAssignments(programId) {
            if (
                !canViewInstructors
                || !assignmentTemplate
                || !programId
            ) {
                programAssignments = [];
                originalAssignments = [];
                renderInstructorAssignments();
                return;
            }

            const data = await apiRequest(
                assignmentUrl(programId)
            );

            const assignments = extractResults(data).map(item => ({
                key: `saved-${item.id}`,
                id: item.id,
                instructor_id: item.instructor.id,
                instructor_name: item.instructor.full_name,
                role: item.role,
                notes: item.notes || "",
            }));

            programAssignments = cloneAssignments(assignments);
            originalAssignments = cloneAssignments(assignments);
            renderInstructorAssignments();
        }


        function validateInstructorAssignments() {
            const ids = programAssignments.map(
                assignment => String(assignment.instructor_id)
            );

            if (ids.length !== new Set(ids).size) {
                throw new Error(
                    "هر مربی فقط یک‌بار می‌تواند به برنامه اضافه شود."
                );
            }

            const primaryCount = programAssignments.filter(
                assignment => assignment.role === "primary"
            ).length;

            if (primaryCount > 1) {
                throw new Error(
                    "برنامه نمی‌تواند بیش از یک مربی اصلی داشته باشد."
                );
            }
        }


        async function patchAssignment(programId, assignment) {
            await apiRequest(
                `${assignmentUrl(programId)}${assignment.id}/`,
                {
                    method: "PATCH",
                    headers: {
                        "X-CSRFToken": getCsrfToken(),
                    },
                    body: JSON.stringify({
                        role: assignment.role,
                        notes: assignment.notes || "",
                    }),
                }
            );
        }


        async function createAssignment(programId, assignment) {
            await apiRequest(
                assignmentUrl(programId),
                {
                    method: "POST",
                    headers: {
                        "X-CSRFToken": getCsrfToken(),
                    },
                    body: JSON.stringify({
                        instructor_id: Number(assignment.instructor_id),
                        role: assignment.role,
                        notes: assignment.notes || "",
                    }),
                }
            );
        }


        async function syncProgramAssignments(programId) {
            if (
                !canViewInstructors
                || programStatus !== "draft"
            ) {
                return;
            }

            validateInstructorAssignments();

            const currentSaved = new Map(
                programAssignments
                    .filter(item => item.id)
                    .map(item => [Number(item.id), item])
            );

            const originalSaved = new Map(
                originalAssignments
                    .filter(item => item.id)
                    .map(item => [Number(item.id), item])
            );

            const removed = [...originalSaved.values()].filter(
                item => !currentSaved.has(Number(item.id))
            );

            if (removed.length && !canDeleteInstructor) {
                throw new Error(
                    "اجازه حذف مربی از برنامه را ندارید."
                );
            }

            for (const assignment of removed) {
                await apiRequest(
                    `${assignmentUrl(programId)}${assignment.id}/`,
                    {
                        method: "DELETE",
                        headers: {
                            "X-CSRFToken": getCsrfToken(),
                        },
                    }
                );
            }

            const changed = [...currentSaved.values()].filter(item => {
                const original = originalSaved.get(Number(item.id));
                return original && (
                    original.role !== item.role
                    || (original.notes || "") !== (item.notes || "")
                );
            });

            if (changed.length && !canChangeInstructor) {
                throw new Error(
                    "اجازه ویرایش تخصیص مربی را ندارید."
                );
            }

            const demotions = changed.filter(item => {
                const original = originalSaved.get(Number(item.id));
                return (
                    original.role === "primary"
                    && item.role !== "primary"
                );
            });

            const promotions = changed.filter(item => {
                const original = originalSaved.get(Number(item.id));
                return (
                    original.role !== "primary"
                    && item.role === "primary"
                );
            });

            const neutralChanges = changed.filter(
                item => !demotions.includes(item) && !promotions.includes(item)
            );

            for (const assignment of [
                ...demotions,
                ...neutralChanges,
                ...promotions,
            ]) {
                await patchAssignment(programId, assignment);
            }

            const newAssignments = programAssignments.filter(
                item => !item.id
            );

            if (newAssignments.length && !canAddInstructor) {
                throw new Error(
                    "اجازه افزودن مربی به برنامه را ندارید."
                );
            }

            const orderedNew = [
                ...newAssignments.filter(item => item.role !== "primary"),
                ...newAssignments.filter(item => item.role === "primary"),
            ];

            for (const assignment of orderedNew) {
                await createAssignment(programId, assignment);
            }
        }


        async function loadOrganizations() {
            if (
                !organizationsUrl
                || !organizationInput
            ) {
                return;
            }


            const data =
                await apiRequest(
                    `${organizationsUrl}?page_size=100`
                );


            const organizations =
                extractResults(data);


            organizationInput.innerHTML = `
                <option value="">
                    انتخاب کنید
                </option>
            `;


            organizations.forEach(
                organization => {
                    const option =
                        document.createElement(
                            "option"
                        );

                    option.value =
                        organization.id;

                    option.textContent =
                        organization.name;

                    organizationInput
                        .appendChild(
                            option
                        );
                }
            );
        }


        async function loadResources() {
            const [
                servicesData,
                roomsData,
            ] = await Promise.all([
                apiRequest(
                    `${servicesUrl}?page_size=100&is_active=true`
                ),

                apiRequest(
                    `${roomsUrl}?page_size=100&is_active=true`
                ),
            ]);


            services =
                extractResults(
                    servicesData
                );

            rooms =
                extractResults(
                    roomsData
                );


            updateResourceOptions();
        }


        function getOrganizationId(
            item
        ) {
            return (
                item.organization?.id
                ?? item.organization_id
                ?? null
            );
        }


        function updateResourceOptions() {
            const organizationId =
                organizationInput?.value
                || null;


            let availableServices =
                services;

            let availableRooms =
                rooms;


            if (
                isSuperuser
                && organizationId
            ) {
                availableServices =
                    services.filter(
                        service =>
                            String(
                                getOrganizationId(
                                    service
                                )
                            )
                            === String(
                                organizationId
                            )
                    );


                availableRooms =
                    rooms.filter(
                        room =>
                            String(
                                getOrganizationId(
                                    room
                                )
                            )
                            === String(
                                organizationId
                            )
                    );
            }


            serviceInput.innerHTML = `
                <option value="">
                    انتخاب کنید
                </option>
            `;


            roomInput.innerHTML = `
                <option value="">
                    انتخاب کنید
                </option>
            `;


            availableServices.forEach(
                service => {
                    const option =
                        document.createElement(
                            "option"
                        );

                    option.value =
                        service.id;

                    option.textContent =
                        service.title;

                    serviceInput.appendChild(
                        option
                    );
                }
            );


            availableRooms.forEach(
                room => {
                    const option =
                        document.createElement(
                            "option"
                        );

                    option.value =
                        room.id;

                    option.textContent =
                        room.title;

                    roomInput.appendChild(
                        option
                    );
                }
            );
        }


        async function loadPrograms() {
            hideError(
                pageError
            );


            const params =
                new URLSearchParams();


            if (
                searchInput.value.trim()
            ) {
                params.set(
                    "search",
                    searchInput.value.trim()
                );
            }


            if (scheduleTypeFilter.value) {
                params.set(
                    "schedule_type",
                    scheduleTypeFilter.value
                );
            }


            if (statusFilter.value) {
                params.set(
                    "status",
                    statusFilter.value
                );
            }


            params.set(
                "page_size",
                "100"
            );


            try {
                const data =
                    await apiRequest(
                        `${apiUrl}?${params.toString()}`
                    );


                renderPrograms(
                    extractResults(
                        data
                    )
                );

            } catch (error) {
                showError(
                    pageError,
                    error.message
                );
            }
        }


        function renderPrograms(
            programs
        ) {
            tableBody.innerHTML = "";


            if (!programs.length) {
                const columns =
                    isSuperuser
                        ? 8
                        : 7;


                tableBody.innerHTML = `
                    <tr>
                        <td
                            colspan="${columns}"
                            class="text-center text-secondary py-4"
                        >
                            برنامه‌ای پیدا نشد.
                        </td>
                    </tr>
                `;

                return;
            }


            programs.forEach(
                program => {
                    const row =
                        document.createElement(
                            "tr"
                        );


                    let organizationColumn =
                        "";


                    if (isSuperuser) {
                        organizationColumn = `
                            <td>
                                ${escapeHtml(
                                    program.organization?.name
                                    || "—"
                                )}
                            </td>
                        `;
                    }


                    let actions = "";


                    if (
                        program.status
                        === "draft"
                    ) {
                        if (canChange) {
                            actions += `
                                <button
                                    type="button"
                                    class="btn btn-sm btn-outline-primary edit-program"
                                    data-id="${program.id}"
                                >
                                    ویرایش
                                </button>
                            `;
                        }


                        actions += `
                            <button
                                type="button"
                                class="btn btn-sm btn-outline-dark preview-program"
                                data-id="${program.id}"
                            >
                                پیش‌نمایش
                            </button>
                        `;
                    }

                    if (
                        canChange
                        && program.status === "active"
                    ) {
                        actions += `
                            <button
                                type="button"
                                class="btn btn-sm btn-outline-primary edit-program"
                                data-id="${program.id}"
                            >
                                ویرایش یکپارچه
                            </button>
                        `;
                    }

                    if (
                        canChange
                        && program.status === "active"
                        && program.repeat_mode === "open"
                    ) {
                        actions += `
                            <button
                                type="button"
                                class="btn btn-sm btn-outline-success extend-program"
                                data-id="${program.id}"
                                data-title="${escapeHtml(program.title)}"
                                data-session-count="${program.session_count || 0}"
                            >
                                تمدید
                            </button>
                        `;
                    }


                    row.innerHTML = `
                        ${organizationColumn}

                        <td>
                            ${escapeHtml(
                                program.title
                            )}

                            ${
                                (program.schedules || []).length
                                    ? `
                                        <div class="small text-secondary">
                                            ${(program.schedules || []).length.toLocaleString("fa-IR")} سانس
                                        </div>
                                    `
                                    : ""
                            }
                        </td>

                        <td>
                            ${escapeHtml(
                                program.service?.title
                                || "—"
                            )}
                        </td>

                        <td>
                            ${escapeHtml(
                                program.room?.title
                                || "—"
                            )}
                        </td>

                        <td>
                            <div>
                                ${escapeHtml(
                                    program.schedule_type_display
                                    || "—"
                                )}
                            </div>

                            ${
                                program.schedule_type === "recurring"
                                    ? `
                                        <div class="small text-secondary">
                                            ${escapeHtml(
                                                program.repeat_mode_display
                                                || "الگوی قدیمی"
                                            )}
                                        </div>
                                    `
                                    : ""
                            }
                        </td>

                        <td>
                            ${escapeHtml(
                                PileJalali.formatDate(program.start_date)
                            )}
                        </td>

                        <td>
                            <span class="badge text-bg-secondary">
                                ${escapeHtml(
                                    program.status_display
                                )}
                            </span>
                        </td>

                        <td class="text-end">

                            <div class="d-flex gap-2 justify-content-end flex-wrap">
                                ${actions}
                            </div>

                        </td>
                    `;


                    tableBody.appendChild(
                        row
                    );
                }
            );
        }


        function resetForm() {
            form?.reset();

            idInput.value = "";
            programStatus = "draft";
            programAssignments = [];
            originalAssignments = [];
            temporaryAssignmentId = 0;
            availableInstructors = [];
            renderInstructorAssignments();
            setInstructorEditorMessage("");
            hideError(instructorEditorError);

            if (serviceInput) {
                serviceInput.disabled = false;
            }

            if (scheduleTypeInput) {
                scheduleTypeInput.disabled = false;
                scheduleTypeInput.value = "recurring";
            }

            if (activeEditNotice) {
                activeEditNotice.classList.add("d-none");
            }

            if (schedulesContainer) {
                schedulesContainer.innerHTML = "";
            }


            if (
                organizationInput
            ) {
                organizationInput.disabled =
                    false;
            }


            repeatModeInput.value =
                "count";

            capacityInput.value = "";
            tuitionInput.value = "0";
            ageMinValueInput.value = "0";
            ageMinUnitInput.value = "year";
            ageMaxValueInput.value = "";
            ageMaxUnitInput.value = "year";


            hideError(
                formError
            );


            updateResourceOptions();
            updateScheduleTypeFields();
        }


        function updateScheduleTypeFields() {
            const isOneTime =
                scheduleTypeInput.value === "one_time";

            repeatModeWrapper.classList.toggle(
                "d-none",
                isOneTime
            );

            repeatModeInput.required =
                !isOneTime;

            updateScheduleRowWeekdayVisibility();

            if (isOneTime) {
                repeatModeInput.value = "";
                sessionCountWrapper.classList.add(
                    "d-none"
                );
                sessionCountInput.required = false;
                sessionCountInput.value = "";
                return;
            }

            if (!repeatModeInput.value) {
                repeatModeInput.value = "count";
            }

            updateRepeatModeFields();
        }


        function updateRepeatModeFields() {
            if (scheduleTypeInput.value === "one_time") {
                return;
            }

            const mode =
                repeatModeInput.value;


            const needsCount =
                mode === "count"
                || mode === "open";


            sessionCountWrapper
                .classList
                .toggle(
                    "d-none",
                    !needsCount
                );


            sessionCountInput.required =
                needsCount;


            if (!needsCount) {
                sessionCountInput.value =
                    "";
            }
        }


        function scheduleWeekdayHtml(selected = []) {
            const selectedSet = new Set((selected || []).map(Number));
            return WEEKDAYS.map(([value, label]) => `
                <label class="d-flex align-items-center gap-1 small">
                    <input
                        type="checkbox"
                        class="form-check-input program-schedule-weekday mt-0"
                        value="${value}"
                        ${selectedSet.has(value) ? "checked" : ""}
                    >
                    ${label}
                </label>
            `).join("");
        }


        function refreshScheduleLabels() {
            schedulesContainer?.querySelectorAll(
                ".program-schedule-row"
            ).forEach((row, index) => {
                const label = row.querySelector(
                    ".program-schedule-row-label"
                );
                if (label) {
                    label.textContent = `سانس ${index + 1}`;
                }
            });
        }


        function updateScheduleRowWeekdayVisibility() {
            const isOneTime = scheduleTypeInput.value === "one_time";
            schedulesContainer?.querySelectorAll(
                ".program-schedule-weekdays"
            ).forEach(wrapper => {
                wrapper.classList.toggle("d-none", isOneTime);
            });
        }


        function addProgramScheduleRow(schedule = {}) {
            if (!schedulesContainer) {
                return;
            }

            const row = document.createElement("div");
            row.className = "card program-schedule-row";
            row.innerHTML = `
                <div class="card-body py-3">
                    <input
                        type="hidden"
                        class="program-schedule-id"
                        value="${schedule.id || ""}"
                    >
                    <div class="d-flex justify-content-between align-items-start gap-2 mb-3">
                        <strong class="program-schedule-row-label">سانس</strong>
                        <button
                            type="button"
                            class="btn btn-sm btn-outline-danger remove-program-schedule"
                        >
                            حذف سانس
                        </button>
                    </div>
                    <div class="row g-3">
                        <div class="col-lg-6 col-md-6">
                            <label class="form-label">ساعت شروع</label>
                            <input
                                type="time"
                                class="form-control program-schedule-time"
                                value="${escapeAttribute((schedule.start_time || "17:00").slice(0, 5))}"
                                required
                            >
                        </div>
                        <div class="col-lg-6 col-md-6">
                            <label class="form-label">مدت جلسه (دقیقه)</label>
                            <input
                                type="number"
                                min="1"
                                class="form-control program-schedule-duration"
                                value="${Number(schedule.duration_minutes || 60)}"
                                required
                            >
                        </div>
                        <div class="col-12 program-schedule-weekdays">
                            <label class="form-label d-block">روزهای هفته</label>
                            <div class="d-flex flex-wrap gap-3">
                                ${scheduleWeekdayHtml(schedule.weekdays || [])}
                            </div>
                        </div>
                    </div>
                </div>
            `;

            row.querySelector(
                ".remove-program-schedule"
            )?.addEventListener("click", () => {
                row.remove();
                refreshScheduleLabels();
            });

            schedulesContainer.appendChild(row);
            refreshScheduleLabels();
            updateScheduleRowWeekdayVisibility();
        }


        function collectProgramSchedules() {
            const rows = Array.from(
                schedulesContainer?.querySelectorAll(
                    ".program-schedule-row"
                ) || []
            );

            if (!rows.length) {
                throw new Error(
                    "حداقل یک سانس برای برنامه تعریف کنید."
                );
            }

            const isOneTime = scheduleTypeInput.value === "one_time";
            const schedules = rows.map((row, index) => {
                const weekdays = isOneTime
                    ? []
                    : Array.from(
                        row.querySelectorAll(
                            ".program-schedule-weekday:checked"
                        )
                    ).map(input => Number(input.value));

                if (!isOneTime && !weekdays.length) {
                    throw new Error(
                        `برای سانس ${index + 1} حداقل یک روز هفته انتخاب کنید.`
                    );
                }

                const startTime = row.querySelector(
                    ".program-schedule-time"
                ).value;
                const duration = Number(
                    row.querySelector(
                        ".program-schedule-duration"
                    ).value
                );

                if (!startTime || !duration || duration < 1) {
                    throw new Error(
                        `زمان و مدت سانس ${index + 1} را کامل کنید.`
                    );
                }

                const result = {
                    weekdays,
                    start_time: startTime,
                    duration_minutes: duration,
                };

                const id = row.querySelector(
                    ".program-schedule-id"
                ).value;
                if (id) {
                    result.id = Number(id);
                }
                return result;
            });

            const timeToMinutes = value => {
                const [hour, minute] = String(value).split(":").map(Number);
                return hour * 60 + minute;
            };

            for (let left = 0; left < schedules.length; left += 1) {
                const leftStart = timeToMinutes(schedules[left].start_time);
                const leftEnd = leftStart + schedules[left].duration_minutes;
                const leftDays = new Set(schedules[left].weekdays);

                for (let right = left + 1; right < schedules.length; right += 1) {
                    const rightStart = timeToMinutes(schedules[right].start_time);
                    const rightEnd = rightStart + schedules[right].duration_minutes;
                    const rightDays = new Set(schedules[right].weekdays);
                    const sharesDay = isOneTime || Array.from(leftDays).some(
                        day => rightDays.has(day)
                    );
                    const overlaps = leftStart < rightEnd && rightStart < leftEnd;

                    if (sharesDay && overlaps) {
                        throw new Error(
                            `سانس‌های ${left + 1} و ${right + 1} در زمان برگزاری با هم تداخل دارند.`
                        );
                    }
                }
            }

            return schedules;
        }


        function selectedService() {
            return services.find(
                item => String(item.id) === String(serviceInput.value)
            ) || null;
        }


        function applyServiceDefaults() {
            const service = selectedService();
            if (!service) {
                return;
            }

            const preferredRoomIds = (service.rooms || []).map(
                room => String(room.id)
            );
            if (
                preferredRoomIds.length
                && !preferredRoomIds.includes(String(roomInput.value))
            ) {
                roomInput.value = preferredRoomIds[0];
            }
        }


        createButton?.addEventListener(
            "click",
            async () => {
                resetForm();
                addProgramScheduleRow();

                modalTitle.textContent =
                    "افزودن برنامه";

                try {
                    await loadAvailableInstructors();
                } catch (error) {
                    showError(
                        instructorEditorError,
                        error.message
                    );
                }

                modal.show();
            }
        );


        organizationInput?.addEventListener(
            "change",
            async () => {
                updateResourceOptions();

                if (!idInput.value) {
                    programAssignments = [];
                    originalAssignments = [];
                    renderInstructorAssignments();
                }

                try {
                    await loadAvailableInstructors();
                } catch (error) {
                    showError(
                        instructorEditorError,
                        error.message
                    );
                }
            }
        );


        scheduleTypeInput?.addEventListener(
            "change",
            updateScheduleTypeFields
        );


        repeatModeInput?.addEventListener(
            "change",
            updateRepeatModeFields
        );


        serviceInput?.addEventListener(
            "change",
            applyServiceDefaults
        );


        addScheduleButton?.addEventListener(
            "click",
            () => addProgramScheduleRow()
        );


        addInstructorButton?.addEventListener(
            "click",
            () => {
                hideError(instructorEditorError);

                const instructorId = Number(
                    assignmentInstructorInput?.value
                );

                if (!instructorId) {
                    showError(
                        instructorEditorError,
                        "مربی را انتخاب کنید."
                    );
                    return;
                }

                if (
                    programAssignments.some(
                        assignment => Number(assignment.instructor_id) === instructorId
                    )
                ) {
                    showError(
                        instructorEditorError,
                        "این مربی قبلاً به برنامه اضافه شده است."
                    );
                    return;
                }

                const role = assignmentRoleInput?.value || "assistant";

                if (
                    role === "primary"
                    && programAssignments.some(
                        assignment => assignment.role === "primary"
                    )
                ) {
                    showError(
                        instructorEditorError,
                        "برنامه فقط می‌تواند یک مربی اصلی داشته باشد."
                    );
                    return;
                }

                const instructor = availableInstructors.find(
                    item => Number(item.id) === instructorId
                );

                if (!instructor) {
                    showError(
                        instructorEditorError,
                        "مربی انتخاب‌شده معتبر نیست."
                    );
                    return;
                }

                temporaryAssignmentId += 1;
                programAssignments.push({
                    key: `new-${temporaryAssignmentId}`,
                    id: null,
                    instructor_id: instructor.id,
                    instructor_name: instructor.full_name,
                    role,
                    notes: assignmentNotesInput?.value?.trim() || "",
                });

                if (assignmentInstructorInput) {
                    assignmentInstructorInput.value = "";
                }
                if (assignmentRoleInput) {
                    assignmentRoleInput.value = "assistant";
                }
                if (assignmentNotesInput) {
                    assignmentNotesInput.value = "";
                }

                renderInstructorAssignments();
            }
        );


        instructorEditorBody?.addEventListener(
            "click",
            event => {
                const removeButton = event.target.closest(
                    ".remove-program-instructor"
                );

                if (!removeButton) {
                    return;
                }

                const key = removeButton.dataset.key;
                programAssignments = programAssignments.filter(
                    assignment => assignment.key !== key
                );
                renderInstructorAssignments();
            }
        );


        instructorEditorBody?.addEventListener(
            "change",
            event => {
                const key = event.target.dataset.key;
                if (!key) {
                    return;
                }

                const assignment = programAssignments.find(
                    item => item.key === key
                );

                if (!assignment) {
                    return;
                }

                if (event.target.classList.contains("program-assignment-role")) {
                    const nextRole = event.target.value;
                    if (
                        nextRole === "primary"
                        && programAssignments.some(
                            item => item.key !== key && item.role === "primary"
                        )
                    ) {
                        event.target.value = assignment.role;
                        showError(
                            instructorEditorError,
                            "برنامه فقط می‌تواند یک مربی اصلی داشته باشد."
                        );
                        return;
                    }

                    assignment.role = nextRole;
                    hideError(instructorEditorError);
                    return;
                }

                if (event.target.classList.contains("program-assignment-notes")) {
                    assignment.notes = event.target.value.trim();
                }
            }
        );


        instructorEditorBody?.addEventListener(
            "input",
            event => {
                if (!event.target.classList.contains("program-assignment-notes")) {
                    return;
                }

                const assignment = programAssignments.find(
                    item => item.key === event.target.dataset.key
                );

                if (assignment) {
                    assignment.notes = event.target.value;
                }
            }
        );


        tableBody.addEventListener(
            "click",
            async event => {
                const editButton =
                    event.target.closest(
                        ".edit-program"
                    );


                if (!editButton) {
                    return;
                }


                try {
                    const program =
                        await apiRequest(
                            `${apiUrl}${editButton.dataset.id}/`
                        );


                    resetForm();
                    programStatus = program.status;

                    serviceInput.disabled = program.status === "active";

                    if (activeEditNotice) {
                        activeEditNotice.classList.toggle(
                            "d-none",
                            program.status !== "active"
                        );
                    }

                    idInput.value =
                        program.id;

                    titleInput.value =
                        program.title;


                    if (
                        organizationInput
                    ) {
                        organizationInput.value =
                            program.organization.id;

                        organizationInput.disabled =
                            true;

                        updateResourceOptions();
                    }


                    serviceInput.value =
                        program.service.id;

                    roomInput.value =
                        program.room.id;


                    scheduleTypeInput.value =
                        program.schedule_type
                        || "recurring";

                    scheduleTypeInput.disabled =
                        program.status === "active";


                    repeatModeInput.value =
                        program.schedule_type === "one_time"
                            ? ""
                            : (program.repeat_mode || "month");


                    sessionCountInput.value =
                        program.schedule_type === "one_time"
                            ? ""
                            : (program.session_count || "");


                    startDateInput.value =
                        program.start_date;


                    if (schedulesContainer) {
                        schedulesContainer.innerHTML = "";
                    }

                    (program.schedules || []).forEach(
                        addProgramScheduleRow
                    );

                    if (!(program.schedules || []).length) {
                        addProgramScheduleRow();
                    }


                    capacityInput.value =
                        program.capacity
                        ?? "";
                    tuitionInput.value =
                        program.tuition
                        ?? 0;
                    setAgeInput(
                        program.age_min_months,
                        ageMinValueInput,
                        ageMinUnitInput
                    );
                    setAgeInput(
                        program.age_max_months,
                        ageMaxValueInput,
                        ageMaxUnitInput,
                        true
                    );

                    if (notifyScheduleChangesInput) {
                        notifyScheduleChangesInput.checked =
                            program.notify_schedule_changes === true;
                    }
                    if (reminderEnabledInput) {
                        reminderEnabledInput.checked =
                            program.reminder_enabled === true;
                    }
                    if (reminderMinutesInput) {
                        reminderMinutesInput.value =
                            program.reminder_minutes_before || 240;
                    }
                    if (reminderNoteInput) {
                        reminderNoteInput.value =
                            program.reminder_note || "";
                    }


                    updateScheduleTypeFields();

                    if (canViewInstructors) {
                        try {
                            await Promise.all([
                                loadAvailableInstructors(),
                                loadProgramAssignments(program.id),
                            ]);
                        } catch (error) {
                            showError(
                                instructorEditorError,
                                error.message
                            );
                        }
                    }


                    modalTitle.textContent =
                        program.status === "active"
                            ? "ویرایش یکپارچهٔ برنامه فعال"
                            : "ویرایش برنامه";


                    modal.show();

                } catch (error) {
                    showError(
                        pageError,
                        error.message
                    );
                }
            }
        );


        form?.addEventListener(
            "submit",
            async event => {
                event.preventDefault();


                hideError(
                    formError
                );


                const id =
                    idInput.value;


                const scheduleType =
                    scheduleTypeInput.value;


                const isOneTime =
                    scheduleType === "one_time";


                const mode =
                    isOneTime
                        ? ""
                        : repeatModeInput.value;


                let schedules;
                try {
                    schedules = collectProgramSchedules();
                } catch (error) {
                    showError(formError, error.message);
                    return;
                }


                if (
                    !isOneTime
                    && (
                        mode === "count"
                        || mode === "open"
                    )
                    && (
                        !sessionCountInput.value
                        || Number(
                            sessionCountInput.value
                        ) < 1
                    )
                ) {
                    showError(
                        formError,
                        "تعداد جلسات باید حداقل ۱ باشد."
                    );

                    return;
                }


                const ageMinMonths = ageValueToMonths(
                    ageMinValueInput.value,
                    ageMinUnitInput.value
                );
                const ageMaxMonths = ageMaxValueInput.value === ""
                    ? null
                    : ageValueToMonths(
                        ageMaxValueInput.value,
                        ageMaxUnitInput.value
                    );

                if (ageMaxMonths !== null && ageMaxMonths < ageMinMonths) {
                    showError(
                        formError,
                        "حداکثر سن نمی‌تواند کمتر از حداقل سن باشد."
                    );
                    return;
                }

                if (!capacityInput.value || Number(capacityInput.value) < 1) {
                    showError(formError, "ظرفیت باید حداقل ۱ باشد.");
                    return;
                }

                const payload = {
                    title:
                        titleInput
                            .value
                            .trim(),

                    service_id:
                        Number(
                            serviceInput.value
                        ),

                    room_id:
                        Number(
                            roomInput.value
                        ),

                    schedule_type:
                        scheduleType,

                    repeat_mode:
                        mode,

                    session_count:
                        isOneTime
                            ? null
                            : (
                                mode === "count"
                                || mode === "open"
                            )
                                ? Number(
                                    sessionCountInput.value
                                )
                                : null,

                    start_date:
                        startDateInput.value,

                    schedules:
                        schedules,

                    capacity:
                        Number(capacityInput.value),

                    tuition:
                        Number(tuitionInput.value || 0),

                    age_min_months:
                        ageMinMonths,

                    age_max_months:
                        ageMaxMonths,

                    notify_schedule_changes:
                        notifyScheduleChangesInput?.checked === true,

                    reminder_enabled:
                        reminderEnabledInput?.checked === true,

                    reminder_minutes_before:
                        Number(reminderMinutesInput?.value || 240),

                    reminder_note:
                        reminderNoteInput?.value?.trim() || "",
                };


                if (
                    !id
                    && organizationInput
                ) {
                    payload.organization_id =
                        Number(
                            organizationInput.value
                        );
                }


                let savedProgram = null;

                try {
                    validateInstructorAssignments();

                    savedProgram = await apiRequest(
                        id
                            ? `${apiUrl}${id}/`
                            : apiUrl,
                        {
                            method:
                                id
                                    ? "PATCH"
                                    : "POST",

                            headers: {
                                "X-CSRFToken":
                                    getCsrfToken(),
                            },

                            body:
                                JSON.stringify(
                                    payload
                                ),
                        }
                    );

                    const savedId =
                        savedProgram?.id
                        || id;

                    if (!savedId) {
                        throw new Error(
                            "شناسه برنامه پس از ذخیره دریافت نشد."
                        );
                    }

                    idInput.value = savedId;
                    programStatus =
                        savedProgram?.status
                        || programStatus;

                    await syncProgramAssignments(
                        savedId
                    );

                    modal.hide();

                    await loadPrograms();

                } catch (error) {
                    if (savedProgram?.id) {
                        idInput.value = savedProgram.id;
                        programStatus = savedProgram.status || "draft";
                        modalTitle.textContent = "ویرایش برنامه";

                        try {
                            await loadProgramAssignments(savedProgram.id);
                        } catch {
                        }

                        showError(
                            formError,
                            `برنامه ذخیره شد، اما تخصیص مربی کامل نشد: ${error.message}`
                        );
                        return;
                    }

                    showError(
                        formError,
                        error.message
                    );
                }
            }
        );


        let searchTimeout;


        searchInput.addEventListener(
            "input",
            () => {
                clearTimeout(
                    searchTimeout
                );


                searchTimeout =
                    setTimeout(
                        loadPrograms,
                        300
                    );
            }
        );


        scheduleTypeFilter.addEventListener(
            "change",
            loadPrograms
        );


        statusFilter.addEventListener(
            "change",
            loadPrograms
        );


        async function init() {
            try {
                await loadOrganizations();

                await loadResources();

                await loadPrograms();

            } catch (error) {
                showError(
                    pageError,
                    error.message
                );
            }
        }


        init();
    }
);