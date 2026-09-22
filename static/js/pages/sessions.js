document.addEventListener("DOMContentLoaded", () => {
    const page = document.getElementById(
        "sessions-page"
    );

    if (!page) {
        return;
    }

    const apiUrl = page.dataset.apiUrl;
    const programsUrl = page.dataset.programsUrl;
    const roomsUrl = page.dataset.roomsUrl;

    const canChange =
        page.dataset.canChange === "1";

    const canOverride =
        page.dataset.canOverride === "1";


    const tableBody = document.getElementById(
        "sessions-table-body"
    );

    const programFilter = document.getElementById(
        "session-program-filter"
    );

    const roomFilter = document.getElementById(
        "session-room-filter"
    );

    const statusFilter = document.getElementById(
        "session-status-filter"
    );

    const dateFrom = document.getElementById(
        "session-date-from"
    );

    const dateTo = document.getElementById(
        "session-date-to"
    );

    const pageError = document.getElementById(
        "sessions-error"
    );


    const modalElement = document.getElementById(
        "reschedule-modal"
    );

    const modal = modalElement
        ? new bootstrap.Modal(modalElement)
        : null;

    const form = document.getElementById(
        "reschedule-form"
    );

    const sessionIdInput = document.getElementById(
        "reschedule-session-id"
    );

    const roomInput = document.getElementById(
        "reschedule-room"
    );

    const startInput = document.getElementById(
        "reschedule-start"
    );

    const endInput = document.getElementById(
        "reschedule-end"
    );

    const previewBox = document.getElementById(
        "reschedule-preview"
    );

    const previewStatus = document.getElementById(
        "reschedule-preview-status"
    );

    const conflictsBox = document.getElementById(
        "reschedule-conflicts"
    );

    const overrideWrapper = document.getElementById(
        "reschedule-override-wrapper"
    );

    const allowOverride = document.getElementById(
        "reschedule-allow-override"
    );

    const overrideReason = document.getElementById(
        "reschedule-override-reason"
    );

    const formError = document.getElementById(
        "reschedule-error"
    );

    const previewButton = document.getElementById(
        "preview-reschedule-button"
    );

    const suggestButton = document.getElementById(
        "suggest-reschedule-button"
    );

    const suggestionsBox = document.getElementById(
        "reschedule-suggestions"
    );


    let rooms = [];


    function csrfToken() {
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
            const error = new Error(
                formatErrors(data) ||
                "خطایی رخ داد."
            );

            error.status = response.status;
            error.data = data;

            throw error;
        }

        return data;
    }


    function toLocalInput(value) {
        const date = new Date(value);

        const offset =
            date.getTimezoneOffset();

        const local = new Date(
            date.getTime() -
            offset * 60000
        );

        return local
            .toISOString()
            .slice(0, 16);
    }


    function toIso(value) {
        return new Date(value).toISOString();
    }


    function formatDateTime(value) {
        return new Date(value)
            .toLocaleString("fa-IR");
    }


    async function loadFilters() {
        const [
            programsData,
            roomsData,
        ] = await Promise.all([
            request(
                `${programsUrl}?page_size=100`
            ),

            request(
                `${roomsUrl}?page_size=100`
            ),
        ]);


        programFilter.innerHTML = `
            <option value="">
                همه برنامه‌ها
            </option>
        `;

        programsData.results.forEach(
            (program) => {
                const option =
                    document.createElement(
                        "option"
                    );

                option.value = program.id;
                option.textContent =
                    program.title;

                programFilter.appendChild(
                    option
                );
            }
        );


        rooms = roomsData.results;

        roomFilter.innerHTML = `
            <option value="">
                همه اتاق‌ها
            </option>
        `;

        rooms.forEach((room) => {
            const option =
                document.createElement(
                    "option"
                );

            option.value = room.id;
            option.textContent =
                room.title;

            roomFilter.appendChild(option);
        });
    }


    async function loadSessions() {
        hideError(pageError);

        const params =
            new URLSearchParams();

        if (programFilter.value) {
            params.set(
                "program",
                programFilter.value
            );
        }

        if (roomFilter.value) {
            params.set(
                "room",
                roomFilter.value
            );
        }

        if (statusFilter.value) {
            params.set(
                "status",
                statusFilter.value
            );
        }


        if (dateFrom.value) {
            const start = new Date(
                `${dateFrom.value}T00:00:00`
            );

            params.set(
                "starts_after",
                start.toISOString()
            );
        }


        if (dateTo.value) {
            const end = new Date(
                `${dateTo.value}T23:59:59`
            );

            params.set(
                "starts_before",
                end.toISOString()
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

            renderSessions(
                data.results
            );

        } catch (error) {
            showError(
                pageError,
                error.message
            );
        }
    }


    function renderSessions(sessions) {
        tableBody.innerHTML = "";

        if (!sessions.length) {
            tableBody.innerHTML = `
                <tr>
                    <td
                        colspan="7"
                        class="text-center text-secondary py-4"
                    >
                        جلسه‌ای پیدا نشد.
                    </td>
                </tr>
            `;

            return;
        }


        sessions.forEach((session) => {
            const row =
                document.createElement(
                    "tr"
                );


            let actions = "";

            if (
                page.dataset.canViewInstructors === "1"
            ) {
                actions += `
                    <button
                        type="button"
                        class="btn btn-sm btn-outline-secondary manage-session-instructors"
                        data-id="${session.id}"
                        data-program="${session.program.id}"
                        data-status="${session.status}"
                    >
                        مربیان
                    </button>
                `;
            }

            if (
                canChange &&
                session.status === "scheduled"
            ) {
                actions = `
                    <button
                        type="button"
                        class="btn btn-sm btn-outline-primary reschedule-session"
                        data-id="${session.id}"
                    >
                        تغییر زمان
                    </button>

                    <button
                        type="button"
                        class="btn btn-sm btn-outline-success complete-session"
                        data-id="${session.id}"
                    >
                        برگزار شد
                    </button>

                    <button
                        type="button"
                        class="btn btn-sm btn-outline-danger cancel-session"
                        data-id="${session.id}"
                    >
                        لغو
                    </button>
                `;
            }


            row.innerHTML = `
                <td>
                    ${escapeHtml(
                        session.program.title
                    )}
                </td>

                <td>
                    ${escapeHtml(
                        session.room.title
                    )}
                </td>

                <td>
                    ${formatDateTime(
                        session.starts_at
                    )}
                </td>

                <td>
                    ${formatDateTime(
                        session.ends_at
                    )}
                </td>

                <td>
                    <span class="badge text-bg-secondary">
                        ${escapeHtml(
                            session.status_display
                        )}
                    </span>
                </td>

                <td>
                    ${
                        session.is_conflict_overridden
                            ? '<span class="badge text-bg-warning">Override شده</span>'
                            : "—"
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


    async function openReschedule(
        sessionId
    ) {
        hideError(formError);

        previewBox.classList.add(
            "d-none"
        );

        suggestionsBox?.classList.add(
            "d-none"
        );
        if (suggestionsBox) {
            suggestionsBox.innerHTML = "";
        }

        overrideWrapper?.classList.add(
            "d-none"
        );

        if (allowOverride) {
            allowOverride.checked = false;
        }

        if (overrideReason) {
            overrideReason.value = "";
        }


        const session = await request(
            `${apiUrl}${sessionId}/`
        );

        const program = await request(
            `${programsUrl}${session.program.id}/`
        );


        sessionIdInput.value =
            session.id;

        startInput.value =
            toLocalInput(
                session.starts_at
            );

        endInput.value =
            toLocalInput(
                session.ends_at
            );


        const availableRooms =
            rooms.filter((room) => {
                if (
                    !room.organization
                ) {
                    return true;
                }

                return (
                    String(
                        room.organization.id
                    ) ===
                    String(
                        program.organization.id
                    )
                );
            });


        roomInput.innerHTML = "";

        availableRooms.forEach(
            (room) => {
                const option =
                    document.createElement(
                        "option"
                    );

                option.value = room.id;
                option.textContent =
                    room.title;

                roomInput.appendChild(
                    option
                );
            }
        );


        roomInput.value =
            session.room.id;

        modal.show();
    }


    function schedulePayload() {
        return {
            room_id:
                Number(
                    roomInput.value
                ),

            starts_at:
                toIso(
                    startInput.value
                ),

            ends_at:
                toIso(
                    endInput.value
                ),
        };
    }


    async function previewReschedule() {
        hideError(formError);

        const sessionId =
            sessionIdInput.value;

        try {
            const data = await request(
                `${apiUrl}${sessionId}/preview-reschedule/`,
                {
                    method: "POST",

                    headers: {
                        "X-CSRFToken":
                            csrfToken(),
                    },

                    body: JSON.stringify(
                        schedulePayload()
                    ),
                }
            );


            previewBox.classList.remove(
                "d-none"
            );

            conflictsBox.innerHTML = "";


            if (!data.has_conflicts) {
                previewStatus.textContent =
                    "بدون تداخل";

                overrideWrapper?.classList.add(
                    "d-none"
                );

                return;
            }


            const hasHardConflict = data.conflicts.some(
                conflict => conflict.overridable === false
            );

            previewStatus.textContent =
                hasHardConflict
                    ? "تداخل مسدودکننده"
                    : "دارای تداخل";


            const list =
                document.createElement(
                    "ul"
                );

            list.className =
                "mb-0";


            data.conflicts.forEach(
                (conflict) => {
                    const item =
                        document.createElement(
                            "li"
                        );

                    const resource =
                        conflict.resource_name
                        || conflict.note
                        || conflict.type
                        || "منبع";
                    const ref = conflict.conflicting_session_id
                        ? ` - جلسه ${conflict.conflicting_session_id}`
                        : "";
                    item.textContent = `${resource}${ref}`;

                    list.appendChild(item);
                }
            );


            conflictsBox.appendChild(
                list
            );


            if (canOverride && !hasHardConflict) {
                overrideWrapper?.classList.remove(
                    "d-none"
                );
            } else {
                overrideWrapper?.classList.add(
                    "d-none"
                );
            }

        } catch (error) {
            showError(
                formError,
                error.message
            );
        }
    }


    async function suggestReschedule() {
        hideError(formError);
        const sessionId = sessionIdInput.value;

        if (!sessionId || !suggestionsBox) {
            return;
        }

        suggestButton.disabled = true;

        try {
            const data = await request(
                `${apiUrl}${sessionId}/suggest-reschedule/`,
                {
                    method: "POST",
                    headers: {
                        "X-CSRFToken": csrfToken(),
                    },
                    body: JSON.stringify({
                        days_ahead: 30,
                        max_results: 8,
                        interval_minutes: 30,
                    }),
                }
            );

            suggestionsBox.classList.remove("d-none");

            if (!data.suggestions?.length) {
                suggestionsBox.innerHTML =
                    '<div class="text-secondary">زمان آزاد مناسبی پیدا نشد.</div>';
                return;
            }

            suggestionsBox.innerHTML = `
                <div class="fw-semibold mb-2">زمان‌های پیشنهادی بدون تداخل</div>
                <div class="d-flex gap-2 flex-wrap">
                    ${data.suggestions.map((item, index) => `
                        <button
                            type="button"
                            class="btn btn-sm btn-outline-success use-reschedule-suggestion"
                            data-index="${index}"
                        >
                            ${escapeHtml(item.room.title)} — ${formatDateTime(item.starts_at)}
                        </button>
                    `).join("")}
                </div>
            `;

            suggestionsBox.querySelectorAll(
                ".use-reschedule-suggestion"
            ).forEach(button => {
                button.addEventListener("click", () => {
                    const item = data.suggestions[Number(button.dataset.index)];
                    roomInput.value = item.room.id;
                    startInput.value = toLocalInput(item.starts_at);
                    endInput.value = toLocalInput(item.ends_at);
                    previewBox.classList.add("d-none");
                    overrideWrapper?.classList.add("d-none");
                });
            });
        } catch (error) {
            showError(formError, error.message);
        } finally {
            suggestButton.disabled = false;
        }
    }

    suggestButton?.addEventListener(
        "click",
        suggestReschedule
    );

    previewButton?.addEventListener(
        "click",
        previewReschedule
    );


    form?.addEventListener(
        "submit",
        async (event) => {
            event.preventDefault();

            hideError(formError);

            const payload =
                schedulePayload();

            payload.allow_override =
                allowOverride?.checked ||
                false;

            payload.override_reason =
                overrideReason?.value
                    .trim() || "";


            try {
                await request(
                    `${apiUrl}${sessionIdInput.value}/reschedule/`,
                    {
                        method: "POST",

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

                await loadSessions();

            } catch (error) {
                if (
                    error.status === 409
                ) {
                    showError(
                        formError,
                        "زمان انتخاب‌شده دارای تداخل است."
                    );

                    const hardConflict = (error.data?.conflicts || [])
                        .some(conflict => conflict.overridable === false);

                    if (canOverride && !hardConflict) {
                        overrideWrapper
                            ?.classList
                            .remove("d-none");
                    } else {
                        overrideWrapper
                            ?.classList
                            .add("d-none");
                    }

                    return;
                }

                showError(
                    formError,
                    error.message
                );
            }
        }
    );


    tableBody.addEventListener(
        "click",
        async (event) => {

            const rescheduleButton =
                event.target.closest(
                    ".reschedule-session"
                );

            const cancelButton =
                event.target.closest(
                    ".cancel-session"
                );

            const completeButton =
                event.target.closest(
                    ".complete-session"
                );


            if (rescheduleButton) {
                try {
                    await openReschedule(
                        rescheduleButton.dataset.id
                    );

                } catch (error) {
                    showError(
                        pageError,
                        error.message
                    );
                }

                return;
            }


            if (cancelButton) {
                if (
                    !confirm(
                        "این جلسه لغو شود؟"
                    )
                ) {
                    return;
                }

                try {
                    await request(
                        `${apiUrl}${cancelButton.dataset.id}/cancel/`,
                        {
                            method: "POST",

                            headers: {
                                "X-CSRFToken":
                                    csrfToken(),
                            },
                        }
                    );

                    await loadSessions();

                } catch (error) {
                    showError(
                        pageError,
                        error.message
                    );
                }

                return;
            }


            if (completeButton) {
                if (
                    !confirm(
                        "جلسه به عنوان برگزارشده ثبت شود؟"
                    )
                ) {
                    return;
                }

                try {
                    await request(
                        `${apiUrl}${completeButton.dataset.id}/complete/`,
                        {
                            method: "POST",

                            headers: {
                                "X-CSRFToken":
                                    csrfToken(),
                            },
                        }
                    );

                    await loadSessions();

                } catch (error) {
                    showError(
                        pageError,
                        error.message
                    );
                }
            }
        }
    );


    [
        programFilter,
        roomFilter,
        statusFilter,
        dateFrom,
        dateTo,
    ].forEach((element) => {
        element.addEventListener(
            "change",
            loadSessions
        );
    });


    async function init() {
        try {
            await loadFilters();
            await loadSessions();

        } catch (error) {
            showError(
                pageError,
                error.message
            );
        }
    }


    init();
});