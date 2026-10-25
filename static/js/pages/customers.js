document.addEventListener("DOMContentLoaded", () => {
    const page = document.getElementById(
        "customers-page"
    );

    if (!page) {
        return;
    }


    const parentsUrl = page.dataset.parentsUrl;
    const childrenUrl = page.dataset.childrenUrl;
    const registrationsUrl =
        page.dataset.registrationsUrl;
    const registerChildUrl =
        page.dataset.registerChildUrl;

    const organizationsUrl =
        page.dataset.organizationsUrl;

    const isSuperuser =
        page.dataset.isSuperuser === "1";

    const canChangeParent =
        page.dataset.canChangeParent === "1";

    const canChangeChild =
        page.dataset.canChangeChild === "1";


    const body = document.getElementById(
        "parents-body"
    );

    const searchInput = document.getElementById(
        "parent-search"
    );

    const errorBox = document.getElementById(
        "customers-error"
    );


    const parentModal =
        new bootstrap.Modal(
            document.getElementById(
                "parent-modal"
            )
        );

    const familyModal =
        new bootstrap.Modal(
            document.getElementById(
                "family-modal"
            )
        );

    const childModal =
        new bootstrap.Modal(
            document.getElementById(
                "child-modal"
            )
        );


    const parentForm =
        document.getElementById(
            "parent-form"
        );

    const parentId =
        document.getElementById(
            "parent-id"
        );

    const parentOrganization =
        document.getElementById(
            "parent-organization"
        );

    const parentName =
        document.getElementById(
            "parent-name"
        );

    const parentPhone =
        document.getElementById(
            "parent-phone"
        );

    const parentPhone2 =
        document.getElementById(
            "parent-phone2"
        );

    const parentCity =
        document.getElementById(
            "parent-city"
        );

    const preferredContact =
        document.getElementById(
            "parent-preferred-contact"
        );

    const preferredTrigger =
        document.getElementById(
            "parent-preferred-trigger"
        );

    const preferredLabel =
        document.getElementById(
            "parent-preferred-label"
        );

    const parentModalElement =
        document.getElementById("parent-modal");

    const messengerId =
        document.getElementById(
            "parent-messenger-id"
        );

    const parentNote =
        document.getElementById(
            "parent-note"
        );

    const parentFormError =
        document.getElementById(
            "parent-form-error"
        );

    const parentModalTitle =
        document.getElementById(
            "parent-modal-title"
        );


    const familyParentId =
        document.getElementById(
            "family-parent-id"
        );

    const familyTitle =
        document.getElementById(
            "family-modal-title"
        );

    const familyError =
        document.getElementById(
            "family-error"
        );

    const childrenBody =
        document.getElementById(
            "children-body"
        );

    const registrationsBody =
        document.getElementById(
            "family-registrations-body"
        );


    const childForm =
        document.getElementById(
            "child-form"
        );

    const childId =
        document.getElementById(
            "child-id"
        );

    const childName =
        document.getElementById(
            "child-name"
        );

    const childBirthDate =
        document.getElementById(
            "child-birth-date"
        );

    const childGender =
        document.getElementById(
            "child-gender"
        );

    const childConcern =
        document.getElementById(
            "child-concern"
        );

    const childError =
        document.getElementById(
            "child-form-error"
        );

    const childModalTitle =
        document.getElementById(
            "child-modal-title"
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


    function escapeHtml(value) {
        const div = document.createElement("div");

        div.textContent = value ?? "";

        return div.innerHTML;
    }


    async function request(url, options = {}) {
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
                data.detail ||
                Object.values(data)
                    .flat(Infinity)
                    .join(" ") ||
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


    // Render the preferred-contact options in the modal root, outside its
    // scrolling body. Native select popups may be clipped/misplaced when
    // the dialog body has overflow and the form has been scrolled.
    const preferredMenu = document.createElement("div");
    preferredMenu.id = "parent-preferred-options";
    preferredMenu.className = "parent-preferred-menu";
    preferredMenu.setAttribute("role", "listbox");
    preferredMenu.setAttribute("aria-labelledby", "parent-preferred-title");
    preferredMenu.hidden = true;
    parentModalElement.appendChild(preferredMenu);

    function updatePreferredLabel() {
        const option = preferredContact.selectedOptions[0];
        preferredLabel.textContent = option?.textContent.trim() || "بدون انتخاب";
    }

    function closePreferredMenu(returnFocus = false) {
        if (preferredMenu.hidden) return;
        preferredMenu.hidden = true;
        preferredTrigger.setAttribute("aria-expanded", "false");
        if (returnFocus) preferredTrigger.focus();
    }

    function positionPreferredMenu() {
        if (preferredMenu.hidden) return;
        const rect = preferredTrigger.getBoundingClientRect();
        const gap = 4;
        const edge = 8;
        const availableBelow = window.innerHeight - rect.bottom - edge - gap;
        const availableAbove = rect.top - edge - gap;
        const above = availableBelow < 175 && availableAbove > availableBelow;
        const available = Math.max(0, above ? availableAbove : availableBelow);
        const menuHeight = Math.min(250, available, preferredMenu.scrollHeight);
        preferredMenu.style.width = `${Math.min(rect.width, window.innerWidth - edge * 2)}px`;
        preferredMenu.style.left = `${Math.max(edge, Math.min(rect.left, window.innerWidth - rect.width - edge))}px`;
        preferredMenu.style.maxHeight = `${Math.max(0, Math.min(250, available))}px`;
        preferredMenu.style.top = `${above ? rect.top - menuHeight - gap : rect.bottom + gap}px`;
    }

    function openPreferredMenu() {
        preferredMenu.replaceChildren();
        for (const option of preferredContact.options) {
            const item = document.createElement("button");
            item.type = "button";
            item.className = "parent-preferred-option";
            item.dataset.value = option.value;
            item.textContent = option.textContent.trim();
            item.setAttribute("role", "option");
            item.setAttribute("aria-selected", option.selected ? "true" : "false");
            item.tabIndex = -1;
            preferredMenu.appendChild(item);
        }
        preferredMenu.hidden = false;
        preferredTrigger.setAttribute("aria-expanded", "true");
        positionPreferredMenu();
        const selected = preferredMenu.querySelector('[aria-selected="true"]');
        (selected || preferredMenu.firstElementChild)?.focus();
        selected?.scrollIntoView({ block: "nearest" });
    }

    preferredTrigger.addEventListener("click", () => {
        if (preferredMenu.hidden) openPreferredMenu();
        else closePreferredMenu();
    });

    preferredMenu.addEventListener("click", event => {
        const option = event.target.closest("[data-value]");
        if (!option) return;
        preferredContact.value = option.dataset.value;
        preferredContact.dispatchEvent(new Event("change", { bubbles: true }));
        updatePreferredLabel();
        closePreferredMenu(true);
    });

    preferredMenu.addEventListener("keydown", event => {
        const options = [...preferredMenu.querySelectorAll("[data-value]")];
        const index = options.indexOf(document.activeElement);
        if (event.key === "Escape") {
            event.preventDefault();
            closePreferredMenu(true);
        } else if (event.key === "ArrowDown" || event.key === "ArrowUp") {
            event.preventDefault();
            const step = event.key === "ArrowDown" ? 1 : -1;
            options[(index + step + options.length) % options.length]?.focus();
        } else if (event.key === "Home" || event.key === "End") {
            event.preventDefault();
            options[event.key === "Home" ? 0 : options.length - 1]?.focus();
        } else if (event.key === "Tab") {
            closePreferredMenu();
        }
    });

    preferredTrigger.addEventListener("keydown", event => {
        if (["ArrowDown", "ArrowUp", "Enter", " "].includes(event.key)) {
            event.preventDefault();
            if (preferredMenu.hidden) openPreferredMenu();
        } else if (event.key === "Escape") {
            closePreferredMenu();
        }
    });

    document.addEventListener("pointerdown", event => {
        if (!preferredMenu.contains(event.target)
            && !preferredTrigger.contains(event.target)) {
            closePreferredMenu();
        }
    });

    parentModalElement.addEventListener("hidden.bs.modal", () => {
        closePreferredMenu();
    });
    parentModalElement.addEventListener("scroll", positionPreferredMenu, true);
    window.addEventListener("resize", positionPreferredMenu);
    preferredContact.addEventListener("change", updatePreferredLabel);
    updatePreferredLabel();

    function contactMethods() {
        return Array.from(
            document.querySelectorAll(
                ".parent-contact-method:checked"
            )
        ).map(
            checkbox => checkbox.value
        );
    }


    function setContactMethods(values) {
        document.querySelectorAll(
            ".parent-contact-method"
        ).forEach(
            checkbox => {
                checkbox.checked =
                    values.includes(
                        checkbox.value
                    );
            }
        );
    }


    async function loadOrganizations() {
        if (!organizationsUrl) {
            return;
        }

        const organizations =
            await requestAll(
                `${organizationsUrl}?page_size=100`
            );

        parentOrganization.innerHTML = `
            <option value="">
                انتخاب کنید
            </option>
        `;

        organizations.forEach(
            organization => {
                const option =
                    document.createElement(
                        "option"
                    );

                option.value =
                    organization.id;

                option.textContent =
                    organization.name;

                parentOrganization
                    .appendChild(option);
            }
        );
    }


    async function loadParents() {
        hideError(errorBox);

        const params =
            new URLSearchParams({
                page_size: "100",
            });

        if (searchInput.value.trim()) {
            params.set(
                "search",
                searchInput.value.trim()
            );
        }

        try {
            const parents =
                await requestAll(
                    `${parentsUrl}?${params}`
                );

            renderParents(parents);

        } catch (error) {
            showError(
                errorBox,
                error.message
            );
        }
    }


    function renderParents(parents) {
        body.innerHTML = "";

        if (!parents.length) {
            body.innerHTML = `
                <tr>
                    <td
                        colspan="${isSuperuser ? 6 : 5}"
                        class="text-center text-secondary py-4"
                    >
                        خانواده‌ای پیدا نشد.
                    </td>
                </tr>
            `;

            return;
        }


        parents.forEach(parent => {
            const row =
                document.createElement("tr");


            let organization = "";

            if (isSuperuser) {
                organization = `
                    <td>
                        ${escapeHtml(
                            parent.organization.name
                        )}
                    </td>
                `;
            }


            let actions = `
                <button
                    class="btn btn-sm btn-outline-secondary open-family"
                    data-id="${parent.id}"
                >
                    پرونده
                </button>
            `;


            if (canChangeParent) {
                actions += `
                    <button
                        class="btn btn-sm btn-outline-primary edit-parent"
                        data-id="${parent.id}"
                    >
                        ویرایش
                    </button>
                `;
            }


            row.innerHTML = `
                ${organization}

                <td>
                    ${escapeHtml(parent.name)}
                </td>

                <td>
                    ${escapeHtml(parent.phone)}
                </td>

                <td>
                    ${escapeHtml(
                        parent.city || "—"
                    )}
                </td>

                <td>
                    ${escapeHtml(
                        parent.preferred_contact ||
                        "—"
                    )}
                </td>

                <td class="text-end">

                    <div class="d-flex gap-2 justify-content-end">
                        ${actions}
                    </div>

                </td>
            `;

            body.appendChild(row);
        });
    }


    function resetParentForm() {
        closePreferredMenu();
        parentForm.reset();
        updatePreferredLabel();
        parentId.value = "";

        if (parentOrganization) {
            parentOrganization.disabled =
                false;
        }

        setContactMethods([]);

        hideError(parentFormError);
    }


    document.getElementById(
        "create-parent-button"
    )?.addEventListener(
        "click",
        () => {
            resetParentForm();

            parentModalTitle.textContent =
                "افزودن والد";

            parentModal.show();
        }
    );


    parentForm.addEventListener(
        "submit",
        async event => {
            event.preventDefault();

            hideError(parentFormError);

            const id = parentId.value;


            const payload = {
                name:
                    parentName.value.trim(),

                phone:
                    parentPhone.value.trim(),

                phone2:
                    parentPhone2.value.trim(),

                city:
                    parentCity.value.trim(),

                contact_methods:
                    contactMethods(),

                preferred_contact:
                    preferredContact.value,

                messenger_id:
                    messengerId.value.trim(),

                note:
                    parentNote.value.trim(),
            };


            if (
                !id &&
                parentOrganization
            ) {
                payload.organization_id =
                    Number(
                        parentOrganization.value
                    );
            }


            try {
                await request(
                    id
                        ? `${parentsUrl}${id}/`
                        : parentsUrl,
                    {
                        method:
                            id ? "PATCH" : "POST",

                        headers: {
                            "X-CSRFToken":
                                csrfToken(),
                        },

                        body:
                            JSON.stringify(payload),
                    }
                );

                parentModal.hide();

                await loadParents();

            } catch (error) {
                showError(
                    parentFormError,
                    error.message
                );
            }
        }
    );


    async function openFamily(id) {
        hideError(familyError);

        const parent =
            await request(
                `${parentsUrl}${id}/`
            );

        familyParentId.value =
            parent.id;

        familyTitle.textContent =
            `پرونده ${parent.name}`;


        await Promise.all([
            loadChildren(parent.id),
            loadRegistrations(parent.id),
        ]);

        familyModal.show();
    }


    async function loadChildren(parentId) {
        const children =
            await requestAll(
                `${childrenUrl}?parent=${parentId}&page_size=100`
            );

        childrenBody.innerHTML = "";


        if (!children.length) {
            childrenBody.innerHTML = `
                <tr>
                    <td
                        colspan="5"
                        class="text-center text-secondary"
                    >
                        کودکی ثبت نشده است.
                    </td>
                </tr>
            `;

            return;
        }


        children.forEach(child => {
            const row =
                document.createElement("tr");

            const actions =
                canChangeChild
                    ? `
                        <button
                            class="btn btn-sm btn-outline-primary edit-child"
                            data-id="${child.id}"
                        >
                            ویرایش
                        </button>
                    `
                    : "";


            const registrationAction = registerChildUrl
                ? `<a class="btn btn-sm btn-outline-success" href="${registerChildUrl}?parent=${encodeURIComponent(parentId)}&child=${encodeURIComponent(child.id)}">ثبت‌نام در خدمت</a>`
                : "";

            row.innerHTML = `
                <td>
                    ${escapeHtml(child.name)}
                </td>

                <td>
                    ${escapeHtml(
                        PileJalali.formatDate(child.birth_date)
                    )}
                </td>

                <td>
                    ${escapeHtml(
                        child.gender_display || "—"
                    )}
                </td>

                <td>
                    ${escapeHtml(
                        child.concern || "—"
                    )}
                </td>

                <td>
                    <div class="d-flex gap-2 flex-wrap">
                        ${registrationAction}
                        ${actions}
                    </div>
                </td>
            `;

            childrenBody.appendChild(row);
        });
    }


    async function loadRegistrations(
        parentId
    ) {
        const registrations =
            await requestAll(
                `${registrationsUrl}?parent=${parentId}&page_size=100`
            );

        registrationsBody.innerHTML = "";


        if (!registrations.length) {
            registrationsBody.innerHTML = `
                <tr>
                    <td
                        colspan="6"
                        class="text-center text-secondary"
                    >
                        ثبت‌نامی وجود ندارد.
                    </td>
                </tr>
            `;

            return;
        }


        registrations.forEach(
            registration => {
                const row =
                    document.createElement(
                        "tr"
                    );

                row.innerHTML = `
                    <td>
                        ${escapeHtml(
                            registration.code
                        )}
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
                        ${escapeHtml(
                            registration.status_display
                        )}
                    </td>

                    <td>
                        ${escapeHtml(
                            registration.payment_status_display
                        )}
                    </td>
                `;

                registrationsBody
                    .appendChild(row);
            }
        );
    }


    document.getElementById(
        "create-child-button"
    )?.addEventListener(
        "click",
        () => {
            childForm.reset();

            childId.value = "";

            hideError(childError);

            childModalTitle.textContent =
                "افزودن کودک";

            childModal.show();
        }
    );


    childForm.addEventListener(
        "submit",
        async event => {
            event.preventDefault();

            hideError(childError);

            const id = childId.value;


            const payload = {
                parent_id:
                    Number(
                        familyParentId.value
                    ),

                name:
                    childName.value.trim(),

                birth_date:
                    childBirthDate.value,

                gender:
                    childGender.value,

                concern:
                    childConcern.value.trim(),
            };


            try {
                await request(
                    id
                        ? `${childrenUrl}${id}/`
                        : childrenUrl,
                    {
                        method:
                            id ? "PATCH" : "POST",

                        headers: {
                            "X-CSRFToken":
                                csrfToken(),
                        },

                        body:
                            JSON.stringify(payload),
                    }
                );


                childModal.hide();

                await loadChildren(
                    familyParentId.value
                );

            } catch (error) {
                showError(
                    childError,
                    error.message
                );
            }
        }
    );


    body.addEventListener(
        "click",
        async event => {
            const familyButton =
                event.target.closest(
                    ".open-family"
                );

            const editButton =
                event.target.closest(
                    ".edit-parent"
                );


            if (familyButton) {
                try {
                    await openFamily(
                        familyButton.dataset.id
                    );

                } catch (error) {
                    showError(
                        errorBox,
                        error.message
                    );
                }

                return;
            }


            if (editButton) {
                try {
                    const parent =
                        await request(
                            `${parentsUrl}${editButton.dataset.id}/`
                        );

                    resetParentForm();

                    parentId.value =
                        parent.id;

                    parentName.value =
                        parent.name;

                    parentPhone.value =
                        parent.phone;

                    parentPhone2.value =
                        parent.phone2 || "";

                    parentCity.value =
                        parent.city || "";

                    preferredContact.value =
                        parent.preferred_contact || "";
                    updatePreferredLabel();

                    messengerId.value =
                        parent.messenger_id || "";

                    parentNote.value =
                        parent.note || "";

                    setContactMethods(
                        parent.contact_methods
                    );


                    if (
                        parentOrganization
                    ) {
                        parentOrganization.value =
                            parent.organization.id;

                        parentOrganization.disabled =
                            true;
                    }


                    parentModalTitle.textContent =
                        "ویرایش والد";

                    parentModal.show();

                } catch (error) {
                    showError(
                        errorBox,
                        error.message
                    );
                }
            }
        }
    );


    childrenBody.addEventListener(
        "click",
        async event => {
            const button =
                event.target.closest(
                    ".edit-child"
                );

            if (!button) {
                return;
            }


            try {
                const child =
                    await request(
                        `${childrenUrl}${button.dataset.id}/`
                    );

                childForm.reset();

                childId.value =
                    child.id;

                childName.value =
                    child.name;

                childBirthDate.value =
                    child.birth_date;

                childGender.value =
                    child.gender || "";

                childConcern.value =
                    child.concern || "";

                childModalTitle.textContent =
                    "ویرایش کودک";

                childModal.show();

            } catch (error) {
                showError(
                    familyError,
                    error.message
                );
            }
        }
    );


    let searchTimer;

    searchInput.addEventListener(
        "input",
        () => {
            clearTimeout(searchTimer);

            searchTimer =
                setTimeout(
                    loadParents,
                    300
                );
        }
    );


    async function init() {
        try {
            await loadOrganizations();
            await loadParents();

        } catch (error) {
            showError(
                errorBox,
                error.message
            );
        }
    }


    init();
});