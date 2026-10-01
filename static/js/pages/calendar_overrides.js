document.addEventListener("DOMContentLoaded", () => {
    const page = document.getElementById(
        "calendar-overrides-page"
    );

    if (!page) return;


    const apiUrl = page.dataset.apiUrl;
    const settingsUrl =
        page.dataset.settingsUrl;

    const officialHolidaysUrl =
        page.dataset.officialHolidaysUrl;

    const organizationsUrl =
        page.dataset.organizationsUrl;

    const isSuperuser =
        page.dataset.isSuperuser === "1";

    const canChange =
        page.dataset.canChange === "1";

    const canDelete =
        page.dataset.canDelete === "1";


    const organization =
        document.getElementById(
            "calendar-organization"
        );

    const body =
        document.getElementById(
            "calendar-overrides-body"
        );

    const errorBox =
        document.getElementById(
            "calendar-override-error"
        );

    const settingsForm =
        document.getElementById(
            "calendar-settings-form"
        );

    const openTime =
        document.getElementById(
            "calendar-open-time"
        );

    const closeTime =
        document.getElementById(
            "calendar-close-time"
        );


    const modal =
        new bootstrap.Modal(
            document.getElementById(
                "calendar-override-modal"
            )
        );

    const form =
        document.getElementById(
            "calendar-override-form"
        );

    const idInput =
        document.getElementById(
            "calendar-override-id"
        );

    const dateInput =
        document.getElementById(
            "calendar-override-date"
        );

    const statusInput =
        document.getElementById(
            "calendar-override-status"
        );

    const noteInput =
        document.getElementById(
            "calendar-override-note"
        );

    const formError =
        document.getElementById(
            "calendar-override-form-error"
        );


    function csrfToken() {
        return document.querySelector(
            "[name=csrfmiddlewaretoken]"
        )?.value;
    }


    function selectedOrganization() {
        if (!isSuperuser) {
            return null;
        }

        return organization.value;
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


        if (
            response.status === 204
        ) {
            return null;
        }


        const data =
            await response.json();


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


    async function loadOrganizations() {
        if (!organizationsUrl) {
            return;
        }

        const rows =
            await requestAll(
                `${organizationsUrl}?page_size=100`
            );

        organization.innerHTML = `
            <option value="">
                انتخاب مجموعه
            </option>
        `;

        rows.forEach(item => {
            const option =
                document.createElement(
                    "option"
                );

            option.value = item.id;
            option.textContent =
                item.name;

            organization.appendChild(
                option
            );
        });
    }


    function setClosedWeekdays(
        values
    ) {
        document.querySelectorAll(
            ".closed-weekday"
        ).forEach(input => {
            input.checked =
                values.includes(
                    Number(input.value)
                );
        });
    }


    function closedWeekdays() {
        return Array.from(
            document.querySelectorAll(
                ".closed-weekday:checked"
            )
        ).map(
            input =>
                Number(input.value)
        );
    }


    async function loadSettings() {
        const org =
            selectedOrganization();

        if (
            isSuperuser
            && !org
        ) {
            return;
        }


        const params =
            new URLSearchParams();

        if (org) {
            params.set(
                "organization",
                org
            );
        }


        const data =
            await request(
                `${settingsUrl}?${params}`
            );


        openTime.value =
            data.open_time.slice(
                0,
                5
            );

        closeTime.value =
            data.close_time.slice(
                0,
                5
            );

        setClosedWeekdays(
            data.closed_weekdays
            || []
        );
    }


    async function loadRows() {
        const org =
            selectedOrganization();

        if (
            isSuperuser
            && !org
        ) {
            body.innerHTML = "";
            return;
        }


        const params =
            new URLSearchParams({
                page_size: "100",
            });


        if (org) {
            params.set(
                "organization",
                org
            );
        }


        const rows =
            await requestAll(
                `${apiUrl}?${params}`
            );


        body.innerHTML = "";


        if (!rows.length) {
            body.innerHTML = `
                <tr>
                    <td
                        colspan="5"
                        class="text-center text-secondary py-4"
                    >
                        وضعیت استثنایی ثبت نشده است.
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


            if (
                canChange
                && item.source === "manual"
            ) {
                actions += `
                    <button
                        class="btn btn-sm btn-outline-primary edit-calendar-override"
                        data-id="${item.id}"
                    >
                        ویرایش
                    </button>
                `;
            }


            if (
                canDelete
                && item.source === "manual"
            ) {
                actions += `
                    <button
                        class="btn btn-sm btn-outline-danger delete-calendar-override"
                        data-id="${item.id}"
                    >
                        حذف
                    </button>
                `;
            }


            row.innerHTML = `
                <td>
                    ${new Date(
                        `${item.date}T00:00:00`
                    ).toLocaleDateString(
                        "fa-IR"
                    )}
                </td>

                <td>
                    <span class="badge ${
                        item.status === "holiday"
                            ? "text-bg-danger"
                            : "text-bg-success"
                    }">
                        ${escapeHtml(
                            item.status_display
                        )}
                    </span>
                </td>

                <td>
                    ${escapeHtml(
                        item.source_display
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


    settingsForm.addEventListener(
        "submit",
        async event => {
            event.preventDefault();

            hideError(errorBox);


            const payload = {
                open_time:
                    openTime.value,

                close_time:
                    closeTime.value,

                closed_weekdays:
                    closedWeekdays(),
            };


            if (isSuperuser) {
                payload.organization_id =
                    Number(
                        organization.value
                    );
            }


            try {
                await request(
                    settingsUrl,
                    {
                        method: "PATCH",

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

            } catch (error) {
                showError(
                    errorBox,
                    error.message
                );
            }
        }
    );


    document.getElementById(
        "create-calendar-override"
    )?.addEventListener(
        "click",
        () => {
            form.reset();

            idInput.value = "";

            hideError(formError);

            modal.show();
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
                date:
                    dateInput.value,

                status:
                    statusInput.value,

                note:
                    noteInput.value.trim(),
            };


            if (
                !id
                && isSuperuser
            ) {
                payload.organization_id =
                    Number(
                        organization.value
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

                await loadRows();

            } catch (error) {
                showError(
                    formError,
                    error.message
                );
            }
        }
    );


    body.addEventListener(
        "click",
        async event => {
            const edit =
                event.target.closest(
                    ".edit-calendar-override"
                );

            const remove =
                event.target.closest(
                    ".delete-calendar-override"
                );


            if (edit) {
                const item =
                    await request(
                        `${apiUrl}${edit.dataset.id}/`
                    );

                idInput.value =
                    item.id;

                dateInput.value =
                    item.date;

                statusInput.value =
                    item.status;

                noteInput.value =
                    item.note || "";

                modal.show();
            }


            if (remove) {
                if (
                    !confirm(
                        "این وضعیت روز حذف شود؟"
                    )
                ) {
                    return;
                }

                await request(
                    `${apiUrl}${remove.dataset.id}/`,
                    {
                        method: "DELETE",

                        headers: {
                            "X-CSRFToken":
                                csrfToken(),
                        },
                    }
                );

                await loadRows();
            }
        }
    );


    document.getElementById(
        "refresh-official-holidays"
    )?.addEventListener(
        "click",
        async event => {
            const button = event.currentTarget;
            hideError(errorBox);
            button.disabled = true;
            const originalText = button.textContent;
            button.textContent = "در حال به‌روزرسانی…";
            try {
                const result = await request(
                    `${officialHolidaysUrl}refresh/`,
                    {
                        method: "POST",
                        headers: {
                            "X-CSRFToken": csrfToken(),
                        },
                        body: JSON.stringify({}),
                    }
                );
                button.textContent = `به‌روزرسانی شد (${result.count || 0} تعطیلی)`;
                window.setTimeout(() => {
                    button.textContent = originalText;
                }, 2500);
            } catch (error) {
                showError(errorBox, error.message);
                button.textContent = originalText;
            } finally {
                button.disabled = false;
            }
        }
    );


    organization?.addEventListener(
        "change",
        async () => {
            try {
                await Promise.all([
                    loadSettings(),
                    loadRows(),
                ]);
            } catch (error) {
                showError(
                    errorBox,
                    error.message
                );
            }
        }
    );


    async function init() {
        try {
            await loadOrganizations();

            if (!isSuperuser) {
                await Promise.all([
                    loadSettings(),
                    loadRows(),
                ]);
            }

        } catch (error) {
            showError(
                errorBox,
                error.message
            );
        }
    }


    init();
});