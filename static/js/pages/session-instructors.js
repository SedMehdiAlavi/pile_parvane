document.addEventListener("DOMContentLoaded", () => {
    const page = document.getElementById(
        "sessions-page"
    );

    if (!page) {
        return;
    }


    const instructorsUrl =
        page.dataset.instructorsUrl;

    const programsUrl =
        page.dataset.programsUrl;

    const listTemplate =
        page.dataset.sessionInstructorsTemplate;

    const isSuperuser =
        page.dataset.isSuperuser === "1";

    const canAdd =
        page.dataset.canAddInstructor === "1";

    const canChange =
        page.dataset.canChangeInstructor === "1";

    const canDelete =
        page.dataset.canDeleteInstructor === "1";

    const canOverride =
        page.dataset.canOverride === "1";

    const canReplace =
        canAdd && canChange && canDelete;


    const sessionModalElement =
        document.getElementById(
            "session-instructors-modal"
        );

    const sessionModal =
        new bootstrap.Modal(
            sessionModalElement
        );


    const replaceModalElement =
        document.getElementById(
            "replace-session-instructor-modal"
        );

    const replaceModal =
        replaceModalElement
            ? new bootstrap.Modal(
                replaceModalElement
            )
            : null;


    const sessionIdInput =
        document.getElementById(
            "session-instructors-session-id"
        );

    const organizationIdInput =
        document.getElementById(
            "session-instructors-organization-id"
        );

    const sessionStatusInput =
        document.getElementById(
            "session-instructors-status"
        );

    const body =
        document.getElementById(
            "session-instructors-body"
        );

    const pageError =
        document.getElementById(
            "session-instructors-error"
        );


    const addForm =
        document.getElementById(
            "add-session-instructor-form"
        );

    const instructorInput =
        document.getElementById(
            "session-instructor"
        );

    const roleInput =
        document.getElementById(
            "session-instructor-role"
        );

    const notesInput =
        document.getElementById(
            "session-instructor-notes"
        );

    const addConflicts =
        document.getElementById(
            "add-instructor-conflicts"
        );

    const addOverride =
        document.getElementById(
            "add-instructor-override"
        );

    const addAllowOverride =
        document.getElementById(
            "add-instructor-allow-override"
        );

    const addOverrideReason =
        document.getElementById(
            "add-instructor-override-reason"
        );


    const replaceForm =
        document.getElementById(
            "replace-session-instructor-form"
        );

    const replaceAssignmentId =
        document.getElementById(
            "replace-assignment-id"
        );

    const replacementInput =
        document.getElementById(
            "replacement-instructor"
        );

    const replacementNotes =
        document.getElementById(
            "replacement-notes"
        );

    const replaceConflicts =
        document.getElementById(
            "replace-instructor-conflicts"
        );

    const replaceOverride =
        document.getElementById(
            "replace-instructor-override"
        );

    const replaceAllowOverride =
        document.getElementById(
            "replace-allow-override"
        );

    const replaceOverrideReason =
        document.getElementById(
            "replace-override-reason"
        );

    const replaceError =
        document.getElementById(
            "replace-instructor-error"
        );


    let availableInstructors = [];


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
        const div =
            document.createElement("div");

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


    function listUrl() {
        return listTemplate.replace(
            "/0/",
            `/${sessionIdInput.value}/`
        );
    }


    function assignmentUrl(id) {
        return `${listUrl()}${id}/`;
    }


    function renderConflict(
        element,
        data
    ) {
        if (
            !data?.conflicts ||
            !data.conflicts.length
        ) {
            hideError(element);
            return;
        }

        element.innerHTML = `
            <strong>
                این مربی تداخل زمانی دارد:
            </strong>

            <ul class="mb-0 mt-2">
                ${data.conflicts.map(
                    (conflict) => `
                        <li>
                            ${escapeHtml(
                                conflict.resource_name
                            )}
                            —
                            جلسه
                            ${conflict.conflicting_session_id}
                            —
                            ${new Date(
                                conflict.starts_at
                            ).toLocaleString("fa-IR")}
                        </li>
                    `
                ).join("")}
            </ul>
        `;

        element.classList.remove(
            "d-none"
        );
    }


    function fillInstructorSelect(
        select
    ) {
        if (!select) {
            return;
        }

        select.innerHTML = `
            <option value="">
                انتخاب مربی
            </option>
        `;

        availableInstructors.forEach(
            (instructor) => {
                const option =
                    document.createElement(
                        "option"
                    );

                option.value =
                    instructor.id;

                option.textContent =
                    instructor.full_name;

                select.appendChild(
                    option
                );
            }
        );
    }


    async function loadInstructors() {
        const params =
            new URLSearchParams({
                is_active: "true",
                membership_active: "true",
                page_size: "100",
            });


        if (isSuperuser) {
            params.set(
                "organization",
                organizationIdInput.value
            );
        }


        const data = await request(
            `${instructorsUrl}?${params}`
        );

        availableInstructors =
            data.results ?? data;

        fillInstructorSelect(
            instructorInput
        );

        fillInstructorSelect(
            replacementInput
        );
    }


    async function loadAssignments() {
        const data = await request(
            listUrl()
        );

        const assignments =
            data.results ?? data;

        body.innerHTML = "";


        if (!assignments.length) {
            body.innerHTML = `
                <tr>
                    <td
                        colspan="4"
                        class="text-center text-secondary py-4"
                    >
                        مربی‌ای برای این جلسه ثبت نشده است.
                    </td>
                </tr>
            `;

            return;
        }


        const editable =
            sessionStatusInput.value ===
            "scheduled";


        assignments.forEach(
            (assignment) => {
                const row =
                    document.createElement(
                        "tr"
                    );


                const roleField =
                    canChange && editable
                        ? `
                            <select
                                class="form-select form-select-sm assignment-role"
                            >
                                <option
                                    value="primary"
                                    ${assignment.role === "primary" ? "selected" : ""}
                                >
                                    مربی اصلی
                                </option>

                                <option
                                    value="assistant"
                                    ${assignment.role === "assistant" ? "selected" : ""}
                                >
                                    دستیار
                                </option>

                                <option
                                    value="substitute"
                                    ${assignment.role === "substitute" ? "selected" : ""}
                                >
                                    جایگزین
                                </option>

                                <option
                                    value="guest"
                                    ${assignment.role === "guest" ? "selected" : ""}
                                >
                                    مهمان
                                </option>
                            </select>
                        `
                        : escapeHtml(
                            assignment.role_display
                        );


                const notesField =
                    canChange && editable
                        ? `
                            <input
                                type="text"
                                class="form-control form-control-sm assignment-notes"
                                value="${escapeHtml(
                                    assignment.notes
                                )}"
                            >
                        `
                        : escapeHtml(
                            assignment.notes || "—"
                        );


                let actions = "";


                if (canChange && editable) {
                    actions += `
                        <button
                            type="button"
                            class="btn btn-sm btn-outline-primary save-assignment"
                            data-id="${assignment.id}"
                        >
                            ذخیره
                        </button>
                    `;
                }


                if (
                    canReplace &&
                    editable
                ) {
                    actions += `
                        <button
                            type="button"
                            class="btn btn-sm btn-outline-warning replace-assignment"
                            data-id="${assignment.id}"
                            data-notes="${escapeHtml(
                                assignment.notes
                            )}"
                        >
                            جایگزینی
                        </button>
                    `;
                }


                if (
                    canDelete &&
                    editable &&
                    assignment.role !== "primary"
                ) {
                    actions += `
                        <button
                            type="button"
                            class="btn btn-sm btn-outline-danger delete-assignment"
                            data-id="${assignment.id}"
                        >
                            حذف
                        </button>
                    `;
                }


                row.innerHTML = `
                    <td>
                        ${escapeHtml(
                            assignment.instructor.full_name
                        )}
                    </td>

                    <td>
                        ${roleField}
                    </td>

                    <td>
                        ${notesField}
                    </td>

                    <td>
                        <div class="d-flex gap-2 flex-wrap">
                            ${actions}
                        </div>
                    </td>
                `;

                body.appendChild(row);
            }
        );


        if (addForm) {
            addForm.classList.toggle(
                "d-none",
                !editable
            );
        }
    }


    document
        .getElementById(
            "sessions-table-body"
        )
        .addEventListener(
            "click",
            async (event) => {

                const button =
                    event.target.closest(
                        ".manage-session-instructors"
                    );

                if (!button) {
                    return;
                }


                hideError(pageError);

                sessionIdInput.value =
                    button.dataset.id;

                sessionStatusInput.value =
                    button.dataset.status;


                try {
                    const program =
                        await request(
                            `${programsUrl}${button.dataset.program}/`
                        );

                    organizationIdInput.value =
                        program.organization.id;

                    await Promise.all([
                        loadInstructors(),
                        loadAssignments(),
                    ]);

                    sessionModal.show();

                } catch (error) {
                    showError(
                        pageError,
                        error.message
                    );
                }
            }
        );


    addForm?.addEventListener(
        "submit",
        async (event) => {
            event.preventDefault();

            hideError(pageError);
            hideError(addConflicts);


            const payload = {
                instructor_id:
                    Number(
                        instructorInput.value
                    ),

                role:
                    roleInput.value,

                notes:
                    notesInput.value.trim(),

                allow_override:
                    addAllowOverride
                        ?.checked || false,

                override_reason:
                    addOverrideReason
                        ?.value.trim() || "",
            };


            try {
                await request(
                    listUrl(),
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


                addForm.reset();

                addOverride?.classList.add(
                    "d-none"
                );

                await loadAssignments();

            } catch (error) {
                if (error.status === 409) {
                    renderConflict(
                        addConflicts,
                        error.data
                    );

                    if (canOverride) {
                        addOverride?.classList
                            .remove("d-none");
                    }

                    return;
                }

                showError(
                    pageError,
                    error.message
                );
            }
        }
    );


    body.addEventListener(
        "click",
        async (event) => {

            const saveButton =
                event.target.closest(
                    ".save-assignment"
                );

            const deleteButton =
                event.target.closest(
                    ".delete-assignment"
                );

            const replaceButton =
                event.target.closest(
                    ".replace-assignment"
                );


            if (saveButton) {
                const row =
                    saveButton.closest("tr");

                try {
                    await request(
                        assignmentUrl(
                            saveButton.dataset.id
                        ),
                        {
                            method: "PATCH",

                            headers: {
                                "X-CSRFToken":
                                    csrfToken(),
                            },

                            body: JSON.stringify({
                                role:
                                    row.querySelector(
                                        ".assignment-role"
                                    ).value,

                                notes:
                                    row.querySelector(
                                        ".assignment-notes"
                                    ).value.trim(),
                            }),
                        }
                    );

                    await loadAssignments();

                } catch (error) {
                    showError(
                        pageError,
                        error.message
                    );
                }

                return;
            }


            if (deleteButton) {
                if (
                    !confirm(
                        "این مربی از جلسه حذف شود؟"
                    )
                ) {
                    return;
                }


                try {
                    await request(
                        assignmentUrl(
                            deleteButton.dataset.id
                        ),
                        {
                            method: "DELETE",

                            headers: {
                                "X-CSRFToken":
                                    csrfToken(),
                            },
                        }
                    );

                    await loadAssignments();

                } catch (error) {
                    showError(
                        pageError,
                        error.message
                    );
                }

                return;
            }


            if (replaceButton) {
                replaceAssignmentId.value =
                    replaceButton.dataset.id;

                replacementNotes.value =
                    replaceButton.dataset.notes || "";

                replaceForm.reset();

                replaceAssignmentId.value =
                    replaceButton.dataset.id;

                replacementNotes.value =
                    replaceButton.dataset.notes || "";

                hideError(
                    replaceError
                );

                hideError(
                    replaceConflicts
                );

                replaceOverride?.classList.add(
                    "d-none"
                );

                replaceModal.show();
            }
        }
    );


    replaceForm?.addEventListener(
        "submit",
        async (event) => {
            event.preventDefault();

            hideError(replaceError);
            hideError(replaceConflicts);


            const payload = {
                new_instructor_id:
                    Number(
                        replacementInput.value
                    ),

                notes:
                    replacementNotes
                        .value.trim(),

                allow_override:
                    replaceAllowOverride
                        ?.checked || false,

                override_reason:
                    replaceOverrideReason
                        ?.value.trim() || "",
            };


            try {
                await request(
                    `${assignmentUrl(
                        replaceAssignmentId.value
                    )}replace/`,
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


                replaceModal.hide();

                await loadAssignments();

            } catch (error) {
                if (error.status === 409) {
                    renderConflict(
                        replaceConflicts,
                        error.data
                    );

                    if (canOverride) {
                        replaceOverride?.classList
                            .remove("d-none");
                    }

                    return;
                }


                showError(
                    replaceError,
                    error.message
                );
            }
        }
    );
});