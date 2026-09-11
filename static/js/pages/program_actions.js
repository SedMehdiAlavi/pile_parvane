document.addEventListener("DOMContentLoaded", () => {
    const page = document.getElementById(
        "programs-page"
    );

    if (!page) {
        return;
    }

    const apiUrl = page.dataset.apiUrl;

    const instructorsUrl =
        page.dataset.instructorsUrl;

    const assignmentTemplate =
        page.dataset.programInstructorsTemplate;

    const canAdd =
        page.dataset.canAddInstructor === "1";

    const canChangeAssignment =
        page.dataset.canChangeInstructor === "1";

    const canDelete =
        page.dataset.canDeleteInstructor === "1";

    const canOverride =
        page.dataset.canOverride === "1";


    const instructorsModal =
        new bootstrap.Modal(
            document.getElementById(
                "program-instructors-modal"
            )
        );

    const previewModal =
        new bootstrap.Modal(
            document.getElementById(
                "program-preview-modal"
            )
        );


    const programIdInput =
        document.getElementById(
            "instructors-program-id"
        );

    const organizationIdInput =
        document.getElementById(
            "instructors-organization-id"
        );

    const instructorsBody =
        document.getElementById(
            "program-instructors-body"
        );

    const instructorsError =
        document.getElementById(
            "program-instructors-error"
        );

    const assignmentForm =
        document.getElementById(
            "program-instructor-form"
        );

    const instructorInput =
        document.getElementById(
            "assignment-instructor"
        );

    const roleInput =
        document.getElementById(
            "assignment-role"
        );

    const notesInput =
        document.getElementById(
            "assignment-notes"
        );


    const previewProgramId =
        document.getElementById(
            "preview-program-id"
        );

    const previewBody =
        document.getElementById(
            "preview-sessions-body"
        );

    const sessionCount =
        document.getElementById(
            "preview-session-count"
        );

    const conflictCount =
        document.getElementById(
            "preview-conflict-count"
        );

    const previewError =
        document.getElementById(
            "program-preview-error"
        );

    const activateButton =
        document.getElementById(
            "activate-program-button"
        );

    const overrideWrapper =
        document.getElementById(
            "override-wrapper"
        );

    const allowOverride =
        document.getElementById(
            "allow-override"
        );

    const overrideReason =
        document.getElementById(
            "override-reason"
        );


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
        element.textContent = "";
        element.classList.add("d-none");
    }


    function formatErrors(data) {
        if (typeof data === "string") {
            return data;
        }

        return Object.values(data)
            .flat(Infinity)
            .join(" ");
    }


    function escapeHtml(value) {
        const div = document.createElement("div");

        div.textContent = value ?? "";

        return div.innerHTML;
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


    function assignmentUrl(programId) {
        return assignmentTemplate.replace(
            "/0/",
            `/${programId}/`
        );
    }


    async function loadAvailableInstructors() {
        if (!instructorInput) {
            return;
        }

        const organizationId =
            organizationIdInput.value;

        const params = new URLSearchParams({
            is_active: "true",
            membership_active: "true",
            page_size: "100",
        });

        if (
            page.dataset.isSuperuser === "1"
        ) {
            params.set(
                "organization",
                organizationId
            );
        }

        const data = await request(
            `${instructorsUrl}?${params}`
        );

        instructorInput.innerHTML = `
            <option value="">
                انتخاب مربی
            </option>
        `;

        data.results.forEach(
            (instructor) => {
                const option =
                    document.createElement(
                        "option"
                    );

                option.value =
                    instructor.id;

                option.textContent =
                    instructor.full_name;

                instructorInput.appendChild(
                    option
                );
            }
        );
    }


    async function loadAssignments() {
        const programId =
            programIdInput.value;

        const data = await request(
            assignmentUrl(programId)
        );

        instructorsBody.innerHTML = "";

        if (!data.results.length) {
            instructorsBody.innerHTML = `
                <tr>
                    <td
                        colspan="4"
                        class="text-center text-secondary py-4"
                    >
                        هنوز مربی اضافه نشده است.
                    </td>
                </tr>
            `;

            return;
        }

        data.results.forEach(
            (assignment) => {
                const row =
                    document.createElement(
                        "tr"
                    );

                const roleField =
                    canChangeAssignment
                        ? `
                            <select
                                class="form-select form-select-sm assignment-role"
                                data-id="${assignment.id}"
                            >
                                <option value="primary"
                                    ${assignment.role === "primary" ? "selected" : ""}
                                >
                                    مربی اصلی
                                </option>

                                <option value="assistant"
                                    ${assignment.role === "assistant" ? "selected" : ""}
                                >
                                    دستیار
                                </option>

                                <option value="substitute"
                                    ${assignment.role === "substitute" ? "selected" : ""}
                                >
                                    جایگزین
                                </option>

                                <option value="guest"
                                    ${assignment.role === "guest" ? "selected" : ""}
                                >
                                    مهمان
                                </option>
                            </select>
                        `
                        : escapeHtml(
                            assignment.role_display
                        );


                let actions = "";

                if (canChangeAssignment) {
                    actions += `
                        <button
                            class="btn btn-sm btn-outline-primary save-assignment"
                            data-id="${assignment.id}"
                        >
                            ذخیره
                        </button>
                    `;
                }

                if (canDelete) {
                    actions += `
                        <button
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
                        <input
                            type="text"
                            class="form-control form-control-sm assignment-notes"
                            data-id="${assignment.id}"
                            value="${escapeHtml(
                                assignment.notes
                            )}"
                            ${canChangeAssignment ? "" : "disabled"}
                        >
                    </td>

                    <td>
                        <div class="d-flex gap-2">
                            ${actions}
                        </div>
                    </td>
                `;

                instructorsBody.appendChild(
                    row
                );
            }
        );
    }


    assignmentForm?.addEventListener(
        "submit",
        async (event) => {
            event.preventDefault();

            hideError(instructorsError);

            try {
                await request(
                    assignmentUrl(
                        programIdInput.value
                    ),
                    {
                        method: "POST",

                        headers: {
                            "X-CSRFToken":
                                csrfToken(),
                        },

                        body: JSON.stringify({
                            instructor_id:
                                Number(
                                    instructorInput.value
                                ),

                            role:
                                roleInput.value,

                            notes:
                                notesInput.value.trim(),
                        }),
                    }
                );

                assignmentForm.reset();

                await loadAssignments();

            } catch (error) {
                showError(
                    instructorsError,
                    error.message
                );
            }
        }
    );


    instructorsBody.addEventListener(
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


            if (saveButton) {
                const id =
                    saveButton.dataset.id;

                const row =
                    saveButton.closest("tr");

                const role =
                    row.querySelector(
                        ".assignment-role"
                    ).value;

                const notes =
                    row.querySelector(
                        ".assignment-notes"
                    ).value;


                try {
                    await request(
                        `${assignmentUrl(
                            programIdInput.value
                        )}${id}/`,
                        {
                            method: "PATCH",

                            headers: {
                                "X-CSRFToken":
                                    csrfToken(),
                            },

                            body: JSON.stringify({
                                role,
                                notes,
                            }),
                        }
                    );

                    await loadAssignments();

                } catch (error) {
                    showError(
                        instructorsError,
                        error.message
                    );
                }

                return;
            }


            if (deleteButton) {
                const id =
                    deleteButton.dataset.id;

                try {
                    await request(
                        `${assignmentUrl(
                            programIdInput.value
                        )}${id}/`,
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
                        instructorsError,
                        error.message
                    );
                }
            }
        }
    );


    async function loadPreview(
        programId
    ) {
        hideError(previewError);

        const data = await request(
            `${apiUrl}${programId}/preview-sessions/`,
            {
                method: "POST",

                headers: {
                    "X-CSRFToken":
                        csrfToken(),
                },
            }
        );

        previewProgramId.value =
            programId;

        sessionCount.textContent =
            data.session_count;

        conflictCount.textContent =
            data.conflict_count;

        previewBody.innerHTML = "";


        data.sessions.forEach(
            (session) => {
                const conflicts =
                    session.conflicts.map(
                        (conflict) =>
                            escapeHtml(
                                conflict.resource_name
                            )
                    ).join("، ");


                const row =
                    document.createElement(
                        "tr"
                    );

                row.innerHTML = `
                    <td>
                        ${new Date(
                            session.starts_at
                        ).toLocaleString("fa-IR")}
                    </td>

                    <td>
                        ${new Date(
                            session.ends_at
                        ).toLocaleString("fa-IR")}
                    </td>

                    <td>
                        ${
                            session.has_conflict
                                ? '<span class="badge text-bg-danger">تداخل</span>'
                                : '<span class="badge text-bg-success">آزاد</span>'
                        }
                    </td>

                    <td>
                        ${conflicts || "—"}
                    </td>
                `;

                previewBody.appendChild(row);
            }
        );


        if (overrideWrapper) {
            overrideWrapper.classList.toggle(
                "d-none",
                !data.has_conflicts
            );
        }

        if (allowOverride) {
            allowOverride.checked = false;
        }

        if (overrideReason) {
            overrideReason.value = "";
        }


        if (
            activateButton &&
            data.has_conflicts &&
            !canOverride
        ) {
            activateButton.disabled = true;

        } else if (activateButton) {
            activateButton.disabled = false;
        }


        previewModal.show();
    }


    document
        .getElementById(
            "programs-table-body"
        )
        .addEventListener(
            "click",
            async (event) => {

                const instructorButton =
                    event.target.closest(
                        ".program-instructors"
                    );

                const previewButton =
                    event.target.closest(
                        ".preview-program"
                    );


                if (instructorButton) {
                    hideError(
                        instructorsError
                    );

                    programIdInput.value =
                        instructorButton.dataset.id;

                    organizationIdInput.value =
                        instructorButton.dataset
                            .organization;

                    try {
                        await Promise.all([
                            loadAvailableInstructors(),
                            loadAssignments(),
                        ]);

                        instructorsModal.show();

                    } catch (error) {
                        showError(
                            instructorsError,
                            error.message
                        );

                        instructorsModal.show();
                    }

                    return;
                }


                if (previewButton) {
                    try {
                        await loadPreview(
                            previewButton.dataset.id
                        );

                    } catch (error) {
                        showError(
                            document.getElementById(
                                "programs-error"
                            ),
                            error.message
                        );
                    }
                }
            }
        );


    activateButton?.addEventListener(
        "click",
        async () => {
            hideError(previewError);

            const payload = {
                allow_override:
                    allowOverride?.checked ||
                    false,

                override_reason:
                    overrideReason?.value
                        .trim() || "",
            };


            try {
                await request(
                    `${apiUrl}${previewProgramId.value}/activate/`,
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

                previewModal.hide();

                window.location.reload();

            } catch (error) {
                if (
                    error.status === 409
                ) {
                    showError(
                        previewError,
                        "برنامه دارای تداخل است. برای فعال‌سازی باید Override انجام شود."
                    );

                    return;
                }

                showError(
                    previewError,
                    error.message
                );
            }
        }
    );
});