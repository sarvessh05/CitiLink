import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { adminApi } from '../services/api';

export const LoginView: React.FC = () => {
  const navigate = useNavigate();
  const [username, setUsername] = useState<string>('admin');
  const [password, setPassword] = useState<string>('admin123');
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      await adminApi.login(username, password);
      navigate('/radar');
    } catch (err: any) {
      setError(err?.message || 'Login failed. Please verify credentials.');
    } finally {
      setLoading(false);
    }
  };

  const handleQuickDemoLogin = async () => {
    setLoading(true);
    try {
      await adminApi.login('admin', 'admin123');
      navigate('/radar');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-surface flex flex-col justify-center items-center p-4">
      <div className="max-w-md w-full bg-surface-container-lowest rounded-2xl border border-surface-container shadow-xl overflow-hidden">
        {/* Header */}
        <div className="bg-primary-container p-space-lg text-white text-center">
          <img src="/logo.png" alt="Urban Transit C Logo" className="w-16 h-16 mx-auto mb-2 object-contain rounded-xl shadow-md" />
          <h1 className="font-headline-sm text-headline-sm font-bold">CitiLink Control OCC</h1>
          <p className="font-body-sm text-body-sm text-on-primary-container text-[12px] mt-1">
            Municipal Transit Operations & Depot Administration
          </p>
        </div>

        {/* Login Form */}
        <div className="p-space-lg space-y-space-md">
          {error && (
            <div className="p-3 rounded-lg bg-red-50 border border-red-200 text-error text-[12px] flex items-center gap-2">
              <span className="material-symbols-outlined text-[18px]">error</span>
              <span>{error}</span>
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="text-[11px] font-bold uppercase text-outline block mb-1">
                Admin Username or Phone
              </label>
              <input
                type="text"
                required
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                placeholder="admin"
                className="w-full bg-surface-container-low p-2.5 rounded-lg text-body-sm text-on-surface border border-surface-container focus:border-secondary outline-none"
              />
            </div>

            <div>
              <label className="text-[11px] font-bold uppercase text-outline block mb-1">Password</label>
              <input
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
                className="w-full bg-surface-container-low p-2.5 rounded-lg text-body-sm text-on-surface border border-surface-container focus:border-secondary outline-none"
              />
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full py-3 px-4 rounded-xl bg-secondary hover:bg-blue-700 text-white font-bold text-[13px] shadow transition-all flex items-center justify-center gap-2"
            >
              {loading ? (
                <span>Authenticating with OCC...</span>
              ) : (
                <>
                  <span className="material-symbols-outlined text-[18px]">login</span>
                  <span>Sign In to OCC Terminal</span>
                </>
              )}
            </button>
          </form>

          {/* Quick Demo Access Button */}
          <div className="pt-space-xs border-t border-surface-container">
            <button
              type="button"
              onClick={handleQuickDemoLogin}
              className="w-full py-2 px-3 rounded-lg bg-surface-container-low hover:bg-surface-container text-secondary text-[12px] font-semibold transition-colors flex items-center justify-center gap-1.5"
            >
              <span className="material-symbols-outlined text-[16px]">bolt</span>
              <span>Quick 1-Click Demo Login (Admin Controller)</span>
            </button>
          </div>

          <div className="text-center text-[11px] text-outline">
            Nashik Municipal Smart City Transit Corporation (NMSCDCL)
          </div>
        </div>
      </div>
    </div>
  );
};
