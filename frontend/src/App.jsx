import React, { useState, useEffect, useRef } from 'react';
import {
  Building2,
  Users,
  Shield,
  Activity,
  Sparkles,
  RefreshCw,
  CheckCircle2,
  LogOut,
  User,
} from 'lucide-react';
import {
  getAuthToken,
  setAuthToken,
  getSessionUser,
  getKPIs,
  getConfig,
  getComplaints,
  getComplaintDetail,
  updateComplaintStatus,
  deleteComplaint,
  deleteComplaintPhoto,
} from './services/api';
import AuthPortal from './components/auth/AuthPortal';
import KPIHeader from './components/admin/KPIHeader';
import WardSearchBar from './components/admin/WardSearchBar';
import PuneMap from './components/admin/PuneMap';
import PriorityQueue from './components/admin/PriorityQueue';
import ComplaintInspector from './components/admin/ComplaintInspector';
import GrievanceSimulator from './components/admin/GrievanceSimulator';
import CitizenDashboard from './components/citizen/CitizenDashboard';
import { DEFAULT_PUNE_WARDS, DEFAULT_CRITICAL_POIS } from './constants/puneWards';
import { getStatusMeta } from './utils/statusStyles';

export default function App() {
  // Authenticated user session: null | { id, name, email, role: 'admin' | 'citizen', ward }
  const [currentUser, setCurrentUser] = useState(null);
  const [authChecking, setAuthChecking] = useState(true);

  // Admin can toggle view between 'admin' operations and 'citizen' portal preview
  const [adminViewMode, setAdminViewMode] = useState('admin'); // 'admin' | 'citizen'
  const [adminTab, setAdminTab] = useState('operations'); // 'operations' | 'simulator'

  // Shared ward filter across operations map and priority queue
  const [selectedWard, setSelectedWard] = useState('All');

  // Data states with immediate fallback
  const [config, setConfig] = useState({
    wards: DEFAULT_PUNE_WARDS,
    critical_pois: DEFAULT_CRITICAL_POIS,
  });
  const [kpis, setKpis] = useState(null);
  const [complaints, setComplaints] = useState([]);
  const [selectedComplaintId, setSelectedComplaintId] = useState(null);
  const [complaintDetail, setComplaintDetail] = useState(null);

  const [loading, setLoading] = useState(false);
  const [inspectorLoading, setInspectorLoading] = useState(false);
  const [statusUpdating, setStatusUpdating] = useState(false);
  const [refreshing, setRefreshing] = useState(false);
  const [toastMessage, setToastMessage] = useState(null);
  const inspectorRef = useRef(null);

  const showToast = (msg) => {
    setToastMessage(msg);
    setTimeout(() => {
      setToastMessage((prev) => (prev === msg ? null : prev));
    }, 4000);
  };

  // Bootstrap config + restore saved auth token if valid
  useEffect(() => {
    const bootstrap = async () => {
      setAuthChecking(true);
      try {
        const [confData, kpiData] = await Promise.all([getConfig(), getKPIs()]);
        setConfig((prev) => ({ ...prev, ...confData, wards: confData?.wards || prev.wards }));
        setKpis(kpiData);

        if (getAuthToken()) {
          try {
            const session = await getSessionUser();
            setCurrentUser(session.user);
            setAdminViewMode(session.user.role === 'admin' ? 'admin' : 'citizen');
          } catch {
            setAuthToken(null);
            setCurrentUser(null);
          }
        }
      } catch (err) {
        console.error('Failed to bootstrap SmartCivic AI:', err);
      } finally {
        setAuthChecking(false);
      }
    };
    bootstrap();
  }, []);

  // Load role-specific data when user logs in
  const loadAdminData = async () => {
    setLoading(true);
    try {
      const [kpiData, compData] = await Promise.all([
        getKPIs(),
        getComplaints({ limit: 300 }),
      ]);
      setKpis(kpiData);
      setComplaints(compData.complaints || []);

      if (compData.complaints && compData.complaints.length > 0) {
        handleSelectComplaint(compData.complaints[0].complaint_id);
      }
    } catch (err) {
      console.error('Failed to load admin data:', err);
      if (err.response?.status === 401) {
        handleLogout();
      }
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (currentUser?.role === 'admin') {
      loadAdminData();
    } else if (currentUser?.role === 'citizen') {
      getKPIs().then(setKpis).catch(console.error);
      setComplaints([]);
      setComplaintDetail(null);
      setSelectedComplaintId(null);
    }
  }, [currentUser?.role, currentUser?.id]);

  const handleAuthSuccess = (token, user) => {
    setAuthToken(token);
    setCurrentUser(user);
    setAdminViewMode(user.role === 'admin' ? 'admin' : 'citizen');
    showToast(
      user.role === 'admin'
        ? `Signed in as Administrator (${user.name}).`
        : `Welcome, ${user.name}!`
    );
  };

  const handleLogout = () => {
    setAuthToken(null);
    setCurrentUser(null);
    setComplaints([]);
    setComplaintDetail(null);
    setSelectedComplaintId(null);
    showToast('Signed out cleanly.');
  };

  const handleSelectComplaint = async (id, scrollIntoView = false) => {
    setSelectedComplaintId(id);
    setInspectorLoading(true);
    if (scrollIntoView) {
      requestAnimationFrame(() => {
        inspectorRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' });
      });
    }
    try {
      const detail = await getComplaintDetail(id);
      setComplaintDetail(detail);
    } catch (err) {
      console.error(`Failed to load detail for complaint ${id}:`, err);
    } finally {
      setInspectorLoading(false);
    }
  };

  const handleRefresh = async () => {
    setRefreshing(true);
    try {
      const kpiData = await getKPIs();
      setKpis(kpiData);
      if (currentUser?.role === 'admin') {
        const compData = await getComplaints({ limit: 300 });
        setComplaints(compData.complaints || []);
        if (selectedComplaintId) {
          const detail = await getComplaintDetail(selectedComplaintId);
          setComplaintDetail(detail);
        }
      }
    } catch (err) {
      console.error(err);
    } finally {
      setRefreshing(false);
    }
  };

  const handleNewGrievance = (resOrComplaint, stayInCitizenPortal = false) => {
    const isEnvelope = Boolean(resOrComplaint?.complaint);
    const complaint = isEnvelope ? resOrComplaint.complaint : resOrComplaint;
    const merged = isEnvelope ? Boolean(resOrComplaint.merged) : false;
    const previousCipi = isEnvelope ? resOrComplaint.previous_cipi : null;

    if (currentUser?.role === 'admin') {
      setComplaints((prev) => {
        const exists = prev.some((c) => c.complaint_id === complaint.complaint_id);
        return exists
          ? prev.map((c) => (c.complaint_id === complaint.complaint_id ? { ...c, ...complaint } : c))
          : [complaint, ...prev];
      });
      setSelectedComplaintId(complaint.complaint_id);
      handleSelectComplaint(complaint.complaint_id);
    }

    if (isEnvelope && resOrComplaint.kpis) {
      setKpis(resOrComplaint.kpis);
    } else {
      getKPIs().then(setKpis).catch(console.error);
    }

    if (merged) {
      showToast(
        `Duplicate merged into ${complaint.complaint_id} (×${complaint.report_count} reports · CIPI ${previousCipi} → ${complaint.cipi_score}).`
      );
    } else {
      showToast(`Saved complaint ${complaint.complaint_id} permanently.`);
    }

    if (!stayInCitizenPortal && currentUser?.role === 'admin') {
      setAdminTab('operations');
    }
  };

  const handleUpdateStatus = async (id, nextStatus, notes = '') => {
    setStatusUpdating(true);
    try {
      const res = await updateComplaintStatus(id, {
        status: nextStatus,
        notes,
        updated_by: currentUser?.name || 'Municipal Administrator',
      });

      const updatedComplaint = res.complaint;
      if (res.kpis) {
        setKpis(res.kpis);
      }

      setComplaints((prev) =>
        prev.map((c) => (c.complaint_id === updatedComplaint.complaint_id ? { ...c, ...updatedComplaint } : c))
      );
      setComplaintDetail((prev) =>
        prev && prev.complaint?.complaint_id === updatedComplaint.complaint_id
          ? { ...prev, complaint: updatedComplaint }
          : prev
      );

      const meta = getStatusMeta(updatedComplaint.status);
      showToast(`${updatedComplaint.complaint_id} updated to "${meta.label}".`);
    } catch (err) {
      console.error('Failed to update status:', err);
      showToast(err.response?.data?.detail || 'Failed to save status change.');
    } finally {
      setStatusUpdating(false);
    }
  };

  const handleDeletePhoto = async (id) => {
    setStatusUpdating(true);
    try {
      const res = await deleteComplaintPhoto(id);
      if (res.kpis) setKpis(res.kpis);
      const updatedComplaint = res.complaint;
      setComplaints((prev) =>
        prev.map((c) => (c.complaint_id === updatedComplaint.complaint_id ? { ...c, ...updatedComplaint } : c))
      );
      const refreshedDetail = await getComplaintDetail(id);
      setComplaintDetail(refreshedDetail);
      showToast(`Removed uploaded photo from ${id}.`);
    } catch (err) {
      console.error('Failed to remove photo:', err);
      showToast(err.response?.data?.detail || 'Failed to remove uploaded photo.');
    } finally {
      setStatusUpdating(false);
    }
  };

  const handleDeleteComplaint = async (id) => {
    setStatusUpdating(true);
    try {
      const res = await deleteComplaint(id);
      if (res.kpis) setKpis(res.kpis);
      const remaining = complaints.filter((c) => c.complaint_id !== id);
      setComplaints(remaining);

      if (remaining.length > 0) {
        await handleSelectComplaint(remaining[0].complaint_id);
      } else {
        setSelectedComplaintId(null);
        setComplaintDetail(null);
      }
      showToast(`Deleted complaint ${id} permanently.`);
    } catch (err) {
      console.error('Failed to delete complaint:', err);
      showToast(err.response?.data?.detail || 'Failed to delete complaint.');
    } finally {
      setStatusUpdating(false);
    }
  };

  const isAdmin = currentUser?.role === 'admin';
  const showAdminDashboard = isAdmin && adminViewMode === 'admin';

  return (
    <div style={{ minHeight: '100vh', display: 'flex', flexDirection: 'column' }}>
      {/* Top Application Header */}
      <header
        style={{
          background: 'var(--bg-secondary)',
          borderBottom: '1px solid var(--border-color)',
          padding: '14px 24px',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          flexWrap: 'wrap',
          gap: '14px',
          position: 'sticky',
          top: 0,
          zIndex: 1000,
        }}
      >
        {/* Brand */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          <div
            style={{
              width: '40px',
              height: '40px',
              borderRadius: '10px',
              background: 'linear-gradient(135deg, #06b6d4 0%, #3b82f6 100%)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              color: 'white',
              boxShadow: '0 4px 12px rgba(6, 182, 212, 0.3)',
            }}
          >
            <Building2 size={22} />
          </div>
          <div>
            <div style={{ fontSize: '18px', fontWeight: 800, letterSpacing: '-0.02em', color: '#f1f5f9' }}>
              SmartCivic <span style={{ color: '#06b6d4' }}>AI</span>
            </div>
            <div style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
              Explainable Municipal Infrastructure Decision Support System
            </div>
          </div>
        </div>

        {/* Center: Only the Single Admin can toggle between Admin Ops & Citizen Portal Preview */}
        {isAdmin && (
          <div
            style={{
              display: 'flex',
              background: 'var(--bg-primary)',
              padding: '4px',
              borderRadius: '10px',
              border: '1px solid var(--border-color)',
            }}
          >
            <button
              onClick={() => {
                setAdminViewMode('admin');
                handleRefresh();
              }}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '6px',
                padding: '6px 14px',
                borderRadius: '7px',
                fontSize: '12px',
                fontWeight: 700,
                background: adminViewMode === 'admin' ? '#06b6d4' : 'transparent',
                color: adminViewMode === 'admin' ? 'black' : 'var(--text-secondary)',
                transition: 'all 0.2s',
              }}
            >
              <Shield size={14} /> Municipal Admin Dashboard
            </button>
            <button
              onClick={() => setAdminViewMode('citizen')}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '6px',
                padding: '6px 14px',
                borderRadius: '7px',
                fontSize: '12px',
                fontWeight: 700,
                background: adminViewMode === 'citizen' ? '#06b6d4' : 'transparent',
                color: adminViewMode === 'citizen' ? 'black' : 'var(--text-secondary)',
                transition: 'all 0.2s',
              }}
            >
              <Users size={14} /> Citizen Portal Preview
            </button>
          </div>
        )}

        {/* Right Status & Session Controls */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '12px', flexWrap: 'wrap' }}>
          {currentUser ? (
            <>
              <div
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: '7px',
                  padding: '6px 12px',
                  borderRadius: '8px',
                  background: isAdmin ? 'rgba(249, 115, 22, 0.14)' : 'rgba(6, 182, 212, 0.14)',
                  border: `1px solid ${isAdmin ? 'rgba(249, 115, 22, 0.4)' : 'rgba(6, 182, 212, 0.4)'}`,
                  fontSize: '12px',
                  fontWeight: 700,
                  color: isAdmin ? '#fb923c' : '#38bdf8',
                }}
              >
                {isAdmin ? <Shield size={14} /> : <User size={14} />}
                <span>{currentUser.name}</span>
                <span style={{ opacity: 0.75, fontSize: '10px', textTransform: 'uppercase' }}>
                  ({isAdmin ? 'Only Admin' : 'Citizen'})
                </span>
              </div>

              <button
                onClick={handleRefresh}
                title="Refresh Data"
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: '6px',
                  padding: '6px 12px',
                  background: 'rgba(255,255,255,0.06)',
                  borderRadius: '8px',
                  color: 'var(--text-secondary)',
                  fontSize: '12px',
                  fontWeight: 600,
                }}
              >
                <RefreshCw size={13} className={refreshing ? 'spin' : ''} /> Refresh
              </button>

              <button
                onClick={handleLogout}
                title="Sign Out"
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: '6px',
                  padding: '6px 12px',
                  background: 'rgba(239, 68, 68, 0.14)',
                  border: '1px solid rgba(239, 68, 68, 0.35)',
                  borderRadius: '8px',
                  color: '#f87171',
                  fontSize: '12px',
                  fontWeight: 700,
                }}
              >
                <LogOut size={13} /> Logout
              </button>
            </>
          ) : (
            <div style={{ textAlign: 'right' }}>
              <div style={{ fontSize: '11px', color: '#10b981', fontWeight: 700, display: 'flex', alignItems: 'center', gap: '4px' }}>
                <span style={{ width: '7px', height: '7px', borderRadius: '50%', background: '#10b981' }} />
                SQLite Persistent Store
              </div>
              <div style={{ fontSize: '10px', color: 'var(--text-muted)' }}>Citizen & Admin Auth Enabled</div>
            </div>
          )}
        </div>
      </header>

      {/* Non-blocking status toast */}
      {toastMessage && (
        <div
          style={{
            position: 'fixed',
            bottom: '24px',
            right: '24px',
            zIndex: 2000,
            background: '#0f172a',
            border: '1px solid #06b6d4',
            color: '#f1f5f9',
            padding: '10px 16px',
            borderRadius: '10px',
            boxShadow: '0 10px 25px rgba(0,0,0,0.45)',
            display: 'flex',
            alignItems: 'center',
            gap: '8px',
            fontSize: '13px',
            fontWeight: 600,
          }}
        >
          <CheckCircle2 size={16} color="#10b981" />
          {toastMessage}
        </div>
      )}

      {/* Main Body */}
      <main style={{ flex: 1, padding: '24px', maxWidth: '1600px', width: '100%', margin: '0 auto' }}>
        {authChecking ? (
          <div style={{ textAlign: 'center', padding: '60px', color: 'var(--text-muted)' }}>
            Verifying session...
          </div>
        ) : !currentUser ? (
          <AuthPortal wards={config?.wards} onAuthSuccess={handleAuthSuccess} />
        ) : showAdminDashboard ? (
          <div>
            {/* KPI Header Cards */}
            <KPIHeader kpis={kpis} loading={loading} />

            {/* Admin Sub-Tabs Navigation */}
            <div
              style={{
                display: 'flex',
                gap: '10px',
                borderBottom: '1px solid var(--border-color)',
                paddingBottom: '12px',
                marginBottom: '20px',
              }}
            >
              <button
                onClick={() => setAdminTab('operations')}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: '6px',
                  padding: '8px 16px',
                  borderRadius: '8px',
                  fontSize: '13px',
                  fontWeight: 700,
                  background: adminTab === 'operations' ? 'rgba(6, 182, 212, 0.15)' : 'transparent',
                  color: adminTab === 'operations' ? '#06b6d4' : 'var(--text-secondary)',
                  border: adminTab === 'operations' ? '1px solid rgba(6, 182, 212, 0.4)' : '1px solid transparent',
                }}
              >
                <Activity size={15} /> 🗺️ Operations Map & Priority Queue
              </button>

              <button
                onClick={() => setAdminTab('simulator')}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: '6px',
                  padding: '8px 16px',
                  borderRadius: '8px',
                  fontSize: '13px',
                  fontWeight: 700,
                  background: adminTab === 'simulator' ? 'rgba(6, 182, 212, 0.15)' : 'transparent',
                  color: adminTab === 'simulator' ? '#06b6d4' : 'var(--text-secondary)',
                  border: adminTab === 'simulator' ? '1px solid rgba(6, 182, 212, 0.4)' : '1px solid transparent',
                }}
              >
                <Sparkles size={15} /> 📸 Grievance Ingestion Sandbox
              </button>
            </div>

            {/* Sub-Tab 1: Operations Map & Queue */}
            {adminTab === 'operations' && (
              <>
                {/* Master Ward Search & Selection Bar */}
                <WardSearchBar
                  selectedWard={selectedWard}
                  onSelectWard={setSelectedWard}
                  wards={config?.wards}
                  complaints={complaints}
                />

                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(480px, 1fr))', gap: '20px' }}>
                  <PuneMap
                    complaints={complaints}
                    pois={config?.critical_pois}
                    selectedComplaint={complaintDetail?.complaint}
                    onSelectComplaint={(id) => handleSelectComplaint(id, true)}
                    googleMapsKey={config?.google_maps_api_key}
                    selectedWard={selectedWard}
                    onSelectWard={setSelectedWard}
                    wards={config?.wards}
                  />

                  <PriorityQueue
                    complaints={complaints}
                    selectedComplaintId={selectedComplaintId}
                    onSelectComplaint={(id) => handleSelectComplaint(id, true)}
                    wards={config?.wards}
                    defectClasses={config?.defect_classes}
                    selectedWard={selectedWard}
                    onSelectWard={setSelectedWard}
                  />
                </div>

                {/* Deep-dive Inspector */}
                <div ref={inspectorRef} style={{ scrollMarginTop: '16px' }}>
                  <ComplaintInspector
                    detail={complaintDetail}
                    loading={inspectorLoading}
                    statusUpdating={statusUpdating}
                    onUpdateStatus={handleUpdateStatus}
                    onDeleteComplaint={handleDeleteComplaint}
                    onDeletePhoto={handleDeletePhoto}
                  />
                </div>
              </>
            )}

            {/* Sub-Tab 2: Simulator */}
            {adminTab === 'simulator' && (
              <GrievanceSimulator
                wards={config?.wards}
                defectClasses={config?.defect_classes}
                onGrievanceCreated={(c) => handleNewGrievance(c, false)}
              />
            )}
          </div>
        ) : (
          /* Citizen Portal (or Admin Preview of Citizen Portal) */
          <CitizenDashboard
            user={currentUser}
            wards={config?.wards}
            defectClasses={config?.defect_classes}
            kpis={kpis}
            onGrievanceSubmitted={(c) => handleNewGrievance(c, true)}
          />
        )}
      </main>

      {/* Footer */}
      <footer
        style={{
          borderTop: '1px solid var(--border-color)',
          padding: '16px 24px',
          fontSize: '12px',
          color: 'var(--text-muted)',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          flexWrap: 'wrap',
          gap: '8px',
          background: 'var(--bg-secondary)',
        }}
      >
        <div>SmartCivic AI · Municipal Infrastructure Prioritization Engine</div>
        <div>Pune Smart City IoT Telemetry (PSCDCL 103,205 Records) · TreeSHAP Explainability</div>
      </footer>
    </div>
  );
}
