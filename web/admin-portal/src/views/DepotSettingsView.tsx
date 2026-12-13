import React, { useState } from 'react';
import { getApiBaseUrl, setApiBaseUrl } from '../services/api';

export const DepotSettingsView: React.FC = () => {
  const [apiUrl, setApiUrl] = useState<string>(getApiBaseUrl());
  const [pingStatus, setPingStatus] = useState<string | null>(null);
  const [isPinging, setIsPinging] = useState<boolean>(false);
  const [sirenEnabled, setSirenEnabled] = useState<boolean>(true);
  const [toastMessage, setToastMessage] = useState<string | null>(null);

  const handleTestPing = async () => {
    setIsPinging(true);
    setPingStatus('Testing connection to backend API...');
    try {
      const start = performance.now();
      const res = await fetch(`${apiUrl}/api/v1/health`, { method: 'GET' });
      const elapsed = Math.round(performance.now() - start);
      if (res.ok) {
        setPingStatus(`Connected successfully! Ping: ${elapsed}ms (HTTP 200 OK)`);
      } else {
        setPingStatus(`Server reachable but returned HTTP ${res.status}.`);
      }
    } catch (err: any) {
      setPingStatus(`Connection failed or backend offline. Using resilient standalone mock data.`);
    } finally {
      setIsPinging(false);
    }
  };

  const handleSave = (e: React.FormEvent) => {
    e.preventDefault();
    setApiBaseUrl(apiUrl);
    setToastMessage('Depot Settings and Gateway Base URL saved successfully.');
    setTimeout(() => setToastMessage(null), 4000);
  };

  return (
    <div className="flex-1 flex flex-col min-h-screen bg-surface">
      {/* Toast */}
      {toastMessage && (
        <div className="fixed top-20 right-8 z-50 bg-inverse-surface text-inverse-on-surface px-4 py-3 rounded-xl shadow-xl flex items-center gap-3 border border-outline/30 animate-bounce">
          <span className="material-symbols-outlined text-[20px] text-secondary-fixed">tune</span>
          <span className="text-[13px] font-medium">{toastMessage}</span>
        </div>
      )}

      <div className="p-space-lg space-y-space-md max-w-4xl">
        <div className="bg-surface-container-lowest p-space-md rounded-2xl border border-surface-container">
          <h1 className="font-title-lg text-title-lg font-bold text-on-surface">Depot Settings & Telemetry APIs</h1>
          <p className="font-body-sm text-body-sm text-outline">
            FastAPI transit backend gateway, WebSocket telemetry broker, and emergency contact registry
          </p>
        </div>

        <form onSubmit={handleSave} className="space-y-space-md">
          {/* Backend Gateway */}
          <div className="bg-surface-container-lowest p-space-lg rounded-2xl border border-surface-container space-y-space-sm">
            <h2 className="font-title-lg text-title-lg font-bold text-on-surface flex items-center gap-2">
              <span className="material-symbols-outlined text-[20px] text-secondary">dns</span>
              <span>FastAPI Backend Transit Gateway URL</span>
            </h2>
            <p className="font-body-sm text-body-sm text-outline">
              Endpoint for live bus coordinates, PIN verifications, and student pass KYC APIs
            </p>

            <div className="space-y-3 pt-2">
              <div>
                <label className="text-[11px] font-bold uppercase text-outline block mb-1">
                  API Server Base URL
                </label>
                <div className="flex items-center gap-2">
                  <input
                    type="text"
                    value={apiUrl}
                    onChange={(e) => setApiUrl(e.target.value)}
                    placeholder="http://localhost:8000 or http://192.168.x.x:8000"
                    className="flex-1 bg-surface-container-low p-2.5 rounded-lg text-body-sm font-mono text-on-surface border border-surface-container outline-none"
                  />
                  <button
                    type="button"
                    onClick={handleTestPing}
                    disabled={isPinging}
                    className="py-2.5 px-4 rounded-lg bg-surface-container-high hover:bg-surface-container text-on-surface font-bold text-[12px] transition-colors flex items-center gap-1.5 whitespace-nowrap"
                  >
                    <span className="material-symbols-outlined text-[16px]">network_ping</span>
                    <span>{isPinging ? 'Pinging...' : 'Test Ping'}</span>
                  </button>
                </div>
              </div>

              {pingStatus && (
                <div
                  className={`p-3 rounded-lg text-[12px] flex items-center gap-2 font-medium ${
                    pingStatus.includes('Connected')
                      ? 'bg-emerald-50 text-emerald-800 border border-emerald-300'
                      : 'bg-amber-50 text-amber-900 border border-amber-300'
                  }`}
                >
                  <span className="material-symbols-outlined text-[18px]">
                    {pingStatus.includes('Connected') ? 'check_circle' : 'info'}
                  </span>
                  <span>{pingStatus}</span>
                </div>
              )}
            </div>
          </div>

          {/* OCC Alerts & Sirens */}
          <div className="bg-surface-container-lowest p-space-lg rounded-2xl border border-surface-container space-y-space-sm">
            <h2 className="font-title-lg text-title-lg font-bold text-on-surface flex items-center gap-2">
              <span className="material-symbols-outlined text-[20px] text-error">crisis_alert</span>
              <span>OCC Safety & Audio Distresses</span>
            </h2>

            <div className="space-y-3 pt-2">
              <label className="flex items-center gap-3 cursor-pointer">
                <input
                  type="checkbox"
                  checked={sirenEnabled}
                  onChange={(e) => setSirenEnabled(e.target.checked)}
                  className="w-4 h-4 accent-error cursor-pointer"
                />
                <div>
                  <span className="font-bold text-[13px] text-on-surface block">Audible High-Priority SOS Siren</span>
                  <span className="text-[11px] text-outline">
                    Play browser audio chime when a passenger triggers the in-transit SOS distress button
                  </span>
                </div>
              </label>
            </div>
          </div>

          {/* Emergency Hotlines */}
          <div className="bg-surface-container-lowest p-space-lg rounded-2xl border border-surface-container space-y-space-sm">
            <h2 className="font-title-lg text-title-lg font-bold text-on-surface flex items-center gap-2">
              <span className="material-symbols-outlined text-[20px] text-secondary">contact_phone</span>
              <span>Emergency Hotlines & Transit Registry</span>
            </h2>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-space-md pt-2">
              <div className="p-space-md bg-surface-container-low rounded-xl">
                <span className="text-[11px] font-bold text-outline uppercase block">National Transit Police</span>
                <span className="text-[18px] font-bold text-error block mt-1">112</span>
                <span className="text-[11px] text-outline">Direct Police Control Room Link</span>
              </div>

              <div className="p-space-md bg-surface-container-low rounded-xl">
                <span className="text-[11px] font-bold text-outline uppercase block">Takkar Bazaar OCC Hotline</span>
                <span className="text-[18px] font-bold text-secondary block mt-1">0253-2309308</span>
                <span className="text-[11px] text-outline">Chief Transit Controller Direct Desk</span>
              </div>
            </div>
          </div>

          <button
            type="submit"
            className="py-3 px-6 rounded-xl bg-secondary hover:bg-blue-700 text-white font-bold text-[13px] shadow transition-colors"
          >
            Save Depot Configuration
          </button>
        </form>
      </div>
    </div>
  );
};
