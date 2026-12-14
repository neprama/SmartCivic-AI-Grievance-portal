import React, { useState, useEffect } from 'react';
import {
  Camera,
  Send,
  CheckCircle,
  ShieldCheck,
  Heart,
  Search,
  AlertCircle,
  Copy,
  Check,
  FileText,
} from 'lucide-react';
import { analyzeGrievance, getComplaintDetail, getMyComplaints } from '../../services/api';
import StatusTimeline from '../shared/StatusTimeline';
import { getStatusMeta } from '../../utils/statusStyles';

export default function CitizenDashboard({ user, wards, defectClasses, kpis, onGrievanceSubmitted }) {
  const resolveDefaultWard = () => {
    if (user?.ward && wards && wards[user.ward]) return user.ward;
    if (wards && Object.keys(wards).length > 0) {
      return wards['Shivajinagar - Ghole Road'] ? 'Shivajinagar - Ghole Road' : Object.keys(wards)[0];
    }
    return 'Shivajinagar - Ghole Road';
  };

  const [ward, setWard] = useState(resolveDefaultWard);
  const [defectClass, setDefectClass] = useState('pothole');
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [latitude, setLatitude] = useState('');
  const [longitude, setLongitude] = useState('');
  const [imageFile, setImageFile] = useState(null);
  const [preview, setPreview] = useState(null);
  const [submittedResult, setSubmittedResult] = useState(null);
  const [submitError, setSubmitError] = useState(null);
  const [loading, setLoading] = useState(false);

  // Logged-in citizen's own complaints
  const [myComplaints, setMyComplaints] = useState([]);
  const [myLoading, setMyLoading] = useState(false);

  // Track My Complaint ID state
  const [trackInput, setTrackInput] = useState('');
  const [trackedDetail, setTrackedDetail] = useState(null);
  const [trackLoading, setTrackLoading] = useState(false);
  const [trackError, setTrackError] = useState(null);
  const [copiedId, setCopiedId] = useState(false);

  const loadMyComplaints = async () => {
    setMyLoading(true);
    try {
      const res = await getMyComplaints({ limit: 50 });
      setMyComplaints(res.complaints || []);
    } catch (err) {
      console.error('Failed to load citizen complaints:', err);
    } finally {
      setMyLoading(false);
    }
  };

  useEffect(() => {
    loadMyComplaints();
  }, [user?.id, user?.email]);

  const handleFileChange = (e) => {
    if (e.target.files && e.target.files[0]) {
      const file = e.target.files[0];
      setImageFile(file);
      setPreview(URL.createObjectURL(file));
    }
  };

  const handleTrackLookup = async (idOverride) => {
    const targetId = (typeof idOverride === 'string' ? idOverride : trackInput).trim();
    if (!targetId) {
      setTrackError('Please enter a Complaint ID (e.g. PMC-LIVE-0001 or PMC-2026-0001).');
      return;
    }

    setTrackInput(targetId);
    setTrackLoading(true);
    setTrackError(null);
    try {
      const detail = await getComplaintDetail(targetId);
      setTrackedDetail(detail);
    } catch (err) {
      setTrackedDetail(null);
      if (err.response?.status === 404) {
        setTrackError(`No complaint found with ID "${targetId}". Please check the reference and try again.`);
      } else {
        setTrackError('Unable to reach backend tracker service. Please verify the API is running.');
      }
    } finally {
      setTrackLoading(false);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setSubmitError(null);

    try {
      const formData = new FormData();
      formData.append('title', title || `Citizen Report: ${defectClass}`);
      formData.append('ward', ward);
      formData.append('defect_class', defectClass);
      formData.append('road_type', 'arterial');
      formData.append('weather_condition', 'moderate_rain');
      formData.append('is_peak_hour', true);
      formData.append('traffic_density', 0.8);
      formData.append('upvotes', 1);
      formData.append('description', description);
      if (latitude.trim() && longitude.trim()) {
        formData.append('latitude', latitude.trim());
        formData.append('longitude', longitude.trim());
      }
      if (imageFile) {
        formData.append('image', imageFile);
      }

      const res = await analyzeGrievance(formData);
      setSubmittedResult(res);
      setMyComplaints((prev) => {
        const exists = prev.some((c) => c.complaint_id === res.complaint.complaint_id);
        return exists
          ? prev.map((c) => (c.complaint_id === res.complaint.complaint_id ? res.complaint : c))
          : [res.complaint, ...prev];
      });
      setTrackInput(res.complaint.complaint_id);
      setTrackedDetail({
        complaint: res.complaint,
        annotated_image: res.annotated_image,
        original_image: res.original_image,
        has_real_photo: res.has_real_photo,
      });
      setTrackError(null);

      setTitle('');
      setDescription('');
      setImageFile(null);
      setPreview(null);

      if (onGrievanceSubmitted) {
        onGrievanceSubmitted(res, true);
      }
    } catch (err) {
      console.error(err);
      setSubmitError(err.response?.data?.detail || 'Error submitting report. Please check if the backend API is active.');
    } finally {
      setLoading(false);
    }
  };

  const copyTicketId = (id) => {
    if (!id || !navigator.clipboard) return;
    navigator.clipboard.writeText(id);
    setCopiedId(true);
    setTimeout(() => setCopiedId(false), 1800);
  };

  const trackedStatusMeta = trackedDetail?.complaint ? getStatusMeta(trackedDetail.complaint.status) : null;

  return (
    <div style={{ maxWidth: '1080px', margin: '0 auto', paddingBottom: '40px' }}>
      {/* Welcome Banner */}
      <div
        style={{
          background: 'linear-gradient(135deg, #1e293b 0%, #0f172a 100%)',
          padding: '26px 28px',
          borderRadius: '16px',
          border: '1px solid var(--border-color)',
          marginBottom: '24px',
          boxShadow: '0 8px 24px rgba(0,0,0,0.3)',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '10px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', color: '#06b6d4', fontWeight: 700, fontSize: '13px' }}>
            <Heart size={16} fill="#06b6d4" /> Pune Citizen Grievance Portal
          </div>
          {user && (
            <div style={{ fontSize: '12px', color: '#cbd5e1' }}>
              Signed in as <strong style={{ color: '#38bdf8' }}>{user.name}</strong> ({user.email})
            </div>
          )}
        </div>
        <h2 style={{ fontSize: '24px', fontWeight: 800, marginTop: '6px', color: '#f1f5f9' }}>
          Report a Municipal Defect or Track Your Complaint
        </h2>
        <p style={{ color: 'var(--text-secondary)', fontSize: '14px', marginTop: '6px' }}>
          Upload real street photos to get an instant Computer Vision severity score and a permanent Ticket ID to track repair progress from Open to Fixed.
        </p>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(340px, 1fr))', gap: '24px' }}>
        {/* Left Column: Report Form */}
        <div style={{ background: 'var(--bg-card)', padding: '24px', borderRadius: '14px', border: '1px solid var(--border-color)' }}>
          <h3 style={{ fontSize: '16px', fontWeight: 700, marginBottom: '16px', display: 'flex', alignItems: 'center', gap: '8px' }}>
            <Camera size={18} color="#06b6d4" />
            File a New Issue
          </h3>

          <form onSubmit={handleSubmit}>
            <label style={{ fontSize: '12px', fontWeight: 600, color: 'var(--text-secondary)', display: 'block', marginBottom: '6px' }}>
              Where is the defect located? (Ward)
            </label>
            <select value={ward} onChange={(e) => setWard(e.target.value)} style={{ width: '100%', marginBottom: '14px' }}>
              {wards &&
                Object.keys(wards).map((w) => (
                  <option key={w} value={w}>
                    {w} Ward
                  </option>
                ))}
            </select>

            <label style={{ fontSize: '12px', fontWeight: 600, color: 'var(--text-secondary)', display: 'block', marginBottom: '6px' }}>
              What type of issue is it?
            </label>
            <select value={defectClass} onChange={(e) => setDefectClass(e.target.value)} style={{ width: '100%', marginBottom: '14px' }}>
              {defectClasses &&
                Object.entries(defectClasses).map(([k, v]) => (
                  <option key={k} value={k}>
                    {v.label}
                  </option>
                ))}
            </select>

            <label style={{ fontSize: '12px', fontWeight: 600, color: 'var(--text-secondary)', display: 'block', marginBottom: '6px' }}>
              Location Details / Landmark
            </label>
            <input
              type="text"
              placeholder="e.g. Near Sassoon Hospital Gate No. 2, Station Road"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              style={{ width: '100%', marginBottom: '14px' }}
              required
            />

            <label style={{ fontSize: '12px', fontWeight: 600, color: 'var(--text-secondary)', display: 'block', marginBottom: '6px' }}>
              Upload Photo of Defect
            </label>
            <div
              style={{
                border: '2px dashed var(--border-color)',
                borderRadius: '8px',
                padding: '16px',
                textAlign: 'center',
                background: '#0d1525',
                cursor: 'pointer',
                marginBottom: '14px',
              }}
              onClick={() => document.getElementById('citizen-upload').click()}
            >
              <input id="citizen-upload" type="file" accept="image/*" onChange={handleFileChange} style={{ display: 'none' }} />
              {preview ? (
                <img src={preview} alt="Defect" style={{ maxHeight: '120px', borderRadius: '6px', margin: '0 auto' }} />
              ) : (
                <div style={{ color: 'var(--text-secondary)', fontSize: '12px' }}>
                  <Camera size={22} color="var(--text-muted)" style={{ margin: '0 auto 6px' }} />
                  Tap to take or upload a real photo (saved permanently)
                </div>
              )}
            </div>

            <label style={{ fontSize: '12px', fontWeight: 600, color: 'var(--text-secondary)', display: 'block', marginBottom: '6px' }}>
              Description / Notes (Optional)
            </label>
            <textarea
              rows={2}
              placeholder="Describe danger or size..."
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              style={{ width: '100%', marginBottom: '12px' }}
            />

            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '8px', marginBottom: '16px' }}>
              <div>
                <label style={{ fontSize: '11px', color: 'var(--text-muted)', display: 'block', marginBottom: '4px' }}>
                  Latitude (Optional GPS)
                </label>
                <input
                  type="number"
                  step="any"
                  placeholder="e.g. 18.5314"
                  value={latitude}
                  onChange={(e) => setLatitude(e.target.value)}
                  style={{ width: '100%', fontSize: '12px', padding: '7px 10px' }}
                />
              </div>
              <div>
                <label style={{ fontSize: '11px', color: 'var(--text-muted)', display: 'block', marginBottom: '4px' }}>
                  Longitude (Optional GPS)
                </label>
                <input
                  type="number"
                  step="any"
                  placeholder="e.g. 73.8446"
                  value={longitude}
                  onChange={(e) => setLongitude(e.target.value)}
                  style={{ width: '100%', fontSize: '12px', padding: '7px 10px' }}
                />
              </div>
            </div>

            {submitError && (
              <div style={{ background: 'rgba(239, 68, 68, 0.15)', color: '#f87171', padding: '10px 12px', borderRadius: '8px', marginBottom: '14px', fontSize: '12px', display: 'flex', alignItems: 'center', gap: '8px' }}>
                <AlertCircle size={15} /> {submitError}
              </div>
            )}

            <button
              type="submit"
              disabled={loading}
              style={{
                width: '100%',
                background: 'linear-gradient(135deg, #06b6d4 0%, #3b82f6 100%)',
                color: 'white',
                padding: '12px',
                borderRadius: '8px',
                fontWeight: 800,
                fontSize: '14px',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                gap: '8px',
                opacity: loading ? 0.7 : 1,
              }}
            >
              <Send size={16} /> {loading ? 'Saving Photo & Analyzing with CV...' : 'Submit Grievance to Municipal Corp'}
            </button>
          </form>

          {submittedResult?.complaint && (
            <div
              style={{
                marginTop: '16px',
                background: submittedResult.merged ? 'rgba(168, 85, 247, 0.10)' : 'rgba(6, 182, 212, 0.08)',
                border: `1px solid ${submittedResult.merged ? '#a855f7' : '#06b6d4'}`,
                borderRadius: '10px',
                padding: '14px 16px',
              }}
            >
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: '8px' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '6px', color: submittedResult.merged ? '#d8b4fe' : '#06b6d4', fontWeight: 700, fontSize: '13px' }}>
                  <CheckCircle size={16} />
                  {submittedResult.merged ? 'Duplicate Merged! Ticket ID:' : 'Saved! Your Ticket ID:'}
                </div>
                <button
                  type="button"
                  onClick={() => copyTicketId(submittedResult.complaint.complaint_id)}
                  style={{
                    display: 'inline-flex',
                    alignItems: 'center',
                    gap: '4px',
                    padding: '4px 8px',
                    fontSize: '11px',
                    fontWeight: 700,
                    background: 'rgba(255,255,255,0.08)',
                    color: '#f1f5f9',
                    borderRadius: '6px',
                  }}
                >
                  {copiedId ? <Check size={12} color="#4ade80" /> : <Copy size={12} />}
                  {submittedResult.complaint.complaint_id}
                </button>
              </div>
              <div style={{ fontSize: '11px', color: 'var(--text-secondary)', marginTop: '6px', lineHeight: 1.5 }}>
                {submittedResult.merged ? (
                  <>
                    An active report already existed at this location. Merged into{' '}
                    <strong>{submittedResult.complaint.complaint_id}</strong> (×{submittedResult.complaint.report_count} reports) and boosted CIPI urgency{' '}
                    <strong>{submittedResult.previous_cipi} → {submittedResult.complaint.cipi_score}</strong> ({submittedResult.complaint.priority_tier}) — no duplicate pin created.
                  </>
                ) : (
                  <>
                    CIPI Urgency: <strong>{submittedResult.complaint.cipi_score}</strong> ({submittedResult.complaint.priority_tier}) · Status loaded in the tracker →
                  </>
                )}
              </div>
            </div>
          )}
        </div>

        {/* Right Column: My Complaints, Track My Complaint ID + Live Stats */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
          {/* My Submitted Complaints Card */}
          <div style={{ background: 'var(--bg-card)', padding: '20px 24px', borderRadius: '14px', border: '1px solid var(--border-color)' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '10px' }}>
              <h3 style={{ fontSize: '15px', fontWeight: 700, display: 'flex', alignItems: 'center', gap: '8px' }}>
                <FileText size={16} color="#06b6d4" />
                My Submitted Complaints ({myComplaints.length})
              </h3>
              <button
                type="button"
                onClick={loadMyComplaints}
                style={{ fontSize: '11px', color: '#38bdf8', background: 'transparent', fontWeight: 600 }}
              >
                Refresh
              </button>
            </div>

            {myLoading ? (
              <div style={{ fontSize: '12px', color: 'var(--text-muted)' }}>Loading your complaints...</div>
            ) : myComplaints.length === 0 ? (
              <div style={{ fontSize: '12px', color: 'var(--text-muted)' }}>
                You haven&apos;t submitted any grievances under this account yet. File an issue on the left to track it here.
              </div>
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', maxHeight: '175px', overflowY: 'auto' }}>
                {myComplaints.map((item) => {
                  const meta = getStatusMeta(item.status);
                  return (
                    <div
                      key={item.complaint_id}
                      onClick={() => handleTrackLookup(item.complaint_id)}
                      style={{
                        display: 'flex',
                        justifyContent: 'space-between',
                        alignItems: 'center',
                        gap: '10px',
                        padding: '8px 12px',
                        background: '#0d1525',
                        borderRadius: '8px',
                        border: '1px solid var(--border-color)',
                        cursor: 'pointer',
                      }}
                    >
                      <div>
                        <div style={{ fontSize: '12px', fontWeight: 700, color: '#f1f5f9' }}>
                          {item.complaint_id} · {item.defect_label}
                        </div>
                        <div style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
                          {item.ward} · CIPI {item.cipi_score}
                          {(item.report_count || 1) > 1 ? ` · ×${item.report_count} reports` : ''}
                        </div>
                      </div>
                      <span
                        style={{
                          background: meta.bg,
                          color: meta.color,
                          border: `1px solid ${meta.border}`,
                          padding: '2px 8px',
                          borderRadius: '999px',
                          fontSize: '10px',
                          fontWeight: 700,
                          whiteSpace: 'nowrap',
                        }}
                      >
                        {meta.label}
                      </span>
                    </div>
                  );
                })}
              </div>
            )}
          </div>

          {/* Track My Complaint ID Box */}
          <div style={{ background: 'var(--bg-card)', padding: '24px', borderRadius: '14px', border: '1px solid var(--border-color)' }}>
            <h3 style={{ fontSize: '16px', fontWeight: 700, marginBottom: '6px', display: 'flex', alignItems: 'center', gap: '8px' }}>
              <Search size={18} color="#06b6d4" />
              Track My Complaint ID
            </h3>
            <p style={{ fontSize: '12px', color: 'var(--text-muted)', marginBottom: '14px' }}>
              Enter your ticket ID to check whether the grievance still stands (Open) or has been Resolved.
            </p>

            <form
              onSubmit={(e) => {
                e.preventDefault();
                handleTrackLookup();
              }}
              style={{ display: 'flex', gap: '8px', marginBottom: '10px' }}
            >
              <input
                type="text"
                placeholder="e.g. PMC-LIVE-0001 or PMC-2026-0001"
                value={trackInput}
                onChange={(e) => setTrackInput(e.target.value)}
                style={{ flex: 1, fontSize: '13px' }}
              />
              <button
                type="submit"
                disabled={trackLoading}
                style={{
                  padding: '0 16px',
                  borderRadius: '8px',
                  background: '#06b6d4',
                  color: 'black',
                  fontWeight: 800,
                  fontSize: '13px',
                  whiteSpace: 'nowrap',
                }}
              >
                {trackLoading ? 'Checking...' : 'Track Status'}
              </button>
            </form>

            <div style={{ display: 'flex', gap: '8px', alignItems: 'center', flexWrap: 'wrap', marginBottom: '14px' }}>
              <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>Quick try:</span>
              {['PMC-2026-0001', 'PMC-2026-0005'].map((sampleId) => (
                <button
                  key={sampleId}
                  type="button"
                  onClick={() => handleTrackLookup(sampleId)}
                  style={{
                    fontSize: '11px',
                    padding: '2px 8px',
                    borderRadius: '999px',
                    background: 'rgba(255,255,255,0.06)',
                    color: '#38bdf8',
                    fontWeight: 600,
                  }}
                >
                  {sampleId}
                </button>
              ))}
            </div>

            {trackError && (
              <div style={{ background: 'rgba(239, 68, 68, 0.14)', color: '#f87171', padding: '10px 12px', borderRadius: '8px', fontSize: '12px', display: 'flex', alignItems: 'center', gap: '8px' }}>
                <AlertCircle size={15} /> {trackError}
              </div>
            )}

            {trackedDetail?.complaint && (
              <div style={{ background: '#0d1525', border: '1px solid var(--border-color)', borderRadius: '10px', padding: '16px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: '10px', marginBottom: '12px' }}>
                  <div>
                    <div style={{ fontSize: '15px', fontWeight: 800, color: '#f1f5f9' }}>
                      {trackedDetail.complaint.complaint_id}
                    </div>
                    <div style={{ fontSize: '12px', color: 'var(--text-secondary)' }}>
                      {trackedDetail.complaint.defect_label} · {trackedDetail.complaint.ward}
                    </div>
                  </div>
                  <span
                    style={{
                      background: trackedStatusMeta.bg,
                      color: trackedStatusMeta.color,
                      border: `1px solid ${trackedStatusMeta.border}`,
                      padding: '4px 10px',
                      borderRadius: '999px',
                      fontSize: '11px',
                      fontWeight: 800,
                    }}
                  >
                    {trackedStatusMeta.label}
                  </span>
                </div>

                <StatusTimeline complaint={trackedDetail.complaint} compact />

                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '10px', marginTop: '12px', fontSize: '12px' }}>
                  <div style={{ background: 'rgba(255,255,255,0.03)', padding: '8px 10px', borderRadius: '6px' }}>
                    <div style={{ fontSize: '10px', color: 'var(--text-muted)' }}>Priority Score</div>
                    <div style={{ fontWeight: 700, color: '#f1f5f9' }}>
                      CIPI {trackedDetail.complaint.cipi_score} ({trackedDetail.complaint.priority_tier})
                    </div>
                  </div>
                  <div style={{ background: 'rgba(255,255,255,0.03)', padding: '8px 10px', borderRadius: '6px' }}>
                    <div style={{ fontSize: '10px', color: 'var(--text-muted)' }}>Grievance Standing</div>
                    <div style={{ fontWeight: 700, color: trackedStatusMeta.color }}>
                      {trackedStatusMeta.label}
                    </div>
                  </div>
                </div>

                {trackedDetail.annotated_image && (
                  <div style={{ marginTop: '12px' }}>
                    <div style={{ fontSize: '11px', color: 'var(--text-muted)', marginBottom: '6px' }}>
                      {trackedDetail.has_real_photo ? '📷 Uploaded Defect Photo (CV Assessed)' : '🧪 Inspection Preview'}
                    </div>
                    <img
                      src={trackedDetail.annotated_image}
                      alt="Tracked Defect"
                      style={{ width: '100%', maxHeight: '160px', objectFit: 'cover', borderRadius: '8px', border: '1px solid var(--border-color)' }}
                    />
                  </div>
                )}
              </div>
            )}

            {!trackedDetail && !trackError && (
              <div style={{ padding: '14px', background: '#0d1525', borderRadius: '10px', border: '1px solid var(--border-color)' }}>
                <h4 style={{ fontSize: '13px', fontWeight: 700, marginBottom: '8px', display: 'flex', alignItems: 'center', gap: '6px' }}>
                  <ShieldCheck size={15} color="#10b981" />
                  How SmartCivic Prioritization Works
                </h4>
                <ul style={{ fontSize: '12px', color: 'var(--text-muted)', paddingLeft: '18px', lineHeight: 1.6 }}>
                  <li>Measures actual physical defect severity via Computer Vision.</li>
                  <li>Weights proximity to hospitals, schools, and transit hubs.</li>
                  <li>Tracks every complaint live between Open (Still Stands) and Resolved.</li>
                </ul>
              </div>
            )}
          </div>

          {/* Live Municipal Progress Stats */}
          <div style={{ background: 'var(--bg-card)', padding: '18px 20px', borderRadius: '14px', border: '1px solid var(--border-color)', display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '12px' }}>
            <div>
              <div style={{ fontSize: '11px', color: 'var(--text-muted)' }}>Open (Still Stands)</div>
              <div style={{ fontSize: '20px', fontWeight: 800, color: '#fbbf24', marginTop: '2px' }}>
                {kpis?.open_count ?? 0}
              </div>
            </div>
            <div>
              <div style={{ fontSize: '11px', color: 'var(--text-muted)' }}>Issues Resolved</div>
              <div style={{ fontSize: '20px', fontWeight: 800, color: '#10b981', marginTop: '2px' }}>
                {kpis?.fixed_count ?? 0}
              </div>
            </div>
            <div>
              <div style={{ fontSize: '11px', color: 'var(--text-muted)' }}>Resolution Rate</div>
              <div style={{ fontSize: '20px', fontWeight: 800, color: '#f1f5f9', marginTop: '2px' }}>
                {kpis?.resolution_rate ?? 0}%
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
