import os
import subprocess
import sys
import time

import matplotlib.pyplot as plt
import seaborn as sns

from src.data_generator import generate_synthetic_employee_data, save_synthetic_data
from src.model_pipeline import (
    evaluate_model,
    get_feature_names,
    get_top_feature_importance,
    save_pipeline,
    train_models,
)


def create_directories():
    for folder in ["data", "models", "outputs", "images", "notebooks"]:
        os.makedirs(folder, exist_ok=True)


def start_web_server(port=8000):
    """Start the web server to serve the static website"""
    try:
        print(f"\n🚀 Starting web server on port {port}...")
        print(f"🌐 Access your HR Analytics website at: http://localhost:{port}")
        print("📱 Open this URL in your web browser to use the application")
        print("💡 Press Ctrl+C to stop the server when done\n")

        # Start the HTTP server bound to localhost to avoid IPv6 address issues
        cmd = [sys.executable, "-m", "http.server", str(port), "--bind", "127.0.0.1"]
        subprocess.run(cmd, cwd=os.getcwd())

    except KeyboardInterrupt:
        print("\n🛑 Server stopped by user")
    except Exception as e:
        print(f"❌ Error starting web server: {e}")
        print("💡 Try running: python -m http.server 8000")


def save_visualizations(df, metrics, feature_series):
    plt.figure(figsize=(8, 5))
    sns.countplot(data=df, x="performance_band_next", order=["Low", "Medium", "High"], palette="viridis")
    plt.title("Target Distribution: Performance Band")
    plt.xlabel("Performance Band")
    plt.ylabel("Count")
    plt.tight_layout()
    plt.savefig("outputs/performance_balance.png")
    plt.close()

    if feature_series is not None:
        plt.figure(figsize=(10, 6))
        sns.barplot(x=feature_series.values, y=feature_series.index, palette="mako")
        plt.title("Top Feature Importance")
        plt.xlabel("Importance")
        plt.ylabel("Feature")
        plt.tight_layout()
        plt.savefig("outputs/feature_importance.png")
        plt.close()

    with open("outputs/model_summary.txt", "w", encoding="utf-8") as summary_file:
        summary_file.write("=== Employee Performance Predictor Summary ===\n\n")
        summary_file.write("Overall dataset rows: {}\n".format(len(df)))
        summary_file.write("\n=== Model evaluation ===\n")
        summary_file.write(metrics["model_report"]) 


def main():
    create_directories()

    print("Generating synthetic employee dataset...")
    df = generate_synthetic_employee_data(num_records=2200, random_state=42)
    save_synthetic_data(df, "data/synthetic_employee_data.csv")
    print("Saved synthetic dataset to data/synthetic_employee_data.csv")

    pipeline_package = train_models(df)
    best_model = pipeline_package["model"]
    X_train, X_test, y_train, y_test = pipeline_package["train_test_split"]

    performance = evaluate_model(best_model, X_test, y_test)
    metrics = {
        "accuracy": performance["accuracy"],
        "macro_f1": performance["macro_f1"],
        "model_report": performance["classification_report"],
    }

    numeric_cols = X_train.select_dtypes(include="number").columns.tolist()
    categorical_cols = X_train.select_dtypes(include="object").columns.tolist()
    feature_series = get_top_feature_importance(best_model, X_test, numeric_cols, categorical_cols)

    save_pipeline(best_model, "models/employee_performance_predictor.pkl")
    print("Saved trained model to models/employee_performance_predictor.pkl")

    save_visualizations(df, metrics, feature_series)
    print("Saved output visualizations to outputs/")

    print("\n=== Run complete ===")
    print("Model accuracy:", round(metrics["accuracy"], 3))
    print("Model macro F1:", round(metrics["macro_f1"], 3))
    print("Review outputs/model_summary.txt and outputs/*.png for results.")

    # Start the web server
    start_web_server()


if __name__ == "__main__":
    main()
