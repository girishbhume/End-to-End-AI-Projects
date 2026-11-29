
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /workspace

# Install dependencies
COPY 02_End_to_End_AI_Deployment/requirements.txt ./requirements.txt

RUN pip install --no-cache-dir -r requirements.txt

# Copy Project 2 application
COPY 02_End_to_End_AI_Deployment/api ./02_End_to_End_AI_Deployment/api
COPY 02_End_to_End_AI_Deployment/app ./02_End_to_End_AI_Deployment/app

# Copy Project 1 model and dataset
COPY 01_Predictive_Customer_Churn/models ./01_Predictive_Customer_Churn/models
COPY 01_Predictive_Customer_Churn/data ./01_Predictive_Customer_Churn/data

EXPOSE 8000 8501

CMD ["sh", "-c", "cd /workspace/02_End_to_End_AI_Deployment && exec uvicorn api.main:app --host 0.0.0.0 --port ${PORT:-10000}"]
