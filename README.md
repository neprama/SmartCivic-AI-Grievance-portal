# SmartCivic AI: An Explainable Decision Support System for Municipal Infrastructure Maintenance

**Department of AIML — Semester V (AY 2026–2027)**  
**Group No. 15 | Guide: Prof. Pooja More**  
**Vishwakarma Institute of Technology (VIT), Pune**

---

## 🚀 How to Run the Project

### Option 1: React.js Frontend + FastAPI Backend (New Production Stack)
Open PowerShell or your terminal in this directory and run:
```powershell
python run_app.py
```
This automatically starts:
- 🚀 **FastAPI Backend Server**: `http://127.0.0.1:8000` (API Docs: `http://127.0.0.1:8000/docs`)
- ⚛️ **React.js Frontend (Vite)**: `http://localhost:5173`

Or run them individually:
* Backend: `python run_backend.py`
* Frontend: `cd frontend; npm run dev`

👉 Opens automatically in your browser at: **`http://localhost:5173`**

### Option 2: Streamlit Prototype Dashboard
If you prefer running the lightweight single-process Streamlit interface:
```powershell
python run_dashboard.py
```
👉 Accessible at: **`http://localhost:8501`**

---

## 🧭 Project Features & Navigation

When the dashboard opens, you can explore the following modules via the left sidebar:

1. **🗺️ Municipal Operations & Priority Map:**
   - Interactive GIS Map of Pune showing color-coded grievance severity pins (Critical = Red, High = Orange, Medium = Yellow, Low = Green).
   - Reference pins for critical public infrastructure (Sassoon Hospital, Deenanath Mangeshkar, Fergusson College, Pune Station, etc.).
   - Live Priority Dispatch Queue sorted dynamically by **CIPI (Civic Infrastructure Priority Index)**.
   - Filter complaints by Ward (Kothrud, Shivajinagar, Swargate, Viman Nagar, etc.), Defect Type, and Priority Tier.

2. **🔍 Complaint Inspector & XAI (SHAP):**
   - Deep-dive into individual grievances.
   - Computer Vision defect inspection with detected bounding boxes and physical severity score ($S_{\text{defect}}$).
   - **TreeSHAP Local Feature Attribution**: Waterfall chart explaining exactly how each parameter (hospital proximity, defect area, active monsoon weather) contributed to the priority score.
   - Automated executive justification and assigned maintenance crew directive.

3. **📸 File New Grievance (Simulator):**
   - Upload any real street defect photo or generate synthetic test defect images (Potholes, Open Manholes, Water Leaks, Garbage, Broken Footpaths).
   - Set location, road class, weather conditions, and citizen upvotes.
   - Run the complete end-to-end AI pipeline in real-time to compute the CIPI score and generate SHAP explanations.

4. **📊 Model Benchmarks & FF-180 Review:**
   - Algorithm benchmark table comparing **XGBoost**, **Random Forest**, and **Gradient Boosting** on $R^2$, MAE, RMSE, and Spearman Rank Correlation.
   - Complete mapping to **FF-180** Review 1 (Mid-Sem) and Review 2 (End-Sem) academic requirements.

---

## 📡 Pune Smart City IoT Dataset Integration (`data.zip`)
The project utilizes the **Pune Smart City Development Corporation Limited (PSCDCL)** IoT sensor telemetry dataset (`data.zip` containing `Pune_SmartCity_Test_Dataset.csv` with **103,205 rows**). The dataset is automatically extracted and ingested into the multimodal pipeline to ground complaints in empirical sensor readings from 10 major junctions in Pune:
- **Acoustic Noise (SOUND in dB):** Real traffic congestion and noise pollution.
- **Meteorological Sensors (HUMIDITY, AIR_PRESSURE):** Real monsoon weather indicators.
- **Exhaust Pollutants (NO2_MAX, CO_MAX, PM2.5, PM10):** Vehicular volume indicators.
- **Junction Geocoding:** Real latitude and longitude coordinates across Pune.

---

## 🧪 Running Automated Tests
To run the automated unit and pipeline tests:
```powershell
python -m unittest discover tests
```

---

## 📁 Repository Structure
```
c:/College work/TY/ERI/
├── FF_180__0 (1).docx                  # Institutional FF-180 document
├── README.md                           # Quick start and project overview
├── requirements.txt                    # Project dependencies
├── run_dashboard.py                    # Fast dashboard launcher
├── smartcivic/                         # Core system package
│   ├── config.py                       # Pune wards, critical POIs, weights
│   ├── data/                           # Dataset generator and samples
│   ├── vision/                         # Defect detector & CV pipeline
│   ├── context/                        # Geospatial & environmental fusion
│   ├── cipi_engine/                    # CIPI formula, ML trainer, predictor
│   ├── xai/                            # TreeSHAP explainer & narrative generator
│   └── dashboard/                      # Interactive Streamlit operations portal
├── docs/
│   └── FF_180_Completed_Report.md      # Full academic report for Guide sign-off
└── tests/                              # Unit & integration tests
```
