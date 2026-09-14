document.addEventListener("DOMContentLoaded", () => {
    const page =
        document.getElementById(
            "instructor-unavailability-page"
        );

    if (!page) return;


    const apiUrl =
        page.dataset.apiUrl;

    const instructorsUrl =
        page.dataset.instructorsUrl;

    const organizationsUrl =
        page.dataset.organizationsUrl;

    const isSuperuser =
        page.dataset.isSuperuser === "1";

    const canChange =
        page.dataset.canChange === "1";

    const canDelete =
        page.dataset.canDelete === "1";


    const body =
        document.getElementById(
            "unavailability-body"
        );

    const errorBox =
        document.getElementById(
            "unavailability-error"
        );

    const organizationFilter =
        document.getElementById(
            "unavailability-organization-filter"
        );

    const instructorFilter =
        document.getElementById(
            "unavailability-instructor-filter"
        );

    const repeatFilter =
        document.getElementById(
            "unavailability-repeat-filter"
        );


    const modal =
        new bootstrap.Modal(
            document.getElementById(
                "unavailability-modal"
            )
        );


    const form =
        document.getElementById(
            "unavailability-form"
        );

    const idInput =
        document.getElementById(
            "unavailability-id"
        );

    const organizationInput =
        document.getElementById(
            "unavailability-organization"
        );

    const instructorInput =
        document.getElementById(
            "unavailability-instructor"
        );

    const dateInput =
        document.getElementById(
            "unavailability-date"
        );

    const startInput =
        document.getElementById(
            "unavailability-start"
        );

    const endInput =
        document.getElementById(
            "unavailability-end"
        );

    const repeatInput =
        document.getElementById(
            "unavailability-repeat"
        );

    const noteInput =
        document.getElementById(
            "unavailability-note"
        );

    const formError =
        document.getElementById(
            "unavailability-form-error"
        );


    function csrfToken() {
        return document.querySelector(
            "[name=csrfmiddlewaretoken]"
        )?.value;
    }


    function escapeHtml(value) {
        const div =
            document.createElement("div");

        div.textContent =
            value ?? "";

        return div.innerHTML;
    }


    function showError(
        element,
        message
    ) {
        element.textContent = message;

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

        return new Date(
            `${value}T00:00:00`
        ).toLocaleDateString(
            "fa-IR"
        );
    }


    async function loadOrganizations() {
        if (!organizationsUrl) {
            return;
        }

        const rows =
            await requestAll(
                `${organizationsUrl}?page_size=100`
            );


        const options = rows.map(
            item => `
                <option value="${item.id}">
                    ${escapeHtml(item.name)}
                </option>
            `
        ).join("");


        organizationFilter.insertAdjacentHTML(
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


    async function loadInstructors(
        organizationId = null,
        target = null,
    ) {
        const params =
            new URLSearchParams({
                page_size: "100",
                is_active: "true",
                membership_active: "true",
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


        const rows =
            await requestAll(
                `${instructorsUrl}?${params}`
            );


        const options = rows.map(
            item => `
                <option value="${item.id}">
                    ${escapeHtml(
                        item.full_name
                    )}
                </option>
            `
        ).join("");


        if (
            !target
            || target === instructorFilter
        ) {
            instructorFilter.innerHTML = `
                <option value="">
                    همه مربیان
                </option>
                ${options}
            `;
        }


        if (
            !target
            || target === instructorInput
        ) {
            instructorInput.innerHTML = `
                <option value="">
                    انتخاب مربی
                </option>
                ${options}
            `;
        }
    }


    async function loadRows() {
        hideError(errorBox);

        const params =
            new URLSearchParams({
                page_size: "100",
                ordering: "-date",
            });


        if (
            organizationFilter?.value
        ) {
            params.set(
                "organization",
                organizationFilter.value
            );
        }


        if (instructorFilter.value) {
            params.set(
                "instructor",
                instructorFilter.value
            );
        }


        if (repeatFilter.value) {
            params.set(
                "repeat_mode",
                repeatFilter.value
            );
        }


        try {
            const rows =
                await requestAll(
                    `${apiUrl}?${params}`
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
                        colspan="${isSuperuser ? 7 : 6}"
                        class="text-center text-secondary py-4"
                    >
                        محدودیتی ثبت نشده است.
                    </td>
                </tr>
            `;

            return;
        }


        rows.forEach(item => {
            const row =
                document.createElement(
                    "tr"
                );


            let actions = "";


            if (canChange) {
                actions += `
                    <button
                        type="button"
                        class="btn btn-sm btn-outline-primary edit-unavailability"
                        data-id="${item.id}"
                    >
                        ویرایش
                    </button>
                `;
            }


            if (canDelete) {
                actions += `
                    <button
                        type="button"
                        class="btn btn-sm btn-outline-danger delete-unavailability"
                        data-id="${item.id}"
                    >
                        حذف
                    </button>
                `;
            }


            row.innerHTML = `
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
                        item.instructor.full_name
                    )}
                </td>

                <td>
                    ${formatDate(
                        item.date
                    )}
                </td>

                <td>
                    ${escapeHtml(
                        item.start_time
                    )}
                    تا
                    ${escapeHtml(
                        item.end_time
                    )}
                </td>

                <td>
                    ${escapeHtml(
                        item.repeat_mode_display
                    )}
                </td>

                <td>
                    ${escapeHtml(
                        item.note || "—"
                    )}
                </td>

                <td>
                    <div class="d-flex gap-2">
                        ${actions}
                    </div>
                </td>
            `;


            body.appendChild(row);
        });
    }


    function resetForm() {
        form.reset();

        idInput.value = "";

        startInput.value =
            "17:00";

        endInput.value =
            "21:00";

        repeatInput.value =
            "once";

        hideError(formError);
    }


    document
        .getElementById(
            "create-unavailability-button"
        )
        ?.addEventListener(
            "click",
            async () => {
                resetForm();

                document.getElementById(
                    "unavailability-modal-title"
                ).textContent =
                    "ثبت محدودیت مربی";


                if (
                    isSuperuser
                    && organizationInput.value
                ) {
                    await loadInstructors(
                        organizationInput.value,
                        instructorInput
                    );
                }

                modal.show();
            }
        );


    organizationInput?.addEventListener(
        "change",
        async () => {
            await loadInstructors(
                organizationInput.value,
                instructorInput
            );
        }
    );


    organizationFilter?.addEventListener(
        "change",
        async () => {
            await loadInstructors(
                organizationFilter.value,
                instructorFilter
            );

            await loadRows();
        }
    );


    instructorFilter.addEventListener(
        "change",
        loadRows
    );


    repeatFilter.addEventListener(
        "change",
        loadRows
    );


    body.addEventListener(
        "click",
        async event => {
            const editButton =
                event.target.closest(
                    ".edit-unavailability"
                );

            const deleteButton =
                event.target.closest(
                    ".delete-unavailability"
                );


            if (editButton) {
                try {
                    const item =
                        await request(
                            `${apiUrl}${editButton.dataset.id}/`
                        );


                    resetForm();

                    idInput.value =
                        item.id;


                    if (
                        organizationInput
                    ) {
                        organizationInput.value =
                            item.organization.id;

                        organizationInput.disabled =
                            true;

                        await loadInstructors(
                            item.organization.id,
                            instructorInput
                        );
                    }


                    instructorInput.value =
                        item.instructor.id;

                    dateInput.value =
                        item.date;

                    startInput.value =
                        item.start_time.slice(
                            0,
                            5
                        );

                    endInput.value =
                        item.end_time.slice(
                            0,
                            5
                        );

                    repeatInput.value =
                        item.repeat_mode;

                    noteInput.value =
                        item.note || "";


                    document.getElementById(
                        "unavailability-modal-title"
                    ).textContent =
                        "ویرایش محدودیت";


                    modal.show();

                } catch (error) {
                    showError(
                        errorBox,
                        error.message
                    );
                }
            }


            if (deleteButton) {
                if (
                    !confirm(
                        "این محدودیت حذف شود؟"
                    )
                ) {
                    return;
                }


                try {
                    await request(
                        `${apiUrl}${deleteButton.dataset.id}/`,
                        {
                            method: "DELETE",

                            headers: {
                                "X-CSRFToken":
                                    csrfToken(),
                            },
                        }
                    );

                    await loadRows();

                } catch (error) {
                    showError(
                        errorBox,
                        error.message
                    );
                }
            }
        }
    );


    form.addEventListener(
        "submit",
        async event => {
            event.preventDefault();

            hideError(formError);


            const id =
                idInput.value;


            const payload = {
                instructor_id:
                    Number(
                        instructorInput.value
                    ),

                date:
                    dateInput.value,

                start_time:
                    startInput.value,

                end_time:
                    endInput.value,

                repeat_mode:
                    repeatInput.value,

                note:
                    noteInput.value.trim(),
            };


            if (
                !id
                && organizationInput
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


                modal.hide();

                if (organizationInput) {
                    organizationInput.disabled =
                        false;
                }

                await loadRows();

            } catch (error) {
                showError(
                    formError,
                    error.message
                );
            }
        }
    );


    document
        .getElementById(
            "unavailability-modal"
        )
        .addEventListener(
            "hidden.bs.modal",
            () => {
                if (
                    organizationInput
                ) {
                    organizationInput.disabled =
                        false;
                }
            }
        );


    async function init() {
        try {
            await loadOrganizations();
            await loadInstructors();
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