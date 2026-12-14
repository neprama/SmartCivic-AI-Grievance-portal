"""
FastAPI Backend Service for SmartCivic AI.
Exposes REST endpoints for authentication (Single Admin + Citizen accounts),
KPIs, persistent complaints, real uploaded photo inspection,
grievance status verification (OPEN <-> FIXED), and model benchmarks.
"""

import sys
import os
import io
import base64
import json
from typing import Dict, Any, Optional, Tuple
from pydantic import BaseModel

# Ensure root directory is on python path
ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
sys.path.insert(0, ROOT_DIR)

# Automatically load .env file if present
env_path = os.path.join(ROOT_DIR, ".env")
if os.path.exists(env_path):
    with open(env_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ[k.strip()] = v.strip().strip("'\"")

from fastapi import Depends, FastAPI, HTTPException, Query, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from PIL import Image, UnidentifiedImageError
import pandas as pd
import numpy as np

from smartcivic.auth import (
    authenticate_admin,
    create_access_token,
    get_admin_config,
    get_auth_secret,
    hash_password,
    verify_access_token,
    verify_password,
)
from smartcivic.config import (
    PUNE_CENTER, PUNE_WARDS, DEFECT_CLASSES, CRITICAL_POIS,
    PRIORITY_TIERS, CIPI_WEIGHTS
)
from smartcivic.data.dataset_generator import generate_civic_dataset
from smartcivic.data.storage import ComplaintStore, VALID_STATUSES
from smartcivic.vision.defect_detector import DefectDetector
from smartcivic.context.geo_enrichment import compute_proximity_penalty
from smartcivic.context.environmental import compute_environmental_risk
from smartcivic.cipi_engine.trainer import FEATURE_COLUMNS, train_and_benchmark_models
from smartcivic.cipi_engine.predictor import CIPILearner
from smartcivic.xai.explainer import CivicXAIExplainer
from smartcivic.xai.narrative import generate_civic_narrative

app = FastAPI(
    title="SmartCivic AI API",
    description="Explainable Decision Support System for Municipal Infrastructure Maintenance",
    version="1.2.0"
)

# Enable CORS for React frontend (Vite default port 5173)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize AI & ML components
learner = CIPILearner()
detector = DefectDetector()
explainer = CivicXAIExplainer(learner.model, FEATURE_COLUMNS)

# Persistent SQLite + uploaded photo store (seeded once when empty)
AUTH_SECRET = get_auth_secret(ROOT_DIR)
store = ComplaintStore(ROOT_DIR)
store.seed_if_empty(generate_civic_dataset)
store.ensure_demo_citizen(hash_password)

bearer_scheme = HTTPBearer(auto_error=False)


def get_optional_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
) -> Optional[Dict[str, Any]]:
    if not credentials or not credentials.credentials:
        return None
    return verify_access_token(credentials.credentials, AUTH_SECRET)


def require_user(user: Optional[Dict[str, Any]] = Depends(get_optional_user)) -> Dict[str, Any]:
    if not user:
        raise HTTPException(status_code=401, detail="Authentication required. Please sign in.")
    return user


def require_admin(user: Dict[str, Any] = Depends(require_user)) -> Dict[str, Any]:
    if user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Administrator access required.")
    return user


def _public_user(user_row: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "id": user_row["id"],
        "name": user_row["name"],
        "email": user_row["email"],
        "phone": user_row.get("phone", ""),
        "ward": user_row.get("ward", ""),
        "role": user_row["role"],
    }


def pil_to_base64(img: Image.Image) -> str:
    """Converts a PIL Image to a base64 data URI string."""
    buf = io.BytesIO()
    img.convert("RGB").save(buf, format="JPEG", quality=85)
    img_str = base64.b64encode(buf.getvalue()).decode("utf-8")
    return f"data:image/jpeg;base64,{img_str}"


def get_ward_metadata(ward_query: str) -> Tuple[str, Dict[str, Any]]:
    """Resolves ward metadata using exact or fuzzy matching with a safe fallback."""
    if ward_query in PUNE_WARDS:
        return ward_query, PUNE_WARDS[ward_query]

    q = ward_query.strip().lower()
    for k, v in PUNE_WARDS.items():
        if q in k.lower() or k.lower() in q:
            return k, v

    first_name = list(PUNE_WARDS.keys())[0]
    return first_name, PUNE_WARDS[first_name]


def _inspect_complaint_images(record: Dict[str, Any]) -> Tuple[str, Optional[str], Any]:
    """Loads persisted real photo (if available) or generates fallback street patch, then runs CV."""
    defect_class = record.get("defect_class", "pothole")
    raw_abs = store.resolve_path(record.get("image_path"))
    ann_abs = store.resolve_path(record.get("annotated_image_path"))

    if raw_abs:
        raw_img = Image.open(raw_abs).convert("RGB")
        cv_res = detector.analyze_image(raw_img, hint_defect_class=defect_class)
        if ann_abs:
            with Image.open(ann_abs) as saved_ann:
                annotated_b64 = pil_to_base64(saved_ann)
        else:
            annotated_b64 = pil_to_base64(cv_res.annotated_image)
        original_b64 = pil_to_base64(raw_img)
        return annotated_b64, original_b64, cv_res

    fallback_img = DefectDetector.generate_synthetic_defect_image(defect_class=defect_class)
    cv_res = detector.analyze_image(fallback_img, hint_defect_class=defect_class)
    return pil_to_base64(cv_res.annotated_image), None, cv_res


class StatusUpdateRequest(BaseModel):
    status: str
    notes: Optional[str] = ""
    updated_by: Optional[str] = ""


class RegisterCitizenRequest(BaseModel):
    name: str
    email: str
    password: str
    phone: Optional[str] = ""
    ward: Optional[str] = ""


class LoginRequest(BaseModel):
    identifier: str
    password: str
    portal: Optional[str] = "auto"  # 'auto' | 'citizen' | 'admin'


@app.get("/api/health")
def health_check():
    return {"status": "online", "system": "SmartCivic AI", "version": "1.2.0"}


@app.post("/api/auth/register")
def register_citizen(payload: RegisterCitizenRequest):
    """Registers a new Citizen account. Admin registration is disabled (single-admin system)."""
    if len(payload.password or "") < 6:
        raise HTTPException(status_code=400, detail="Password must be at least 6 characters long.")

    admin_username = get_admin_config()["username"].lower()
    clean_email = payload.email.strip().lower()
    if clean_email in ("admin", admin_username) or clean_email.startswith(f"{admin_username}@"):
        raise HTTPException(status_code=400, detail="This identifier is reserved for the system administrator.")

    if "@" not in clean_email or "." not in clean_email.split("@")[-1]:
        raise HTTPException(status_code=400, detail="Please enter a valid email address.")

    try:
        user = store.create_citizen_user(
            name=payload.name,
            email=clean_email,
            password_hash=hash_password(payload.password),
            phone=payload.phone or "",
            ward=payload.ward or "",
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    token = create_access_token(user, AUTH_SECRET)
    return {"success": True, "token": token, "user": user}


@app.post("/api/auth/login")
def login(payload: LoginRequest):
    """Authenticates either the single Admin or a registered Citizen account."""
    identifier = (payload.identifier or "").strip()
    password = payload.password or ""
    portal = (payload.portal or "auto").strip().lower()

    if not identifier or not password:
        raise HTTPException(status_code=400, detail="Username/email and password are required.")

    # 1. Check single Admin account
    admin_user = authenticate_admin(identifier, password)
    if admin_user:
        if portal == "citizen":
            raise HTTPException(
                status_code=403,
                detail="This is the Administrator account. Please use the Admin Login tab.",
            )
        token = create_access_token(admin_user, AUTH_SECRET)
        return {"success": True, "token": token, "user": admin_user}

    # 2. Check registered Citizen accounts
    user_row = store.get_user_by_email(identifier)
    if user_row and verify_password(password, user_row["password_hash"]):
        if portal == "admin":
            raise HTTPException(
                status_code=403,
                detail="Access denied: Citizen accounts cannot access the Admin Dashboard.",
            )
        public_u = _public_user(user_row)
        token = create_access_token(public_u, AUTH_SECRET)
        return {"success": True, "token": token, "user": public_u}

    raise HTTPException(status_code=401, detail="Invalid credentials. Please check your login details.")


@app.get("/api/auth/me")
def get_current_session(user: Dict[str, Any] = Depends(require_user)):
    """Returns the currently authenticated user's profile from their Bearer token."""
    return {
        "user": {
            "id": user["user_id"],
            "name": user["name"],
            "email": user["email"],
            "role": user["role"],
            "ward": user.get("ward", ""),
        }
    }


@app.get("/api/config")
def get_config():
    """Returns application configuration, wards, and critical POIs."""
    gmaps_key = os.environ.get("GOOGLE_MAPS_API_KEY", "")
    return {
        "pune_center": {"lat": PUNE_CENTER[0], "lon": PUNE_CENTER[1]},
        "wards": PUNE_WARDS,
        "critical_pois": CRITICAL_POIS,
        "defect_classes": DEFECT_CLASSES,
        "priority_tiers": PRIORITY_TIERS,
        "cipi_weights": CIPI_WEIGHTS,
        "statuses": list(VALID_STATUSES),
        "google_maps_configured": bool(gmaps_key),
        "google_maps_api_key": gmaps_key,
    }


@app.get("/api/kpis")
def get_kpis():
    """Returns real-time executive municipal KPIs computed from SQLite."""
    return store.get_kpis()


@app.get("/api/complaints")
def get_complaints(
    ward: Optional[str] = Query(None),
    defect_class: Optional[str] = Query(None),
    priority_tier: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    limit: int = Query(200, ge=1, le=500),
    _admin: Dict[str, Any] = Depends(require_admin),
):
    """Admin-only: returns filtered and prioritized list of all persisted grievances."""
    records = store.list_complaints(
        ward=ward,
        defect_class=defect_class,
        priority_tier=priority_tier,
        status=status,
        search=search,
        limit=limit,
    )
    return {"count": len(records), "complaints": records}


@app.get("/api/my/complaints")
def get_my_complaints(
    limit: int = Query(100, ge=1, le=300),
    user: Dict[str, Any] = Depends(require_user),
):
    """Returns complaints submitted by the signed-in citizen (or admin)."""
    records = store.list_user_complaints(user["user_id"], user.get("email", ""), limit=limit)
    return {"count": len(records), "complaints": records}


def _build_photo_check_payload(cv_res: Any, has_real_photo: bool) -> Dict[str, Any]:
    """Builds photo authenticity / random-photo check metadata from Vision raw metrics."""
    raw = cv_res.raw_metrics or {}
    if not has_real_photo:
        return {
            "photo_check_status": "NO_PHOTO_UPLOADED",
            "photo_authenticity_score": 100,
            "is_likely_random": False,
            "photo_check_flags": ["No citizen photo was uploaded — displaying synthetic reference patch."],
            "photo_flag": "NONE",
        }
    is_random = bool(raw.get("is_likely_random", False))
    return {
        "photo_check_status": raw.get("photo_check_status", "VERIFIED"),
        "photo_authenticity_score": int(raw.get("photo_authenticity_score", 100)),
        "is_likely_random": is_random,
        "photo_check_flags": raw.get("photo_check_flags", []),
        "faces_detected": int(raw.get("faces_detected", 0)),
        "laplacian_sharpness": raw.get("laplacian_sharpness"),
        "flat_region_pct": raw.get("flat_region_pct"),
        "photo_flag": "SUSPICIOUS" if is_random else "VERIFIED",
    }


@app.get("/api/complaints/{complaint_id}")
def get_complaint_detail(
    complaint_id: str,
    _user: Optional[Dict[str, Any]] = Depends(get_optional_user),
):
    """Returns full defect inspection, real photo (if uploaded), photo authenticity check, IoT telemetry, and SHAP explanation."""
    record = store.get_complaint(complaint_id)
    if not record:
        raise HTTPException(status_code=404, detail=f"Complaint '{complaint_id}' not found")

    feat_dict = {col: float(record.get(col, 0.0)) for col in FEATURE_COLUMNS}
    feat_df = pd.DataFrame([feat_dict])
    xai_res = explainer.explain_instance(feat_df)
    narrative = generate_civic_narrative(record, xai_res)

    annotated_b64, original_b64, cv_res = _inspect_complaint_images(record)
    has_real = bool(record.get("has_real_photo"))
    photo_check = _build_photo_check_payload(cv_res, has_real)

    return {
        "complaint": record,
        "annotated_image": annotated_b64,
        "original_image": original_b64,
        "has_real_photo": has_real,
        "photo_check": photo_check,
        "cv_metrics": {
            "defect_class": cv_res.defect_class,
            "label": cv_res.label,
            "confidence": cv_res.confidence,
            "defect_severity_score": cv_res.defect_severity_score,
            "surface_area_pct": cv_res.surface_area_pct,
            "inherent_hazard": cv_res.inherent_hazard,
            "bounding_boxes": cv_res.bounding_boxes,
        },
        "xai_explanation": xai_res,
        "narrative": narrative,
    }


@app.patch("/api/complaints/{complaint_id}/status")
def update_complaint_status(
    complaint_id: str,
    payload: StatusUpdateRequest,
    admin: Dict[str, Any] = Depends(require_admin),
):
    """Admin-only: verifies/updates grievance status between OPEN (Still Stands) and FIXED (Resolved)."""
    try:
        updated = store.update_status(
            complaint_id=complaint_id,
            new_status=payload.status,
            notes=payload.notes or "",
            updated_by=payload.updated_by or admin.get("name", "Municipal Administrator"),
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    if not updated:
        raise HTTPException(status_code=404, detail=f"Complaint '{complaint_id}' not found")

    return {
        "success": True,
        "complaint": updated,
        "kpis": store.get_kpis(),
    }


@app.delete("/api/complaints/{complaint_id}/photo")
def delete_complaint_photo(
    complaint_id: str,
    admin: Dict[str, Any] = Depends(require_admin),
):
    """Admin-only: removes a suspicious/random uploaded photo while keeping the complaint."""
    updated = store.delete_complaint_photo(
        complaint_id=complaint_id,
        updated_by=admin.get("name", "Municipal Administrator"),
    )
    if not updated:
        raise HTTPException(status_code=404, detail=f"Complaint '{complaint_id}' not found")
    return {
        "success": True,
        "complaint": updated,
        "kpis": store.get_kpis(),
    }


@app.delete("/api/complaints/{complaint_id}")
def delete_complaint(
    complaint_id: str,
    _admin: Dict[str, Any] = Depends(require_admin),
):
    """Admin-only: permanently deletes a spam/invalid complaint and its stored photos."""
    deleted = store.delete_complaint(complaint_id)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Complaint '{complaint_id}' not found")
    return {
        "success": True,
        "deleted_id": complaint_id,
        "kpis": store.get_kpis(),
    }


def _tier_for_cipi(score: float) -> str:
    """Maps a CIPI score in [0, 100] to its configured Priority Tier."""
    for tier_name in ("CRITICAL", "HIGH", "MEDIUM", "LOW"):
        if score >= PRIORITY_TIERS[tier_name]["min"]:
            return tier_name
    return "LOW"


@app.post("/api/complaints/analyze")
async def analyze_complaint(
    title: str = Form("New Civic Grievance"),
    ward: str = Form("Shivajinagar - Ghole Road"),
    defect_class: str = Form("pothole"),
    road_type: str = Form("arterial"),
    weather_condition: str = Form("heavy_rain_monsoon"),
    is_peak_hour: bool = Form(True),
    traffic_density: float = Form(0.85),
    upvotes: int = Form(10),
    description: str = Form(""),
    latitude: Optional[float] = Form(None),
    longitude: Optional[float] = Form(None),
    image: Optional[UploadFile] = File(None),
    user: Dict[str, Any] = Depends(require_user),
):
    """
    Authenticated (Citizen or Admin): ingests, analyzes, and saves a grievance.
    If an active (OPEN or CREW_SENT) complaint of the same defect type already exists
    at the same spot, automatically merges them and boosts the urgency score.
    """
    if defect_class not in DEFECT_CLASSES:
        raise HTTPException(status_code=400, detail=f"Unknown defect_class '{defect_class}'")

    matched_ward_name, w_meta = get_ward_metadata(ward)
    has_explicit_coords = latitude is not None and longitude is not None
    if has_explicit_coords:
        lat = round(float(latitude), 5)
        lon = round(float(longitude), 5)
    else:
        lat = round(w_meta["center"][0] + float(np.random.normal(0, 0.003)), 5)
        lon = round(w_meta["center"][1] + float(np.random.normal(0, 0.003)), 5)

    is_real_upload = False
    if image is not None:
        contents = await image.read()
        if contents:
            try:
                pil_img = Image.open(io.BytesIO(contents)).convert("RGB")
                pil_img.thumbnail((1280, 1280))
                is_real_upload = True
            except UnidentifiedImageError:
                raise HTTPException(status_code=400, detail="Uploaded file is not a valid image.")
        else:
            pil_img = DefectDetector.generate_synthetic_defect_image(defect_class=defect_class)
    else:
        pil_img = DefectDetector.generate_synthetic_defect_image(defect_class=defect_class)

    cv_res = detector.analyze_image(pil_img, hint_defect_class=defect_class)

    # Check if an active complaint of the same defect class already exists at this exact spot
    duplicate = store.find_duplicate_complaint(
        ward=matched_ward_name,
        defect_class=defect_class,
        latitude=lat,
        longitude=lon,
        title=title,
        has_explicit_coords=has_explicit_coords,
    )

    if duplicate:
        existing_id = duplicate["complaint_id"]
        old_cipi = float(duplicate["cipi_score"])
        new_report_count = int(duplicate.get("report_count", 1)) + 1
        new_upvotes = int(duplicate.get("upvotes", 1)) + max(1, upvotes)
        best_severity = max(float(duplicate.get("defect_severity", 0.5)), cv_res.defect_severity_score)
        best_area_pct = max(float(duplicate.get("surface_area_pct", 0.0)), cv_res.surface_area_pct)
        days_open = int(duplicate.get("days_open", 1))

        env_res = compute_environmental_risk(
            road_type=duplicate.get("road_type", road_type),
            is_peak_hour=bool(duplicate.get("is_peak_hour", is_peak_hour)),
            traffic_density_raw=traffic_density,
            weather_condition=duplicate.get("weather_condition", weather_condition),
            days_open=days_open,
            upvotes=new_upvotes,
        )

        merged_feat = {
            "defect_severity": best_severity,
            "p_critical": float(duplicate.get("p_critical", 0.0)),
            "dist_hospital_m": float(duplicate.get("dist_hospital_m", 0.0)),
            "dist_school_m": float(duplicate.get("dist_school_m", 0.0)),
            "dist_transit_m": float(duplicate.get("dist_transit_m", 0.0)),
            "traffic_density_score": max(float(duplicate.get("traffic_density_score", 0.5)), env_res["traffic_density_score"]),
            "weather_risk_score": max(float(duplicate.get("weather_risk_score", 0.1)), env_res["weather_risk_score"]),
            "complaint_velocity_score": env_res["complaint_velocity_score"],
            "inherent_hazard": float(duplicate.get("inherent_hazard", cv_res.inherent_hazard)),
            "is_peak_hour": int(duplicate.get("is_peak_hour", 1 if is_peak_hour else 0)),
            "days_open": days_open,
            "upvotes": new_upvotes,
        }

        pred_res = learner.predict_one(merged_feat)
        boosted_cipi = round(min(100.0, max(pred_res["predicted_cipi"], old_cipi + 4.5)), 1)
        new_tier = _tier_for_cipi(boosted_cipi)

        updates: Dict[str, Any] = {
            "upvotes": new_upvotes,
            "report_count": new_report_count,
            "complaint_velocity_score": env_res["complaint_velocity_score"],
            "defect_severity": best_severity,
            "surface_area_pct": best_area_pct,
            "cipi_score": boosted_cipi,
            "priority_tier": new_tier,
        }

        if is_real_upload and not duplicate.get("has_real_photo"):
            raw_rel, ann_rel = store.save_images(
                complaint_id=existing_id,
                raw_image=pil_img,
                annotated_image=cv_res.annotated_image,
                is_real_upload=True,
            )
            photo_info = _build_photo_check_payload(cv_res, True)
            updates["image_path"] = raw_rel
            updates["annotated_image_path"] = ann_rel
            updates["has_real_photo"] = 1
            updates["photo_flag"] = photo_info["photo_flag"]
            updates["photo_authenticity_score"] = photo_info["photo_authenticity_score"]
            updates["photo_flag_reason"] = "; ".join(photo_info["photo_check_flags"])

        note = (
            f"Duplicate report #{new_report_count} automatically merged at same location "
            f"by {user['name']}. Urgency boosted {old_cipi} → {boosted_cipi} ({new_tier})."
        )
        saved_record = store.merge_duplicate_report(
            complaint_id=existing_id,
            updates=updates,
            history_note=note,
            updated_by=user["name"],
        )

        xai_res = explainer.explain_instance(pred_res["feature_dataframe"])
        narrative = generate_civic_narrative(saved_record, xai_res)
        annotated_b64, original_b64, _ = _inspect_complaint_images(saved_record)

        return {
            "success": True,
            "merged": True,
            "merged_into_id": existing_id,
            "previous_cipi": old_cipi,
            "complaint": saved_record,
            "annotated_image": annotated_b64,
            "original_image": original_b64,
            "has_real_photo": bool(saved_record.get("has_real_photo")),
            "xai_explanation": xai_res,
            "narrative": narrative,
            "kpis": store.get_kpis(),
        }

    geo_res = compute_proximity_penalty(lat, lon)
    env_res = compute_environmental_risk(
        road_type=road_type,
        is_peak_hour=is_peak_hour,
        traffic_density_raw=traffic_density,
        weather_condition=weather_condition,
        days_open=1,
        upvotes=upvotes,
    )

    feat_dict = {
        "defect_severity": cv_res.defect_severity_score,
        "p_critical": geo_res["p_critical"],
        "dist_hospital_m": geo_res["dist_hospital_m"],
        "dist_school_m": geo_res["dist_school_m"],
        "dist_transit_m": geo_res["dist_transit_m"],
        "traffic_density_score": env_res["traffic_density_score"],
        "weather_risk_score": env_res["weather_risk_score"],
        "complaint_velocity_score": env_res["complaint_velocity_score"],
        "inherent_hazard": cv_res.inherent_hazard,
        "is_peak_hour": 1 if is_peak_hour else 0,
        "days_open": 1,
        "upvotes": upvotes,
    }

    pred_res = learner.predict_one(feat_dict)
    xai_res = explainer.explain_instance(pred_res["feature_dataframe"])

    complaint_id = store.next_live_complaint_id()
    raw_rel, ann_rel = store.save_images(
        complaint_id=complaint_id,
        raw_image=pil_img,
        annotated_image=cv_res.annotated_image,
        is_real_upload=is_real_upload,
    )

    defect_meta = DEFECT_CLASSES[defect_class]
    photo_info = _build_photo_check_payload(cv_res, is_real_upload)
    complaint_data = {
        "complaint_id": complaint_id,
        "title": title,
        "description": description,
        "ward": matched_ward_name,
        "junction_name": title.strip() or f"{matched_ward_name} Municipal Corridor",
        "latitude": lat,
        "longitude": lon,
        "defect_class": defect_class,
        "defect_label": defect_meta["label"],
        "defect_severity": cv_res.defect_severity_score,
        "surface_area_pct": cv_res.surface_area_pct,
        "nearest_hospital": geo_res["nearest_hospital"],
        "dist_hospital_m": geo_res["dist_hospital_m"],
        "nearest_school": geo_res["nearest_school"],
        "dist_school_m": geo_res["dist_school_m"],
        "nearest_transit": geo_res["nearest_transit"],
        "dist_transit_m": geo_res["dist_transit_m"],
        "p_critical": geo_res["p_critical"],
        "road_type": road_type,
        "is_peak_hour": 1 if is_peak_hour else 0,
        "traffic_density_score": env_res["traffic_density_score"],
        "weather_condition": weather_condition,
        "weather_risk_score": env_res["weather_risk_score"],
        "days_open": 1,
        "upvotes": upvotes,
        "report_count": 1,
        "complaint_velocity_score": env_res["complaint_velocity_score"],
        "inherent_hazard": cv_res.inherent_hazard,
        "crew_type": defect_meta["crew_type"],
        "cipi_score": pred_res["predicted_cipi"],
        "priority_tier": pred_res["priority_tier"],
        "sensor_sound_db": round(55.0 + traffic_density * 30.0, 1),
        "sensor_humidity": 85.0 if "monsoon" in weather_condition else 60.0,
        "sensor_no2": round(traffic_density * 100.0, 1),
        "sensor_co": round(traffic_density * 85.0, 1),
        "image_path": raw_rel,
        "annotated_image_path": ann_rel,
        "has_real_photo": 1 if is_real_upload else 0,
        "photo_flag": photo_info["photo_flag"],
        "photo_authenticity_score": photo_info["photo_authenticity_score"],
        "photo_flag_reason": "; ".join(photo_info["photo_check_flags"]),
        "submitted_by_user_id": user["user_id"],
        "submitted_by_name": user["name"],
        "submitted_by_email": user["email"],
    }

    saved_record = store.create_complaint(complaint_data)
    narrative = generate_civic_narrative(saved_record, xai_res)

    return {
        "success": True,
        "merged": False,
        "complaint": saved_record,
        "annotated_image": pil_to_base64(cv_res.annotated_image),
        "original_image": pil_to_base64(pil_img) if is_real_upload else None,
        "has_real_photo": is_real_upload,
        "photo_check": photo_info,
        "xai_explanation": xai_res,
        "narrative": narrative,
        "kpis": store.get_kpis(),
    }


@app.get("/api/benchmarks")
def get_benchmarks(_admin: Dict[str, Any] = Depends(require_admin)):
    """Admin-only: returns model benchmark comparisons."""
    metrics_path = os.path.join(ROOT_DIR, "smartcivic/cipi_engine/models/benchmark_metrics.json")
    if os.path.exists(metrics_path):
        with open(metrics_path, "r") as f:
            return json.load(f)
    return train_and_benchmark_models()
