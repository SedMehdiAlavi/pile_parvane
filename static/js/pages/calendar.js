document.addEventListener("DOMContentLoaded", () => {
    const page = document.getElementById(
        "calendar-page"
    );

    if (!page) {
        return;
    }


    const sessionsUrl =
        page.dataset.sessionsUrl;

    const programsUrl =
        page.dataset.programsUrl;

    const roomsUrl =
        page.dataset.roomsUrl;


    const grid = document.getElementById(
        "calendar-grid"
    );

    const title = document.getElementById(
        "calendar-title"
    );

    const programFilter =
        document.getElementById(
            "calendar-program"
        );

    const roomFilter =
        document.getElementById(
            "calendar-room"
        );

    const statusFilter =
        document.getElementById(
            "calendar-status"
        );

    const errorBox =
        document.getElementById(
            "calendar-error"
        );


    const modal =
        new bootstrap.Modal(
            document.getElementById(
                "calendar-session-modal"
            )
        );


    const todayJalali = PileJalali.fromDate(
        new Date()
    );

    let currentJalali = {
        jy: todayJalali.jy,
        jm: todayJalali.jm,
    };


    let sessions = [];


    function showError(message) {
        errorBox.textContent = message;

        errorBox.classList.remove(
            "d-none"
        );
    }


    function hideError() {
        errorBox.textContent = "";

        errorBox.classList.add(
            "d-none"
        );
    }


    function escapeHtml(value) {
        const div =
            document.createElement("div");

        div.textContent = value ?? "";

        return div.innerHTML;
    }


    async function request(url) {
        const response = await fetch(
            url,
            {
                credentials:
                    "same-origin",
            }
        );

        const data =
            await response.json();

        if (!response.ok) {
            throw new Error(
                data.detail ||
                "خطایی رخ داد."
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


    function monthStart() {
        return PileJalali.toDate(
            currentJalali.jy,
            currentJalali.jm,
            1,
            0,
            0,
            0,
            0
        );
    }


    function monthEnd() {
        const next = PileJalali.nextMonth(
            currentJalali.jy,
            currentJalali.jm
        );

        return new Date(
            PileJalali.toDate(
                next.jy,
                next.jm,
                1
            ).getTime() - 1
        );
    }


    function dateKey(date) {
        const year =
            date.getFullYear();

        const month =
            String(
                date.getMonth() + 1
            ).padStart(2, "0");

        const day =
            String(
                date.getDate()
            ).padStart(2, "0");

        return `${year}-${month}-${day}`;
    }


    function formatTime(value) {
        return new Date(value)
            .toLocaleTimeString(
                "fa-IR",
                {
                    hour: "2-digit",
                    minute: "2-digit",
                }
            );
    }


    function formatDateTime(value) {
        return new Date(value)
            .toLocaleString(
                "fa-IR"
            );
    }


    function statusClass(status) {
        switch (status) {
            case "scheduled":
                return "calendar-session-scheduled";

            case "completed":
                return "calendar-session-completed";

            case "cancelled":
                return "calendar-session-cancelled";

            default:
                return "";
        }
    }


    async function loadFilters() {
        const [
            programs,
            rooms,
        ] = await Promise.all([
            requestAll(
                `${programsUrl}?page_size=100`
            ),

            requestAll(
                `${roomsUrl}?page_size=100`
            ),
        ]);


        programs.forEach((program) => {
            const option =
                document.createElement(
                    "option"
                );

            option.value =
                program.id;

            option.textContent =
                program.title;

            programFilter.appendChild(
                option
            );
        });


        rooms.forEach((room) => {
            const option =
                document.createElement(
                    "option"
                );

            option.value =
                room.id;

            option.textContent =
                room.title;

            roomFilter.appendChild(
                option
            );
        });
    }


    async function loadSessions() {
        hideError();


        const params =
            new URLSearchParams();


        params.set(
            "starts_after",
            monthStart().toISOString()
        );

        params.set(
            "starts_before",
            monthEnd().toISOString()
        );

        params.set(
            "ordering",
            "starts_at"
        );

        params.set(
            "page_size",
            "100"
        );


        if (programFilter.value) {
            params.set(
                "program",
                programFilter.value
            );
        }


        if (roomFilter.value) {
            params.set(
                "room",
                roomFilter.value
            );
        }


        if (statusFilter.value) {
            params.set(
                "status",
                statusFilter.value
            );
        }


        try {
            sessions =
                await requestAll(
                    `${sessionsUrl}?${params}`
                );

            renderCalendar();

        } catch (error) {
            showError(
                error.message
            );
        }
    }


    function renderCalendar() {
        grid.innerHTML = "";


        title.textContent =
            PileJalali.monthTitle(
                currentJalali.jy,
                currentJalali.jm
            );


        const firstDay =
            monthStart();

        const daysInMonth =
            PileJalali.jalaliMonthLength(
                currentJalali.jy,
                currentJalali.jm
            );


        // شنبه = اولین ستون
        const leadingEmptyCells =
            (firstDay.getDay() + 1) % 7;


        for (
            let i = 0;
            i < leadingEmptyCells;
            i++
        ) {
            const empty =
                document.createElement(
                    "div"
                );

            empty.className =
                "calendar-day calendar-day-empty";

            grid.appendChild(empty);
        }


        const sessionsByDate = {};


        sessions.forEach((session) => {
            const key = dateKey(
                new Date(
                    session.starts_at
                )
            );

            if (!sessionsByDate[key]) {
                sessionsByDate[key] = [];
            }

            sessionsByDate[key].push(
                session
            );
        });


        const todayKey =
            dateKey(new Date());


        for (
            let day = 1;
            day <= daysInMonth;
            day++
        ) {
            const date = PileJalali.toDate(
                currentJalali.jy,
                currentJalali.jm,
                day
            );

            const key =
                dateKey(date);


            const cell =
                document.createElement(
                    "div"
                );

            cell.className =
                "calendar-day";


            if (key === todayKey) {
                cell.classList.add(
                    "calendar-day-today"
                );
            }


            const number =
                document.createElement(
                    "div"
                );

            number.className =
                "calendar-day-number";

            number.textContent =
                day.toLocaleString("fa-IR");


            cell.appendChild(number);


            const daySessions =
                sessionsByDate[key] || [];


            daySessions.forEach(
                (session) => {
                    const item =
                        document.createElement(
                            "button"
                        );

                    item.type =
                        "button";

                    item.className = `
                        calendar-session
                        ${statusClass(
                            session.status
                        )}
                    `;


                    item.innerHTML = `
                        <span class="calendar-session-time">
                            ${formatTime(
                                session.starts_at
                            )}
                        </span>

                        <span class="calendar-session-title">
                            ${escapeHtml(
                                session.program.title
                            )}
                        </span>
                    `;


                    item.addEventListener(
                        "click",
                        () => {
                            showSession(
                                session
                            );
                        }
                    );


                    cell.appendChild(
                        item
                    );
                }
            );


            grid.appendChild(cell);
        }
    }


    function showSession(session) {
        document.getElementById(
            "calendar-detail-program"
        ).textContent =
            session.program.title;


        document.getElementById(
            "calendar-detail-room"
        ).textContent =
            session.room.title;


        document.getElementById(
            "calendar-detail-start"
        ).textContent =
            formatDateTime(
                session.starts_at
            );


        document.getElementById(
            "calendar-detail-end"
        ).textContent =
            formatDateTime(
                session.ends_at
            );


        document.getElementById(
            "calendar-detail-status"
        ).textContent =
            session.status_display;


        document.getElementById(
            "calendar-detail-conflict"
        ).textContent =
            session.is_conflict_overridden
                ? "Override شده"
                : "ندارد";


        modal.show();
    }


    document.getElementById(
        "calendar-prev"
    ).addEventListener(
        "click",
        () => {
            currentJalali = PileJalali.previousMonth(
                currentJalali.jy,
                currentJalali.jm
            );

            loadSessions();
        }
    );


    document.getElementById(
        "calendar-next"
    ).addEventListener(
        "click",
        () => {
            currentJalali = PileJalali.nextMonth(
                currentJalali.jy,
                currentJalali.jm
            );

            loadSessions();
        }
    );


    document.getElementById(
        "calendar-today"
    ).addEventListener(
        "click",
        () => {
            const now = PileJalali.fromDate(
                new Date()
            );

            currentJalali = {
                jy: now.jy,
                jm: now.jm,
            };

            loadSessions();
        }
    );


    [
        programFilter,
        roomFilter,
        statusFilter,
    ].forEach((element) => {
        element.addEventListener(
            "change",
            loadSessions
        );
    });


    async function init() {
        try {
            await loadFilters();
            await loadSessions();

        } catch (error) {
            showError(
                error.message
            );
        }
    }


    init();
});