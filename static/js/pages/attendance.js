document.addEventListener(
    "DOMContentLoaded",
    () => {
        const page =
            document.getElementById(
                "attendance-page"
            );

        if (!page) {
            return;
        }


        const apiUrl =
            page.dataset.apiUrl;

        const programsUrl =
            page.dataset.programsUrl;

        const canChange =
            page.dataset.canChange === "1";

        const fixedSessionId =
            page.dataset.sessionId || "";


        const programFilter =
            document.getElementById(
                "attendance-program"
            );

        const statusFilter =
            document.getElementById(
                "attendance-status"
            );

        const searchInput =
            document.getElementById(
                "attendance-search"
            );

        const body =
            document.getElementById(
                "attendance-body"
            );

        const errorBox =
            document.getElementById(
                "attendance-error"
            );


        function csrfToken() {
            return document.querySelector(
                "[name=csrfmiddlewaretoken]"
            )?.value;
        }


        function showError(message) {
            errorBox.textContent =
                message;

            errorBox.classList.remove(
                "d-none"
            );
        }


        function hideError() {
            errorBox.textContent = "";

            errorBox.classList.add(
                "d-none"
            );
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


        function formatErrors(data) {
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
                    formatErrors(data)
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


                if (
                    Array.isArray(data)
                ) {
                    return data;
                }


                results.push(
                    ...(data.results || [])
                );


                next = data.next;
            }


            return results;
        }


        function formatDateTime(value) {
            return new Date(value)
                .toLocaleString(
                    "fa-IR",
                    {
                        year: "numeric",
                        month: "2-digit",
                        day: "2-digit",
                        hour: "2-digit",
                        minute: "2-digit",
                    }
                );
        }


        async function loadPrograms() {
            if (fixedSessionId) {
                programFilter
                    ?.closest(".col-lg-4")
                    ?.classList.add("d-none");
                return;
            }

            const programs =
                await requestAll(
                    `${programsUrl}?page_size=100`
                );


            programs.forEach(
                (program) => {
                    const option =
                        document.createElement(
                            "option"
                        );

                    option.value =
                        program.id;

                    option.textContent =
                        program.title;

                    programFilter
                        .appendChild(option);
                }
            );
        }


        async function loadAttendance() {
            hideError();


            const params =
                new URLSearchParams();


            if (fixedSessionId) {
                params.set(
                    "session",
                    fixedSessionId
                );
            }

            if (
                !fixedSessionId
                && programFilter.value
            ) {
                params.set(
                    "program",
                    programFilter.value
                );
            }


            if (
                statusFilter.value
            ) {
                params.set(
                    "status",
                    statusFilter.value
                );
            }


            if (
                searchInput.value.trim()
            ) {
                params.set(
                    "search",
                    searchInput
                        .value
                        .trim()
                );
            }


            params.set(
                "ordering",
                "session__starts_at"
            );

            params.set(
                "page_size",
                "100"
            );


            try {
                const rows =
                    await requestAll(
                        `${apiUrl}?${params}`
                    );

                renderAttendance(
                    rows
                );

            } catch (error) {
                showError(
                    error.message
                );
            }
        }


        function renderAttendance(
            rows
        ) {
            body.innerHTML = "";


            if (!rows.length) {
                body.innerHTML = `
                    <tr>
                        <td
                            colspan="6"
                            class="text-center text-secondary py-4"
                        >
                            موردی برای حضور و غیاب وجود ندارد.
                        </td>
                    </tr>
                `;

                return;
            }


            rows.forEach(
                (row) => {
                    const tr =
                        document.createElement(
                            "tr"
                        );


                    const disabled =
                        !canChange
                        || row.session_status
                        === "cancelled";


                    tr.innerHTML = `
                        <td>
                            ${escapeHtml(
                                row.child.name
                            )}
                        </td>

                        <td>
                            ${escapeHtml(
                                row.program_title
                            )}
                        </td>

                        <td>
                            ${formatDateTime(
                                row.starts_at
                            )}
                        </td>

                        <td>
                            ${
                                row.session_status
                                === "cancelled"
                                    ? '<span class="badge text-bg-danger">لغوشده</span>'
                                    : row.session_status
                                    === "completed"
                                        ? '<span class="badge text-bg-success">برگزارشده</span>'
                                        : '<span class="badge text-bg-primary">زمان‌بندی‌شده</span>'
                            }
                        </td>

                        <td>
                            <select
                                class="form-select form-select-sm attendance-status-input"
                                data-id="${row.id}"
                                ${disabled ? "disabled" : ""}
                            >
                                <option
                                    value="unmarked"
                                    ${row.status === "unmarked" ? "selected" : ""}
                                >
                                    ثبت‌نشده
                                </option>

                                <option
                                    value="present"
                                    ${row.status === "present" ? "selected" : ""}
                                >
                                    حاضر
                                </option>

                                <option
                                    value="absent"
                                    ${row.status === "absent" ? "selected" : ""}
                                >
                                    غایب
                                </option>

                                <option
                                    value="makeup"
                                    ${row.status === "makeup" ? "selected" : ""}
                                >
                                    جبرانی
                                </option>
                            </select>
                        </td>

                        <td>
                            <input
                                type="text"
                                class="form-control form-control-sm attendance-note"
                                data-id="${row.id}"
                                value="${escapeHtml(
                                    row.note
                                )}"
                                ${disabled ? "disabled" : ""}
                            >
                        </td>
                    `;


                    body.appendChild(tr);
                }
            );
        }


        async function saveRow(
            element
        ) {
            const row =
                element.closest("tr");

            const statusInput =
                row.querySelector(
                    ".attendance-status-input"
                );

            const noteInput =
                row.querySelector(
                    ".attendance-note"
                );

            const id =
                statusInput.dataset.id;


            statusInput.disabled = true;
            noteInput.disabled = true;


            try {
                await request(
                    `${apiUrl}${id}/`,
                    {
                        method: "PATCH",

                        headers: {
                            "X-CSRFToken":
                                csrfToken(),
                        },

                        body:
                            JSON.stringify({
                                status:
                                    statusInput.value,

                                note:
                                    noteInput
                                        .value
                                        .trim(),
                            }),
                    }
                );

            } catch (error) {
                showError(
                    error.message
                );

            } finally {
                if (canChange) {
                    statusInput.disabled =
                        false;

                    noteInput.disabled =
                        false;
                }
            }
        }


        body.addEventListener(
            "change",
            async (event) => {
                if (
                    event.target.matches(
                        ".attendance-status-input"
                    )
                ) {
                    await saveRow(
                        event.target
                    );
                }
            }
        );


        body.addEventListener(
            "focusout",
            async (event) => {
                if (
                    event.target.matches(
                        ".attendance-note"
                    )
                ) {
                    await saveRow(
                        event.target
                    );
                }
            }
        );


        let searchTimer;


        searchInput.addEventListener(
            "input",
            () => {
                clearTimeout(
                    searchTimer
                );

                searchTimer =
                    setTimeout(
                        loadAttendance,
                        300
                    );
            }
        );


        programFilter.addEventListener(
            "change",
            loadAttendance
        );


        statusFilter.addEventListener(
            "change",
            loadAttendance
        );


        async function init() {
            try {
                await loadPrograms();

                await loadAttendance();

            } catch (error) {
                showError(
                    error.message
                );
            }
        }


        init();
    }
);