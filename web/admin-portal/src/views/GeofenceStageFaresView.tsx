import React, { useState } from 'react';

export const GeofenceStageFaresView: React.FC = () => {
  const [baseFare, setBaseFare] = useState<number>(10);
  const [perKmRate, setPerKmRate] = useState<number>(2.5);
  const [studentDiscountPct, setStudentDiscountPct] = useState<number>(50);
  const [seniorDiscountPct, setSeniorDiscountPct] = useState<number>(50);
  const [defaultGeofenceRadius, setDefaultGeofenceRadius] = useState<number>(30);
  const [toastMessage, setToastMessage] = useState<string | null>(null);

  const handleSave = (e: React.FormEvent) => {
    e.preventDefault();
    setToastMessage('Municipal tariff parameters & PostGIS geofence thresholds updated across all ETMs.');
    setTimeout(() => setToastMessage(null), 4000);
  };

  return (
    <div className="flex-1 flex flex-col min-h-screen bg-surface">
      {/* Toast */}
      {toastMessage && (
        <div className="fixed top-20 right-8 z-50 bg-inverse-surface text-inverse-on-surface px-4 py-3 rounded-xl shadow-xl flex items-center gap-3 border border-outline/30 animate-bounce">
          <span className="material-symbols-outlined text-[20px] text-secondary-fixed">fence</span>
          <span className="text-[13px] font-medium">{toastMessage}</span>
        </div>
      )}

      <div className="p-space-lg space-y-space-md max-w-5xl">
        <div className="bg-surface-container-lowest p-space-md rounded-2xl border border-surface-container">
          <h1 className="font-title-lg text-title-lg font-bold text-on-surface">Geofences & Stage Fare Tariffs</h1>
          <p className="font-body-sm text-body-sm text-outline">
            City-wide GPS geofencing radius, graduated distance fare calculation, and municipal concession thresholds
          </p>
        </div>

        <form onSubmit={handleSave} className="space-y-space-md">
          {/* Geofence Parameters */}
          <div className="bg-surface-container-lowest p-space-lg rounded-2xl border border-surface-container space-y-space-sm">
            <h2 className="font-title-lg text-title-lg font-bold text-on-surface flex items-center gap-2">
              <span className="material-symbols-outlined text-[20px] text-secondary">fence</span>
              <span>GPS Geofence Detection Engine</span>
            </h2>
            <p className="font-body-sm text-body-sm text-outline">
              Automatic arrival detection radius used by onboard conductor ETM and bus tracking API
            </p>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-space-md pt-2">
              <div>
                <label className="text-[11px] font-bold uppercase text-outline block mb-1">
                  Default Terminal Stop Detection Radius (Meters)
                </label>
                <div className="flex items-center gap-3">
                  <input
                    type="range"
                    min="15"
                    max="100"
                    step="5"
                    value={defaultGeofenceRadius}
                    onChange={(e) => setDefaultGeofenceRadius(parseInt(e.target.value, 10))}
                    className="w-full accent-secondary cursor-pointer"
                  />
                  <span className="text-[14px] font-bold text-secondary font-mono w-16 text-right">
                    {defaultGeofenceRadius} m
                  </span>
                </div>
                <span className="text-[11px] text-outline block mt-1">
                  Recommended: 25-35m for congested intersections like CBS and Ravivar Karanja
                </span>
              </div>

              <div>
                <label className="text-[11px] font-bold uppercase text-outline block mb-1">
                  Geofence Dwell Time Trigger
                </label>
                <select className="w-full bg-surface-container-low p-2 rounded-lg text-body-sm text-on-surface border border-surface-container outline-none">
                  <option value="15">15 Seconds Sustained Entry (Standard)</option>
                  <option value="10">10 Seconds Express</option>
                  <option value="30">30 Seconds Delayed</option>
                </select>
                <span className="text-[11px] text-outline block mt-1">
                  Filters brief drive-bys and red light stops without passengers boarding
                </span>
              </div>
            </div>
          </div>

          {/* Fare Structure */}
          <div className="bg-surface-container-lowest p-space-lg rounded-2xl border border-surface-container space-y-space-sm">
            <h2 className="font-title-lg text-title-lg font-bold text-on-surface flex items-center gap-2">
              <span className="material-symbols-outlined text-[20px] text-secondary">payments</span>
              <span>Nashik Municipal Corporation Tariff Slabs</span>
            </h2>

            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-space-md pt-2">
              <div>
                <label className="text-[11px] font-bold uppercase text-outline block mb-1">Base Minimum Fare (₹)</label>
                <input
                  type="number"
                  value={baseFare}
                  onChange={(e) => setBaseFare(parseInt(e.target.value, 10))}
                  className="w-full bg-surface-container-low p-2 rounded-lg text-body-sm font-bold text-on-surface border border-surface-container outline-none"
                />
                <span className="text-[10px] text-outline">Covers Stage 1 (0 to 2.5 km)</span>
              </div>

              <div>
                <label className="text-[11px] font-bold uppercase text-outline block mb-1">Rate per KM (₹)</label>
                <input
                  type="number"
                  step="0.5"
                  value={perKmRate}
                  onChange={(e) => setPerKmRate(parseFloat(e.target.value))}
                  className="w-full bg-surface-container-low p-2 rounded-lg text-body-sm font-bold text-on-surface border border-surface-container outline-none"
                />
                <span className="text-[10px] text-outline">Applied above base distance</span>
              </div>

              <div>
                <label className="text-[11px] font-bold uppercase text-outline block mb-1">Student Concession (%)</label>
                <input
                  type="number"
                  value={studentDiscountPct}
                  onChange={(e) => setStudentDiscountPct(parseInt(e.target.value, 10))}
                  className="w-full bg-surface-container-low p-2 rounded-lg text-body-sm font-bold text-secondary border border-surface-container outline-none"
                />
                <span className="text-[10px] text-outline">Mandatory SPPU/DTE Student subsidy</span>
              </div>

              <div>
                <label className="text-[11px] font-bold uppercase text-outline block mb-1">Senior Citizen Concession (%)</label>
                <input
                  type="number"
                  value={seniorDiscountPct}
                  onChange={(e) => setSeniorDiscountPct(parseInt(e.target.value, 10))}
                  className="w-full bg-surface-container-low p-2 rounded-lg text-body-sm font-bold text-secondary border border-surface-container outline-none"
                />
                <span className="text-[10px] text-outline">Aadhaar verified 60+ commuters</span>
              </div>
            </div>
          </div>

          <button
            type="submit"
            className="py-3 px-6 rounded-xl bg-secondary hover:bg-blue-700 text-white font-bold text-[13px] shadow transition-colors"
          >
            Save & Publish Tariff Updates to Fleet
          </button>
        </form>
      </div>
    </div>
  );
};
