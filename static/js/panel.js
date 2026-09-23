"use strict";


document.addEventListener("DOMContentLoaded", () => {
    applyIncomingPanelSearch();
    initializeThemeToggle();
    initializeSidebar();
    initializeUnreadBadge();
    initializeGlobalSearch();
});


function applyIncomingPanelSearch() {
    const params = new URLSearchParams(
        window.location.search
    );

    const search = params.get("search");

    if (!search) {
        return;
    }

    const searchInputIds = [
        "parent-search",
        "lead-search",
        "registration-search",
        "service-search",
        "program-search",
        "instructor-search",
        "user-search",
    ];

    for (const id of searchInputIds) {
        const input = document.getElementById(id);

        if (input) {
            input.value = search;
            break;
        }
    }
}


function initializeThemeToggle() {
    const button = document.getElementById(
        "theme-toggle"
    );

    if (!button) {
        return;
    }

    const root = document.documentElement;
    const icon = document.getElementById(
        "theme-toggle-icon"
    );
    const label = document.getElementById(
        "theme-toggle-label"
    );

    function currentTheme() {
        return root.getAttribute("data-bs-theme") === "dark"
            ? "dark"
            : "light";
    }

    function renderThemeButton(theme) {
        const isDark = theme === "dark";

        button.setAttribute(
            "aria-pressed",
            isDark ? "true" : "false"
        );

        button.title = isDark
            ? "حالت روشن"
            : "حالت تاریک";

        if (icon) {
            icon.textContent = isDark ? "☀" : "☾";
        }

        if (label) {
            label.textContent = isDark
                ? "روشن"
                : "تاریک";
        }
    }

    function applyTheme(theme, persist = true) {
        const safeTheme = theme === "dark"
            ? "dark"
            : "light";

        root.setAttribute(
            "data-bs-theme",
            safeTheme
        );
        root.setAttribute(
            "data-app-theme",
            safeTheme
        );
        root.style.colorScheme = safeTheme;

        renderThemeButton(safeTheme);

        if (!persist) {
            return;
        }

        try {
            localStorage.setItem(
                "pileParvanehTheme",
                safeTheme
            );

            // Keep compatibility with the previous application.
            localStorage.setItem(
                "pileSchedulerTheme",
                safeTheme
            );
        } catch (error) {
            // Theme still works for the current page if storage is blocked.
        }
    }

    renderThemeButton(currentTheme());

    button.addEventListener("click", () => {
        applyTheme(
            currentTheme() === "dark"
                ? "light"
                : "dark"
        );
    });

    window.addEventListener("storage", event => {
        if (
            event.key !== "pileParvanehTheme"
            && event.key !== "pileSchedulerTheme"
        ) {
            return;
        }

        if (event.newValue === "dark" || event.newValue === "light") {
            applyTheme(event.newValue, false);
        }
    });
}


function initializeSidebar() {
    const sidebar = document.querySelector(
        ".panel-sidebar"
    );

    const toggle = document.getElementById(
        "sidebar-toggle"
    );

    const backdrop = document.getElementById(
        "sidebar-backdrop"
    );

    if (!sidebar || !toggle || !backdrop) {
        return;
    }

    function openSidebar() {
        sidebar.classList.add("show");
        backdrop.classList.add("show");
        document.body.style.overflow = "hidden";
    }

    function closeSidebar() {
        sidebar.classList.remove("show");
        backdrop.classList.remove("show");
        document.body.style.overflow = "";
    }

    toggle.addEventListener("click", openSidebar);
    backdrop.addEventListener("click", closeSidebar);

    sidebar
        .querySelectorAll("a")
        .forEach((link) => {
            link.addEventListener(
                "click",
                closeSidebar
            );
        });

    window.addEventListener("resize", () => {
        if (window.innerWidth >= 992) {
            closeSidebar();
        }
    });
}


function initializeUnreadBadge() {
    const unreadBadge = document.getElementById(
        "messages-unread-badge"
    );

    if (!unreadBadge) {
        return;
    }

    fetch(
        unreadBadge.dataset.url,
        {
            credentials: "same-origin",
        }
    )
        .then(
            response => response.ok
                ? response.json()
                : null
        )
        .then(data => {
            if (data && data.count > 0) {
                unreadBadge.textContent =
                    data.count > 99
                        ? "99+"
                        : data.count;

                unreadBadge.classList.remove(
                    "d-none"
                );
            }
        })
        .catch(() => {
        });
}


function initializeGlobalSearch() {
    const modalElement = document.getElementById(
        "global-search-modal"
    );
    const openButton = document.getElementById(
        "global-search-button"
    );
    const input = document.getElementById(
        "global-search-input"
    );
    const filters = document.getElementById(
        "global-search-filters"
    );
    const resultsElement = document.getElementById(
        "global-search-results"
    );
    const spinner = document.getElementById(
        "global-search-spinner"
    );
    const errorElement = document.getElementById(
        "global-search-error"
    );

    if (
        !modalElement
        || !openButton
        || !input
        || !filters
        || !resultsElement
        || !spinner
        || !errorElement
    ) {
        return;
    }

    const searchUrl = modalElement.dataset.searchUrl;

    if (!searchUrl) {
        return;
    }

    const modal = bootstrap.Modal.getOrCreateInstance(
        modalElement
    );

    let category = "all";
    let results = [];
    let selectedIndex = -1;
    let debounceTimer = null;
    let controller = null;
    let requestSerial = 0;

    function setLoading(isLoading) {
        spinner.classList.toggle(
            "d-none",
            !isLoading
        );
        input.setAttribute(
            "aria-busy",
            isLoading ? "true" : "false"
        );
    }

    function clearError() {
        errorElement.textContent = "";
        errorElement.classList.add("d-none");
    }

    function showError(message) {
        errorElement.textContent = message;
        errorElement.classList.remove("d-none");
    }

    function emptyMessage(message) {
        resultsElement.innerHTML = "";

        const element = document.createElement("div");
        element.className = "global-search-empty";
        element.textContent = message;

        resultsElement.appendChild(element);
    }

    function resultIcon(group) {
        const icons = {
            people: "👤",
            crm: "◎",
            services: "✦",
            calendar: "◫",
        };

        return icons[group] || "⌕";
    }

    function renderResults() {
        resultsElement.innerHTML = "";

        if (!results.length) {
            emptyMessage("نتیجه‌ای پیدا نشد.");
            return;
        }

        results.forEach((result, index) => {
            const button = document.createElement("button");
            button.type = "button";
            button.className = "global-search-result";
            button.dataset.searchIndex = String(index);
            button.setAttribute("role", "option");

            const icon = document.createElement("span");
            icon.className = "global-search-result-icon";
            icon.setAttribute("aria-hidden", "true");
            icon.textContent = resultIcon(result.group);

            const text = document.createElement("span");
            text.className = "global-search-result-text";

            const title = document.createElement("strong");
            title.textContent = result.title || "—";

            const meta = document.createElement("small");
            meta.textContent = result.meta || "";

            text.appendChild(title);
            text.appendChild(meta);

            const arrow = document.createElement("span");
            arrow.className = "global-search-result-arrow";
            arrow.setAttribute("aria-hidden", "true");
            arrow.textContent = "←";

            button.appendChild(icon);
            button.appendChild(text);
            button.appendChild(arrow);

            button.addEventListener("click", () => {
                navigateToResult(index);
            });

            button.addEventListener("mouseenter", () => {
                selectResult(index);
            });

            resultsElement.appendChild(button);
        });

        selectResult(0, false);
    }

    function selectResult(index, shouldScroll = true) {
        if (!results.length) {
            selectedIndex = -1;
            return;
        }

        selectedIndex = (
            index + results.length
        ) % results.length;

        resultsElement
            .querySelectorAll(".global-search-result")
            .forEach((element, elementIndex) => {
                const active = elementIndex === selectedIndex;

                element.classList.toggle(
                    "active",
                    active
                );

                element.setAttribute(
                    "aria-selected",
                    active ? "true" : "false"
                );

                if (active && shouldScroll) {
                    element.scrollIntoView({
                        block: "nearest",
                    });
                }
            });
    }

    function navigateToResult(index) {
        const result = results[index];

        if (!result || !result.url) {
            return;
        }

        window.location.assign(result.url);
    }

    function errorMessage(payload, fallback) {
        if (!payload) {
            return fallback;
        }

        if (typeof payload === "string") {
            return payload;
        }

        if (payload.detail) {
            return String(payload.detail);
        }

        const firstValue = Object.values(payload)[0];

        if (Array.isArray(firstValue)) {
            return firstValue.join(" ");
        }

        if (firstValue) {
            return String(firstValue);
        }

        return fallback;
    }

    async function performSearch() {
        clearError();

        const query = input.value.trim();

        if (!query) {
            if (controller) {
                controller.abort();
                controller = null;
            }

            results = [];
            selectedIndex = -1;
            setLoading(false);
            emptyMessage(
                "برای جست‌وجو نام، شماره یا عنوانی وارد کنید."
            );
            return;
        }

        if (controller) {
            controller.abort();
        }

        controller = new AbortController();
        const serial = ++requestSerial;
        setLoading(true);

        const params = new URLSearchParams({
            q: query,
            category,
        });

        try {
            const response = await fetch(
                `${searchUrl}?${params.toString()}`,
                {
                    credentials: "same-origin",
                    headers: {
                        Accept: "application/json",
                    },
                    signal: controller.signal,
                }
            );

            let payload = null;

            try {
                payload = await response.json();
            } catch (error) {
                payload = null;
            }

            if (!response.ok) {
                throw new Error(
                    errorMessage(
                        payload,
                        "جست‌وجو انجام نشد."
                    )
                );
            }

            if (serial !== requestSerial) {
                return;
            }

            results = Array.isArray(payload.results)
                ? payload.results
                : [];
            selectedIndex = -1;
            renderResults();

        } catch (error) {
            if (error.name === "AbortError") {
                return;
            }

            if (serial !== requestSerial) {
                return;
            }

            results = [];
            selectedIndex = -1;
            emptyMessage("نتیجه‌ای برای نمایش وجود ندارد.");
            showError(
                error.message || "جست‌وجو انجام نشد."
            );

        } finally {
            if (serial === requestSerial) {
                setLoading(false);
            }
        }
    }

    function queueSearch() {
        clearTimeout(debounceTimer);
        debounceTimer = setTimeout(
            performSearch,
            220
        );
    }

    input.addEventListener("input", queueSearch);

    input.addEventListener("keydown", event => {
        if (
            event.key === "ArrowDown"
            || event.key === "ArrowUp"
        ) {
            if (!results.length) {
                return;
            }

            event.preventDefault();

            selectResult(
                selectedIndex + (
                    event.key === "ArrowDown"
                        ? 1
                        : -1
                )
            );
            return;
        }

        if (event.key === "Enter") {
            if (
                results.length
                && selectedIndex >= 0
            ) {
                event.preventDefault();
                navigateToResult(selectedIndex);
            }
        }
    });

    filters
        .querySelectorAll("[data-search-category]")
        .forEach(button => {
            button.addEventListener("click", () => {
                const nextCategory =
                    button.dataset.searchCategory;

                if (!nextCategory || nextCategory === category) {
                    return;
                }

                category = nextCategory;

                filters
                    .querySelectorAll("[data-search-category]")
                    .forEach(item => {
                        const active = item === button;

                        item.classList.toggle(
                            "btn-primary",
                            active
                        );
                        item.classList.toggle(
                            "active",
                            active
                        );
                        item.classList.toggle(
                            "btn-outline-secondary",
                            !active
                        );
                    });

                performSearch();
            });
        });

    modalElement.addEventListener(
        "shown.bs.modal",
        () => {
            input.focus();
            input.select();

            if (input.value.trim()) {
                performSearch();
            }
        }
    );

    modalElement.addEventListener(
        "hidden.bs.modal",
        () => {
            clearTimeout(debounceTimer);

            if (controller) {
                controller.abort();
                controller = null;
            }

            setLoading(false);
            clearError();
        }
    );

    document.addEventListener("keydown", event => {
        if (
            (event.ctrlKey || event.metaKey)
            && event.key.toLowerCase() === "k"
        ) {
            event.preventDefault();
            modal.show();
            return;
        }

        if (
            event.key === "/"
            && !event.ctrlKey
            && !event.metaKey
            && !event.altKey
            && !isTypingTarget(event.target)
        ) {
            event.preventDefault();
            modal.show();
        }
    });
}


function isTypingTarget(target) {
    if (!(target instanceof Element)) {
        return false;
    }

    return Boolean(
        target.closest(
            "input, textarea, select, [contenteditable='true']"
        )
    );
}
