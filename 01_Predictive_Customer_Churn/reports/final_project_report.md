# Predictive Customer Churn Model for ConnectTel

## 1. Introduction

Customer churn refers to customers discontinuing the services of a company. Predicting customer churn helps telecommunications companies identify customers who may leave and take appropriate retention measures.

This project develops a machine learning-based customer churn prediction system for ConnectTel.

## 2. Project Objectives

- Analyze customer data and identify churn patterns.
- Perform data cleaning and preprocessing.
- Apply feature engineering techniques.
- Train multiple machine learning classification models.
- Evaluate and compare model performance.
- Use SHAP to understand important prediction features.

## 3. Dataset Description

The project uses the IBM Telco Customer Churn dataset.

- Total records: 7,043
- Original columns: 21
- Target variable: Churn
- Target values: Yes and No

The dataset includes customer demographics, subscribed services, contract information and billing details.

## 4. Data Preprocessing

The following preprocessing operations were performed:

1. Loaded the dataset using Pandas.
2. Converted `TotalCharges` into numeric format.
3. Replaced invalid or missing TotalCharges values with zero.
4. Removed `customerID` from model features.
5. Converted Churn into binary values (Yes = 1, No = 0).
6. Applied one-hot encoding to categorical variables.
7. Split the data into training and testing sets using stratified sampling.

## 5. Feature Engineering

Two additional features were created:

**ServiceCount:** Counts the number of subscribed services for each customer.

**TotalChargesPerTenure:** Calculates average total charges per month of customer tenure. Zero is used when tenure is zero.

After feature engineering, the dataset contained 23 columns.

Training dataset: 5,634 records and 32 features.

Testing dataset: 1,409 records and 32 features.

## 6. Machine Learning Models

Three classification algorithms were implemented:

- Logistic Regression
- Random Forest Classifier
- XGBoost Classifier

### Initial Test Set Results

| Model | Accuracy | Precision | Recall | F1 Score | ROC-AUC |
|---|---:|---:|---:|---:|---:|
| Logistic Regression | 0.7388 | 0.5052 | 0.7861 | 0.6151 | 0.8414 |
| Random Forest | 0.7764 | 0.5681 | 0.6578 | 0.6097 | 0.8378 |
| XGBoost | 0.8020 | 0.6568 | 0.5321 | 0.5879 | 0.8437 |

XGBoost achieved the highest accuracy, while Logistic Regression achieved the highest recall and F1 score.

## 7. Cross-Validation

Stratified 5-Fold Cross-Validation was performed on the training dataset to evaluate model consistency.

### Cross-Validation Results

| Model | Accuracy | Precision | Recall | F1 Score | ROC-AUC |
|---|---:|---:|---:|---:|---:|
| Logistic Regression | 0.7497 | 0.5185 | 0.8007 | 0.6293 | 0.8456 |
| Random Forest | 0.7918 | 0.5997 | 0.6502 | 0.6236 | 0.8404 |
| XGBoost | 0.7996 | 0.6563 | 0.5144 | 0.5765 | 0.8456 |

Logistic Regression achieved the highest cross-validation recall and F1 score.

Therefore, Logistic Regression was selected as the provisional preferred model, particularly when identifying potential churn customers is important.

## 8. SHAP Explainability

SHAP (SHapley Additive exPlanations) was used to interpret the Logistic Regression model.

A SHAP summary plot was generated using 500 training records.

### Top 10 Important Features

| Feature | Mean Absolute SHAP |
|---|---:|
| tenure | 1.034836 |
| MonthlyCharges | 0.899866 |
| InternetService_Fiber optic | 0.813937 |
| Contract_Two year | 0.473836 |
| TotalCharges | 0.391646 |
| Contract_One year | 0.273348 |
| StreamingMovies_Yes | 0.257846 |
| StreamingTV_Yes | 0.231326 |
| MultipleLines_Yes | 0.179069 |
| PaymentMethod_Electronic check | 0.173563 |

The analysis shows that tenure, MonthlyCharges and InternetService_Fiber optic are among the most influential features in the model.

Mean absolute SHAP values indicate the magnitude of feature influence, not its direction.

## 9. Conclusion

This project demonstrates the application of machine learning techniques to customer churn prediction.

Three classification models were trained and evaluated. Logistic Regression achieved the highest recall and F1 score in both the initial test evaluation and cross-validation.

SHAP analysis provided additional insight into the features influencing model predictions.

The selected model is a provisional choice and should be validated further before real-world business use.

## 10. Future Improvements

- Perform hyperparameter tuning.
- Evaluate prediction probability calibration.
- Optimize the classification threshold based on business requirements.
- Validate the model on additional unseen data.
- Complete consistency testing between notebook and API preprocessing.
- Document dataset licensing and attribution.

## 11. Project Deliverables

- Exploratory Data Analysis notebook.
- Feature engineering and preprocessing workflow.
- Trained Logistic Regression, Random Forest and XGBoost models.
- Model evaluation results.
- Cross-validation results CSV.
- SHAP summary visualization.
- SHAP feature importance CSV.

**Report Status:** Initial project analysis report completed. Final validation and GitHub submission pending..
## Supporting Files

### Cross-Validation Results
[View Cross-Validation Results](cross_validation_results.csv)

### SHAP Feature Importance
[View SHAP Feature Importance](shap_feature_importance.csv)

### SHAP Summary Plot
![SHAP Summary Plot](../visuals/shap_summary_plot.png)