import React, { useState, useEffect } from 'react';
import { adminApi } from '../services/api';
import { SosAlert } from '../types';

export const EmergencySosConsoleView: React.FC = () => {
  const [alerts, setAlerts] = useState<SosAlert[]>([]);
  const [selectedAlert, setSelectedAlert] = useState<SosAlert | null>(null);
  const [policeCalled, setPoliceCalled] = useState<boolean>(false);
  const [routeSupervisorAlerted, setRouteSupervisorAlerted] = useState<boolean>(false);
  const [intercomActive, setIntercomActive] = useState<boolean>(false);
  const [toastMessage, setToastMessage] = useState<string | null>(null);

  useEffect(() => {
    const fetchAlerts = async () => {
      const data = await adminApi.getActiveSosAlerts();
      setAlerts(data);
      if (data.length > 0 && !selectedAlert) {
        setSelectedAlert(data[0]);
      }
    };
    fetchAlerts();
    const interval = setInterval(fetchAlerts, 4000);
    return () => clearInterval(interval);
  }, [selectedAlert]);

  const handleResolve = async (id: string) => {
    await adminApi.resolveSos(id, 'Resolved and passenger safety confirmed by Central OCC dispatcher.');
    setAlerts((prev) => prev.filter((a) => a.id !== id));
    setSelectedAlert(null);
    setToastMessage('Emergency SOS Incident marked RESOLVED. All units notified.');
    setTimeout(() => setToastMessage(null), 4000);
  };

  const handleDispatchPolice = () => {
    setPoliceCalled(true);
    setToastMessage('TRANSIT POLICE 112 ALERTED: Unit PCR-04 dispatched to Dwarka Circle.');
    setTimeout(() => setToastMessage(null), 4000);
  };

  return (
    <div className="flex-1 flex flex-col min-h-screen bg-surface">
      {/* Toast */}
      {toastMessage && (
        <div className="fixed top-20 right-8 z-50 bg-inverse-surface text-inverse-on-surface px-4 py-3 rounded-xl shadow-xl flex items-center gap-3 border border-outline/30 animate-bounce">
          <span className="material-symbols-outlined text-[20px] text-secondary-fixed">shield</span>
          <span className="text-[13px] font-medium">{toastMessage}</span>
        </div>
      )}

      <div className="p-space-lg space-y-space-md">
        {/* Header Ribbon */}
        <div className="bg-red-950 text-white p-space-md rounded-2xl border border-red-700 flex flex-wrap items-center justify-between gap-space-md">
          <div className="flex items-center gap-space-sm">
            <span className="material-symbols-outlined text-[32px] text-red-400 animate-pulse">crisis_alert</span>
            <div>
              <h1 className="text-[18px] font-bold tracking-tight">MUNICIPAL TRANSIT EMERGENCY SOS CONSOLE</h1>
              <span className="text-[11px] text-red-300 font-mono">
                Live High-Priority Distress Mesh • Protocol 112 OCC Active
              </span>
            </div>
          </div>

          <div className="flex items-center gap-space-md">
            <span className="px-3 py-1 rounded-full bg-error text-white font-bold text-[12px] animate-bounce">
              {alerts.length} ACTIVE DISTRESS BEACON{alerts.length === 1 ? '' : 'S'}
            </span>
          </div>
        </div>

        {/* Console Workspace */}
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-space-lg">
          {/* Active Incidents List (4 Columns) */}
          <div className="lg:col-span-4 bg-surface-container-lowest p-space-md rounded-2xl border border-surface-container space-y-space-sm">
            <h2 className="font-title-lg text-title-lg font-bold text-on-surface">Distress Incident Feed</h2>

            {alerts.length === 0 ? (
              <div className="p-8 text-center text-outline">
                <span className="material-symbols-outlined text-[40px] text-emerald-600 block mb-2">
                  check_circle
                </span>
                <p className="font-semibold text-on-surface text-[14px]">All Corridors Secure</p>
                <p className="text-[12px]">Zero active emergency distress signals across Nashik network.</p>
              </div>
            ) : (
              <div className="space-y-2">
                {alerts.map((alert) => (
                  <div
                    key={alert.id}
                    onClick={() => setSelectedAlert(alert)}
                    className={`p-space-md rounded-xl border cursor-pointer transition-all ${
                      selectedAlert?.id === alert.id
                        ? 'bg-red-50 border-error ring-1 ring-error shadow-sm'
                        : 'bg-surface-container-low border-surface-container hover:bg-surface-container'
                    }`}
                  >
                    <div className="flex items-start justify-between">
                      <span className="font-bold text-error text-[13px]">{alert.alertCode}</span>
                      <span className="px-2 py-0.5 rounded bg-error text-white text-[10px] font-bold animate-pulse">
                        TRIGGERED
                      </span>
                    </div>

                    <div className="mt-1 space-y-0.5 text-[12px]">
                      <p className="font-bold text-on-surface">{alert.busFleetNumber} ({alert.busRegistration})</p>
                      <p className="text-secondary font-medium">{alert.routeNumber} • {alert.routeName}</p>
                      <p className="text-outline text-[11px]">{alert.currentStopNear}</p>
                    </div>

                    <div className="mt-2 pt-2 border-t border-red-200/60 flex items-center justify-between text-[11px] text-outline">
                      <span>Pax: {alert.passengerPhone}</span>
                      <span className="text-error font-semibold">{alert.triggeredAt}</span>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Incident Dossier & Action Grid (8 Columns) */}
          <div className="lg:col-span-8 space-y-space-md">
            {selectedAlert ? (
              <div className="bg-surface-container-lowest p-space-lg rounded-2xl border-2 border-error space-y-space-md shadow-sm">
                <div className="flex flex-wrap items-center justify-between gap-space-sm border-b border-surface-container pb-space-sm">
                  <div>
                    <span className="text-[11px] font-bold text-error uppercase">Active Incident</span>
                    <h2 className="text-[20px] font-bold text-on-surface">{selectedAlert.alertCode}</h2>
                  </div>

                  <div className="flex items-center gap-2">
                    <button
                      onClick={() => handleResolve(selectedAlert.id)}
                      className="px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white font-bold text-[12px] shadow flex items-center gap-1.5 transition-colors"
                    >
                      <span className="material-symbols-outlined text-[18px]">verified</span>
                      <span>Mark Incident Resolved</span>
                    </button>
                  </div>
                </div>

                {/* Key specs */}
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-space-sm bg-error-container/30 p-space-md rounded-xl">
                  <div>
                    <span className="text-[10px] uppercase font-bold text-error">Bus Fleet</span>
                    <p className="text-[14px] font-bold text-on-surface">{selectedAlert.busFleetNumber}</p>
                    <span className="text-[11px] text-outline font-mono">{selectedAlert.busRegistration}</span>
                  </div>
                  <div>
                    <span className="text-[10px] uppercase font-bold text-error">Passenger</span>
                    <p className="text-[14px] font-bold text-on-surface">{selectedAlert.passengerName}</p>
                    <span className="text-[11px] text-outline">{selectedAlert.passengerPhone}</span>
                  </div>
                  <div>
                    <span className="text-[10px] uppercase font-bold text-error">GPS Coordinate</span>
                    <p className="text-[14px] font-bold text-on-surface">{selectedAlert.latitude}, {selectedAlert.longitude}</p>
                    <span className="text-[11px] text-outline">Dwarka Circle Node</span>
                  </div>
                  <div>
                    <span className="text-[10px] uppercase font-bold text-error">Speed</span>
                    <p className="text-[14px] font-bold text-error">0.0 km/h (HALTED)</p>
                    <span className="text-[11px] text-error font-semibold">Bus Stopped</span>
                  </div>
                </div>

                {/* Tactical Dispatch Actions */}
                <div className="space-y-2">
                  <span className="text-[11px] font-bold uppercase text-outline tracking-wider">
                    Immediate Tactical Dispatch Actions
                  </span>

                  <div className="grid grid-cols-1 sm:grid-cols-3 gap-space-md">
                    {/* Police 112 */}
                    <button
                      onClick={handleDispatchPolice}
                      className={`p-space-md rounded-xl border text-left flex flex-col justify-between transition-all ${
                        policeCalled
                          ? 'bg-emerald-50 border-emerald-500 text-emerald-900'
                          : 'bg-surface-container-low border-error hover:bg-error-container/20 text-on-surface'
                      }`}
                    >
                      <div className="flex items-center justify-between mb-2">
                        <span className="material-symbols-outlined text-[28px] text-error">local_police</span>
                        {policeCalled && (
                          <span className="material-symbols-outlined text-[20px] text-emerald-600">check_circle</span>
                        )}
                      </div>
                      <span className="font-bold text-[13px] block">Transit Police 112</span>
                      <span className="text-[11px] text-outline mt-1">
                        {policeCalled ? 'Dispatched (PCR-04)' : 'One-tap direct GPS forward'}
                      </span>
                    </button>

                    {/* Route Flying Squad Dispatch */}
                    <button
                      onClick={() => {
                        setRouteSupervisorAlerted(true);
                        setToastMessage('Takkar Bazaar Flying Squad & Route Inspector alerted to board vehicle.');
                        setTimeout(() => setToastMessage(null), 3000);
                      }}
                      className={`p-space-md rounded-xl border text-left flex flex-col justify-between transition-all ${
                        routeSupervisorAlerted
                          ? 'bg-emerald-50 border-emerald-500 text-emerald-900'
                          : 'bg-surface-container-low border-surface-container hover:bg-surface-container text-on-surface'
                      }`}
                    >
                      <div className="flex items-center justify-between mb-2">
                        <span className="material-symbols-outlined text-[28px] text-amber-600">emergency</span>
                        {routeSupervisorAlerted && (
                          <span className="material-symbols-outlined text-[20px] text-emerald-600">check_circle</span>
                        )}
                      </div>
                      <span className="font-bold text-[13px] block">Alert Route Flying Squad</span>
                      <span className="text-[11px] text-outline mt-1">
                        {routeSupervisorAlerted ? 'Flying Squad Dispatched' : 'Alert Takkar Bazaar mobile unit'}
                      </span>
                    </button>

                    {/* Cabin Intercom */}
                    <button
                      onClick={() => {
                        setIntercomActive(!intercomActive);
                        setToastMessage(
                          !intercomActive
                            ? 'In-cabin 2-way PA intercom activated.'
                            : 'Intercom connection terminated.'
                        );
                        setTimeout(() => setToastMessage(null), 3000);
                      }}
                      className={`p-space-md rounded-xl border text-left flex flex-col justify-between transition-all ${
                        intercomActive
                          ? 'bg-blue-50 border-blue-500 text-blue-900'
                          : 'bg-surface-container-low border-surface-container hover:bg-surface-container text-on-surface'
                      }`}
                    >
                      <div className="flex items-center justify-between mb-2">
                        <span className="material-symbols-outlined text-[28px] text-secondary">mic</span>
                        {intercomActive && (
                          <span className="material-symbols-outlined text-[20px] text-blue-600">volume_up</span>
                        )}
                      </div>
                      <span className="font-bold text-[13px] block">In-Cabin Intercom</span>
                      <span className="text-[11px] text-outline mt-1">
                        {intercomActive ? 'AUDIO STREAM LIVE' : 'Direct 2-way voice to Driver'}
                      </span>
                    </button>
                  </div>
                </div>

                {/* Audit remarks */}
                <div className="bg-surface-container-low p-space-md rounded-xl border border-surface-container space-y-1">
                  <span className="text-[10px] font-bold uppercase text-outline">Incident Notes & Log</span>
                  <p className="text-[12px] text-on-surface">
                    {selectedAlert.notes || 'Automated SOS generated by Citizen App inside vehicle.'}
                  </p>
                  <span className="text-[10px] text-outline">
                    Location: Dwarka Circle Arterial • Takkar Bazaar Depot Controller on call.
                  </span>
                </div>
              </div>
            ) : (
              <div className="bg-surface-container-lowest p-12 rounded-2xl border border-surface-container text-center text-outline">
                <span className="material-symbols-outlined text-[48px] text-outline block mb-2">touch_app</span>
                <p className="font-semibold text-on-surface text-[14px]">Select an incident to view live dossier</p>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
