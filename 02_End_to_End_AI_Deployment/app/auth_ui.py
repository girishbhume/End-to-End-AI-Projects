import os
from urllib.parse import urlencode

import streamlit as st

from auth import (
    register_user,
    authenticate_user,
    create_password_reset_token,
    reset_password,
)
from email_service import send_password_reset_email
from auth_config import RESET_TOKEN_EXPIRE_MINUTES


APP_BASE_URL = os.getenv(
    "APP_BASE_URL",
    "http://localhost:8508"
).rstrip("/")


def render_password_reset(db, token):

    st.subheader("Create New Password")

    st.info(
        f"Your reset link is valid for "
        f"{RESET_TOKEN_EXPIRE_MINUTES} minutes."
    )

    with st.form("password_reset_form"):

        new_password = st.text_input(
            "New Password",
            type="password"
        )

        confirm_password = st.text_input(
            "Confirm New Password",
            type="password"
        )

        submitted = st.form_submit_button(
            "Reset Password",
            use_container_width=True
        )

    if submitted:

        if not new_password or not confirm_password:
            st.error("Please fill in both password fields.")

        elif new_password != confirm_password:
            st.error("Passwords do not match.")

        elif len(new_password) < 8:
            st.error("Password must contain at least 8 characters.")

        else:
            success = reset_password(db, token, new_password)

            if success:
                st.session_state["password_reset_success"] = True
                st.query_params.clear()
                st.rerun()
            else:
                st.error(
                    "This reset link is invalid or expired. "
                    "Please request a new password reset link."
                )


def render_auth(db):

    reset_token = st.query_params.get("reset_token")

    if reset_token:
        st.title("CONNECTTEL AI")
        st.caption("Secure Password Recovery")
        render_password_reset(db, reset_token)
        return False

    st.markdown("""
        <style>
        .auth-title {
            text-align: center;
            color: #20D6C2;
            font-size: 34px;
            font-weight: 800;
        }
        .auth-subtitle {
            text-align: center;
            color: #A9B8CC;
            margin-bottom: 25px;
        }
        </style>
    """, unsafe_allow_html=True)

    left, center, right = st.columns([1, 1.5, 1])

    with center:

        st.markdown(
            '<div class="auth-title">CONNECTTEL AI</div>',
            unsafe_allow_html=True
        )

        st.markdown(
            '<div class="auth-subtitle">'
            'Intelligent Customer Churn Prediction Platform'
            '</div>',
            unsafe_allow_html=True
        )

        if st.session_state.pop("password_reset_success", False):
            st.success(
                "Password reset successful! Please login "
                "using your new password."
            )

        mode = st.radio(
            "Authentication",
            ["Login", "Create New Account", "Forgot Password"],
            horizontal=True,
            label_visibility="collapsed"
        )

        st.divider()

        if mode == "Login":

            st.subheader("Welcome Back")

            with st.form("login_form"):

                email = st.text_input("Email Address")

                password = st.text_input(
                    "Password",
                    type="password"
                )

                submitted = st.form_submit_button(
                    "Login",
                    use_container_width=True
                )

            if submitted:

                if not email.strip() or not password:
                    st.error("Please enter email and password.")

                else:
                    user = authenticate_user(
                        db, email, password
                    )

                    if user:
                        st.session_state.user_id = user.id
                        st.session_state.user_name = user.name
                        st.session_state.user_email = user.email
                        st.session_state.authenticated = True

                        st.success("Login successful!")
                        st.rerun()

                    else:
                        st.error("Invalid email or password.")

        elif mode == "Create New Account":

            st.subheader("Create Your Account")

            with st.form("signup_form"):

                name = st.text_input("Full Name")
                email = st.text_input("Email Address")

                password = st.text_input(
                    "Create Password",
                    type="password"
                )

                confirm_password = st.text_input(
                    "Confirm Password",
                    type="password"
                )

                submitted = st.form_submit_button(
                    "Create Account",
                    use_container_width=True
                )

            if submitted:

                if password != confirm_password:
                    st.error("Passwords do not match.")

                elif len(password) < 8:
                    st.error(
                        "Password must contain at least 8 characters."
                    )

                else:
                    success, message = register_user(
                        db, name, email, password
                    )

                    if success:
                        st.success(message)
                        st.info(
                            "Your account is ready. Please login."
                        )
                    else:
                        st.error(message)

        elif mode == "Forgot Password":

            st.subheader("Reset Your Password")

            st.write(
                "Enter your registered email address. "
                "If an account exists, you will receive "
                "password reset instructions."
            )

            with st.form("forgot_password_form"):

                email = st.text_input("Email Address")

                submitted = st.form_submit_button(
                    "Send Reset Link",
                    use_container_width=True
                )

            if submitted:

                if not email.strip():
                    st.error("Please enter your email address.")

                else:
                    token = create_password_reset_token(
                        db, email
                    )

                    if token:
                        reset_link = (
                            f"{APP_BASE_URL}/?"
                            f"{urlencode({'reset_token': token})}"
                        )

                        try:
                            send_password_reset_email(
                                email.strip(),
                                reset_link
                            )
                        except Exception:
                            pass

                    st.success(
                        "If an account exists with that email, "
                        "password reset instructions will be sent."
                    )

    return st.session_state.get("authenticated", False)
