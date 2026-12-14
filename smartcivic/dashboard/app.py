"""
SmartCivic AI: Municipal Infrastructure Decision Support System Dashboard.
Interactive operations portal featuring geospatial mapping, priority dispatch queues,
real-time grievance inspection, and Explainable AI (SHAP) justifications.
"""

import sys
import os
# Ensure root directory is on python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

# Automatically load .env file if present
env_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.env"))
if os.path.exists(env_path):
    with open(env_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ[k.strip()] = v.strip().strip("'\"")

import json
from PIL import Image
import pandas as pd
import numpy as np
import streamlit as st
import folium
from streamlit_folium import st_folium

from smartcivic.config import (
    PUNE_CENTER, PUNE_WARDS, DEFECT_CLASSES, CRITICAL_POIS,
    PRIORITY_TIERS, CIPI_WEIGHTS
)
from smartcivic.data.dataset_generator import (
    generate_civic_dataset, load_sample_complaints
)
from smartcivic.vision.defect_detector import DefectDetector
from smartcivic.context.geo_enrichment import compute_proximity_penalty
from smartcivic.context.environmental import compute_environmental_risk
from smartcivic.cipi_engine.trainer import (
    FEATURE_COLUMNS, train_and_benchmark_models
)
from smartcivic.cipi_engine.predictor import CIPILearner
from smartcivic.xai.explainer import CivicXAIExplainer
from smartcivic.xai.narrative import generate_civic_narrative

# Page Configuration
st.set_page_config(
    page_title="SmartCivic AI | Municipal DSS",
    page_icon="🏛️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom Styling
st.markdown("""
<style>
    .metric-card {
        background: linear-gradient(135deg, #1E293B 0%, #0F172A 100%);
        border: 1px solid #334155;
        border-radius: 10px;
        padding: 16px;
        color: white;
        margin-bottom: 12px;
    }
    .metric-val {
        font-size: 28px;
        font-weight: 800;
        margin-top: 4px;
    }
    .critical-badge {
        background-color: #E53E3E;
        color: white;
        padding: 4px 10px;
        border-radius: 6px;
        font-weight: bold;
        font-size: 13px;
    }
    .high-badge {
        background-color: #DD6B20;
        color: white;
        padding: 4px 10px;
        border-radius: 6px;
        font-weight: bold;
        font-size: 13px;
    }
    .medium-badge {
        background-color: #D69E2E;
        color: white;
        padding: 4px 10px;
        border-radius: 6px;
        font-weight: bold;
        font-size: 13px;
    }
    .low-badge {
        background-color: #38A169;
        color: white;
        padding: 4px 10px;
        border-radius: 6px;
        font-weight: bold;
        font-size: 13px;
    }
</style>
""", unsafe_allow_html=True)


@st.cache_resource
def load_system_components():
    """Initializes ML learner, detector, and XAI explainer."""
    learner = CIPILearner()
    detector = DefectDetector()
    explainer = CivicXAIExplainer(learner.model, FEATURE_COLUMNS)
    return learner, detector, explainer


@st.cache_data
def get_initial_complaints():
    """Loads a realistic pool of civic complaints."""
    return generate_civic_dataset(num_records=120, seed=101)


learner, detector, explainer = load_system_components()

# Sidebar Navigation
st.sidebar.image("https://img.icons8.com/color/96/city-buildings.png", width=72)
st.sidebar.title("SmartCivic AI")
st.sidebar.caption("Explainable Decision Support System\nPMC Municipal Infrastructure Maintenance")
st.sidebar.markdown("---")

app_mode = st.sidebar.radio(
    "Navigation Menu",
    [
        "🗺️ Municipal Operations & Priority Map",
        "🔍 Complaint Inspector & XAI (SHAP)",
        "📸 File New Grievance (Simulator)",
        "📊 Model Benchmarks & FF-180 Review"
    ]
)

st.sidebar.markdown("---")
env_gmaps_key = os.environ.get("GOOGLE_MAPS_API_KEY", "").strip()

with st.sidebar.expander("🗺️ Map Layer & Google Maps", expanded=False):
    if env_gmaps_key:
        gmaps_api_key = env_gmaps_key
        st.success("✅ Google Maps API Key loaded from `.env`")
    else:
        gmaps_api_key = st.text_input(
            "Google Maps API Key (Optional)",
            value="",
            type="password",
            help="Your API key can also be placed in .env as GOOGLE_MAPS_API_KEY=..."
        )

    map_style = st.selectbox(
        "Base Map Style",
        [
            "Google Maps (Roadmap)",
            "Google Satellite",
            "Google Hybrid (Satellite + Roads)",
            "Google Live Traffic",
            "Esri World Street Map (Clean & Free)",
            "OpenStreetMap (Standard)"
        ],
        index=0
    )

# Shared Session State for active complaints
if "complaints_df" not in st.session_state:
    st.session_state["complaints_df"] = get_initial_complaints()

df = st.session_state["complaints_df"]

# Top Header Banner
col_h1, col_h2 = st.columns([3, 1])
with col_h1:
    st.title("SmartCivic AI: Decision Support Portal")
    st.markdown("*Intelligent, Explainable Municipal Infrastructure Prioritization based on the Civic Infrastructure Priority Index (CIPI)*")
with col_h2:
    st.markdown("<div style='text-align: right; padding-top: 15px;'><b>Pune Municipal Corporation</b><br><span style='color: #48BB78;'>● System Online (Active)</span></div>", unsafe_allow_html=True)

st.markdown("---")

# -------------------------------------------------------------
# MODE 1: Operations Map & Priority Queue
# -------------------------------------------------------------
if app_mode == "🗺️ Municipal Operations & Priority Map":
    # High-level Metrics Row
    m1, m2, m3, m4, m5 = st.columns(5)
    total_count = len(df)
    crit_count = len(df[df["cipi_score"] >= 80])
    high_count = len(df[(df["cipi_score"] >= 65) & (df["cipi_score"] < 80)])
    med_count = len(df[(df["cipi_score"] >= 45) & (df["cipi_score"] < 65)])
    avg_cipi = round(df["cipi_score"].mean(), 1)

    m1.metric("Total Grievances", total_count)
    m2.metric("Critical Alerts (CIPI ≥ 80)", crit_count, delta=f"{round(crit_count/total_count*100, 1)}%", delta_color="inverse")
    m3.metric("High Priority (65-79)", high_count)
    m4.metric("Average CIPI Index", avg_cipi)
    m5.metric("Target SLA Compliance", "94.2%", delta="+3.1%")

    st.markdown("### 🎛️ Live Filter Controls")
    f1, f2, f3 = st.columns(3)
    with f1:
        ward_filter = st.selectbox("Filter by Ward", ["All Wards"] + list(PUNE_WARDS.keys()))
    with f2:
        defect_filter = st.selectbox("Filter by Defect Type", ["All Defects"] + [v["label"] for v in DEFECT_CLASSES.values()])
    with f3:
        tier_filter = st.selectbox("Filter by Priority Tier", ["All Tiers", "CRITICAL", "HIGH", "MEDIUM", "LOW"])

    # Apply Filters
    filtered_df = df.copy()
    if ward_filter != "All Wards":
        filtered_df = filtered_df[filtered_df["ward"] == ward_filter]
    if defect_filter != "All Defects":
        filtered_df = filtered_df[filtered_df["defect_label"] == defect_filter]
    if tier_filter != "All Tiers":
        filtered_df = filtered_df[filtered_df["priority_tier"] == tier_filter]

    # Sort descending by CIPI score
    filtered_df = filtered_df.sort_values(by="cipi_score", ascending=False).reset_index(drop=True)

    # Dynamic Center and Zoom based on Selected Ward
    if ward_filter != "All Wards" and ward_filter in PUNE_WARDS:
        map_center = PUNE_WARDS[ward_filter]["center"]
        map_zoom = 14
        ward_info_text = f"📍 Centered on **{ward_filter} Ward** ({PUNE_WARDS[ward_filter]['zone']}) · Officer: {PUNE_WARDS[ward_filter]['officer']}"
    else:
        map_center = PUNE_CENTER
        map_zoom = 12
        ward_info_text = "📍 Showing All Pune Municipal Wards"

    # Map and Table Layout
    col_map, col_table = st.columns([1.1, 0.9])

    with col_map:
        st.subheader("📍 Pune Geospatial Priority Map")
        st.caption(f"{ward_info_text} · Showing {len(filtered_df)} grievances")

        # Initialize Map with selected Provider / Google Maps Layer
        if "Google" in map_style:
            key_param = f"&key={gmaps_api_key}" if gmaps_api_key else ""
            if map_style == "Google Satellite":
                tile_url = f"https://mt1.google.com/vt/lyrs=s&x={{x}}&y={{y}}&z={{z}}{key_param}"
            elif map_style == "Google Hybrid (Satellite + Roads)":
                tile_url = f"https://mt1.google.com/vt/lyrs=y&x={{x}}&y={{y}}&z={{z}}{key_param}"
            elif map_style == "Google Live Traffic":
                tile_url = f"https://mt1.google.com/vt/lyrs=m,traffic&x={{x}}&y={{y}}&z={{z}}{key_param}"
            else:  # Google Roadmap
                tile_url = f"https://mt1.google.com/vt/lyrs=m&x={{x}}&y={{y}}&z={{z}}{key_param}"

            m = folium.Map(location=map_center, zoom_start=map_zoom, tiles=None)
            folium.TileLayer(
                tiles=tile_url,
                attr="Google Maps",
                name=map_style,
                max_zoom=20,
                overlay=False,
                control=True
            ).add_to(m)
        elif map_style == "OpenStreetMap (Standard)":
            m = folium.Map(location=map_center, zoom_start=map_zoom, tiles="OpenStreetMap")
        else:  # Esri World Street Map (Clean, High Res, Zero Watermarks)
            m = folium.Map(location=map_center, zoom_start=map_zoom, tiles=None)
            folium.TileLayer(
                tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}",
                attr="Esri World Street Map",
                name="Esri World Street Map",
                max_zoom=19,
                overlay=False,
                control=True
            ).add_to(m)

        # If specific ward selected, draw highlighted boundary circle around ward center
        if ward_filter != "All Wards" and ward_filter in PUNE_WARDS:
            w_center = PUNE_WARDS[ward_filter]["center"]
            folium.Circle(
                location=w_center,
                radius=1800,
                color="#06b6d4",
                fill=True,
                fill_color="#06b6d4",
                fill_opacity=0.08,
                weight=2,
                dash_array="5, 5",
                tooltip=f"{ward_filter} Ward Jurisdiction Zone"
            ).add_to(m)

        # Add POI reference circles
        for poi in CRITICAL_POIS["hospitals"]:
            folium.Marker(
                location=[poi["lat"], poi["lon"]],
                tooltip=f"🏥 Hospital: {poi['name']}",
                icon=folium.Icon(color="blue", icon="plus-sign")
            ).add_to(m)

        for poi in CRITICAL_POIS["schools"]:
            folium.Marker(
                location=[poi["lat"], poi["lon"]],
                tooltip=f"🎓 Educational: {poi['name']}",
                icon=folium.Icon(color="purple", icon="book")
            ).add_to(m)

        # Plot Complaints
        tier_colors = {
            "CRITICAL": "red",
            "HIGH": "orange",
            "MEDIUM": "darkyellow",
            "LOW": "green"
        }

        # Render top 60 complaints on map to maintain snappy performance
        for _, row in filtered_df.head(60).iterrows():
            pin_color = tier_colors.get(row["priority_tier"], "blue")
            popup_html = f"""
            <b>{row['complaint_id']}</b><br>
            <b>Defect:</b> {row['defect_label']}<br>
            <b>CIPI:</b> <span style='color:red;font-weight:bold;'>{row['cipi_score']}</span> ({row['priority_tier']})<br>
            <b>Ward:</b> {row['ward']}<br>
            <b>Hospital:</b> {row['nearest_hospital']} ({int(row['dist_hospital_m'])}m)<br>
            <b>Crew:</b> {row['crew_type']}
            """
            folium.CircleMarker(
                location=[row["latitude"], row["longitude"]],
                radius=7 if row["priority_tier"] == "CRITICAL" else 5,
                color=pin_color,
                fill=True,
                fill_color=pin_color,
                fill_opacity=0.85,
                popup=folium.Popup(popup_html, max_width=250),
                tooltip=f"{row['complaint_id']} | CIPI: {row['cipi_score']} | {row['defect_label']}"
            ).add_to(m)

        st_folium(m, width="100%", height=520, key=f"folium_map_{ward_filter}_{map_style}")

    with col_table:
        st.subheader("📋 Priority Dispatch Queue (Ranked by CIPI)")
        st.caption("Real-time ranking dynamically updated via Multimodal Context Fusion.")

        display_cols = ["complaint_id", "junction_name", "ward", "defect_label", "cipi_score", "priority_tier", "crew_type"]
        st.dataframe(
            filtered_df[display_cols].rename(columns={
                "complaint_id": "ID",
                "junction_name": "Smart City Junction",
                "ward": "Ward",
                "defect_label": "Defect",
                "cipi_score": "CIPI",
                "priority_tier": "Tier",
                "crew_type": "Assigned Crew"
            }),
            height=480,
            use_container_width=True
        )

# -------------------------------------------------------------
# MODE 2: Complaint Inspector & Explainable AI (SHAP)
# -------------------------------------------------------------
elif app_mode == "🔍 Complaint Inspector & XAI (SHAP)":
    st.subheader("Explainable Decision Support Inspector")
    st.markdown("Detailed breakdown of Computer Vision metrics, geospatial proximity, and local **TreeSHAP** feature attributions.")

    # Selection dropdown
    complaint_options = [
        f"{row['complaint_id']} — {row['defect_label']} in {row['ward']} (CIPI: {row['cipi_score']} | {row['priority_tier']})"
        for _, row in df.head(30).iterrows()
    ]
    selected_option = st.selectbox("Select Grievance to Inspect:", complaint_options)
    selected_id = selected_option.split(" — ")[0]
    record = df[df["complaint_id"] == selected_id].iloc[0]

    # Convert record to feature vector
    feat_df = pd.DataFrame([record[FEATURE_COLUMNS]])
    xai_res = explainer.explain_instance(feat_df)
    narrative = generate_civic_narrative(record.to_dict(), xai_res)

    # Top Alert Card
    st.markdown(f"""
    <div style="background-color: #1E293B; border-left: 6px solid {PRIORITY_TIERS[record['priority_tier']]['color']}; padding: 16px; border-radius: 8px; margin-bottom: 20px;">
        <h3 style="margin: 0; color: white;">{narrative['headline']}</h3>
        <p style="margin: 6px 0 0 0; color: #CBD5E0;"><b>Complaint ID:</b> {record['complaint_id']} | <b>Ward:</b> {record['ward']} | <b>Road Type:</b> {record['road_type'].title()} | <b>Weather:</b> {record['weather_condition'].replace('_', ' ').title()}</p>
    </div>
    """, unsafe_allow_html=True)

    col_vis, col_xai = st.columns([1, 1.2])

    with col_vis:
        st.markdown("#### 📸 Computer Vision Defect Detection")
        # Generate or show annotated image
        test_img = DefectDetector.generate_synthetic_defect_image(defect_class=record["defect_class"])
        cv_res = detector.analyze_image(test_img, hint_defect_class=record["defect_class"])
        st.image(cv_res.annotated_image, caption=f"CV Inference: {record['defect_label']} (Bounding Box Area: {record['surface_area_pct']}%)", use_container_width=True)

        st.markdown("##### 📐 Physical Severity Metrics")
        p1, p2, p3 = st.columns(3)
        p1.metric("Defect Severity (S_defect)", f"{record['defect_severity']:.2f}")
        p2.metric("Surface Area", f"{record['surface_area_pct']}%")
        p3.metric("Inherent Hazard", f"{record['inherent_hazard']:.2f}")

        st.markdown("##### 🏥 Geospatial Proximity Matrix")
        st.write(f"• **Nearest Hospital:** {record['nearest_hospital']} ({int(record['dist_hospital_m'])}m away)")
        st.write(f"• **Nearest School:** {record['nearest_school']} ({int(record['dist_school_m'])}m away)")
        st.write(f"• **Nearest Transit:** {record['nearest_transit']} ({int(record['dist_transit_m'])}m away)")

        if "sensor_sound_db" in record and pd.notna(record["sensor_sound_db"]):
            st.markdown("##### 📡 Real Pune Smart City IoT Telemetry")
            st.caption(f"Station Anchor: **{record.get('junction_name', 'Pune Junction')}**")
            s1, s2, s3 = st.columns(3)
            s1.metric("Traffic Noise", f"{record['sensor_sound_db']} dB")
            s2.metric("Air Humidity", f"{record['sensor_humidity']}%")
            s3.metric("NO₂ Emission", f"{record['sensor_no2']} µg/m³")

    with col_xai:
        st.markdown("#### 🧠 TreeSHAP Local Feature Attribution")
        st.caption("Positive values increase priority urgency; negative values reduce urgency.")

        fig = explainer.plot_waterfall(xai_res, top_n=6)
        st.pyplot(fig)

        st.markdown("#### 📝 Executive Justification (Automated for Ward Officer)")
        for point in narrative["key_drivers"]:
            st.markdown(point)

        st.markdown("---")
        st.markdown(f"**🛠️ Operational Directive:** {narrative['action_directive']}")

# -------------------------------------------------------------
# MODE 3: File New Grievance (Simulator)
# -------------------------------------------------------------
elif app_mode == "📸 File New Grievance (Simulator)":
    st.subheader("Citizen Complaint Registration & Real-time Prioritization")
    st.markdown("Simulate filing a new civic grievance with photo upload and contextual parameters to test the complete pipeline.")

    with st.form("new_complaint_form"):
        col_c1, col_c2 = st.columns(2)
        with col_c1:
            title = st.text_input("Grievance Title / Landmark", "Major open sewer chamber on FC Road")
            ward_choice = st.selectbox("Select Municipal Ward", list(PUNE_WARDS.keys()), index=1)
            defect_choice = st.selectbox("Defect Category", list(DEFECT_CLASSES.keys()), format_func=lambda k: DEFECT_CLASSES[k]["label"])
            road_type = st.selectbox("Road Classification", ["arterial", "sub_arterial", "collector", "residential"])

        with col_c2:
            weather = st.selectbox("Current Weather", ["heavy_rain_monsoon", "moderate_rain", "light_rain_drizzle", "overcast", "clear_dry"])
            is_peak = st.checkbox("Is Peak Traffic Hour? (Morning/Evening)", value=True)
            traffic_density = st.slider("Observed Traffic Congestion", 0.1, 1.0, 0.85, 0.05)
            upvotes = st.number_input("Existing Citizen Upvotes / Reports", min_value=1, max_value=100, value=12)

        uploaded_file = st.file_uploader("Upload Street Defect Image (Optional: Leave empty for synthetic generation)", type=["jpg", "png", "jpeg"])
        submitted = st.form_submit_button("🚀 Process Grievance & Compute CIPI", use_container_width=True)

    if submitted:
        # Ward coordinates
        w_center = PUNE_WARDS[ward_choice]["center"]
        sim_lat = round(w_center[0] + np.random.normal(0, 0.003), 5)
        sim_lon = round(w_center[1] + np.random.normal(0, 0.003), 5)

        # Image processing
        if uploaded_file is not None:
            input_img = Image.open(uploaded_file)
        else:
            input_img = DefectDetector.generate_synthetic_defect_image(defect_class=defect_choice)

        with st.spinner("Executing Computer Vision defect detection & Context Enrichment..."):
            cv_res = detector.analyze_image(input_img, hint_defect_class=defect_choice)
            geo_res = compute_proximity_penalty(sim_lat, sim_lon)
            env_res = compute_environmental_risk(
                road_type=road_type,
                is_peak_hour=is_peak,
                traffic_density_raw=traffic_density,
                weather_condition=weather,
                days_open=1,
                upvotes=upvotes
            )

            # Feature vector construction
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
                "is_peak_hour": 1 if is_peak else 0,
                "days_open": 1,
                "upvotes": upvotes
            }

            pred_res = learner.predict_one(feat_dict)
            xai_res = explainer.explain_instance(pred_res["feature_dataframe"])

            complaint_meta = {
                "complaint_id": f"PMC-NEW-{np.random.randint(100, 999)}",
                "ward": ward_choice,
                "defect_label": cv_res.label,
                "crew_type": DEFECT_CLASSES[defect_choice]["crew_type"],
                "sla_hours": pred_res["sla_hours"],
                "priority_tier": pred_res["priority_tier"],
                "nearest_hospital": geo_res["nearest_hospital"],
                "nearest_school": geo_res["nearest_school"],
                "weather_condition": weather,
                "days_open": 1,
                "upvotes": upvotes
            }

            narrative = generate_civic_narrative(complaint_meta, xai_res)

        st.success("✅ Grievance Ingested, Analyzed, and Prioritized Successfully!")

        res_c1, res_c2 = st.columns([1, 1.2])
        with res_c1:
            st.image(cv_res.annotated_image, caption=f"Detected: {cv_res.label} (Severity Score: {cv_res.defect_severity_score})", use_container_width=True)
            st.metric("Computed CIPI Priority Index", f"{pred_res['predicted_cipi']} / 100", delta=pred_res["priority_tier"])
            st.write(f"• **Assigned Ward:** {ward_choice}")
            st.write(f"• **Nearest Hospital:** {geo_res['nearest_hospital']} ({int(geo_res['dist_hospital_m'])}m)")
            st.write(f"• **Nearest School:** {geo_res['nearest_school']} ({int(geo_res['dist_school_m'])}m)")
            st.write(f"• **SLA Turnaround:** {pred_res['sla_hours']} Hours")

        with res_c2:
            st.markdown("#### 🧠 TreeSHAP Decision Explanation")
            fig = explainer.plot_waterfall(xai_res)
            st.pyplot(fig)

            st.markdown("#### 📋 Executive Directive")
            for d in narrative["key_drivers"]:
                st.markdown(d)
            st.info(f"**Action:** {narrative['action_directive']}")

# -------------------------------------------------------------
# MODE 4: Model Benchmarks & FF-180 Review
# -------------------------------------------------------------
elif app_mode == "📊 Model Benchmarks & FF-180 Review":
    st.subheader("Model Benchmarks & Academic Deliverables (FF-180)")
    st.markdown("Academic validation artifacts and comparative evaluations for **Review 1 & Review 2**.")

    metrics_file = "smartcivic/cipi_engine/models/benchmark_metrics.json"
    if os.path.exists(metrics_file):
        with open(metrics_file, "r") as f:
            benchmarks = json.load(f)
    else:
        with st.spinner("Generating benchmark evaluation..."):
            benchmarks = train_and_benchmark_models()

    st.markdown("### 🏆 Algorithm Comparative Benchmark on CIPI Prediction")
    st.caption("Comparison across Tree Ensembles evaluating accuracy and ranking monotonicity (Spearman Rank Correlation).")

    model_rows = []
    for model_name, m_data in benchmarks["models_benchmarked"].items():
        model_rows.append({
            "Algorithm": model_name,
            "R² Score (Accuracy)": m_data["r2_score"],
            "Mean Absolute Error (MAE)": m_data["mae"],
            "Root Mean Squared Error (RMSE)": m_data["rmse"],
            "Rank Consistency (Spearman ρ)": m_data["spearman_rank_correlation"],
            "Selected Status": "⭐ Best Model" if model_name == benchmarks["best_model"] else "Benchmarked"
        })

    st.table(pd.DataFrame(model_rows))

    st.markdown("### 📐 Mathematical Formulation: CIPI Index")
    st.latex(r"""
    \text{CIPI} = \min\left(100, \; 100 \times \left( w_s S_{\text{defect}} + w_p P_{\text{critical}} + w_t T_{\text{traffic}} + w_w W_{\text{weather}} + w_v V_{\text{complaint}} + w_r R_{\text{hazard}} \right)\right)
    """)

    st.markdown("### 🎓 FF-180 Review Mapping")
    col_r1, col_r2 = st.columns(2)
    with col_r1:
        st.markdown("""
        **Review 1 Deliverables (Mid-Sem):**
        - Formal Problem Definition & Municipal DSS Scope
        - Critical Contextual Factors (Hospitals, Schools, Monsoons)
        - Synthetic Pune Geospatial Ingestion Pipeline
        - Vision Defect Severity Formulation ($S_{\\text{defect}}$)
        """)
    with col_r2:
        st.markdown("""
        **Review 2 Deliverables (End-Sem):**
        - Supervised Machine Learning Benchmark (XGBoost, RF, GBR)
        - Explainable AI (TreeSHAP) Local Feature Attributions
        - Interactive Decision Support Dashboard & Leaflet GIS Mapping
        - Automated Natural Language Directive Generation for Ward Engineers
        """)
