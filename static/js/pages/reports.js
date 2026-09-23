document.addEventListener(
    "DOMContentLoaded",
    () => {

        const page =
            document.getElementById(
                "reports-page"
            );


        if (!page) {
            return;
        }


        const urls = {
            dashboard:
                page.dataset.dashboardUrl,

            preview:
                page.dataset.previewUrl,

            send:
                page.dataset.sendUrl,

            targets:
                page.dataset.targetsUrl,

            instructors:
                page.dataset.instructorsUrl,

            organizations:
                page.dataset.organizationsUrl,
        };


        const canSend =
            page.dataset.canSend === "1";


        const canManageTargets =
            page.dataset.canManageTargets === "1";


        const isSuperuser =
            page.dataset.isSuperuser === "1";


        let selectedOrganization =
            null;


        let targets = [];


        let instructors = [];


        const csrf =
            page.querySelector(
                "[name=csrfmiddlewaretoken]"
            ).value;


        const errorBox =
            document.getElementById(
                "reports-error"
            );



        function showError(
            message
        ){
            errorBox.textContent =
                message;

            errorBox.classList.remove(
                "d-none"
            );
        }



        function clearError(){

            errorBox.classList.add(
                "d-none"
            );

            errorBox.textContent =
                "";
        }



        function escapeHtml(
            value
        ){

            const div =
                document.createElement(
                    "div"
                );

            div.textContent =
                value ?? "";

            return div.innerHTML;
        }



        async function api(
            url,
            options={}
        ){

            const response =
                await fetch(
                    url,
                    {
                        credentials:
                            "same-origin",

                        headers:{
                            "X-CSRFToken":
                                csrf,

                            "Content-Type":
                                "application/json",

                            ...(options.headers || {})
                        },

                        ...options,
                    }
                );


            let data = {};

            try{

                data =
                    await response.json();

            }catch(e){}



            if(
                !response.ok
            ){

                throw new Error(
                    data.detail
                    ||
                    Object.values(data)
                    .flat()
                    .join(" ")
                    ||
                    "خطایی رخ داد."
                );
            }


            return data;
        }




        async function loadDashboard(){

            const params =
                new URLSearchParams();


            if(
                isSuperuser
                &&
                selectedOrganization
            ){

                params.set(
                    "organization",
                    selectedOrganization
                );
            }


            const data =
                await api(
                    `${urls.dashboard}?${params}`
                );


            const metrics =
                data.metrics || {};


            document.getElementById(
                "report-revenue"
            ).textContent =
                Number(
                    metrics.revenue || 0
                ).toLocaleString(
                    "fa-IR"
                );


            document.getElementById(
                "report-conversion"
            ).textContent =
                `${metrics.conversion_rate || 0}%`;


            document.getElementById(
                "report-children"
            ).textContent =
                metrics.children_count || 0;


            document.getElementById(
                "report-services"
            ).textContent =
                metrics.active_services_count || 0;



            const services =
                document.getElementById(
                    "popular-services-body"
                );


            services.innerHTML =
                "";


            (
                data.popular_services
                ||
                []
            ).forEach(
                item => {

                    services.innerHTML += `
                        <tr>
                            <td>
                                ${escapeHtml(
                                    item.title
                                )}
                            </td>

                            <td>
                                ${item.count}
                            </td>
                        </tr>
                    `;
                }
            );



            const reasons =
                document.getElementById(
                    "lost-reasons-body"
                );


            reasons.innerHTML =
                "";


            (
                data.lost_lead_reasons
                ||
                []
            ).forEach(
                item => {

                    reasons.innerHTML += `
                        <tr>
                            <td>
                                ${escapeHtml(
                                    item.reason
                                )}
                            </td>

                            <td>
                                ${item.count}
                            </td>
                        </tr>
                    `;
                }
            );
        }





        async function loadTargets(){

            if(
                !urls.targets
            ){
                return;
            }


            const data =
                await api(
                    `${urls.targets}?page_size=100`
                );


            targets =
                data.results || data;


            const select =
                document.getElementById(
                    "report-target"
                );


            if(select){

                select.innerHTML =
                    `
                    <option value="">
                        انتخاب مقصد
                    </option>
                    `;


                targets.forEach(
                    target => {

                        select.innerHTML += `
                            <option value="${target.id}">
                                ${escapeHtml(
                                    target.title
                                )}
                            </option>
                        `;
                    }
                );
            }



            if(
                canManageTargets
            ){

                renderTargets();

            }
        }




        function renderTargets(){

            const body =
                document.getElementById(
                    "bale-targets-body"
                );


            if(!body){
                return;
            }


            body.innerHTML =
                "";


            targets.forEach(
                target => {

                    body.innerHTML += `
                        <tr>

                            <td>
                                ${escapeHtml(
                                    target.title
                                )}
                            </td>


                            <td>
                                ${escapeHtml(
                                    target.chat_id
                                )}
                            </td>


                            <td>
                                ${
                                    target.is_default
                                    ? "✓"
                                    : ""
                                }
                            </td>


                            <td>
                                ${
                                    target.is_active
                                    ? "فعال"
                                    : "غیرفعال"
                                }
                            </td>


                            <td>

                                <button
                                    class="btn btn-sm btn-outline-primary edit-target"
                                    data-id="${target.id}"
                                >
                                    ویرایش
                                </button>

                                <button
                                    class="btn btn-sm btn-outline-success test-target"
                                    data-id="${target.id}"
                                    ${target.is_active ? "" : "disabled"}
                                >
                                    تست بله
                                </button>

                            </td>

                        </tr>
                    `;
                }
            );
        }





        async function loadInstructors(){

            if(
                !urls.instructors
            ){
                return;
            }


            const data =
                await api(
                    `${urls.instructors}?page_size=200`
                );


            instructors =
                data.results || data;


            const select =
                document.getElementById(
                    "report-instructor"
                );


            if(!select){
                return;
            }


            instructors.forEach(
                instructor => {

                    select.innerHTML += `
                        <option value="${instructor.id}">
                            ${escapeHtml(
                                instructor.full_name
                                ||
                                instructor.name
                            )}
                        </option>
                    `;
                }
            );
        }




        function reportPayload(){

            const payload = {

                report_type:
                    document.getElementById(
                        "report-type"
                    ).value,


                report_date:
                    document.getElementById(
                        "report-date"
                    ).value,


                shift:
                    document.getElementById(
                        "report-shift"
                    ).value,
            };


            if(
                isSuperuser
                &&
                selectedOrganization
            ){

                payload.organization_id =
                    selectedOrganization;

            }


            const instructor =
                document.getElementById(
                    "report-instructor"
                );


            if(
                instructor
                &&
                instructor.value
            ){

                payload.instructor_id =
                    instructor.value;

            }


            return payload;
        }





        function reportText(){
            return document.getElementById("report-preview-text")?.value?.trim() || "";
        }

        function downloadReportImage(){
            const text = reportText();
            if(!text){ throw new Error("ابتدا پیش‌نمایش گزارش را بسازید."); }
            const lines = text.split(/\r?\n/);
            const width = 1400;
            const padding = 90;
            const lineHeight = 52;
            const canvas = document.createElement("canvas");
            canvas.width = width;
            canvas.height = Math.max(500, padding * 2 + lines.length * lineHeight);
            const ctx = canvas.getContext("2d");
            ctx.fillStyle = "#ffffff";
            ctx.fillRect(0, 0, canvas.width, canvas.height);
            ctx.fillStyle = "#111111";
            ctx.font = "32px sans-serif";
            ctx.textAlign = "right";
            ctx.textBaseline = "top";
            ctx.direction = "rtl";
            lines.forEach((line, index) => {
                ctx.fillText(line || " ", width - padding, padding + index * lineHeight, width - padding * 2);
            });
            canvas.toBlob(blob => {
                if(!blob){ return; }
                const url = URL.createObjectURL(blob);
                const anchor = document.createElement("a");
                anchor.href = url;
                anchor.download = `pile-parvaneh-report-${document.getElementById("report-date")?.value || "report"}.png`;
                anchor.click();
                setTimeout(() => URL.revokeObjectURL(url), 1000);
            }, "image/png");
        }

        function printReportPdf(){
            const text = reportText();
            if(!text){ throw new Error("ابتدا پیش‌نمایش گزارش را بسازید."); }
            const popup = window.open("", "_blank");
            if(!popup){ throw new Error("مرورگر پنجره چاپ را مسدود کرده است."); }
            popup.opener = null;
            const safe = text
                .replaceAll("&", "&amp;")
                .replaceAll("<", "&lt;")
                .replaceAll(">", "&gt;");
            popup.document.write(`<!doctype html><html lang="fa" dir="rtl"><head><meta charset="utf-8"><title>گزارش پیله پروانه</title><style>@page{size:A4;margin:16mm}body{font-family:Tahoma,Arial,sans-serif;direction:rtl;white-space:pre-wrap;line-height:1.9;font-size:13pt;color:#111}h1{font-size:16pt}</style></head><body>${safe}</body></html>`);
            popup.document.close();
            popup.focus();
            setTimeout(() => popup.print(), 150);
        }


        async function preview(){

            clearError();


            const data =
                await api(
                    urls.preview,
                    {
                        method:
                            "POST",

                        body:
                            JSON.stringify(
                                reportPayload()
                            ),
                    }
                );


            document.getElementById(
                "report-preview-text"
            ).value =
                data.text;
        }





        async function sendReport(){

            clearError();


            const payload =
                reportPayload();



            const target =
                document.getElementById(
                    "report-target"
                );


            const chat =
                document.getElementById(
                    "report-chat-id"
                );



            if(
                target
                &&
                target.value
            ){

                payload.target_id =
                    target.value;

            }


            else if(
                chat
                &&
                chat.value.trim()
            ){

                payload.chat_id =
                    chat.value.trim();

            }


            else {

                throw new Error(
                    "مقصد ارسال را انتخاب کنید."
                );
            }



            const data =
                await api(
                    urls.send,
                    {
                        method:
                            "POST",

                        body:
                            JSON.stringify(
                                payload
                            ),
                    }
                );


            const success =
                document.getElementById(
                    "report-send-success"
                );


            success.textContent =
                `ارسال شد به ${data.target}`;


            success.classList.remove(
                "d-none"
            );
        }






        document
        .getElementById(
            "report-preview-button"
        )
        ?.addEventListener(
            "click",
            async () => {

                try{

                    await preview();

                }catch(e){

                    showError(
                        e.message
                    );

                }
            }
        );



        document
        .getElementById(
            "report-send-button"
        )
        ?.addEventListener(
            "click",
            async () => {

                try{

                    await sendReport();

                }catch(e){

                    showError(
                        e.message
                    );

                }
            }
        );





        document.getElementById("report-image-button")?.addEventListener("click", () => {
            try { downloadReportImage(); } catch(e) { showError(e.message); }
        });

        document.getElementById("report-pdf-button")?.addEventListener("click", () => {
            try { printReportPdf(); } catch(e) { showError(e.message); }
        });


        document
        .getElementById(
            "report-type"
        )
        ?.addEventListener(
            "change",
            event => {

                const wrapper =
                    document.getElementById(
                        "report-instructor-wrapper"
                    );


                if(
                    event.target.value
                    ===
                    "free_person"
                ){

                    wrapper.classList.remove(
                        "d-none"
                    );

                }else{

                    wrapper.classList.add(
                        "d-none"
                    );

                }

            }
        );





        if(
            isSuperuser
            &&
            urls.organizations
        ){

            api(
                `${urls.organizations}?page_size=100`
            )
            .then(
                data => {

                    const select =
                        document.getElementById(
                            "reports-organization"
                        );


                    (
                        data.results
                        ||
                        data
                    )
                    .forEach(
                        org => {

                            select.innerHTML += `
                                <option value="${org.id}">
                                    ${escapeHtml(
                                        org.name
                                    )}
                                </option>
                            `;
                        }
                    );


                    select.addEventListener(
                        "change",
                        () => {

                            selectedOrganization =
                                select.value
                                ||
                                null;

                            loadDashboard();

                        }
                    );
                }
            );

        }




        if(
            canManageTargets
        ){

            document
            .getElementById(
                "create-bale-target"
            )
            ?.addEventListener(
                "click",
                () => {

                    document.getElementById(
                        "bale-target-id"
                    ).value = "";


                    document.getElementById(
                        "bale-target-title"
                    ).value = "";


                    document.getElementById(
                        "bale-target-chat-id"
                    ).value = "";


                    document.getElementById(
                        "bale-target-default"
                    ).checked = false;


                    new bootstrap.Modal(
                        document.getElementById(
                            "bale-target-modal"
                        )
                    ).show();
                }
            );
        }




        document
        .getElementById(
            "bale-target-form"
        )
        ?.addEventListener(
            "submit",
            async event => {

                event.preventDefault();


                const id =
                    document.getElementById(
                        "bale-target-id"
                    ).value;


                const payload = {

                    title:
                        document.getElementById(
                            "bale-target-title"
                        ).value,


                    chat_id:
                        document.getElementById(
                            "bale-target-chat-id"
                        ).value,


                    is_default:
                        document.getElementById(
                            "bale-target-default"
                        ).checked,


                    is_active:
                        document.getElementById(
                            "bale-target-active"
                        ).checked,

                };


                try{

                    await api(
                        id
                        ? `${urls.targets}${id}/`
                        : urls.targets,

                        {
                            method:
                                id
                                ? "PATCH"
                                : "POST",

                            body:
                                JSON.stringify(
                                    payload
                                ),
                        }
                    );


                    bootstrap.Modal
                    .getInstance(
                        document.getElementById(
                            "bale-target-modal"
                        )
                    )
                    .hide();


                    await loadTargets();


                }catch(e){

                    showError(
                        e.message
                    );

                }

            }
        );




        document
        .getElementById(
            "bale-targets-body"
        )
        ?.addEventListener(
            "click",
            async event => {

                const testButton = event.target.closest(".test-target");
                if(testButton){
                    try {
                        await api(`${urls.targets}${testButton.dataset.id}/test/`, {
                            method: "POST",
                            body: JSON.stringify({}),
                        });
                        const success = document.getElementById("report-send-success");
                        if(success){
                            success.textContent = "پیام تست بله با موفقیت ارسال شد.";
                            success.classList.remove("d-none");
                        }
                    } catch(e) { showError(e.message); }
                    return;
                }

                const button =
                    event.target.closest(
                        ".edit-target"
                    );


                if(!button){
                    return;
                }


                const target =
                    targets.find(
                        item =>
                            item.id
                            ==
                            button.dataset.id
                    );


                if(!target){
                    return;
                }


                document.getElementById(
                    "bale-target-id"
                ).value =
                    target.id;


                document.getElementById(
                    "bale-target-title"
                ).value =
                    target.title;


                document.getElementById(
                    "bale-target-chat-id"
                ).value =
                    target.chat_id;


                document.getElementById(
                    "bale-target-default"
                ).checked =
                    target.is_default;


                document.getElementById(
                    "bale-target-active"
                ).checked =
                    target.is_active;



                new bootstrap.Modal(
                    document.getElementById(
                        "bale-target-modal"
                    )
                ).show();

            }
        );



        async function init(){

            try{

                await Promise.all([
                    loadDashboard(),
                    loadTargets(),
                    loadInstructors(),
                ]);


                const date =
                    document.getElementById(
                        "report-date"
                    );


                if(date){

                    date.value =
                        new Date()
                        .toISOString()
                        .split("T")[0];

                }


            }catch(e){

                showError(
                    e.message
                );

            }

        }


        init();

    }
);