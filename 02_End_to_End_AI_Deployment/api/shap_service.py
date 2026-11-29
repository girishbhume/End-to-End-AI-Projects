
import os
import joblib
import numpy as np
import pandas as pd
import shap

from functools import lru_cache

# ---------------- PROJECT PATHS ----------------

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.abspath(
    os.path.join(BASE_DIR, "..", "..")
)

MODEL_DIR = os.path.join(
    PROJECT_ROOT,
    "01_Predictive_Customer_Churn",
    "models"
)

DATA_PATH = os.path.join(
    PROJECT_ROOT,
    "01_Predictive_Customer_Churn",
    "data",
    "Telco-Customer-Churn.csv"
)

MODEL_PATH = os.path.join(MODEL_DIR, "best_churn_model.joblib")
FEATURE_PATH = os.path.join(MODEL_DIR, "feature_columns.joblib")


# ---------------- DATA PREPROCESSING ----------------

def prepare_features(customer_data):
    """Apply the same feature engineering as the prediction API."""

    customer = dict(customer_data)

    service_columns = [
        "PhoneService",
        "MultipleLines",
        "OnlineSecurity",
        "OnlineBackup",
        "DeviceProtection",
        "TechSupport",
        "StreamingTV",
        "StreamingMovies"
    ]

    customer["ServiceCount"] = sum(
        customer[col] == "Yes"
        for col in service_columns
    )

    tenure = customer["tenure"]

    customer["TotalChargesPerTenure"] = (
        customer["TotalCharges"] / tenure
        if tenure > 0 else 0
    )

    input_df = pd.DataFrame([customer])

    input_df = pd.get_dummies(
        input_df,
        dtype=int
    )

    return input_df


# ---------------- SHAP INITIALIZATION ----------------

@lru_cache(maxsize=1)
def load_shap_resources():

    model = joblib.load(MODEL_PATH)
    feature_columns = joblib.load(FEATURE_PATH)

    df = pd.read_csv(DATA_PATH)

    df["TotalCharges"] = pd.to_numeric(
        df["TotalCharges"].astype(str).str.strip(),
        errors="coerce"
    ).fillna(0)

    df["ServiceCount"] = df[
        [
            "PhoneService",
            "MultipleLines",
            "OnlineSecurity",
            "OnlineBackup",
            "DeviceProtection",
            "TechSupport",
            "StreamingTV",
            "StreamingMovies"
        ]
    ].eq("Yes").sum(axis=1)

    df["TotalChargesPerTenure"] = np.where(
        df["tenure"] > 0,
        df["TotalCharges"] / df["tenure"],
        0
    )

    X = df.drop(columns=["customerID", "Churn"])

    X = pd.get_dummies(
        X,
        drop_first=True,
        dtype=int
    )

    X = X.reindex(
        columns=feature_columns,
        fill_value=0
    )

    background = X.sample(
        n=min(200, len(X)),
        random_state=42
    )

    scaler = model.named_steps["scaler"]
    classifier = model.named_steps["model"]

    background_scaled = scaler.transform(background)

    explainer = shap.LinearExplainer(
        classifier,
        background_scaled
    )

    return (
        model,
        feature_columns,
        explainer,
        background_scaled
    )


# ---------------- INDIVIDUAL EXPLANATION ----------------

def explain_customer(customer_data):

    model, feature_columns, explainer, _ = (
        load_shap_resources()
    )

    customer_df = prepare_features(customer_data)

    customer_df = customer_df.reindex(
        columns=feature_columns,
        fill_value=0
    )

    scaler = model.named_steps["scaler"]

    customer_scaled = scaler.transform(customer_df)

    shap_values = explainer(customer_scaled)

    values = shap_values.values[0]

    explanation = pd.DataFrame({
        "feature": feature_columns,
        "shap_value": values,
        "impact": np.where(
            values > 0,
            "Increases churn tendency",
            "Decreases churn tendency"
        )
    })

    explanation["abs_impact"] = (
        explanation["shap_value"].abs()
    )

    explanation = explanation.sort_values(
        "abs_impact",
        ascending=False
    )

    return {
        "base_value": float(explainer.expected_value),
        "shap_values": explanation.to_dict(
            orient="records"
        ),
        "output_scale": "log-odds"
    }


# ---------------- GLOBAL FEATURE IMPORTANCE ----------------

def get_global_feature_importance():

    model, feature_columns, explainer, background = (
        load_shap_resources()
    )

    shap_values = explainer(background)

    importance = np.abs(
        shap_values.values
    ).mean(axis=0)

    result = pd.DataFrame({
        "feature": feature_columns,
        "mean_abs_shap": importance
    })

    return result.sort_values(
        "mean_abs_shap",
        ascending=False
    ).reset_index(drop=True)
