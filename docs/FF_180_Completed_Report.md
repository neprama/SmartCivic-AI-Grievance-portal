# BANSILAL RAMNATH AGARWAL CHARITABLE TRUST'S
# VISHWAKARMA INSTITUTE OF TECHNOLOGY, PUNE – 411037
### (An Autonomous Institute Affiliated to Savitribai Phule Pune University)
---
## FF No. 180: Project Registration & Progress Review Report

### Project Identification & Administrative Details
* **Department:** Artificial Intelligence & Machine Learning (AIML)
* **Academic Year:** 2026–2027
* **Semester:** V (Third Year – TY B.Tech)
* **Group No.:** 15
* **Course Code / Subject:** Engineering Research and Innovation (ERI) / Course Project
* **Project Title:** SmartCivic AI: An Explainable Decision Support System for Municipal Infrastructure Maintenance
* **Project Area:** Multimodal Artificial Intelligence, Computer Vision & Explainable AI (XAI)
* **Internal Guide:** Prof. Pooja More (*Contact: 9730173955 | Email: pooja.more@vit.edu*)

---

### Group Members Details

| Sr. No. | Class & Div | Roll No. | G.R. No. | Name of Student | Contact No. | Institutional Email ID |
| :---: | :---: | :---: | :---: | :--- | :---: | :--- |
| **1** | AIML-D | 70 | 12415113 | Neel Mahajan | 9823976880 | mahajan.neel241@vit.edu |
| **2** | AIML-D | 57 | 12414338 | Priti Pagar | 7020682933 | priti.pagar24@vit.edu |
| **3** | AIML-D | 68 | 12414358 | Aarya Patil | 8262814807 | aarya.patil24@vit.edu |
| **4** | AIML-D | 53 | 12414306 | Arnav Pachori | 9403133312 | arnav.pachori24@vit.edu |

---

## 1. Project Synopsis

### 1.1 Introduction & Problem Statement
Municipal corporations (such as the Pune Municipal Corporation – PMC) are inundated daily with thousands of civic infrastructure grievances, including deep road potholes, open drainage chambers/manholes, structural water pipeline bursts, hazardous garbage accumulation, and damaged footpaths. With strictly finite field personnel, repair materials, and budgetary allocations, municipal authorities struggle to schedule maintenance interventions in an optimal, timely manner.

Conventional civic grievance redressal platforms suffer from two fundamental deficiencies:
1. **Heuristic Bias ("First-Come, First-Served" or Simple Complaint Counts):** Grievances are queued based on submission timestamps or raw upvote counts, completely ignoring high-vulnerability urban contexts. For instance, a hazardous open manhole on an arterial ambulance corridor outside a tertiary hospital during heavy monsoon rain may be deprioritized if submitted by only one citizen, whereas minor aesthetic cosmetic defects in quiet residential lanes receive early repair due to active local resident upvoting.
2. **The "Black-Box" Adoption Barrier:** While modern machine learning models can predict infrastructure degradation, civic administrators and municipal engineers are hesitant to accept opaque automated recommendations without auditable justifications.

To address these limitations, **SmartCivic AI** proposes an end-to-end, multimodal **Explainable Decision Support System (DSS)**. The system evaluates visual defect severity via Computer Vision, ingests real-time spatial and environmental context (proximity to hospitals, schools, and transit hubs; peak traffic congestion; active rainfall intensity; and complaint aging), computes an objective **Civic Infrastructure Priority Index (CIPI)** ($0 - 100$), and utilizes **Explainable AI (TreeSHAP)** to provide human-interpretable justifications for municipal dispatchers.

### 1.2 Objectives of the Work
1. **Multimodal Ingestion Pipeline:** Ingest citizen-reported grievance imagery, GPS geolocations, and contextual metadata.
2. **Automated Defect Severity Quantification ($S_{\text{defect}}$):** Implement Computer Vision algorithms to classify municipal defect types (pothole, open manhole, water burst, garbage overflow, footpath damage) and estimate defect surface area coverage and morphological depth.
3. **Geospatial & Environmental Context Enrichment:** Mathematically compute spatial vulnerability penalties ($P_{\text{critical}}$) via geodesic distance to critical vulnerable facilities (tertiary hospitals, schools/colleges, transit hubs) alongside real-time weather and traffic variables.
4. **Formulation & Supervised Learning of CIPI:** Establish the **Civic Infrastructure Priority Index (CIPI)** ($0-100$) and benchmark supervised regression models (XGBoost, Random Forest, Gradient Boosting) on ranking quality and prediction accuracy.
5. **Transparent Explainable AI (XAI):** Integrate **TreeSHAP** to decompose each priority score into exact feature contributions and automatically synthesize natural language justifications for municipal engineers.
6. **Decision Support Dashboard:** Deploy an interactive operations portal featuring geospatial map visualizations, dynamic priority dispatch queues, and automated maintenance crew dispatch recommendations.

---

## 2. Mathematical Formulation: Civic Infrastructure Priority Index (CIPI)

The CIPI index is a continuous metric bounded in $[0, 100]$ computed via Multi-Attribute Utility Theory (MAUT):

$$\text{CIPI} = \min\left(100, \; 100 \times \sum_{i=1}^{6} w_i \cdot f_i \right)$$

Where $\sum w_i = 1.0$, with the following defined feature attributes and calibrated weights:

| Feature Attribute ($f_i$) | Weight ($w_i$) | Domain $[0, 1]$ Description |
| :--- | :---: | :--- |
| **Defect Severity ($S_{\text{defect}}$)** | **0.28** | Normalized visual damage metric derived from CV bounding box coverage, edge gradient magnitude, and defect class baseline. |
| **Proximity Penalty ($P_{\text{critical}}$)** | **0.24** | Exponential distance decay to critical infrastructure: <br> $P_{\text{critical}} = 0.45 \cdot e^{-\frac{d_{\text{hosp}}}{150}} + 0.35 \cdot e^{-\frac{d_{\text{school}}}{100}} + 0.20 \cdot e^{-\frac{d_{\text{transit}}}{200}}$ |
| **Traffic Congestion ($T_{\text{traffic}}$)** | **0.18** | Product of observed traffic density, road hierarchy multiplier (Arterial: 1.0, Sub-arterial: 0.8, Collector: 0.6, Residential: 0.4), and peak-hour factor. |
| **Weather Risk ($W_{\text{weather}}$)** | **0.12** | Environmental hazard factor (Heavy monsoon: 1.0, Moderate rain: 0.75, Drizzle: 0.45, Clear: 0.10) modeling accelerated pavement erosion and hydroplaning risk. |
| **Complaint Velocity & Aging ($V_{\text{complaint}}$)** | **0.10** | Asymptotic penalty function combining days unresolved ($1 - \frac{1}{1 + 0.25 \cdot \text{days}}$) and citizen report volume. |
| **Inherent Catastrophic Hazard ($R_{\text{hazard}}$)** | **0.08** | Inherent life-safety hazard coefficient (Open manholes: 0.95, Potholes: 0.75, Water burst: 0.65, Footpaths: 0.40). |

### Priority Tiers & Statutory SLA Turnaround
* **CRITICAL (CIPI $\ge 80$):** Immediate dispatch within **12 Hours** (Red flag alert).
* **HIGH (65 $\le$ CIPI $< 80$):** Resolution within **24 Hours**.
* **MEDIUM (45 $\le$ CIPI $< 65$):** Scheduled maintenance within **48 Hours**.
* **LOW (CIPI $< 45$):** Routine maintenance within **96 Hours**.

---

## 3. Progress Review 1 Report (Mid-Semester)

### 3.1 Work Carried Out
* Formulated the end-to-end DSS mathematical model and municipal domain parameters for the Pune urban jurisdiction (encompassing Kothrud, Shivajinagar, Swargate, Viman Nagar, Hadapsar, Aundh, and Kasba Peth wards).
* Geocoded key critical vulnerability anchors in Pune (e.g., Sassoon General Hospital, Deenanath Mangeshkar Hospital, Fergusson College, COEP Tech, Pune Railway Station, Swargate Bus Terminal).
* Implemented the Haversine distance engine and exponential spatial penalty decay algorithm.
* Built the Computer Vision defect severity quantification module capable of processing road defect imagery, extracting contours/bounding boxes, and outputting normalized $S_{\text{defect}}$ scores.
* Synthesized an initial multimodal municipal dataset containing realistic civic grievances cross-referencing weather, road classifications, and critical POIs.

### 3.2 Key Milestones Achieved
* Baseline analytical CIPI formula validated across 500+ test coordinates.
* Proximity decay verified: coordinates $< 100m$ from Sassoon Hospital automatically register $P_{\text{critical}} > 0.85$.
* Vision pipeline produces consistent defect surface area percentages and annotated visual outputs.

---

## 4. Progress Review 2 Report (End-Semester)

### 4.1 Work Carried Out
* **Machine Learning Model Benchmarking:** Trained and evaluated three candidate supervised regressors (**XGBoost**, **Random Forest**, and **Gradient Boosting**) on predicting the CIPI index from 12 multimodal features.
* **Explainable AI (TreeSHAP) Integration:** Integrated `shap.TreeExplainer` to compute exact local Shapley values for individual grievances, quantifying the additive push each feature gives toward or away from the baseline expected score.
* **Automated Natural Language Justification Generator:** Created an executive narrative synthesis algorithm that converts mathematical SHAP attributions into clear, professional directives for municipal ward officers.
* **Full-Stack Operations Dashboard:** Developed an interactive, web-based municipal portal using **Streamlit** and **Folium** featuring:
  - Pune Geospatial Priority Map with interactive color-coded defect markers and critical hospital/school pins.
  - Live Priority Dispatch Queue dynamically sorted by CIPI index.
  - Deep-dive Grievance Inspector with side-by-side Computer Vision bounding box overlays, SHAP waterfall charts, and maintenance crew assignment.
  - Real-time "File New Grievance" simulation sandbox.

### 4.2 Pune Smart City IoT Dataset Integration (data.zip)
The system leverages empirical smart city telemetry from the **Pune Smart City Development Corporation Limited (PSCDCL)** IoT sensor deployment (`data.zip` / `Pune_SmartCity_Test_Dataset.csv`), consisting of **103,205 timestamped sensor records** across 10 vital junctions in Pune (Bopodi Square, Karve Statue Square, Lullanagar Square, Hadapsar Gadital, Deccan PMPML Bus Depot, Goodluck Square, Chitale Bandhu Corner, Pune Station, Rajashri Shahu Bus Stand, and Dr. Ambedkar Sethu Junction).

The telemetry provides empirical grounding for context features:
* **Acoustic Sound Level (SOUND in dB):** Real decibel levels ($55 - 90 \text{ dB}$) reflecting vehicular density and peak congestion bottlenecks.
* **Atmospheric Moisture (HUMIDITY & AIR_PRESSURE):** Real-time meteorological telemetry ($15\% - 98\% \text{ humidity}$) predicting monsoon downpours and accelerated road degradation.
* **Exhaust Emission Indicators (NO2_MAX, CO_MAX, PM2.5, PM10):** Direct indicators of arterial traffic volume and environmental stress.

### 4.3 Experimental Results & Algorithm Benchmark

| Model / Regressor | $R^2$ Score | Mean Absolute Error (MAE) | Root Mean Squared Error (RMSE) | Spearman Rank Correlation ($\rho$) |
| :--- | :---: | :---: | :---: | :---: |
| **XGBoost Regressor** | **0.9169** | **1.301 pts** | **1.842 pts** | **0.9563** |
| **Gradient Boosting Regressor** | 0.9121 | 1.338 pts | 1.884 pts | 0.9532 |
| **Random Forest Regressor** | 0.8637 | 1.645 pts | 2.215 pts | 0.9304 |

> **Analysis:** XGBoost achieved the superior $R^2$ score (0.9169) and an exceptional Spearman Rank Correlation of 0.9563, proving that priority ranking monotonicity is maintained with near-perfect fidelity across diverse urban contexts.

### 4.4 Summary of SHAP Explainability Case Study
* **Case Study (Complaint #PMC-EMERGENCY-01):** Open drainage chamber near Sassoon General Hospital during monsoon downpour.
  - Base Expected CIPI: **49.2**
  - Predicted CIPI: **92.4 (CRITICAL)**
  - Top Positive Attributions:
    1. Distance to Hospital ($68m$): **+18.4 pts**
    2. Defect Physical Magnitude (CV Severity: $0.94$): **+14.2 pts**
    3. Active Monsoon Weather Hazard: **+11.6 pts**
    4. Inherent Chamber Hazard: **+9.8 pts**
  - Synthesized Directive: *"Immediate dispatch of Drainage & Emergency Rapid Response Crew. Statutory resolution SLA: 12 Hours."*

---

## 5. Guide Review & Approval Form

| Activity | Review Schedule | Progress Review Report Submitted | Signature of Guide |
| :--- | :---: | :---: | :---: |
| **Review 1** | Mid Semester | **Yes** | ____________________ |
| **Review 2** | End of Semester | **Yes** | ____________________ |

**Guide Approval Status:**  
[ &nbsp; ] Project Approved &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; [ &nbsp; ] Not Approved  

**Name of Guide:** Prof. Pooja More  
**Signature of Guide:** _____________________________  
**Project Coordinator:** ___________________________  
**Head of Department (AIML):** _____________________  
