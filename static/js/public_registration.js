document.addEventListener("DOMContentLoaded", () => {
    const registrationForm =
        document.getElementById(
            "public-registration-form"
        );

    if (!registrationForm) {
        return;
    }


    const operationId =
        document.getElementById(
            "public-operation-id"
        );

    const errorBox =
        document.getElementById(
            "public-registration-error"
        );

    const submitButton =
        document.getElementById(
            "public-registration-submit"
        );

    const receiptForm =
        document.getElementById(
            "public-receipt-form"
        );

    const receiptMessage =
        document.getElementById(
            "public-receipt-message"
        );


    function newOperationId() {
        if (crypto.randomUUID) {
            return crypto.randomUUID();
        }

        return (
            Date.now().toString(16)
            + "-"
            + Math.random()
                .toString(16)
                .slice(2)
        );
    }


    operationId.value =
        newOperationId();


    function errorText(data) {
        if (data.message) {
            return data.message;
        }

        if (!data.errors) {
            return "خطایی رخ داد.";
        }

        return Object.values(
            data.errors
        )
            .flat(Infinity)
            .join(" ");
    }


    registrationForm.addEventListener(
        "submit",
        async event => {
            event.preventDefault();


            errorBox.classList.add(
                "d-none"
            );

            submitButton.disabled = true;


            try {
                const response = await fetch(
                    registrationForm.action,
                    {
                        method: "POST",

                        body:
                            new FormData(
                                registrationForm
                            ),

                        credentials:
                            "same-origin",
                    }
                );


                const data =
                    await response.json();


                if (!response.ok) {
                    throw new Error(
                        errorText(data)
                    );
                }


                registrationForm.innerHTML = `
                    <div class="card-body p-5 text-center">

                        <h2 class="h4 mb-3">
                            اطلاعات شما با موفقیت ثبت شد
                        </h2>

                        <p class="text-secondary">
                            همکار مجموعه با شما در تماس خواهد بود.
                        </p>

                        <div class="alert alert-success">

                            کد پیگیری:

                            <strong>
                                ${data.tracking_code}
                            </strong>

                        </div>

                        <button
                            type="button"
                            class="btn btn-primary"
                            onclick="location.reload()"
                        >
                            ثبت کودک دیگر
                        </button>

                    </div>
                `;

            } catch (error) {
                errorBox.textContent =
                    error.message;

                errorBox.classList.remove(
                    "d-none"
                );

                submitButton.disabled =
                    false;
            }
        }
    );


    receiptForm.addEventListener(
        "submit",
        async event => {
            event.preventDefault();


            receiptMessage.className =
                "alert mt-3 d-none";


            try {
                const response = await fetch(
                    receiptForm.action,
                    {
                        method: "POST",

                        body:
                            new FormData(
                                receiptForm
                            ),

                        credentials:
                            "same-origin",
                    }
                );


                const data =
                    await response.json();


                if (!response.ok) {
                    throw new Error(
                        errorText(data)
                    );
                }


                receiptMessage.textContent =
                    data.message;

                receiptMessage.className =
                    "alert alert-success mt-3";

                receiptForm.reset();

            } catch (error) {
                receiptMessage.textContent =
                    error.message;

                receiptMessage.className =
                    "alert alert-danger mt-3";
            }
        }
    );
});