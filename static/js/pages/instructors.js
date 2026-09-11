document.addEventListener("DOMContentLoaded", () => {
    const page = document.getElementById(
        "instructors-page"
    );

    if (!page) {
        return;
    }

    const apiUrl = page.dataset.apiUrl;
    const organizationsUrl =
        page.dataset.organizationsUrl;

    const isSuperuser =
        page.dataset.isSuperuser === "1";

    const canChangeMembership =
        page.dataset.canChangeMembership === "1";


    const tableBody = document.getElementById(
        "instructors-table-body"
    );

    const searchInput = document.getElementById(
        "instructor-search"
    );

    const statusFilter = document.getElementById(
        "instructor-status-filter"
    );

    const organizationFilter =
        document.getElementById(
            "instructor-organization-filter"
        );

    const pageError = document.getElementById(
        "instructors-error"
    );

    const createButton = document.getElementById(
        "create-instructor-button"
    );

    const form = document.getElementById(
        "instructor-form"
    );

    const modalElement = document.getElementById(
        "instructor-modal"
    );

    const modal = modalElement
        ? new bootstrap.Modal(modalElement)
        : null;

    const modalTitle = document.getElementById(
        "instructor-modal-title"
    );

    const idInput = document.getElementById(
        "instructor-id"
    );

    const fullNameInput = document.getElementById(
        "instructor-full-name"
    );

    const mobileInput = document.getElementById(
        "instructor-mobile"
    );

    const organizationInput =
        document.getElementById(
            "instructor-organization"
        );

    const organizationWrapper =
        document.getElementById(
            "instructor-organization-wrapper"
        );

    const formError = document.getElementById(
        "instructor-form-error"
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

        return Object.entries(data)
            .map(([field, errors]) => {
                if (Array.isArray(errors)) {
                    return errors.join(" ");
                }

                return errors;
            })
            .join(" ");
    }


    async function apiRequest(
        url,
        options = {}
    ) {
        const response = await fetch(
            url,
            {
                credentials: "same-origin",
                ...options,
                headers: {
                    "Content-Type":
                        "application/json",
                    ...options.headers,
                },
            }
        );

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
        if (!organizationsUrl) {
            return;
        }

        const data = await apiRequest(
            `${organizationsUrl}?page_size=100`
        );

        if (organizationFilter) {
            organizationFilter.innerHTML = `
                <option value="">
                    همه مجموعه‌ها
                </option>
            `;
        }

        if (organizationInput) {
            organizationInput.innerHTML = `
                <option value="">
                    انتخاب کنید
                </option>
            `;
        }


        data.results.forEach(
            (organization) => {
                if (organizationFilter) {
                    const option =
                        document.createElement(
                            "option"
                        );

                    option.value =
                        organization.id;

                    option.textContent =
                        organization.name;

                    organizationFilter
                        .appendChild(option);
                }


                if (organizationInput) {
                    const option =
                        document.createElement(
                            "option"
                        );

                    option.value =
                        organization.id;

                    option.textContent =
                        organization.name;

                    organizationInput
                        .appendChild(option);
                }
            }
        );
    }


    async function loadInstructors() {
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

        if (
            organizationFilter &&
            organizationFilter.value
        ) {
            params.set(
                "organization",
                organizationFilter.value
            );
        }

        params.set(
            "page_size",
            "100"
        );


        try {
            const data = await apiRequest(
                `${apiUrl}?${params.toString()}`
            );

            renderInstructors(
                data.results
            );

        } catch (error) {
            showError(
                pageError,
                error.message
            );
        }
    }


    function renderInstructors(
        instructors
    ) {
        tableBody.innerHTML = "";

        if (!instructors.length) {
            tableBody.innerHTML = `
                <tr>
                    <td
                        colspan="5"
                        class="text-center text-secondary py-4"
                    >
                        مربی‌ای پیدا نشد.
                    </td>
                </tr>
            `;

            return;
        }


        instructors.forEach(
            (instructor) => {
                const row =
                    document.createElement(
                        "tr"
                    );

                const membership =
                    instructor.membership;

                let membershipStatus;

                if (!membership) {
                    membershipStatus = `
                        <span class="text-secondary">
                            —
                        </span>
                    `;
                } else if (
                    membership.is_active
                ) {
                    membershipStatus = `
                        <span class="badge text-bg-success">
                            فعال
                        </span>
                    `;
                } else {
                    membershipStatus = `
                        <span class="badge text-bg-secondary">
                            غیرفعال
                        </span>
                    `;
                }


                let actions = "";

                if (isSuperuser) {
                    actions += `
                        <button
                            type="button"
                            class="btn btn-sm btn-outline-primary edit-instructor"
                            data-id="${instructor.id}"
                        >
                            ویرایش
                        </button>
                    `;
                }


                if (
                    membership &&
                    (
                        canChangeMembership ||
                        isSuperuser
                    )
                ) {
                    actions += `
                        <button
                            type="button"
                            class="btn btn-sm ${
                                membership.is_active
                                    ? "btn-outline-danger"
                                    : "btn-outline-success"
                            } toggle-membership"
                            data-id="${instructor.id}"
                            data-active="${membership.is_active}"
                        >
                            ${
                                membership.is_active
                                    ? "قطع همکاری"
                                    : "فعال‌کردن همکاری"
                            }
                        </button>
                    `;
                }


                if (isSuperuser) {
                    actions += `
                        <button
                            type="button"
                            class="btn btn-sm ${
                                instructor.is_active
                                    ? "btn-outline-danger"
                                    : "btn-outline-success"
                            } toggle-instructor"
                            data-id="${instructor.id}"
                            data-active="${instructor.is_active}"
                        >
                            ${
                                instructor.is_active
                                    ? "غیرفعال‌کردن مربی"
                                    : "فعال‌کردن مربی"
                            }
                        </button>
                    `;
                }


                row.innerHTML = `
                    <td>
                        ${escapeHtml(
                            instructor.full_name
                        )}
                    </td>

                    <td>
                        ${escapeHtml(
                            instructor.mobile
                        )}
                    </td>

                    <td>
                        ${
                            instructor.is_active
                                ? '<span class="badge text-bg-success">فعال</span>'
                                : '<span class="badge text-bg-danger">غیرفعال</span>'
                        }
                    </td>

                    <td>
                        ${membershipStatus}
                    </td>

                    <td class="text-end">
                        <div class="d-flex gap-2 justify-content-end flex-wrap">
                            ${actions}
                        </div>
                    </td>
                `;

                tableBody.appendChild(row);
            }
        );
    }


    function resetForm() {
        form.reset();

        idInput.value = "";

        fullNameInput.disabled = false;
        mobileInput.disabled = false;

        if (organizationInput) {
            organizationInput.disabled =
                false;
        }

        if (organizationWrapper) {
            organizationWrapper.classList
                .remove("d-none");
        }

        hideError(formError);
    }


    createButton?.addEventListener(
        "click",
        () => {
            resetForm();

            modalTitle.textContent =
                "افزودن مربی";

            if (
                organizationInput &&
                organizationFilter?.value
            ) {
                organizationInput.value =
                    organizationFilter.value;
            }

            modal.show();
        }
    );


    tableBody.addEventListener(
        "click",
        async (event) => {

            const editButton =
                event.target.closest(
                    ".edit-instructor"
                );

            const membershipButton =
                event.target.closest(
                    ".toggle-membership"
                );

            const instructorButton =
                event.target.closest(
                    ".toggle-instructor"
                );


            if (editButton) {
                try {
                    const instructor =
                        await apiRequest(
                            `${apiUrl}${editButton.dataset.id}/`
                        );

                    resetForm();

                    idInput.value =
                        instructor.id;

                    fullNameInput.value =
                        instructor.full_name;

                    mobileInput.value =
                        instructor.mobile;

                    if (organizationWrapper) {
                        organizationWrapper
                            .classList
                            .add("d-none");
                    }

                    modalTitle.textContent =
                        "ویرایش مربی";

                    modal.show();

                } catch (error) {
                    showError(
                        pageError,
                        error.message
                    );
                }

                return;
            }


            if (membershipButton) {
                const id =
                    membershipButton.dataset.id;

                const active =
                    membershipButton.dataset
                        .active === "true";

                const action = active
                    ? "deactivate-membership"
                    : "activate-membership";

                const payload = {};

                if (isSuperuser) {
                    if (
                        !organizationFilter ||
                        !organizationFilter.value
                    ) {
                        showError(
                            pageError,
                            "ابتدا یک مجموعه را انتخاب کنید."
                        );

                        return;
                    }

                    payload.organization_id =
                        organizationFilter.value;
                }


                try {
                    await apiRequest(
                        `${apiUrl}${id}/${action}/`,
                        {
                            method: "POST",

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

                    await loadInstructors();

                } catch (error) {
                    showError(
                        pageError,
                        error.message
                    );
                }

                return;
            }


            if (instructorButton) {
                const id =
                    instructorButton.dataset.id;

                const active =
                    instructorButton.dataset
                        .active === "true";

                const action = active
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

                    await loadInstructors();

                } catch (error) {
                    showError(
                        pageError,
                        error.message
                    );
                }
            }
        }
    );


    form.addEventListener(
        "submit",
        async (event) => {
            event.preventDefault();

            hideError(formError);

            const id =
                idInput.value;

            const payload = {
                full_name:
                    fullNameInput.value.trim(),

                mobile:
                    mobileInput.value.trim(),
            };


            if (
                !id &&
                organizationInput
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

                await loadInstructors();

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

            searchTimeout = setTimeout(
                loadInstructors,
                300
            );
        }
    );


    statusFilter.addEventListener(
        "change",
        loadInstructors
    );


    organizationFilter?.addEventListener(
        "change",
        loadInstructors
    );


    async function init() {
        try {
            await loadOrganizations();
            await loadInstructors();

        } catch (error) {
            showError(
                pageError,
                error.message
            );
        }
    }


    init();
});