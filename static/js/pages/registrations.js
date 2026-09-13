document.addEventListener("DOMContentLoaded", () => {
    const page = document.getElementById(
        "registrations-page"
    );

    if (!page) {
        return;
    }


    const apiUrl = page.dataset.apiUrl;
    const programsUrl = page.dataset.programsUrl;

    const canChange =
        page.dataset.canChange === "1";


    const body = document.getElementById(
        "registrations-body"
    );

    const searchInput = document.getElementById(
        "registration-search"
    );

    const statusFilter = document.getElementById(
        "registration-status"
    );

    const paymentStatusFilter =
        document.getElementById(
            "registration-payment-status"
        );

    const errorBox = document.getElementById(
        "registrations-error"
    );


    const paymentModalElement =
        document.getElementById(
            "payment-modal"
        );

    const paymentModal = paymentModalElement
        ? new bootstrap.Modal(
            paymentModalElement
        )
        : null;

    const paymentForm = document.getElementById(
        "payment-form"
    );

    const paymentRegistrationId =
        document.getElementById(
            "payment-registration-id"
        );

    const paymentAmount =
        document.getElementById(
            "payment-amount"
        );

    const paymentDate =
        document.getElementById(
            "payment-date"
        );

    const paymentMethod =
        document.getElementById(
            "payment-method"
        );

    const paymentNote =
        document.getElementById(
            "payment-note"
        );

    const paymentReceiptWrapper =
        document.getElementById(
            "payment-receipt-wrapper"
        );

    const paymentError =
        document.getElementById(
            "payment-error"
        );


    const confirmModalElement =
        document.getElementById(
            "confirm-registration-modal"
        );

    const confirmModal = confirmModalElement
        ? new bootstrap.Modal(
            confirmModalElement
        )
        : null;

    const confirmForm =
        document.getElementById(
            "confirm-registration-form"
        );

    const confirmRegistrationId =
        document.getElementById(
            "confirm-registration-id"
        );

    const confirmServiceId =
        document.getElementById(
            "confirm-registration-service"
        );

    const confirmProgram =
        document.getElementById(
            "confirm-registration-program"
        );

    const confirmError =
        document.getElementById(
            "confirm-registration-error"
        );


    const rejectModalElement =
        document.getElementById(
            "reject-registration-modal"
        );

    const rejectModal = rejectModalElement
        ? new bootstrap.Modal(
            rejectModalElement
        )
        : null;

    const rejectForm =
        document.getElementById(
            "reject-registration-form"
        );

    const rejectRegistrationId =
        document.getElementById(
            "reject-registration-id"
        );

    const rejectReason =
        document.getElementById(
            "reject-registration-reason"
        );

    const rejectError =
        document.getElementById(
            "reject-registration-error"
        );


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
        const div = document.createElement("div");

        div.textContent = value ?? "";

        return div.innerHTML;
    }


    function formatErrors(data) {
        if (typeof data === "string") {
            return data;
        }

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
            throw new Error(
                formatErrors(data) ||
                "خطایی رخ داد."
            );
        }


        return data;
    }


    async function requestAll(url) {
        let next = url;
        const results = [];


        while (next) {
            const data = await request(next);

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


    function formatAmount(value) {
        if (
            value === null ||
            value === undefined ||
            value === ""
        ) {
            return "—";
        }

        return Number(value)
            .toLocaleString("fa-IR");
    }


    function registrationBadge(item) {
        const classes = {
            pending_review:
                "text-bg-warning",

            confirmed:
                "text-bg-success",

            rejected:
                "text-bg-danger",

            cancelled:
                "text-bg-secondary",
        };


        return `
            <span class="badge ${
                classes[item.status]
                || "text-bg-secondary"
            }">
                ${escapeHtml(
                    item.status_display
                )}
            </span>
        `;
    }


    function paymentBadge(item) {
        const classes = {
            pending:
                "text-bg-secondary",

            receipt_received:
                "text-bg-warning",

            confirmed:
                "text-bg-success",

            refunded:
                "text-bg-info",
        };


        return `
            <span class="badge ${
                classes[item.payment_status]
                || "text-bg-secondary"
            }">
                ${escapeHtml(
                    item.payment_status_display
                )}
            </span>
        `;
    }


    async function loadRegistrations() {
        hideError(errorBox);


        const params =
            new URLSearchParams();


        if (searchInput.value.trim()) {
            params.set(
                "search",
                searchInput.value.trim()
            );
        }


        if (statusFilter.value) {
            params.set(
                "status",
                statusFilter.value
            );
        }


        if (paymentStatusFilter.value) {
            params.set(
                "payment_status",
                paymentStatusFilter.value
            );
        }


        params.set(
            "ordering",
            "-created_at"
        );

        params.set(
            "page_size",
            "100"
        );


        try {
            const registrations =
                await requestAll(
                    `${apiUrl}?${params}`
                );

            renderRegistrations(
                registrations
            );

        } catch (error) {
            showError(
                errorBox,
                error.message
            );
        }
    }


    function renderRegistrations(
        registrations
    ) {
        body.innerHTML = "";


        if (!registrations.length) {
            body.innerHTML = `
                <tr>
                    <td
                        colspan="10"
                        class="text-center text-secondary py-4"
                    >
                        ثبت‌نامی پیدا نشد.
                    </td>
                </tr>
            `;

            return;
        }


        registrations.forEach(
            (registration) => {
                const row =
                    document.createElement(
                        "tr"
                    );


                const receipt = registration.receipt
                    ? `
                        <a
                            href="${registration.receipt}"
                            target="_blank"
                            rel="noopener"
                            class="btn btn-sm btn-outline-secondary"
                        >
                            مشاهده
                        </a>
                    `
                    : "—";


                let actions = "";


                if (
                    canChange &&
                    registration.status
                    === "pending_review"
                ) {

                    if (
                        registration.payment_status
                        !== "confirmed"
                    ) {
                        actions += `
                            <button
                                type="button"
                                class="btn btn-sm btn-outline-success confirm-payment"
                                data-id="${registration.id}"
                            >
                                تأیید مالی
                            </button>
                        `;
                    }


                    if (
                        registration.payment_status
                        === "confirmed"
                    ) {
                        actions += `
                            <button
                                type="button"
                                class="btn btn-sm btn-success confirm-registration"
                                data-id="${registration.id}"
                            >
                                قطعی کردن
                            </button>
                        `;
                    }


                    actions += `
                        <button
                            type="button"
                            class="btn btn-sm btn-outline-danger reject-registration"
                            data-id="${registration.id}"
                        >
                            رد
                        </button>
                    `;
                }


                row.innerHTML = `
                    <td>
                        <strong>
                            ${escapeHtml(
                                registration.code
                            )}
                        </strong>
                    </td>

                    <td>
                        <div>
                            ${escapeHtml(
                                registration.parent.name
                            )}
                        </div>

                        <small class="text-secondary">
                            ${escapeHtml(
                                registration.parent.phone
                            )}
                        </small>
                    </td>

                    <td>
                        ${escapeHtml(
                            registration.child.name
                        )}
                    </td>

                    <td>
                        ${escapeHtml(
                            registration.service.title
                        )}
                    </td>

                    <td>
                        ${
                            registration.program
                                ? escapeHtml(
                                    registration.program.title
                                )
                                : "—"
                        }
                    </td>

                    <td>
                        ${registrationBadge(
                            registration
                        )}
                    </td>

                    <td>
                        ${paymentBadge(
                            registration
                        )}
                    </td>

                    <td>
                        ${formatAmount(
                            registration.amount
                        )}
                    </td>

                    <td>
                        ${receipt}
                    </td>

                    <td class="text-end">

                        <div class="d-flex gap-2 justify-content-end flex-wrap">
                            ${actions}
                        </div>

                    </td>
                `;


                body.appendChild(row);
            }
        );
    }


    async function openPaymentModal(id) {
        hideError(paymentError);

        const registration =
            await request(
                `${apiUrl}${id}/`
            );


        paymentForm.reset();

        paymentRegistrationId.value =
            registration.id;

        paymentAmount.value =
            registration.amount || "";

        paymentDate.value =
            registration.payment_date || "";


        if (registration.receipt) {
            paymentReceiptWrapper.innerHTML = `
                <a
                    href="${registration.receipt}"
                    target="_blank"
                    rel="noopener"
                    class="btn btn-outline-primary w-100"
                >
                    مشاهده رسید پرداخت
                </a>
            `;
        } else {
            paymentReceiptWrapper.innerHTML = `
                <div class="alert alert-warning mb-0">
                    برای این ثبت‌نام رسیدی ثبت نشده است.
                </div>
            `;
        }


        paymentModal.show();
    }


    async function openConfirmModal(id) {
        hideError(confirmError);


        const registration =
            await request(
                `${apiUrl}${id}/`
            );


        confirmRegistrationId.value =
            registration.id;

        confirmServiceId.value =
            registration.service.id;


        confirmProgram.innerHTML = `
            <option value="">
                انتخاب برنامه
            </option>
        `;


        const params =
            new URLSearchParams({
                service:
                    registration.service.id,

                status:
                    "active",

                page_size:
                    "100",
            });


        const programs =
            await requestAll(
                `${programsUrl}?${params}`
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
                    `${program.title} — ظرفیت ${program.effective_capacity}`;

                confirmProgram
                    .appendChild(option);
            }
        );


        if (
            registration.program &&
            programs.some(
                (program) =>
                    program.id ===
                    registration.program.id
            )
        ) {
            confirmProgram.value =
                registration.program.id;
        }


        confirmModal.show();
    }


    function openRejectModal(id) {
        rejectForm.reset();

        hideError(rejectError);

        rejectRegistrationId.value =
            id;

        rejectModal.show();
    }


    body.addEventListener(
        "click",
        async (event) => {
            const paymentButton =
                event.target.closest(
                    ".confirm-payment"
                );

            const confirmButton =
                event.target.closest(
                    ".confirm-registration"
                );

            const rejectButton =
                event.target.closest(
                    ".reject-registration"
                );


            try {
                if (paymentButton) {
                    await openPaymentModal(
                        paymentButton.dataset.id
                    );

                    return;
                }


                if (confirmButton) {
                    await openConfirmModal(
                        confirmButton.dataset.id
                    );

                    return;
                }


                if (rejectButton) {
                    openRejectModal(
                        rejectButton.dataset.id
                    );
                }

            } catch (error) {
                showError(
                    errorBox,
                    error.message
                );
            }
        }
    );


    paymentForm?.addEventListener(
        "submit",
        async (event) => {
            event.preventDefault();

            hideError(paymentError);


            try {
                await request(
                    `${apiUrl}${paymentRegistrationId.value}/confirm-payment/`,
                    {
                        method: "POST",

                        headers: {
                            "X-CSRFToken":
                                csrfToken(),
                        },

                        body: JSON.stringify({
                            amount:
                                Number(
                                    paymentAmount.value
                                ),

                            payment_date:
                                paymentDate.value,

                            method:
                                paymentMethod.value,

                            note:
                                paymentNote.value.trim(),
                        }),
                    }
                );


                paymentModal.hide();

                await loadRegistrations();

            } catch (error) {
                showError(
                    paymentError,
                    error.message
                );
            }
        }
    );


    confirmForm?.addEventListener(
        "submit",
        async (event) => {
            event.preventDefault();

            hideError(confirmError);


            try {
                await request(
                    `${apiUrl}${confirmRegistrationId.value}/confirm/`,
                    {
                        method: "POST",

                        headers: {
                            "X-CSRFToken":
                                csrfToken(),
                        },

                        body: JSON.stringify({
                            program_id:
                                Number(
                                    confirmProgram.value
                                ),
                        }),
                    }
                );


                confirmModal.hide();

                await loadRegistrations();

            } catch (error) {
                showError(
                    confirmError,
                    error.message
                );
            }
        }
    );


    rejectForm?.addEventListener(
        "submit",
        async (event) => {
            event.preventDefault();

            hideError(rejectError);


            try {
                await request(
                    `${apiUrl}${rejectRegistrationId.value}/reject/`,
                    {
                        method: "POST",

                        headers: {
                            "X-CSRFToken":
                                csrfToken(),
                        },

                        body: JSON.stringify({
                            reason:
                                rejectReason
                                    .value
                                    .trim(),
                        }),
                    }
                );


                rejectModal.hide();

                await loadRegistrations();

            } catch (error) {
                showError(
                    rejectError,
                    error.message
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

            searchTimer = setTimeout(
                loadRegistrations,
                300
            );
        }
    );


    statusFilter.addEventListener(
        "change",
        loadRegistrations
    );


    paymentStatusFilter.addEventListener(
        "change",
        loadRegistrations
    );


    loadRegistrations();
});