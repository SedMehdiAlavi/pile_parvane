document.addEventListener(
    "DOMContentLoaded",
    () => {
        const page =
            document.getElementById(
                "access-requests-page"
            );

        if (!page) return;


        const apiUrl =
            page.dataset.apiUrl;

        const body =
            document.getElementById(
                "access-requests-body"
            );

        const statusFilter =
            document.getElementById(
                "access-request-status"
            );

        const errorBox =
            document.getElementById(
                "access-requests-error"
            );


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


        function errorText(data) {
            if (data.detail) {
                return data.detail;
            }

            return Object.values(data)
                .flat(Infinity)
                .join(" ");
        }


        async function request(
            url,
            options = {},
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
                    errorText(data)
                    || "خطایی رخ داد."
                );
            }

            return data;
        }


        async function requestAll(url) {
            const data =
                await request(url);

            return Array.isArray(data)
                ? data
                : data.results || [];
        }


        async function loadRows() {
            errorBox.classList.add(
                "d-none"
            );

            const params =
                new URLSearchParams({
                    page_size: "100",
                    ordering:
                        "-created_at",
                });


            if (
                statusFilter.value
            ) {
                params.set(
                    "status",
                    statusFilter.value
                );
            }


            try {
                const rows =
                    await requestAll(
                        `${apiUrl}?${params}`
                    );

                renderRows(rows);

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
                            درخواستی وجود ندارد.
                        </td>
                    </tr>
                `;

                return;
            }


            rows.forEach(row => {
                let actions = "";


                if (
                    row.status
                    === "pending_approval"
                ) {
                    actions = `
                        <button
                            class="btn btn-sm btn-success approve-request"
                            data-id="${row.id}"
                        >
                            تأیید
                        </button>

                        <button
                            class="btn btn-sm btn-outline-danger reject-request"
                            data-id="${row.id}"
                        >
                            رد
                        </button>
                    `;
                }


                const tr =
                    document.createElement(
                        "tr"
                    );


                tr.innerHTML = `
                    <td>
                        ${escapeHtml(
                            row.name
                        )}
                    </td>

                    <td>
                        ${escapeHtml(
                            row.username
                        )}
                    </td>

                    <td>
                        ${escapeHtml(
                            row.email
                        )}
                    </td>

                    <td>
                        ${escapeHtml(
                            row.mobile
                        )}
                    </td>

                    <td>
                        ${escapeHtml(
                            row.position || "—"
                        )}
                    </td>

                    <td>
                        ${escapeHtml(
                            row.status_display
                        )}
                    </td>

                    <td>
                        <div class="d-flex gap-2">
                            ${actions}
                        </div>
                    </td>
                `;


                body.appendChild(
                    tr
                );
            });
        }


        body.addEventListener(
            "click",
            async event => {
                const approve =
                    event.target.closest(
                        ".approve-request"
                    );

                const reject =
                    event.target.closest(
                        ".reject-request"
                    );


                try {
                    if (approve) {
                        const role =
                            prompt(
                                "نقش را وارد کنید:\norganization_admin\nscheduler\ncrm_operator\nviewer",
                                "viewer"
                            );

                        if (!role) return;


                        await request(
                            `${apiUrl}${approve.dataset.id}/approve/`,
                            {
                                method:
                                    "POST",

                                headers: {
                                    "X-CSRFToken":
                                        csrfToken(),
                                },

                                body:
                                    JSON.stringify({
                                        role:
                                            role.trim(),

                                        review_note:
                                            "",
                                    }),
                            }
                        );


                        await loadRows();
                    }


                    if (reject) {
                        const reason =
                            prompt(
                                "دلیل رد درخواست:"
                            );

                        if (!reason) {
                            return;
                        }


                        await request(
                            `${apiUrl}${reject.dataset.id}/reject/`,
                            {
                                method:
                                    "POST",

                                headers: {
                                    "X-CSRFToken":
                                        csrfToken(),
                                },

                                body:
                                    JSON.stringify({
                                        review_note:
                                            reason,
                                    }),
                            }
                        );


                        await loadRows();
                    }

                } catch (error) {
                    errorBox.textContent =
                        error.message;

                    errorBox.classList.remove(
                        "d-none"
                    );
                }
            }
        );


        statusFilter.addEventListener(
            "change",
            loadRows
        );


        loadRows();
    }
);