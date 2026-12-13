import React, { useState, useEffect } from 'react';
import { adminApi } from '../services/api';
import { RouteConfig } from '../types';

export const RouteDispatchOptimizerView: React.FC = () => {
  const [routes, setRoutes] = useState<RouteConfig[]>([]);
  const [selectedRouteId, setSelectedRouteId] = useState<string>('');
  const [selectedReserveBus, setSelectedReserveBus] = useState<string>('Bus 105 (CNG • Takkar Bazaar Reserve)');
  const [injectionSuccess, setInjectionSuccess] = useState<string | null>(null);
  const [antiBunchHoldIssued, setAntiBunchHoldIssued] = useState<boolean>(false);
  const [toastMessage, setToastMessage] = useState<string | null>(null);

  useEffect(() => {
    const fetchRoutes = async () => {
      const data = await adminApi.getRoutes();
      setRoutes(data);
      if (data.length > 0) {
        setSelectedRouteId(data[0].id);
      }
    };
    fetchRoutes();
  }, []);

  const currentRoute = routes.find((r) => r.id === selectedRouteId) || routes[0] || {
    id: 'none',
    routeNumber: 'No Routes',
    name: 'No Routes Loaded',
    corridorCode: 'NONE',
    direction: 'UP' as const,
    activeFleetCount: 0,
    avgHeadwayMinutes: 0,
    peakLoadFactorPercent: 0,
    onTimePercent: 0,
    stops: [],
    buses: [],
  };

  const handleRadiusChange = (stopId: string, newRadius: number) => {
    setRoutes((prevRoutes) =>
      prevRoutes.map((r) => {
        if (r.id === selectedRouteId) {
          return {
            ...r,
            stops: r.stops.map((s) => (s.id === stopId ? { ...s, detectionRadiusMeters: newRadius } : s)),
          };
        }
        return r;
      })
    );
  };

  const handleInjectSurgeBus = async () => {
    const result = await adminApi.injectSurgeBus(selectedReserveBus, selectedRouteId);
    setInjectionSuccess(result.message);
    setToastMessage(result.message);
    setRoutes((prevRoutes) =>
      prevRoutes.map((r) => {
        if (r.id === selectedRouteId) {
          return {
            ...r,
            activeFleetCount: r.activeFleetCount + 1,
            avgHeadwayMinutes: 7.5,
            peakLoadFactorPercent: 88,
          };
        }
        return r;
      })
    );
    setTimeout(() => setToastMessage(null), 5000);
  };

  const handleIssueAntiBunchHold = async () => {
    const res = await adminApi.holdBusAntiBunching('Bus 115', 90);
    setAntiBunchHoldIssued(true);
    setToastMessage(res.message);
    setTimeout(() => setToastMessage(null), 5000);
  };

  return (
    <div className="flex-1 flex flex-col min-h-screen bg-surface">
      {/* Toast notification */}
      {toastMessage && (
        <div className="fixed top-20 right-8 z-50 bg-inverse-surface text-inverse-on-surface px-4 py-3 rounded-xl shadow-xl flex items-center gap-3 border border-outline/30 animate-bounce">
          <span className="material-symbols-outlined text-[20px] text-secondary-fixed">check_circle</span>
          <span className="text-[13px] font-medium">{toastMessage}</span>
        </div>
      )}

      {/* Main Content Container */}
      <div className="p-space-lg space-y-space-md">
        {/* Top Command Context Bar */}
        <div className="bg-surface-container-lowest p-space-md rounded-xl border border-surface-container flex flex-wrap items-center justify-between gap-space-md">
          {/* Route Selector Pills */}
          <div className="flex items-center gap-space-xs flex-wrap">
            <span className="font-label-sm text-label-sm text-outline uppercase font-bold text-[11px] mr-1">
              Corridor Master:
            </span>
            {routes.map((route) => (
              <button
                key={route.id}
                onClick={() => setSelectedRouteId(route.id)}
                className={`flex items-center gap-2 px-3.5 py-1.5 rounded-lg text-body-sm font-semibold transition-all ${
                  selectedRouteId === route.id
                    ? 'bg-secondary text-on-secondary shadow-sm'
                    : 'bg-surface-container-low text-on-surface-variant hover:bg-surface-container-high'
                }`}
              >
                <span className="material-symbols-outlined text-[16px]">alt_route</span>
                <span>{route.routeNumber}</span>
                {route.id === 'route-166' && (
                  <span className="px-1.5 py-0.2 rounded bg-error text-white text-[10px] font-bold">SURGE</span>
                )}
              </button>
            ))}
          </div>

          {/* Right Action Utilities */}
          <div className="flex items-center gap-space-sm text-[12px]">
            <span className="px-2.5 py-1 rounded bg-surface-container-low text-on-surface-variant font-mono">
              Auto-Dispatch Mode: Dynamic AI
            </span>
            <button
              onClick={() => {
                setToastMessage('Corridor Geofence parameters synchronized with all Conductor ETMs.');
                setTimeout(() => setToastMessage(null), 3000);
              }}
              className="px-3 py-1.5 rounded-lg bg-surface-container-high hover:bg-surface-container text-on-surface font-semibold transition-colors flex items-center gap-1"
            >
              <span className="material-symbols-outlined text-[16px]">sync</span>
              <span>Sync ETM Geofences</span>
            </button>
          </div>
        </div>

        {/* Corridor Route Quick Stats Row */}
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-space-md">
          <div className="bg-surface-container-lowest p-space-md rounded-xl border border-surface-container">
            <span className="text-[11px] font-bold uppercase text-outline">Active Fleet</span>
            <div className="flex items-baseline gap-1 mt-1">
              <span className="text-[22px] font-bold text-on-surface">{currentRoute.activeFleetCount}</span>
              <span className="text-[12px] text-outline">Buses Operating</span>
            </div>
            <span className="text-[11px] text-emerald-600 font-medium">100% Assigned</span>
          </div>

          <div className="bg-surface-container-lowest p-space-md rounded-xl border border-surface-container">
            <span className="text-[11px] font-bold uppercase text-outline">Current Headway</span>
            <div className="flex items-baseline gap-1 mt-1">
              <span
                className={`text-[22px] font-bold ${
                  currentRoute.avgHeadwayMinutes > 15 ? 'text-amber-600' : 'text-on-surface'
                }`}
              >
                {currentRoute.avgHeadwayMinutes} min
              </span>
            </div>
            <span className="text-[11px] text-outline">Target: 8.0 min</span>
          </div>

          <div className="bg-surface-container-lowest p-space-md rounded-xl border border-surface-container">
            <span className="text-[11px] font-bold uppercase text-outline">Corridor Load Factor</span>
            <div className="flex items-baseline gap-1 mt-1">
              <span
                className={`text-[22px] font-bold ${
                  currentRoute.peakLoadFactorPercent > 100 ? 'text-error' : 'text-on-surface'
                }`}
              >
                {currentRoute.peakLoadFactorPercent}%
              </span>
              {currentRoute.peakLoadFactorPercent > 100 && (
                <span className="px-1 rounded bg-error/10 text-error text-[10px] font-bold">CRUSH</span>
              )}
            </div>
            <span className="text-[11px] text-outline">Bay 4 Overcrowded</span>
          </div>

          <div className="bg-surface-container-lowest p-space-md rounded-xl border border-surface-container">
            <span className="text-[11px] font-bold uppercase text-outline">On-Time Reliability</span>
            <div className="flex items-baseline gap-1 mt-1">
              <span className="text-[22px] font-bold text-on-surface">{currentRoute.onTimePercent}%</span>
            </div>
            <span className="text-[11px] text-emerald-600 font-medium">GPS Mesh Monitored</span>
          </div>
        </div>

        {/* Main Asymmetric Grid */}
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-space-lg">
          {/* LEFT PANEL: Stop Sequence & Geofence Corridor Matrix (Cols 1-7) */}
          <div className="lg:col-span-7 space-y-space-md">
            {/* Stop Sequence Editor Card */}
            <div className="bg-surface-container-lowest p-space-lg rounded-2xl border border-surface-container space-y-space-md">
              <div className="flex items-center justify-between border-b border-surface-container pb-space-sm">
                <div>
                  <h2 className="font-title-lg text-title-lg font-bold text-on-surface">
                    Stop Sequence & Dynamic GPS Geofence Tuner
                  </h2>
                  <p className="font-body-sm text-body-sm text-outline">
                    Adjust arrival detection radius for automated ETM stage-shift trigger
                  </p>
                </div>
                <span className="px-2.5 py-1 rounded-full bg-secondary-fixed text-on-secondary-fixed text-[11px] font-bold">
                  {currentRoute.stops.length} Stops
                </span>
              </div>

              {/* Stop Sequence List */}
              <div className="space-y-space-sm">
                {currentRoute.stops.map((stop) => (
                  <div
                    key={stop.id}
                    className="p-space-md bg-surface-container-low rounded-xl border border-surface-container flex flex-col gap-2"
                  >
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-space-sm">
                        <div className="w-7 h-7 rounded-full bg-secondary text-white font-bold text-[12px] flex items-center justify-center">
                          {stop.sequence}
                        </div>
                        <div className="flex flex-col">
                          <span className="font-semibold text-on-surface text-[13px]">{stop.name}</span>
                          <span className="text-[11px] text-outline font-mono">
                            {stop.code} • {stop.distanceKm} km from origin
                          </span>
                        </div>
                      </div>

                      <div className="flex items-center gap-2">
                        <span className="px-2 py-0.5 rounded bg-surface-container text-on-surface font-semibold text-[12px]">
                          ₹{stop.stageFareInr} Fare
                        </span>
                        <span className="px-2 py-0.5 rounded bg-blue-100 text-blue-800 font-bold text-[11px]">
                          Radius: {stop.detectionRadiusMeters}m
                        </span>
                      </div>
                    </div>

                    {/* Geofence Detection Radius Slider */}
                    <div className="flex items-center gap-3 pt-1">
                      <span className="text-[11px] text-outline whitespace-nowrap">GPS Geofence:</span>
                      <input
                        type="range"
                        min="15"
                        max="100"
                        step="5"
                        value={stop.detectionRadiusMeters}
                        onChange={(e) => handleRadiusChange(stop.id, parseInt(e.target.value, 10))}
                        className="w-full accent-secondary cursor-pointer h-2 bg-surface-container rounded-lg"
                      />
                      <span className="text-[12px] font-mono font-bold text-secondary w-12 text-right">
                        {stop.detectionRadiusMeters}m
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* Stage Fare Matrix Preview */}
            <div className="bg-surface-container-lowest p-space-lg rounded-2xl border border-surface-container space-y-space-sm">
              <div className="flex items-center justify-between">
                <div>
                  <h3 className="font-title-lg text-title-lg font-bold text-on-surface">Stage Fare Matrix</h3>
                  <p className="font-body-sm text-body-sm text-outline">
                    Municipal graduated distance fare slabs for {currentRoute.routeNumber}
                  </p>
                </div>
                <span className="text-[11px] text-emerald-700 font-semibold bg-emerald-50 px-2.5 py-1 rounded">
                  Max Cap: ₹45
                </span>
              </div>

              <div className="overflow-x-auto">
                <table className="w-full text-left text-body-sm">
                  <thead className="bg-surface-container-low text-outline text-[11px] uppercase font-bold">
                    <tr>
                      <th className="py-2 px-3 rounded-l-lg">Stage</th>
                      <th className="py-2 px-3">Terminal Stop</th>
                      <th className="py-2 px-3">Cumulative Distance</th>
                      <th className="py-2 px-3 rounded-r-lg">Standard Fare</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-surface-container">
                    {currentRoute.stops.map((stop, i) => (
                      <tr key={stop.id} className="hover:bg-surface-container-low transition-colors">
                        <td className="py-2.5 px-3 font-bold text-secondary">Stage {i + 1}</td>
                        <td className="py-2.5 px-3 font-medium text-on-surface">{stop.name}</td>
                        <td className="py-2.5 px-3 text-outline">{stop.distanceKm} km</td>
                        <td className="py-2.5 px-3 font-bold text-on-surface">₹{stop.stageFareInr}.00</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>

          {/* RIGHT PANEL: Dynamic Dispatch & Surge Injection Console (Cols 8-12) */}
          <div className="lg:col-span-5 space-y-space-md">
            {/* High Priority Surge Alert Card */}
            <div className="bg-red-50 border-2 border-red-500 rounded-2xl p-space-lg space-y-space-md shadow-sm">
              <div className="flex items-start justify-between">
                <div className="flex items-center gap-space-sm">
                  <span className="material-symbols-outlined text-[28px] text-error animate-pulse">crisis_alert</span>
                  <div>
                    <h3 className="font-headline-sm text-headline-sm font-bold text-red-950 leading-tight">
                      SHRAVAN PILGRIM SURGE DETECTED
                    </h3>
                    <span className="text-[11px] text-red-700 font-bold uppercase tracking-wider">
                      CBS Bay 4 • Route 166 Trimbak
                    </span>
                  </div>
                </div>
                <span className="px-2 py-0.5 rounded bg-error text-white font-bold text-[11px]">CRITICAL</span>
              </div>

              <p className="text-[13px] text-red-900 leading-relaxed">
                Turnstile ETM telemetry indicates <strong className="font-bold">+340% queue density</strong> at CBS Bay 4. Over 480 passengers currently waiting for Trimbakeshwar Jyotirlinga connection. Current headway of 22 min will cause station overflow.
              </p>

              <div className="bg-white/80 p-space-sm rounded-xl border border-red-200 flex items-center justify-between text-[12px]">
                <span className="text-gray-700 font-medium">Recommended Action:</span>
                <span className="text-error font-bold">Inject Reserve Bus from Takkar Bazaar</span>
              </div>
            </div>

            {/* Fleet Reassignment Simulator */}
            <div className="bg-surface-container-lowest p-space-lg rounded-2xl border border-surface-container space-y-space-md">
              <div className="flex items-center justify-between border-b border-surface-container pb-space-sm">
                <div>
                  <h3 className="font-title-lg text-title-lg font-bold text-on-surface">Surge Injection Simulator</h3>
                  <p className="font-body-sm text-body-sm text-outline">Real-time resource routing engine v3.1</p>
                </div>
                <span className="px-2 py-0.5 rounded bg-surface-container text-on-surface-variant font-mono text-[10px]">
                  AI Optimizer
                </span>
              </div>

              {/* Source & Target Form */}
              <div className="space-y-3">
                <div>
                  <label className="text-[11px] font-bold uppercase text-outline block mb-1">
                    Source Reserve Vehicle
                  </label>
                  <select
                    value={selectedReserveBus}
                    onChange={(e) => setSelectedReserveBus(e.target.value)}
                    className="w-full bg-surface-container-low p-2 rounded-lg text-body-sm text-on-surface border border-surface-container focus:border-secondary outline-none cursor-pointer"
                  >
                    <option value="Bus 105 (CNG • Takkar Bazaar Reserve)">
                      Bus 105 (CNG • Takkar Bazaar Reserve • Idle)
                    </option>
                    <option value="Bus 108 (EV • CBS Depot Standby)">Bus 108 (EV • CBS Depot Standby • 94% SOC)</option>
                  </select>
                </div>

                <div>
                  <label className="text-[11px] font-bold uppercase text-outline block mb-1">Target Corridor</label>
                  <input
                    type="text"
                    disabled
                    value="Route 166: CBS ↔ Trimbakeshwar Express"
                    className="w-full bg-surface-container p-2 rounded-lg text-body-sm font-semibold text-on-surface outline-none"
                  />
                </div>
              </div>

              {/* Impact Forecast Card */}
              <div className="bg-blue-50/70 p-space-md rounded-xl border border-blue-200 space-y-2">
                <span className="text-[11px] font-bold uppercase text-blue-900 tracking-wider">
                  Operational Impact Forecast
                </span>
                <div className="grid grid-cols-2 gap-2 text-[12px]">
                  <div>
                    <span className="text-gray-600 block">Headway Compression:</span>
                    <strong className="text-secondary font-bold text-[14px]">22.0m → 7.5 min</strong>
                  </div>
                  <div>
                    <span className="text-gray-600 block">Queue Clearance ETA:</span>
                    <strong className="text-emerald-700 font-bold text-[14px]">18 minutes</strong>
                  </div>
                </div>
              </div>

              {/* Injection Action Button */}
              <button
                onClick={handleInjectSurgeBus}
                className="w-full py-3 px-4 rounded-xl bg-secondary hover:bg-blue-700 text-white font-bold text-[13px] shadow-md transition-all flex items-center justify-center gap-2"
              >
                <span className="material-symbols-outlined text-[20px]">bolt</span>
                <span>DISPATCH & INJECT BUS NOW</span>
              </button>

              {injectionSuccess && (
                <div className="p-2.5 rounded-lg bg-emerald-50 border border-emerald-300 text-emerald-800 text-[11px] flex items-center gap-2">
                  <span className="material-symbols-outlined text-[16px]">check_circle</span>
                  <span>{injectionSuccess}</span>
                </div>
              )}
            </div>

            {/* Corridor Headway Distribution & Anti-Bunching Radar */}
            <div className="bg-surface-container-lowest p-space-lg rounded-2xl border border-surface-container space-y-space-md">
              <div className="flex items-center justify-between border-b border-surface-container pb-space-sm">
                <div>
                  <h3 className="font-title-lg text-title-lg font-bold text-on-surface">Corridor Distribution Radar</h3>
                  <p className="font-body-sm text-body-sm text-outline">Anti-bunching headway monitor</p>
                </div>
                <div className="flex items-center gap-1 px-2 py-0.5 rounded-full bg-error-container text-error text-[11px] font-bold">
                  <span className="material-symbols-outlined text-[14px]">warning</span>
                  <span>1 Bunching Risk</span>
                </div>
              </div>

              {/* Visual Spacing Road Line Graphic */}
              <div className="p-space-md bg-surface-container-low rounded-xl space-y-3">
                <div className="flex items-center justify-between text-[10px] font-bold text-outline uppercase">
                  <span>CBS (0 km)</span>
                  <span>Midpoint Anjaneri (14 km)</span>
                  <span>Trimbak (28 km)</span>
                </div>

                <div className="relative w-full h-12 bg-surface-container-high rounded-xl flex items-center px-4">
                  {/* Road line */}
                  <div className="w-full h-1.5 bg-outline-variant rounded"></div>

                  {/* Bus 102 (12%) */}
                  <div className="absolute left-[12%] -top-2 flex flex-col items-center">
                    <span className="text-[9px] font-bold text-on-surface bg-white px-1 rounded shadow">#102</span>
                    <div className="w-4 h-4 rounded-full bg-secondary flex items-center justify-center text-white">
                      <span className="material-symbols-outlined text-[10px]">directions_bus</span>
                    </div>
                  </div>

                  {/* Bus 109 (38%) */}
                  <div className="absolute left-[38%] -top-2 flex flex-col items-center">
                    <span className="text-[9px] font-bold text-on-surface bg-white px-1 rounded shadow">#109</span>
                    <div className="w-4 h-4 rounded-full bg-secondary flex items-center justify-center text-white">
                      <span className="material-symbols-outlined text-[10px]">directions_bus</span>
                    </div>
                  </div>

                  {/* Bus 114 & 115 Bunching (60%) */}
                  <div className="absolute left-[60%] -top-2 flex flex-col items-center">
                    <span className="text-[9px] font-bold text-white bg-error px-1.5 rounded shadow animate-pulse">
                      #114 & #115 BUNCH
                    </span>
                    <div className="w-4 h-4 rounded-full bg-error flex items-center justify-center text-white ring-2 ring-red-300">
                      <span className="material-symbols-outlined text-[10px]">warning</span>
                    </div>
                  </div>

                  {/* Bus 118 (90%) */}
                  <div className="absolute left-[90%] -top-2 flex flex-col items-center">
                    <span className="text-[9px] font-bold text-on-surface bg-white px-1 rounded shadow">#118</span>
                    <div className="w-4 h-4 rounded-full bg-secondary flex items-center justify-center text-white">
                      <span className="material-symbols-outlined text-[10px]">directions_bus</span>
                    </div>
                  </div>
                </div>

                <div className="text-[11px] text-error font-medium">
                  Bus 114 and Bus 115 are separated by only <strong>1.2 minutes (300 meters)</strong> near Anjaneri.
                </div>
              </div>

              {/* Anti-Bunching Hold Command Button */}
              <button
                onClick={handleIssueAntiBunchHold}
                disabled={antiBunchHoldIssued}
                className={`w-full py-2.5 px-3 rounded-xl font-bold text-[12px] transition-all flex items-center justify-center gap-2 ${
                  antiBunchHoldIssued
                    ? 'bg-emerald-100 text-emerald-800'
                    : 'bg-amber-600 hover:bg-amber-700 text-white shadow-sm'
                }`}
              >
                <span className="material-symbols-outlined text-[18px]">
                  {antiBunchHoldIssued ? 'check' : 'pan_tool'}
                </span>
                <span>
                  {antiBunchHoldIssued
                    ? '90s Buffer Hold Transmitted to Bus 115'
                    : 'ISSUE 90s BUFFER HOLD TO BUS 115 AT ANJANERI'}
                </span>
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
