document.addEventListener("DOMContentLoaded", () => {
    const page =
        document.getElementById(
            "disruptions-page"
        );

    if (!page) return;


    const urls = {
        disruptions:
            page.dataset.disruptionsUrl,

        sessions:
            page.dataset.sessionsUrl,

        rooms:
            page.dataset.roomsUrl,

        instructors:
            page.dataset.instructorsUrl,

        users:
            page.dataset.usersUrl,

        organizations:
            page.dataset.organizationsUrl,
    };


    const isSuperuser =
        page.dataset.isSuperuser === "1";

    const canChange =
        page.dataset.canChange === "1";

    const canChangeSession =
        page.dataset.canChangeSession === "1";

    const canOverride =
        page.dataset.canOverride === "1";


    let organizations = [];
    let rooms = [];
    let instructors = [];
    let users = [];
    let scheduledSessions = [];

    let currentDisruption = null;


    const body =
        document.getElementById(
            "disruptions-body"
        );

    const errorBox =
        document.getElementById(
            "disruptions-error"
        );


    const organizationFilter =
        document.getElementById(
            "disruption-organization-filter"
        );

    const statusFilter =
        document.getElementById(
            "disruption-status-filter"
        );

    const typeFilter =
        document.getElementById(
            "disruption-type-filter"
        );


    const disruptionModal =
        new bootstrap.Modal(
            document.getElementById(
                "disruption-modal"
            )
        );

    const sessionsModal =
        new bootstrap.Modal(
            document.getElementById(
                "affected-sessions-modal"
            )
        );

    const makeupModal =
        new bootstrap.Modal(
            document.getElementById(
                "makeup-modal"
            )
        );


    const organizationInput =
        document.getElementById(
            "disruption-organization"
        );

    const scopeInput =
        document.getElementById(
            "disruption-scope"
        );

    const sessionsInput =
        document.getElementById(
            "disruption-sessions"
        );

    const startInput =
        document.getElementById(
            "disruption-start"
        );

    const endInput =
        document.getElementById(
            "disruption-end"
        );

    const roomsInput =
        document.getElementById(
            "disruption-rooms"
        );

    const instructorsInput =
        document.getElementById(
            "disruption-instructors"
        );

    const followUpInput =
        document.getElementById(
            "disruption-follow-up"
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
        options = {}
    ) {
        const response =
            await fetch(url, {
                credentials:
                    "same-origin",

                ...options,

                headers: {
                    "Content-Type":
                        "application/json",

                    ...options.headers,
                },
            });


        if (response.status === 204) {
            return null;
        }


        let data = {};

        try {
            data =
                await response.json();
        } catch {
        }


        if (!response.ok) {
            const error =
                new Error(
                    errorText(data)
                    || "خطایی رخ داد."
                );

            error.status =
                response.status;

            error.data = data;

            throw error;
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
        if (!value) return "—";

        return new Date(value)
            .toLocaleString(
                "fa-IR"
            );
    }


    function selectedIds(select) {
        return Array.from(
            select.selectedOptions
        ).map(
            item =>
                Number(item.value)
        );
    }


    function userName(user) {
        return [
            user.first_name,
            user.last_name,
        ]
            .filter(Boolean)
            .join(" ")
            || user.username;
    }


    function selectedOrganization() {
        if (!isSuperuser) {
            return null;
        }

        return (
            organizationInput.value
            || organizationFilter?.value
        );
    }


    async function loadInitialData() {
        const calls = [
            requestAll(
                `${urls.rooms}?page_size=100`
            ),

            requestAll(
                `${urls.instructors}?page_size=100&is_active=true&membership_active=true`
            ),

            requestAll(
                `${urls.users}?page_size=100`
            ),
        ];


        if (urls.organizations) {
            calls.push(
                requestAll(
                    `${urls.organizations}?page_size=100`
                )
            );
        }


        const result =
            await Promise.all(calls);


        rooms = result[0];
        instructors = result[1];
        users = result[2];

        if (
            urls.organizations
        ) {
            organizations =
                result[3];
        }


        renderOrganizations();
    }


    function renderOrganizations() {
        if (!isSuperuser) {
            return;
        }


        const options =
            organizations.map(
                item => `
                    <option value="${item.id}">
                        ${escapeHtml(
                            item.name
                        )}
                    </option>
                `
            ).join("");


        organizationFilter
            .insertAdjacentHTML(
                "beforeend",
                options
            );


        organizationInput.innerHTML = `
            <option value="">
                انتخاب مجموعه
            </option>
            ${options}
        `;
    }


    function filterByOrganization(
        rows,
        organizationId
    ) {
        if (!organizationId) {
            return rows;
        }

        return rows.filter(item => {
            const orgId =
                item.organization?.id
                ?? item.organization_id;

            return (
                Number(orgId)
                === Number(
                    organizationId
                )
            );
        });
    }


    async function loadFormData() {
        const organizationId =
            isSuperuser
                ? organizationInput.value
                : null;


        let instructorsForOrg =
            instructors;


        if (
            isSuperuser
            && organizationId
        ) {
            instructorsForOrg =
                await requestAll(
                    `${urls.instructors}?organization=${organizationId}&is_active=true&membership_active=true&page_size=100`
                );
        }


        const roomsForOrg =
            filterByOrganization(
                rooms,
                organizationId
            );


        const usersForOrg =
            filterByOrganization(
                users,
                organizationId
            );


        roomsInput.innerHTML =
            roomsForOrg.map(
                item => `
                    <option value="${item.id}">
                        ${escapeHtml(
                            item.title
                        )}
                    </option>
                `
            ).join("");


        instructorsInput.innerHTML =
            instructorsForOrg.map(
                item => `
                    <option value="${item.id}">
                        ${escapeHtml(
                            item.full_name
                        )}
                    </option>
                `
            ).join("");


        followUpInput.innerHTML = `
            <option value="">
                بدون انتخاب
            </option>
            ${
                usersForOrg.map(
                    item => `
                        <option value="${item.id}">
                            ${escapeHtml(
                                userName(item)
                            )}
                        </option>
                    `
                ).join("")
            }
        `;


        const params =
            new URLSearchParams({
                status: "scheduled",
                page_size: "100",
                ordering: "starts_at",
            });


        if (
            isSuperuser
            && organizationId
        ) {
            params.set(
                "organization",
                organizationId
            );
        }


        scheduledSessions =
            await requestAll(
                `${urls.sessions}?${params}`
            );


        sessionsInput.innerHTML =
            scheduledSessions.map(
                item => `
                    <option value="${item.id}">
                        ${escapeHtml(
                            item.program.title
                        )}
                        |
                        ${formatDate(
                            item.starts_at
                        )}
                        |
                        ${escapeHtml(
                            item.room.title
                        )}
                    </option>
                `
            ).join("");
    }


    async function loadRows() {
        hideError(errorBox);

        const params =
            new URLSearchParams({
                page_size: "100",
                ordering: "-starts_at",
            });


        if (
            organizationFilter?.value
        ) {
            params.set(
                "organization",
                organizationFilter.value
            );
        }


        if (statusFilter.value) {
            params.set(
                "status",
                statusFilter.value
            );
        }


        if (typeFilter.value) {
            params.set(
                "disruption_type",
                typeFilter.value
            );
        }


        try {
            const rows =
                await requestAll(
                    `${urls.disruptions}?${params}`
                );

            renderRows(rows);

        } catch (error) {
            showError(
                errorBox,
                error.message
            );
        }
    }


    function renderRows(rows) {
        body.innerHTML = "";


        if (!rows.length) {
            body.innerHTML = `
                <tr>
                    <td
                        colspan="${isSuperuser ? 8 : 7}"
                        class="text-center text-secondary py-4"
                    >
                        اختلالی ثبت نشده است.
                    </td>
                </tr>
            `;

            return;
        }


        rows.forEach(item => {
            const tr =
                document.createElement(
                    "tr"
                );


            let actions = `
                <button
                    class="btn btn-sm btn-outline-primary disruption-sessions"
                    data-id="${item.id}"
                >
                    جلسات
                </button>
            `;


            if (
                canChange
                && item.status === "active"
                && item.pending_makeup_count === 0
            ) {
                actions += `
                    <button
                        class="btn btn-sm btn-outline-success resolve-disruption"
                        data-id="${item.id}"
                    >
                        بستن
                    </button>
                `;
            }


            tr.innerHTML = `
                ${
                    isSuperuser
                        ? `
                            <td>
                                ${escapeHtml(
                                    item.organization.name
                                )}
                            </td>
                        `
                        : ""
                }

                <td>
                    ${escapeHtml(
                        item.disruption_type_display
                    )}
                </td>

                <td>
                    ${formatDate(
                        item.starts_at
                    )}
                    <br>
                    <span class="text-secondary small">
                        تا
                        ${formatDate(
                            item.ends_at
                        )}
                    </span>
                </td>

                <td>
                    ${escapeHtml(
                        item.reason
                    )}
                </td>

                <td>
                    ${item.affected_sessions_count}
                </td>

                <td>
                    ${item.pending_makeup_count}
                </td>

                <td>
                    <span class="badge ${
                        item.status === "active"
                            ? "text-bg-warning"
                            : "text-bg-success"
                    }">
                        ${escapeHtml(
                            item.status_display
                        )}
                    </span>
                </td>

                <td>
                    <div class="d-flex gap-2">
                        ${actions}
                    </div>
                </td>
            `;


            body.appendChild(tr);
        });
    }


    function toggleScope() {
        const sessionSection =
            document.getElementById(
                "disruption-session-section"
            );

        const rangeSection =
            document.getElementById(
                "disruption-range-section"
            );


        const sessionMode =
            scopeInput.value
            === "session";


        sessionSection.classList.toggle(
            "d-none",
            !sessionMode
        );

        rangeSection.classList.toggle(
            "d-none",
            sessionMode
        );
    }


    scopeInput.addEventListener(
        "change",
        toggleScope
    );


    sessionsInput.addEventListener(
        "change",
        () => {
            const ids =
                selectedIds(
                    sessionsInput
                );


            const selected =
                scheduledSessions.filter(
                    item =>
                        ids.includes(
                            item.id
                        )
                );


            if (!selected.length) {
                return;
            }


            const starts =
                selected.map(
                    item =>
                        new Date(
                            item.starts_at
                        )
                );


            const ends =
                selected.map(
                    item =>
                        new Date(
                            item.ends_at
                        )
                );


            const min =
                new Date(
                    Math.min(
                        ...starts
                    )
                );


            const max =
                new Date(
                    Math.max(
                        ...ends
                    )
                );


            startInput.value =
                toLocalInput(min);

            endInput.value =
                toLocalInput(max);
        }
    );


    function toLocalInput(date) {
        const local =
            new Date(
                date.getTime()
                - date.getTimezoneOffset()
                * 60000
            );

        return local
            .toISOString()
            .slice(0, 16);
    }


    document.getElementById(
        "create-disruption-button"
    )?.addEventListener(
        "click",
        async () => {
            document.getElementById(
                "disruption-form"
            ).reset();

            hideError(
                document.getElementById(
                    "disruption-form-error"
                )
            );

            toggleScope();

            try {
                await loadFormData();

                disruptionModal.show();

            } catch (error) {
                showError(
                    errorBox,
                    error.message
                );
            }
        }
    );


    organizationInput
        ?.addEventListener(
            "change",
            loadFormData
        );


    document.getElementById(
        "disruption-form"
    ).addEventListener(
        "submit",
        async event => {
            event.preventDefault();


            const formError =
                document.getElementById(
                    "disruption-form-error"
                );

            hideError(formError);


            const payload = {
                disruption_type:
                    document.getElementById(
                        "disruption-type"
                    ).value,

                scope:
                    scopeInput.value,

                starts_at:
                    new Date(
                        startInput.value
                    ).toISOString(),

                ends_at:
                    new Date(
                        endInput.value
                    ).toISOString(),

                reason:
                    document.getElementById(
                        "disruption-reason"
                    ).value.trim(),

                affects_all:
                    document.getElementById(
                        "disruption-affects-all"
                    ).checked,

                room_ids:
                    selectedIds(
                        roomsInput
                    ),

                instructor_ids:
                    selectedIds(
                        instructorsInput
                    ),

                session_ids:
                    selectedIds(
                        sessionsInput
                    ),
            };


            if (
                followUpInput.value
            ) {
                payload.follow_up_by_id =
                    Number(
                        followUpInput.value
                    );
            }


            if (
                isSuperuser
            ) {
                payload.organization_id =
                    Number(
                        organizationInput.value
                    );
            }


            try {
                await request(
                    urls.disruptions,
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


                disruptionModal.hide();

                await loadRows();

            } catch (error) {
                showError(
                    formError,
                    error.message
                );
            }
        }
    );


    async function openSessions(
        disruptionId
    ) {
        const error =
            document.getElementById(
                "affected-sessions-error"
            );

        hideError(error);


        currentDisruption =
            await request(
                `${urls.disruptions}${disruptionId}/`
            );


        const sessions =
            await requestAll(
                `${urls.sessions}?disruption=${disruptionId}&page_size=100&ordering=starts_at`
            );


        renderAffectedSessions(
            sessions
        );

        sessionsModal.show();
    }


    function renderAffectedSessions(
        sessions
    ) {
        const target =
            document.getElementById(
                "affected-sessions-body"
            );

        target.innerHTML = "";


        if (!sessions.length) {
            target.innerHTML = `
                <tr>
                    <td
                        colspan="7"
                        class="text-center text-secondary"
                    >
                        جلسه‌ای وجود ندارد.
                    </td>
                </tr>
            `;

            return;
        }


        sessions.forEach(session => {
            let actions = "";


            if (
                canChangeSession
                && session.session_type
                === "regular"
                && session.status
                === "cancelled"
                && [
                    "pending",
                    "proposed",
                ].includes(
                    session.makeup_status
                )
            ) {
                actions += `
                    <button
                        class="btn btn-sm btn-primary create-makeup"
                        data-id="${session.id}"
                    >
                        جبرانی
                    </button>

                    <button
                        class="btn btn-sm btn-outline-secondary waive-makeup"
                        data-id="${session.id}"
                    >
                        صرف‌نظر
                    </button>
                `;
            }


            if (
                canChangeSession
                && session.session_type
                === "makeup"
                && session.status
                === "scheduled"
            ) {
                actions += `
                    <button
                        class="btn btn-sm btn-success complete-makeup"
                        data-id="${session.id}"
                    >
                        تکمیل
                    </button>
                `;
            }


            const tr =
                document.createElement(
                    "tr"
                );


            tr.innerHTML = `
                <td>
                    ${
                        session.session_type
                        === "makeup"
                            ? "جبرانی"
                            : "اصلی"
                    }
                </td>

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
                    ${formatDate(
                        session.starts_at
                    )}
                </td>

                <td>
                    ${escapeHtml(
                        session.status_display
                    )}
                </td>

                <td>
                    ${escapeHtml(
                        session.makeup_status_display
                        || "—"
                    )}
                </td>

                <td>
                    <div class="d-flex gap-2">
                        ${actions}
                    </div>
                </td>
            `;


            target.appendChild(tr);
        });
    }


    async function openMakeup(
        sessionId
    ) {
        document.getElementById(
            "makeup-form"
        ).reset();


        document.getElementById(
            "makeup-session-id"
        ).value =
            sessionId;


        hideError(
            document.getElementById(
                "makeup-error"
            )
        );


        document.getElementById(
            "makeup-conflicts"
        ).classList.add(
            "d-none"
        );


        const suggestionsBox = document.getElementById(
            "makeup-suggestions"
        );
        suggestionsBox?.classList.add("d-none");
        if (suggestionsBox) suggestionsBox.innerHTML = "";


        document.getElementById(
            "makeup-override-section"
        )?.classList.add(
            "d-none"
        );


        const roomSelect =
            document.getElementById(
                "makeup-room"
            );


        const organizationId =
            currentDisruption
                ?.organization?.id;


        const availableRooms =
            filterByOrganization(
                rooms,
                organizationId
            ).filter(
                room =>
                    room.is_active
            );


        roomSelect.innerHTML = `
            <option value="">
                انتخاب اتاق
            </option>

            ${
                availableRooms.map(
                    room => `
                        <option value="${room.id}">
                            ${escapeHtml(
                                room.title
                            )}
                        </option>
                    `
                ).join("")
            }
        `;


        makeupModal.show();
    }


    function makeupPayload() {
        return {
            room_id:
                Number(
                    document.getElementById(
                        "makeup-room"
                    ).value
                ),

            starts_at:
                new Date(
                    document.getElementById(
                        "makeup-start"
                    ).value
                ).toISOString(),

            ends_at:
                new Date(
                    document.getElementById(
                        "makeup-end"
                    ).value
                ).toISOString(),
        };
    }


    async function previewMakeup() {
        const id =
            document.getElementById(
                "makeup-session-id"
            ).value;


        const conflictBox =
            document.getElementById(
                "makeup-conflicts"
            );


        hideError(
            document.getElementById(
                "makeup-error"
            )
        );


        try {
            const data =
                await request(
                    `${urls.sessions}${id}/preview-makeup/`,
                    {
                        method: "POST",

                        headers: {
                            "X-CSRFToken":
                                csrfToken(),
                        },

                        body:
                            JSON.stringify(
                                makeupPayload()
                            ),
                    }
                );


            if (!data.has_conflicts) {
                conflictBox.textContent =
                    "تداخلی وجود ندارد.";

                conflictBox.className =
                    "alert alert-success mt-3";

                document.getElementById(
                    "makeup-override-section"
                )?.classList.add(
                    "d-none"
                );

                return data;
            }


            const lines =
                data.conflicts.map(
                    item =>
                        `${item.resource_name}: ${
                            item.note
                            || item.source
                        }`
                );


            conflictBox.innerHTML = `
                <strong>
                    تداخل وجود دارد:
                </strong>

                <ul class="mb-0 mt-2">
                    ${
                        lines.map(
                            item =>
                                `<li>${escapeHtml(item)}</li>`
                        ).join("")
                    }
                </ul>
            `;

            conflictBox.className =
                "alert alert-warning mt-3";


            const hasHardConflict = data.conflicts.some(
                item => item.overridable === false
            );

            if (canOverride && !hasHardConflict) {
                document.getElementById(
                    "makeup-override-section"
                ).classList.remove(
                    "d-none"
                );
            } else {
                document.getElementById(
                    "makeup-override-section"
                )?.classList.add("d-none");
            }


            return data;

        } catch (error) {
            showError(
                document.getElementById(
                    "makeup-error"
                ),
                error.message
            );

            return null;
        }
    }


    async function suggestMakeup() {
        const id = document.getElementById(
            "makeup-session-id"
        ).value;
        const box = document.getElementById(
            "makeup-suggestions"
        );
        const error = document.getElementById(
            "makeup-error"
        );
        const button = document.getElementById(
            "suggest-makeup-button"
        );

        hideError(error);
        if (!id || !box) return;
        button.disabled = true;

        try {
            const data = await request(
                `${urls.sessions}${id}/suggest-makeup/`,
                {
                    method: "POST",
                    headers: {
                        "X-CSRFToken": csrfToken(),
                    },
                    body: JSON.stringify({
                        days_ahead: 45,
                        max_results: 8,
                        interval_minutes: 30,
                    }),
                }
            );

            box.classList.remove("d-none");
            if (!data.suggestions?.length) {
                box.innerHTML =
                    '<div class="text-secondary">زمان جبرانی آزاد مناسبی پیدا نشد.</div>';
                return;
            }

            box.innerHTML = `
                <div class="fw-semibold mb-2">پیشنهادهای جبرانی بدون تداخل</div>
                <div class="d-flex gap-2 flex-wrap">
                    ${data.suggestions.map((item, index) => `
                        <button
                            type="button"
                            class="btn btn-sm btn-outline-success use-makeup-suggestion"
                            data-index="${index}"
                        >
                            ${escapeHtml(item.room.title)} — ${formatDate(item.starts_at)}
                        </button>
                    `).join("")}
                </div>
            `;

            box.querySelectorAll(
                ".use-makeup-suggestion"
            ).forEach(choice => {
                choice.addEventListener("click", () => {
                    const item = data.suggestions[Number(choice.dataset.index)];
                    document.getElementById("makeup-room").value = item.room.id;

                    const localValue = value => {
                        const date = new Date(value);
                        const offset = date.getTimezoneOffset();
                        return new Date(date.getTime() - offset * 60000)
                            .toISOString().slice(0, 16);
                    };

                    document.getElementById("makeup-start").value = localValue(item.starts_at);
                    document.getElementById("makeup-end").value = localValue(item.ends_at);
                    document.getElementById("makeup-conflicts").classList.add("d-none");
                    document.getElementById("makeup-override-section")?.classList.add("d-none");
                });
            });
        } catch (errorValue) {
            showError(error, errorValue.message);
        } finally {
            button.disabled = false;
        }
    }

    document.getElementById(
        "suggest-makeup-button"
    )?.addEventListener(
        "click",
        suggestMakeup
    );

    document.getElementById(
        "preview-makeup-button"
    ).addEventListener(
        "click",
        previewMakeup
    );


    document.getElementById(
        "makeup-form"
    ).addEventListener(
        "submit",
        async event => {
            event.preventDefault();


            const id =
                document.getElementById(
                    "makeup-session-id"
                ).value;


            const preview =
                await previewMakeup();


            if (!preview) return;


            const allowOverride =
                document.getElementById(
                    "makeup-allow-override"
                )?.checked
                || false;


            if (
                preview.has_conflicts
                && !allowOverride
            ) {
                return;
            }


            const payload = {
                ...makeupPayload(),

                allow_override:
                    allowOverride,

                override_reason:
                    document.getElementById(
                        "makeup-override-reason"
                    )?.value.trim()
                    || "",
            };


            try {
                await request(
                    `${urls.sessions}${id}/create-makeup/`,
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


                makeupModal.hide();


                await openSessions(
                    currentDisruption.id
                );

                await loadRows();

            } catch (error) {
                showError(
                    document.getElementById(
                        "makeup-error"
                    ),
                    error.message
                );
            }
        }
    );


    document.getElementById(
        "affected-sessions-body"
    ).addEventListener(
        "click",
        async event => {
            const makeup =
                event.target.closest(
                    ".create-makeup"
                );

            const waive =
                event.target.closest(
                    ".waive-makeup"
                );

            const complete =
                event.target.closest(
                    ".complete-makeup"
                );


            try {
                if (makeup) {
                    await openMakeup(
                        makeup.dataset.id
                    );
                }


                if (waive) {
                    const reason =
                        prompt(
                            "دلیل صرف‌نظر از جلسه جبرانی:"
                        );

                    if (!reason) return;


                    await request(
                        `${urls.sessions}${waive.dataset.id}/waive-makeup/`,
                        {
                            method: "POST",

                            headers: {
                                "X-CSRFToken":
                                    csrfToken(),
                            },

                            body:
                                JSON.stringify({
                                    reason:
                                        reason,
                                }),
                        }
                    );


                    await openSessions(
                        currentDisruption.id
                    );

                    await loadRows();
                }


                if (complete) {
                    if (
                        !confirm(
                            "جلسه جبرانی تکمیل شود؟"
                        )
                    ) {
                        return;
                    }


                    await request(
                        `${urls.sessions}${complete.dataset.id}/complete/`,
                        {
                            method: "POST",

                            headers: {
                                "X-CSRFToken":
                                    csrfToken(),
                            },
                        }
                    );


                    await openSessions(
                        currentDisruption.id
                    );

                    await loadRows();
                }

            } catch (error) {
                showError(
                    document.getElementById(
                        "affected-sessions-error"
                    ),
                    error.message
                );
            }
        }
    );


    body.addEventListener(
        "click",
        async event => {
            const sessionsButton =
                event.target.closest(
                    ".disruption-sessions"
                );

            const resolveButton =
                event.target.closest(
                    ".resolve-disruption"
                );


            try {
                if (sessionsButton) {
                    await openSessions(
                        sessionsButton.dataset.id
                    );
                }


                if (resolveButton) {
                    if (
                        !confirm(
                            "این اختلال بسته شود؟"
                        )
                    ) {
                        return;
                    }


                    await request(
                        `${urls.disruptions}${resolveButton.dataset.id}/resolve/`,
                        {
                            method: "POST",

                            headers: {
                                "X-CSRFToken":
                                    csrfToken(),
                            },
                        }
                    );


                    await loadRows();
                }

            } catch (error) {
                showError(
                    errorBox,
                    error.message
                );
            }
        }
    );


    organizationFilter
        ?.addEventListener(
            "change",
            loadRows
        );


    statusFilter.addEventListener(
        "change",
        loadRows
    );


    typeFilter.addEventListener(
        "change",
        loadRows
    );


    async function init() {
        try {
            await loadInitialData();
            await loadRows();

        } catch (error) {
            showError(
                errorBox,
                error.message
            );
        }
    }


    init();
});