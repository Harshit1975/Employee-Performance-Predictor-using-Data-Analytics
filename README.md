# HR Analytics Pro - Employee Performance Predictor

![Python](https://img.shields.io/badge/Python-3.11+-blue?style=flat-square&logo=python)
![FastAPI](https://img.shields.io/badge/FastAPI-0.100-green?style=flat-square&logo=fastapi)
![ML](https://img.shields.io/badge/ML-Logistic%20Regression-orange?style=flat-square)
![License](https://img.shields.io/badge/License-MIT-green?style=flat-square)

> **Enterprise-ready HR analytics platform for employee performance prediction, role-based access, bulk score upload, and export-ready reporting.**

## 📌 Overview

HR Analytics Pro streamlines workforce performance forecasting with a professional FastAPI backend, interactive Jinja2 dashboards, and AI-driven HR insights. The application helps HR teams and managers monitor employee performance, identify high performers, and flag workforce risk across departments.

This repository is published as:
- `Employee-Performance-Predictor-using-Data-Analytics`

---

## 🎯 What this project includes

- Secure user login and registration
- Role-Based Access Control (Admin, HR Manager, Department Manager, Viewer)
- Employee performance prediction using a trained machine learning model
- Bulk CSV upload for batch prediction processing
- Insights dashboard with KPIs, charts, and department comparisons
- PDF and Excel export for reports
- Audit trail for predictions and user activity

---

## 🏗️ System Architecture

```
HR Analytics Pro
├── app.py
│   ├── Routing and authentication
│   ├── Prediction endpoints
│   ├── Export / audit logging
│   └── Role-based page access
├── src/
│   ├── data_generator.py
│   ├── model_pipeline.py
│   └── predict.py
├── templates/
│   ├── dashboard.html
│   ├── predict.html
│   ├── insights.html
│   ├── bulk-upload.html
│   ├── admin.html
│   └── audit-logs.html
├── static/
│   ├── style.css
│   └── script.js
└── users.db
```

---

## ✨ Key Features

### 🚀 AI Predictions
- Real-time employee performance forecasting.
- Works with 25+ HR and employee signals.
- Generates confidence levels and HR recommendations.

### 📊 Analytics Dashboard
- KPI cards for total employees, high performers, risk employees, and turnover rate.
- Performance band distribution and department insights.
- Salary analysis and employee trend metrics.

### 🔐 Enterprise Access
- Admin, HR Manager, Department Manager, and Viewer roles.
- Department-level data scoping for managers.
- Secure password hashing and session-based login.
- Audit logging for compliance.

### 📁 Productivity Tools
- Bulk CSV prediction upload.
- Searchable prediction history.
- Export to PDF and Excel.
- Admin panel for user and role management.

---

## 🛠️ Tech Stack

| Layer | Technology |
|------|------------|
| Backend | FastAPI, SQLAlchemy, Uvicorn |
| Frontend | Jinja2, HTML5, CSS3, JavaScript, Chart.js |
| ML | Python, Pandas, NumPy, Scikit-Learn |
| Reporting | ReportLab, XlsxWriter |
| Database | SQLite |

---

## 🚀 Quick Start

### Prerequisites
- Python 3.11 or higher
- pip
- Modern browser

### Installation

```bash
git clone https://github.com/Harshit1975/Employee-Performance-Predictor-using-Data-Analytics.git
cd Employee-Performance-Predictor-using-Data-Analytics
pip install -r requirements.txt
```

### Train the ML model

```bash
python main.py
```

### Run the app

```bash
python app.py
```

### Open in browser

- Navigate to `http://127.0.0.1:8501`

---

## 🧭 Usage

### Register and Login
- Create an account and login to access the dashboard.

### Run Predictions
- Use the Predict Performance page for individual employee scoring.
- Upload a CSV file on Bulk Upload for batch predictions.

### Explore Analytics
- Review the Insights page for charts and KPIs.
- Search prediction history and filter employee data.
- Export PDF or Excel reports for stakeholder sharing.

---

## 📈 Model Performance

- **Accuracy**: 77%
- **Macro F1 Score**: 74%
- **High Performer Precision**: 82%
- **Medium Performer Recall**: 71%
- **Low Performer F1**: 73%

---

## 📁 Project Structure

```
Employee-Performance-Predictor-using-Data-Analytics/
│
├── app.py
├── main.py
├── requirements.txt
├── src/
│   ├── data_generator.py
│   ├── model_pipeline.py
│   └── predict.py
├── templates/
│   ├── admin.html
│   ├── audit-logs.html
│   ├── bulk-upload.html
│   ├── dashboard.html
│   ├── insights.html
│   ├── login.html
│   ├── predict.html
│   ├── profile.html
│   ├── register.html
│   └── search-predictions.html
├── static/
│   ├── script.js
│   └── style.css
├── data/
├── models/
├── outputs/
└── users.db
```

---

## 🤝 Contributing

Contributions are welcome:
- Bug fixes
- Feature enhancements
- UI improvements
- Documentation updates

---

## 📄 License

This project is licensed under the **MIT License**.

---

## 👤 Author

**Harshit V Shah**

GitHub: https://github.com/Harshit1975

---

*Last updated: April 2026*
