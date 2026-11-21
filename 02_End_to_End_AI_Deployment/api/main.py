from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI(
    title="ConnectTel Customer Churn API",
    description="API for predicting telecom customer churn",
    version="1.0.0"
)


class CustomerData(BaseModel):
    gender: str
    tenure: int
    MonthlyCharges: float
    TotalCharges: float
    Contract: str
    InternetService: str


@app.get("/")
def home():
    return {
        "message": "ConnectTel Customer Churn API is running"
    }


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "message": "API is working"
    }


@app.post("/predict")
def predict(customer: CustomerData):
    raise HTTPException(
        status_code=503,
        detail="Model integration is pending."
    )