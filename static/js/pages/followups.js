document.addEventListener("DOMContentLoaded", () => {
    const page = document.getElementById("followups-page");
    if (!page) return;

    const apiUrl = page.dataset.apiUrl;
    const isSuperuser = page.dataset.isSuperuser === "1";
    const canAdd = page.dataset.canAdd === "1";
    const canChange = page.dataset.canChange === "1";
    const canDelete = page.dataset.canDelete === "1";
    const urls = {
        lead: page.dataset.leadsUrl,
        registration: page.dataset.registrationsUrl,
        parent: page.dataset.parentsUrl,
        child: page.dataset.childrenUrl,
        users: page.dataset.usersUrl,
        organizations: page.dataset.organizationsUrl,
    };

    const tableBody = document.getElementById("followups-table-body");
    const searchInput = document.getElementById("followup-search");
    const dueFilter = document.getElementById("followup-due-filter");
    const priorityFilter = document.getElementById("followup-priority-filter");
    const ownerFilter = document.getElementById("followup-owner-filter");
    const pageError = document.getElementById("followups-error");
    const createButton = document.getElementById("create-followup-button");

    const modalElement = document.getElementById("followup-modal");
    const modal = modalElement ? new bootstrap.Modal(modalElement) : null;
    const form = document.getElementById("followup-form");
    const formError = document.getElementById("followup-form-error");
    const idInput = document.getElementById("followup-id");
    const orgInput = document.getElementById("followup-organization");
    const titleInput = document.getElementById("followup-title");
    const priorityInput = document.getElementById("followup-priority");
    const dueInput = document.getElementById("followup-due-at");
    const assigneeInput = document.getElementById("followup-assignee");
    const entityTypeInput = document.getElementById("followup-entity-type");
    const entityIdInput = document.getElementById("followup-entity-id");
    const notifyInput = document.getElementById("followup-notify");
    const noteInput = document.getElementById("followup-note");
    const modalTitle = document.getElementById("followup-modal-title");

    let users = [];
    let organizations = [];
    const entities = {lead: [], registration: [], parent: [], child: []};

    function csrfToken() {
        return document.querySelector("[name=csrfmiddlewaretoken]")?.value || "";
    }
    function escapeHtml(value) {
        const div = document.createElement("div");
        div.textContent = value ?? "";
        return div.innerHTML;
    }
    function showError(element, message) {
        if (!element) return;
        element.textContent = message;
        element.classList.remove("d-none");
    }
    function hideError(element) {
        if (!element) return;
        element.textContent = "";
        element.classList.add("d-none");
    }
    function formatErrors(data) {
        if (typeof data === "string") return data;
        if (data?.detail) return data.detail;
        return Object.values(data || {}).flat(Infinity).join(" ");
    }
    async function request(url, options = {}) {
        const response = await fetch(url, {
            credentials: "same-origin",
            ...options,
            headers: {"Content-Type": "application/json", ...options.headers},
        });
        let data = {};
        try { data = await response.json(); } catch {}
        if (!response.ok) throw new Error(formatErrors(data) || "خطایی رخ داد.");
        return data;
    }
    function toLocalInput(value) {
        if (!value) return "";
        const date = new Date(value);
        return new Date(date.getTime() - date.getTimezoneOffset() * 60000)
            .toISOString().slice(0, 16);
    }
    function toIso(value) {
        return value ? new Date(value).toISOString() : null;
    }
    function formatDateTime(value) {
        return value ? new Date(value).toLocaleString("fa-IR") : "—";
    }
    function userName(user) {
        return user.display_name || [user.first_name, user.last_name].filter(Boolean).join(" ") || user.username;
    }
    function currentOrganizationId() {
        return orgInput?.value || "";
    }
    function filterByOrganization(rows, organizationId) {
        if (!isSuperuser || !organizationId) return rows;
        return rows.filter((row) => String(row.organization?.id) === String(organizationId));
    }

    async function loadReferenceData() {
        const jobs = [];
        if (urls.users) jobs.push(request(`${urls.users}?page_size=100`).then((d) => { users = d.results || []; }));
        if (urls.organizations) jobs.push(request(`${urls.organizations}?page_size=100`).then((d) => { organizations = d.results || []; }));
        for (const type of ["lead", "registration", "parent", "child"]) {
            const url = urls[type];
            if (url) jobs.push(request(`${url}?page_size=100`).then((d) => { entities[type] = d.results || []; }));
        }
        await Promise.all(jobs);
        renderOrganizationOptions();
        renderOwnerOptions();
    }

    function renderOrganizationOptions(selected = "") {
        if (!orgInput) return;
        orgInput.innerHTML = '<option value="">انتخاب کنید</option>';
        organizations.forEach((org) => {
            const option = document.createElement("option");
            option.value = org.id;
            option.textContent = org.name;
            orgInput.appendChild(option);
        });
        if (selected) orgInput.value = String(selected);
    }

    function renderOwnerOptions(selected = "") {
        const orgId = currentOrganizationId();
        const available = filterByOrganization(users.filter((u) => u.is_active !== false && !u.is_superuser), orgId);
        const build = (select, includeAll) => {
            if (!select) return;
            select.innerHTML = includeAll ? '<option value="">همه مسئولان</option>' : '<option value="">بدون مسئول</option>';
            available.forEach((user) => {
                const option = document.createElement("option");
                option.value = user.id;
                option.textContent = userName(user);
                select.appendChild(option);
            });
        };
        build(assigneeInput, false);
        build(ownerFilter, true);
        if (selected) assigneeInput.value = String(selected);
    }

    function entityLabel(type, item) {
        if (type === "lead") return `${item.full_name} — ${item.mobile}`;
        if (type === "registration") return `${item.code} — ${item.child?.name || item.parent?.name || "ثبت‌نام"}`;
        if (type === "parent") return `${item.name} — ${item.phone}`;
        if (type === "child") return `${item.name} — ${item.parent?.name || ""}`;
        return "";
    }

    function renderEntityOptions(selected = "") {
        const type = entityTypeInput.value;
        if (type === "general") {
            entityIdInput.innerHTML = '<option value="">بدون پرونده</option>';
            entityIdInput.disabled = true;
            return;
        }
        const orgId = currentOrganizationId();
        const rows = filterByOrganization(entities[type] || [], orgId);
        entityIdInput.disabled = false;
        entityIdInput.innerHTML = '<option value="">انتخاب پرونده</option>';
        rows.forEach((item) => {
            const option = document.createElement("option");
            option.value = item.id;
            option.textContent = entityLabel(type, item);
            entityIdInput.appendChild(option);
        });
        if (selected) entityIdInput.value = String(selected);
    }

    function resetForm() {
        form?.reset();
        if (idInput) idInput.value = "";
        if (orgInput) orgInput.disabled = false;
        if (entityTypeInput) entityTypeInput.disabled = false;
        hideError(formError);
        if (priorityInput) priorityInput.value = "normal";
        if (notifyInput) notifyInput.checked = true;
        renderOwnerOptions();
        renderEntityOptions();
    }

    async function loadFollowUps() {
        hideError(pageError);
        const params = new URLSearchParams({page_size: "100"});
        if (searchInput.value.trim()) params.set("search", searchInput.value.trim());
        if (dueFilter.value && dueFilter.value !== "all") params.set("due", dueFilter.value);
        if (priorityFilter.value) params.set("priority", priorityFilter.value);
        if (ownerFilter.value) params.set("assigned_to", ownerFilter.value);
        try {
            const data = await request(`${apiUrl}?${params}`);
            renderRows(data.results || []);
        } catch (error) {
            showError(pageError, error.message);
        }
    }

    function stateBadge(item) {
        const map = {
            overdue: ["عقب‌افتاده", "text-bg-danger"],
            today: ["امروز", "text-bg-warning"],
            upcoming: ["آینده", "text-bg-primary"],
            done: ["انجام‌شده", "text-bg-success"],
            cancelled: ["لغوشده", "text-bg-secondary"],
        };
        const [label, cls] = map[item.due_state] || [item.status_display, "text-bg-secondary"];
        return `<span class="badge ${cls}">${escapeHtml(label)}</span>`;
    }

    function priorityBadge(item) {
        const cls = item.priority === "urgent" ? "text-bg-danger" : item.priority === "high" ? "text-bg-warning" : "text-bg-light";
        return `<span class="badge ${cls}">${escapeHtml(item.priority_display)}</span>`;
    }

    function renderRows(rows) {
        tableBody.innerHTML = "";
        if (!rows.length) {
            tableBody.innerHTML = `<tr><td colspan="${isSuperuser ? 8 : 7}" class="text-center text-secondary py-4">پیگیری‌ای پیدا نشد.</td></tr>`;
            return;
        }
        rows.forEach((item) => {
            const row = document.createElement("tr");
            const orgCol = isSuperuser ? `<td>${escapeHtml(item.organization?.name || "—")}</td>` : "";
            let actions = "";
            if (canChange) {
                actions += `<button type="button" class="btn btn-sm btn-outline-primary edit-followup" data-id="${item.id}">ویرایش</button>`;
                actions += ["done", "cancelled"].includes(item.status)
                    ? `<button type="button" class="btn btn-sm btn-outline-secondary reopen-followup" data-id="${item.id}">بازگشایی</button>`
                    : `<button type="button" class="btn btn-sm btn-outline-success complete-followup" data-id="${item.id}">انجام شد</button>`;
            }
            if (canDelete) actions += `<button type="button" class="btn btn-sm btn-outline-danger delete-followup" data-id="${item.id}">حذف</button>`;
            row.innerHTML = `${orgCol}
                <td><strong>${escapeHtml(item.title)}</strong>${item.note ? `<div class="small text-secondary">${escapeHtml(item.note)}</div>` : ""}</td>
                <td>${escapeHtml(item.entity_label || "پیگیری عمومی")}</td>
                <td>${escapeHtml(item.assigned_to?.display_name || "—")}</td>
                <td>${escapeHtml(formatDateTime(item.due_at))}</td>
                <td>${priorityBadge(item)}</td>
                <td>${stateBadge(item)}</td>
                <td class="text-end"><div class="d-flex gap-2 justify-content-end flex-wrap">${actions}</div></td>`;
            tableBody.appendChild(row);
        });
    }

    createButton?.addEventListener("click", () => {
        resetForm();
        modalTitle.textContent = "پیگیری جدید";
        modal.show();
    });
    orgInput?.addEventListener("change", () => {
        renderOwnerOptions();
        renderEntityOptions();
    });
    entityTypeInput?.addEventListener("change", () => renderEntityOptions());

    tableBody.addEventListener("click", async (event) => {
        const edit = event.target.closest(".edit-followup");
        const complete = event.target.closest(".complete-followup");
        const reopen = event.target.closest(".reopen-followup");
        const remove = event.target.closest(".delete-followup");
        try {
            if (edit) {
                const item = await request(`${apiUrl}${edit.dataset.id}/`);
                resetForm();
                idInput.value = item.id;
                titleInput.value = item.title;
                priorityInput.value = item.priority;
                dueInput.value = toLocalInput(item.due_at);
                noteInput.value = item.note || "";
                notifyInput.checked = item.notify !== false;
                if (orgInput) {
                    renderOrganizationOptions(item.organization.id);
                    orgInput.disabled = true;
                }
                renderOwnerOptions(item.assigned_to?.id || "");
                entityTypeInput.value = item.entity_type || "general";
                renderEntityOptions(item.entity_id || "");
                if (item.is_primary_for_lead) {
                    entityTypeInput.disabled = true;
                    entityIdInput.disabled = true;
                }
                modalTitle.textContent = "ویرایش پیگیری";
                modal.show();
                return;
            }
            if (complete) {
                await request(`${apiUrl}${complete.dataset.id}/complete/`, {
                    method: "POST",
                    headers: {"X-CSRFToken": csrfToken()},
                    body: JSON.stringify({}),
                });
                await loadFollowUps();
                return;
            }
            if (reopen) {
                await request(`${apiUrl}${reopen.dataset.id}/reopen/`, {
                    method: "POST",
                    headers: {"X-CSRFToken": csrfToken()},
                    body: JSON.stringify({}),
                });
                await loadFollowUps();
                return;
            }
            if (remove && window.confirm("این پیگیری حذف شود؟")) {
                const response = await fetch(`${apiUrl}${remove.dataset.id}/`, {
                    method: "DELETE",
                    credentials: "same-origin",
                    headers: {"X-CSRFToken": csrfToken()},
                });
                if (!response.ok) throw new Error("حذف پیگیری انجام نشد.");
                await loadFollowUps();
            }
        } catch (error) {
            showError(pageError, error.message);
        }
    });

    form?.addEventListener("submit", async (event) => {
        event.preventDefault();
        hideError(formError);
        const id = idInput.value;
        const payload = {
            title: titleInput.value.trim(),
            due_at: toIso(dueInput.value),
            priority: priorityInput.value,
            assigned_to_id: assigneeInput.value ? Number(assigneeInput.value) : null,
            note: noteInput.value.trim(),
            notify: notifyInput.checked,
            lead_id: null,
            registration_id: null,
            parent_id: null,
            child_id: null,
        };
        if (orgInput && !id) payload.organization_id = Number(orgInput.value);
        const type = entityTypeInput.value;
        if (type !== "general") {
            if (!entityIdInput.value) {
                showError(formError, "پرونده مرتبط را انتخاب کنید.");
                return;
            }
            payload[`${type}_id`] = Number(entityIdInput.value);
        }
        try {
            await request(id ? `${apiUrl}${id}/` : apiUrl, {
                method: id ? "PATCH" : "POST",
                headers: {"X-CSRFToken": csrfToken()},
                body: JSON.stringify(payload),
            });
            modal.hide();
            await loadFollowUps();
        } catch (error) {
            showError(formError, error.message);
        }
    });

    let searchTimer;
    searchInput.addEventListener("input", () => {
        clearTimeout(searchTimer);
        searchTimer = setTimeout(loadFollowUps, 300);
    });
    [dueFilter, priorityFilter, ownerFilter].forEach((element) => element.addEventListener("change", loadFollowUps));

    (async function init() {
        try {
            await loadReferenceData();
            await loadFollowUps();
        } catch (error) {
            showError(pageError, error.message);
        }
    })();
});
