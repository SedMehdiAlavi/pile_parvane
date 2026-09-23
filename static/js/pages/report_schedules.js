document.addEventListener(
    "DOMContentLoaded",
    () => {

        const page =
            document.getElementById(
                "report-schedules-page"
            );


        if (!page) {
            return;
        }


        const schedulesUrl =
            page.dataset.schedulesUrl;


        const historyUrl =
            page.dataset.historyUrl;


        const targetsUrl =
            page.dataset.targetsUrl;

        const instructorsUrl =
            page.dataset.instructorsUrl;


        const csrf =
            document.querySelector(
                "[name=csrfmiddlewaretoken]"
            )?.value;



        let schedules = [];

        let targets = [];

        let instructors = [];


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


                        headers: {

                            "Content-Type":
                                "application/json",


                            ...(csrf
                                ?
                                {
                                    "X-CSRFToken":
                                        csrf
                                }
                                :
                                {}
                            ),


                            ...(options.headers || {})

                        },


                        ...options,

                    }
                );



            let data = {};


            try {

                data =
                    await response.json();

            }

            catch(error){}



            if(
                !response.ok
            ){

                throw new Error(

                    Object.values(
                        data
                    )
                    .flat()
                    .join(" ")
                    ||
                    "خطایی رخ داد."

                );

            }


            return data;

        }





        async function loadTargets(){

            if(
                !targetsUrl
            ){

                return;

            }



            const data =
                await api(
                    targetsUrl
                );


            targets =
                data.results
                ||
                data;



            const select =
                document.getElementById(
                    "schedule-target"
                );


            if(!select){

                return;

            }



            select.innerHTML =
                `
                <option value="">
                    انتخاب مقصد
                </option>
                `;



            targets.forEach(
                target => {

                    select.innerHTML += `

                        <option
                            value="${target.id}"
                        >

                            ${escapeHtml(
                                target.title
                            )}

                        </option>

                    `;

                }
            );

        }






        async function loadInstructors(){
            if(!instructorsUrl){ return; }
            const data = await api(`${instructorsUrl}?page_size=200`);
            instructors = data.results || data;
            const select = document.getElementById("schedule-instructor");
            if(!select){ return; }
            select.innerHTML = '<option value="">انتخاب مربی</option>';
            instructors.forEach(item => {
                select.innerHTML += `<option value="${item.id}">${escapeHtml(item.full_name || item.name || "")}</option>`;
            });
        }


        async function loadSchedules(){

            const data =
                await api(
                    schedulesUrl
                );


            schedules =
                data.results
                ||
                data;



            renderSchedules();

        }





        function renderSchedules(){

            const container =
                document.getElementById(
                    "schedule-list"
                );


            if(!container){

                return;

            }



            container.innerHTML =
                "";



            schedules.forEach(
                schedule => {


                    container.innerHTML += `

                    <div
                        class="border rounded p-3 mb-3"
                    >

                        <div
                            class="d-flex justify-content-between"
                        >

                            <strong>
                                ${escapeHtml(
                                    schedule.title
                                )}
                            </strong>


                            <span>

                                ${
                                    schedule.is_active

                                    ?

                                    '<span class="badge text-bg-success">فعال</span>'

                                    :

                                    '<span class="badge text-bg-secondary">غیرفعال</span>'

                                }

                            </span>


                        </div>



                        <div
                            class="small text-secondary mt-2"
                        >

                            نوع گزارش:
                            ${escapeHtml(
                                schedule.report_type
                            )}

                            <br>


                            زمان:
                            ${schedule.send_time}


                            <br>


                            مقصد:
                            ${escapeHtml(
                                schedule.target_title
                            )}

                            <br>
                            اجرای بعدی:
                            ${schedule.next_run_at ? new Date(schedule.next_run_at).toLocaleString("fa-IR") : "—"}

                        </div>




                        <div class="mt-3">


                            <button
                                class="btn btn-sm btn-outline-primary edit-schedule"
                                data-id="${schedule.id}"
                            >
                                ویرایش
                            </button>



                            <button
                                class="btn btn-sm btn-outline-danger delete-schedule"
                                data-id="${schedule.id}"
                            >
                                حذف
                            </button>


                        </div>


                    </div>

                    `;


                }
            );

        }






        async function loadHistory(){

            const data =
                await api(
                    historyUrl
                );


            const rows =
                data.results
                ||
                data;



            const body =
                document.getElementById(
                    "delivery-history"
                );


            if(!body){

                return;

            }



            body.innerHTML =
                "";



            rows.forEach(
                item => {


                    body.innerHTML += `

                    <tr>


                        <td>

                            ${new Date(
                                item.created_at
                            )
                            .toLocaleString(
                                "fa-IR"
                            )}

                        </td>



                        <td>

                            ${escapeHtml(
                                item.report_type
                            )}

                        </td>



                        <td>

                            ${escapeHtml(
                                item.target_title
                            )}

                        </td>



                        <td>


                            ${
                                item.status === "success"
                                ? '<span class="badge text-bg-success">موفق</span>'
                                : item.status === "pending"
                                    ? '<span class="badge text-bg-warning">در حال ارسال</span>'
                                    : '<span class="badge text-bg-danger">ناموفق</span>'
                            }


                        </td>



                        <td>

                            ${escapeHtml(
                                item.error
                                ||
                                ""
                            )}

                        </td>



                    </tr>

                    `;


                }
            );


        }








        function openScheduleModal(
            schedule=null
        ){


            document.getElementById(
                "schedule-id"
            ).value =
                schedule?.id
                ||
                "";



            document.getElementById(
                "schedule-title"
            ).value =
                schedule?.title
                ||
                "";



            document.getElementById(
                "schedule-report-type"
            ).value =
                schedule?.report_type
                ||
                "daily";



            document.getElementById(
                "schedule-target"
            ).value =
                schedule?.target
                ||
                "";

            const instructor = document.getElementById("schedule-instructor");
            if(instructor){
                instructor.value = schedule?.instructor || "";
            }
            toggleInstructor();


            document.getElementById(
                "schedule-frequency"
            ).value =
                schedule?.frequency
                ||
                "daily";



            document.getElementById(
                "schedule-time"
            ).value =
                schedule?.send_time
                ||
                "08:00";



            document.getElementById(
                "schedule-weekday"
            ).value =
                schedule?.weekday
                ??
                5;



            document.getElementById(
                "schedule-shift"
            ).value =
                schedule?.shift
                ||
                "all";



            document.getElementById(
                "schedule-active"
            ).checked =
                schedule
                ?
                schedule.is_active
                :
                true;

            document.getElementById("weekday-wrapper")?.classList.toggle(
                "d-none",
                document.getElementById("schedule-frequency")?.value !== "weekly"
            );


            const modal =
                document.getElementById(
                    "schedule-modal"
                );


            new bootstrap.Modal(
                modal
            ).show();


        }






        async function deleteSchedule(
            id
        ){


            if(
                !confirm(
                    "این زمان‌بندی حذف شود؟"
                )
            ){

                return;

            }



            await api(
                `${schedulesUrl}${id}/`,
                {
                    method:
                        "DELETE",
                }
            );



            await loadSchedules();


        }






        function toggleInstructor(){
            const isFreePerson = document.getElementById("schedule-report-type")?.value === "free_person";
            document.getElementById("schedule-instructor-wrapper")?.classList.toggle("d-none", !isFreePerson);
        }

        document.getElementById("schedule-report-type")?.addEventListener("change", toggleInstructor);


        document
        .getElementById(
            "new-schedule"
        )
        ?.addEventListener(
            "click",
            () => {

                openScheduleModal();

            }
        );






        document
        .getElementById(
            "schedule-frequency"
        )
        ?.addEventListener(
            "change",
            event => {


                const wrapper =
                    document.getElementById(
                        "weekday-wrapper"
                    );



                if(
                    event.target.value
                    ===
                    "weekly"
                ){

                    wrapper.classList.remove(
                        "d-none"
                    );

                }

                else {

                    wrapper.classList.add(
                        "d-none"
                    );

                }


            }
        );







        document
        .getElementById(
            "schedule-form"
        )
        ?.addEventListener(
            "submit",
            async event => {


                event.preventDefault();



                const id =
                    document.getElementById(
                        "schedule-id"
                    ).value;



                const payload = {


                    title:
                        document.getElementById(
                            "schedule-title"
                        ).value,


                    report_type:
                        document.getElementById(
                            "schedule-report-type"
                        ).value,


                    target:
                        document.getElementById(
                            "schedule-target"
                        ).value,

                    instructor:
                        document.getElementById("schedule-report-type").value === "free_person"
                            ? (document.getElementById("schedule-instructor").value || null)
                            : null,


                    frequency:
                        document.getElementById(
                            "schedule-frequency"
                        ).value,


                    send_time:
                        document.getElementById(
                            "schedule-time"
                        ).value,


                    weekday:
                        document.getElementById("schedule-frequency").value === "weekly"
                            ? Number(document.getElementById("schedule-weekday").value)
                            : null,


                    shift:
                        document.getElementById(
                            "schedule-shift"
                        ).value,


                    is_active:
                        document.getElementById(
                            "schedule-active"
                        ).checked,

                };




                try {


                    await api(

                        id
                        ?
                        `${schedulesUrl}${id}/`
                        :
                        schedulesUrl,


                        {

                            method:
                                id
                                ?
                                "PATCH"
                                :
                                "POST",


                            body:
                                JSON.stringify(
                                    payload
                                ),

                        }

                    );



                    bootstrap.Modal
                    .getInstance(
                        document.getElementById(
                            "schedule-modal"
                        )
                    )
                    .hide();



                    await loadSchedules();



                }


                catch(error){


                    const box =
                        document.getElementById(
                            "schedule-error"
                        );


                    box.textContent =
                        error.message;


                    box.classList.remove(
                        "d-none"
                    );


                }


            }
        );









        document
        .addEventListener(
            "click",
            event => {


                const edit =
                    event.target.closest(
                        ".edit-schedule"
                    );



                if(edit){


                    const schedule =
                        schedules.find(
                            item =>
                                item.id
                                ==
                                edit.dataset.id
                        );


                    openScheduleModal(
                        schedule
                    );


                    return;

                }





                const remove =
                    event.target.closest(
                        ".delete-schedule"
                    );



                if(remove){

                    deleteSchedule(
                        remove.dataset.id
                    );

                }


            }
        );







        async function init(){


            try{


                await Promise.all([

                    loadTargets(),

                    loadInstructors(),

                    loadSchedules(),

                    loadHistory(),

                ]);


            }


            catch(error){


                console.error(
                    error
                );


            }


        }




        init();


    }
);