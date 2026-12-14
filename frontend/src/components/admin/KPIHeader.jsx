import React from 'react';
import { AlertOctagon, Clock, CheckCircle2, Activity, ShieldCheck } from 'lucide-react';

export default function KPIHeader({ kpis, loading }) {
  if (loading || !kpis) {
    return (
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '16px', marginBottom: '24px' }}>
        {[1, 2, 3, 4, 5].map((i) => (
          <div key={i} style={{ background: 'var(--bg-card)', padding: '20px', borderRadius: '12px', border: '1px solid var(--border-color)', height: '100px', opacity: 0.6 }} />
        ))}
      </div>
    );
  }

  const openCount = kpis.open_count ?? kpis.total_grievances;
  const fixedCount = kpis.fixed_count ?? 0;
  const resolutionRate = kpis.resolution_rate ?? 0;
  const mergedCount = kpis.merged_reports_count ?? 0;

  const cards = [
    {
      title: 'Total Grievances',
      value: kpis.total_grievances,
      subtext:
        mergedCount > 0
          ? `${openCount} Open · ${mergedCount} Merged duplicates`
          : `${openCount} Open · ${fixedCount} Resolved`,
      icon: <Activity size={22} color="#06b6d4" />,
      border: 'var(--border-color)',
    },
    {
      title: 'Critical Alerts (CIPI ≥ 80)',
      value: kpis.critical_count,
      subtext: `${kpis.critical_pct}% of active grievances`,
      icon: <AlertOctagon size={22} color="#ef4444" />,
      border: 'rgba(239, 68, 68, 0.4)',
      highlight: '#ef4444',
    },
    {
      title: 'Open (Still Stands)',
      value: openCount,
      subtext: 'Active unresolved grievances',
      icon: <Clock size={22} color="#fbbf24" />,
      border: 'rgba(245, 158, 11, 0.4)',
      highlight: '#fbbf24',
    },
    {
      title: 'Resolved Grievances',
      value: fixedCount,
      subtext: `${resolutionRate}% verified resolved`,
      icon: <CheckCircle2 size={22} color="#10b981" />,
      border: 'rgba(16, 185, 129, 0.4)',
      highlight: '#10b981',
    },
    {
      title: 'Avg Active CIPI',
      value: `${kpis.average_cipi} / 100`,
      subtext: 'Multi-criteria priority index',
      icon: <ShieldCheck size={22} color="#3b82f6" />,
      border: 'rgba(59, 130, 246, 0.4)',
    },
  ];

  return (
    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(210px, 1fr))', gap: '16px', marginBottom: '24px' }}>
      {cards.map((c, i) => (
        <div
          key={i}
          style={{
            background: 'var(--bg-card)',
            padding: '18px 20px',
            borderRadius: '12px',
            border: `1px solid ${c.border}`,
            boxShadow: '0 4px 12px rgba(0,0,0,0.25)',
            display: 'flex',
            flexDirection: 'column',
            justifyContent: 'space-between',
            transition: 'transform 0.2s',
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
            <span style={{ fontSize: '13px', fontWeight: 600, color: 'var(--text-secondary)' }}>{c.title}</span>
            {c.icon}
          </div>
          <div style={{ fontSize: '28px', fontWeight: 800, color: c.highlight || 'var(--text-primary)', marginTop: '8px' }}>
            {c.value}
          </div>
          <div style={{ fontSize: '12px', color: 'var(--text-muted)', marginTop: '4px' }}>
            {c.subtext}
          </div>
        </div>
      ))}
    </div>
  );
}
