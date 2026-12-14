import React, { useState } from 'react';
import { Upload, Send, Sparkles, CheckCircle2, AlertCircle } from 'lucide-react';
import { analyzeGrievance } from '../../services/api';

export default function GrievanceSimulator({ wards, defectClasses, onGrievanceCreated }) {
  const [formData, setFormData] = useState({
    title: 'Severe open crater on arterial corridor',
    ward: 'Shivajinagar - Ghole Road',
    defect_class: 'pothole',
    road_type: 'arterial',
    weather_condition: 'heavy_rain_monsoon',
    is_peak_hour: true,
    traffic_density: 0.85,
    upvotes: 14,
    description: 'Deep road crater causing two-wheeler skids and severe traffic bottleneck.',
  });

  const [imageFile, setImageFile] = useState(null);
  const [imagePreview, setImagePreview] = useState(null);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);

  const handleImageChange = (e) => {
    if (e.target.files && e.target.files[0]) {
      const file = e.target.files[0];
      setImageFile(file);
      setImagePreview(URL.createObjectURL(file));
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    setResult(null);

    try {
      const data = new FormData();
      Object.entries(formData).forEach(([k, v]) => {
        data.append(k, v);
      });
      if (imageFile) {
        data.append('image', imageFile);
      }

      const res = await analyzeGrievance(data);
      setResult(res);
      if (onGrievanceCreated) {
        onGrievanceCreated(res);
      }
    } catch (err) {
      console.error(err);
      setError('Failed to analyze grievance. Please ensure backend is running.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ background: 'var(--bg-card)', borderRadius: '14px', border: '1px solid var(--border-color)', padding: '24px', marginTop: '24px' }}>
      <div style={{ marginBottom: '18px' }}>
        <h3 style={{ fontSize: '18px', fontWeight: 700, display: 'flex', alignItems: 'center', gap: '8px' }}>
          <Sparkles size={20} color="#06b6d4" />
          Real-Time Grievance Ingestion & Prioritization Sandbox
        </h3>
        <p style={{ fontSize: '13px', color: 'var(--text-muted)' }}>
          Simulate citizen defect reports with photo upload and contextual parameters to trigger the end-to-end CV + CIPI + SHAP pipeline.
        </p>
      </div>

      <form onSubmit={handleSubmit}>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: '16px', marginBottom: '18px' }}>
          {/* Col 1 */}
          <div>
            <label style={{ fontSize: '12px', fontWeight: 600, color: 'var(--text-secondary)', display: 'block', marginBottom: '6px' }}>
              Grievance Title / Landmark
            </label>
            <input
              type="text"
              value={formData.title}
              onChange={(e) => setFormData({ ...formData, title: e.target.value })}
              style={{ width: '100%' }}
              required
            />

            <label style={{ fontSize: '12px', fontWeight: 600, color: 'var(--text-secondary)', display: 'block', marginTop: '12px', marginBottom: '6px' }}>
              Municipal Ward
            </label>
            <select
              value={formData.ward}
              onChange={(e) => setFormData({ ...formData, ward: e.target.value })}
              style={{ width: '100%' }}
            >
              {wards &&
                Object.keys(wards).map((w) => (
                  <option key={w} value={w}>
                    {w} Ward
                  </option>
                ))}
            </select>

            <label style={{ fontSize: '12px', fontWeight: 600, color: 'var(--text-secondary)', display: 'block', marginTop: '12px', marginBottom: '6px' }}>
              Defect Category
            </label>
            <select
              value={formData.defect_class}
              onChange={(e) => setFormData({ ...formData, defect_class: e.target.value })}
              style={{ width: '100%' }}
            >
              {defectClasses &&
                Object.entries(defectClasses).map(([k, v]) => (
                  <option key={k} value={k}>
                    {v.label}
                  </option>
                ))}
            </select>
          </div>

          {/* Col 2 */}
          <div>
            <label style={{ fontSize: '12px', fontWeight: 600, color: 'var(--text-secondary)', display: 'block', marginBottom: '6px' }}>
              Road Classification
            </label>
            <select
              value={formData.road_type}
              onChange={(e) => setFormData({ ...formData, road_type: e.target.value })}
              style={{ width: '100%' }}
            >
              <option value="arterial">Arterial Road / Main Ring Road</option>
              <option value="sub_arterial">Sub-Arterial Commercial Corridor</option>
              <option value="collector">Collector Neighborhood Road</option>
              <option value="residential">Residential Colony Lane</option>
            </select>

            <label style={{ fontSize: '12px', fontWeight: 600, color: 'var(--text-secondary)', display: 'block', marginTop: '12px', marginBottom: '6px' }}>
              Weather Condition
            </label>
            <select
              value={formData.weather_condition}
              onChange={(e) => setFormData({ ...formData, weather_condition: e.target.value })}
              style={{ width: '100%' }}
            >
              <option value="heavy_rain_monsoon">Heavy Rain / Monsoon Downpour</option>
              <option value="moderate_rain">Moderate Rainfall</option>
              <option value="light_rain_drizzle">Light Drizzle</option>
              <option value="overcast">Overcast</option>
              <option value="clear_dry">Clear / Dry Weather</option>
            </select>

            <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginTop: '16px' }}>
              <input
                type="checkbox"
                id="is_peak_hour"
                checked={formData.is_peak_hour}
                onChange={(e) => setFormData({ ...formData, is_peak_hour: e.target.checked })}
                style={{ width: '18px', height: '18px' }}
              />
              <label htmlFor="is_peak_hour" style={{ fontSize: '13px', color: 'var(--text-primary)', cursor: 'pointer' }}>
                Peak Traffic Hours (Morning / Evening Rush)
              </label>
            </div>
          </div>

          {/* Col 3: Image Upload */}
          <div>
            <label style={{ fontSize: '12px', fontWeight: 600, color: 'var(--text-secondary)', display: 'block', marginBottom: '6px' }}>
              Upload Street Defect Image (Optional)
            </label>
            <div
              style={{
                border: '2px dashed var(--border-color)',
                borderRadius: '10px',
                padding: '20px',
                textAlign: 'center',
                background: '#0d1525',
                cursor: 'pointer',
              }}
              onClick={() => document.getElementById('defect-img-upload').click()}
            >
              <input
                id="defect-img-upload"
                type="file"
                accept="image/*"
                onChange={handleImageChange}
                style={{ display: 'none' }}
              />
              {imagePreview ? (
                <img src={imagePreview} alt="Preview" style={{ maxHeight: '120px', borderRadius: '6px', margin: '0 auto' }} />
              ) : (
                <>
                  <Upload size={24} color="var(--text-muted)" style={{ margin: '0 auto 6px' }} />
                  <div style={{ fontSize: '12px', color: 'var(--text-secondary)' }}>Click to upload street photo</div>
                  <div style={{ fontSize: '10px', color: 'var(--text-muted)' }}>Auto-generates synthetic pavement if omitted</div>
                </>
              )}
            </div>

            <div style={{ display: 'flex', gap: '10px', marginTop: '12px' }}>
              <div style={{ flex: 1 }}>
                <label style={{ fontSize: '11px', color: 'var(--text-muted)' }}>Traffic Congestion (0.1 - 1.0)</label>
                <input
                  type="number"
                  step="0.05"
                  min="0.1"
                  max="1.0"
                  value={formData.traffic_density}
                  onChange={(e) => setFormData({ ...formData, traffic_density: parseFloat(e.target.value) })}
                  style={{ width: '100%', padding: '6px 10px', fontSize: '12px' }}
                />
              </div>
              <div style={{ flex: 1 }}>
                <label style={{ fontSize: '11px', color: 'var(--text-muted)' }}>Citizen Upvotes</label>
                <input
                  type="number"
                  min="1"
                  max="100"
                  value={formData.upvotes}
                  onChange={(e) => setFormData({ ...formData, upvotes: parseInt(e.target.value) })}
                  style={{ width: '100%', padding: '6px 10px', fontSize: '12px' }}
                />
              </div>
            </div>
          </div>
        </div>

        {error && (
          <div style={{ background: 'rgba(239, 68, 68, 0.15)', color: '#f87171', padding: '10px 14px', borderRadius: '8px', marginBottom: '14px', fontSize: '13px', display: 'flex', alignItems: 'center', gap: '8px' }}>
            <AlertCircle size={16} /> {error}
          </div>
        )}

        <button
          type="submit"
          disabled={loading}
          style={{
            background: 'linear-gradient(135deg, #06b6d4 0%, #3b82f6 100%)',
            color: 'white',
            padding: '12px 24px',
            borderRadius: '8px',
            fontWeight: 800,
            fontSize: '14px',
            display: 'flex',
            alignItems: 'center',
            gap: '8px',
            boxShadow: '0 4px 14px rgba(6, 182, 212, 0.4)',
            opacity: loading ? 0.7 : 1,
          }}
        >
          <Send size={16} /> {loading ? 'Running Computer Vision & SHAP Prioritization...' : 'Process Grievance & Compute CIPI'}
        </button>
      </form>

      {/* Real-time Result Card */}
      {result && (
        <div
          style={{
            marginTop: '24px',
            padding: '18px',
            background: '#0d1525',
            borderRadius: '10px',
            border: `1px solid ${result.merged ? '#a855f7' : 'var(--border-color)'}`,
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', color: result.merged ? '#d8b4fe' : '#4ade80', fontWeight: 700, marginBottom: '10px' }}>
            <CheckCircle2 size={18} />
            {result.merged
              ? `Duplicate Report Merged Automatically (×${result.complaint.report_count} reports — Urgency ${result.previous_cipi} → ${result.complaint.cipi_score})!`
              : 'Grievance Ingested & Prioritized Successfully!'}
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: '14px' }}>
            <div>
              <div style={{ fontSize: '11px', color: 'var(--text-muted)' }}>Assigned Complaint ID</div>
              <div style={{ fontSize: '16px', fontWeight: 800, color: '#f1f5f9' }}>{result.complaint.complaint_id}</div>
            </div>
            <div>
              <div style={{ fontSize: '11px', color: 'var(--text-muted)' }}>Computed CIPI Priority</div>
              <div style={{ fontSize: '20px', fontWeight: 800, color: '#ef4444' }}>
                {result.complaint.cipi_score} · {result.complaint.priority_tier}
              </div>
            </div>
            <div>
              <div style={{ fontSize: '11px', color: 'var(--text-muted)' }}>Ward Jurisdiction</div>
              <div style={{ fontSize: '13px', fontWeight: 700, color: '#f1f5f9' }}>{result.complaint.ward}</div>
            </div>
          </div>

          <div style={{ marginTop: '12px', fontSize: '12px', color: 'var(--text-secondary)' }}>
            <strong>Executive Justification:</strong> {result.narrative?.action_directive}
          </div>
        </div>
      )}
    </div>
  );
}
