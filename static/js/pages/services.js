document.addEventListener("DOMContentLoaded", () => {
    const page = document.getElementById("services-page");

    if (!page) {
        return;
    }

    const apiUrl = page.dataset.apiUrl;
    const organizationsUrl = page.dataset.organizationsUrl;
    const canChange = page.dataset.canChange === "1";

    const tableBody = document.getElementById(
        "services-table-body"
    );

    const searchInput = document.getElementById(
        "service-search"
    );

    const statusFilter = document.getElementById(
        "service-status-filter"
    );

    const pageError = document.getElementById(
        "services-error"
    );

    const form = document.getElementById(
        "service-form"
    );

    const modalElement = document.getElementById(
        "service-modal"
    );

    const modal = modalElement
        ? new bootstrap.Modal(modalElement)
        : null;

    const createButton = document.getElementById(
        "create-service-button"
    );

    const idInput = document.getElementById(
        "service-id"
    );

    const titleInput = document.getElementById(
        "service-title"
    );

    const capacityInput = document.getElementById(
        "service-capacity"
    );

    const descriptionInput = document.getElementById(
        "service-description"
    );

    const organizationInput = document.getElementById(
        "service-organization"
    );

    const formError = document.getElementById(
        "service-form-error"
    );

    const modalTitle = document.getElementById(
        "service-modal-title"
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
            // response بدون JSON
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


    async function loadServices() {
        hideError(pageError);

        const params = new URLSearchParams();

        if (searchInput.value.trim()) {
            params.set(
                "search",
                searchInput.value.trim()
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

            renderServices(data.results);

        } catch (error) {
            showError(
                pageError,
                error.message
            );
        }
    }


    function renderServices(services) {
        tableBody.innerHTML = "";

        if (!services.length) {
            const columns = organizationsUrl ? 5 : 4;

            tableBody.innerHTML = `
                <tr>
                    <td
                        colspan="${columns}"
                        class="text-center text-secondary py-4"
                    >
                        خدمتی پیدا نشد.
                    </td>
                </tr>
            `;

            return;
        }

        services.forEach((service) => {
            const row = document.createElement("tr");

            let organizationColumn = "";

            if (organizationsUrl) {
                organizationColumn = `
                    <td>
                        ${escapeHtml(
                            service.organization?.name
                        )}
                    </td>
                `;
            }

            let actions = "";

            if (canChange) {
                actions = `
                    <button
                        type="button"
                        class="btn btn-sm btn-outline-primary edit-service"
                        data-id="${service.id}"
                    >
                        ویرایش
                    </button>

                    <button
                        type="button"
                        class="btn btn-sm ${
                            service.is_active
                                ? "btn-outline-danger"
                                : "btn-outline-success"
                        } toggle-service"
                        data-id="${service.id}"
                        data-active="${service.is_active}"
                    >
                        ${
                            service.is_active
                                ? "غیرفعال"
                                : "فعال"
                        }
                    </button>
                `;
            }

            row.innerHTML = `
                ${organizationColumn}

                <td>
                    ${escapeHtml(service.title)}
                </td>

                <td>
                    ${service.capacity}
                </td>

                <td>
                    ${
                        service.is_active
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
                "افزودن خدمت";

            modal.show();
        }
    );


    tableBody.addEventListener(
        "click",
        async (event) => {
            const editButton = event.target.closest(
                ".edit-service"
            );

            const toggleButton = event.target.closest(
                ".toggle-service"
            );


            if (editButton) {
                hideError(pageError);

                try {
                    const service = await apiRequest(
                        `${apiUrl}${editButton.dataset.id}/`
                    );

                    resetForm();

                    idInput.value = service.id;
                    titleInput.value = service.title;
                    capacityInput.value = service.capacity;
                    descriptionInput.value =
                        service.description;

                    if (organizationInput) {
                        organizationInput.value =
                            service.organization.id;
                    }

                    modalTitle.textContent =
                        "ویرایش خدمت";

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
                hideError(pageError);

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

                    await loadServices();

                } catch (error) {
                    showError(
                        pageError,
                        error.message
                    );
                }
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
                description:
                    descriptionInput.value.trim(),
                capacity: Number(
                    capacityInput.value
                ),
            };

            if (organizationInput) {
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

                await loadServices();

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
                loadServices,
                300
            );
        }
    );


    statusFilter.addEventListener(
        "change",
        loadServices
    );


    async function init() {
        try {
            await loadOrganizations();
            await loadServices();
        } catch (error) {
            showError(
                pageError,
                error.message
            );
        }
    }


    init();
});