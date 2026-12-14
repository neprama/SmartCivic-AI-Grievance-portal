import React, { useState, useEffect } from 'react';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  Cell,
  ReferenceLine,
} from 'recharts';
import {
  ShieldAlert,
  CheckCircle2,
  Volume2,
  Droplets,
  Wind,
  Layers,
  RotateCcw,
  Camera,
  AlertTriangle,
  Trash2,
  Maximize2,
  X,
} from 'lucide-react';
import StatusTimeline from '../shared/StatusTimeline';
import { getStatusMeta } from '../../utils/statusStyles';

export default function ComplaintInspector({
  detail,
  loading,
  statusUpdating = false,
  onUpdateStatus,
  onDeleteComplaint,
  onDeletePhoto,
}) {
  const [imageMode, setImageMode] = useState('both'); // 'both' | 'original' | 'annotated'
  const [zoomedPhoto, setZoomedPhoto] = useState(null);
  const [notes, setNotes] = useState('');
  const [confirmDelete, setConfirmDelete] = useState(false);

  useEffect(() => {
    setImageMode(detail?.has_real_photo && detail?.original_image ? 'both' : 'annotated');
    setZoomedPhoto(null);
    setNotes('');
    setConfirmDelete(false);
  }, [detail?.complaint?.complaint_id, detail?.has_real_photo, detail?.original_image]);

  if (loading) {
    return (
      <div
        style={{
          background: 'var(--bg-card)',
          borderRadius: '14px',
          border: '1px solid var(--border-color)',
          padding: '40px',
          textAlign: 'center',
          color: 'var(--text-muted)',
          marginTop: '24px',
        }}
      >
        Loading grievance inspection and TreeSHAP explainability matrix...
      </div>
    );
  }

  if (!detail) {
    return (
      <div
        style={{
          background: 'var(--bg-card)',
          borderRadius: '14px',
          border: '1px solid var(--border-color)',
          padding: '40px',
          textAlign: 'center',
          color: 'var(--text-muted)',
          marginTop: '24px',
        }}
      >
        Select a grievance from the map or queue to inspect Computer Vision metrics & SHAP attributions.
      </div>
    );
  }

  const { complaint, annotated_image, original_image, has_real_photo, photo_check, cv_metrics, xai_explanation, narrative } = detail;
  const currentStatus = (complaint.status || 'OPEN').toUpperCase();
  const statusMeta = getStatusMeta(currentStatus);

  // Prepare SHAP chart data
  const chartData = (xai_explanation?.attributions || []).slice(0, 6).map((a) => ({
    name: a.label.length > 25 ? a.label.substring(0, 23) + '...' : a.label,
    impact: a.shap_impact,
    value: a.actual_value,
    direction: a.direction,
  }));

  const getTierColor = (tier) => {
    switch (tier) {
      case 'CRITICAL':
        return '#ef4444';
      case 'HIGH':
        return '#f97316';
      case 'MEDIUM':
        return '#eab308';
      case 'LOW':
      default:
        return '#22c55e';
    }
  };

  const tierColor = getTierColor(complaint.priority_tier);
  const hasRealAndOriginal = Boolean(has_real_photo && original_image);
  const displayedImage = imageMode === 'original' && original_image ? original_image : annotated_image;

  const triggerStatus = (nextStatus) => {
    if (!onUpdateStatus) return;
    onUpdateStatus(complaint.complaint_id, nextStatus, notes);
    setNotes('');
  };

  return (
    <div
      style={{
        background: 'var(--bg-card)',
        borderRadius: '14px',
        border: `1px solid ${tierColor}`,
        boxShadow: '0 8px 30px rgba(0,0,0,0.35)',
        padding: '20px 24px',
        marginTop: '24px',
      }}
    >
      {/* Top Banner */}
      <div
        style={{
          background: 'rgba(255,255,255,0.02)',
          borderLeft: `5px solid ${tierColor}`,
          padding: '14px 18px',
          borderRadius: '8px',
          marginBottom: '20px',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          flexWrap: 'wrap',
          gap: '12px',
        }}
      >
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap' }}>
            <span
              style={{
                background: tierColor,
                color: 'black',
                fontWeight: 800,
                fontSize: '11px',
                padding: '2px 8px',
                borderRadius: '4px',
              }}
            >
              {complaint.priority_tier} PRIORITY
            </span>
            <span
              style={{
                background: statusMeta.bg,
                color: statusMeta.color,
                border: `1px solid ${statusMeta.border}`,
                fontWeight: 800,
                fontSize: '11px',
                padding: '2px 10px',
                borderRadius: '999px',
              }}
            >
              STATUS: {statusMeta.label.toUpperCase()}
            </span>
            <span style={{ fontSize: '14px', fontWeight: 700, color: '#f1f5f9' }}>
              {complaint.complaint_id}: {complaint.defect_label}
            </span>
            {(complaint.report_count || 1) > 1 && (
              <span
                style={{
                  background: 'rgba(168, 85, 247, 0.18)',
                  color: '#d8b4fe',
                  border: '1px solid rgba(168, 85, 247, 0.45)',
                  fontWeight: 800,
                  fontSize: '11px',
                  padding: '2px 10px',
                  borderRadius: '999px',
                }}
              >
                MERGED ×{complaint.report_count} REPORTS
              </span>
            )}
          </div>
          <div style={{ fontSize: '12px', color: 'var(--text-secondary)', marginTop: '4px' }}>
            📍 {complaint.ward} Ward · {complaint.junction_name || 'Corridor'} · Road: {complaint.road_type} · Weather: {complaint.weather_condition?.replace('_', ' ')}
          </div>
        </div>

        <div style={{ textAlign: 'right' }}>
          <div style={{ fontSize: '11px', color: 'var(--text-muted)' }}>CIPI Score</div>
          <div style={{ fontSize: '28px', fontWeight: 800, color: tierColor }}>
            {complaint.cipi_score} <span style={{ fontSize: '14px', color: 'var(--text-muted)' }}>/ 100</span>
          </div>
        </div>
      </div>

      {/* Grid: Left CV & IoT | Right SHAP, Lifecycle & Directive */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(360px, 1fr))', gap: '24px' }}>
        {/* Left Column: Vision & Telemetry */}
        <div>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '10px', flexWrap: 'wrap', gap: '8px' }}>
            <h4 style={{ fontSize: '14px', fontWeight: 700, display: 'flex', alignItems: 'center', gap: '6px' }}>
              <Layers size={16} color="#06b6d4" />
              Computer Vision Defect Inspection
            </h4>

            <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
              <span
                style={{
                  fontSize: '10px',
                  fontWeight: 700,
                  padding: '2px 8px',
                  borderRadius: '999px',
                  background: has_real_photo ? 'rgba(16, 185, 129, 0.16)' : 'rgba(148, 163, 184, 0.15)',
                  color: has_real_photo ? '#4ade80' : '#94a3b8',
                  border: `1px solid ${has_real_photo ? 'rgba(16, 185, 129, 0.4)' : 'rgba(148, 163, 184, 0.3)'}`,
                  display: 'inline-flex',
                  alignItems: 'center',
                  gap: '4px',
                }}
              >
                <Camera size={11} />
                {has_real_photo ? 'Saved Citizen Photo' : 'Synthetic Baseline Sample'}
              </span>

              {original_image && (
                <div style={{ display: 'inline-flex', gap: '4px', flexWrap: 'wrap' }}>
                  {[
                    { key: 'both', label: 'Side-by-Side' },
                    { key: 'original', label: 'Citizen Photo' },
                    { key: 'annotated', label: 'CV Boxes' },
                  ].map((tab) => {
                    const active = imageMode === tab.key;
                    return (
                      <button
                        key={tab.key}
                        type="button"
                        onClick={() => setImageMode(tab.key)}
                        style={{
                          fontSize: '10px',
                          fontWeight: 700,
                          padding: '3px 8px',
                          borderRadius: '6px',
                          background: active ? '#06b6d4' : 'rgba(6, 182, 212, 0.12)',
                          color: active ? 'black' : '#38bdf8',
                          border: '1px solid rgba(6, 182, 212, 0.4)',
                          cursor: 'pointer',
                        }}
                      >
                        {tab.label}
                      </button>
                    );
                  })}
                </div>
              )}
            </div>
          </div>

          {hasRealAndOriginal && imageMode === 'both' ? (
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '10px', marginBottom: '12px' }}>
              {[
                { src: original_image, title: 'Citizen Uploaded Photo (Original)', badge: 'ORIGINAL' },
                { src: annotated_image, title: 'CV Detection Analysis', badge: 'CV OVERLAY' },
              ].map((item) => (
                <div
                  key={item.badge}
                  onClick={() => setZoomedPhoto(item)}
                  title="Click to enlarge photo"
                  style={{
                    borderRadius: '10px',
                    overflow: 'hidden',
                    border: '1px solid var(--border-color)',
                    background: '#0d1525',
                    cursor: 'zoom-in',
                    position: 'relative',
                  }}
                >
                  <div
                    style={{
                      display: 'flex',
                      justifyContent: 'space-between',
                      alignItems: 'center',
                      padding: '6px 10px',
                      fontSize: '11px',
                      fontWeight: 700,
                      color: '#f1f5f9',
                      background: 'rgba(15, 23, 42, 0.9)',
                      borderBottom: '1px solid var(--border-color)',
                    }}
                  >
                    <span>{item.title}</span>
                    <Maximize2 size={12} color="#38bdf8" />
                  </div>
                  <img
                    src={item.src}
                    alt={item.title}
                    style={{ width: '100%', height: '220px', objectFit: 'contain', display: 'block', background: '#070b14' }}
                  />
                </div>
              ))}
            </div>
          ) : displayedImage ? (
            <div
              onClick={() =>
                setZoomedPhoto({
                  src: displayedImage,
                  title: imageMode === 'original' ? 'Citizen Uploaded Photo (Original)' : 'CV Detection Analysis',
                })
              }
              title="Click to enlarge photo"
              style={{
                borderRadius: '10px',
                overflow: 'hidden',
                border: '1px solid var(--border-color)',
                marginBottom: '12px',
                background: '#070b14',
                cursor: 'zoom-in',
                position: 'relative',
              }}
            >
              <img
                src={displayedImage}
                alt="Defect Inspection"
                style={{ width: '100%', height: '260px', objectFit: 'contain', display: 'block' }}
              />
              <span
                style={{
                  position: 'absolute',
                  right: '8px',
                  bottom: '8px',
                  background: 'rgba(15, 23, 42, 0.85)',
                  color: '#e2e8f0',
                  border: '1px solid rgba(255,255,255,0.18)',
                  borderRadius: '6px',
                  padding: '3px 8px',
                  fontSize: '10px',
                  fontWeight: 700,
                  display: 'inline-flex',
                  alignItems: 'center',
                  gap: '4px',
                }}
              >
                <Maximize2 size={11} /> Click to enlarge
              </span>
            </div>
          ) : (
            <div style={{ height: '200px', background: '#0d1525', borderRadius: '10px', display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'var(--text-muted)', marginBottom: '12px' }}>
              No image preview available
            </div>
          )}

          {zoomedPhoto && (
            <div
              onClick={() => setZoomedPhoto(null)}
              style={{
                position: 'fixed',
                inset: 0,
                zIndex: 3000,
                background: 'rgba(2, 6, 23, 0.88)',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                padding: '24px',
              }}
            >
              <div
                onClick={(e) => e.stopPropagation()}
                style={{
                  maxWidth: '960px',
                  width: '100%',
                  background: '#0f172a',
                  border: '1px solid #334155',
                  borderRadius: '14px',
                  overflow: 'hidden',
                  boxShadow: '0 20px 60px rgba(0,0,0,0.65)',
                }}
              >
                <div
                  style={{
                    display: 'flex',
                    justifyContent: 'space-between',
                    alignItems: 'center',
                    padding: '12px 16px',
                    borderBottom: '1px solid #1e293b',
                  }}
                >
                  <strong style={{ fontSize: '14px', color: '#f1f5f9' }}>
                    {complaint.complaint_id} — {zoomedPhoto.title}
                  </strong>
                  <button
                    type="button"
                    onClick={() => setZoomedPhoto(null)}
                    style={{
                      background: 'rgba(255,255,255,0.08)',
                      color: '#f1f5f9',
                      borderRadius: '6px',
                      padding: '4px 8px',
                      display: 'inline-flex',
                      alignItems: 'center',
                      gap: '4px',
                      fontSize: '12px',
                      cursor: 'pointer',
                    }}
                  >
                    <X size={14} /> Close
                  </button>
                </div>
                <img
                  src={zoomedPhoto.src}
                  alt={zoomedPhoto.title}
                  style={{ width: '100%', maxHeight: '80vh', objectFit: 'contain', display: 'block', background: '#020617' }}
                />
              </div>
            </div>
          )}

          {/* AI Random-Photo Audit Panel */}
          {photo_check && (
            <div
              style={{
                padding: '10px 12px',
                borderRadius: '8px',
                marginBottom: '14px',
                fontSize: '12px',
                background: photo_check.is_likely_random
                  ? 'rgba(245, 158, 11, 0.14)'
                  : has_real_photo
                  ? 'rgba(16, 185, 129, 0.10)'
                  : 'rgba(148, 163, 184, 0.08)',
                border: `1px solid ${
                  photo_check.is_likely_random
                    ? 'rgba(245, 158, 11, 0.45)'
                    : has_real_photo
                    ? 'rgba(16, 185, 129, 0.35)'
                    : 'var(--border-color)'
                }`,
              }}
            >
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '8px', fontWeight: 700 }}>
                <span
                  style={{
                    color: photo_check.is_likely_random
                      ? '#fbbf24'
                      : has_real_photo
                      ? '#4ade80'
                      : 'var(--text-secondary)',
                    display: 'inline-flex',
                    alignItems: 'center',
                    gap: '6px',
                  }}
                >
                  {photo_check.is_likely_random ? (
                    <>
                      <AlertTriangle size={14} /> Suspicious / Likely Random Photo
                    </>
                  ) : has_real_photo ? (
                    <>
                      <CheckCircle2 size={14} /> Verified Street / Defect Photo
                    </>
                  ) : (
                    <>
                      <Camera size={14} /> Synthetic Baseline Preview
                    </>
                  )}
                </span>
                {has_real_photo && (
                  <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
                    Authenticity: {photo_check.photo_authenticity_score}/100
                  </span>
                )}
              </div>

              {photo_check.photo_check_flags?.length > 0 && (
                <ul style={{ margin: '6px 0 0 16px', padding: 0, fontSize: '11px', color: 'var(--text-secondary)', lineHeight: 1.45 }}>
                  {photo_check.photo_check_flags.map((flag, i) => (
                    <li key={i}>{flag}</li>
                  ))}
                </ul>
              )}
            </div>
          )}

          {/* Vision Metrics Row */}
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '10px', marginBottom: '16px' }}>
            <div style={{ background: '#0d1525', padding: '10px', borderRadius: '8px', border: '1px solid var(--border-color)' }}>
              <div style={{ fontSize: '11px', color: 'var(--text-muted)' }}>Severity S_defect</div>
              <div style={{ fontSize: '16px', fontWeight: 700, color: '#f1f5f9' }}>
                {cv_metrics ? cv_metrics.defect_severity_score.toFixed(2) : '-'}
              </div>
            </div>
            <div style={{ background: '#0d1525', padding: '10px', borderRadius: '8px', border: '1px solid var(--border-color)' }}>
              <div style={{ fontSize: '11px', color: 'var(--text-muted)' }}>Surface Area</div>
              <div style={{ fontSize: '16px', fontWeight: 700, color: '#f1f5f9' }}>
                {cv_metrics ? `${cv_metrics.surface_area_pct}%` : '-'}
              </div>
            </div>
            <div style={{ background: '#0d1525', padding: '10px', borderRadius: '8px', border: '1px solid var(--border-color)' }}>
              <div style={{ fontSize: '11px', color: 'var(--text-muted)' }}>Inherent Risk</div>
              <div style={{ fontSize: '16px', fontWeight: 700, color: '#f1f5f9' }}>
                {cv_metrics ? cv_metrics.inherent_hazard.toFixed(2) : '-'}
              </div>
            </div>
          </div>

          {/* Real Pune Smart City IoT Sensor Readings */}
          <div style={{ background: '#0d1525', padding: '14px', borderRadius: '10px', border: '1px solid var(--border-color)', marginBottom: '14px' }}>
            <div style={{ fontSize: '12px', fontWeight: 700, color: '#38bdf8', marginBottom: '8px', display: 'flex', alignItems: 'center', gap: '6px' }}>
              📡 Pune Smart City IoT Sensor Telemetry
            </div>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '8px' }}>
              <div>
                <div style={{ fontSize: '10px', color: 'var(--text-muted)', display: 'flex', alignItems: 'center', gap: '3px' }}>
                  <Volume2 size={12} /> Traffic Noise
                </div>
                <div style={{ fontSize: '14px', fontWeight: 700, color: '#f1f5f9' }}>
                  {complaint.sensor_sound_db || 68.5} dB
                </div>
              </div>
              <div>
                <div style={{ fontSize: '10px', color: 'var(--text-muted)', display: 'flex', alignItems: 'center', gap: '3px' }}>
                  <Droplets size={12} /> Humidity
                </div>
                <div style={{ fontSize: '14px', fontWeight: 700, color: '#f1f5f9' }}>
                  {complaint.sensor_humidity || 62.0}%
                </div>
              </div>
              <div>
                <div style={{ fontSize: '10px', color: 'var(--text-muted)', display: 'flex', alignItems: 'center', gap: '3px' }}>
                  <Wind size={12} /> NO₂ Emission
                </div>
                <div style={{ fontSize: '14px', fontWeight: 700, color: '#f1f5f9' }}>
                  {complaint.sensor_no2 || 70.0} µg/m³
                </div>
              </div>
            </div>
          </div>

          {/* Critical Proximity Matrix */}
          <div style={{ background: '#0d1525', padding: '12px 14px', borderRadius: '10px', border: '1px solid var(--border-color)', fontSize: '12px', color: 'var(--text-secondary)' }}>
            <div style={{ fontWeight: 600, color: '#f1f5f9', marginBottom: '4px' }}>Critical Infrastructure Proximity</div>
            <div>• 🏥 <strong>Hospital:</strong> {complaint.nearest_hospital} ({Math.round(complaint.dist_hospital_m)}m)</div>
            <div>• 🎓 <strong>School:</strong> {complaint.nearest_school} ({Math.round(complaint.dist_school_m)}m)</div>
            <div>• 🚆 <strong>Transit:</strong> {complaint.nearest_transit} ({Math.round(complaint.dist_transit_m)}m)</div>
          </div>
        </div>

        {/* Right Column: Explainable AI (SHAP), Lifecycle Workflow & Narrative */}
        <div>
          <h4 style={{ fontSize: '14px', fontWeight: 700, marginBottom: '6px', display: 'flex', alignItems: 'center', gap: '6px' }}>
            <ShieldAlert size={16} color="#f97316" />
            TreeSHAP Feature Attribution (Why this Priority?)
          </h4>
          <p style={{ fontSize: '11px', color: 'var(--text-muted)', marginBottom: '12px' }}>
            Base Expected CIPI: {xai_explanation?.base_expected_cipi || 48.0} ➔ Predicted CIPI: {complaint.cipi_score}
          </p>

          {/* Recharts Waterfall/Bar Chart */}
          <div style={{ height: '210px', background: '#0d1525', borderRadius: '10px', padding: '8px', border: '1px solid var(--border-color)', marginBottom: '14px' }}>
            <ResponsiveContainer width="100%" height="100%">
              <BarChart layout="vertical" data={chartData} margin={{ top: 10, right: 30, left: 40, bottom: 5 }}>
                <XAxis type="number" stroke="#64748b" fontSize={10} />
                <YAxis dataKey="name" type="category" stroke="#94a3b8" fontSize={10} width={130} />
                <Tooltip
                  content={({ active, payload }) => {
                    if (active && payload && payload.length) {
                      const d = payload[0].payload;
                      return (
                        <div style={{ background: '#1e293b', border: '1px solid #334155', padding: '8px 12px', borderRadius: '6px', fontSize: '12px' }}>
                          <strong style={{ color: '#f1f5f9' }}>{d.name}</strong>
                          <div style={{ color: d.impact >= 0 ? '#f87171' : '#4ade80' }}>
                            Impact: {d.impact > 0 ? `+${d.impact}` : d.impact} pts
                          </div>
                        </div>
                      );
                    }
                    return null;
                  }}
                />
                <ReferenceLine x={0} stroke="#475569" strokeDasharray="3 3" />
                <Bar dataKey="impact" radius={[0, 4, 4, 0]}>
                  {chartData.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={entry.impact >= 0 ? '#ef4444' : '#06b6d4'} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>

          {/* Automated Executive Justification */}
          <div style={{ background: '#0d1525', padding: '14px', borderRadius: '10px', border: '1px solid var(--border-color)', marginBottom: '14px' }}>
            <div style={{ fontSize: '12px', fontWeight: 700, color: '#f1f5f9', marginBottom: '8px' }}>
              📝 Automated Ward Engineer Directive
            </div>
            {narrative?.key_drivers?.map((kd, idx) => (
              <div key={idx} style={{ fontSize: '12px', color: 'var(--text-secondary)', marginBottom: '6px', lineHeight: 1.4 }}>
                {kd}
              </div>
            ))}
          </div>

          {/* Grievance Status Verification Card */}
          <div
            style={{
              background: 'rgba(6, 182, 212, 0.06)',
              border: '1px solid rgba(6, 182, 212, 0.3)',
              padding: '14px 16px',
              borderRadius: '10px',
            }}
          >
            <div style={{ marginBottom: '10px' }}>
              <div style={{ fontSize: '11px', color: '#38bdf8', fontWeight: 700 }}>GRIEVANCE STATUS VERIFICATION</div>
              <div style={{ fontSize: '12px', color: 'var(--text-secondary)', marginTop: '2px' }}>
                Confirm whether this grievance still stands or has been resolved.
              </div>
            </div>

            <StatusTimeline complaint={complaint} compact />

            {/* Action Input & Buttons */}
            <div style={{ display: 'flex', gap: '8px', marginTop: '12px', flexWrap: 'wrap', alignItems: 'center' }}>
              <input
                type="text"
                placeholder={
                  currentStatus === 'OPEN'
                    ? 'Optional verification note (e.g. Issue confirmed resolved)...'
                    : 'Optional reopen reason (e.g. Defect still stands on site)...'
                }
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
                disabled={statusUpdating}
                style={{ flex: 1, minWidth: '180px', fontSize: '12px', padding: '8px 10px' }}
              />

              {currentStatus === 'OPEN' && (
                <button
                  onClick={() => triggerStatus('FIXED')}
                  disabled={statusUpdating}
                  style={{
                    background: '#10b981',
                    color: 'black',
                    fontWeight: 800,
                    fontSize: '12px',
                    padding: '9px 14px',
                    borderRadius: '8px',
                    display: 'inline-flex',
                    alignItems: 'center',
                    gap: '6px',
                    opacity: statusUpdating ? 0.6 : 1,
                    cursor: statusUpdating ? 'wait' : 'pointer',
                  }}
                >
                  <CheckCircle2 size={15} /> {statusUpdating ? 'Saving...' : 'Mark Resolved'}
                </button>
              )}

              {currentStatus === 'FIXED' && (
                <button
                  onClick={() => triggerStatus('OPEN')}
                  disabled={statusUpdating}
                  style={{
                    background: 'rgba(245, 158, 11, 0.16)',
                    color: '#fbbf24',
                    border: '1px solid rgba(245, 158, 11, 0.4)',
                    fontWeight: 700,
                    fontSize: '12px',
                    padding: '9px 14px',
                    borderRadius: '8px',
                    display: 'inline-flex',
                    alignItems: 'center',
                    gap: '6px',
                  }}
                >
                  <RotateCcw size={14} /> Reopen (Still Stands)
                </button>
              )}
            </div>

            {/* Admin Authority: Remove Random Photo or Delete Entire Complaint */}
            <div
              style={{
                marginTop: '14px',
                paddingTop: '12px',
                borderTop: '1px solid rgba(255,255,255,0.08)',
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'center',
                flexWrap: 'wrap',
                gap: '8px',
              }}
            >
              <span style={{ fontSize: '11px', color: 'var(--text-muted)', fontWeight: 600 }}>
                Admin Moderation Authority
              </span>

              <div style={{ display: 'flex', gap: '8px', alignItems: 'center', flexWrap: 'wrap' }}>
                {has_real_photo && onDeletePhoto && (
                  <button
                    type="button"
                    disabled={statusUpdating}
                    onClick={() => onDeletePhoto(complaint.complaint_id)}
                    style={{
                      background: 'rgba(245, 158, 11, 0.14)',
                      color: '#fbbf24',
                      border: '1px solid rgba(245, 158, 11, 0.4)',
                      fontWeight: 700,
                      fontSize: '11px',
                      padding: '6px 10px',
                      borderRadius: '7px',
                      display: 'inline-flex',
                      alignItems: 'center',
                      gap: '5px',
                      cursor: 'pointer',
                    }}
                  >
                    <Trash2 size={13} /> Remove Photo Only
                  </button>
                )}

                {onDeleteComplaint && !confirmDelete && (
                  <button
                    type="button"
                    disabled={statusUpdating}
                    onClick={() => setConfirmDelete(true)}
                    style={{
                      background: 'rgba(239, 68, 68, 0.14)',
                      color: '#f87171',
                      border: '1px solid rgba(239, 68, 68, 0.4)',
                      fontWeight: 700,
                      fontSize: '11px',
                      padding: '6px 10px',
                      borderRadius: '7px',
                      display: 'inline-flex',
                      alignItems: 'center',
                      gap: '5px',
                      cursor: 'pointer',
                    }}
                  >
                    <Trash2 size={13} /> Delete Complaint
                  </button>
                )}

                {onDeleteComplaint && confirmDelete && (
                  <div style={{ display: 'flex', gap: '6px', alignItems: 'center' }}>
                    <button
                      type="button"
                      disabled={statusUpdating}
                      onClick={() => {
                        setConfirmDelete(false);
                        onDeleteComplaint(complaint.complaint_id);
                      }}
                      style={{
                        background: '#ef4444',
                        color: 'white',
                        fontWeight: 800,
                        fontSize: '11px',
                        padding: '6px 10px',
                        borderRadius: '7px',
                        cursor: 'pointer',
                      }}
                    >
                      Confirm Permanent Delete
                    </button>
                    <button
                      type="button"
                      onClick={() => setConfirmDelete(false)}
                      style={{
                        background: 'rgba(255,255,255,0.08)',
                        color: 'var(--text-secondary)',
                        fontWeight: 600,
                        fontSize: '11px',
                        padding: '6px 10px',
                        borderRadius: '7px',
                        cursor: 'pointer',
                      }}
                    >
                      Cancel
                    </button>
                  </div>
                )}
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
