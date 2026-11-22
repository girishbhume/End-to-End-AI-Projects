
import os
import joblib
import pandas as pd
from typing import Literal
from pydantic import BaseModel, Field
from fastapi import FastAPI
from pydantic import BaseModel

# Project paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.abspath(
    os.path.join(BASE_DIR, "..", "..")
)

MODEL_PATH = os.path.join(
    PROJECT_ROOT,
    "01_Predictive_Customer_Churn",
    "models",
    "best_churn_model.joblib"
)

FEATURE_PATH = os.path.join(
    PROJECT_ROOT,
    "01_Predictive_Customer_Churn",
    "models",
    "feature_columns.joblib"
)

# Load saved ML model
model = joblib.load(MODEL_PATH)
feature_columns = joblib.load(FEATURE_PATH)

app = FastAPI(
    title="ConnectTel Customer Churn API",
    description="API for predicting telecom customer churn",
    version="1.0.0"
)



class CustomerData(BaseModel):
    gender: Literal["Female", "Male"]
    SeniorCitizen: Literal[0, 1]
    Partner: Literal["Yes", "No"]
    Dependents: Literal["Yes", "No"]
    tenure: int = Field(ge=0, le=72)
    PhoneService: Literal["Yes", "No"]
    MultipleLines: Literal["Yes", "No", "No phone service"]
    InternetService: Literal["DSL", "Fiber optic", "No"]
    OnlineSecurity: Literal["Yes", "No", "No internet service"]
    OnlineBackup: Literal["Yes", "No", "No internet service"]
    DeviceProtection: Literal["Yes", "No", "No internet service"]
    TechSupport: Literal["Yes", "No", "No internet service"]
    StreamingTV: Literal["Yes", "No", "No internet service"]
    StreamingMovies: Literal["Yes", "No", "No internet service"]
    Contract: Literal["Month-to-month", "One year", "Two year"]
    PaperlessBilling: Literal["Yes", "No"]
    PaymentMethod: Literal[
        "Electronic check",
        "Mailed check",
        "Bank transfer (automatic)",
        "Credit card (automatic)"
    ]
    MonthlyCharges: float = Field(ge=0)
    TotalCharges: float = Field(ge=0)



@app.get("/")
def home():
    return {
        "message": "ConnectTel Customer Churn API is running"
    }


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "message": "API and model are loaded"
    }


@app.post("/predict")
def predict(customer: CustomerData):

    customer_dict = customer.model_dump()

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

    customer_dict["ServiceCount"] = sum(
        customer_dict[col] == "Yes"
        for col in service_columns
    )

    customer_dict["TotalChargesPerTenure"] = (
        customer_dict["TotalCharges"] / customer_dict["tenure"]
        if customer_dict["tenure"] > 0
        else 0
    )

    input_df = pd.DataFrame([customer_dict])

    input_df = pd.get_dummies(
    input_df,
    dtype=int
)

    input_df = input_df.reindex(
        columns=feature_columns,
        fill_value=0
    )

    prediction = int(model.predict(input_df)[0])
    probability = float(model.predict_proba(input_df)[0][1])

    risk = (
        "High" if probability >= 0.70
        else "Medium" if probability >= 0.40
        else "Low"
    )

    return {
        "churn_prediction": prediction,
        "churn_result": "Yes" if prediction == 1 else "No",
        "churn_probability": round(probability, 4),
        "risk_level": risk
    }
