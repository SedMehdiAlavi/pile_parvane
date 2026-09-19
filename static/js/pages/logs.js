document.addEventListener(
    "DOMContentLoaded",
    () => {
        const page =
            document.getElementById(
                "logs-page"
            );

        if (!page) return;


        const urls = {
            audit:
                page.dataset.auditUrl,

            security:
                page.dataset.securityUrl,

            users:
                page.dataset.usersUrl,

            organizations:
                page.dataset.organizationsUrl,
        };


        const isSuperuser =
            page.dataset.isSuperuser === "1";


        let mode = "audit";

        let currentPage = 1;

        let lastResponse = null;

        let currentRows = [];


        const body =
            document.getElementById(
                "logs-body"
            );

        const head =
            document.getElementById(
                "logs-head"
            );

        const typeInput =
            document.getElementById(
                "logs-type"
            );

        const severityInput =
            document.getElementById(
                "logs-severity"
            );

        const severityWrapper =
            document.getElementById(
                "logs-severity-wrapper"
            );

        const userInput =
            document.getElementById(
                "logs-user"
            );

        const organizationInput =
            document.getElementById(
                "logs-organization"
            );

        const errorBox =
            document.getElementById(
                "logs-error"
            );


        const detailModal =
            new bootstrap.Modal(
                document.getElementById(
                    "log-detail-modal"
                )
            );


        function escapeHtml(value) {
            const div =
                document.createElement(
                    "div"
                );

            div.textContent =
                value ?? "";

            return div.innerHTML;
        }


        function formatDate(value) {
            if (!value) return "—";

            return new Date(
                value
            ).toLocaleString(
                "fa-IR"
            );
        }


        async function request(url) {
            const response =
                await fetch(
                    url,
                    {
                        credentials:
                            "same-origin",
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
                    data.detail
                    || "خطایی رخ داد."
                );
            }


            return data;
        }


        async function requestAll(url) {
            let next = url;

            const result = [];


            while (next) {
                const data =
                    await request(next);


                if (Array.isArray(data)) {
                    return data;
                }


                result.push(
                    ...(data.results || [])
                );


                next = data.next;
            }


            return result;
        }


        function loadTypeOptions() {
            if (mode === "audit") {
                typeInput.innerHTML = `
                    <option value="">
                        همه عملیات
                    </option>

                    <option value="create">ایجاد</option>
                    <option value="update">ویرایش</option>
                    <option value="delete">حذف</option>
                    <option value="approve">تأیید</option>
                    <option value="reject">رد</option>
                    <option value="activate">فعال‌سازی</option>
                    <option value="deactivate">غیرفعال‌سازی</option>
                    <option value="override">Override</option>
                    <option value="send">ارسال</option>
                    <option value="other">سایر</option>
                `;

                severityWrapper.classList.add(
                    "d-none"
                );

            } else {
                typeInput.innerHTML = `
                    <option value="">
                        همه رویدادها
                    </option>

                    <option value="login_success">ورود موفق</option>
                    <option value="login_failed">ورود ناموفق</option>
                    <option value="logout">خروج</option>
                    <option value="password_reset_requested">درخواست بازیابی رمز</option>
                    <option value="password_reset_verified">تأیید بازیابی رمز</option>
                    <option value="password_changed">تغییر رمز</option>
                    <option value="email_verified">تأیید ایمیل</option>
                    <option value="access_request_approved">تأیید درخواست دسترسی</option>
                    <option value="access_request_rejected">رد درخواست دسترسی</option>
                    <option value="permission_changed">تغییر دسترسی</option>
                    <option value="account_activated">فعال‌سازی حساب</option>
                    <option value="account_deactivated">غیرفعال‌سازی حساب</option>
                    <option value="rate_limited">محدودسازی</option>
                    <option value="other">سایر</option>
                `;

                severityWrapper.classList.remove(
                    "d-none"
                );
            }
        }


        function renderHeader() {
            if (mode === "audit") {
                head.innerHTML = `
                    <tr>
                        <th>زمان</th>
                        <th>کاربر</th>
                        <th>عملیات</th>
                        <th>رکورد</th>
                        <th>شرح</th>
                        <th>IP</th>
                        <th></th>
                    </tr>
                `;

            } else {
                head.innerHTML = `
                    <tr>
                        <th>زمان</th>
                        <th>کاربر</th>
                        <th>رویداد</th>
                        <th>شدت</th>
                        <th>شناسه</th>
                        <th>IP</th>
                        <th></th>
                    </tr>
                `;
            }
        }


        function buildParams() {
            const params =
                new URLSearchParams({
                    page:
                        currentPage,

                    page_size:
                        20,
                });


            if (
                isSuperuser
                && organizationInput?.value
            ) {
                params.set(
                    "organization",
                    organizationInput.value
                );
            }


            if (userInput.value) {
                params.set(
                    "actor",
                    userInput.value
                );
            }


            if (typeInput.value) {
                params.set(
                    mode === "audit"
                        ? "action"
                        : "event_type",

                    typeInput.value
                );
            }


            if (
                mode === "security"
                && severityInput.value
            ) {
                params.set(
                    "severity",
                    severityInput.value
                );
            }


            const dateFrom =
                document.getElementById(
                    "logs-date-from"
                ).value;

            const dateTo =
                document.getElementById(
                    "logs-date-to"
                ).value;

            const ip =
                document.getElementById(
                    "logs-ip"
                ).value.trim();

            const search =
                document.getElementById(
                    "logs-search"
                ).value.trim();


            if (dateFrom) {
                params.set(
                    "date_from",
                    dateFrom
                );
            }


            if (dateTo) {
                params.set(
                    "date_to",
                    dateTo
                );
            }


            if (ip) {
                params.set(
                    "ip",
                    ip
                );
            }


            if (search) {
                params.set(
                    "q",
                    search
                );
            }


            return params;
        }


        async function loadLogs() {
            errorBox.classList.add(
                "d-none"
            );


            try {
                const baseUrl =
                    mode === "audit"
                        ? urls.audit
                        : urls.security;


                const data =
                    await request(
                        `${baseUrl}?${buildParams()}`
                    );


                lastResponse = data;

                currentRows =
                    data.results || data;


                renderRows(
                    currentRows
                );

                updatePagination();

            } catch (error) {
                errorBox.textContent =
                    error.message;

                errorBox.classList.remove(
                    "d-none"
                );
            }
        }


        function renderRows(rows) {
            body.innerHTML = "";


            if (!rows.length) {
                body.innerHTML = `
                    <tr>
                        <td
                            colspan="7"
                            class="text-center text-secondary py-4"
                        >
                            لاگی پیدا نشد.
                        </td>
                    </tr>
                `;

                return;
            }


            rows.forEach(
                (row, index) => {
                    const tr =
                        document.createElement(
                            "tr"
                        );


                    if (mode === "audit") {
                        tr.innerHTML = `
                            <td>
                                ${formatDate(
                                    row.created_at
                                )}
                            </td>

                            <td>
                                ${escapeHtml(
                                    row.actor_name
                                )}
                            </td>

                            <td>
                                ${escapeHtml(
                                    row.action_display
                                )}
                            </td>

                            <td>
                                <div>
                                    ${escapeHtml(
                                        row.object_repr
                                        || "—"
                                    )}
                                </div>

                                <div class="small text-secondary">
                                    ${escapeHtml(
                                        `${row.app_label}.${row.model_name} #${row.object_id}`
                                    )}
                                </div>
                            </td>

                            <td>
                                ${escapeHtml(
                                    row.message || "—"
                                )}
                            </td>

                            <td>
                                ${escapeHtml(
                                    row.ip_address || "—"
                                )}
                            </td>

                            <td>
                                <button
                                    class="btn btn-sm btn-outline-secondary log-detail"
                                    data-index="${index}"
                                >
                                    جزئیات
                                </button>
                            </td>
                        `;

                    } else {
                        tr.innerHTML = `
                            <td>
                                ${formatDate(
                                    row.created_at
                                )}
                            </td>

                            <td>
                                ${escapeHtml(
                                    row.actor_name
                                )}
                            </td>

                            <td>
                                ${escapeHtml(
                                    row.event_type_display
                                )}
                            </td>

                            <td>
                                <span class="badge ${
                                    row.severity === "critical"
                                        ? "text-bg-danger"
                                        : row.severity === "warning"
                                            ? "text-bg-warning"
                                            : "text-bg-secondary"
                                }">
                                    ${escapeHtml(
                                        row.severity_display
                                    )}
                                </span>
                            </td>

                            <td>
                                ${escapeHtml(
                                    row.identifier || "—"
                                )}
                            </td>

                            <td>
                                ${escapeHtml(
                                    row.ip_address || "—"
                                )}
                            </td>

                            <td>
                                <button
                                    class="btn btn-sm btn-outline-secondary log-detail"
                                    data-index="${index}"
                                >
                                    جزئیات
                                </button>
                            </td>
                        `;
                    }


                    body.appendChild(
                        tr
                    );
                }
            );
        }


        function updatePagination() {
            const prev =
                document.getElementById(
                    "logs-prev"
                );

            const next =
                document.getElementById(
                    "logs-next"
                );

            const count =
                document.getElementById(
                    "logs-count"
                );


            prev.disabled =
                !lastResponse?.previous;

            next.disabled =
                !lastResponse?.next;


            count.textContent =
                lastResponse?.count != null
                    ? `${lastResponse.count} رکورد`
                    : "";
        }


        async function loadUsers() {
            const users =
                await requestAll(
                    `${urls.users}?page_size=100`
                );


            userInput.innerHTML = `
                <option value="">
                    همه کاربران
                </option>

                ${
                    users.map(
                        user => `
                            <option value="${user.id}">
                                ${escapeHtml(
                                    [
                                        user.first_name,
                                        user.last_name,
                                    ]
                                        .filter(Boolean)
                                        .join(" ")
                                    || user.username
                                )}
                            </option>
                        `
                    ).join("")
                }
            `;
        }


        async function loadOrganizations() {
            if (
                !isSuperuser
                || !urls.organizations
            ) {
                return;
            }


            const organizations =
                await requestAll(
                    `${urls.organizations}?page_size=100`
                );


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


        document.getElementById(
            "logs-filter-button"
        ).addEventListener(
            "click",
            () => {
                currentPage = 1;
                loadLogs();
            }
        );


        document.getElementById(
            "logs-reset-button"
        ).addEventListener(
            "click",
            () => {
                document.querySelectorAll(
                    "#logs-page input"
                ).forEach(
                    input => {
                        input.value = "";
                    }
                );

                document.querySelectorAll(
                    "#logs-page select"
                ).forEach(
                    select => {
                        select.selectedIndex =
                            0;
                    }
                );


                loadTypeOptions();

                currentPage = 1;

                loadLogs();
            }
        );


        document.getElementById(
            "logs-prev"
        ).addEventListener(
            "click",
            () => {
                if (currentPage > 1) {
                    currentPage -= 1;
                    loadLogs();
                }
            }
        );


        document.getElementById(
            "logs-next"
        ).addEventListener(
            "click",
            () => {
                currentPage += 1;
                loadLogs();
            }
        );


        document.getElementById(
            "audit-tab"
        )?.addEventListener(
            "click",
            event => {
                mode = "audit";

                document.getElementById(
                    "security-tab"
                )?.classList.remove(
                    "active"
                );

                event.target.classList.add(
                    "active"
                );

                currentPage = 1;

                loadTypeOptions();
                renderHeader();
                loadLogs();
            }
        );


        document.getElementById(
            "security-tab"
        )?.addEventListener(
            "click",
            event => {
                mode = "security";

                document.getElementById(
                    "audit-tab"
                )?.classList.remove(
                    "active"
                );

                event.target.classList.add(
                    "active"
                );

                currentPage = 1;

                loadTypeOptions();
                renderHeader();
                loadLogs();
            }
        );


        body.addEventListener(
            "click",
            event => {
                const button =
                    event.target.closest(
                        ".log-detail"
                    );

                if (!button) {
                    return;
                }


                const row =
                    currentRows[
                        Number(
                            button.dataset.index
                        )
                    ];


                document.getElementById(
                    "log-detail-content"
                ).textContent =
                    JSON.stringify(
                        row,
                        null,
                        2
                    );


                detailModal.show();
            }
        );


        async function init() {
            try {
                await Promise.all([
                    loadUsers(),
                    loadOrganizations(),
                ]);

                loadTypeOptions();
                renderHeader();

                await loadLogs();

            } catch (error) {
                errorBox.textContent =
                    error.message;

                errorBox.classList.remove(
                    "d-none"
                );
            }
        }


        init();
    }
);