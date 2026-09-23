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

        const programTypesUrl =
            page.dataset.programTypesUrl;

        const organizationsUrl =
            page.dataset.organizationsUrl;


        const isSuperuser =
            page.dataset.isSuperuser === "1";

        const canChange =
            page.dataset.canChange === "1";

        const canViewInstructors =
            page.dataset.canViewInstructors
            === "1";


        let services = [];
        let rooms = [];
        let programTypes = [];


        const tableBody =
            document.getElementById(
                "programs-table-body"
            );

        const searchInput =
            document.getElementById(
                "program-search"
            );

        const typeFilter =
            document.getElementById(
                "program-type-filter"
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

        const serviceScheduleInput =
            document.getElementById(
                "program-service-schedule"
            );

        const activeEditNotice =
            document.getElementById(
                "program-active-edit-notice"
            );

        const typeInput =
            document.getElementById(
                "program-type"
            );

        const repeatModeInput =
            document.getElementById(
                "program-repeat-mode"
            );

        const sessionNameInput =
            document.getElementById(
                "program-session-name"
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

        const startTimeInput =
            document.getElementById(
                "program-start-time"
            );

        const durationInput =
            document.getElementById(
                "program-duration"
            );

        const capacityInput =
            document.getElementById(
                "program-capacity"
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

        const weekdaysWrapper =
            document.getElementById(
                "program-weekdays-wrapper"
            );

        const formError =
            document.getElementById(
                "program-form-error"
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
                programTypesData,
            ] = await Promise.all([
                apiRequest(
                    `${servicesUrl}?page_size=100&is_active=true`
                ),

                apiRequest(
                    `${roomsUrl}?page_size=100&is_active=true`
                ),

                apiRequest(
                    `${programTypesUrl}?page_size=100&is_active=true`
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

            programTypes =
                extractResults(
                    programTypesData
                );


            updateResourceOptions();
            updateTypeFilter();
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

            let availableTypes =
                programTypes;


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


                availableTypes =
                    programTypes.filter(
                        type =>
                            String(
                                getOrganizationId(
                                    type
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


            typeInput.innerHTML = `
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


            availableTypes.forEach(
                type => {
                    const option =
                        document.createElement(
                            "option"
                        );

                    option.value =
                        type.id;

                    option.textContent =
                        type.name;

                    typeInput.appendChild(
                        option
                    );
                }
            );
        }


        function updateTypeFilter() {
            typeFilter.innerHTML = `
                <option value="">
                    همه انواع
                </option>
            `;


            programTypes.forEach(
                type => {
                    const option =
                        document.createElement(
                            "option"
                        );

                    option.value =
                        type.id;

                    option.textContent =
                        type.name;

                    typeFilter.appendChild(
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


            if (typeFilter.value) {
                params.set(
                    "type",
                    typeFilter.value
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


                        if (
                            canViewInstructors
                        ) {
                            actions += `
                                <button
                                    type="button"
                                    class="btn btn-sm btn-outline-secondary program-instructors"
                                    data-id="${program.id}"
                                    data-organization="${program.organization.id}"
                                    data-status="${program.status}"
                                >
                                    مربیان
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
                                program.session_name
                                    ? `
                                        <div class="small text-secondary">
                                            ${escapeHtml(
                                                program.session_name
                                            )}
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
                                    program.type?.name
                                    || "—"
                                )}
                            </div>

                            <div class="small text-secondary">
                                ${escapeHtml(
                                    program.repeat_mode_display
                                    || "قدیمی"
                                )}
                            </div>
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
            if (serviceInput) {
                serviceInput.disabled = false;
            }

            if (activeEditNotice) {
                activeEditNotice.classList.add("d-none");
            }

            if (serviceScheduleInput) {
                serviceScheduleInput.innerHTML = `
                    <option value="">ورود دستی</option>
                `;
            }

            document.querySelectorAll(
                ".program-weekday"
            ).forEach(
                checkbox => {
                    checkbox.checked =
                        false;
                }
            );


            if (
                organizationInput
            ) {
                organizationInput.disabled =
                    false;
            }


            repeatModeInput.value =
                "count";


            hideError(
                formError
            );


            updateResourceOptions();
            updateRepeatModeFields();
        }


        function updateRepeatModeFields() {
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


            /*
             * هر سه روش جدید بر اساس
             * روزهای هفته کار می‌کنند.
             */
            weekdaysWrapper.classList.remove(
                "d-none"
            );
        }


        function getSelectedWeekdays() {
            return Array.from(
                document.querySelectorAll(
                    ".program-weekday:checked"
                )
            ).map(
                checkbox =>
                    Number(
                        checkbox.value
                    )
            );
        }


        function weekdayFromDate(
            dateValue
        ) {
            if (!dateValue) {
                return null;
            }


            const date =
                new Date(
                    `${dateValue}T00:00:00`
                );


            if (
                Number.isNaN(
                    date.getTime()
                )
            ) {
                return null;
            }


            /*
             * JavaScript:
             * Sunday = 0
             *
             * Python:
             * Monday = 0
             */
            return (
                date.getDay() + 6
            ) % 7;
        }


        function selectedService() {
            return services.find(
                item => String(item.id) === String(serviceInput.value)
            ) || null;
        }


        function updateServiceScheduleOptions() {
            if (!serviceScheduleInput) {
                return;
            }

            const service = selectedService();
            serviceScheduleInput.innerHTML = `
                <option value="">ورود دستی</option>
            `;

            (service?.schedules || []).forEach((schedule, index) => {
                const option = document.createElement("option");
                option.value = schedule.id || `index-${index}`;
                option.dataset.index = String(index);
                option.textContent = schedule.title || `سانس ${index + 1}`;
                serviceScheduleInput.appendChild(option);
            });
        }


        function applyServiceSchedule(schedule) {
            if (!schedule) {
                return;
            }

            sessionNameInput.value = schedule.title || sessionNameInput.value || "";
            startTimeInput.value = (schedule.start_time || "").slice(0, 5);
            durationInput.value = schedule.duration_minutes || durationInput.value || 60;

            const weekdays = Array.isArray(schedule.weekdays)
                ? schedule.weekdays.map(Number)
                : [];

            document.querySelectorAll(".program-weekday").forEach(checkbox => {
                checkbox.checked = weekdays.includes(Number(checkbox.value));
            });
        }


        function applyServiceDefaults() {
            const service = selectedService();
            updateServiceScheduleOptions();

            if (!service) {
                return;
            }

            if (service.program_type?.id) {
                typeInput.value = String(service.program_type.id);
            }

            if (!capacityInput.value && service.capacity) {
                capacityInput.value = service.capacity;
            }

            const preferredRoomIds = (service.rooms || []).map(room => String(room.id));
            if (preferredRoomIds.length && !preferredRoomIds.includes(String(roomInput.value))) {
                roomInput.value = preferredRoomIds[0];
            }

            const schedules = service.schedules || [];
            if (schedules.length) {
                serviceScheduleInput.selectedIndex = 1;
                applyServiceSchedule(schedules[0]);
            }
        }


        createButton?.addEventListener(
            "click",
            () => {
                resetForm();

                modalTitle.textContent =
                    "افزودن برنامه";

                modal.show();
            }
        );


        organizationInput?.addEventListener(
            "change",
            () => {
                updateResourceOptions();
            }
        );


        repeatModeInput?.addEventListener(
            "change",
            updateRepeatModeFields
        );


        serviceInput?.addEventListener(
            "change",
            applyServiceDefaults
        );


        serviceScheduleInput?.addEventListener(
            "change",
            () => {
                const service = selectedService();
                const selectedOption = serviceScheduleInput.selectedOptions[0];
                const index = Number(selectedOption?.dataset.index);

                if (!selectedOption?.value || Number.isNaN(index)) {
                    return;
                }

                applyServiceSchedule((service?.schedules || [])[index]);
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

                    updateServiceScheduleOptions();

                    roomInput.value =
                        program.room.id;


                    typeInput.value =
                        program.type?.id
                        || "";


                    sessionNameInput.value =
                        program.session_name
                        || "";


                    repeatModeInput.value =
                        program.repeat_mode
                        || (
                            program.program_type
                            === "one_time"
                                ? "count"
                                : "month"
                        );


                    sessionCountInput.value =
                        program.session_count
                        || (
                            program.program_type
                            === "one_time"
                                ? 1
                                : ""
                        );


                    startDateInput.value =
                        program.start_date;


                    startTimeInput.value =
                        program.start_time
                            ?.slice(
                                0,
                                5
                            )
                        || "";


                    durationInput.value =
                        program.duration_minutes;


                    capacityInput.value =
                        program.capacity
                        ?? "";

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


                    let weekdays =
                        Array.isArray(
                            program.weekdays
                        )
                            ? program.weekdays
                            : [];


                    /*
                     * برای برنامه‌های تک‌جلسه‌ای قدیمی
                     * که weekdays نداشتند.
                     */
                    if (
                        !weekdays.length
                        && program.program_type
                        === "one_time"
                    ) {
                        const weekday =
                            weekdayFromDate(
                                program.start_date
                            );


                        if (
                            weekday !== null
                        ) {
                            weekdays = [
                                weekday
                            ];
                        }
                    }


                    document.querySelectorAll(
                        ".program-weekday"
                    ).forEach(
                        checkbox => {
                            checkbox.checked =
                                weekdays.includes(
                                    Number(
                                        checkbox.value
                                    )
                                );
                        }
                    );


                    updateRepeatModeFields();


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


                const mode =
                    repeatModeInput.value;


                const weekdays =
                    getSelectedWeekdays();


                if (!weekdays.length) {
                    showError(
                        formError,
                        "حداقل یک روز هفته را انتخاب کنید."
                    );

                    return;
                }


                if (
                    (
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

                    type_id:
                        typeInput.value
                            ? Number(
                                typeInput.value
                            )
                            : null,

                    session_name:
                        sessionNameInput
                            .value
                            .trim(),

                    repeat_mode:
                        mode,

                    session_count:
                        (
                            mode === "count"
                            || mode === "open"
                        )
                            ? Number(
                                sessionCountInput.value
                            )
                            : null,

                    /*
                     * این فیلد قدیمی فعلاً
                     * فقط برای سازگاری Backend
                     * باقی مانده.
                     */
                    program_type:
                        "recurring",

                    start_date:
                        startDateInput.value,

                    end_date:
                        null,

                    weekdays:
                        weekdays,

                    start_time:
                        startTimeInput.value,

                    duration_minutes:
                        Number(
                            durationInput.value
                        ),

                    capacity:
                        capacityInput.value
                            ? Number(
                                capacityInput.value
                            )
                            : null,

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


                try {
                    await apiRequest(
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


                    modal.hide();

                    await loadPrograms();

                } catch (error) {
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


        typeFilter.addEventListener(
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