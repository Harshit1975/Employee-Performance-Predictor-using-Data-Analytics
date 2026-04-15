import joblib
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (classification_report, confusion_matrix,
                             f1_score, accuracy_score)
from sklearn.model_selection import GridSearchCV, StratifiedKFold, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, RobustScaler


def build_preprocessor(df: pd.DataFrame):
    feature_columns = [
        c
        for c in df.columns
        if c not in ["performance_band_next", "employee_id", "performance_score", "previous_performance_band"]
    ]
    numeric_columns = df[feature_columns].select_dtypes(include="number").columns.tolist()
    categorical_columns = df[feature_columns].select_dtypes(include="object").columns.tolist()

    numeric_pipeline = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", RobustScaler()),
    ])

    categorical_pipeline = Pipeline([
        ("imputer", SimpleImputer(strategy="most_frequent")),
        ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
    ])

    preprocessor = ColumnTransformer([
        ("numeric", numeric_pipeline, numeric_columns),
        ("categorical", categorical_pipeline, categorical_columns),
    ])
    return preprocessor, numeric_columns, categorical_columns


def build_pipeline(preprocessor, classifier_name="random_forest"):
    if classifier_name == "logistic":
        classifier = LogisticRegression(max_iter=300, class_weight="balanced", random_state=42)
    else:
        classifier = RandomForestClassifier(
            n_estimators=150,
            max_depth=10,
            min_samples_leaf=4,
            class_weight="balanced",
            random_state=42,
            n_jobs=1,  # Use single core by default
        )
    pipeline = Pipeline([
        ("preprocessor", preprocessor),
        ("classifier", classifier),
    ])
    return pipeline


def train_models(df: pd.DataFrame):
    X = df.drop(columns=["performance_band_next", "employee_id"])
    y = df["performance_band_next"]

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.20,
        stratify=y,
        random_state=42,
    )

    preprocessor, _, _ = build_preprocessor(df)

    logistic_pipe = build_pipeline(preprocessor, classifier_name="logistic")
    print("Training baseline Logistic Regression...")
    logistic_pipe.fit(X_train, y_train)

    random_forest_pipe = build_pipeline(preprocessor, classifier_name="random_forest")
    param_grid = {
        "classifier__n_estimators": [100, 150],
        "classifier__max_depth": [8, 12],
        "classifier__min_samples_leaf": [4, 6],
    }
    print("Running grid search for Random Forest... This may take a few minutes.")
    cv = StratifiedKFold(n_splits=3, shuffle=True, random_state=42)
    grid_search = GridSearchCV(
        random_forest_pipe,
        param_grid,
        scoring="f1_macro",
        cv=cv,
        n_jobs=2,  # Use only 2 CPU cores instead of all
        verbose=1,
    )
    grid_search.fit(X_train, y_train)
    best_rf_pipe = grid_search.best_estimator_

    logistic_metrics = evaluate_model(logistic_pipe, X_test, y_test)
    rf_metrics = evaluate_model(best_rf_pipe, X_test, y_test)

    print("\nBaseline Logistic Regression Metrics:\n", logistic_metrics["classification_report"])
    print("\nTuned Random Forest Metrics:\n", rf_metrics["classification_report"])
    print("Best Random Forest params:", grid_search.best_params_)

    chosen_model = best_rf_pipe if rf_metrics["macro_f1"] >= logistic_metrics["macro_f1"] else logistic_pipe
    chosen_name = "Random Forest" if chosen_model is best_rf_pipe else "Logistic Regression"
    print(f"\nSelected model: {chosen_name}")

    return {
        "model": chosen_model,
        "best_params": grid_search.best_params_,
        "train_test_split": (X_train, X_test, y_train, y_test),
        "logistic_metrics": logistic_metrics,
        "rf_metrics": rf_metrics,
    }


def evaluate_model(pipeline, X_test, y_test):
    y_pred = pipeline.predict(X_test)
    report = classification_report(y_test, y_pred, digits=3)
    matrix = confusion_matrix(y_test, y_pred, labels=["Low", "Medium", "High"])
    return {
        "accuracy": accuracy_score(y_test, y_pred),
        "macro_f1": f1_score(y_test, y_pred, average="macro"),
        "classification_report": report,
        "confusion_matrix": matrix,
        "y_pred": y_pred,
    }


def save_pipeline(pipeline, path: str):
    joblib.dump(pipeline, path)


def load_pipeline(path: str):
    return joblib.load(path)


def get_feature_names(pipeline, numeric_columns, categorical_columns):
    preprocessor = pipeline.named_steps["preprocessor"]
    ohe = preprocessor.named_transformers_["categorical"].named_steps["onehot"]
    categorical_names = ohe.get_feature_names_out(categorical_columns).tolist()
    return numeric_columns + categorical_names


def get_top_feature_importance(pipeline, X, numeric_columns, categorical_columns, top_n=15):
    classifier = pipeline.named_steps["classifier"]
    if not hasattr(classifier, "feature_importances_"):
        return None
    feature_names = get_feature_names(pipeline, numeric_columns, categorical_columns)
    importances = pd.Series(classifier.feature_importances_, index=feature_names)
    return importances.sort_values(ascending=False).head(top_n)
