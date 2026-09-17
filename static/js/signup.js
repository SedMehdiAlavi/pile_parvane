document.addEventListener(
    "DOMContentLoaded",
    () => {
        const signupPage =
            document.getElementById(
                "signup-page"
            );

        const verifyPage =
            document.getElementById(
                "signup-verify-page"
            );


        function csrfToken() {
            return document
                .querySelector(
                    "[name=csrfmiddlewaretoken]"
                )
                ?.value;
        }


        function errorText(data) {
            if (!data) {
                return "خطایی رخ داد.";
            }

            if (data.detail) {
                return Array.isArray(
                    data.detail
                )
                    ? data.detail.join(" ")
                    : data.detail;
            }

            return Object.values(data)
                .flat(Infinity)
                .join(" ");
        }


        async function request(
            url,
            options = {},
        ) {
            const response =
                await fetch(
                    url,
                    {
                        credentials:
                            "same-origin",

                        ...options,

                        headers: {
                            "Content-Type":
                                "application/json",

                            ...options.headers,
                        },
                    }
                );


            let data = {};

            try {
                data =
                    await response.json();
            } catch {
            }


            if (!response.ok) {
                const error =
                    new Error(
                        errorText(data)
                    );

                error.data = data;
                error.status =
                    response.status;

                throw error;
            }


            return data;
        }


        function showError(
            element,
            message,
        ) {
            element.textContent =
                message;

            element.classList.remove(
                "d-none"
            );
        }


        function hideError(
            element,
        ) {
            element.textContent = "";

            element.classList.add(
                "d-none"
            );
        }


        if (signupPage) {
            const form =
                document.getElementById(
                    "signup-form"
                );

            const errorBox =
                document.getElementById(
                    "signup-error"
                );

            const submitButton =
                document.getElementById(
                    "signup-submit"
                );


            form.addEventListener(
                "submit",
                async event => {
                    event.preventDefault();

                    hideError(
                        errorBox
                    );


                    const password =
                        document.getElementById(
                            "signup-password"
                        ).value;

                    const confirm =
                        document.getElementById(
                            "signup-password-confirm"
                        ).value;


                    if (
                        password
                        !== confirm
                    ) {
                        showError(
                            errorBox,
                            "تکرار رمز عبور صحیح نیست."
                        );

                        return;
                    }


                    const payload = {
                        organization_id:
                            Number(
                                signupPage
                                    .dataset
                                    .organizationId
                            ),

                        name:
                            document.getElementById(
                                "signup-name"
                            ).value.trim(),

                        username:
                            document.getElementById(
                                "signup-username"
                            ).value.trim(),

                        email:
                            document.getElementById(
                                "signup-email"
                            ).value.trim(),

                        mobile:
                            document.getElementById(
                                "signup-mobile"
                            ).value.trim(),

                        position:
                            document.getElementById(
                                "signup-position"
                            ).value.trim(),

                        password:
                            password,

                        password_confirm:
                            confirm,
                    };


                    submitButton.disabled =
                        true;


                    try {
                        const data =
                            await request(
                                signupPage
                                    .dataset
                                    .apiUrl,
                                {
                                    method:
                                        "POST",

                                    headers: {
                                        "X-CSRFToken":
                                            csrfToken(),
                                    },

                                    body:
                                        JSON.stringify(
                                            payload
                                        ),
                                }
                            );


                        const slug =
                            signupPage
                                .dataset
                                .organizationSlug;


                        window.location.href =
                            `/signup/${encodeURIComponent(slug)}/verify/${data.public_id}/`;

                    } catch (error) {
                        showError(
                            errorBox,
                            error.message
                        );

                    } finally {
                        submitButton.disabled =
                            false;
                    }
                }
            );
        }


        if (verifyPage) {
            const form =
                document.getElementById(
                    "verify-form"
                );

            const codeInput =
                document.getElementById(
                    "verify-code"
                );

            const errorBox =
                document.getElementById(
                    "verify-error"
                );

            const successBox =
                document.getElementById(
                    "verify-success"
                );

            const resendButton =
                document.getElementById(
                    "resend-code"
                );


            form.addEventListener(
                "submit",
                async event => {
                    event.preventDefault();

                    hideError(
                        errorBox
                    );

                    successBox
                        .classList
                        .add(
                            "d-none"
                        );


                    try {
                        const data =
                            await request(
                                verifyPage
                                    .dataset
                                    .verifyUrl,
                                {
                                    method:
                                        "POST",

                                    headers: {
                                        "X-CSRFToken":
                                            csrfToken(),
                                    },

                                    body:
                                        JSON.stringify({
                                            code:
                                                codeInput
                                                .value
                                                .trim(),
                                        }),
                                }
                            );


                        if (
                            data.status
                            === "pending_approval"
                        ) {
                            successBox.textContent =
                                "ایمیل تأیید شد. درخواست شما برای تأیید مدیر ارسال شد.";

                            successBox.classList.remove(
                                "d-none"
                            );

                            codeInput.disabled =
                                true;

                            form.querySelector(
                                'button[type="submit"]'
                            ).disabled =
                                true;

                            resendButton.disabled =
                                true;
                        }

                    } catch (error) {
                        showError(
                            errorBox,
                            error.message
                        );
                    }
                }
            );


            resendButton.addEventListener(
                "click",
                async () => {
                    hideError(
                        errorBox
                    );

                    resendButton.disabled =
                        true;


                    try {
                        await request(
                            verifyPage
                                .dataset
                                .resendUrl,
                            {
                                method:
                                    "POST",

                                headers: {
                                    "X-CSRFToken":
                                        csrfToken(),
                                },

                                body:
                                    JSON.stringify(
                                        {}
                                    ),
                            }
                        );


                        successBox.textContent =
                            "کد جدید ارسال شد.";

                        successBox
                            .classList
                            .remove(
                                "d-none"
                            );

                    } catch (error) {
                        showError(
                            errorBox,
                            error.message
                        );

                    } finally {
                        resendButton.disabled =
                            false;
                    }
                }
            );
        }
    }
);