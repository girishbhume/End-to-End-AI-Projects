from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

APP_DIR = Path(__file__).resolve().parent
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

import streamlit as st
import requests
import json
import os
import pandas as pd
import plotly.express as px
import ast

from datetime import datetime
from io import BytesIO
from fpdf import FPDF
from sqlalchemy.orm import sessionmaker

from database import engine, init_db, Prediction
from auth_ui import render_auth
from api.shap_service import (
    get_global_feature_importance,
    explain_customer
)

# ---------------- PAGE CONFIG ----------------

st.set_page_config(
    page_title="ConnectTel AI",
    page_icon="ðŸ“Š",
    layout="wide"
)

API_URL = os.getenv("API_URL", "http://127.0.0.1:8000/predict")
# ---------------- DATABASE ----------------

init_db()

SessionLocal = sessionmaker(bind=engine)


# ---------------- THEME ----------------

theme_mode = st.sidebar.selectbox(
    "Appearance",
    ["Light Mode", "Dark Mode"],
    key="app_theme"
)

accent_color = "#38BDF8"

if theme_mode == "Light Mode":
    bg_color = "#FFFFFF"
    text_color = "#111827"
    sidebar_color = "#F1F7FB"
    card_color = "#F0F9FF"
    border_color = "#D6EAF5"
    input_bg = "#FFFFFF"
    button_bg = "#FFFFFF"
    button_text = "#111827"

else:
    bg_color = "#000000"
    text_color = "#FFFFFF"
    sidebar_color = "#101010"
    card_color = "#171717"
    border_color = "#333333"
    input_bg = "#171717"
    button_bg = "#000000"
    button_text = "#FFFFFF"


# Light Mode only styling fixes (Dark Mode is intentionally untouched).
if theme_mode == "Light Mode":
    light_mode_only_css = """
/* Light Mode: keep selectbox values, suggestions, and menus readable */
[data-testid="stSelectbox"] [data-baseweb="select"] > div {
    background-color: #F0F9FF !important;
    color: #111827 !important;
    border-color: #38BDF8 !important;
}

[data-testid="stSelectbox"] [data-baseweb="select"] > div *,
[data-testid="stSelectbox"] [data-baseweb="select"] input {
    color: #111827 !important;
    -webkit-text-fill-color: #111827 !important;
}

[data-baseweb="popover"] [role="listbox"] {
    background-color: #FFFFFF !important;
}

[data-baseweb="popover"] [role="option"] {
    background-color: #FFFFFF !important;
    color: #111827 !important;
}

[data-baseweb="popover"] [role="option"]:hover {
    background-color: #F0F9FF !important;
    color: #111827 !important;
}

/* Light Mode: Download PDF buttons readable (white bg, dark text,
   sky-blue border, sky-blue hover) */
[data-testid="stDownloadButton"] button {
    background: #FFFFFF !important;
    color: #111827 !important;
    -webkit-text-fill-color: #111827 !important;
    border: 1px solid #38BDF8 !important;
    border-radius: 9px;
    font-weight: 700;
}

[data-testid="stDownloadButton"] button * {
    color: #111827 !important;
    -webkit-text-fill-color: #111827 !important;
}

[data-testid="stDownloadButton"] button svg,
[data-testid="stDownloadButton"] button svg * {
    fill: #111827 !important;
}

[data-testid="stDownloadButton"] button:hover {
    background: #38BDF8 !important;
    color: #000000 !important;
    -webkit-text-fill-color: #000000 !important;
}

[data-testid="stDownloadButton"] button:hover * {
    color: #000000 !important;
    -webkit-text-fill-color: #000000 !important;
}

[data-testid="stDownloadButton"] button:hover svg,
[data-testid="stDownloadButton"] button:hover svg * {
    fill: #000000 !important;
}

/* Light Mode: history table readability (white bg, dark text,
   light-sky header, visible borders) */
[data-testid="stTable"] {
    background-color: #FFFFFF;
    border: 1px solid #D6EAF5;
    border-radius: 10px;
}

[data-testid="stTable"] table {
    color: #111827;
}

[data-testid="stTable"] th {
    background-color: #F0F9FF !important;
    color: #111827 !important;
    font-weight: 700;
}

[data-testid="stTable"] td {
    background-color: #FFFFFF !important;
    color: #111827 !important;
}
"""
else:
    light_mode_only_css = ""

st.markdown(f"""
<style>
.stApp {{
    background-color: {bg_color};
    color: {text_color};
}}

.main .block-container {{
    max-width: 1400px;
    padding-top: 2rem;
}}

[data-testid="stSidebar"] {{
    background-color: {sidebar_color};
    border-right: 1px solid {border_color};
}}

[data-testid="stSidebar"] * {{
    color: {text_color};
}}

.stApp h1, .stApp h2, .stApp h3, .stApp h4 {{
    color: {text_color};
    font-weight: 700;
}}

.stApp p, .stApp label {{
    color: {text_color};
}}

[data-testid="stMetric"] {{
    background-color: {card_color};
    border: 1px solid {border_color};
    padding: 20px;
    border-radius: 14px;
}}

[data-testid="stMetricValue"] {{
    color: {accent_color};
    font-weight: 700;
}}

.stButton button, .stFormSubmitButton button {{
    background-color: {button_bg};
    color: {button_text};
    border: 1px solid {accent_color};
    border-radius: 9px;
    font-weight: 700;
}}

.stButton button:hover, .stFormSubmitButton button:hover {{
    background-color: {accent_color};
    color: #000000;
}}

.stTextInput input, .stNumberInput input,
.stTextArea textarea {{
    background-color: {input_bg};
    color: {text_color};
    border: 1px solid {border_color};
    border-radius: 8px;
}}

.stSelectbox div[data-baseweb="select"] > div {{
    background-color: {input_bg};
    border-color: {border_color};
}}

[data-testid="stForm"] {{
    background-color: {card_color};
    border: 1px solid {border_color};
    border-radius: 14px;
    padding: 20px;
}}

hr {{
    border-color: {border_color};
}}

/* ---------- Website-wide cursor behaviour ---------- */
.stApp {{
    cursor: default;
}}

.stApp p, .stApp span, .stApp h1, .stApp h2, .stApp h3,
.stApp h4, .stApp h5, .stApp h6, .stApp li, .stApp td,
.stApp th, .stApp label {{
    cursor: text;
}}

.stApp button, .stApp button *,
.stApp a, .stApp a *,
.stApp [role="button"], .stApp [role="button"] *,
.stApp [role="tab"], .stApp [role="tab"] *,
.stApp [role="option"], .stApp [role="option"] *,
.stApp [role="radio"], .stApp [role="radio"] *,
.stApp [role="combobox"],
.stApp summary, .stApp summary *,
.stApp input[type="checkbox"],
.stApp input[type="radio"],
.stApp select,
.stApp [data-baseweb="select"],
.stApp [data-baseweb="select"] * {{
    cursor: pointer !important;
}}

.stApp input[type="text"],
.stApp input[type="email"],
.stApp input[type="password"],
.stApp input[type="number"],
.stApp textarea {{
    cursor: text !important;
}}

{light_mode_only_css}
</style>
""", unsafe_allow_html=True)


# ---------------- SESSION ----------------

if "authenticated" not in st.session_state:
    st.session_state.authenticated = False


if not st.session_state.authenticated:

    with SessionLocal() as db:
        render_auth(db)

    st.stop()


# ---------------- SIDEBAR ----------------

st.sidebar.title("CONNECTTEL AI")

st.sidebar.write(
    f"Welcome, {st.session_state.user_name}"
)

st.sidebar.divider()

pages = [
    "Dashboard",
    "Predict Churn",
    "Analytics",
    "Prediction History",
    "PDF Reports",
    "SHAP Model Insights",
    "About Model",
    "My Account"
]

if "quick_page" in st.session_state:
    default_index = pages.index(st.session_state["quick_page"])
    st.session_state.pop("quick_page")
else:
    default_index = 0

page = st.sidebar.radio(
    "Navigation",
    pages,
    index=default_index
)

st.sidebar.divider()

if st.sidebar.button("Logout", use_container_width=True):

    for key in [
        "authenticated",
        "user_id",
        "user_name",
        "user_email"
    ]:
        st.session_state.pop(key, None)

    st.rerun()


user_id = st.session_state.user_id

# Only retrieve this user's predictions
with SessionLocal() as db:
    user_predictions = (
        db.query(Prediction)
        .filter(Prediction.user_id == user_id)
        .order_by(Prediction.created_at.desc())
        .all()
    )


def _safe_pdf_text(value):
    text = "" if value is None else str(value)
    return text.encode("latin-1", "replace").decode("latin-1")


def generate_prediction_pdf(prediction):

    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    pdf.set_font("Arial", "B", 18)
    pdf.cell(0, 12, "ConnectTel AI", ln=True, align="C")

    pdf.set_font("Arial", "B", 14)
    pdf.cell(0, 10, "Customer Churn Prediction Report", ln=True)

    pdf.ln(5)
    pdf.set_font("Arial", size=11)

    pdf.cell(0, 8, f"Prediction ID: {prediction.id}", ln=True)
    pdf.cell(0, 8, f"Date: {prediction.created_at}", ln=True)
    pdf.cell(0, 8, f"Prediction: {prediction.churn_result}", ln=True)

    pdf.cell(
        0, 8,
        f"Churn Probability: {prediction.churn_probability * 100:.2f}%",
        ln=True
    )

    pdf.cell(0, 8, f"Risk Level: {prediction.risk_level}", ln=True)

    pdf.ln(8)
    pdf.set_font("Arial", "B", 12)
    pdf.cell(0, 9, "Customer Information", ln=True)

    pdf.set_font("Arial", size=10)

    try:
        customer_details = json.loads(prediction.customer_data)
    except json.JSONDecodeError:
        customer_details = ast.literal_eval(prediction.customer_data)

    if not isinstance(customer_details, dict):
        customer_details = {}

    for key, value in customer_details.items():
        safe_text = f"{_safe_pdf_text(key)}: {_safe_pdf_text(value)}"

        pdf.set_x(pdf.l_margin)
        pdf.multi_cell(
            w=pdf.epw,
            h=7,
            text=safe_text,
            wrapmode="CHAR"
        )

    return bytes(pdf.output())
# ---------------- DASHBOARD ----------------

if page == "Dashboard":

    st.title("ConnectTel AI Dashboard")
    st.write(f"Welcome back, {st.session_state.user_name}!")
    st.caption("Customer Churn Prediction Overview")

    total_predictions = len(user_predictions)

    high_risk = sum(
        1 for p in user_predictions
        if p.risk_level == "High"
    )

    medium_risk = sum(
        1 for p in user_predictions
        if p.risk_level == "Medium"
    )

    low_risk = sum(
        1 for p in user_predictions
        if p.risk_level == "Low"
    )

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total Predictions", total_predictions)
    col2.metric("High Risk", high_risk)
    col3.metric("Medium Risk", medium_risk)
    col4.metric("Low Risk", low_risk)

    st.divider()

    st.subheader("Recent Predictions")

    if user_predictions:

        recent_data = []

        for prediction in user_predictions[:5]:

            recent_data.append({
                "Date": str(prediction.created_at),
                "Customer ID": prediction.id,
                "Prediction": prediction.churn_result,
                "Probability": (
                    f"{prediction.churn_probability * 100:.2f}%"
                ),
                "Risk Level": prediction.risk_level
            })

        recent_df = pd.DataFrame(recent_data)

        st.subheader("Recent Prediction Reports")

        for prediction in user_predictions[:5]:

            col1, col2, col3, col4 = st.columns([2, 2, 2, 2])

            with col1:
                st.write(f"**Prediction #{prediction.id}**")
                st.caption(str(prediction.created_at))

            with col2:
                st.write(prediction.churn_result)

            with col3:
                st.write(f"Risk: {prediction.risk_level}")

            with col4:
                pdf_data = generate_prediction_pdf(prediction)

                with st.container(key=f"dashboard_pdf_section_{prediction.id}"):
                    st.download_button(
                        label="Download PDF",
                        data=pdf_data,
                        file_name=f"ConnectTel_Prediction_{prediction.id}.pdf",
                        mime="application/pdf",
                        key=f"recent_pdf_{prediction.id}",
                        use_container_width=True
                    )
    else:

        st.info(
            "No predictions available yet. "
            "Go to Predict Churn to create your first prediction."
        )

    st.divider()

    st.subheader("Quick Navigation")

    quick_col1, quick_col2 = st.columns(2)

    with quick_col1:
        if st.button("Predict New Customer", use_container_width=True):
            st.session_state["quick_page"] = "Predict Churn"
            st.rerun()

    with quick_col2:
        if st.button("View Prediction History", use_container_width=True):
            st.session_state["quick_page"] = "Prediction History"
            st.rerun()
               # ---------------- PREDICT CHURN ----------------

elif page == "Predict Churn":

    st.title("Customer Churn Prediction")
    st.write("Enter customer details to predict churn risk.")

    with st.form("customer_prediction_form"):

        col1, col2 = st.columns(2)

        with col1:
            gender = st.selectbox("Gender", ["Female", "Male"])
            senior = st.selectbox("Senior Citizen", [0, 1])
            partner = st.selectbox("Partner", ["Yes", "No"])
            dependents = st.selectbox("Dependents", ["Yes", "No"])
            tenure = st.number_input("Tenure (months)", 0, 72, 12)
            phone = st.selectbox("Phone Service", ["Yes", "No"])
            multiple_lines = st.selectbox(
                "Multiple Lines",
                ["Yes", "No", "No phone service"]
            )
            internet = st.selectbox(
                "Internet Service",
                ["DSL", "Fiber optic", "No"]
            )
            online_security = st.selectbox(
                "Online Security",
                ["Yes", "No", "No internet service"]
            )
            online_backup = st.selectbox(
                "Online Backup",
                ["Yes", "No", "No internet service"]
            )

        with col2:
            device_protection = st.selectbox(
                "Device Protection",
                ["Yes", "No", "No internet service"]
            )
            tech_support = st.selectbox(
                "Tech Support",
                ["Yes", "No", "No internet service"]
            )
            streaming_tv = st.selectbox(
                "Streaming TV",
                ["Yes", "No", "No internet service"]
            )
            streaming_movies = st.selectbox(
                "Streaming Movies",
                ["Yes", "No", "No internet service"]
            )
            contract = st.selectbox(
                "Contract",
                ["Month-to-month", "One year", "Two year"]
            )
            paperless = st.selectbox(
                "Paperless Billing",
                ["Yes", "No"]
            )
            payment = st.selectbox(
                "Payment Method",
                [
                    "Electronic check",
                    "Mailed check",
                    "Bank transfer (automatic)",
                    "Credit card (automatic)"
                ]
            )
            monthly_charges = st.number_input(
                "Monthly Charges", min_value=0.0, value=70.0
            )
            total_charges = st.number_input(
                "Total Charges", min_value=0.0, value=840.0
            )

        submitted = st.form_submit_button(
            "Predict Churn",
            use_container_width=True
        )

    if submitted:

        customer = {
            "gender": gender,
            "SeniorCitizen": senior,
            "Partner": partner,
            "Dependents": dependents,
            "tenure": tenure,
            "PhoneService": phone,
            "MultipleLines": multiple_lines,
            "InternetService": internet,
            "OnlineSecurity": online_security,
            "OnlineBackup": online_backup,
            "DeviceProtection": device_protection,
            "TechSupport": tech_support,
            "StreamingTV": streaming_tv,
            "StreamingMovies": streaming_movies,
            "Contract": contract,
            "PaperlessBilling": paperless,
            "PaymentMethod": payment,
            "MonthlyCharges": monthly_charges,
            "TotalCharges": total_charges
        }

        try:

            with st.spinner("Connecting to AI prediction model..."):

                response = requests.post(
                    API_URL,
                    json=customer,
                    timeout=15
                )

            if response.status_code == 200:

                result = response.json()

                prediction = Prediction(
                    user_id=user_id,
                    churn_prediction=result["churn_prediction"],
                    churn_result=result["churn_result"],
                    churn_probability=result["churn_probability"],
                    risk_level=result["risk_level"],
                    customer_data=json.dumps(customer)
                )

                with SessionLocal() as db:
                    db.add(prediction)
                    db.commit()

                st.success("Prediction completed and saved successfully!")

                result_col1, result_col2 = st.columns(2)

                result_col1.metric(
                    "Prediction",
                    result["churn_result"]
                )

                result_col2.metric(
                    "Churn Probability",
                    f'{result["churn_probability"] * 100:.2f}%'
                )

                st.subheader("Risk Assessment")

                risk = result["risk_level"]

                if risk == "High":
                    st.error("High Churn Risk")

                elif risk == "Medium":
                    st.warning("Medium Churn Risk")

                else:
                    st.success("Low Churn Risk")

            else:

                st.error(
                    f"API Error: {response.status_code} - {response.text}"
                )

        except requests.exceptions.RequestException as error:

            st.error(
                f"Unable to connect to FastAPI. Details: {error}"
            )

        except Exception as error:

            st.error(f"Prediction could not be saved: {error}")
            # ---------------- ANALYTICS ----------------

elif page == "Analytics":

    st.title("Prediction Analytics")
    st.caption("Insights based on your prediction history.")

    if not user_predictions:

        st.info("No prediction data available. Create predictions first.")

    else:

        analytics_data = []

        for p in user_predictions:
            analytics_data.append({
                "Risk Level": p.risk_level,
                "Prediction": p.churn_result,
                "Probability": p.churn_probability * 100
            })

        analytics_df = pd.DataFrame(analytics_data)

        st.subheader("Risk Level Distribution")

        risk_counts = (
            analytics_df["Risk Level"]
            .value_counts()
            .reindex(["High", "Medium", "Low"], fill_value=0)
            .reset_index()
        )

        risk_counts.columns = ["Risk Level", "Count"]

        col1, col2 = st.columns(2)

        with col1:
            fig_pie = px.pie(
                risk_counts,
                names="Risk Level",
                values="Count",
                hole=0.45,
                title="Customer Risk Distribution"
            )
            st.plotly_chart(fig_pie, use_container_width=True)

        with col2:
            fig_bar = px.bar(
                risk_counts,
                x="Risk Level",
                y="Count",
                title="Risk Level Comparison",
                text="Count"
            )
            st.plotly_chart(fig_bar, use_container_width=True)

        st.subheader("Churn Probability Overview")

        fig_probability = px.histogram(
            analytics_df,
            x="Probability",
            nbins=10,
            title="Distribution of Churn Probabilities",
            labels={"Probability": "Churn Probability (%)"}
        )

        st.plotly_chart(
            fig_probability,
            use_container_width=True
        )
        # ---------------- PREDICTION HISTORY ----------------

elif page == "Prediction History":

    st.title("Prediction History")
    st.caption("View your previously saved customer predictions.")

    if not user_predictions:

        st.info("No prediction history available yet.")

    else:

        history_data = []

        for p in user_predictions:

            history_data.append({
                "Prediction ID": p.id,
                "Date": str(p.created_at),
                "Prediction": p.churn_result,
                "Churn Probability": (
                    f"{p.churn_probability * 100:.2f}%"
                ),
                "Risk Level": p.risk_level
            })

        history_df = pd.DataFrame(history_data)

        if theme_mode == "Light Mode":
            # Light Mode: HTML table with explicit light styling
            # (st.dataframe canvas ignores the app's light theme CSS)
            st.table(history_df.style.hide(axis="index"))
        else:
            st.dataframe(
                history_df,
                use_container_width=True,
                hide_index=True
            )

        st.divider()

        st.subheader("Prediction Details")

        selected_id = st.selectbox(
            "Select Prediction ID",
            [p.id for p in user_predictions]
        )

        selected_prediction = next(
            p for p in user_predictions
            if p.id == selected_id
        )

        st.write("**Prediction Date:**", selected_prediction.created_at)
        st.write("**Result:**", selected_prediction.churn_result)
        st.write(
            "**Churn Probability:**",
            f"{selected_prediction.churn_probability * 100:.2f}%"
        )
        st.write("**Risk Level:**", selected_prediction.risk_level)

        with st.expander("View Customer Information"):
            customer_details = json.loads(
                selected_prediction.customer_data
            )

            st.json(customer_details)
            # ---------------- PDF REPORTS ----------------

elif page == "PDF Reports":

    st.title("PDF Prediction Reports")
    st.caption("Generate and download individual customer prediction reports.")

    if not user_predictions:

        st.info("No predictions available for PDF generation.")

    else:

        selected_id = st.selectbox(
            "Select Prediction ID for PDF",
            [p.id for p in user_predictions],
            key="pdf_prediction_id"
        )

        selected_prediction = next(
            p for p in user_predictions
            if p.id == selected_id
        )

        if st.button("Generate PDF Report"):
            pdf_bytes = generate_prediction_pdf(selected_prediction)

            st.download_button(
                label="Download PDF Report",
                data=pdf_bytes,
                file_name=f"ConnectTel_Prediction_{selected_prediction.id}.pdf",
                mime="application/pdf",
                use_container_width=True
            )
            # ---------------- SHAP MODEL INSIGHTS ----------------

elif page == "SHAP Model Insights":

    st.title("SHAP Model Insights")
    st.caption(
        "Understand how customer features influence churn predictions "
        "using actual SHAP explanations."
    )

    try:
        st.subheader("Global Feature Importance")

        with st.spinner("Calculating global SHAP importance..."):
            importance_df = get_global_feature_importance()

        st.caption(
            "Mean absolute SHAP values across the background dataset. "
            "Higher values indicate stronger average influence on model "
            "output (log-odds), not direction."
        )

        top_global = importance_df.head(15).sort_values(
            "mean_abs_shap", ascending=True
        )

        fig_global = px.bar(
            top_global,
            x="mean_abs_shap",
            y="feature",
            orientation="h",
            labels={
                "mean_abs_shap": "Mean |SHAP value| (log-odds)",
                "feature": "Customer Feature"
            },
            title="Top 15 Features Influencing Model Output"
        )

        st.plotly_chart(fig_global, use_container_width=True)

        st.divider()
        st.subheader("Individual Prediction Explanation")

        if not user_predictions:
            st.info(
                "No saved predictions are available. "
                "Make a customer prediction first."
            )
        else:
            selected_id = st.selectbox(
                "Select one of your saved predictions",
                [p.id for p in user_predictions],
                key="shap_prediction_id"
            )

            selected_prediction = next(
                p for p in user_predictions if p.id == selected_id
            )

            st.write("**Prediction Result:**", selected_prediction.churn_result)
            st.write(
                "**Churn Probability:**",
                f"{selected_prediction.churn_probability * 100:.2f}%"
            )
            st.write("**Risk Level:**", selected_prediction.risk_level)

            customer_details = json.loads(
                selected_prediction.customer_data
            )

            with st.spinner("Generating individual SHAP explanation..."):
                individual_result = explain_customer(customer_details)

            explanation_df = pd.DataFrame(
                individual_result["shap_values"]
            )

            top_individual = explanation_df.head(12).sort_values(
                "shap_value", ascending=True
            )

            fig_individual = px.bar(
                top_individual,
                x="shap_value",
                y="feature",
                orientation="h",
                color="impact",
                labels={
                    "shap_value": "SHAP value (log-odds)",
                    "feature": "Customer Feature",
                    "impact": "Impact Direction"
                },
                title="Top Factors Affecting This Prediction"
            )

            st.plotly_chart(fig_individual, use_container_width=True)

            st.caption(
                "Positive SHAP values push model output toward churn; "
                "negative values push it away. Values are log-odds, "
                "not probability percentage points."
            )

            st.subheader("Top Individual Feature Contributions")

            display_df = explanation_df[
                ["feature", "shap_value", "impact"]
            ].head(10).copy()

            display_df["shap_value"] = display_df["shap_value"].round(4)

            st.dataframe(
                display_df,
                use_container_width=True,
                hide_index=True
            )

            st.caption(
                f"Base value: {individual_result['base_value']:.4f} "
                "(log-odds)."
            )

    except Exception as exc:
        st.error(
            "SHAP analysis could not be loaded. "
            "Check the model, dataset and terminal logs."
        )
        st.exception(exc)
    # ---------------- ABOUT MODEL ----------------


elif page == "About Model":


    st.title("About ConnectTel AI")

    st.write(
        "ConnectTel AI is an AI-powered customer churn prediction "
        "application designed to help understand customer retention risk."
    )

    st.divider()

    st.subheader("Project Overview")

    st.write("""
    This application connects a Streamlit frontend with a FastAPI
    backend to generate customer churn predictions using a trained
    machine learning model.
    """)

    st.subheader("Technology Stack")

    technologies = {
        "Frontend": "Streamlit",
        "Backend": "FastAPI",
        "Machine Learning": "Saved Churn Classification Model",
        "Database": "Supabase PostgreSQL with SQLAlchemy",
        "Data Analysis": "Pandas",
        "Visualizations": "Plotly",
        "PDF Reports": "FPDF"
    }

    for technology, description in technologies.items():
        st.write(f"**{technology}:** {description}")

    st.divider()

    st.subheader("Risk Classification")

    risk_col1, risk_col2, risk_col3 = st.columns(3)

    risk_col1.metric("High Risk", "70% or above")
    risk_col2.metric("Medium Risk", "40% to below 70%")
    risk_col3.metric("Low Risk", "Below 40%")

    st.caption(
        "Risk categories follow the thresholds configured in the FastAPI backend."
    )

    st.divider()

    st.subheader("Application Features")

    st.markdown("""
    - Secure user authentication
    - Customer churn prediction
    - Personal prediction history
    - Prediction analytics
    - Individual PDF reports
    - Model explainability section
    """)
    # ---------------- MY ACCOUNT ----------------

elif page == "My Account":

    st.title("My Account")
    st.caption("View your account information.")

    st.subheader("Profile Information")

    st.text_input(
        "Full Name",
        value=st.session_state.user_name,
        disabled=True
    )

    st.text_input(
        "Email Address",
        value=st.session_state.user_email,
        disabled=True
    )

    st.divider()

    st.subheader("Account Statistics")

    total_predictions = len(user_predictions)

    high_risk = sum(
        1 for p in user_predictions
        if p.risk_level == "High"
    )

    col1, col2 = st.columns(2)

    col1.metric("Total Predictions", total_predictions)
    col2.metric("High Risk Predictions", high_risk)

    st.divider()

    st.info(
        "Your account information and prediction history are "
        "associated with your authenticated user account."
    )
