import React, { useState } from 'react';
import {
  Shield,
  Users,
  Lock,
  Mail,
  User,
  Phone,
  MapPin,
  LogIn,
  UserPlus,
  AlertCircle,
  KeyRound,
} from 'lucide-react';
import { loginUser, registerCitizen } from '../../services/api';

export default function AuthPortal({ wards, onAuthSuccess }) {
  const [portal, setPortal] = useState('citizen'); // 'citizen' | 'admin'
  const [citizenMode, setCitizenMode] = useState('login'); // 'login' | 'register'

  const wardList = wards ? Object.keys(wards) : [];
  const defaultWard = wardList.includes('Shivajinagar - Ghole Road')
    ? 'Shivajinagar - Ghole Road'
    : wardList[0] || 'Shivajinagar - Ghole Road';

  // Form states
  const [identifier, setIdentifier] = useState('');
  const [password, setPassword] = useState('');
  const [name, setName] = useState('');
  const [phone, setPhone] = useState('');
  const [ward, setWard] = useState(defaultWard);

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const switchPortal = (nextPortal) => {
    setPortal(nextPortal);
    setError(null);
    setPassword('');
    setIdentifier('');
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError(null);

    try {
      let data;
      if (portal === 'citizen' && citizenMode === 'register') {
        data = await registerCitizen({
          name,
          email: identifier,
          password,
          phone,
          ward,
        });
      } else {
        data = await loginUser({
          identifier,
          password,
          portal,
        });
      }

      if (onAuthSuccess) {
        onAuthSuccess(data.token, data.user);
      }
    } catch (err) {
      setError(err.response?.data?.detail || 'Authentication failed. Please check your credentials.');
    } finally {
      setLoading(false);
    }
  };

  const fillDemoCitizen = () => {
    setPortal('citizen');
    setCitizenMode('login');
    setIdentifier('citizen@pune.gov.in');
    setPassword('citizen123');
    setError(null);
  };

  return (
    <div style={{ maxWidth: '480px', margin: '36px auto', padding: '0 16px' }}>
      <div
        style={{
          background: 'var(--bg-card)',
          borderRadius: '16px',
          border: '1px solid var(--border-color)',
          boxShadow: '0 16px 40px rgba(0,0,0,0.45)',
          overflow: 'hidden',
        }}
      >
        {/* Portal Switcher Header */}
        <div
          style={{
            display: 'grid',
            gridTemplateColumns: '1fr 1fr',
            background: '#0a101d',
            borderBottom: '1px solid var(--border-color)',
          }}
        >
          <button
            type="button"
            onClick={() => switchPortal('citizen')}
            style={{
              padding: '15px 12px',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              gap: '8px',
              fontSize: '13px',
              fontWeight: 700,
              background: portal === 'citizen' ? 'rgba(6, 182, 212, 0.14)' : 'transparent',
              color: portal === 'citizen' ? '#38bdf8' : 'var(--text-secondary)',
              borderBottom: portal === 'citizen' ? '2px solid #06b6d4' : '2px solid transparent',
            }}
          >
            <Users size={16} /> Citizen Login
          </button>

          <button
            type="button"
            onClick={() => switchPortal('admin')}
            style={{
              padding: '15px 12px',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              gap: '8px',
              fontSize: '13px',
              fontWeight: 700,
              background: portal === 'admin' ? 'rgba(249, 115, 22, 0.12)' : 'transparent',
              color: portal === 'admin' ? '#fb923c' : 'var(--text-secondary)',
              borderBottom: portal === 'admin' ? '2px solid #f97316' : '2px solid transparent',
            }}
          >
            <Shield size={16} /> Admin Login
          </button>
        </div>

        <div style={{ padding: '26px 28px' }}>
          {portal === 'citizen' ? (
            <>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '18px' }}>
                <div>
                  <h2 style={{ fontSize: '20px', fontWeight: 800, color: '#f1f5f9' }}>
                    {citizenMode === 'login' ? 'Citizen Portal Sign In' : 'Create Citizen Account'}
                  </h2>
                  <p style={{ fontSize: '12px', color: 'var(--text-muted)', marginTop: '2px' }}>
                    {citizenMode === 'login'
                      ? 'Submit defects and track repair progress'
                      : 'Register to report issues in your Pune ward'}
                  </p>
                </div>
              </div>

              {/* Login / Register Toggle */}
              <div
                style={{
                  display: 'grid',
                  gridTemplateColumns: '1fr 1fr',
                  gap: '6px',
                  background: '#0d1525',
                  padding: '4px',
                  borderRadius: '10px',
                  marginBottom: '18px',
                  border: '1px solid var(--border-color)',
                }}
              >
                <button
                  type="button"
                  onClick={() => {
                    setCitizenMode('login');
                    setError(null);
                  }}
                  style={{
                    padding: '7px',
                    borderRadius: '7px',
                    fontSize: '12px',
                    fontWeight: 700,
                    background: citizenMode === 'login' ? '#06b6d4' : 'transparent',
                    color: citizenMode === 'login' ? 'black' : 'var(--text-secondary)',
                  }}
                >
                  Sign In
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setCitizenMode('register');
                    setError(null);
                  }}
                  style={{
                    padding: '7px',
                    borderRadius: '7px',
                    fontSize: '12px',
                    fontWeight: 700,
                    background: citizenMode === 'register' ? '#06b6d4' : 'transparent',
                    color: citizenMode === 'register' ? 'black' : 'var(--text-secondary)',
                  }}
                >
                  Sign Up
                </button>
              </div>
            </>
          ) : (
            <div style={{ marginBottom: '18px' }}>
              <h2 style={{ fontSize: '20px', fontWeight: 800, color: '#f1f5f9' }}>
                Municipal Admin Sign In
              </h2>
              <p style={{ fontSize: '12px', color: 'var(--text-muted)', marginTop: '4px' }}>
                Restricted to the single authorized system administrator. Citizens cannot sign up as admins.
              </p>
            </div>
          )}

          <form onSubmit={handleSubmit}>
            {portal === 'citizen' && citizenMode === 'register' && (
              <>
                <label style={{ fontSize: '12px', fontWeight: 600, color: 'var(--text-secondary)', display: 'block', marginBottom: '6px' }}>
                  Full Name
                </label>
                <div style={{ position: 'relative', marginBottom: '14px' }}>
                  <User size={15} color="var(--text-muted)" style={{ position: 'absolute', left: '12px', top: '50%', transform: 'translateY(-50%)' }} />
                  <input
                    type="text"
                    placeholder="e.g. Sneha Kulkarni"
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    style={{ width: '100%', paddingLeft: '36px' }}
                    required
                  />
                </div>
              </>
            )}

            <label style={{ fontSize: '12px', fontWeight: 600, color: 'var(--text-secondary)', display: 'block', marginBottom: '6px' }}>
              {portal === 'admin' ? 'Admin Username' : 'Email Address'}
            </label>
            <div style={{ position: 'relative', marginBottom: '14px' }}>
              {portal === 'admin' ? (
                <KeyRound size={15} color="var(--text-muted)" style={{ position: 'absolute', left: '12px', top: '50%', transform: 'translateY(-50%)' }} />
              ) : (
                <Mail size={15} color="var(--text-muted)" style={{ position: 'absolute', left: '12px', top: '50%', transform: 'translateY(-50%)' }} />
              )}
              <input
                type={portal === 'admin' ? 'text' : 'email'}
                placeholder={portal === 'admin' ? 'Enter admin username' : 'you@example.com'}
                value={identifier}
                onChange={(e) => setIdentifier(e.target.value)}
                style={{ width: '100%', paddingLeft: '36px' }}
                required
              />
            </div>

            {portal === 'citizen' && citizenMode === 'register' && (
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '10px', marginBottom: '14px' }}>
                <div>
                  <label style={{ fontSize: '12px', fontWeight: 600, color: 'var(--text-secondary)', display: 'block', marginBottom: '6px' }}>
                    Home Ward
                  </label>
                  <div style={{ position: 'relative' }}>
                    <MapPin size={14} color="var(--text-muted)" style={{ position: 'absolute', left: '10px', top: '50%', transform: 'translateY(-50%)' }} />
                    <select
                      value={ward}
                      onChange={(e) => setWard(e.target.value)}
                      style={{ width: '100%', paddingLeft: '30px', fontSize: '12px' }}
                    >
                      {wardList.map((w) => (
                        <option key={w} value={w}>
                          {w}
                        </option>
                      ))}
                    </select>
                  </div>
                </div>

                <div>
                  <label style={{ fontSize: '12px', fontWeight: 600, color: 'var(--text-secondary)', display: 'block', marginBottom: '6px' }}>
                    Phone (Optional)
                  </label>
                  <div style={{ position: 'relative' }}>
                    <Phone size={14} color="var(--text-muted)" style={{ position: 'absolute', left: '10px', top: '50%', transform: 'translateY(-50%)' }} />
                    <input
                      type="tel"
                      placeholder="98XXXXXXXX"
                      value={phone}
                      onChange={(e) => setPhone(e.target.value)}
                      style={{ width: '100%', paddingLeft: '30px', fontSize: '12px' }}
                    />
                  </div>
                </div>
              </div>
            )}

            <label style={{ fontSize: '12px', fontWeight: 600, color: 'var(--text-secondary)', display: 'block', marginBottom: '6px' }}>
              Password
            </label>
            <div style={{ position: 'relative', marginBottom: '18px' }}>
              <Lock size={15} color="var(--text-muted)" style={{ position: 'absolute', left: '12px', top: '50%', transform: 'translateY(-50%)' }} />
              <input
                type="password"
                placeholder={citizenMode === 'register' && portal === 'citizen' ? 'Minimum 6 characters' : 'Enter password'}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                style={{ width: '100%', paddingLeft: '36px' }}
                required
              />
            </div>

            {error && (
              <div
                style={{
                  background: 'rgba(239, 68, 68, 0.14)',
                  border: '1px solid rgba(239, 68, 68, 0.35)',
                  color: '#f87171',
                  padding: '10px 12px',
                  borderRadius: '8px',
                  fontSize: '12px',
                  marginBottom: '14px',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '8px',
                }}
              >
                <AlertCircle size={15} /> {error}
              </div>
            )}

            <button
              type="submit"
              disabled={loading}
              style={{
                width: '100%',
                padding: '12px',
                borderRadius: '8px',
                fontWeight: 800,
                fontSize: '14px',
                color: portal === 'admin' ? 'black' : 'white',
                background:
                  portal === 'admin'
                    ? 'linear-gradient(135deg, #f97316 0%, #eab308 100%)'
                    : 'linear-gradient(135deg, #06b6d4 0%, #3b82f6 100%)',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                gap: '8px',
                opacity: loading ? 0.7 : 1,
              }}
            >
              {portal === 'citizen' && citizenMode === 'register' ? (
                <>
                  <UserPlus size={16} /> {loading ? 'Creating Account...' : 'Create Citizen Account'}
                </>
              ) : (
                <>
                  <LogIn size={16} /> {loading ? 'Signing In...' : portal === 'admin' ? 'Sign In as Admin' : 'Sign In to Citizen Portal'}
                </>
              )}
            </button>
          </form>

          {portal === 'citizen' && citizenMode === 'login' && (
            <div
              style={{
                marginTop: '16px',
                padding: '10px 12px',
                background: '#0d1525',
                borderRadius: '8px',
                border: '1px solid var(--border-color)',
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'center',
                gap: '8px',
                flexWrap: 'wrap',
              }}
            >
              <div style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
                Demo citizen: <strong style={{ color: '#cbd5e1' }}>citizen@pune.gov.in</strong> / <strong style={{ color: '#cbd5e1' }}>citizen123</strong>
              </div>
              <button
                type="button"
                onClick={fillDemoCitizen}
                style={{
                  fontSize: '11px',
                  fontWeight: 700,
                  padding: '4px 10px',
                  borderRadius: '6px',
                  background: 'rgba(6, 182, 212, 0.15)',
                  color: '#38bdf8',
                  border: '1px solid rgba(6, 182, 212, 0.35)',
                }}
              >
                Use Demo Citizen
              </button>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
