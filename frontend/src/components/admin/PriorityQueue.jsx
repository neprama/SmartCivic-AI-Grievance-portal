import React, { useState, useMemo } from 'react';
import { Search, ArrowUpDown, Eye } from 'lucide-react';
import { getStatusMeta } from '../../utils/statusStyles';

export default function PriorityQueue({
  complaints,
  selectedComplaintId,
  onSelectComplaint,
  wards,
  defectClasses,
  selectedWard = 'All',
  onSelectWard,
}) {
  const [searchTerm, setSearchTerm] = useState('');
  const [selectedDefect, setSelectedDefect] = useState('All');
  const [selectedTier, setSelectedTier] = useState('All');
  const [selectedStatus, setSelectedStatus] = useState('All');
  const [onlySuspicious, setOnlySuspicious] = useState(false);
  const [onlyNewUploads, setOnlyNewUploads] = useState(false);
  const [sortBy, setSortBy] = useState('cipi'); // 'cipi' | 'newest'

  const isLiveUpload = (c) =>
    c.complaint_id?.startsWith('PMC-LIVE-') || Boolean(c.has_real_photo) || Boolean(c.submitted_by_email);

  const liveUploadCount = useMemo(
    () => complaints.filter(isLiveUpload).length,
    [complaints]
  );

  const filtered = useMemo(() => {
    const list = complaints.filter((c) => {
      if (selectedWard !== 'All' && c.ward !== selectedWard) return false;
      if (selectedDefect !== 'All' && c.defect_class !== selectedDefect) return false;
      if (selectedTier !== 'All' && c.priority_tier !== selectedTier) return false;
      const itemStatus = (c.status || 'OPEN').toUpperCase();
      if (selectedStatus !== 'All' && itemStatus !== selectedStatus) return false;
      if (onlySuspicious && c.photo_flag !== 'SUSPICIOUS') return false;
      if (onlyNewUploads && !isLiveUpload(c)) return false;
      if (searchTerm.trim()) {
        const term = searchTerm.toLowerCase();
        const matches =
          c.complaint_id.toLowerCase().includes(term) ||
          c.ward.toLowerCase().includes(term) ||
          c.defect_label.toLowerCase().includes(term) ||
          (c.junction_name && c.junction_name.toLowerCase().includes(term)) ||
          (c.submitted_by_name && c.submitted_by_name.toLowerCase().includes(term));
        if (!matches) return false;
      }
      return true;
    });

    if (sortBy === 'newest') {
      return [...list].sort((a, b) => {
        const ta = new Date(a.created_at || 0).getTime();
        const tb = new Date(b.created_at || 0).getTime();
        if (tb !== ta) return tb - ta;
        return (b.complaint_id || '').localeCompare(a.complaint_id || '');
      });
    }
    return list;
  }, [complaints, selectedWard, selectedDefect, selectedTier, selectedStatus, onlySuspicious, onlyNewUploads, sortBy, searchTerm]);

  const getTierBadge = (tier, score) => {
    let bg = 'rgba(34, 197, 94, 0.15)';
    let color = '#4ade80';
    let border = 'rgba(34, 197, 94, 0.4)';

    if (tier === 'CRITICAL') {
      bg = 'rgba(239, 68, 68, 0.15)';
      color = '#f87171';
      border = 'rgba(239, 68, 68, 0.4)';
    } else if (tier === 'HIGH') {
      bg = 'rgba(249, 115, 22, 0.15)';
      color = '#fb923c';
      border = 'rgba(249, 115, 22, 0.4)';
    } else if (tier === 'MEDIUM') {
      bg = 'rgba(234, 179, 8, 0.15)';
      color = '#facc15';
      border = 'rgba(234, 179, 8, 0.4)';
    }

    return (
      <span
        style={{
          background: bg,
          color,
          border: `1px solid ${border}`,
          padding: '3px 8px',
          borderRadius: '6px',
          fontSize: '11px',
          fontWeight: 700,
          display: 'inline-flex',
          alignItems: 'center',
          gap: '4px',
        }}
      >
        {score} · {tier}
      </span>
    );
  };

  return (
    <div
      style={{
        background: 'var(--bg-card)',
        borderRadius: '14px',
        border: '1px solid var(--border-color)',
        padding: '18px 20px',
        display: 'flex',
        flexDirection: 'column',
        height: '580px',
      }}
    >
      {/* Header & Search */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '14px', flexWrap: 'wrap', gap: '10px' }}>
        <div>
          <h3 style={{ fontSize: '16px', fontWeight: 700, display: 'flex', alignItems: 'center', gap: '8px' }}>
            <ArrowUpDown size={18} color="#06b6d4" />
            Priority Grievance Queue
          </h3>
          <p style={{ fontSize: '12px', color: 'var(--text-muted)' }}>
            Ranked monotonically by CIPI index via Multimodal Context Fusion
          </p>
        </div>

        <div style={{ position: 'relative', width: '240px' }}>
          <Search size={15} color="var(--text-muted)" style={{ position: 'absolute', left: '10px', top: '10px' }} />
          <input
            type="text"
            placeholder="Search ID, ward, defect..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            style={{ width: '100%', paddingLeft: '32px', paddingRight: searchTerm ? '28px' : '10px', fontSize: '12px' }}
          />
          {searchTerm && (
            <button
              onClick={() => setSearchTerm('')}
              style={{
                position: 'absolute',
                right: '8px',
                top: '50%',
                transform: 'translateY(-50%)',
                background: 'transparent',
                border: 'none',
                color: 'var(--text-muted)',
                cursor: 'pointer',
                fontSize: '12px',
              }}
            >
              ✕
            </button>
          )}
        </div>
      </div>

      {/* Filters Row */}
      <div style={{ display: 'flex', gap: '8px', marginBottom: '12px', flexWrap: 'wrap', alignItems: 'center' }}>
        <select
          value={selectedWard}
          onChange={(e) => onSelectWard && onSelectWard(e.target.value)}
          style={{
            fontSize: '12px',
            padding: '6px 10px',
            background: '#0d1525',
            color: selectedWard !== 'All' ? '#38bdf8' : '#f1f5f9',
            fontWeight: selectedWard !== 'All' ? 700 : 400,
            border: selectedWard !== 'All' ? '1px solid #06b6d4' : '1px solid var(--border-color)',
          }}
        >
          <option value="All">🏙️ All Wards</option>
          {wards &&
            Object.keys(wards).map((w) => (
              <option key={w} value={w}>
                📍 {w}
              </option>
            ))}
        </select>

        <select
          value={selectedDefect}
          onChange={(e) => setSelectedDefect(e.target.value)}
          style={{ fontSize: '12px', padding: '6px 10px', background: '#0d1525' }}
        >
          <option value="All">All Defects</option>
          {defectClasses &&
            Object.entries(defectClasses).map(([k, v]) => (
              <option key={k} value={k}>
                {v.label}
              </option>
            ))}
        </select>

        <select
          value={selectedTier}
          onChange={(e) => setSelectedTier(e.target.value)}
          style={{ fontSize: '12px', padding: '6px 10px', background: '#0d1525' }}
        >
          <option value="All">All Tiers</option>
          <option value="CRITICAL">🔴 Critical (≥ 80)</option>
          <option value="HIGH">🟠 High (65-79)</option>
          <option value="MEDIUM">🟡 Medium (45-64)</option>
          <option value="LOW">🟢 Low (&lt; 45)</option>
        </select>

        <select
          value={selectedStatus}
          onChange={(e) => setSelectedStatus(e.target.value)}
          style={{ fontSize: '12px', padding: '6px 10px', background: '#0d1525' }}
        >
          <option value="All">All Statuses</option>
          <option value="OPEN">🟡 Open (Still Stands)</option>
          <option value="FIXED">✅ Resolved</option>
        </select>

        <select
          value={sortBy}
          onChange={(e) => setSortBy(e.target.value)}
          style={{ fontSize: '12px', padding: '6px 10px', background: '#0d1525' }}
        >
          <option value="cipi">Sort: Highest CIPI</option>
          <option value="newest">Sort: Newest Uploaded First</option>
        </select>

        <button
          type="button"
          onClick={() => setOnlyNewUploads((v) => !v)}
          style={{
            fontSize: '11px',
            padding: '5px 10px',
            borderRadius: '6px',
            fontWeight: 700,
            cursor: 'pointer',
            background: onlyNewUploads ? 'rgba(6, 182, 212, 0.22)' : 'rgba(255,255,255,0.06)',
            color: onlyNewUploads ? '#38bdf8' : 'var(--text-secondary)',
            border: onlyNewUploads ? '1px solid rgba(6, 182, 212, 0.5)' : '1px solid var(--border-color)',
          }}
        >
          🆕 New Uploads ({liveUploadCount})
        </button>

        <button
          type="button"
          onClick={() => setOnlySuspicious((v) => !v)}
          style={{
            fontSize: '11px',
            padding: '5px 10px',
            borderRadius: '6px',
            fontWeight: 700,
            cursor: 'pointer',
            background: onlySuspicious ? 'rgba(245, 158, 11, 0.22)' : 'rgba(255,255,255,0.06)',
            color: onlySuspicious ? '#fbbf24' : 'var(--text-secondary)',
            border: onlySuspicious ? '1px solid rgba(245, 158, 11, 0.5)' : '1px solid var(--border-color)',
          }}
        >
          ⚠️ Flagged Photos Only
        </button>

        {(selectedWard !== 'All' || selectedDefect !== 'All' || selectedTier !== 'All' || selectedStatus !== 'All' || onlySuspicious || onlyNewUploads || sortBy !== 'cipi' || searchTerm) && (
          <button
            onClick={() => {
              onSelectWard && onSelectWard('All');
              setSelectedDefect('All');
              setSelectedTier('All');
              setSelectedStatus('All');
              setOnlySuspicious(false);
              setOnlyNewUploads(false);
              setSortBy('cipi');
              setSearchTerm('');
            }}
            style={{
              fontSize: '11px',
              padding: '5px 10px',
              background: 'rgba(239, 68, 68, 0.15)',
              border: '1px solid rgba(239, 68, 68, 0.4)',
              color: '#f87171',
              borderRadius: '6px',
              cursor: 'pointer',
              fontWeight: 600,
            }}
          >
            Reset Filters
          </button>
        )}

        <span style={{ fontSize: '12px', color: 'var(--text-muted)', marginLeft: 'auto', alignSelf: 'center' }}>
          Showing {filtered.length} of {complaints.length}
        </span>
      </div>

      {/* Table Container */}
      <div style={{ flex: 1, overflowY: 'auto', borderRadius: '8px', border: '1px solid var(--border-color)' }}>
        <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '13px', textAlign: 'left' }}>
          <thead>
            <tr style={{ background: '#111827', color: 'var(--text-secondary)', position: 'sticky', top: 0, zIndex: 2 }}>
              <th style={{ padding: '10px 12px', fontWeight: 600 }}>ID</th>
              <th style={{ padding: '10px 12px', fontWeight: 600 }}>Smart City Junction / Ward</th>
              <th style={{ padding: '10px 12px', fontWeight: 600 }}>Defect Type</th>
              <th style={{ padding: '10px 12px', fontWeight: 600 }}>CIPI Score</th>
              <th style={{ padding: '10px 12px', fontWeight: 600 }}>Status</th>
              <th style={{ padding: '10px 12px', fontWeight: 600, textAlign: 'center' }}>Action</th>
            </tr>
          </thead>
          <tbody>
            {filtered.length === 0 ? (
              <tr>
                <td colSpan={6} style={{ textAlign: 'center', padding: '40px', color: 'var(--text-muted)' }}>
                  <div style={{ fontSize: '14px', marginBottom: '8px', color: '#f1f5f9' }}>
                    No grievances match the current filter criteria
                  </div>
                  <div style={{ fontSize: '12px', marginBottom: '16px' }}>
                    {selectedWard !== 'All' ? `No active grievances found in ${selectedWard} Ward.` : 'Try clearing your search terms or filters.'}
                  </div>
                  <button
                      onClick={() => {
                      onSelectWard && onSelectWard('All');
                      setSelectedDefect('All');
                      setSelectedTier('All');
                      setSelectedStatus('All');
                      setOnlySuspicious(false);
                      setOnlyNewUploads(false);
                      setSortBy('cipi');
                      setSearchTerm('');
                    }}
                    style={{
                      padding: '6px 14px',
                      background: '#06b6d4',
                      color: 'black',
                      fontWeight: 700,
                      borderRadius: '6px',
                      border: 'none',
                      cursor: 'pointer',
                      fontSize: '12px',
                    }}
                  >
                    View All Pune Grievances
                  </button>
                </td>
              </tr>
            ) : (
              filtered.map((c) => {
                const isSelected = selectedComplaintId === c.complaint_id;
                const statusMeta = getStatusMeta(c.status);
                const isFixed = (c.status || 'OPEN').toUpperCase() === 'FIXED';
                return (
                  <tr
                    key={c.complaint_id}
                    onClick={() => onSelectComplaint(c.complaint_id)}
                    style={{
                      borderBottom: '1px solid var(--border-color)',
                      background: isSelected ? 'rgba(6, 182, 212, 0.12)' : 'transparent',
                      opacity: isFixed ? 0.72 : 1,
                      cursor: 'pointer',
                      transition: 'background 0.15s',
                    }}
                    onMouseEnter={(e) => {
                      if (!isSelected) e.currentTarget.style.background = 'rgba(255,255,255,0.03)';
                    }}
                    onMouseLeave={(e) => {
                      if (!isSelected) e.currentTarget.style.background = 'transparent';
                    }}
                  >
                    <td style={{ padding: '10px 12px', fontWeight: 700, color: '#f1f5f9', whiteSpace: 'nowrap' }}>
                      <div>{c.complaint_id}</div>
                      {isLiveUpload(c) && (
                        <span
                          style={{
                            display: 'inline-block',
                            marginTop: '3px',
                            marginRight: '4px',
                            fontSize: '10px',
                            fontWeight: 700,
                            padding: '1px 6px',
                            borderRadius: '999px',
                            background: 'rgba(6, 182, 212, 0.16)',
                            color: '#38bdf8',
                            border: '1px solid rgba(6, 182, 212, 0.4)',
                          }}
                        >
                          🆕 New Upload
                        </span>
                      )}
                      {(c.report_count || 1) > 1 && (
                        <span
                          style={{
                            display: 'inline-block',
                            marginTop: '3px',
                            marginRight: '4px',
                            fontSize: '10px',
                            fontWeight: 700,
                            padding: '1px 6px',
                            borderRadius: '999px',
                            background: 'rgba(168, 85, 247, 0.18)',
                            color: '#d8b4fe',
                            border: '1px solid rgba(168, 85, 247, 0.4)',
                          }}
                        >
                          ×{c.report_count} Reports
                        </span>
                      )}
                      {c.photo_flag === 'SUSPICIOUS' && (
                        <span
                          style={{
                            display: 'inline-block',
                            marginTop: '3px',
                            fontSize: '10px',
                            fontWeight: 700,
                            padding: '1px 6px',
                            borderRadius: '999px',
                            background: 'rgba(245, 158, 11, 0.18)',
                            color: '#fbbf24',
                            border: '1px solid rgba(245, 158, 11, 0.45)',
                          }}
                        >
                          ⚠️ Random Photo?
                        </span>
                      )}
                    </td>
                    <td style={{ padding: '10px 12px' }}>
                      <div style={{ fontWeight: 600, color: '#f1f5f9' }}>{c.junction_name || c.ward}</div>
                      <div style={{ fontSize: '11px', color: 'var(--text-muted)' }}>{c.ward} Ward</div>
                    </td>
                    <td style={{ padding: '10px 12px', color: '#e2e8f0' }}>{c.defect_label}</td>
                    <td style={{ padding: '10px 12px', whiteSpace: 'nowrap' }}>{getTierBadge(c.priority_tier, c.cipi_score)}</td>
                    <td style={{ padding: '10px 12px', whiteSpace: 'nowrap' }}>
                      <span
                        style={{
                          background: statusMeta.bg,
                          color: statusMeta.color,
                          border: `1px solid ${statusMeta.border}`,
                          padding: '3px 8px',
                          borderRadius: '999px',
                          fontSize: '11px',
                          fontWeight: 700,
                        }}
                      >
                        {statusMeta.label}
                      </span>
                    </td>
                    <td style={{ padding: '10px 12px', textAlign: 'center' }}>
                      <button
                        onClick={(e) => {
                          e.stopPropagation();
                          onSelectComplaint(c.complaint_id);
                        }}
                        style={{
                          padding: '4px 8px',
                          background: isSelected ? '#06b6d4' : c.has_real_photo ? 'rgba(6, 182, 212, 0.16)' : 'rgba(255,255,255,0.08)',
                          color: isSelected ? 'black' : c.has_real_photo ? '#38bdf8' : '#f1f5f9',
                          border: c.has_real_photo && !isSelected ? '1px solid rgba(6, 182, 212, 0.35)' : 'none',
                          borderRadius: '6px',
                          fontSize: '11px',
                          fontWeight: 700,
                          display: 'inline-flex',
                          alignItems: 'center',
                          gap: '4px',
                        }}
                      >
                        <Eye size={12} /> {c.has_real_photo ? 'View Photo' : 'Inspect'}
                      </button>
                    </td>
                  </tr>
                );
              })
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
