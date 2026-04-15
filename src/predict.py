import pandas as pd
from src.model_pipeline import load_pipeline


def build_employee_record(payload: dict) -> pd.DataFrame:
    record = pd.DataFrame([payload])
    return record


def load_model(path: str):
    return load_pipeline(path)


def predict_employee_band(model, payload: dict) -> dict:
    employee_df = build_employee_record(payload)
    prediction = model.predict(employee_df)[0]
    probability = None
    if hasattr(model.named_steps["classifier"], "predict_proba"):
        probability = model.predict_proba(employee_df)[0].round(3).tolist()
        classes = model.named_steps["classifier"].classes_.tolist()
        probability = dict(zip(classes, probability))
    return {
        "prediction": prediction,
        "probability": probability,
        "input": payload,
    }
