export const STATUS_META = {
  OPEN: {
    label: 'Open (Still Stands)',
    description: 'Active grievance that still stands',
    bg: 'rgba(245, 158, 11, 0.16)',
    color: '#fbbf24',
    border: 'rgba(245, 158, 11, 0.45)',
    stepIndex: 0,
  },
  FIXED: {
    label: 'Resolved',
    description: 'Grievance resolved & verified',
    bg: 'rgba(34, 197, 94, 0.16)',
    color: '#4ade80',
    border: 'rgba(34, 197, 94, 0.45)',
    stepIndex: 1,
  },
};

export function getStatusMeta(status) {
  const key = (status || 'OPEN').toUpperCase();
  if (key === 'FIXED') return STATUS_META.FIXED;
  return STATUS_META.OPEN;
}

export function formatTimestamp(isoString) {
  if (!isoString) return 'Pending';
  const date = new Date(isoString);
  if (Number.isNaN(date.getTime())) return isoString;
  return date.toLocaleString(undefined, {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
}
