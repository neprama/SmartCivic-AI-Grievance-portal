import React from 'react';
import { Clock, CheckCircle2 } from 'lucide-react';
import { getStatusMeta, formatTimestamp } from '../../utils/statusStyles';

const STEPS = [
  { key: 'OPEN', label: 'Open (Still Stands)', icon: Clock },
  { key: 'FIXED', label: 'Resolved', icon: CheckCircle2 },
];

export default function StatusTimeline({ complaint, compact = false }) {
  if (!complaint) return null;

  const currentMeta = getStatusMeta(complaint.status);
  const currentStepIdx = currentMeta.stepIndex;
  const history = complaint.status_history || [];

  const getStepTimestamp = (stepKey) => {
    if (stepKey === 'OPEN') return complaint.created_at;
    if (stepKey === 'FIXED') return complaint.resolved_at;
    return null;
  };

  return (
    <div>
      {/* 2-Step Grievance Status Bar */}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: '8px', marginBottom: compact ? '10px' : '14px' }}>
        {STEPS.map((step, idx) => {
          const Icon = step.icon;
          const reached = idx <= currentStepIdx;
          const isCurrent = idx === currentStepIdx;
          const stepColor = reached ? getStatusMeta(step.key).color : '#64748b';
          const ts = getStepTimestamp(step.key);

          return (
            <React.Fragment key={step.key}>
              <div
                style={{
                  flex: 1,
                  background: isCurrent ? getStatusMeta(step.key).bg : 'rgba(255,255,255,0.03)',
                  border: `1px solid ${isCurrent ? getStatusMeta(step.key).border : reached ? 'rgba(255,255,255,0.14)' : 'var(--border-color)'}`,
                  borderRadius: '8px',
                  padding: compact ? '8px 10px' : '10px 12px',
                  opacity: reached ? 1 : 0.55,
                }}
              >
                <div style={{ display: 'flex', alignItems: 'center', gap: '6px', color: stepColor, fontWeight: 700, fontSize: '12px' }}>
                  <Icon size={14} />
                  <span>{step.label}</span>
                </div>
                <div style={{ fontSize: '10px', color: 'var(--text-muted)', marginTop: '3px' }}>
                  {ts ? formatTimestamp(ts) : 'Pending'}
                </div>
              </div>
              {idx < STEPS.length - 1 && (
                <div
                  style={{
                    width: '22px',
                    height: '2px',
                    background: idx < currentStepIdx ? '#4ade80' : 'var(--border-color)',
                    flexShrink: 0,
                  }}
                />
              )}
            </React.Fragment>
          );
        })}
      </div>

      {/* Audit Log Timeline */}
      {history.length > 0 && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
          {history
            .slice()
            .reverse()
            .slice(0, compact ? 3 : 5)
            .map((item, i) => {
              const meta = getStatusMeta(item.status);
              return (
                <div
                  key={`${item.timestamp}-${i}`}
                  style={{
                    display: 'flex',
                    justifyContent: 'space-between',
                    alignItems: 'flex-start',
                    gap: '10px',
                    fontSize: '11px',
                    padding: '6px 10px',
                    background: 'rgba(255,255,255,0.02)',
                    borderRadius: '6px',
                    borderLeft: `3px solid ${meta.color}`,
                  }}
                >
                  <div>
                    <span style={{ fontWeight: 700, color: meta.color }}>{meta.label}</span>
                    {item.notes && <span style={{ color: 'var(--text-secondary)' }}> — {item.notes}</span>}
                  </div>
                  <span style={{ color: 'var(--text-muted)', whiteSpace: 'nowrap', fontSize: '10px' }}>
                    {formatTimestamp(item.timestamp)}
                  </span>
                </div>
              );
            })}
        </div>
      )}
    </div>
  );
}
