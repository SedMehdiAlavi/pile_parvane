document.addEventListener("DOMContentLoaded", () => {
    const page = document.getElementById(
        "organizations-page"
    );

    if (!page) {
        return;
    }


    const apiUrl = page.dataset.apiUrl;

    const isSuperuser =
        page.dataset.isSuperuser === "1";

    const canChange =
        page.dataset.canChange === "1";


    let organizations = [];


    const tableBody = document.getElementById(
        "organizations-table-body"
    );

    const searchInput = document.getElementById(
        "organization-search"
    );

    const pageError = document.getElementById(
        "organizations-error"
    );


    const form = document.getElementById(
        "organization-form"
    );

    const modalElement = document.getElementById(
        "organization-modal"
    );

    const modal = modalElement
        ? new bootstrap.Modal(modalElement)
        : null;

    const createButton = document.getElementById(
        "create-organization-button"
    );

    const modalTitle = document.getElementById(
        "organization-modal-title"
    );

    const idInput = document.getElementById(
        "organization-id"
    );

    const nameInput = document.getElementById(
        "organization-name"
    );

    const slugInput = document.getElementById(
        "organization-slug"
    );

    const phoneInput = document.getElementById(
        "organization-phone"
    );

    const emailInput = document.getElementById(
        "organization-email"
    );

    const timezoneInput = document.getElementById(
        "organization-timezone"
    );

    const formError = document.getElementById(
        "organization-form-error"
    );


    function csrfToken() {
        return document.querySelector(
            "[name=csrfmiddlewaretoken]"
        )?.value;
    }


    function showError(element, message) {
        if (!element) {
            return;
        }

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

        if (data.detail) {
            return data.detail;
        }

        return Object.values(data)
            .flat(Infinity)
            .join(" ");
    }


    async function request(
        url,
        options = {}
    ) {
        const response = await fetch(url, {
            credentials: "same-origin",

            ...options,

            headers: {
                "Content-Type":
                    "application/json",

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
        hideError(pageError);

        try {
            const data = await request(
                `${apiUrl}?page_size=100`
            );

            organizations =
                data.results ?? data;

            renderFiltered();

        } catch (error) {
            showError(
                pageError,
                error.message
            );
        }
    }


    function renderFiltered() {
        const search =
            searchInput.value
                .trim()
                .toLowerCase();


        const filtered =
            organizations.filter(
                (organization) => {
                    if (!search) {
                        return true;
                    }

                    const value = [
                        organization.name,
                        organization.slug,
                        organization.phone,
                        organization.email,
                    ]
                        .join(" ")
                        .toLowerCase();

                    return value.includes(
                        search
                    );
                }
            );


        renderOrganizations(
            filtered
        );
    }


    function renderOrganizations(data) {
        tableBody.innerHTML = "";


        if (!data.length) {
            tableBody.innerHTML = `
                <tr>
                    <td
                        colspan="7"
                        class="text-center text-secondary py-4"
                    >
                        مجموعه‌ای پیدا نشد.
                    </td>
                </tr>
            `;

            return;
        }


        data.forEach(
            (organization) => {
                const row =
                    document.createElement(
                        "tr"
                    );


                let actions = "";


                if (
                    canChange ||
                    isSuperuser
                ) {
                    actions += `
                        <button
                            type="button"
                            class="btn btn-sm btn-outline-primary edit-organization"
                            data-id="${organization.id}"
                        >
                            ویرایش
                        </button>
                    `;
                }


                if (isSuperuser) {
                    actions += `
                        <button
                            type="button"
                            class="btn btn-sm ${
                                organization.is_active
                                    ? "btn-outline-danger"
                                    : "btn-outline-success"
                            } toggle-organization"
                            data-id="${organization.id}"
                            data-active="${organization.is_active}"
                        >
                            ${
                                organization.is_active
                                    ? "غیرفعال"
                                    : "فعال"
                            }
                        </button>
                    `;
                }


                row.innerHTML = `
                    <td>
                        ${escapeHtml(
                            organization.name
                        )}
                    </td>

                    <td>
                        ${escapeHtml(
                            organization.slug
                        )}
                    </td>

                    <td>
                        ${escapeHtml(
                            organization.phone
                        )}
                    </td>

                    <td>
                        ${escapeHtml(
                            organization.email
                        )}
                    </td>

                    <td>
                        ${escapeHtml(
                            organization.timezone
                        )}
                    </td>

                    <td>
                        ${
                            organization.is_active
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


                tableBody.appendChild(
                    row
                );
            }
        );
    }


    function resetForm() {
        form?.reset();

        idInput.value = "";

        timezoneInput.value =
            "Asia/Tehran";

        hideError(formError);
    }


    createButton?.addEventListener(
        "click",
        () => {
            resetForm();

            modalTitle.textContent =
                "افزودن مجموعه";

            modal.show();
        }
    );


    tableBody.addEventListener(
        "click",
        async (event) => {

            const editButton =
                event.target.closest(
                    ".edit-organization"
                );

            const toggleButton =
                event.target.closest(
                    ".toggle-organization"
                );


            if (editButton) {
                try {
                    const organization =
                        await request(
                            `${apiUrl}${editButton.dataset.id}/`
                        );

                    resetForm();

                    idInput.value =
                        organization.id;

                    nameInput.value =
                        organization.name;

                    slugInput.value =
                        organization.slug;

                    phoneInput.value =
                        organization.phone;

                    emailInput.value =
                        organization.email;

                    timezoneInput.value =
                        organization.timezone;


                    modalTitle.textContent =
                        "ویرایش مجموعه";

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
                const active =
                    toggleButton.dataset.active ===
                    "true";

                const action =
                    active
                        ? "deactivate"
                        : "activate";


                try {
                    await request(
                        `${apiUrl}${toggleButton.dataset.id}/${action}/`,
                        {
                            method: "POST",

                            headers: {
                                "X-CSRFToken":
                                    csrfToken(),
                            },
                        }
                    );

                    await loadOrganizations();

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


            const id =
                idInput.value;


            const payload = {
                name:
                    nameInput.value.trim(),

                slug:
                    slugInput.value.trim(),

                phone:
                    phoneInput.value.trim(),

                email:
                    emailInput.value.trim(),

                timezone:
                    timezoneInput.value.trim(),
            };


            try {
                await request(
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
                                csrfToken(),
                        },

                        body:
                            JSON.stringify(
                                payload
                            ),
                    }
                );


                modal.hide();

                await loadOrganizations();

            } catch (error) {
                showError(
                    formError,
                    error.message
                );
            }
        }
    );


    searchInput.addEventListener(
        "input",
        renderFiltered
    );


    loadOrganizations();
});