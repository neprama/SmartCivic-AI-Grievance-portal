import React, { useState, useMemo, useRef, useEffect } from 'react';
import { Search, MapPin, X, Compass, CheckCircle2, ChevronRight } from 'lucide-react';

export default function WardSearchBar({
  selectedWard = 'All',
  onSelectWard,
  wards = {},
  complaints = [],
}) {
  const [query, setQuery] = useState('');
  const [isOpen, setIsOpen] = useState(false);
  const containerRef = useRef(null);

  // Calculate complaint counts per ward
  const wardCounts = useMemo(() => {
    const counts = {};
    complaints.forEach((c) => {
      counts[c.ward] = (counts[c.ward] || 0) + 1;
    });
    return counts;
  }, [complaints]);

  // Filtered ward list based on search query
  const filteredWards = useMemo(() => {
    if (!wards) return [];
    const wardEntries = Object.entries(wards).map(([name, meta]) => ({
      name,
      ...meta,
      count: wardCounts[name] || 0,
    }));

    if (!query.trim()) return wardEntries;

    const q = query.toLowerCase().trim();
    return wardEntries.filter(
      (w) =>
        w.name.toLowerCase().includes(q) ||
        (w.zone && w.zone.toLowerCase().includes(q)) ||
        (w.officer && w.officer.toLowerCase().includes(q))
    );
  }, [wards, wardCounts, query]);

  // Close dropdown when clicking outside
  useEffect(() => {
    const handleClickOutside = (e) => {
      if (containerRef.current && !containerRef.current.contains(e.target)) {
        setIsOpen(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  const handleSelect = (wardName) => {
    onSelectWard && onSelectWard(wardName);
    setQuery('');
    setIsOpen(false);
  };

  const handleClear = () => {
    onSelectWard && onSelectWard('All');
    setQuery('');
  };

  const activeWardMeta = selectedWard !== 'All' && wards ? wards[selectedWard] : null;

  return (
    <div
      ref={containerRef}
      style={{
        background: 'var(--bg-card)',
        borderRadius: '14px',
        border: '1px solid var(--border-color)',
        padding: '16px 20px',
        marginBottom: '20px',
        boxShadow: '0 4px 20px rgba(0,0,0,0.2)',
      }}
    >
      {/* Search Input Row */}
      <div
        style={{
          display: 'flex',
          alignItems: 'center',
          gap: '12px',
          flexWrap: 'wrap',
          position: 'relative',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', minWidth: '170px' }}>
          <Compass size={20} color="#06b6d4" />
          <span style={{ fontSize: '14px', fontWeight: 700, color: '#f1f5f9' }}>
            Ward Navigator
          </span>
        </div>

        {/* Search Bar Input */}
        <div style={{ flex: 1, minWidth: '280px', position: 'relative' }}>
          <Search
            size={16}
            color="var(--text-muted)"
            style={{ position: 'absolute', left: '12px', top: '50%', transform: 'translateY(-50%)' }}
          />
          <input
            type="text"
            placeholder="Search any Pune ward or locality (e.g., Kothrud, Baner, Viman Nagar, Katraj, Warje, Swargate)..."
            value={query}
            onChange={(e) => {
              setQuery(e.target.value);
              setIsOpen(true);
            }}
            onFocus={() => setIsOpen(true)}
            style={{
              width: '100%',
              paddingLeft: '38px',
              paddingRight: query ? '38px' : '14px',
              paddingTop: '10px',
              paddingBottom: '10px',
              fontSize: '13px',
              background: '#0d1525',
              border: isOpen ? '1px solid #06b6d4' : '1px solid var(--border-color)',
              borderRadius: '8px',
              color: '#f1f5f9',
              outline: 'none',
              transition: 'border 0.2s',
            }}
          />
          {query && (
            <button
              onClick={() => setQuery('')}
              style={{
                position: 'absolute',
                right: '10px',
                top: '50%',
                transform: 'translateY(-50%)',
                background: 'transparent',
                border: 'none',
                color: 'var(--text-muted)',
                cursor: 'pointer',
                padding: '4px',
              }}
            >
              <X size={15} />
            </button>
          )}

          {/* Autocomplete Dropdown */}
          {isOpen && (
            <div
              style={{
                position: 'absolute',
                top: '100%',
                left: 0,
                right: 0,
                marginTop: '6px',
                background: '#0a101d',
                border: '1px solid #06b6d4',
                borderRadius: '10px',
                maxHeight: '320px',
                overflowY: 'auto',
                zIndex: 1050,
                boxShadow: '0 12px 30px rgba(0,0,0,0.6)',
              }}
            >
              <div
                style={{
                  padding: '8px 14px',
                  fontSize: '11px',
                  fontWeight: 700,
                  color: 'var(--text-muted)',
                  borderBottom: '1px solid var(--border-color)',
                  display: 'flex',
                  justifyContent: 'space-between',
                }}
              >
                <span>MATCHING PUNE MUNICIPAL WARDS ({filteredWards.length})</span>
                <span>Select to fly camera & filter queue</span>
              </div>

              {/* All Wards Option */}
              <div
                onClick={() => handleSelect('All')}
                style={{
                  padding: '10px 14px',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'space-between',
                  cursor: 'pointer',
                  borderBottom: '1px solid rgba(255,255,255,0.05)',
                  background: selectedWard === 'All' ? 'rgba(6, 182, 212, 0.15)' : 'transparent',
                  transition: 'background 0.15s',
                }}
                onMouseEnter={(e) => (e.currentTarget.style.background = 'rgba(6, 182, 212, 0.1)')}
                onMouseLeave={(e) =>
                  (e.currentTarget.style.background =
                    selectedWard === 'All' ? 'rgba(6, 182, 212, 0.15)' : 'transparent')
                }
              >
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <span style={{ fontSize: '15px' }}>🏙️</span>
                  <div>
                    <div style={{ fontSize: '13px', fontWeight: 700, color: '#f1f5f9' }}>
                      All Pune Municipal Wards
                    </div>
                    <div style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
                      Complete PMC jurisdiction overview
                    </div>
                  </div>
                </div>
                <span
                  style={{
                    fontSize: '11px',
                    padding: '2px 8px',
                    borderRadius: '10px',
                    background: 'rgba(255,255,255,0.1)',
                    color: '#f1f5f9',
                    fontWeight: 600,
                  }}
                >
                  {complaints.length} Total
                </span>
              </div>

              {/* Ward Results */}
              {filteredWards.length > 0 ? (
                filteredWards.map((w) => {
                  const isSelected = selectedWard === w.name;
                  return (
                    <div
                      key={w.name}
                      onClick={() => handleSelect(w.name)}
                      style={{
                        padding: '10px 14px',
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'space-between',
                        cursor: 'pointer',
                        borderBottom: '1px solid rgba(255,255,255,0.04)',
                        background: isSelected ? 'rgba(6, 182, 212, 0.15)' : 'transparent',
                        transition: 'background 0.15s',
                      }}
                      onMouseEnter={(e) =>
                        (e.currentTarget.style.background = 'rgba(6, 182, 212, 0.1)')
                      }
                      onMouseLeave={(e) =>
                        (e.currentTarget.style.background = isSelected
                          ? 'rgba(6, 182, 212, 0.15)'
                          : 'transparent')
                      }
                    >
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                        <MapPin size={16} color={isSelected ? '#06b6d4' : '#38bdf8'} />
                        <div>
                          <div style={{ fontSize: '13px', fontWeight: 700, color: '#f1f5f9' }}>
                            {w.name}
                          </div>
                          <div style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
                            {w.zone} · {w.officer}
                          </div>
                        </div>
                      </div>

                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                        <span
                          style={{
                            fontSize: '11px',
                            padding: '3px 8px',
                            borderRadius: '10px',
                            background:
                              w.count > 0 ? 'rgba(6, 182, 212, 0.2)' : 'rgba(255,255,255,0.06)',
                            color: w.count > 0 ? '#38bdf8' : 'var(--text-muted)',
                            fontWeight: 700,
                          }}
                        >
                          {w.count} {w.count === 1 ? 'grievance' : 'grievances'}
                        </span>
                        <ChevronRight size={14} color="var(--text-muted)" />
                      </div>
                    </div>
                  );
                })
              ) : (
                <div style={{ padding: '16px', textAlign: 'center', color: 'var(--text-muted)', fontSize: '12px' }}>
                  No Pune ward found matching "{query}". Try "Kothrud", "Aundh", "Baner", or "Hadapsar".
                </div>
              )}
            </div>
          )}
        </div>

        {/* Clear Filter Button if Ward Selected */}
        {selectedWard !== 'All' && (
          <button
            onClick={handleClear}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              padding: '8px 14px',
              borderRadius: '8px',
              background: 'rgba(239, 68, 68, 0.15)',
              border: '1px solid rgba(239, 68, 68, 0.4)',
              color: '#f87171',
              fontSize: '12px',
              fontWeight: 700,
              cursor: 'pointer',
              transition: 'all 0.2s',
            }}
          >
            <X size={14} /> Clear Ward Filter
          </button>
        )}
      </div>

      {/* Quick Select Ward Chips */}
      <div
        style={{
          display: 'flex',
          gap: '8px',
          overflowX: 'auto',
          paddingTop: '12px',
          paddingBottom: '4px',
          alignItems: 'center',
        }}
      >
        <span style={{ fontSize: '11px', fontWeight: 600, color: 'var(--text-muted)', whiteSpace: 'nowrap' }}>
          Quick Select:
        </span>

        {/* All Wards Pill */}
        <button
          onClick={() => onSelectWard && onSelectWard('All')}
          style={{
            padding: '4px 12px',
            borderRadius: '20px',
            fontSize: '11px',
            fontWeight: 700,
            whiteSpace: 'nowrap',
            background: selectedWard === 'All' ? '#06b6d4' : 'rgba(255,255,255,0.06)',
            color: selectedWard === 'All' ? '#000' : 'var(--text-secondary)',
            border: selectedWard === 'All' ? '1px solid #06b6d4' : '1px solid transparent',
            cursor: 'pointer',
            transition: 'all 0.2s',
          }}
        >
          🏙️ All Wards ({complaints.length})
        </button>

        {wards &&
          Object.entries(wards).map(([name, meta]) => {
            const count = wardCounts[name] || 0;
            const isSelected = selectedWard === name;
            // Short display name for chips
            const shortName = name.split(' - ')[0];

            return (
              <button
                key={name}
                onClick={() => onSelectWard && onSelectWard(name)}
                title={`${name} (${meta.zone}) · ${count} Grievances`}
                style={{
                  padding: '4px 12px',
                  borderRadius: '20px',
                  fontSize: '11px',
                  fontWeight: 600,
                  whiteSpace: 'nowrap',
                  background: isSelected ? '#06b6d4' : 'rgba(255,255,255,0.06)',
                  color: isSelected ? '#000' : 'var(--text-secondary)',
                  border: isSelected ? '1px solid #06b6d4' : '1px solid transparent',
                  cursor: 'pointer',
                  transition: 'all 0.2s',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '4px',
                }}
              >
                <span>📍 {shortName}</span>
                <span
                  style={{
                    fontSize: '10px',
                    opacity: isSelected ? 0.9 : 0.6,
                    fontWeight: 700,
                  }}
                >
                  ({count})
                </span>
              </button>
            );
          })}
      </div>

      {/* Active Ward Notification Bar */}
      {selectedWard !== 'All' && activeWardMeta && (
        <div
          style={{
            marginTop: '12px',
            padding: '8px 14px',
            borderRadius: '8px',
            background: 'rgba(6, 182, 212, 0.1)',
            border: '1px solid rgba(6, 182, 212, 0.3)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            flexWrap: 'wrap',
            gap: '8px',
            fontSize: '12px',
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <span style={{ color: '#06b6d4', fontWeight: 800 }}>📍 ACTIVE SELECTION:</span>
            <span style={{ color: '#f1f5f9', fontWeight: 700 }}>{selectedWard} Ward</span>
            <span style={{ color: 'var(--text-muted)' }}>
              ({activeWardMeta.zone}) · Executive Engineer: <strong style={{ color: '#38bdf8' }}>{activeWardMeta.officer}</strong>
            </span>
          </div>

          <div style={{ color: '#10b981', fontWeight: 700, display: 'flex', alignItems: 'center', gap: '6px' }}>
            <CheckCircle2 size={14} /> Map camera centered & priority queue filtered ({wardCounts[selectedWard] || 0} issues)
          </div>
        </div>
      )}
    </div>
  );
}
