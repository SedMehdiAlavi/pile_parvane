document.addEventListener(
    "DOMContentLoaded",
    () => {
        const requestPage =
            document.getElementById(
                "password-reset-page"
            );

        const verifyPage =
            document.getElementById(
                "password-reset-verify-page"
            );

        const newPage =
            document.getElementById(
                "password-reset-new-page"
            );


        function csrfToken() {
            return document.querySelector(
                "[name=csrfmiddlewaretoken]"
            )?.value;
        }


        function errorText(data) {
            if (data.detail) {
                return Array.isArray(
                    data.detail
                )
                    ? data.detail.join(" ")
                    : data.detail;
            }

            return Object.values(
                data
            )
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
                throw new Error(
                    errorText(data)
                    || "خطایی رخ داد."
                );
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


        if (requestPage) {
            document.getElementById(
                "password-reset-form"
            ).addEventListener(
                "submit",
                async event => {
                    event.preventDefault();


                    const errorBox =
                        document.getElementById(
                            "password-reset-error"
                        );

                    errorBox.classList.add(
                        "d-none"
                    );


                    try {
                        const data =
                            await request(
                                requestPage
                                    .dataset
                                    .apiUrl,
                                {
                                    method: "POST",

                                    headers: {
                                        "X-CSRFToken":
                                            csrfToken(),
                                    },

                                    body:
                                        JSON.stringify({
                                            email:
                                                document.getElementById(
                                                    "password-reset-email"
                                                ).value.trim(),
                                        }),
                                }
                            );


                        window.location.href =
                            `/password-reset/${data.public_id}/verify/`;

                    } catch (error) {
                        showError(
                            errorBox,
                            error.message
                        );
                    }
                }
            );
        }


        if (verifyPage) {
            const errorBox =
                document.getElementById(
                    "password-reset-verify-error"
                );


            document.getElementById(
                "password-reset-verify-form"
            ).addEventListener(
                "submit",
                async event => {
                    event.preventDefault();

                    errorBox.classList.add(
                        "d-none"
                    );


                    try {
                        await request(
                            verifyPage
                                .dataset
                                .verifyUrl,
                            {
                                method: "POST",

                                headers: {
                                    "X-CSRFToken":
                                        csrfToken(),
                                },

                                body:
                                    JSON.stringify({
                                        code:
                                            document.getElementById(
                                                "password-reset-code"
                                            ).value.trim(),
                                    }),
                            }
                        );


                        window.location.href =
                            verifyPage
                            .dataset
                            .nextUrl;

                    } catch (error) {
                        showError(
                            errorBox,
                            error.message
                        );
                    }
                }
            );


            document.getElementById(
                "password-reset-resend"
            ).addEventListener(
                "click",
                async () => {
                    errorBox.classList.add(
                        "d-none"
                    );


                    try {
                        await request(
                            verifyPage
                                .dataset
                                .resendUrl,
                            {
                                method: "POST",

                                headers: {
                                    "X-CSRFToken":
                                        csrfToken(),
                                },

                                body:
                                    "{}",
                            }
                        );

                    } catch (error) {
                        showError(
                            errorBox,
                            error.message
                        );
                    }
                }
            );
        }


        if (newPage) {
            document.getElementById(
                "password-reset-new-form"
            ).addEventListener(
                "submit",
                async event => {
                    event.preventDefault();


                    const errorBox =
                        document.getElementById(
                            "password-reset-new-error"
                        );


                    errorBox.classList.add(
                        "d-none"
                    );


                    const password =
                        document.getElementById(
                            "password-reset-new-password"
                        ).value;

                    const confirm =
                        document.getElementById(
                            "password-reset-new-confirm"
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


                    try {
                        await request(
                            newPage
                                .dataset
                                .setUrl,
                            {
                                method: "POST",

                                headers: {
                                    "X-CSRFToken":
                                        csrfToken(),
                                },

                                body:
                                    JSON.stringify({
                                        new_password:
                                            password,

                                        new_password_confirm:
                                            confirm,
                                    }),
                            }
                        );


                        window.location.href =
                            newPage
                            .dataset
                            .loginUrl;

                    } catch (error) {
                        showError(
                            errorBox,
                            error.message
                        );
                    }
                }
            );
        }
    }
);