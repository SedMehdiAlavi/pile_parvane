document.addEventListener("DOMContentLoaded", () => {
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

        document.body.style.overflow =
            "hidden";
    }


    function closeSidebar() {
        sidebar.classList.remove("show");
        backdrop.classList.remove("show");

        document.body.style.overflow =
            "";
    }


    toggle.addEventListener(
        "click",
        openSidebar
    );


    backdrop.addEventListener(
        "click",
        closeSidebar
    );


    sidebar
        .querySelectorAll("a")
        .forEach((link) => {
            link.addEventListener(
                "click",
                closeSidebar
            );
        });


    window.addEventListener(
        "resize",
        () => {
            if (
                window.innerWidth >= 992
            ) {
                closeSidebar();
            }
        }
    );
});