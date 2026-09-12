document.addEventListener("DOMContentLoaded", () => {
    const page = document.getElementById("users-page");

    if (!page) {
        return;
    }


    const apiUrl = page.dataset.apiUrl;

    const organizationsUrl =
        page.dataset.organizationsUrl;

    const isSuperuser =
        page.dataset.isSuperuser === "1";

    const currentUserId =
        Number(page.dataset.currentUserId);

    const canChange =
        page.dataset.canChange === "1";


    let users = [];


    const tableBody = document.getElementById(
        "users-table-body"
    );

    const searchInput = document.getElementById(
        "user-search"
    );

    const statusFilter = document.getElementById(
        "user-status-filter"
    );

    const pageError = document.getElementById(
        "users-error"
    );


    const userForm = document.getElementById(
        "user-form"
    );

    const userModalElement = document.getElementById(
        "user-modal"
    );

    const userModal = userModalElement
        ? new bootstrap.Modal(userModalElement)
        : null;

    const modalTitle = document.getElementById(
        "user-modal-title"
    );

    const createButton = document.getElementById(
        "create-user-button"
    );

    const idInput = document.getElementById(
        "user-id"
    );

    const organizationInput = document.getElementById(
        "user-organization"
    );

    const firstNameInput = document.getElementById(
        "user-first-name"
    );

    const lastNameInput = document.getElementById(
        "user-last-name"
    );

    const usernameInput = document.getElementById(
        "user-username"
    );

    const mobileInput = document.getElementById(
        "user-mobile"
    );

    const emailInput = document.getElementById(
        "user-email"
    );

    const passwordInput = document.getElementById(
        "user-password"
    );

    const passwordWrapper = document.getElementById(
        "user-password-wrapper"
    );

    const formError = document.getElementById(
        "user-form-error"
    );


    const passwordModalElement =
        document.getElementById(
            "password-modal"
        );

    const passwordModal = passwordModalElement
        ? new bootstrap.Modal(
            passwordModalElement
        )
        : null;

    const passwordForm = document.getElementById(
        "password-form"
    );

    const passwordUserId = document.getElementById(
        "password-user-id"
    );

    const newPasswordInput = document.getElementById(
        "new-password"
    );

    const confirmPasswordInput =
        document.getElementById(
            "confirm-password"
        );

    const passwordError = document.getElementById(
        "password-error"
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
        if (
            !organizationsUrl ||
            !organizationInput
        ) {
            return;
        }

        const data = await request(
            `${organizationsUrl}?page_size=100`
        );

        organizationInput.innerHTML = `
            <option value="">
                انتخاب کنید
            </option>
        `;

        data.results.forEach((organization) => {
            const option =
                document.createElement(
                    "option"
                );

            option.value = organization.id;
            option.textContent =
                organization.name;

            organizationInput.appendChild(
                option
            );
        });
    }


    async function loadUsers() {
        hideError(pageError);

        try {
            const data = await request(
                `${apiUrl}?page_size=100`
            );

            users = data.results;

            renderFilteredUsers();

        } catch (error) {
            showError(
                pageError,
                error.message
            );
        }
    }


    function renderFilteredUsers() {
        const search =
            searchInput.value
                .trim()
                .toLowerCase();

        const status =
            statusFilter.value;


        const filtered = users.filter(
            (user) => {
                if (
                    status === "true" &&
                    !user.is_active
                ) {
                    return false;
                }

                if (
                    status === "false" &&
                    user.is_active
                ) {
                    return false;
                }


                if (!search) {
                    return true;
                }


                const value = [
                    user.first_name,
                    user.last_name,
                    user.username,
                    user.mobile,
                    user.email,
                ]
                    .join(" ")
                    .toLowerCase();


                return value.includes(search);
            }
        );


        renderUsers(filtered);
    }


    function renderUsers(data) {
        tableBody.innerHTML = "";


        if (!data.length) {
            const columns =
                isSuperuser ? 8 : 7;

            tableBody.innerHTML = `
                <tr>
                    <td
                        colspan="${columns}"
                        class="text-center text-secondary py-4"
                    >
                        کاربری پیدا نشد.
                    </td>
                </tr>
            `;

            return;
        }


        data.forEach((user) => {
            const row =
                document.createElement(
                    "tr"
                );


            let organizationColumn = "";

            if (isSuperuser) {
                organizationColumn = `
                    <td>
                        ${
                            user.organization
                                ? escapeHtml(
                                    user.organization.name
                                )
                                : "—"
                        }
                    </td>
                `;
            }


            const fullName = [
                user.first_name,
                user.last_name,
            ]
                .filter(Boolean)
                .join(" ") || "—";


            const groups = user.groups?.length
                ? user.groups.map(
                    (group) => `
                        <span class="badge text-bg-light border">
                            ${escapeHtml(group)}
                        </span>
                    `
                ).join(" ")
                : "—";


            let actions = "";


            if (canChange) {
                actions += `
                    <button
                        type="button"
                        class="btn btn-sm btn-outline-primary edit-user"
                        data-id="${user.id}"
                    >
                        ویرایش
                    </button>

                    <button
                        type="button"
                        class="btn btn-sm btn-outline-secondary change-password"
                        data-id="${user.id}"
                    >
                        رمز عبور
                    </button>
                `;


                if (
                    user.id !== currentUserId
                ) {
                    actions += `
                        <button
                            type="button"
                            class="btn btn-sm ${
                                user.is_active
                                    ? "btn-outline-danger"
                                    : "btn-outline-success"
                            } toggle-user"
                            data-id="${user.id}"
                            data-active="${user.is_active}"
                        >
                            ${
                                user.is_active
                                    ? "غیرفعال"
                                    : "فعال"
                            }
                        </button>
                    `;
                }
            }


            row.innerHTML = `
                ${organizationColumn}

                <td>
                    ${escapeHtml(fullName)}
                </td>

                <td>
                    ${escapeHtml(
                        user.username
                    )}
                </td>

                <td>
                    ${escapeHtml(
                        user.mobile
                    )}
                </td>

                <td>
                    ${escapeHtml(
                        user.email
                    )}
                </td>

                <td>
                    <div class="d-flex gap-1 flex-wrap">
                        ${groups}
                    </div>
                </td>

                <td>
                    ${
                        user.is_active
                            ? '<span class="badge text-bg-success">فعال</span>'
                            : '<span class="badge text-bg-secondary">غیرفعال</span>'
                    }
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
        userForm?.reset();

        idInput.value = "";

        hideError(formError);

        passwordWrapper?.classList.remove(
            "d-none"
        );

        if (passwordInput) {
            passwordInput.required = true;
        }

        if (organizationInput) {
            organizationInput.disabled = false;
        }
    }


    createButton?.addEventListener(
        "click",
        () => {
            resetForm();

            modalTitle.textContent =
                "افزودن کاربر";

            userModal.show();
        }
    );


    tableBody.addEventListener(
        "click",
        async (event) => {

            const editButton =
                event.target.closest(
                    ".edit-user"
                );

            const toggleButton =
                event.target.closest(
                    ".toggle-user"
                );

            const passwordButton =
                event.target.closest(
                    ".change-password"
                );


            if (editButton) {
                try {
                    const user = await request(
                        `${apiUrl}${editButton.dataset.id}/`
                    );

                    resetForm();

                    idInput.value =
                        user.id;

                    firstNameInput.value =
                        user.first_name || "";

                    lastNameInput.value =
                        user.last_name || "";

                    usernameInput.value =
                        user.username;

                    mobileInput.value =
                        user.mobile;

                    emailInput.value =
                        user.email;


                    passwordWrapper?.classList.add(
                        "d-none"
                    );

                    if (passwordInput) {
                        passwordInput.required =
                            false;
                    }


                    if (
                        organizationInput &&
                        user.organization
                    ) {
                        organizationInput.value =
                            user.organization.id;

                        organizationInput.disabled =
                            true;
                    }


                    modalTitle.textContent =
                        "ویرایش کاربر";

                    userModal.show();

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

                    await loadUsers();

                } catch (error) {
                    showError(
                        pageError,
                        error.message
                    );
                }

                return;
            }


            if (passwordButton) {
                passwordForm.reset();

                hideError(
                    passwordError
                );

                passwordUserId.value =
                    passwordButton.dataset.id;

                passwordModal.show();
            }
        }
    );


    userForm?.addEventListener(
        "submit",
        async (event) => {
            event.preventDefault();

            hideError(formError);


            const id =
                idInput.value;


            const payload = {
                username:
                    usernameInput.value.trim(),

                first_name:
                    firstNameInput.value.trim(),

                last_name:
                    lastNameInput.value.trim(),

                email:
                    emailInput.value.trim(),

                mobile:
                    mobileInput.value.trim(),
            };


            if (!id) {
                payload.password =
                    passwordInput.value;

                if (organizationInput) {
                    payload.organization_id =
                        Number(
                            organizationInput.value
                        );
                }
            }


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


                userModal.hide();

                await loadUsers();

            } catch (error) {
                showError(
                    formError,
                    error.message
                );
            }
        }
    );


    passwordForm?.addEventListener(
        "submit",
        async (event) => {
            event.preventDefault();

            hideError(
                passwordError
            );


            try {
                await request(
                    `${apiUrl}${passwordUserId.value}/set-password/`,
                    {
                        method: "POST",

                        headers: {
                            "X-CSRFToken":
                                csrfToken(),
                        },

                        body:
                            JSON.stringify({
                                new_password:
                                    newPasswordInput.value,

                                confirm_password:
                                    confirmPasswordInput.value,
                            }),
                    }
                );


                passwordModal.hide();

            } catch (error) {
                showError(
                    passwordError,
                    error.message
                );
            }
        }
    );


    searchInput.addEventListener(
        "input",
        renderFilteredUsers
    );


    statusFilter.addEventListener(
        "change",
        renderFilteredUsers
    );


    async function init() {
        try {
            await loadOrganizations();
            await loadUsers();

        } catch (error) {
            showError(
                pageError,
                error.message
            );
        }
    }


    init();
});