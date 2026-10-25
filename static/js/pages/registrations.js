document.addEventListener("DOMContentLoaded", () => {
    const page = document.getElementById(
        "registrations-page"
    );

    if (!page) {
        return;
    }


    const apiUrl = page.dataset.apiUrl;
    const programsUrl = page.dataset.programsUrl;
    const parentsUrl = page.dataset.parentsUrl;
    const childrenUrl = page.dataset.childrenUrl;
    const canAdd = page.dataset.canAdd === "1";
    const createRegistrationElement =
        document.getElementById("create-registration-modal");
    const createRegistrationModal = createRegistrationElement
        ? new bootstrap.Modal(createRegistrationElement)
        : null;
    const createRegistrationForm =
        document.getElementById("create-registration-form");
    const newParent = document.getElementById("new-registration-parent");
    const newChild = document.getElementById("new-registration-child");
    const newProgram = document.getElementById("new-registration-program");
    const newNote = document.getElementById("new-registration-note");
    const newRegistrationError =
        document.getElementById("new-registration-error");
    const newRegistrationSuccess =
        document.getElementById("registration-create-success");
    const newRegistrationSubmit =
        document.getElementById("new-registration-submit");
    const newProgramHint =
        document.getElementById("new-registration-program-hint");
    let availableParents = [];
    let availablePrograms = [];
    let childrenRequestNumber = 0;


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


    function setSelectPrompt(select, message) {
        select.innerHTML = "";
        const option = document.createElement("option");
        option.value = "";
        option.textContent = message;
        select.appendChild(option);
        select.value = "";
    }

    function selectedParent() {
        return availableParents.find(
            parent => String(parent.id) === newParent.value
        );
    }

    function selectedProgram() {
        return availablePrograms.find(
            program => String(program.id) === newProgram.value
        );
    }

    function refreshProgramSelect() {
        if (!newProgram) return;
        const previous = newProgram.value;
        const parent = selectedParent();
        setSelectPrompt(newProgram, "انتخاب خدمت فعال...");
        if (!parent) {
            newProgram.disabled = true;
            newProgramHint.textContent = "ابتدا والد را انتخاب کنید.";
            return;
        }

        const options = availablePrograms.filter(program =>
            String(program.organization?.id) === String(parent.organization?.id)
        );
        options.sort((a, b) =>
            (a.title || "").localeCompare(b.title || "", "fa")
        );
        options.forEach(program => {
            const option = document.createElement("option");
            option.value = String(program.id);
            option.textContent = `${program.title} — ${program.service?.title || "دسته‌بندی نامشخص"}`;
            newProgram.appendChild(option);
        });
        if (options.some(program => String(program.id) === previous)) {
            newProgram.value = previous;
        }
        newProgram.disabled = options.length === 0;
        newProgramHint.textContent = options.length
            ? "خدمت را انتخاب کنید؛ دسته‌بندی آن به‌صورت خودکار ثبت می‌شود."
            : "برای این مجموعه هیچ خدمت فعالی وجود ندارد. ابتدا یک خدمت را فعال کنید.";
    }

    async function refreshChildSelect(preselectedId = "") {
        if (!newChild) return;
        const sequence = ++childrenRequestNumber;
        const parentId = newParent.value;
        setSelectPrompt(newChild, parentId ? "در حال بارگذاری کودکان..." : "ابتدا والد را انتخاب کنید");
        newChild.disabled = true;
        if (!parentId) return;
        try {
            const children = await requestAll(
                `${childrenUrl}?parent=${encodeURIComponent(parentId)}&page_size=100`
            );
            if (sequence !== childrenRequestNumber) return;
            setSelectPrompt(newChild, "انتخاب کودک...");
            children.forEach(child => {
                const option = document.createElement("option");
                option.value = String(child.id);
                option.textContent = child.name;
                newChild.appendChild(option);
            });
            if (children.some(child => String(child.id) === String(preselectedId))) {
                newChild.value = String(preselectedId);
            }
            newChild.disabled = children.length === 0;
            if (!children.length) {
                showError(newRegistrationError,
                    "این خانواده هنوز کودکی ندارد؛ از بخش خانواده‌ها کودک را اضافه کنید."
                );
            } else {
                hideError(newRegistrationError);
            }
        } catch (error) {
            if (sequence === childrenRequestNumber) {
                setSelectPrompt(newChild, "خطا در دریافت کودکان");
                showError(newRegistrationError, error.message);
            }
        }
    }

    async function openCreateRegistrationModal(parentId = "", childId = "") {
        if (!canAdd || !createRegistrationModal) return;
        createRegistrationForm.reset();
        hideError(newRegistrationError);
        setSelectPrompt(newParent, "در حال بارگذاری خانواده‌ها...");
        setSelectPrompt(newChild, "ابتدا والد را انتخاب کنید");
        setSelectPrompt(newProgram, "در حال بارگذاری خدمات...");
        newChild.disabled = true;
        newProgram.disabled = true;
        newRegistrationSubmit.disabled = true;
        createRegistrationModal.show();
        try {
            [availableParents, availablePrograms] = await Promise.all([
                requestAll(`${parentsUrl}?page_size=100`),
                requestAll(`${programsUrl}?status=active&page_size=100`),
            ]);
            setSelectPrompt(newParent, "انتخاب والد...");
            availableParents.forEach(parent => {
                const option = document.createElement("option");
                option.value = String(parent.id);
                option.textContent = `${parent.name} — ${parent.phone}`;
                newParent.appendChild(option);
            });
            if (availableParents.some(parent => String(parent.id) === String(parentId))) {
                newParent.value = String(parentId);
            }
            refreshProgramSelect();
            await refreshChildSelect(childId);
            newRegistrationSubmit.disabled = false;
            if (!availableParents.length) {
                showError(newRegistrationError,
                    "هنوز خانواده‌ای ثبت نشده است. ابتدا از بخش خانواده‌ها، والد و کودک را ثبت کنید."
                );
            }
        } catch (error) {
            showError(newRegistrationError, error.message);
        }
    }

    newParent?.addEventListener("change", () => {
        refreshProgramSelect();
        refreshChildSelect();
    });

    document.getElementById("create-registration-button")?.addEventListener(
        "click", () => openCreateRegistrationModal()
    );

    createRegistrationForm?.addEventListener("submit", async event => {
        event.preventDefault();
        hideError(newRegistrationError);
        const program = selectedProgram();
        const parent = selectedParent();
        if (!program || !parent || !newChild.value) {
            showError(newRegistrationError, "والد، کودک و خدمت را انتخاب کنید.");
            return;
        }
        newRegistrationSubmit.disabled = true;
        try {
            const registration = await request(apiUrl, {
                method: "POST",
                headers: { "X-CSRFToken": csrfToken() },
                body: JSON.stringify({
                    parent_id: Number(parent.id),
                    child_id: Number(newChild.value),
                    service_id: Number(program.service.id),
                    program_id: Number(program.id),
                    note: newNote.value.trim(),
                    ...(parent.organization?.id && page.dataset.isSuperuser === "1"
                        ? { organization_id: Number(parent.organization.id) }
                        : {}),
                }),
            });
            createRegistrationModal.hide();
            searchInput.value = "";
            statusFilter.value = "";
            paymentStatusFilter.value = "";
            newRegistrationSuccess.textContent =
                `ثبت‌نام ${registration.code} ساخته شد. برای حضور و غیاب، پس از تأیید مالی آن را قطعی کنید.`;
            newRegistrationSuccess.classList.remove("d-none");
            await loadRegistrations();
        } catch (error) {
            showError(newRegistrationError, error.message);
        } finally {
            newRegistrationSubmit.disabled = false;
        }
    });

    if (canAdd && createRegistrationModal) {
        const query = new URLSearchParams(window.location.search);
        const parentId = query.get("parent");
        const childId = query.get("child");
        if (parentId && childId && /^\d+$/.test(parentId) && /^\d+$/.test(childId)) {
            openCreateRegistrationModal(parentId, childId);
        }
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
                انتخاب خدمت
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
                    `${program.title} — ظرفیت ${program.capacity}`;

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