from fastapi import FastAPI, Form, Request, Depends, HTTPException, status, UploadFile, File
from fastapi.responses import HTMLResponse, RedirectResponse, FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from starlette.middleware.sessions import SessionMiddleware
from sqlalchemy import create_engine, Column, Integer, String, DateTime, Enum, Float, Text, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from datetime import datetime
import os
import sqlite3
import secrets
import threading
import time
import webbrowser
from passlib.context import CryptContext
from src.predict import load_model, predict_employee_band
import pandas as pd
import enum
import io
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.lib.units import inch
from reportlab.lib import colors
import json

# Database setup
DATABASE_URL = "sqlite:///./users.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Password hashing
pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")

# Role Enum
class UserRole(str, enum.Enum):
    ADMIN = "admin"
    HR_MANAGER = "hr_manager"
    DEPT_MANAGER = "dept_manager"
    VIEWER = "viewer"

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True)
    email = Column(String, unique=True, index=True)
    hashed_password = Column(String)
    role = Column(String, default=UserRole.VIEWER.value)
    department = Column(String, nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    twofa_enabled = Column(Boolean, default=False)
    twofa_secret = Column(String, nullable=True)

class AuditLog(Base):
    __tablename__ = "audit_logs"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer)
    action = Column(String)
    details = Column(Text)
    ip_address = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

class PredictionHistory(Base):
    __tablename__ = "prediction_history"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer)
    employee_name = Column(String, nullable=True)
    prediction_result = Column(String)
    confidence = Column(Float)
    payload = Column(Text)  # JSON string
    created_at = Column(DateTime, default=datetime.utcnow)

Base.metadata.create_all(bind=engine)

# If the users.db was created before the new role/department columns were added,
# apply a lightweight SQLite migration to keep the schema compatible.
def ensure_sqlite_user_schema():
    if not DATABASE_URL.startswith("sqlite:///"):
        return
    db_path = DATABASE_URL.replace("sqlite:///", "")
    if not os.path.exists(db_path):
        return
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    existing_columns = [row[1] for row in cursor.execute("PRAGMA table_info(users);").fetchall()]
    if "role" not in existing_columns:
        cursor.execute("ALTER TABLE users ADD COLUMN role VARCHAR")
    if "department" not in existing_columns:
        cursor.execute("ALTER TABLE users ADD COLUMN department VARCHAR")
    if "is_active" not in existing_columns:
        cursor.execute("ALTER TABLE users ADD COLUMN is_active BOOLEAN DEFAULT 1")
    if "twofa_enabled" not in existing_columns:
        cursor.execute("ALTER TABLE users ADD COLUMN twofa_enabled BOOLEAN DEFAULT 0")
    if "twofa_secret" not in existing_columns:
        cursor.execute("ALTER TABLE users ADD COLUMN twofa_secret VARCHAR")
    cursor.execute("UPDATE users SET role = 'viewer' WHERE role IS NULL;")
    conn.commit()
    conn.close()

ensure_sqlite_user_schema()

app = FastAPI()
app.add_middleware(SessionMiddleware, secret_key=os.environ.get("SECRET_KEY", "supersecretkey123"))
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

MODEL_PATH = "models/employee_performance_predictor.pkl"
DATA_PATH = "data/synthetic_employee_data.csv"

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def log_audit(db: Session, user_id: int, action: str, details: str, ip_address: str = None):
    """Log user actions for audit trail"""
    audit = AuditLog(user_id=user_id, action=action, details=details, ip_address=ip_address)
    db.add(audit)
    db.commit()

def normalize_role(role):
    if isinstance(role, UserRole):
        return role.value
    if role is None:
        return None
    return str(role).lower()


def check_role(required_roles: list):
    """Dependency to check user role"""
    async def verify_role(request: Request, db: Session = Depends(get_db)):
        user_id = request.session.get("user_id")
        if not user_id:
            raise HTTPException(status_code=401, detail="Not authenticated")
        user = db.query(User).filter(User.id == user_id).first()
        required_values = [normalize_role(r) for r in required_roles]
        if not user or normalize_role(user.role) not in required_values:
            raise HTTPException(status_code=403, detail="Insufficient permissions")
        return user
    return verify_role

def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password):
    return pwd_context.hash(password)

def authenticate_user(db: Session, username: str, password: str):
    user = db.query(User).filter(User.username == username).first()
    if not user:
        return False
    if not verify_password(password, user.hashed_password):
        return False
    return user

def model_exists():
    return os.path.exists(MODEL_PATH)

def load_prediction_model():
    if model_exists():
        return load_model(MODEL_PATH)
    return None

def recommend_hr_actions(prediction: str, payload: dict) -> list[str]:
    actions = []
    if prediction == "High":
        actions.append("Recommend stretch assignments and leadership mentoring.")
        if payload["training_hours_last_6m"] < 40:
            actions.append("Add targeted training to maintain skill growth.")
        else:
            actions.append("Keep tracking performance and reward recognition.")
    elif prediction == "Medium":
        actions.append("Offer focused coaching on key delivery and collaboration areas.")
        if payload["on_time_delivery_rate"] < 0.85:
            actions.append("Review sprint planning and reduce workload friction.")
        if payload["peer_feedback_score"] < 4.0:
            actions.append("Encourage peer collaboration and feedback sessions.")
    else:
        actions.append("Schedule a manager feedback session and performance improvement plan.")
        if payload["bug_count_last_6m"] > 15:
            actions.append("Deliver code quality training and pair programming support.")
        if payload["sick_days_last_6m"] > 5 or payload["unplanned_absences_last_6m"] > 3:
            actions.append("Check wellbeing support and attendance assistance.")
    return actions


def explain_prediction(payload: dict) -> list[str]:
    reasons = []
    if payload["training_hours_last_6m"] < 30:
        reasons.append("Low training hours can reduce future performance.")
    if payload["bug_count_last_6m"] > 12:
        reasons.append("High bug count indicates quality and productivity risk.")
    if payload["avg_task_delay_days"] > 5:
        reasons.append("Task delays suggest delivery pressure.")
    if payload["peer_feedback_score"] < 3.7:
        reasons.append("Peer feedback is below the optimal collaboration threshold.")
    if payload["manager_feedback_score"] < 3.8:
        reasons.append("Manager feedback indicates improvement opportunities.")
    if payload["performance_trend"] < 0:
        reasons.append("Recent performance trend is declining.")
    if payload["salary_percentile"] >= 4:
        reasons.append("Higher salary percentile creates stronger performance expectations.")
    if not reasons:
        reasons.append("The model sees a balanced profile with stable performance indicators.")
    return reasons


def confidence_score(probabilities: dict) -> float:
    if not probabilities:
        return 0.0
    return round(max(probabilities.values()) * 100, 1)


def load_dataset():
    if os.path.exists(DATA_PATH):
        return pd.read_csv(DATA_PATH)
    return None

@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    user_id = request.session.get("user_id")
    if user_id:
        return RedirectResponse(url="/dashboard", status_code=303)
    return RedirectResponse(url="/login", status_code=303)

@app.get("/register", response_class=HTMLResponse)
def register_form(request: Request):
    return templates.TemplateResponse(request, "register.html", {"request": request})

@app.post("/register")
def register(username: str = Form(...), email: str = Form(...), password: str = Form(...), db: Session = Depends(get_db)):
    db_user = db.query(User).filter(User.username == username).first()
    if db_user:
        raise HTTPException(status_code=400, detail="Username already registered")
    db_user = db.query(User).filter(User.email == email).first()
    if db_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    hashed_password = get_password_hash(password)
    new_user = User(username=username, email=email, hashed_password=hashed_password, role=UserRole.VIEWER.value)
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    log_audit(db, new_user.id, "REGISTER", f"User {username} registered", None)
    return RedirectResponse(url="/login", status_code=303)

@app.get("/login", response_class=HTMLResponse)
def login_form(request: Request):
    return templates.TemplateResponse(request, "login.html", {"request": request})

@app.post("/login")
def login(request: Request, username: str = Form(...), password: str = Form(...), db: Session = Depends(get_db)):
    user = authenticate_user(db, username, password)
    if not user:
        return templates.TemplateResponse(request, "login.html", {"request": request, "error": "Invalid credentials"})
    request.session["user_id"] = user.id
    request.session["username"] = user.username
    request.session["role"] = normalize_role(user.role)
    request.session["department"] = user.department or "Not assigned"
    log_audit(db, user.id, "LOGIN", f"User {username} logged in", request.client.host if request.client else None)
    return RedirectResponse(url="/dashboard", status_code=303)

@app.get("/logout")
def logout(request: Request):
    request.session.clear()
    return RedirectResponse(url="/", status_code=303)

@app.get("/dashboard", response_class=HTMLResponse)
def dashboard(request: Request, db: Session = Depends(get_db)):
    user_id = request.session.get("user_id")
    if not user_id:
        return RedirectResponse(url="/login", status_code=303)
    user = db.query(User).filter(User.id == user_id).first()
    dataset = load_dataset()
    if dataset is not None:
        if normalize_role(user.role) == UserRole.DEPT_MANAGER.value and user.department:
            dataset = dataset[dataset["department"] == user.department]
        total_employees = len(dataset)
        high_performers = len(dataset[dataset["performance_band_next"] == "High"])
        low_performers = len(dataset[dataset["performance_band_next"] == "Low"])
        turnover_rate = round((dataset[dataset["performance_trend"] == -1].shape[0] / total_employees) * 100, 1) if total_employees else 0.0
        avg_salary = dataset["salary"].mean() if total_employees else 0
        department_benchmarks = dataset.groupby("department").agg(
            employees=("employee_id", "count"),
            high_performers=("performance_band_next", lambda x: (x == "High").sum()),
            avg_salary=("salary", "mean")
        ).reset_index().to_dict(orient="records")
        salary_by_level = dataset.groupby("job_level").agg(
            avg_salary=("salary", "mean"),
            count=("employee_id", "count")
        ).reset_index().to_dict(orient="records")
        insights = {
            "total_employees": total_employees,
            "high_performers": high_performers,
            "low_performers": low_performers,
            "high_performer_pct": round((high_performers / total_employees) * 100, 1) if total_employees else 0.0,
            "risk_employees": low_performers,
            "turnover_rate": turnover_rate,
            "avg_salary": f"${avg_salary:,.0f}",
            "performance_distribution": dataset["performance_band_next"].value_counts().to_dict(),
            "department_benchmarks": department_benchmarks,
            "salary_by_level": salary_by_level,
        }
    else:
        insights = None
    return templates.TemplateResponse(request, "dashboard.html", {"request": request, "user": user, "insights": insights})

@app.get("/predict", response_class=HTMLResponse)
def predict_form(request: Request):
    user_id = request.session.get("user_id")
    if not user_id:
        return RedirectResponse(url="/login", status_code=303)
    return templates.TemplateResponse(request, "predict.html", {"request": request})

@app.post("/predict", response_class=HTMLResponse)
def predict(
    request: Request,
    age: int = Form(...),
    experience_years: int = Form(...),
    education_level: str = Form(...),
    gender: str = Form(...),
    department: str = Form(...),
    job_level: str = Form(...),
    manager_tenure_years: int = Form(...),
    training_hours_last_6m: int = Form(...),
    certifications_count: int = Form(...),
    projects_completed_last_6m: int = Form(...),
    avg_task_delay_days: int = Form(...),
    on_time_delivery_rate: float = Form(...),
    bug_count_last_6m: int = Form(...),
    code_review_score: float = Form(...),
    peer_feedback_score: float = Form(...),
    manager_feedback_score: float = Form(...),
    sick_days_last_6m: int = Form(...),
    unplanned_absences_last_6m: int = Form(...),
    avg_login_hours: float = Form(...),
    kudos_count: int = Form(...),
    promotions_last_2y: int = Form(...),
    salary: int = Form(...),
    salary_percentile: int = Form(...),
    performance_trend: str = Form(...),
):
    user_id = request.session.get("user_id")
    if not user_id:
        return RedirectResponse(url="/login", status_code=303)
    if not model_exists():
        return templates.TemplateResponse(request, "predict.html", {"request": request, "error": "Model not found. Run <code>python main.py</code> first."})

    payload = {
        "age": age,
        "experience_years": experience_years,
        "education_level": education_level,
        "gender": gender,
        "department": department,
        "job_level": job_level,
        "manager_tenure_years": manager_tenure_years,
        "training_hours_last_6m": training_hours_last_6m,
        "certifications_count": certifications_count,
        "projects_completed_last_6m": projects_completed_last_6m,
        "avg_task_delay_days": avg_task_delay_days,
        "on_time_delivery_rate": round(on_time_delivery_rate, 2),
        "bug_count_last_6m": bug_count_last_6m,
        "code_review_score": round(code_review_score, 1),
        "peer_feedback_score": round(peer_feedback_score, 1),
        "manager_feedback_score": round(manager_feedback_score, 1),
        "sick_days_last_6m": sick_days_last_6m,
        "unplanned_absences_last_6m": unplanned_absences_last_6m,
        "avg_login_hours": round(avg_login_hours, 1),
        "kudos_count": kudos_count,
        "promotions_last_2y": promotions_last_2y,
        "salary": salary,
        "salary_percentile": salary_percentile,
        "performance_trend": {"Declining": -1, "Stable": 0, "Improving": 1}[performance_trend],
    }

    model = load_prediction_model()
    result = predict_employee_band(model, payload)
    actions = recommend_hr_actions(result["prediction"], payload)
    probabilities = result["probability"] or {}
    explanation = explain_prediction(payload)
    confidence = confidence_score(probabilities)
    
    # Save to prediction history
    db = SessionLocal()
    try:
        prediction_record = PredictionHistory(
            user_id=user_id,
            employee_name=None,
            prediction_result=result["prediction"],
            confidence=confidence,
            payload=json.dumps(payload)
        )
        db.add(prediction_record)
        db.commit()
        log_audit(db, user_id, "PREDICTION", f"Prediction made for {department} {job_level}", None)
    finally:
        db.close()
    
    return templates.TemplateResponse(request, "predict.html", {
        "request": request,
        "result": result,
        "actions": actions,
        "probabilities": probabilities,
        "payload": payload,
        "confidence": confidence,
        "explanation": explanation
    })

@app.get("/insights", response_class=HTMLResponse)
def insights(request: Request, db: Session = Depends(get_db)):
    user_id = request.session.get("user_id")
    if not user_id:
        return RedirectResponse(url="/login", status_code=303)
    user = db.query(User).filter(User.id == user_id).first()
    dataset = load_dataset()
    if dataset is not None:
        if normalize_role(user.role) == UserRole.DEPT_MANAGER.value and user.department:
            dataset = dataset[dataset["department"] == user.department]
        salary_by_level = dataset.groupby("job_level")["salary"].mean().round(0).to_dict()
        department_performance = dataset.groupby(["department", "performance_band_next"]).size().unstack(fill_value=0).to_dict(orient="index")
        insights_data = {
            "total_employees": len(dataset),
            "avg_age": dataset["age"].mean(),
            "avg_experience": dataset["experience_years"].mean(),
            "department_counts": dataset["department"].value_counts().to_dict(),
            "performance_counts": dataset["performance_band_next"].value_counts().to_dict(),
            "department_performance": department_performance,
            "salary_by_level": salary_by_level,
        }
    else:
        insights_data = None
    return templates.TemplateResponse(request, "insights.html", {"request": request, "insights": insights_data})

@app.get("/profile", response_class=HTMLResponse)
def profile(request: Request, db: Session = Depends(get_db)):
    user_id = request.session.get("user_id")
    if not user_id:
        return RedirectResponse(url="/login", status_code=303)
    user = db.query(User).filter(User.id == user_id).first()
    return templates.TemplateResponse(request, "profile.html", {"request": request, "user": user})

@app.post("/profile")
def update_profile(request: Request, email: str = Form(...), db: Session = Depends(get_db)):
    user_id = request.session.get("user_id")
    if not user_id:
        return RedirectResponse(url="/login", status_code=303)
    user = db.query(User).filter(User.id == user_id).first()
    user.email = email
    db.commit()
    return RedirectResponse(url="/profile", status_code=303)

# ============ NEW PROFESSIONAL FEATURES ============

@app.get("/bulk-upload", response_class=HTMLResponse)
def bulk_upload_form(request: Request, db: Session = Depends(get_db)):
    """Bulk CSV upload page"""
    user_id = request.session.get("user_id")
    if not user_id:
        return RedirectResponse(url="/login", status_code=303)
    user = db.query(User).filter(User.id == user_id).first()
    if normalize_role(user.role) not in [UserRole.ADMIN.value, UserRole.HR_MANAGER.value]:
        raise HTTPException(status_code=403, detail="Insufficient permissions")
    return templates.TemplateResponse(request, "bulk-upload.html", {"request": request})

@app.post("/bulk-upload")
async def bulk_predict(request: Request, file: UploadFile = File(...), db: Session = Depends(get_db)):
    """Process CSV and run bulk predictions"""
    user_id = request.session.get("user_id")
    if not user_id:
        return RedirectResponse(url="/login", status_code=303)
    user = db.query(User).filter(User.id == user_id).first()
    if normalize_role(user.role) not in [UserRole.ADMIN.value, UserRole.HR_MANAGER.value]:
        raise HTTPException(status_code=403, detail="Insufficient permissions")
    
    try:
        contents = await file.read()
        df = pd.read_csv(io.BytesIO(contents))
        results = []
        model = load_prediction_model()
        
        for idx, row in df.iterrows():
            payload = row.to_dict()
            result = predict_employee_band(model, payload)
            results.append({
                "index": idx + 1,
                "prediction": result["prediction"],
                "confidence": confidence_score(result["probability"] or {})
            })
            prediction_record = PredictionHistory(
                user_id=user_id,
                employee_name=str(payload.get("employee_name", f"Employee {idx+1}")),
                prediction_result=result["prediction"],
                confidence=confidence_score(result["probability"] or {}),
                payload=json.dumps(payload)
            )
            db.add(prediction_record)
        
        db.commit()
        log_audit(db, user_id, "BULK_UPLOAD", f"Bulk prediction for {len(results)} employees", None)
        
        return templates.TemplateResponse(request, "bulk-upload.html", {
            "request": request,
            "results": results,
            "total_processed": len(results),
            "high_performers": sum(1 for r in results if r["prediction"] == "High"),
            "medium_performers": sum(1 for r in results if r["prediction"] == "Medium"),
            "low_performers": sum(1 for r in results if r["prediction"] == "Low")
        })
    except Exception as e:
        return templates.TemplateResponse(request, "bulk-upload.html", {
            "request": request,
            "error": str(e)
        })

@app.get("/export-predictions")
def export_predictions_pdf(request: Request, db: Session = Depends(get_db)):
    """Export predictions to PDF"""
    user_id = request.session.get("user_id")
    if not user_id:
        return RedirectResponse(url="/login", status_code=303)
    user = db.query(User).filter(User.id == user_id).first()
    if normalize_role(user.role) not in [UserRole.ADMIN.value, UserRole.HR_MANAGER.value]:
        raise HTTPException(status_code=403, detail="Insufficient permissions")
    
    predictions = db.query(PredictionHistory).order_by(PredictionHistory.created_at.desc()).limit(50).all() if normalize_role(user.role) in [UserRole.ADMIN.value, UserRole.HR_MANAGER.value] else db.query(PredictionHistory).filter(PredictionHistory.user_id == user_id).order_by(PredictionHistory.created_at.desc()).limit(50).all()
    
    pdf_buffer = io.BytesIO()
    doc = SimpleDocTemplate(pdf_buffer, pagesize=letter)
    elements = []
    styles = getSampleStyleSheet()
    
    title = Paragraph("<b>Employee Performance Predictions Report</b>", styles['Heading1'])
    elements.append(title)
    elements.append(Spacer(1, 0.3 * inch))
    
    high_count = sum(1 for p in predictions if p.prediction_result == "High")
    medium_count = sum(1 for p in predictions if p.prediction_result == "Medium")
    low_count = sum(1 for p in predictions if p.prediction_result == "Low")
    
    summary = Paragraph(f"<b>Summary:</b> Total Predictions: {len(predictions)} | High: {high_count} | Medium: {medium_count} | Low: {low_count}", styles['Normal'])
    elements.append(summary)
    elements.append(Spacer(1, 0.3 * inch))
    
    data = [["Employee", "Prediction", "Confidence", "Date"]]
    for pred in predictions:
        data.append([
            pred.employee_name or "Unknown",
            pred.prediction_result,
            f"{pred.confidence:.1f}%",
            pred.created_at.strftime("%Y-%m-%d %H:%M")
        ])
    
    table = Table(data)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 12),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black)
    ]))
    elements.append(table)
    
    doc.build(elements)
    pdf_buffer.seek(0)
    log_audit(db, user_id, "EXPORT_PDF", "Exported predictions to PDF", None)
    
    return StreamingResponse(pdf_buffer, media_type="application/pdf", headers={"Content-Disposition": "attachment; filename=predictions_report.pdf"})

@app.get("/export-predictions/excel")
def export_predictions_excel(request: Request, db: Session = Depends(get_db)):
    """Export predictions to Excel"""
    user_id = request.session.get("user_id")
    if not user_id:
        return RedirectResponse(url="/login", status_code=303)
    user = db.query(User).filter(User.id == user_id).first()
    if normalize_role(user.role) not in [UserRole.ADMIN.value, UserRole.HR_MANAGER.value]:
        raise HTTPException(status_code=403, detail="Insufficient permissions")

    predictions = db.query(PredictionHistory).order_by(PredictionHistory.created_at.desc()).limit(100).all() if normalize_role(user.role) in [UserRole.ADMIN.value, UserRole.HR_MANAGER.value] else db.query(PredictionHistory).filter(PredictionHistory.user_id == user_id).order_by(PredictionHistory.created_at.desc()).limit(100).all()
    records = [
        {
            "Employee": p.employee_name or "Unknown",
            "Prediction": p.prediction_result,
            "Confidence": f"{p.confidence:.1f}%",
            "Date": p.created_at.strftime("%Y-%m-%d %H:%M"),
            "Payload": p.payload,
        }
        for p in predictions
    ]
    df = pd.DataFrame(records)
    excel_buffer = io.BytesIO()
    with pd.ExcelWriter(excel_buffer, engine="xlsxwriter") as writer:
        df.to_excel(writer, index=False, sheet_name="Predictions")
    excel_buffer.seek(0)
    log_audit(db, user_id, "EXPORT_EXCEL", "Exported predictions to Excel", None)
    return StreamingResponse(excel_buffer, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", headers={"Content-Disposition": "attachment; filename=predictions_report.xlsx"})

@app.get("/search-predictions", response_class=HTMLResponse)
def search_predictions(request: Request, query: str = "", db: Session = Depends(get_db)):
    """Search and filter predictions"""
    user_id = request.session.get("user_id")
    if not user_id:
        return RedirectResponse(url="/login", status_code=303)
    user = db.query(User).filter(User.id == user_id).first()
    
    query_base = db.query(PredictionHistory).order_by(PredictionHistory.created_at.desc())
    if normalize_role(user.role) in [UserRole.ADMIN.value, UserRole.HR_MANAGER.value]:
        predictions = query_base.all()
    else:
        predictions = query_base.filter(PredictionHistory.user_id == user_id).all()

    if query:
        predictions = [p for p in predictions if query.lower() in (p.employee_name or "").lower()]
    
    return templates.TemplateResponse(request, "search-predictions.html", {
        "request": request,
        "predictions": predictions,
        "query": query
    })

@app.get("/audit-logs", response_class=HTMLResponse)
def audit_logs(request: Request, db: Session = Depends(get_db)):
    """View audit logs (Admin only)"""
    user_id = request.session.get("user_id")
    if not user_id:
        return RedirectResponse(url="/login", status_code=303)
    user = db.query(User).filter(User.id == user_id).first()
    if normalize_role(user.role) != UserRole.ADMIN.value:
        raise HTTPException(status_code=403, detail="Admin only")
    
    logs = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(100).all()
    return templates.TemplateResponse(request, "audit-logs.html", {
        "request": request,
        "logs": logs
    })

@app.get("/admin", response_class=HTMLResponse)
def admin_panel(request: Request, db: Session = Depends(get_db)):
    """Admin panel for user management"""
    user_id = request.session.get("user_id")
    if not user_id:
        return RedirectResponse(url="/login", status_code=303)
    user = db.query(User).filter(User.id == user_id).first()
    if normalize_role(user.role) != UserRole.ADMIN.value:
        raise HTTPException(status_code=403, detail="Admin only")
    
    all_users = db.query(User).all()
    total_predictions = db.query(PredictionHistory).count()
    total_audits = db.query(AuditLog).count()
    
    return templates.TemplateResponse(request, "admin.html", {
        "request": request,
        "all_users": all_users,
        "total_predictions": total_predictions,
        "total_audits": total_audits,
        "roles": [r.value for r in UserRole]
    })

@app.post("/admin/update-user-role")
def update_user_role(request: Request, user_id: int = Form(...), new_role: str = Form(...), department: str = Form(None), db: Session = Depends(get_db)):
    """Update user role and department (Admin only)"""
    admin_id = request.session.get("user_id")
    if not admin_id:
        return RedirectResponse(url="/login", status_code=303)
    admin = db.query(User).filter(User.id == admin_id).first()
    if normalize_role(admin.role) != UserRole.ADMIN.value:
        raise HTTPException(status_code=403, detail="Admin only")
    
    target_user = db.query(User).filter(User.id == user_id).first()
    if target_user:
        target_user.role = normalize_role(new_role)
        target_user.department = department if department else target_user.department
        db.commit()
        log_audit(db, admin_id, "UPDATE_USER", f"Updated {target_user.username} role to {new_role} and department to {department}", None)
    
    return RedirectResponse(url="/admin", status_code=303)

def open_browser(url: str, delay: float = 1.0):
    time.sleep(delay)
    try:
        webbrowser.open(url)
    except Exception:
        pass

if __name__ == "__main__":
    import uvicorn
    url = "http://127.0.0.1:8501"
    threading.Thread(target=open_browser, args=(url,), daemon=True).start()
    uvicorn.run(app, host="127.0.0.1", port=8501)
