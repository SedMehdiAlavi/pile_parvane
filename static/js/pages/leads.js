document.addEventListener("DOMContentLoaded", () => {
    const page = document.getElementById("leads-page");

    if (!page) {
        return;
    }

    const apiUrl = page.dataset.apiUrl;
    const servicesUrl = page.dataset.servicesUrl;
    const usersUrl = page.dataset.usersUrl;
    const organizationsUrl =
        page.dataset.organizationsUrl;

    const isSuperuser =
        page.dataset.isSuperuser === "1";

    const canChange =
        page.dataset.canChange === "1";


    let services = [];
    let users = [];


    const tableBody = document.getElementById(
        "leads-table-body"
    );

    const searchInput = document.getElementById(
        "lead-search"
    );

    const statusFilter = document.getElementById(
        "lead-status-filter"
    );

    const sourceFilter = document.getElementById(
        "lead-source-filter"
    );

    const followUpFilter = document.getElementById(
        "lead-follow-up-filter"
    );

    const pageError = document.getElementById(
        "leads-error"
    );


    const createButton = document.getElementById(
        "create-lead-button"
    );

    const leadForm = document.getElementById(
        "lead-form"
    );

    const leadModalElement = document.getElementById(
        "lead-modal"
    );

    const leadModal = leadModalElement
        ? new bootstrap.Modal(leadModalElement)
        : null;

    const leadModalTitle = document.getElementById(
        "lead-modal-title"
    );

    const leadIdInput = document.getElementById(
        "lead-id"
    );

    const organizationInput = document.getElementById(
        "lead-organization"
    );

    const fullNameInput = document.getElementById(
        "lead-full-name"
    );

    const mobileInput = document.getElementById(
        "lead-mobile"
    );

    const sourceInput = document.getElementById(
        "lead-source"
    );

    const serviceInput = document.getElementById(
        "lead-service"
    );

    const notesInput = document.getElementById(
        "lead-notes"
    );

    const subjectInput = document.getElementById(
        "lead-subject"
    );

    const needsInput = document.getElementById(
        "lead-needs"
    );

    const tagsInput = document.getElementById(
        "lead-tags"
    );

    const nextActionInput = document.getElementById(
        "lead-next-action"
    );

    const leadFormError = document.getElementById(
        "lead-form-error"
    );


    const managementForm = document.getElementById(
        "lead-management-form"
    );

    const managementModalElement =
        document.getElementById(
            "lead-management-modal"
        );

    const managementModal = managementModalElement
        ? new bootstrap.Modal(
            managementModalElement
        )
        : null;

    const manageIdInput = document.getElementById(
        "manage-lead-id"
    );

    const manageOrganizationInput =
        document.getElementById(
            "manage-lead-organization"
        );

    const manageStatusInput = document.getElementById(
        "manage-lead-status"
    );

    const manageAssigneeInput =
        document.getElementById(
            "manage-lead-assignee"
        );

    const manageFollowUpInput =
        document.getElementById(
            "manage-lead-follow-up"
        );

    const managementError =
        document.getElementById(
            "lead-management-error"
        );

    const historyModalElement =
        document.getElementById("lead-history-modal");
    const historyModal = historyModalElement
        ? new bootstrap.Modal(historyModalElement)
        : null;
    const historyLeadId =
        document.getElementById("history-lead-id");
    const historyList =
        document.getElementById("lead-history-list");
    const actionForm =
        document.getElementById("lead-action-form");
    const actionDescription =
        document.getElementById("lead-action-description");
    const actionResult =
        document.getElementById("lead-action-result");
    const actionNext =
        document.getElementById("lead-action-next");
    const actionError =
        document.getElementById("lead-action-error");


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


    function selectedValues(select) {
        if (!select) {
            return [];
        }

        return Array.from(select.selectedOptions)
            .map((option) => option.value)
            .filter(Boolean);
    }


    function setSelectedValues(select, values) {
        if (!select) {
            return;
        }

        const selected = new Set(values || []);
        Array.from(select.options).forEach((option) => {
            option.selected = selected.has(option.value);
        });
    }


    function badges(values, className = "text-bg-light") {
        if (!values?.length) {
            return "—";
        }

        return values.map((value) =>
            `<span class="badge ${className} me-1 mb-1">${escapeHtml(value)}</span>`
        ).join("");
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


    function toLocalInput(value) {
        if (!value) {
            return "";
        }

        const date = new Date(value);

        const offset =
            date.getTimezoneOffset();

        return new Date(
            date.getTime() -
            offset * 60000
        )
            .toISOString()
            .slice(0, 16);
    }


    function toIso(value) {
        if (!value) {
            return null;
        }

        return new Date(value).toISOString();
    }


    function formatDateTime(value) {
        if (!value) {
            return "—";
        }

        return new Date(value)
            .toLocaleString("fa-IR");
    }


    function userName(user) {
        const name = [
            user.first_name,
            user.last_name,
        ]
            .filter(Boolean)
            .join(" ")
            .trim();

        return name || user.username;
    }


    async function loadOrganizations() {
        if (!organizationsUrl || !organizationInput) {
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
                document.createElement("option");

            option.value = organization.id;
            option.textContent = organization.name;

            organizationInput.appendChild(option);
        });
    }


    async function loadServices() {
        if (!servicesUrl) {
            return;
        }

        const data = await request(
            `${servicesUrl}?page_size=100&is_active=true`
        );

        services = data.results;

        updateServiceOptions();
    }


    async function loadUsers() {
        if (!usersUrl) {
            return;
        }

        const data = await request(
            `${usersUrl}?page_size=100`
        );

        users = data.results.filter(
            (user) =>
                user.is_active &&
                !user.is_superuser
        );
    }


    function updateServiceOptions(
        selectedValue = ""
    ) {
        if (!serviceInput) {
            return;
        }

        const organizationId =
            organizationInput?.value;

        let available = services;

        if (
            isSuperuser &&
            organizationId
        ) {
            available = services.filter(
                (service) =>
                    String(
                        service.organization.id
                    ) ===
                    String(organizationId)
            );
        }


        serviceInput.innerHTML = `
            <option value="">
                بدون انتخاب
            </option>
        `;


        available.forEach((service) => {
            const option =
                document.createElement("option");

            option.value = service.id;
            option.textContent = service.title;

            serviceInput.appendChild(option);
        });


        if (selectedValue) {
            serviceInput.value =
                String(selectedValue);
        }
    }


    function updateAssigneeOptions(
        organizationId,
        selectedValue = ""
    ) {
        if (!manageAssigneeInput) {
            return;
        }

        let available = users;

        if (
            isSuperuser &&
            organizationId
        ) {
            available = users.filter(
                (user) =>
                    String(
                        user.organization?.id
                    ) ===
                    String(organizationId)
            );
        }


        manageAssigneeInput.innerHTML = `
            <option value="">
                بدون مسئول
            </option>
        `;


        available.forEach((user) => {
            const option =
                document.createElement("option");

            option.value = user.id;
            option.textContent =
                userName(user);

            manageAssigneeInput
                .appendChild(option);
        });


        if (selectedValue) {
            manageAssigneeInput.value =
                String(selectedValue);
        }
    }


    async function loadLeads() {
        hideError(pageError);

        const params =
            new URLSearchParams();

        if (searchInput.value.trim()) {
            params.set(
                "search",
                searchInput.value.trim()
            );
        }

        if (statusFilter.value) {
            params.set(
                "status",
                statusFilter.value
            );
        }

        if (sourceFilter.value) {
            params.set(
                "source",
                sourceFilter.value
            );
        }

        if (followUpFilter.value) {
            params.set(
                "follow_up",
                followUpFilter.value
            );
        }

        params.set(
            "page_size",
            "100"
        );


        try {
            const data = await request(
                `${apiUrl}?${params}`
            );

            renderLeads(
                data.results
            );

        } catch (error) {
            showError(
                pageError,
                error.message
            );
        }
    }


    function statusBadge(lead) {
        const classes = {
            new: "text-bg-primary",
            contacted: "text-bg-info",
            follow_up: "text-bg-warning",
            form_submitted: "text-bg-info",
            converted: "text-bg-success",
            lost: "text-bg-secondary",
        };

        return `
            <span class="badge ${
                classes[lead.status] ||
                "text-bg-secondary"
            }">
                ${escapeHtml(
                    lead.status_display
                )}
            </span>
        `;
    }


    function renderLeads(leads) {
        tableBody.innerHTML = "";

        if (!leads.length) {
            const columns =
                isSuperuser ? 9 : 8;

            tableBody.innerHTML = `
                <tr>
                    <td
                        colspan="${columns}"
                        class="text-center text-secondary py-4"
                    >
                        سرنخی پیدا نشد.
                    </td>
                </tr>
            `;

            return;
        }


        leads.forEach((lead) => {
            const row =
                document.createElement("tr");

            let organizationColumn = "";

            if (isSuperuser) {
                organizationColumn = `
                    <td>
                        ${escapeHtml(
                            lead.organization.name
                        )}
                    </td>
                `;
            }


            let actions = `
                <button
                    type="button"
                    class="btn btn-sm btn-outline-dark history-lead"
                    data-id="${lead.id}"
                >
                    تاریخچه
                </button>
            `;

            if (canChange) {
                actions = `
                    <button
                        type="button"
                        class="btn btn-sm btn-outline-primary edit-lead"
                        data-id="${lead.id}"
                    >
                        ویرایش
                    </button>

                    <button
                        type="button"
                        class="btn btn-sm btn-outline-secondary manage-lead"
                        data-id="${lead.id}"
                    >
                        پیگیری
                    </button>
                    ${actions}
                `;
            }


            row.innerHTML = `
                ${organizationColumn}

                <td>
                    ${escapeHtml(
                        lead.full_name
                    )}
                </td>

                <td>
                    ${escapeHtml(
                        lead.mobile
                    )}
                </td>

                <td>
                    ${
                        lead.interested_service
                            ? escapeHtml(
                                lead.interested_service
                                    .title
                            )
                            : "—"
                    }
                </td>

                <td>
                    <div>${badges(lead.needs)}</div>
                    <div>${badges(lead.tags, "text-bg-warning")}</div>
                </td>

                <td>
                    ${statusBadge(lead)}
                </td>

                <td>
                    ${
                        lead.assigned_to
                            ? escapeHtml(
                                lead.assigned_to
                                    .display_name
                            )
                            : "—"
                    }
                </td>

                <td>
                    ${formatDateTime(
                        lead.next_follow_up_at
                    )}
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


    function resetLeadForm() {
        leadForm?.reset();

        if (leadIdInput) {
            leadIdInput.value = "";
        }

        if (organizationInput) {
            organizationInput.disabled = false;
        }

        hideError(
            leadFormError
        );

        updateServiceOptions();
    }


    createButton?.addEventListener(
        "click",
        () => {
            resetLeadForm();

            leadModalTitle.textContent =
                "افزودن سرنخ";

            leadModal.show();
        }
    );


    organizationInput?.addEventListener(
        "change",
        () => {
            updateServiceOptions();
        }
    );


    tableBody.addEventListener(
        "click",
        async (event) => {

            const editButton =
                event.target.closest(
                    ".edit-lead"
                );

            const manageButton =
                event.target.closest(
                    ".manage-lead"
                );

            const historyButton =
                event.target.closest(
                    ".history-lead"
                );


            if (historyButton) {
                await openHistory(
                    historyButton.dataset.id
                );
                return;
            }


            if (editButton) {
                try {
                    const lead = await request(
                        `${apiUrl}${editButton.dataset.id}/`
                    );

                    resetLeadForm();

                    leadIdInput.value =
                        lead.id;

                    fullNameInput.value =
                        lead.full_name;

                    mobileInput.value =
                        lead.mobile;

                    sourceInput.value =
                        lead.source;

                    notesInput.value =
                        lead.notes || "";

                    if (subjectInput) {
                        subjectInput.value = lead.subject || "";
                    }
                    if (nextActionInput) {
                        nextActionInput.value = lead.next_action || "";
                    }
                    setSelectedValues(needsInput, lead.needs || []);
                    setSelectedValues(tagsInput, lead.tags || []);


                    if (organizationInput) {
                        organizationInput.value =
                            lead.organization.id;

                        organizationInput.disabled =
                            true;
                    }


                    updateServiceOptions(
                        lead.interested_service?.id
                    );


                    leadModalTitle.textContent =
                        "ویرایش سرنخ";

                    leadModal.show();

                } catch (error) {
                    showError(
                        pageError,
                        error.message
                    );
                }

                return;
            }


            if (manageButton) {
                try {
                    const lead = await request(
                        `${apiUrl}${manageButton.dataset.id}/`
                    );

                    hideError(
                        managementError
                    );

                    manageIdInput.value =
                        lead.id;

                    manageOrganizationInput.value =
                        lead.organization.id;

                    manageStatusInput.value =
                        lead.status;

                    manageFollowUpInput.value =
                        toLocalInput(
                            lead.next_follow_up_at
                        );


                    updateAssigneeOptions(
                        lead.organization.id,
                        lead.assigned_to?.id
                    );


                    managementModal.show();

                } catch (error) {
                    showError(
                        pageError,
                        error.message
                    );
                }
            }
        }
    );


    leadForm?.addEventListener(
        "submit",
        async (event) => {
            event.preventDefault();

            hideError(
                leadFormError
            );

            const id =
                leadIdInput.value;


            const payload = {
                full_name:
                    fullNameInput.value.trim(),

                mobile:
                    mobileInput.value.trim(),

                source:
                    sourceInput.value,

                notes:
                    notesInput.value.trim(),

                subject:
                    subjectInput?.value.trim() || "",

                needs:
                    selectedValues(needsInput),

                tags:
                    selectedValues(tagsInput),

                next_action:
                    nextActionInput?.value.trim() || "",
            };


            if (serviceInput) {
                payload.interested_service_id =
                    serviceInput.value
                        ? Number(
                            serviceInput.value
                        )
                        : null;
            }


            if (
                !id &&
                organizationInput
            ) {
                payload.organization_id =
                    Number(
                        organizationInput.value
                    );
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


                leadModal.hide();

                await loadLeads();

            } catch (error) {
                showError(
                    leadFormError,
                    error.message
                );
            }
        }
    );


    managementForm?.addEventListener(
        "submit",
        async (event) => {
            event.preventDefault();

            hideError(
                managementError
            );

            const id =
                manageIdInput.value;


            try {
                await request(
                    `${apiUrl}${id}/change-status/`,
                    {
                        method: "POST",

                        headers: {
                            "X-CSRFToken":
                                csrfToken(),
                        },

                        body:
                            JSON.stringify({
                                status:
                                    manageStatusInput.value,
                            }),
                    }
                );


                if (manageAssigneeInput) {
                    await request(
                        `${apiUrl}${id}/assign/`,
                        {
                            method: "POST",

                            headers: {
                                "X-CSRFToken":
                                    csrfToken(),
                            },

                            body:
                                JSON.stringify({
                                    assigned_to_id:
                                        manageAssigneeInput
                                            .value
                                            ? Number(
                                                manageAssigneeInput
                                                    .value
                                            )
                                            : null,
                                }),
                        }
                    );
                }


                await request(
                    `${apiUrl}${id}/schedule-follow-up/`,
                    {
                        method: "POST",

                        headers: {
                            "X-CSRFToken":
                                csrfToken(),
                        },

                        body:
                            JSON.stringify({
                                next_follow_up_at:
                                    toIso(
                                        manageFollowUpInput
                                            .value
                                    ),
                            }),
                    }
                );


                managementModal.hide();

                await loadLeads();

            } catch (error) {
                showError(
                    managementError,
                    error.message
                );
            }
        }
    );


    function renderHistory(rows) {
        if (!historyList) {
            return;
        }

        if (!rows.length) {
            historyList.innerHTML =
                '<div class="text-secondary text-center py-3">تاریخچه‌ای ثبت نشده است.</div>';
            return;
        }

        historyList.innerHTML = rows.map((item) => `
            <div class="border rounded p-3">
                <div class="d-flex justify-content-between gap-3">
                    <strong>${escapeHtml(item.action_type_display)}</strong>
                    <span class="small text-secondary">${escapeHtml(formatDateTime(item.created_at))}</span>
                </div>
                ${item.description ? `<div class="mt-2">${escapeHtml(item.description)}</div>` : ""}
                <div class="small text-secondary mt-2">
                    ${item.result ? `نتیجه: ${escapeHtml(item.result)}` : ""}
                    ${item.next_action ? ` · اقدام بعدی: ${escapeHtml(item.next_action)}` : ""}
                    ${item.actor ? ` · کاربر: ${escapeHtml(item.actor.display_name)}` : ""}
                </div>
            </div>
        `).join("");
    }


    async function openHistory(id) {
        hideError(actionError);
        const rows = await request(
            `${apiUrl}${id}/history/`
        );
        if (historyLeadId) {
            historyLeadId.value = id;
        }
        actionForm?.reset();
        renderHistory(rows);
        historyModal?.show();
    }


    actionForm?.addEventListener(
        "submit",
        async (event) => {
            event.preventDefault();
            hideError(actionError);

            try {
                const id = historyLeadId.value;
                await request(
                    `${apiUrl}${id}/actions/`,
                    {
                        method: "POST",
                        headers: {
                            "X-CSRFToken": csrfToken(),
                        },
                        body: JSON.stringify({
                            description:
                                actionDescription.value.trim(),
                            result:
                                actionResult.value.trim(),
                            next_action:
                                actionNext.value.trim(),
                        }),
                    }
                );

                await openHistory(id);
                await loadLeads();
            } catch (error) {
                showError(
                    actionError,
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
                    loadLeads,
                    300
                );
        }
    );


    [
        statusFilter,
        sourceFilter,
        followUpFilter,
    ].forEach((element) => {
        element.addEventListener(
            "change",
            loadLeads
        );
    });


    async function init() {
        try {
            await Promise.all([
                loadOrganizations(),
                loadServices(),
                loadUsers(),
            ]);

            await loadLeads();

        } catch (error) {
            showError(
                pageError,
                error.message
            );
        }
    }


    init();
});