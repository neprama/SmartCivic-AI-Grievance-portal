import React, { useState, useEffect, useRef } from 'react';
import { MapContainer, TileLayer, CircleMarker, Popup, Tooltip, Marker, Circle, useMap } from 'react-leaflet';
import L from 'leaflet';
import { Layers, MapPin, Eye, Compass, X } from 'lucide-react';
import { getStatusMeta } from '../../utils/statusStyles';

// Fix standard Leaflet icon paths in React
delete L.Icon.Default.prototype._getIconUrl;
L.Icon.Default.mergeOptions({
  iconRetinaUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon-2x.png',
  iconUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon.png',
  shadowUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png',
});

// Custom POI icons
const hospitalIcon = new L.DivIcon({
  className: 'custom-poi-hospital',
  html: `<div style="background: #3b82f6; width: 26px; height: 26px; border-radius: 50%; display: flex; align-items: center; justify-content: center; color: white; font-weight: bold; border: 2px solid white; box-shadow: 0 2px 6px rgba(0,0,0,0.4); font-size: 14px;">🏥</div>`,
  iconSize: [26, 26],
  iconAnchor: [13, 13],
});

const schoolIcon = new L.DivIcon({
  className: 'custom-poi-school',
  html: `<div style="background: #a855f7; width: 26px; height: 26px; border-radius: 50%; display: flex; align-items: center; justify-content: center; color: white; font-weight: bold; border: 2px solid white; box-shadow: 0 2px 6px rgba(0,0,0,0.4); font-size: 14px;">🎓</div>`,
  iconSize: [26, 26],
  iconAnchor: [13, 13],
});

const transitIcon = new L.DivIcon({
  className: 'custom-poi-transit',
  html: `<div style="background: #06b6d4; width: 26px; height: 26px; border-radius: 50%; display: flex; align-items: center; justify-content: center; color: white; font-weight: bold; border: 2px solid white; box-shadow: 0 2px 6px rgba(0,0,0,0.4); font-size: 14px;">🚆</div>`,
  iconSize: [26, 26],
  iconAnchor: [13, 13],
});

// Component to dynamically animate and fly to selected ward coordinates
function MapViewUpdater({ center, zoom }) {
  const map = useMap();
  const prevCoordRef = useRef(null);

  useEffect(() => {
    if (!center || !map) return;
    const lat = center[0];
    const lon = center[1];
    if (
      !prevCoordRef.current ||
      prevCoordRef.current[0] !== lat ||
      prevCoordRef.current[1] !== lon ||
      prevCoordRef.current[2] !== zoom
    ) {
      prevCoordRef.current = [lat, lon, zoom];
      map.flyTo([lat, lon], zoom, { duration: 1.2 });
    }
  }, [center, zoom, map]);

  return null;
}

export default function PuneMap({
  complaints = [],
  pois,
  selectedComplaint,
  onSelectComplaint,
  googleMapsKey,
  selectedWard = 'All',
  onSelectWard,
  wards,
}) {
  // Default to Google Roadmap if key present, else Esri World Street Map (NEVER CartoDB)
  const [mapStyle, setMapStyle] = useState('google_road');
  const [showPOIs, setShowPOIs] = useState(true);

  const puneCenter = [18.5204, 73.8567];

  // Resolve current center and zoom based on selected ward
  const activeWardMeta = selectedWard !== 'All' && wards ? wards[selectedWard] : null;
  const currentCenter = activeWardMeta?.center ? [activeWardMeta.center[0], activeWardMeta.center[1]] : puneCenter;
  const currentZoom = selectedWard !== 'All' ? 14 : 12;

  // Filter complaints on map by selected ward
  const visibleComplaints = selectedWard !== 'All'
    ? complaints.filter((c) => c.ward === selectedWard)
    : complaints;

  // Clean tile definitions (Zero watermark)
  const getTileUrl = () => {
    const keyParam = googleMapsKey ? `&key=${googleMapsKey}` : '';
    switch (mapStyle) {
      case 'google_sat':
        return `https://mt1.google.com/vt/lyrs=s&x={x}&y={y}&z={z}${keyParam}`;
      case 'google_hybrid':
        return `https://mt1.google.com/vt/lyrs=y&x={x}&y={y}&z={z}${keyParam}`;
      case 'google_traffic':
        return `https://mt1.google.com/vt/lyrs=m,traffic&x={x}&y={y}&z={z}${keyParam}`;
      case 'esri_streets':
        return 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}';
      case 'osm':
        return 'https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png';
      case 'google_road':
      default:
        return `https://mt1.google.com/vt/lyrs=m&x={x}&y={y}&z={z}${keyParam}`;
    }
  };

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

  return (
    <div
      style={{
        background: 'var(--bg-card)',
        borderRadius: '14px',
        border: '1px solid var(--border-color)',
        padding: '16px',
        position: 'relative',
        display: 'flex',
        flexDirection: 'column',
        height: '580px',
      }}
    >
      {/* Map Controls Header */}
      <div
        style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          marginBottom: '12px',
          flexWrap: 'wrap',
          gap: '10px',
        }}
      >
        <div>
          <h3 style={{ fontSize: '16px', fontWeight: 700, display: 'flex', alignItems: 'center', gap: '8px' }}>
            <MapPin size={18} color="#06b6d4" />
            Pune Geospatial Priority Map
          </h3>
          <p style={{ fontSize: '12px', color: 'var(--text-muted)' }}>
            {selectedWard !== 'All' ? (
              <span style={{ color: '#38bdf8', fontWeight: 600 }}>
                📍 Focused on {selectedWard} Ward ({activeWardMeta?.zone || 'Zone'}) · Showing {visibleComplaints.length} grievances
              </span>
            ) : (
              `Showing ${visibleComplaints.length} active grievances across all Pune wards`
            )}
          </p>
        </div>

        {/* Controls: Ward Selector, POI toggle, Map style */}
        <div style={{ display: 'flex', gap: '8px', alignItems: 'center', flexWrap: 'wrap' }}>
          {/* Direct Ward Selector Dropdown on Map */}
          <div style={{ display: 'flex', alignItems: 'center', gap: '5px' }}>
            <Compass size={15} color="#06b6d4" />
            <select
              value={selectedWard}
              onChange={(e) => onSelectWard && onSelectWard(e.target.value)}
              style={{
                fontSize: '12px',
                padding: '6px 10px',
                background: '#0d1525',
                color: '#38bdf8',
                fontWeight: 700,
                border: '1px solid #06b6d4',
                borderRadius: '6px',
                cursor: 'pointer',
                maxWidth: '200px',
              }}
            >
              <option value="All">🏙️ All Pune Wards</option>
              {wards &&
                Object.keys(wards).map((w) => (
                  <option key={w} value={w}>
                    📍 {w}
                  </option>
                ))}
            </select>
            {selectedWard !== 'All' && (
              <button
                onClick={() => onSelectWard && onSelectWard('All')}
                title="Reset to All Pune Wards"
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: '3px',
                  padding: '5px 8px',
                  background: 'rgba(239, 68, 68, 0.2)',
                  border: '1px solid rgba(239, 68, 68, 0.4)',
                  color: '#f87171',
                  borderRadius: '6px',
                  fontSize: '11px',
                  fontWeight: 700,
                  cursor: 'pointer',
                }}
              >
                <X size={12} /> Reset
              </button>
            )}
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '5px' }}>
            <Layers size={15} color="var(--text-secondary)" />
            <select
              value={mapStyle}
              onChange={(e) => setMapStyle(e.target.value)}
              style={{ fontSize: '12px', padding: '6px 10px', background: '#0d1525', color: '#f1f5f9' }}
            >
              <option value="google_road">Google Maps (Roads)</option>
              <option value="google_sat">Google Satellite</option>
              <option value="google_hybrid">Google Hybrid</option>
              <option value="google_traffic">Google Live Traffic</option>
              <option value="esri_streets">Esri World Street Map (Clean)</option>
              <option value="osm">OpenStreetMap</option>
            </select>
          </div>

          <label style={{ display: 'flex', alignItems: 'center', gap: '4px', fontSize: '12px', color: 'var(--text-secondary)', cursor: 'pointer', marginLeft: '4px' }}>
            <input type="checkbox" checked={showPOIs} onChange={(e) => setShowPOIs(e.target.checked)} />
            POIs
          </label>
        </div>
      </div>

      {/* Map View */}
      <div style={{ flex: 1, minHeight: 0, borderRadius: '10px', overflow: 'hidden' }}>
        <MapContainer center={puneCenter} zoom={12} scrollWheelZoom={true} style={{ height: '100%', width: '100%' }}>
          {/* Dynamic pan/zoom controller */}
          <MapViewUpdater center={currentCenter} zoom={currentZoom} />

          <TileLayer
            key={mapStyle}
            url={getTileUrl()}
            attribution='&copy; Google Maps / Esri / OpenStreetMap'
            maxZoom={20}
          />

          {/* Highlight Ward Zone Boundary if Ward Selected */}
          {selectedWard !== 'All' && activeWardMeta?.center && (
            <Circle
              center={[activeWardMeta.center[0], activeWardMeta.center[1]]}
              radius={1800}
              pathOptions={{
                color: '#06b6d4',
                fillColor: '#06b6d4',
                fillOpacity: 0.08,
                weight: 2,
                dashArray: '6, 6',
              }}
            >
              <Popup>
                <div style={{ padding: '6px', color: '#0f172a' }}>
                  <strong style={{ fontSize: '13px', color: '#0284c7' }}>📍 {selectedWard} Ward</strong>
                  <div style={{ fontSize: '11px', marginTop: '2px' }}>{activeWardMeta.zone}</div>
                  <div style={{ fontSize: '11px', color: '#64748b' }}>Officer: {activeWardMeta.officer}</div>
                  <div style={{ fontSize: '11px', marginTop: '4px', fontWeight: 600 }}>
                    Active Issues: {visibleComplaints.length}
                  </div>
                </div>
              </Popup>
            </Circle>
          )}

          {/* Render Critical Infrastructure POIs */}
          {showPOIs && pois && (
            <>
              {pois.hospitals?.map((h, idx) => (
                <Marker key={`hosp-${idx}`} position={[h.lat, h.lon]} icon={hospitalIcon}>
                  <Popup>
                    <div style={{ padding: '4px' }}>
                      <strong style={{ color: '#60a5fa' }}>🏥 Hospital: {h.name}</strong>
                      <div style={{ fontSize: '11px', color: '#94a3b8' }}>High-Vulnerability Medical Corridor</div>
                    </div>
                  </Popup>
                </Marker>
              ))}

              {pois.schools?.map((s, idx) => (
                <Marker key={`sch-${idx}`} position={[s.lat, s.lon]} icon={schoolIcon}>
                  <Popup>
                    <div style={{ padding: '4px' }}>
                      <strong style={{ color: '#c084fc' }}>🎓 School/Campus: {s.name}</strong>
                      <div style={{ fontSize: '11px', color: '#94a3b8' }}>Pedestrian & Student Safety Zone</div>
                    </div>
                  </Popup>
                </Marker>
              ))}

              {pois.transit_hubs?.map((t, idx) => (
                <Marker key={`tr-${idx}`} position={[t.lat, t.lon]} icon={transitIcon}>
                  <Popup>
                    <div style={{ padding: '4px' }}>
                      <strong style={{ color: '#38bdf8' }}>🚆 Transit Hub: {t.name}</strong>
                      <div style={{ fontSize: '11px', color: '#94a3b8' }}>High Passenger Density Zone</div>
                    </div>
                  </Popup>
                </Marker>
              ))}
            </>
          )}

          {/* Render Complaints */}
          {visibleComplaints.map((c) => {
            const isSelected = selectedComplaint && selectedComplaint.complaint_id === c.complaint_id;
            const statusKey = (c.status || 'OPEN').toUpperCase();
            const isFixed = statusKey === 'FIXED';
            const color = isFixed ? '#10b981' : getTierColor(c.priority_tier);

            return (
              <CircleMarker
                key={c.complaint_id}
                center={[c.latitude, c.longitude]}
                radius={isSelected ? 10 : isFixed ? 5 : c.priority_tier === 'CRITICAL' ? 8 : 6}
                pathOptions={{
                  color: isSelected ? '#ffffff' : color,
                  fillColor: color,
                  fillOpacity: isSelected ? 0.95 : isFixed ? 0.4 : 0.8,
                  weight: isSelected ? 3 : 1.5,
                }}
                eventHandlers={{
                  click: () => onSelectComplaint(c.complaint_id),
                }}
              >
                <Tooltip direction="top" offset={[0, -6]}>
                  <div style={{ fontSize: '12px' }}>
                    <strong>{c.complaint_id}</strong>
                    {(c.report_count || 1) > 1 ? ` (×${c.report_count} reports)` : ''}: {c.defect_label}
                    <br />
                    <span style={{ color }}>
                      CIPI: {c.cipi_score} ({c.priority_tier}) · {statusKey.replace('_', ' ')}
                    </span>
                  </div>
                </Tooltip>

                <Popup>
                  <div style={{ minWidth: '185px', padding: '6px' }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '6px', gap: '6px' }}>
                      <span style={{ fontWeight: 800, fontSize: '13px' }}>{c.complaint_id}</span>
                      <span style={{ fontSize: '10px', fontWeight: 700, color: getStatusMeta(statusKey).color, padding: '2px 6px', borderRadius: '999px', background: getStatusMeta(statusKey).bg }}>
                        {getStatusMeta(statusKey).label}
                      </span>
                    </div>
                    <div style={{ fontSize: '11px', fontWeight: 700, color, marginBottom: '4px' }}>
                      CIPI {c.cipi_score} · {c.priority_tier}
                      {(c.report_count || 1) > 1 ? ` · ×${c.report_count} Merged` : ''}
                    </div>
                    <div style={{ fontSize: '12px', fontWeight: 600, color: '#f1f5f9' }}>{c.defect_label}</div>
                    <div style={{ fontSize: '11px', color: '#94a3b8', margin: '4px 0' }}>
                      📍 {c.ward} | {c.junction_name}
                    </div>
                    <div style={{ fontSize: '11px', color: '#94a3b8' }}>
                      🏥 Hospital: {c.dist_hospital_m ? Math.round(c.dist_hospital_m) : '?'}m away
                    </div>
                    <button
                      onClick={() => onSelectComplaint(c.complaint_id)}
                      style={{
                        marginTop: '8px',
                        width: '100%',
                        padding: '6px',
                        background: '#06b6d4',
                        color: 'white',
                        borderRadius: '6px',
                        fontWeight: 600,
                        fontSize: '11px',
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'center',
                        gap: '4px',
                      }}
                    >
                      <Eye size={13} /> Deep-Dive Inspect
                    </button>
                  </div>
                </Popup>
              </CircleMarker>
            );
          })}
        </MapContainer>
      </div>
    </div>
  );
}
