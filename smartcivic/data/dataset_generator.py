"""
Municipal Civic Complaints Dataset Generator.
Fuses real-world Pune Smart City IoT Sensor telemetry (from data.zip / Pune_SmartCity_Test_Dataset.csv)
with Computer Vision defect metrics and geospatial POI proximity to generate grounded complaints data.
"""

import os
import zipfile
import random
from typing import List, Dict, Any, Optional
import numpy as np
import pandas as pd

from smartcivic.config import PUNE_WARDS, DEFECT_CLASSES, CRITICAL_POIS
from smartcivic.context.geo_enrichment import compute_proximity_penalty
from smartcivic.cipi_engine.formula import calculate_analytical_cipi

DATASET_CSV_PATH = os.path.join(os.path.dirname(__file__), "../../data/Pune_SmartCity_Test_Dataset.csv")
DATASET_ZIP_PATH = os.path.join(os.path.dirname(__file__), "../../data.zip")


def load_pune_smartcity_iot_data(max_rows: int = 5000) -> pd.DataFrame:
    """
    Loads and cleans real IoT sensor data from Pune Smart City dataset.
    Extracts telemetry for traffic and weather modeling.
    """
    # Extract if CSV does not exist yet
    if not os.path.exists(DATASET_CSV_PATH) and os.path.exists(DATASET_ZIP_PATH):
        extract_dir = os.path.dirname(DATASET_CSV_PATH)
        os.makedirs(extract_dir, exist_ok=True)
        with zipfile.ZipFile(DATASET_ZIP_PATH, "r") as z:
            z.extractall(extract_dir)

    if os.path.exists(DATASET_CSV_PATH):
        try:
            df = pd.read_csv(DATASET_CSV_PATH, nrows=max_rows)
            # Clean missing values
            df = df.dropna(subset=["Lattitude", "Longitude", "NAME"])
            df["SOUND"] = pd.to_numeric(df["SOUND"], errors="coerce").clip(45, 95).fillna(68.0)
            df["HUMIDITY"] = pd.to_numeric(df["HUMIDITY"], errors="coerce").clip(15, 98).fillna(62.0)
            df["NO2_MAX"] = pd.to_numeric(df["NO2_MAX"], errors="coerce").clip(0, 200).fillna(70.0)
            df["CO_MAX"] = pd.to_numeric(df["CO_MAX"], errors="coerce").clip(0, 180).fillna(95.0)
            df["AIR_PRESSURE"] = pd.to_numeric(df["AIR_PRESSURE"], errors="coerce").fillna(0.93)
            df["TEMPRATURE_MAX"] = pd.to_numeric(df["TEMPRATURE_MAX"], errors="coerce").fillna(33.0)
            return df
        except Exception as e:
            print(f"Warning: could not read Pune Smart City dataset ({e}), falling back to simulated base.")
            return None
    return None


def generate_civic_dataset(num_records: int = 1500, seed: int = 42) -> pd.DataFrame:
    """
    Generates a multimodal civic complaint dataset grounded in real Pune Smart City sensor stations.
    """
    random.seed(seed)
    np.random.seed(seed)

    smartcity_df = load_pune_smartcity_iot_data(max_rows=10000)
    records = []
    defect_keys = list(DEFECT_CLASSES.keys())
    road_types = ["arterial", "sub_arterial", "collector", "residential"]

    has_iot = smartcity_df is not None and len(smartcity_df) > 0

    ward_names = list(PUNE_WARDS.keys())
    for i in range(1, num_records + 1):
        complaint_id = f"PMC-2026-{i:04d}"

        # Ensure all PMC wards have active complaints
        target_ward = ward_names[(i - 1) % len(ward_names)]
        ward_center = PUNE_WARDS[target_ward]["center"]

        if has_iot:
            # Sample a real sensor station record
            iot_sample = smartcity_df.sample(n=1, random_state=seed + i).iloc[0]
            junction_name = str(iot_sample["NAME"]).replace("_", " ")
            humidity = float(iot_sample["HUMIDITY"])
            sound_db = float(iot_sample["SOUND"])
            no2_val = float(iot_sample["NO2_MAX"])
            co_val = float(iot_sample["CO_MAX"])
            temp_c = float(iot_sample["TEMPRATURE_MAX"])
            pressure = float(iot_sample["AIR_PRESSURE"])

            # Cluster complaint GPS within realistic radius of target ward center (~600m)
            lat = round(ward_center[0] + np.random.normal(0, 0.005), 5)
            lon = round(ward_center[1] + np.random.normal(0, 0.005), 5)

            # Derive real traffic density score from SOUND (dB) and vehicular exhaust (NO2 + CO)
            # 55 dB is quiet (0.1), 85+ dB is severe jam (0.95)
            sound_norm = (sound_db - 55.0) / 35.0
            exhaust_norm = (no2_val / 150.0) * 0.6 + (co_val / 150.0) * 0.4
            traffic_density = float(np.clip(0.6 * sound_norm + 0.4 * exhaust_norm, 0.15, 0.98))

            # Derive real weather risk from HUMIDITY & AIR_PRESSURE
            # High humidity (>75%) + lower pressure (<0.93) corresponds to monsoon rain
            if humidity > 82.0:
                weather_condition = "heavy_rain_monsoon"
                weather_risk = 0.95
            elif humidity > 70.0:
                weather_condition = "moderate_rain"
                weather_risk = 0.75
            elif humidity > 55.0:
                weather_condition = "light_rain_drizzle"
                weather_risk = 0.45
            elif humidity > 40.0:
                weather_condition = "overcast"
                weather_risk = 0.25
            else:
                weather_condition = "clear_dry"
                weather_risk = 0.10

        else:
            # Fallback if file missing
            junction_name = f"{target_ward} Center"
            lat = round(ward_center[0] + np.random.normal(0, 0.006), 5)
            lon = round(ward_center[1] + np.random.normal(0, 0.006), 5)
            humidity = 65.0
            sound_db = 72.0
            no2_val = 75.0
            co_val = 90.0
            temp_c = 32.0
            pressure = 0.93
            traffic_density = round(random.uniform(0.3, 0.9), 2)
            weather_condition = "moderate_rain"
            weather_risk = 0.65

        # Defect assignment & physical metrics
        defect_key = random.choice(defect_keys)
        defect_meta = DEFECT_CLASSES[defect_key]

        coverage_pct = round(np.random.beta(2, 5) * 45.0, 1)
        coverage_norm = min(1.0, coverage_pct / 35.0)
        texture_depth = round(random.uniform(0.2, 0.9), 2)
        s_defect = round(0.45 * coverage_norm + 0.30 * defect_meta["hazard_weight"] + 0.25 * texture_depth, 4)
        s_defect = min(1.0, max(0.15, s_defect))

        # Geospatial context
        geo_ctx = compute_proximity_penalty(lat, lon)
        ward = geo_ctx["ward"]

        # Road category & peak hour
        road_type = random.choices(road_types, weights=[0.35, 0.30, 0.20, 0.15])[0]
        is_peak = 1 if sound_db > 68.0 else 0
        days_open = random.randint(1, 14)
        upvotes = random.randint(1, 35)

        # Complaint velocity
        aging_factor = 1.0 - (1.0 / (1.0 + 0.25 * days_open))
        velocity_factor = min(1.0, upvotes / 20.0)
        complaint_velocity = min(1.0, 0.6 * aging_factor + 0.4 * velocity_factor)

        # Ground-truth CIPI
        cipi_res = calculate_analytical_cipi(
            defect_severity=s_defect,
            proximity_penalty=geo_ctx["p_critical"],
            traffic_density=traffic_density,
            weather_risk=weather_risk,
            complaint_velocity=complaint_velocity,
            inherent_hazard=defect_meta["hazard_weight"]
        )

        noisy_target = cipi_res["cipi_score"] + np.random.normal(0, 1.5)
        target_cipi = round(min(100.0, max(5.0, noisy_target)), 1)

        records.append({
            "complaint_id": complaint_id,
            "ward": ward,
            "junction_name": junction_name,
            "latitude": lat,
            "longitude": lon,
            "defect_class": defect_key,
            "defect_label": defect_meta["label"],
            "defect_severity": s_defect,
            "surface_area_pct": coverage_pct,
            "nearest_hospital": geo_ctx["nearest_hospital"],
            "dist_hospital_m": geo_ctx["dist_hospital_m"],
            "nearest_school": geo_ctx["nearest_school"],
            "dist_school_m": geo_ctx["dist_school_m"],
            "nearest_transit": geo_ctx["nearest_transit"],
            "dist_transit_m": geo_ctx["dist_transit_m"],
            "p_critical": geo_ctx["p_critical"],
            "road_type": road_type,
            "is_peak_hour": is_peak,
            "traffic_density_score": round(traffic_density, 4),
            "weather_condition": weather_condition,
            "weather_risk_score": round(weather_risk, 4),
            "days_open": days_open,
            "upvotes": upvotes,
            "complaint_velocity_score": round(complaint_velocity, 4),
            "inherent_hazard": defect_meta["hazard_weight"],
            "crew_type": defect_meta["crew_type"],
            "sensor_sound_db": round(sound_db, 1),
            "sensor_humidity": round(humidity, 1),
            "sensor_no2": round(no2_val, 1),
            "sensor_co": round(co_val, 1),
            "cipi_score": target_cipi,
            "priority_tier": cipi_res["priority_tier"]
        })

    return pd.DataFrame(records)


def load_sample_complaints() -> List[Dict[str, Any]]:
    """
    Returns curated sample grievances anchored at real Pune Smart City junctions.
    """
    return [
        {
            "complaint_id": "PMC-EMERGENCY-01",
            "title": "Open Manhole near Dr Baba Saheb Ambedkar Sethu Junction",
            "ward": "Shivajinagar",
            "junction_name": "Dr Baba Saheb Ambedkar Sethu Junction 60",
            "latitude": 18.55176,
            "longitude": 73.83065,
            "defect_class": "open_manhole",
            "defect_severity": 0.94,
            "road_type": "arterial",
            "weather_condition": "heavy_rain_monsoon",
            "is_peak_hour": 1,
            "traffic_density_raw": 0.92,
            "days_open": 3,
            "upvotes": 28,
            "sensor_sound_db": 76.5,
            "sensor_humidity": 88.2,
            "description": "Deep uncovered drainage chamber right on the Ambedkar Sethu approach road during heavy rain."
        },
        {
            "complaint_id": "PMC-CRITICAL-02",
            "title": "Severe Crater Pothole at Karve Statue Square",
            "ward": "Kothrud",
            "junction_name": "Karve Statue Square 5",
            "latitude": 18.50173,
            "longitude": 73.81360,
            "defect_class": "pothole",
            "defect_severity": 0.88,
            "road_type": "arterial",
            "weather_condition": "moderate_rain",
            "is_peak_hour": 1,
            "traffic_density_raw": 0.85,
            "days_open": 5,
            "upvotes": 19,
            "sensor_sound_db": 74.2,
            "sensor_humidity": 73.5,
            "description": "2-meter wide pothole causing skids and congestion near Deenanath Mangeshkar Hospital corridor."
        },
        {
            "complaint_id": "PMC-HIGH-03",
            "title": "Water Main Burst near Pune Railway Station Junction",
            "ward": "Shivajinagar",
            "junction_name": "Pune Railway Station 28",
            "latitude": 18.52507,
            "longitude": 73.79293,
            "defect_class": "water_leak",
            "defect_severity": 0.82,
            "road_type": "sub_arterial",
            "weather_condition": "overcast",
            "is_peak_hour": 0,
            "traffic_density_raw": 0.70,
            "days_open": 4,
            "upvotes": 12,
            "sensor_sound_db": 71.0,
            "sensor_humidity": 61.4,
            "description": "Drinking water pipeline leakage inundating the station approach pathway."
        },
        {
            "complaint_id": "PMC-MEDIUM-04",
            "title": "Garbage Overflow at Hadapsar Gadital Junction",
            "ward": "Hadapsar",
            "junction_name": "Hadapsar Gadital 01",
            "latitude": 18.50183,
            "longitude": 73.94148,
            "defect_class": "garbage_overflow",
            "defect_severity": 0.55,
            "road_type": "collector",
            "weather_condition": "clear_dry",
            "is_peak_hour": 0,
            "traffic_density_raw": 0.50,
            "days_open": 2,
            "upvotes": 7,
            "sensor_sound_db": 66.8,
            "sensor_humidity": 45.0,
            "description": "Overflowing waste bins causing obstruction on market collector road."
        },
        {
            "complaint_id": "PMC-LOW-05",
            "title": "Damaged Footpath Kerb at Bopodi Square",
            "ward": "Aundh",
            "junction_name": "BopadiSquare 65",
            "latitude": 18.55943,
            "longitude": 73.82866,
            "defect_class": "damaged_footpath",
            "defect_severity": 0.38,
            "road_type": "residential",
            "weather_condition": "clear_dry",
            "is_peak_hour": 0,
            "traffic_density_raw": 0.30,
            "days_open": 8,
            "upvotes": 2,
            "sensor_sound_db": 60.5,
            "sensor_humidity": 38.0,
            "description": "Uneven paving stones on inner residential lane near Bopodi."
        }
    ]
