import numpy as np
import pandas as pd


def generate_synthetic_employee_data(num_records=2000, random_state=42):
    rng = np.random.default_rng(random_state)

    departments = [
        "Sales",
        "Marketing",
        "Operations",
        "HR",
        "Finance",
        "Engineering",
        "IT Support",
        "Analytics",
    ]

    education_levels = ["High School", "Bachelor", "Master", "MBA", "PhD"]
    genders = ["Male", "Female", "Non-binary"]
    job_levels = ["Junior", "Mid", "Senior", "Lead", "Manager"]

    df = pd.DataFrame({
        "employee_id": np.arange(1001, 1001 + num_records),
        "age": rng.integers(22, 57, size=num_records),
        "experience_years": rng.integers(0, 35, size=num_records),
        "education_level": rng.choice(education_levels, size=num_records, p=[0.18, 0.42, 0.28, 0.10, 0.02]),
        "gender": rng.choice(genders, size=num_records, p=[0.48, 0.47, 0.05]),
        "department": rng.choice(departments, size=num_records),
        "job_level": rng.choice(job_levels, size=num_records, p=[0.20, 0.34, 0.26, 0.14, 0.06]),
        "manager_tenure_years": rng.integers(0, 20, size=num_records),
        "training_hours_last_6m": rng.integers(0, 120, size=num_records),
        "certifications_count": rng.integers(0, 6, size=num_records),
        "projects_completed_last_6m": rng.integers(1, 16, size=num_records),
        "avg_task_delay_days": rng.integers(-6, 50, size=num_records),
        "on_time_delivery_rate": np.round(rng.uniform(0.28, 0.99, size=num_records), 2),
        "bug_count_last_6m": rng.integers(0, 60, size=num_records),
        "code_review_score": np.round(rng.uniform(1.8, 5.0, size=num_records), 2),
        "peer_feedback_score": np.round(rng.uniform(2.0, 5.0, size=num_records), 2),
        "manager_feedback_score": np.round(rng.uniform(2.0, 5.0, size=num_records), 2),
        "sick_days_last_6m": rng.integers(0, 15, size=num_records),
        "unplanned_absences_last_6m": rng.integers(0, 8, size=num_records),
        "avg_login_hours": np.round(rng.uniform(6.8, 10.5, size=num_records), 1),
        "kudos_count": rng.integers(0, 12, size=num_records),
        "promotions_last_2y": rng.integers(0, 3, size=num_records),
    })

    df["salary"] = (
        32000
        + df["experience_years"] * 1400
        + df["job_level"].map({
            "Junior": 0,
            "Mid": 6000,
            "Senior": 14000,
            "Lead": 22000,
            "Manager": 34000,
        })
        + rng.integers(-5000, 7000, size=num_records)
    )
    df["salary"] = df["salary"].clip(lower=24000)

    df["salary_percentile"] = pd.qcut(df["salary"], q=5, labels=[1, 2, 3, 4, 5]).astype(int)

    df["previous_performance_band"] = rng.choice(
        ["Low", "Medium", "High"],
        size=num_records,
        p=[0.22, 0.55, 0.23],
    )

    df["performance_trend"] = (
        df["previous_performance_band"].map({"Low": -1, "Medium": 0, "High": 1})
        + rng.integers(-1, 2, size=num_records)
    )
    df["performance_trend"] = df["performance_trend"].clip(-1, 1)

    df = apply_target_logic(df, rng)
    return df


def apply_target_logic(df: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    score = np.zeros(len(df), dtype=float)

    score += df["on_time_delivery_rate"] * 22
    score += (5 - df["avg_task_delay_days"].clip(0, 40) / 8) * 5
    score += (5 - df["bug_count_last_6m"].clip(0, 30) / 6) * 3
    score += df["code_review_score"] * 8
    score += df["peer_feedback_score"] * 4
    score += df["manager_feedback_score"] * 6
    score += (df["training_hours_last_6m"].clip(0, 100) / 100) * 5
    score += df["kudos_count"].clip(0, 12) * 1.2
    score += df["promotions_last_2y"].clip(0, 2) * 2.2
    score += df["experience_years"].clip(0, 20) * 0.45
    score += df["salary_percentile"] * 1.5
    score += df["performance_trend"] * 4.5

    score -= df["sick_days_last_6m"].clip(0, 12) * 0.7
    score -= df["unplanned_absences_last_6m"].clip(0, 8) * 1.5
    score -= (df["avg_login_hours"] < 7.5) * 2.5
    score -= (df["avg_login_hours"] > 9.8) * 1.8

    noise = rng.normal(loc=0.0, scale=6.5, size=len(df))
    score += noise

    df["performance_score"] = score.clip(0, 100).round(1)

    low_threshold = np.quantile(df["performance_score"], 0.20)
    high_threshold = np.quantile(df["performance_score"], 0.75)

    conditions = [
        df["performance_score"] >= high_threshold,
        df["performance_score"] >= low_threshold,
    ]
    choices = ["High", "Medium"]
    df["performance_band_next"] = np.select(conditions, choices, default="Low")
    df["performance_band_next"] = pd.Categorical(
        df["performance_band_next"], categories=["Low", "Medium", "High"], ordered=True
    )
    return df


def save_synthetic_data(df: pd.DataFrame, path: str):
    df.to_csv(path, index=False)
