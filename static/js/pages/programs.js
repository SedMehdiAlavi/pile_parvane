document.addEventListener("DOMContentLoaded", () => {
    const page = document.getElementById("programs-page");

    if (!page) {
        return;
    }

    const apiUrl = page.dataset.apiUrl;
    const servicesUrl = page.dataset.servicesUrl;
    const roomsUrl = page.dataset.roomsUrl;
    const organizationsUrl =
        page.dataset.organizationsUrl;

    const isSuperuser =
        page.dataset.isSuperuser === "1";

    const canChange =
        page.dataset.canChange === "1";


    let services = [];
    let rooms = [];


    const tableBody = document.getElementById(
        "programs-table-body"
    );

    const searchInput = document.getElementById(
        "program-search"
    );

    const typeFilter = document.getElementById(
        "program-type-filter"
    );

    const statusFilter = document.getElementById(
        "program-status-filter"
    );

    const pageError = document.getElementById(
        "programs-error"
    );

    const createButton = document.getElementById(
        "create-program-button"
    );

    const form = document.getElementById(
        "program-form"
    );

    const modalElement = document.getElementById(
        "program-modal"
    );

    const modal = modalElement
        ? new bootstrap.Modal(modalElement)
        : null;

    const modalTitle = document.getElementById(
        "program-modal-title"
    );

    const idInput = document.getElementById(
        "program-id"
    );

    const organizationInput = document.getElementById(
        "program-organization"
    );

    const titleInput = document.getElementById(
        "program-title"
    );

    const serviceInput = document.getElementById(
        "program-service"
    );

    const roomInput = document.getElementById(
        "program-room"
    );

    const typeInput = document.getElementById(
        "program-type"
    );

    const startDateInput = document.getElementById(
        "program-start-date"
    );

    const endDateInput = document.getElementById(
        "program-end-date"
    );

    const startTimeInput = document.getElementById(
        "program-start-time"
    );

    const durationInput = document.getElementById(
        "program-duration"
    );

    const capacityInput = document.getElementById(
        "program-capacity"
    );

    const weekdaysWrapper = document.getElementById(
        "program-weekdays-wrapper"
    );

    const endDateWrapper = document.getElementById(
        "program-end-date-wrapper"
    );

    const formError = document.getElementById(
        "program-form-error"
    );


    function getCsrfToken() {
        return document.querySelector(
            "[name=csrfmiddlewaretoken]"
        )?.value;
    }


    function showError(element, message) {
        element.textContent = message;
        element.classList.remove("d-none");
    }


    function hideError(element) {
        if (!element) {
            return;
        }

        element.textContent = "";
        element.classList.add("d-none");
    }


    function escapeHtml(value) {
        const div = document.createElement("div");

        div.textContent = value ?? "";

        return div.innerHTML;
    }


    function formatErrors(data) {
        if (typeof data === "string") {
            return data;
        }

        return Object.values(data)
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
            throw new Error(
                formatErrors(data) ||
                "خطایی رخ داد."
            );
        }

        return data;
    }


    async function loadOrganizations() {
        if (!organizationsUrl || !organizationInput) {
            return;
        }

        const data = await apiRequest(
            `${organizationsUrl}?page_size=100`
        );

        organizationInput.innerHTML = `
            <option value="">
                انتخاب کنید
            </option>
        `;

        data.results.forEach((organization) => {
            const option = document.createElement(
                "option"
            );

            option.value = organization.id;
            option.textContent = organization.name;

            organizationInput.appendChild(option);
        });
    }


    async function loadResources() {
        const [servicesData, roomsData] =
            await Promise.all([
                apiRequest(
                    `${servicesUrl}?page_size=100&is_active=true`
                ),
                apiRequest(
                    `${roomsUrl}?page_size=100&is_active=true`
                ),
            ]);

        services = servicesData.results;
        rooms = roomsData.results;

        updateResourceOptions();
    }


    function updateResourceOptions() {
        const organizationId =
            organizationInput?.value || null;

        let availableServices = services;
        let availableRooms = rooms;

        if (isSuperuser && organizationId) {
            availableServices = services.filter(
                (service) =>
                    String(service.organization.id) ===
                    String(organizationId)
            );

            availableRooms = rooms.filter(
                (room) =>
                    String(room.organization.id) ===
                    String(organizationId)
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


        availableServices.forEach((service) => {
            const option = document.createElement(
                "option"
            );

            option.value = service.id;
            option.textContent = service.title;

            serviceInput.appendChild(option);
        });


        availableRooms.forEach((room) => {
            const option = document.createElement(
                "option"
            );

            option.value = room.id;
            option.textContent = room.title;

            roomInput.appendChild(option);
        });
    }


    async function loadPrograms() {
        hideError(pageError);

        const params = new URLSearchParams();

        if (searchInput.value.trim()) {
            params.set(
                "search",
                searchInput.value.trim()
            );
        }

        if (typeFilter.value) {
            params.set(
                "program_type",
                typeFilter.value
            );
        }

        if (statusFilter.value) {
            params.set(
                "status",
                statusFilter.value
            );
        }

        params.set("page_size", "100");


        try {
            const data = await apiRequest(
                `${apiUrl}?${params.toString()}`
            );

            renderPrograms(data.results);

        } catch (error) {
            showError(
                pageError,
                error.message
            );
        }
    }


    function renderPrograms(programs) {
        tableBody.innerHTML = "";

        if (!programs.length) {
            const columns = isSuperuser ? 8 : 7;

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


        programs.forEach((program) => {
            const row = document.createElement("tr");

            let organizationColumn = "";

            if (isSuperuser) {
                organizationColumn = `
                    <td>
                        ${escapeHtml(
                            program.organization?.name
                        )}
                    </td>
                `;
            }


            let actions = "";

            if (program.status === "draft") {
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
        page.dataset.canViewInstructors === "1"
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


            row.innerHTML = `
                ${organizationColumn}

                <td>
                    ${escapeHtml(program.title)}
                </td>

                <td>
                    ${escapeHtml(
                        program.service?.title
                    )}
                </td>

                <td>
                    ${escapeHtml(
                        program.room?.title
                    )}
                </td>

                <td>
                    ${escapeHtml(
                        program.program_type_display
                    )}
                </td>

                <td>
                    ${escapeHtml(
                        program.start_date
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

            tableBody.appendChild(row);
        });
    }


    function resetForm() {
        form?.reset();

        idInput.value = "";

        document.querySelectorAll(
            ".program-weekday"
        ).forEach((checkbox) => {
            checkbox.checked = false;
        });

        if (organizationInput) {
            organizationInput.disabled = false;
        }

        hideError(formError);

        updateProgramTypeFields();
        updateResourceOptions();
    }


    function updateProgramTypeFields() {
        const recurring =
            typeInput.value === "recurring";

        weekdaysWrapper.classList.toggle(
            "d-none",
            !recurring
        );

        endDateWrapper.classList.toggle(
            "d-none",
            !recurring
        );

        endDateInput.required = recurring;

        if (!recurring) {
            endDateInput.value = "";

            document.querySelectorAll(
                ".program-weekday"
            ).forEach((checkbox) => {
                checkbox.checked = false;
            });
        }
    }


    function getSelectedWeekdays() {
        return Array.from(
            document.querySelectorAll(
                ".program-weekday:checked"
            )
        ).map((checkbox) =>
            Number(checkbox.value)
        );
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
        updateResourceOptions
    );


    typeInput?.addEventListener(
        "change",
        updateProgramTypeFields
    );


    tableBody.addEventListener(
        "click",
        async (event) => {
            const editButton =
                event.target.closest(
                    ".edit-program"
                );

            if (!editButton) {
                return;
            }

            try {
                const program = await apiRequest(
                    `${apiUrl}${editButton.dataset.id}/`
                );

                resetForm();

                idInput.value = program.id;
                titleInput.value = program.title;
                typeInput.value = program.program_type;
                startDateInput.value =
                    program.start_date;

                endDateInput.value =
                    program.end_date || "";

                startTimeInput.value =
                    program.start_time.slice(0, 5);

                durationInput.value =
                    program.duration_minutes;

                capacityInput.value =
                    program.capacity ?? "";


                if (organizationInput) {
                    organizationInput.value =
                        program.organization.id;

                    organizationInput.disabled = true;

                    updateResourceOptions();
                }


                serviceInput.value =
                    program.service.id;

                roomInput.value =
                    program.room.id;


                document.querySelectorAll(
                    ".program-weekday"
                ).forEach((checkbox) => {
                    checkbox.checked =
                        program.weekdays.includes(
                            Number(checkbox.value)
                        );
                });


                updateProgramTypeFields();

                modalTitle.textContent =
                    "ویرایش برنامه";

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
        async (event) => {
            event.preventDefault();

            hideError(formError);

            const id = idInput.value;

            const recurring =
                typeInput.value === "recurring";

            const payload = {
                title:
                    titleInput.value.trim(),

                service_id:
                    Number(serviceInput.value),

                room_id:
                    Number(roomInput.value),

                program_type:
                    typeInput.value,

                start_date:
                    startDateInput.value,

                end_date:
                    recurring
                        ? endDateInput.value
                        : null,

                weekdays:
                    recurring
                        ? getSelectedWeekdays()
                        : [],

                start_time:
                    startTimeInput.value,

                duration_minutes:
                    Number(durationInput.value),

                capacity:
                    capacityInput.value
                        ? Number(capacityInput.value)
                        : null,
            };


            if (!id && organizationInput) {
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
                            id ? "PATCH" : "POST",

                        headers: {
                            "X-CSRFToken":
                                getCsrfToken(),
                        },

                        body:
                            JSON.stringify(payload),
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
            clearTimeout(searchTimeout);

            searchTimeout = setTimeout(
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
});