document.addEventListener("DOMContentLoaded", () => {
    const page = document.getElementById("rooms-page");

    if (!page) {
        return;
    }

    const apiUrl = page.dataset.apiUrl;
    const organizationsUrl = page.dataset.organizationsUrl;
    const canChange = page.dataset.canChange === "1";

    const tableBody = document.getElementById(
        "rooms-table-body"
    );

    const searchInput = document.getElementById(
        "room-search"
    );

    const capacityInput = document.getElementById(
        "room-min-capacity"
    );

    const statusFilter = document.getElementById(
        "room-status-filter"
    );

    const pageError = document.getElementById(
        "rooms-error"
    );

    const form = document.getElementById(
        "room-form"
    );

    const modalElement = document.getElementById(
        "room-modal"
    );

    const modal = modalElement
        ? new bootstrap.Modal(modalElement)
        : null;

    const createButton = document.getElementById(
        "create-room-button"
    );

    const idInput = document.getElementById(
        "room-id"
    );

    const titleInput = document.getElementById(
        "room-title"
    );

    const roomCapacityInput = document.getElementById(
        "room-capacity"
    );

    const organizationInput = document.getElementById(
        "room-organization"
    );

    const formError = document.getElementById(
        "room-form-error"
    );

    const modalTitle = document.getElementById(
        "room-modal-title"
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
            .flat()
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
                formatErrors(data) || "خطایی رخ داد."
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


    async function loadRooms() {
        hideError(pageError);

        const params = new URLSearchParams();

        if (searchInput.value.trim()) {
            params.set(
                "search",
                searchInput.value.trim()
            );
        }

        if (capacityInput.value) {
            params.set(
                "min_capacity",
                capacityInput.value
            );
        }

        if (statusFilter.value) {
            params.set(
                "is_active",
                statusFilter.value
            );
        }

        params.set("page_size", "100");

        try {
            const data = await apiRequest(
                `${apiUrl}?${params.toString()}`
            );

            renderRooms(data.results);

        } catch (error) {
            showError(
                pageError,
                error.message
            );
        }
    }


    function renderRooms(rooms) {
        tableBody.innerHTML = "";

        if (!rooms.length) {
            const columns = organizationsUrl ? 5 : 4;

            tableBody.innerHTML = `
                <tr>
                    <td
                        colspan="${columns}"
                        class="text-center text-secondary py-4"
                    >
                        اتاقی پیدا نشد.
                    </td>
                </tr>
            `;

            return;
        }

        rooms.forEach((room) => {
            const row = document.createElement("tr");

            let organizationColumn = "";

            if (organizationsUrl) {
                organizationColumn = `
                    <td>
                        ${escapeHtml(
                            room.organization?.name
                        )}
                    </td>
                `;
            }

            let actions = "";

            if (canChange) {
                actions = `
                    <button
                        type="button"
                        class="btn btn-sm btn-outline-primary edit-room"
                        data-id="${room.id}"
                    >
                        ویرایش
                    </button>

                    <button
                        type="button"
                        class="btn btn-sm ${
                            room.is_active
                                ? "btn-outline-danger"
                                : "btn-outline-success"
                        } toggle-room"
                        data-id="${room.id}"
                        data-active="${room.is_active}"
                    >
                        ${
                            room.is_active
                                ? "غیرفعال"
                                : "فعال"
                        }
                    </button>
                `;
            }

            row.innerHTML = `
                ${organizationColumn}

                <td>
                    ${escapeHtml(room.title)}
                </td>

                <td>
                    ${room.capacity}
                </td>

                <td>
                    ${
                        room.is_active
                            ? '<span class="badge text-bg-success">فعال</span>'
                            : '<span class="badge text-bg-secondary">غیرفعال</span>'
                    }
                </td>

                <td class="text-end">
                    <div class="d-flex gap-2 justify-content-end">
                        ${actions}
                    </div>
                </td>
            `;

            tableBody.appendChild(row);
        });
    }


    function resetForm() {
        form?.reset();

        if (idInput) {
            idInput.value = "";
        }

        hideError(formError);
    }


    createButton?.addEventListener(
        "click",
        () => {
            resetForm();

            modalTitle.textContent =
                "افزودن اتاق";

            modal.show();
        }
    );


    tableBody.addEventListener(
        "click",
        async (event) => {
            const editButton = event.target.closest(
                ".edit-room"
            );

            const toggleButton = event.target.closest(
                ".toggle-room"
            );


            if (editButton) {
                try {
                    const room = await apiRequest(
                        `${apiUrl}${editButton.dataset.id}/`
                    );

                    resetForm();

                    idInput.value = room.id;
                    titleInput.value = room.title;
                    roomCapacityInput.value =
                        room.capacity;

                    if (organizationInput) {
                        organizationInput.value =
                            room.organization.id;

                        organizationInput.disabled = true;
                    }

                    modalTitle.textContent =
                        "ویرایش اتاق";

                    modal.show();

                } catch (error) {
                    showError(
                        pageError,
                        error.message
                    );
                }

                return;
            }


            if (toggleButton) {
                const id = toggleButton.dataset.id;

                const action =
                    toggleButton.dataset.active === "true"
                        ? "deactivate"
                        : "activate";

                try {
                    await apiRequest(
                        `${apiUrl}${id}/${action}/`,
                        {
                            method: "POST",
                            headers: {
                                "X-CSRFToken":
                                    getCsrfToken(),
                            },
                        }
                    );

                    await loadRooms();

                } catch (error) {
                    showError(
                        pageError,
                        error.message
                    );
                }
            }
        }
    );


    createButton?.addEventListener(
        "click",
        () => {
            if (organizationInput) {
                organizationInput.disabled = false;
            }
        }
    );


    form?.addEventListener(
        "submit",
        async (event) => {
            event.preventDefault();

            hideError(formError);

            const id = idInput.value;

            const payload = {
                title: titleInput.value.trim(),
                capacity: Number(
                    roomCapacityInput.value
                ),
            };

            if (
                organizationInput &&
                !id
            ) {
                payload.organization_id =
                    organizationInput.value;
            }

            try {
                await apiRequest(
                    id
                        ? `${apiUrl}${id}/`
                        : apiUrl,
                    {
                        method: id ? "PATCH" : "POST",
                        headers: {
                            "X-CSRFToken":
                                getCsrfToken(),
                        },
                        body: JSON.stringify(payload),
                    }
                );

                modal.hide();

                await loadRooms();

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
                loadRooms,
                300
            );
        }
    );


    capacityInput.addEventListener(
        "input",
        () => {
            clearTimeout(searchTimeout);

            searchTimeout = setTimeout(
                loadRooms,
                300
            );
        }
    );


    statusFilter.addEventListener(
        "change",
        loadRooms
    );


    async function init() {
        try {
            await loadOrganizations();
            await loadRooms();
        } catch (error) {
            showError(
                pageError,
                error.message
            );
        }
    }


    init();
});