import React, { useState, useEffect } from 'react';
import { adminApi, AdminDbOverview } from '../services/api';
import { ConductorEtmAudit } from '../types';

export const RevenueReconciliationView: React.FC = () => {
  const [audits, setAudits] = useState<ConductorEtmAudit[]>([]);
  const [overview, setOverview] = useState<AdminDbOverview | null>(null);
  const [searchQuery, setSearchQuery] = useState<string>('');
  const [vaultStatusFilter, setVaultStatusFilter] = useState<string>('ALL');
  const [selectedAudit, setSelectedAudit] = useState<ConductorEtmAudit | null>(null);
  const [toastMessage, setToastMessage] = useState<string | null>(null);

  useEffect(() => {
    const fetchAuditsAndOverview = async () => {
      const data = await adminApi.getEtmAudits();
      setAudits(data);
      const ov = await adminApi.getOverview();
      setOverview(ov);
    };
    fetchAuditsAndOverview();
  }, []);

  const handleReconcile = async (auditId: string) => {
    await adminApi.reconcileVault(auditId);
    setAudits((prev) =>
      prev.map((a) => (a.id === auditId ? { ...a, vaultStatus: 'RECONCILED', varianceAmount: 0 } : a))
    );
    setSelectedAudit(null);
    setToastMessage('Vault turn-in reconciled & printed receipt issued to Conductor.');
    setTimeout(() => setToastMessage(null), 4000);
  };

  const filteredAudits = audits.filter((a) => {
    if (vaultStatusFilter !== 'ALL' && a.vaultStatus !== vaultStatusFilter) return false;
    if (
      searchQuery &&
      !a.conductorName.toLowerCase().includes(searchQuery.toLowerCase()) &&
      !a.employeeId.toLowerCase().includes(searchQuery.toLowerCase()) &&
      !a.etmDeviceNumber.toLowerCase().includes(searchQuery.toLowerCase()) &&
      !a.busNumber.toLowerCase().includes(searchQuery.toLowerCase())
    ) {
      return false;
    }
    return true;
  });

  const hourlyData = [
    { time: '06h', height: 18, pax: 480 },
    { time: '07h', height: 35, pax: 1120 },
    { time: '08h', height: 88, pax: 3450, peak: 'Morning' },
    { time: '09h', height: 96, pax: 3850, peak: 'Morning' },
    { time: '10h', height: 75, pax: 2980 },
    { time: '11h', height: 52, pax: 1840 },
    { time: '12h', height: 48, pax: 1690 },
    { time: '13h', height: 50, pax: 1720 },
    { time: '14h', height: 45, pax: 1580 },
    { time: '15h', height: 55, pax: 1940 },
    { time: '16h', height: 70, pax: 2650 },
    { time: '17h', height: 92, pax: 3720, peak: 'Evening' },
    { time: '18h', height: 100, pax: 4120, peak: 'Evening' },
    { time: '19h', height: 94, pax: 3890, peak: 'Evening' },
    { time: '20h', height: 68, pax: 2450 },
    { time: '21h', height: 32, pax: 980 },
  ];

  return (
    <div className="flex-1 flex flex-col min-h-screen bg-surface">
      {/* Toast */}
      {toastMessage && (
        <div className="fixed top-20 right-8 z-50 bg-inverse-surface text-inverse-on-surface px-4 py-3 rounded-xl shadow-xl flex items-center gap-3 border border-outline/30 animate-bounce">
          <span className="material-symbols-outlined text-[20px] text-secondary-fixed">check_circle</span>
          <span className="text-[13px] font-medium">{toastMessage}</span>
        </div>
      )}

      {/* Main Content */}
      <div className="p-space-lg space-y-space-md">
        {/* Top 4 Fiscal Metrics Tiles */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-space-md">
          {/* Total Day Collection */}
          <div className="bg-surface-container-lowest p-space-md rounded-xl border border-surface-container flex items-center justify-between">
            <div className="flex flex-col">
              <span className="text-[11px] font-bold uppercase text-outline">Total Day Collection (DB)</span>
              <div className="flex items-baseline gap-1 mt-1">
                <span className="text-[22px] font-bold text-on-surface">
                  ₹{overview ? overview.total_day_collection.toLocaleString('en-IN') : '0'}
                </span>
              </div>
              <span className="text-[11px] text-outline mt-0.5">
                {overview && overview.total_day_collection > 0 ? 'Live Municipal Settlement' : 'No Paid Fares Logged Yet (0 in DB)'}
              </span>
            </div>
            <div className="w-10 h-10 rounded-lg bg-surface-container-low flex items-center justify-center text-secondary">
              <span className="material-symbols-outlined text-[24px]">account_balance_wallet</span>
            </div>
          </div>

          {/* Total Boardings */}
          <div className="bg-surface-container-lowest p-space-md rounded-xl border border-surface-container flex items-center justify-between">
            <div className="flex flex-col">
              <span className="text-[11px] font-bold uppercase text-outline">Total Boardings (DB)</span>
              <div className="flex items-baseline gap-1 mt-1">
                <span className="text-[22px] font-bold text-on-surface">
                  {overview ? overview.total_boardings.toLocaleString('en-IN') : '0'}
                </span>
              </div>
              <span className="text-[11px] text-outline mt-0.5">Passengers Carried</span>
            </div>
            <div className="w-10 h-10 rounded-lg bg-surface-container-low flex items-center justify-center text-emerald-600">
              <span className="material-symbols-outlined text-[24px]">confirmation_number</span>
            </div>
          </div>

          {/* Average EPKM */}
          <div className="bg-surface-container-lowest p-space-md rounded-xl border border-surface-container flex items-center justify-between">
            <div className="flex flex-col">
              <span className="text-[11px] font-bold uppercase text-outline">Avg EPKM (Earnings/KM)</span>
              <div className="flex items-baseline gap-1 mt-1">
                <span className="text-[22px] font-bold text-on-surface">
                  ₹{overview ? overview.avg_epkm.toFixed(2) : '0.00'}
                </span>
              </div>
              <span className="text-[11px] text-outline mt-0.5">Target: ₹42.00 / km</span>
            </div>
            <div className="w-10 h-10 rounded-lg bg-surface-container-low flex items-center justify-center text-secondary">
              <span className="material-symbols-outlined text-[24px]">trending_up</span>
            </div>
          </div>

          {/* Digital Penetration */}
          <div className="bg-surface-container-lowest p-space-md rounded-xl border border-surface-container flex items-center justify-between">
            <div className="flex flex-col">
              <span className="text-[11px] font-bold uppercase text-outline">Digital Penetration</span>
              <div className="flex items-baseline gap-1 mt-1">
                <span className="text-[22px] font-bold text-secondary">
                  {overview ? overview.digital_penetration_pct.toFixed(1) : '0.0'}%
                </span>
                <span className="text-[12px] text-emerald-600 font-bold">UPI / QR</span>
              </div>
              <span className="text-[11px] text-outline mt-0.5">App UPI & Conductor ETM</span>
            </div>
            <div className="w-10 h-10 rounded-lg bg-blue-50 flex items-center justify-center text-secondary">
              <span className="material-symbols-outlined text-[24px]">qr_code_scanner</span>
            </div>
          </div>
        </div>

        {/* 3-Way Channel Breakdown Cards & Donut Chart Grid */}
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-space-lg">
          {/* Three Channel Cards (7 Columns) */}
          <div className="lg:col-span-7 space-y-space-md">
            <div className="bg-surface-container-lowest p-space-lg rounded-2xl border border-surface-container space-y-space-md">
              <div className="flex items-center justify-between border-b border-surface-container pb-space-sm">
                <div>
                  <h2 className="font-title-lg text-title-lg font-bold text-on-surface">
                    Three-Way Channel Reconciliation (DB)
                  </h2>
                  <p className="font-body-sm text-body-sm text-outline">
                    Automated tri-party audit between Citizen App, Handheld ETMs, and Depot Vault
                  </p>
                </div>
                <span className="px-2.5 py-1 rounded bg-surface-container text-on-surface-variant font-mono text-[11px]">
                  Real-time Ledger
                </span>
              </div>

              {/* Channel 1: Citizen App Online UPI */}
              <div className="p-space-md bg-blue-50/60 rounded-xl border border-blue-200 flex items-center justify-between">
                <div className="flex items-center gap-space-md">
                  <div className="w-10 h-10 rounded-xl bg-secondary text-white flex items-center justify-center">
                    <span className="material-symbols-outlined text-[22px]">phone_android</span>
                  </div>
                  <div>
                    <span className="font-bold text-[14px] text-blue-950 block">Citizen App Online UPI</span>
                    <span className="text-[11px] text-blue-700">In-App PIN Purchases • Direct Bank Settlement</span>
                  </div>
                </div>
                <div className="text-right">
                  <span className="text-[18px] font-bold text-secondary block">
                    ₹{overview ? overview.channel_app_upi.toLocaleString('en-IN') : '0'}
                  </span>
                  <span className="text-[11px] font-bold text-blue-900 bg-blue-100 px-2 py-0.5 rounded-full">
                    {overview && overview.total_day_collection > 0
                      ? ((overview.channel_app_upi / overview.total_day_collection) * 100).toFixed(1)
                      : '0.0'}% Share
                  </span>
                </div>
              </div>

              {/* Channel 2: Conductor ETM On-Bus UPI QR */}
              <div className="p-space-md bg-indigo-50/60 rounded-xl border border-indigo-200 flex items-center justify-between">
                <div className="flex items-center gap-space-md">
                  <div className="w-10 h-10 rounded-xl bg-indigo-600 text-white flex items-center justify-center">
                    <span className="material-symbols-outlined text-[22px]">point_of_sale</span>
                  </div>
                  <div>
                    <span className="font-bold text-[14px] text-indigo-950 block">Conductor ETM On-Bus UPI</span>
                    <span className="text-[11px] text-indigo-700">Dynamic UPI QR On ETM Handheld</span>
                  </div>
                </div>
                <div className="text-right">
                  <span className="text-[18px] font-bold text-indigo-900 block">
                    ₹{overview ? overview.channel_etm_upi.toLocaleString('en-IN') : '0'}
                  </span>
                  <span className="text-[11px] font-bold text-indigo-900 bg-indigo-100 px-2 py-0.5 rounded-full">
                    {overview && overview.total_day_collection > 0
                      ? ((overview.channel_etm_upi / overview.total_day_collection) * 100).toFixed(1)
                      : '0.0'}% Share
                  </span>
                </div>
              </div>

              {/* Channel 3: Conductor On-Bus Cash Sales */}
              <div className="p-space-md bg-gray-50 rounded-xl border border-gray-200 flex items-center justify-between">
                <div className="flex items-center gap-space-md">
                  <div className="w-10 h-10 rounded-xl bg-gray-600 text-white flex items-center justify-center">
                    <span className="material-symbols-outlined text-[22px]">payments</span>
                  </div>
                  <div>
                    <span className="font-bold text-[14px] text-gray-900 block">Conductor On-Bus Cash Sales</span>
                    <span className="text-[11px] text-gray-600">Physical Cash Collected • Depot Vault Turn-in</span>
                  </div>
                </div>
                <div className="text-right">
                  <span className="text-[18px] font-bold text-gray-800 block">
                    ₹{overview ? overview.channel_cash.toLocaleString('en-IN') : '0'}
                  </span>
                  <span className="text-[11px] font-bold text-gray-700 bg-gray-200 px-2 py-0.5 rounded-full">
                    {overview && overview.total_day_collection > 0
                      ? ((overview.channel_cash / overview.total_day_collection) * 100).toFixed(1)
                      : '0.0'}% Share
                  </span>
                </div>
              </div>
            </div>
          </div>

          {/* SVG Donut Chart & Revenue Split (5 Columns) */}
          <div className="lg:col-span-5 bg-surface-container-lowest p-space-lg rounded-2xl border border-surface-container flex flex-col justify-between">
            <div className="border-b border-surface-container pb-space-sm">
              <h3 className="font-title-lg text-title-lg font-bold text-on-surface">Payment Channel Split</h3>
              <p className="font-body-sm text-body-sm text-outline">Real-time settlement proportions</p>
            </div>

            {/* SVG Donut */}
            <div className="relative flex items-center justify-center my-space-md">
              <svg className="w-48 h-48 transform -rotate-90" viewBox="0 0 100 100">
                {/* Background circle */}
                <circle cx="50" cy="50" r="38" fill="transparent" stroke="#eff4ff" strokeWidth="12" />

                {/* Segment 1: Citizen App UPI (45.3% -> 108.15 / 238.76) */}
                <circle
                  cx="50"
                  cy="50"
                  r="38"
                  fill="transparent"
                  stroke="#0051d5"
                  strokeWidth="12"
                  strokeDasharray="108.15 238.76"
                  strokeDashoffset="0"
                  strokeLinecap="round"
                />

                {/* Segment 2: ETM UPI (28.0% -> 66.85 / 238.76) */}
                <circle
                  cx="50"
                  cy="50"
                  r="38"
                  fill="transparent"
                  stroke="#316bf3"
                  strokeWidth="12"
                  strokeDasharray="66.85 238.76"
                  strokeDashoffset="-108.15"
                  strokeLinecap="round"
                />

                {/* Segment 3: Cash (26.7% -> 63.74 / 238.76) */}
                <circle
                  cx="50"
                  cy="50"
                  r="38"
                  fill="transparent"
                  stroke="#76777d"
                  strokeWidth="12"
                  strokeDasharray="63.74 238.76"
                  strokeDashoffset="-175"
                  strokeLinecap="round"
                />
              </svg>

              {/* Center Donut Label */}
              <div className="absolute inset-0 flex flex-col items-center justify-center pointer-events-none">
                <span className="text-[18px] font-bold text-on-surface">₹4.82L</span>
                <span className="text-[10px] font-bold text-outline uppercase tracking-wider">Total Today</span>
              </div>
            </div>

            {/* Donut Legend */}
            <div className="space-y-2 border-t border-surface-container pt-space-sm text-[12px]">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <span className="w-3 h-3 rounded-full bg-secondary"></span>
                  <span className="text-on-surface font-medium">Citizen App Online UPI</span>
                </div>
                <span className="font-bold text-on-surface">45.3% (₹2.18L)</span>
              </div>

              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <span className="w-3 h-3 rounded-full bg-secondary-container"></span>
                  <span className="text-on-surface font-medium">ETM On-Bus Dynamic QR</span>
                </div>
                <span className="font-bold text-on-surface">28.0% (₹1.35L)</span>
              </div>

              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <span className="w-3 h-3 rounded-full bg-outline"></span>
                  <span className="text-on-surface font-medium">Conductor Cash Ticket Sales</span>
                </div>
                <span className="font-bold text-on-surface">26.7% (₹1.28L)</span>
              </div>
            </div>
          </div>
        </div>

        {/* Corridor Load Curve & Yield Bottlenecks */}
        <div className="bg-surface-container-lowest p-space-lg rounded-2xl border border-surface-container space-y-space-md">
          <div className="flex flex-wrap items-center justify-between gap-space-sm border-b border-surface-container pb-space-sm">
            <div>
              <h2 className="font-title-lg text-title-lg font-bold text-on-surface">
                Corridor Load Curve & Hourly Yield Bottlenecks
              </h2>
              <p className="font-body-sm text-body-sm text-outline">
                Hourly passenger density, peak congestion windows, and route yield across Nashik network
              </p>
            </div>

            <div className="flex items-center gap-2 text-[11px] font-bold">
              <span className="px-2.5 py-1 rounded bg-amber-100 text-amber-800">Morning Peak: 08:00 - 10:00</span>
              <span className="px-2.5 py-1 rounded bg-blue-100 text-blue-800">Evening Peak: 17:00 - 20:00</span>
            </div>
          </div>

          {/* Hourly Density Bar Chart */}
          <div className="w-full bg-surface-container-low p-space-md rounded-xl">
            <div className="flex items-end justify-between gap-1 h-40 pt-4">
              {hourlyData.map((d) => (
                <div key={d.time} className="flex-1 flex flex-col items-center gap-1.5 h-full justify-end group">
                  <div
                    style={{ height: `${d.height}%` }}
                    className={`w-full max-w-[28px] rounded-t transition-all ${
                      d.peak
                        ? 'bg-secondary group-hover:bg-blue-700'
                        : 'bg-secondary-fixed group-hover:bg-secondary'
                    }`}
                    title={`${d.time}: ${d.pax} passengers`}
                  ></div>
                  <span className="text-[10px] text-outline font-mono font-medium">{d.time}</span>
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* End-of-Shift Conductor ETM Audit Table */}
        <div className="bg-surface-container-lowest p-space-lg rounded-2xl border border-surface-container space-y-space-md">
          <div className="flex flex-wrap items-center justify-between gap-space-md border-b border-surface-container pb-space-sm">
            <div>
              <h2 className="font-title-lg text-title-lg font-bold text-on-surface">
                End-of-Shift Conductor ETM Audit
              </h2>
              <p className="font-body-sm text-body-sm text-outline">
                Turn-in cash reconciliation & electronic settlement verification
              </p>
            </div>

            {/* Filter and Search */}
            <div className="flex items-center gap-space-sm flex-wrap">
              <div className="relative">
                <span className="material-symbols-outlined absolute left-2.5 top-2 text-[18px] text-outline">
                  search
                </span>
                <input
                  type="text"
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  placeholder="Search Conductor / ETM..."
                  className="bg-surface-container-low pl-9 pr-3 py-1.5 rounded-lg text-body-sm text-on-surface focus:outline-none w-56 border border-transparent focus:border-secondary"
                />
              </div>

              <select
                value={vaultStatusFilter}
                onChange={(e) => setVaultStatusFilter(e.target.value)}
                className="bg-surface-container-low text-body-sm text-on-surface px-3 py-1.5 rounded-lg focus:outline-none cursor-pointer border border-surface-container"
              >
                <option value="ALL">All Vault Statuses</option>
                <option value="PENDING_TURNIN">Pending Turn-in (1)</option>
                <option value="RECONCILED">Reconciled (3)</option>
                <option value="DISCREPANCY">Discrepancy Flag (1)</option>
              </select>
            </div>
          </div>

          {/* Table */}
          <div className="overflow-x-auto">
            <table className="w-full text-left text-body-sm">
              <thead className="bg-surface-container-low text-outline text-[11px] uppercase font-bold">
                <tr>
                  <th className="py-2.5 px-3 rounded-l-lg">Conductor & ID</th>
                  <th className="py-2.5 px-3">ETM & Bus</th>
                  <th className="py-2.5 px-3">Corridor</th>
                  <th className="py-2.5 px-3">Cash Handover</th>
                  <th className="py-2.5 px-3">ETM UPI QR</th>
                  <th className="py-2.5 px-3">Total Rev</th>
                  <th className="py-2.5 px-3">Vault Status</th>
                  <th className="py-2.5 px-3 text-right rounded-r-lg">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-surface-container">
                {filteredAudits.map((audit) => (
                  <tr key={audit.id} className="hover:bg-surface-container-low transition-colors">
                    <td className="py-3 px-3">
                      <div className="flex flex-col">
                        <span className="font-bold text-on-surface text-[13px]">{audit.conductorName}</span>
                        <span className="text-[11px] text-outline font-mono">{audit.employeeId}</span>
                      </div>
                    </td>
                    <td className="py-3 px-3">
                      <div className="flex flex-col">
                        <span className="font-medium text-on-surface text-[12px]">{audit.busNumber}</span>
                        <span className="text-[11px] text-outline font-mono">{audit.etmDeviceNumber}</span>
                      </div>
                    </td>
                    <td className="py-3 px-3">
                      <span className="px-2 py-0.5 rounded bg-surface-container text-on-surface font-semibold text-[11px]">
                        {audit.routeNumber}
                      </span>
                    </td>
                    <td className="py-3 px-3 font-semibold text-on-surface">₹{audit.cashCollected.toLocaleString()}</td>
                    <td className="py-3 px-3 font-semibold text-secondary">₹{audit.upiCollected.toLocaleString()}</td>
                    <td className="py-3 px-3 font-bold text-on-surface">₹{audit.totalCollected.toLocaleString()}</td>
                    <td className="py-3 px-3">
                      <span
                        className={`px-2.5 py-1 rounded-full text-[10px] font-bold uppercase ${
                          audit.vaultStatus === 'RECONCILED'
                            ? 'bg-emerald-100 text-emerald-800'
                            : audit.vaultStatus === 'DISCREPANCY'
                            ? 'bg-red-100 text-red-800 animate-pulse'
                            : 'bg-amber-100 text-amber-800'
                        }`}
                      >
                        {audit.vaultStatus === 'RECONCILED'
                          ? 'Reconciled'
                          : audit.vaultStatus === 'DISCREPANCY'
                          ? `Discrepancy (₹${audit.varianceAmount})`
                          : 'Pending Turn-in'}
                      </span>
                    </td>
                    <td className="py-3 px-3 text-right">
                      {audit.vaultStatus === 'RECONCILED' ? (
                        <span className="text-emerald-700 text-[11px] font-semibold flex items-center justify-end gap-1">
                          <span className="material-symbols-outlined text-[15px]">verified</span>
                          <span>Turned In</span>
                        </span>
                      ) : (
                        <button
                          onClick={() => handleReconcile(audit.id)}
                          className="px-3 py-1 rounded-lg bg-secondary hover:bg-blue-700 text-white font-bold text-[11px] transition-colors"
                        >
                          Lock & Reconcile
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
};
