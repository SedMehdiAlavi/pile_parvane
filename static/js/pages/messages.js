document.addEventListener(
    "DOMContentLoaded",
    () => {
        const page =
            document.getElementById(
                "messages-page"
            );

        if (!page) return;


        const urls = {
            messages:
                page.dataset.messagesUrl,

            groups:
                page.dataset.groupsUrl,

            users:
                page.dataset.usersUrl,

            parents:
                page.dataset.parentsUrl,

            programs:
                page.dataset.programsUrl,

            organizations:
                page.dataset.organizationsUrl,
        };


        const isSuperuser =
            page.dataset.isSuperuser === "1";

        const canAdd =
            page.dataset.canAdd === "1";

        const canViewDeliveries =
            page.dataset
                .canViewDeliveries === "1";


        let currentBox = "inbox";

        let users = [];
        let parents = [];
        let programs = [];
        let groups = [];


        const tableBody =
            document.getElementById(
                "messages-body"
            );

        const errorBox =
            document.getElementById(
                "messages-error"
            );

        const searchInput =
            document.getElementById(
                "message-search"
            );

        const priorityFilter =
            document.getElementById(
                "message-priority-filter"
            );

        const statusFilter =
            document.getElementById(
                "message-status-filter"
            );


        const detailModal =
            new bootstrap.Modal(
                document.getElementById(
                    "message-detail-modal"
                )
            );


        const deliveriesModal =
            new bootstrap.Modal(
                document.getElementById(
                    "message-deliveries-modal"
                )
            );


        const createModalElement =
            document.getElementById(
                "message-create-modal"
            );

        const createModal =
            createModalElement
                ? new bootstrap.Modal(
                    createModalElement
                )
                : null;


        function csrfToken() {
            return document.querySelector(
                "[name=csrfmiddlewaretoken]"
            )?.value;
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


        function showError(
            element,
            message
        ) {
            element.textContent =
                message;

            element.classList.remove(
                "d-none"
            );
        }


        function hideError(element) {
            element.textContent = "";

            element.classList.add(
                "d-none"
            );
        }


        function errors(data) {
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


            let data = {};

            try {
                data =
                    await response.json();
            } catch {
            }


            if (!response.ok) {
                throw new Error(
                    errors(data)
                    || "خطایی رخ داد."
                );
            }

            return data;
        }


        async function requestAll(url) {
            let next = url;
            const results = [];

            while (next) {
                const data =
                    await request(next);

                if (Array.isArray(data)) {
                    return data;
                }

                results.push(
                    ...(data.results || [])
                );

                next = data.next;
            }

            return results;
        }


        function formatDate(value) {
            if (!value) {
                return "—";
            }

            return new Date(value)
                .toLocaleString(
                    "fa-IR"
                );
        }


        function userName(user) {
            if (!user) {
                return "سیستم";
            }

            const full = [
                user.first_name,
                user.last_name,
            ]
                .filter(Boolean)
                .join(" ");

            return (
                full
                || user.username
                || "—"
            );
        }


        async function loadUnread() {
            try {
                const data =
                    await request(
                        `${urls.messages}unread-count/`
                    );

                const badge =
                    document.getElementById(
                        "messages-page-unread"
                    );

                if (data.count) {
                    badge.textContent =
                        data.count;

                    badge.classList.remove(
                        "d-none"
                    );
                } else {
                    badge.classList.add(
                        "d-none"
                    );
                }

            } catch {
            }
        }


        async function loadMessages() {
            hideError(errorBox);

            const params =
                new URLSearchParams({
                    box: currentBox,
                });


            if (
                searchInput.value.trim()
            ) {
                params.set(
                    "search",
                    searchInput.value.trim()
                );
            }


            if (priorityFilter.value) {
                params.set(
                    "priority",
                    priorityFilter.value
                );
            }


            if (
                currentBox === "sent"
                && statusFilter.value
            ) {
                params.set(
                    "status",
                    statusFilter.value
                );
            }


            try {
                const messages =
                    await requestAll(
                        `${urls.messages}?${params}`
                    );

                renderMessages(
                    messages
                );

            } catch (error) {
                showError(
                    errorBox,
                    error.message
                );
            }
        }


        function renderMessages(
            messages
        ) {
            tableBody.innerHTML = "";

            if (!messages.length) {
                tableBody.innerHTML = `
                    <tr>
                        <td
                            colspan="7"
                            class="text-center text-secondary py-4"
                        >
                            پیامی وجود ندارد.
                        </td>
                    </tr>
                `;

                return;
            }


            messages.forEach(
                message => {
                    const row =
                        document.createElement(
                            "tr"
                        );


                    if (
                        currentBox === "inbox"
                        && message.unread
                    ) {
                        row.classList.add(
                            "fw-bold"
                        );
                    }


                    const priorityClass = {
                        normal:
                            "text-bg-secondary",

                        important:
                            "text-bg-warning",

                        urgent:
                            "text-bg-danger",
                    }[
                        message.priority
                    ];


                    let actions = `
                        <button
                            class="btn btn-sm btn-outline-primary open-message"
                            data-id="${message.id}"
                        >
                            مشاهده
                        </button>
                    `;


                    if (
                        currentBox === "sent"
                        && canViewDeliveries
                    ) {
                        actions += `
                            <button
                                class="btn btn-sm btn-outline-secondary message-deliveries"
                                data-id="${message.id}"
                            >
                                گزارش
                            </button>
                        `;
                    }


                    row.innerHTML = `
                        <td>
                            ${
                                message.unread
                                    ? '<span class="badge text-bg-danger me-1">جدید</span>'
                                    : ""
                            }

                            ${escapeHtml(
                                message.title
                            )}
                        </td>

                        <td>
                            ${escapeHtml(
                                userName(
                                    message.sender
                                )
                            )}
                        </td>

                        <td>
                            <span class="badge ${priorityClass}">
                                ${escapeHtml(
                                    message.priority_display
                                )}
                            </span>
                        </td>

                        <td>
                            ${escapeHtml(
                                message.status_display
                            )}
                        </td>

                        <td>
                            ${
                                message.next_run_at
                                    ? formatDate(
                                        message.next_run_at
                                    )
                                    : formatDate(
                                        message.last_sent_at
                                        || message.created_at
                                    )
                            }
                        </td>

                        <td>
                            ${
                                message.channel_bale
                                    ? `
                                        <span class="text-success">
                                            ${message.bale_sent}
                                        </span>
                                        /
                                        <span class="text-danger">
                                            ${message.bale_failed}
                                        </span>
                                    `
                                    : "—"
                            }
                        </td>

                        <td>
                            <div class="d-flex gap-2">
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


        async function openMessage(id) {
            const message =
                await request(
                    `${urls.messages}${id}/`
                );


            document.getElementById(
                "message-detail-title"
            ).textContent =
                message.title;


            document.getElementById(
                "message-detail-meta"
            ).textContent =
                `${userName(
                    message.sender
                )} — ${
                    message.priority_display
                } — ${
                    formatDate(
                        message.created_at
                    )
                }`;


            document.getElementById(
                "message-detail-body"
            ).textContent =
                message.body;


            detailModal.show();


            if (
                currentBox === "inbox"
                && message.unread
            ) {
                await request(
                    `${urls.messages}${id}/mark-read/`,
                    {
                        method: "POST",

                        headers: {
                            "X-CSRFToken":
                                csrfToken(),
                        },
                    }
                );

                await Promise.all([
                    loadMessages(),
                    loadUnread(),
                ]);
            }
        }


        async function openDeliveries(
            id
        ) {
            const rows =
                await request(
                    `${urls.messages}${id}/deliveries/`
                );


            const body =
                document.getElementById(
                    "message-deliveries-body"
                );

            body.innerHTML = "";


            if (!rows.length) {
                body.innerHTML = `
                    <tr>
                        <td
                            colspan="5"
                            class="text-center text-secondary"
                        >
                            گزارشی وجود ندارد.
                        </td>
                    </tr>
                `;
            }


            rows.forEach(row => {
                const tr =
                    document.createElement(
                        "tr"
                    );

                tr.innerHTML = `
                    <td>
                        ${escapeHtml(
                            row.recipient
                        )}
                    </td>

                    <td>
                        ${row.channel === "bale"
                            ? "بله"
                            : "داخل پنل"
                        }
                    </td>

                    <td>
                        ${escapeHtml(
                            row.status
                        )}
                    </td>

                    <td>
                        ${formatDate(
                            row.sent_at
                        )}
                    </td>

                    <td class="text-danger">
                        ${escapeHtml(
                            row.error || "—"
                        )}
                    </td>
                `;

                body.appendChild(tr);
            });


            deliveriesModal.show();
        }


        tableBody.addEventListener(
            "click",
            async event => {
                const openButton =
                    event.target.closest(
                        ".open-message"
                    );

                const deliveriesButton =
                    event.target.closest(
                        ".message-deliveries"
                    );


                try {
                    if (openButton) {
                        await openMessage(
                            openButton.dataset.id
                        );
                    }

                    if (deliveriesButton) {
                        await openDeliveries(
                            deliveriesButton
                                .dataset.id
                        );
                    }

                } catch (error) {
                    showError(
                        errorBox,
                        error.message
                    );
                }
            }
        );


        document
            .querySelectorAll(
                ".message-box-button"
            )
            .forEach(button => {
                button.addEventListener(
                    "click",
                    () => {
                        currentBox =
                            button.dataset.box;


                        document
                            .querySelectorAll(
                                ".message-box-button"
                            )
                            .forEach(item => {
                                item.classList.remove(
                                    "btn-primary"
                                );

                                item.classList.add(
                                    "btn-outline-primary"
                                );
                            });


                        button.classList.remove(
                            "btn-outline-primary"
                        );

                        button.classList.add(
                            "btn-primary"
                        );


                        statusFilter.disabled =
                            currentBox
                            !== "sent";


                        loadMessages();
                    }
                );
            });


        statusFilter.disabled = true;


        if (canAdd) {
            setupCreateForm();
        }


        async function setupCreateForm() {
            const audience =
                document.getElementById(
                    "message-audience"
                );

            const mode =
                document.getElementById(
                    "message-recipient-mode"
                );

            const wrapper =
                document.getElementById(
                    "message-recipient-wrapper"
                );

            const organization =
                document.getElementById(
                    "message-organization"
                );

            const inApp =
                document.getElementById(
                    "message-channel-in-app"
                );

            const bale =
                document.getElementById(
                    "message-channel-bale"
                );

            const scheduleType =
                document.getElementById(
                    "message-schedule-type"
                );

            const scheduledWrapper =
                document.getElementById(
                    "message-scheduled-at-wrapper"
                );

            const repeatWrapper =
                document.getElementById(
                    "message-repeat-until-wrapper"
                );


            [
                users,
                parents,
                programs,
                groups,
            ] = await Promise.all([
                requestAll(
                    `${urls.users}?page_size=100`
                ),

                requestAll(
                    `${urls.parents}?page_size=100`
                ),

                requestAll(
                    `${urls.programs}?page_size=100`
                ),

                requestAll(
                    `${urls.groups}`
                ),
            ]);


            if (
                isSuperuser
                && urls.organizations
            ) {
                const organizations =
                    await requestAll(
                        `${urls.organizations}?page_size=100`
                    );

                organization.innerHTML = `
                    <option value="">
                        انتخاب مجموعه
                    </option>
                `;

                organizations.forEach(
                    item => {
                        const option =
                            document.createElement(
                                "option"
                            );

                        option.value =
                            item.id;

                        option.textContent =
                            item.name;

                        organization.appendChild(
                            option
                        );
                    }
                );
            }


            function currentOrganization() {
                if (!isSuperuser) {
                    return null;
                }

                return Number(
                    organization.value
                );
            }


            function belongsToOrg(item) {
                const org =
                    currentOrganization();

                if (!org) {
                    return true;
                }

                const itemOrg =
                    item.organization?.id
                    ?? item.organization_id;

                return Number(itemOrg)
                    === org;
            }


            function renderModes() {
                if (
                    audience.value
                    === "users"
                ) {
                    mode.innerHTML = `
                        <option value="selected">
                            کاربران انتخاب‌شده
                        </option>

                        <option value="group">
                            بر اساس نقش
                        </option>

                        <option value="all">
                            همه کاربران
                        </option>
                    `;

                    inApp.disabled = false;

                    if (
                        !inApp.checked
                        && !bale.checked
                    ) {
                        inApp.checked = true;
                    }

                } else {
                    mode.innerHTML = `
                        <option value="selected">
                            والدین انتخاب‌شده
                        </option>

                        <option value="program">
                            والدین یک برنامه
                        </option>

                        <option value="all">
                            همه والدین
                        </option>
                    `;

                    inApp.checked = false;
                    inApp.disabled = true;
                    bale.checked = true;
                }

                renderRecipient();
            }


            function renderRecipient() {
                wrapper.innerHTML = "";


                if (
                    mode.value === "all"
                ) {
                    return;
                }


                const label =
                    document.createElement(
                        "label"
                    );

                label.className =
                    "form-label";


                const select =
                    document.createElement(
                        "select"
                    );

                select.className =
                    "form-select";

                select.id =
                    "message-recipient";


                if (
                    mode.value
                    === "selected"
                ) {
                    select.multiple = true;
                    select.size = 6;

                    if (
                        audience.value
                        === "users"
                    ) {
                        label.textContent =
                            "کاربران";

                        users
                            .filter(
                                belongsToOrg
                            )
                            .forEach(item => {
                                const option =
                                    document.createElement(
                                        "option"
                                    );

                                option.value =
                                    item.id;

                                option.textContent =
                                    userName(item);

                                select.appendChild(
                                    option
                                );
                            });

                    } else {
                        label.textContent =
                            "والدین";

                        parents
                            .filter(
                                belongsToOrg
                            )
                            .forEach(item => {
                                const option =
                                    document.createElement(
                                        "option"
                                    );

                                option.value =
                                    item.id;

                                option.textContent =
                                    `${item.name} — ${item.phone}`;

                                select.appendChild(
                                    option
                                );
                            });
                    }

                } else if (
                    mode.value === "group"
                ) {
                    label.textContent =
                        "نقش";

                    groups.forEach(item => {
                        const option =
                            document.createElement(
                                "option"
                            );

                        option.value =
                            item.id;

                        option.textContent =
                            item.name;

                        select.appendChild(
                            option
                        );
                    });

                } else if (
                    mode.value === "program"
                ) {
                    label.textContent =
                        "برنامه";

                    programs
                        .filter(
                            belongsToOrg
                        )
                        .forEach(item => {
                            const option =
                                document.createElement(
                                    "option"
                                );

                            option.value =
                                item.id;

                            option.textContent =
                                item.title;

                            select.appendChild(
                                option
                            );
                        });
                }


                wrapper.appendChild(label);
                wrapper.appendChild(select);
            }


            audience.addEventListener(
                "change",
                renderModes
            );

            mode.addEventListener(
                "change",
                renderRecipient
            );

            organization?.addEventListener(
                "change",
                renderRecipient
            );


            scheduleType.addEventListener(
                "change",
                () => {
                    const type =
                        scheduleType.value;

                    scheduledWrapper
                        .classList.toggle(
                            "d-none",
                            type === "now"
                        );

                    repeatWrapper
                        .classList.toggle(
                            "d-none",
                            ![
                                "daily",
                                "weekly",
                                "monthly",
                            ].includes(type)
                        );
                }
            );


            renderModes();


            document
                .getElementById(
                    "create-message-button"
                )
                .addEventListener(
                    "click",
                    () => {
                        document
                            .getElementById(
                                "message-create-form"
                            )
                            .reset();

                        renderModes();

                        createModal.show();
                    }
                );


            document
                .getElementById(
                    "message-create-form"
                )
                .addEventListener(
                    "submit",
                    async event => {
                        event.preventDefault();


                        const createError =
                            document.getElementById(
                                "message-create-error"
                            );

                        hideError(
                            createError
                        );


                        const recipient =
                            document.getElementById(
                                "message-recipient"
                            );


                        const payload = {
                            operation_id:
                                crypto.randomUUID(),

                            title:
                                document.getElementById(
                                    "message-title"
                                ).value.trim(),

                            body:
                                document.getElementById(
                                    "message-body"
                                ).value.trim(),

                            priority:
                                document.getElementById(
                                    "message-priority"
                                ).value,

                            audience:
                                audience.value,

                            recipient_mode:
                                mode.value,

                            channel_in_app:
                                inApp.checked,

                            channel_bale:
                                bale.checked,

                            schedule_type:
                                scheduleType.value,
                        };


                        if (
                            isSuperuser
                        ) {
                            payload.organization_id =
                                Number(
                                    organization.value
                                );
                        }


                        if (
                            mode.value
                            === "selected"
                        ) {
                            const ids =
                                Array.from(
                                    recipient
                                        .selectedOptions
                                )
                                .map(
                                    item =>
                                        Number(
                                            item.value
                                        )
                                );


                            if (
                                audience.value
                                === "users"
                            ) {
                                payload
                                    .recipient_user_ids =
                                    ids;

                            } else {
                                payload
                                    .recipient_parent_ids =
                                    ids;
                            }
                        }


                        if (
                            mode.value
                            === "group"
                        ) {
                            payload.group_id =
                                Number(
                                    recipient.value
                                );
                        }


                        if (
                            mode.value
                            === "program"
                        ) {
                            payload.program_id =
                                Number(
                                    recipient.value
                                );
                        }


                        if (
                            scheduleType.value
                            !== "now"
                        ) {
                            const value =
                                document.getElementById(
                                    "message-scheduled-at"
                                ).value;

                            payload.scheduled_at =
                                new Date(
                                    value
                                ).toISOString();
                        }


                        if (
                            [
                                "daily",
                                "weekly",
                                "monthly",
                            ].includes(
                                scheduleType.value
                            )
                        ) {
                            const value =
                                document.getElementById(
                                    "message-repeat-until"
                                ).value;

                            if (value) {
                                payload.repeat_until =
                                    new Date(
                                        value
                                    ).toISOString();
                            }
                        }


                        try {
                            await request(
                                urls.messages,
                                {
                                    method:
                                        "POST",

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


                            createModal.hide();

                            currentBox =
                                "sent";

                            document
                                .querySelector(
                                    '[data-box="sent"]'
                                )
                                .click();

                        } catch (error) {
                            showError(
                                createError,
                                error.message
                            );
                        }
                    }
                );
        }


        let searchTimer;

        searchInput.addEventListener(
            "input",
            () => {
                clearTimeout(
                    searchTimer
                );

                searchTimer =
                    setTimeout(
                        loadMessages,
                        300
                    );
            }
        );


        priorityFilter.addEventListener(
            "change",
            loadMessages
        );

        statusFilter.addEventListener(
            "change",
            loadMessages
        );


        Promise.all([
            loadMessages(),
            loadUnread(),
        ]);
    }
);