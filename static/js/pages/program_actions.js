document.addEventListener("DOMContentLoaded", () => {
    const page = document.getElementById(
        "programs-page"
    );

    if (!page) {
        return;
    }


    const apiUrl = page.dataset.apiUrl;


    const canOverride =
        page.dataset.canOverride === "1";



    const previewModalElement =
        document.getElementById(
            "program-preview-modal"
        );

    const extensionModalElement =
        document.getElementById(
            "program-extension-modal"
        );



    const previewModal =
        previewModalElement
            ? new bootstrap.Modal(
                previewModalElement
            )
            : null;

    const extensionModal =
        extensionModalElement
            ? new bootstrap.Modal(
                extensionModalElement
            )
            : null;


    /*
     * Program activation preview
     */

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

    const suggestScheduleButton =
        document.getElementById(
            "suggest-program-schedule-button"
        );

    const scheduleSuggestions =
        document.getElementById(
            "program-schedule-suggestions"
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


    /*
     * Program extension
     */

    const extensionProgramId =
        document.getElementById(
            "extension-program-id"
        );

    const extensionProgramTitle =
        document.getElementById(
            "extension-program-title"
        );

    const extensionCount =
        document.getElementById(
            "extension-count"
        );

    const extensionCurrentCount =
        document.getElementById(
            "extension-current-count"
        );

    const extensionError =
        document.getElementById(
            "extension-error"
        );

    const extensionPreview =
        document.getElementById(
            "extension-preview"
        );

    const extensionPreviewCount =
        document.getElementById(
            "extension-preview-count"
        );

    const extensionConflictCount =
        document.getElementById(
            "extension-conflict-count"
        );

    const extensionPreviewBody =
        document.getElementById(
            "extension-preview-body"
        );

    const extensionOverrideWrapper =
        document.getElementById(
            "extension-override-wrapper"
        );

    const extensionAllowOverride =
        document.getElementById(
            "extension-allow-override"
        );

    const extensionOverrideReason =
        document.getElementById(
            "extension-override-reason"
        );

    const previewExtensionButton =
        document.getElementById(
            "preview-extension-button"
        );

    const extendProgramButton =
        document.getElementById(
            "extend-program-button"
        );


    /*
     * Helpers
     */

    function csrfToken() {
        return document.querySelector(
            "[name=csrfmiddlewaretoken]"
        )?.value;
    }


    function showError(
        element,
        message
    ) {
        if (!element) {
            return;
        }

        element.textContent = message;

        element.classList.remove(
            "d-none"
        );
    }


    function hideError(element) {
        if (!element) {
            return;
        }

        element.textContent = "";

        element.classList.add(
            "d-none"
        );
    }


    function formatErrors(data) {
        if (typeof data === "string") {
            return data;
        }

        if (
            data &&
            typeof data.detail === "string"
        ) {
            return data.detail;
        }

        return Object.values(
            data || {}
        )
            .flat(Infinity)
            .join(" ");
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


        if (
            response.status === 204
        ) {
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
                    formatErrors(data)
                    || "خطایی رخ داد."
                );

            error.status =
                response.status;

            error.data =
                data;

            throw error;
        }


        return data;
    }


    /*
     * Program activation
     */

    async function loadPreview(
        programId
    ) {
        hideError(
            previewError
        );

        scheduleSuggestions?.classList.add("d-none");
        if (scheduleSuggestions) scheduleSuggestions.innerHTML = "";


        const data =
            await request(
                `${apiUrl}${programId}/preview-sessions/`,
                {
                    method:
                        "POST",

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

        if (suggestScheduleButton) {
            suggestScheduleButton.classList.toggle(
                "d-none",
                Number(data.schedule_count || 1) > 1
            );
        }

        previewBody.innerHTML =
            "";


        data.sessions.forEach(
            session => {
                const conflicts =
                    session.conflicts
                        .map(
                            conflict =>
                                escapeHtml(
                                    conflict
                                        .resource_name
                                    || conflict.note
                                    || conflict.source
                                )
                        )
                        .join("، ");


                const row =
                    document.createElement(
                        "tr"
                    );


                row.innerHTML = `
                    <td>
                        ${escapeHtml(session.schedule_title || "—")}
                    </td>

                    <td>
                        ${new Date(
                            session.starts_at
                        ).toLocaleString(
                            "fa-IR"
                        )}
                    </td>

                    <td>
                        ${new Date(
                            session.ends_at
                        ).toLocaleString(
                            "fa-IR"
                        )}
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


                previewBody.appendChild(
                    row
                );
            }
        );


        const hasHardConflict = data.sessions.some(
            session => session.conflicts.some(
                conflict => conflict.overridable === false
            )
        );

        if (overrideWrapper) {
            overrideWrapper
                .classList
                .toggle(
                    "d-none",
                    !data.has_conflicts || hasHardConflict
                );
        }


        if (allowOverride) {
            allowOverride.checked =
                false;
        }


        if (overrideReason) {
            overrideReason.value =
                "";
        }


        if (
            activateButton
            && data.has_conflicts
            && (hasHardConflict || !canOverride)
        ) {
            activateButton.disabled =
                true;

        } else if (
            activateButton
        ) {
            activateButton.disabled =
                false;
        }


        previewModal?.show();
    }


    suggestScheduleButton?.addEventListener(
        "click",
        async () => {
            hideError(previewError);
            const programId = previewProgramId.value;
            if (!programId || !scheduleSuggestions) return;

            suggestScheduleButton.disabled = true;
            try {
                const data = await request(
                    `${apiUrl}${programId}/suggest-schedule/`,
                    {
                        method: "POST",
                        headers: {
                            "X-CSRFToken": csrfToken(),
                        },
                        body: JSON.stringify({
                            max_results: 6,
                            interval_minutes: 30,
                        }),
                    }
                );

                scheduleSuggestions.classList.remove("d-none");
                if (!data.suggestions?.length) {
                    scheduleSuggestions.innerHTML =
                        '<div class="text-secondary">سانس بدون تداخل مناسبی پیدا نشد.</div>';
                    return;
                }

                scheduleSuggestions.innerHTML = `
                    <div class="fw-semibold mb-2">سانس‌های پیشنهادی</div>
                    <div class="d-flex gap-2 flex-wrap">
                        ${data.suggestions.map((item, index) => `
                            <button
                                type="button"
                                class="btn btn-sm btn-outline-success use-program-suggestion"
                                data-index="${index}"
                            >
                                ${escapeHtml(item.room.title)} — ${escapeHtml(item.start_time)}
                            </button>
                        `).join("")}
                    </div>
                `;

                scheduleSuggestions.querySelectorAll(
                    ".use-program-suggestion"
                ).forEach(button => {
                    button.addEventListener("click", async () => {
                        const item = data.suggestions[Number(button.dataset.index)];
                        button.disabled = true;
                        try {
                            await request(
                                `${apiUrl}${programId}/`,
                                {
                                    method: "PATCH",
                                    headers: {
                                        "X-CSRFToken": csrfToken(),
                                    },
                                    body: JSON.stringify({
                                        room_id: item.room.id,
                                        start_time: item.start_time,
                                    }),
                                }
                            );
                            await loadPreview(programId);
                        } catch (error) {
                            showError(previewError, error.message);
                        } finally {
                            button.disabled = false;
                        }
                    });
                });
            } catch (error) {
                showError(previewError, error.message);
            } finally {
                suggestScheduleButton.disabled = false;
            }
        }
    );

    activateButton?.addEventListener(
        "click",
        async () => {
            hideError(
                previewError
            );


            const payload = {
                allow_override:
                    allowOverride?.checked
                    || false,

                override_reason:
                    overrideReason?.value
                        .trim()
                    || "",
            };


            try {
                await request(
                    `${apiUrl}${previewProgramId.value}/activate/`,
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


                previewModal?.hide();

                window.location.reload();

            } catch (error) {
                if (
                    error.status
                    === 409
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


    /*
     * Program extension
     */

    function resetExtensionPreview() {
        hideError(
            extensionError
        );


        extensionPreview
            ?.classList
            .add(
                "d-none"
            );


        if (
            extensionPreviewBody
        ) {
            extensionPreviewBody.innerHTML =
                "";
        }


        if (
            extensionPreviewCount
        ) {
            extensionPreviewCount.textContent =
                "";
        }


        if (
            extensionConflictCount
        ) {
            extensionConflictCount.textContent =
                "";
        }


        if (
            extendProgramButton
        ) {
            extendProgramButton.disabled =
                true;
        }


        extensionOverrideWrapper
            ?.classList
            .add(
                "d-none"
            );


        if (
            extensionAllowOverride
        ) {
            extensionAllowOverride.checked =
                false;
        }


        if (
            extensionOverrideReason
        ) {
            extensionOverrideReason.value =
                "";
        }
    }


    async function loadExtensionPreview() {
        resetExtensionPreview();


        const additionalCount =
            Number(
                extensionCount?.value
            );


        if (
            !additionalCount
            || additionalCount < 1
        ) {
            showError(
                extensionError,
                "تعداد جلسات معتبر نیست."
            );

            return null;
        }


        try {
            const data =
                await request(
                    `${apiUrl}${extensionProgramId.value}/preview-extension/`,
                    {
                        method:
                            "POST",

                        headers: {
                            "X-CSRFToken":
                                csrfToken(),
                        },

                        body:
                            JSON.stringify({
                                additional_count:
                                    additionalCount,
                            }),
                    }
                );


            extensionPreviewCount.textContent =
                data.session_count;

            extensionConflictCount.textContent =
                data.conflict_count;

            extensionPreviewBody.innerHTML =
                "";


            data.sessions.forEach(
                session => {
                    const conflicts =
                        session.conflicts
                            .map(
                                conflict =>
                                    escapeHtml(
                                        conflict
                                            .resource_name
                                        || conflict.note
                                        || conflict.source
                                    )
                            )
                            .join("، ");


                    const row =
                        document.createElement(
                            "tr"
                        );


                    row.innerHTML = `
                        <td>
                            ${new Date(
                                session.starts_at
                            ).toLocaleString(
                                "fa-IR"
                            )}
                        </td>

                        <td>
                            ${new Date(
                                session.ends_at
                            ).toLocaleString(
                                "fa-IR"
                            )}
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


                    extensionPreviewBody
                        .appendChild(
                            row
                        );
                }
            );


            extensionPreview
                ?.classList
                .remove(
                    "d-none"
                );


            if (
                data.has_conflicts
            ) {
                extensionOverrideWrapper
                    ?.classList
                    .remove(
                        "d-none"
                    );


                if (
                    extendProgramButton
                ) {
                    extendProgramButton.disabled =
                        true;
                }

            } else {
                extensionOverrideWrapper
                    ?.classList
                    .add(
                        "d-none"
                    );


                if (
                    extendProgramButton
                ) {
                    extendProgramButton.disabled =
                        false;
                }
            }


            return data;

        } catch (error) {
            showError(
                extensionError,
                error.message
            );

            return null;
        }
    }


    previewExtensionButton
        ?.addEventListener(
            "click",
            loadExtensionPreview
        );


    extensionCount
        ?.addEventListener(
            "input",
            resetExtensionPreview
        );


    extensionAllowOverride
        ?.addEventListener(
            "change",
            () => {
                if (
                    !extendProgramButton
                ) {
                    return;
                }


                if (
                    extensionAllowOverride
                        .checked
                ) {
                    extendProgramButton.disabled =
                        false;

                } else {
                    extendProgramButton.disabled =
                        true;
                }
            }
        );


    extendProgramButton
        ?.addEventListener(
            "click",
            async () => {
                hideError(
                    extensionError
                );


                const payload = {
                    additional_count:
                        Number(
                            extensionCount
                                .value
                        ),

                    allow_override:
                        extensionAllowOverride
                            ?.checked
                        || false,

                    override_reason:
                        extensionOverrideReason
                            ?.value
                            .trim()
                        || "",
                };


                if (
                    payload.allow_override
                    && !payload
                        .override_reason
                ) {
                    showError(
                        extensionError,
                        "برای Override ثبت دلیل الزامی است."
                    );

                    return;
                }


                try {
                    await request(
                        `${apiUrl}${extensionProgramId.value}/extend/`,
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


                    extensionModal?.hide();

                    window.location.reload();

                } catch (error) {
                    if (
                        error.status
                        === 409
                    ) {
                        showError(
                            extensionError,
                            "جلسات جدید دارای تداخل هستند. ابتدا Preview را بررسی و در صورت مجاز بودن Override کنید."
                        );

                        return;
                    }


                    showError(
                        extensionError,
                        error.message
                    );
                }
            }
        );


    /*
     * Programs table actions
     */

    const programsTableBody =
        document.getElementById(
            "programs-table-body"
        );


    programsTableBody
        ?.addEventListener(
            "click",
            async event => {
                const previewButton =
                    event.target.closest(
                        ".preview-program"
                    );

                const extendButton =
                    event.target.closest(
                        ".extend-program"
                    );


                if (extendButton) {
                    if (
                        !extensionModal
                    ) {
                        return;
                    }


                    extensionProgramId.value =
                        extendButton
                            .dataset
                            .id;


                    extensionProgramTitle
                        .textContent =
                        extendButton
                            .dataset
                            .title
                        || "تمدید برنامه";


                    extensionCurrentCount.value =
                        extendButton
                            .dataset
                            .sessionCount
                        || "0";


                    extensionCount.value =
                        "1";


                    resetExtensionPreview();

                    extensionModal.show();

                    return;
                }


                if (previewButton) {
                    try {
                        await loadPreview(
                            previewButton
                                .dataset
                                .id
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
});