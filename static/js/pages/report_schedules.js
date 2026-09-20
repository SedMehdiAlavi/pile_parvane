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



        const csrf =
            document.querySelector(
                "[name=csrfmiddlewaretoken]"
            )?.value;



        let schedules = [];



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
                            "Content-Type":
                                "application/json",

                            ...(csrf
                                ? {
                                    "X-CSRFToken":
                                        csrf
                                }
                                : {}
                            ),

                            ...(options.headers || {})
                        },


                        ...options,

                    }
                );



            let data={};


            try{

                data =
                    await response.json();

            }catch(e){}



            if(
                !response.ok
            ){

                throw new Error(
                    Object.values(data)
                    .flat()
                    .join(" ")
                    ||
                    "خطا در عملیات"
                );

            }


            return data;

        }





        async function loadSchedules(){

            const data =
                await api(
                    schedulesUrl
                );


            schedules =
                data.results || data;



            renderSchedules();

        }




        function renderSchedules(){

            let container =
                document.getElementById(
                    "schedule-list"
                );


            if(!container){

                container =
                    document.createElement(
                        "div"
                    );

                container.id =
                    "schedule-list";


                document
                .querySelector(
                    ".card-body"
                )
                ?.appendChild(
                    container
                );
            }


            container.innerHTML =
                "";



            schedules.forEach(
                schedule => {

                    container.innerHTML += `

                    <div
                        class="border rounded p-3 mb-2"
                    >

                        <div class="d-flex justify-content-between">

                            <strong>
                                ${escapeHtml(
                                    schedule.title
                                )}
                            </strong>


                            <span>
                                ${
                                    schedule.is_active
                                    ?
                                    "فعال"
                                    :
                                    "غیرفعال"
                                }
                            </span>


                        </div>


                        <div class="small text-secondary mt-2">

                            گزارش:
                            ${escapeHtml(
                                schedule.report_type
                            )}

                            |

                            ساعت:
                            ${schedule.send_time}


                        </div>



                        <div class="small">

                            مقصد:
                            ${escapeHtml(
                                schedule.target_title
                            )}

                        </div>


                        <button
                            class="btn btn-sm btn-outline-danger mt-2 delete-schedule"
                            data-id="${schedule.id}"
                        >
                            حذف
                        </button>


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
                data.results || data;


            const body =
                document.getElementById(
                    "delivery-history"
                );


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
                                item.status
                                ===
                                "success"

                                ?
                                '<span class="badge text-bg-success">موفق</span>'

                                :

                                '<span class="badge text-bg-danger">ناموفق</span>'
                            }

                        </td>


                        <td>
                            ${escapeHtml(
                                item.error || ""
                            )}
                        </td>


                    </tr>

                    `;

                }
            );

        }






        async function deleteSchedule(
            id
        ){

            if(
                !confirm(
                    "حذف شود؟"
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





        document
        .getElementById(
            "delivery-history"
        )
        ?.addEventListener(
            "click",
            () => {}
        );



        document
        .addEventListener(
            "click",
            event => {

                const button =
                    event.target.closest(
                        ".delete-schedule"
                    );


                if(
                    !button
                ){

                    return;

                }


                deleteSchedule(
                    button.dataset.id
                );

            }
        );






        async function init(){

            try{

                await Promise.all([
                    loadSchedules(),
                    loadHistory(),
                ]);


            }catch(error){

                console.error(
                    error
                );

            }

        }



        init();

    }
);