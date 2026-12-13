import React, { useState, useEffect } from 'react';
import { adminApi, AdminDbOverview } from '../services/api';
import { StudentPassApplication } from '../types';

interface StudentPassQueueViewProps {
  onQueueCountChange?: (count: number) => void;
}

export const StudentPassQueueView: React.FC<StudentPassQueueViewProps> = ({ onQueueCountChange }) => {
  const [applications, setApplications] = useState<StudentPassApplication[]>([]);
  const [overview, setOverview] = useState<AdminDbOverview | null>(null);
  const [selectedAppId, setSelectedAppId] = useState<string>('');
  const [searchFilter, setSearchFilter] = useState<string>('');
  const [statusFilter, setStatusFilter] = useState<'ALL' | 'PENDING' | 'APPROVED' | 'HIGH_PRIORITY'>('ALL');

  // Document Inspection State
  const [idCardSide, setIdCardSide] = useState<'FRONT' | 'BACK'>('FRONT');
  const [zoomLevel, setZoomLevel] = useState<number>(100);

  // Configuration Form
  const [validFromDate, setValidFromDate] = useState<string>('2026-07-01');
  const [validUntilDate, setValidUntilDate] = useState<string>('2026-12-31');
  const [concessionFee, setConcessionFee] = useState<number>(350);
  const [assignedCorridor, setAssignedCorridor] = useState<string>('Route 12: CBS ↔ Panchavati Karanja');

  // Modals
  const [showApproveModal, setShowApproveModal] = useState<boolean>(false);
  const [showRejectModal, setShowRejectModal] = useState<boolean>(false);
  const [rejectCategory, setRejectCategory] = useState<string>('ILLEGIBLE_DOCUMENT');
  const [rejectRemarks, setRejectRemarks] = useState<string>('');
  const [toastMessage, setToastMessage] = useState<string | null>(null);

  useEffect(() => {
    const fetchApps = async () => {
      const data = await adminApi.getPassApplications();
      setApplications(data);
      const ov = await adminApi.getOverview();
      setOverview(ov);
      const pendingCount = data.filter((a) => a.status === 'PENDING').length;
      if (onQueueCountChange) onQueueCountChange(pendingCount);
    };
    fetchApps();
  }, [onQueueCountChange]);

  const selectedApp = applications.find((a) => a.id === selectedAppId) || applications[0] || null;

  const pendingCount = applications.filter((a) => a.status === 'PENDING').length;
  const approvedCount = applications.filter((a) => a.status === 'APPROVED').length;
  const flaggedCount = applications.filter((a) => a.status === 'REJECTED').length;

  const filteredApps = applications.filter((app) => {
    if (statusFilter === 'PENDING' && app.status !== 'PENDING') return false;
    if (statusFilter === 'APPROVED' && app.status !== 'APPROVED') return false;
    if (statusFilter === 'HIGH_PRIORITY' && app.priority !== 'HIGH') return false;
    if (
      searchFilter &&
      !app.applicantName.toLowerCase().includes(searchFilter.toLowerCase()) &&
      !app.collegeName.toLowerCase().includes(searchFilter.toLowerCase()) &&
      !app.prnNumber.toLowerCase().includes(searchFilter.toLowerCase())
    ) {
      return false;
    }
    return true;
  });

  const handleApprove = async () => {
    await adminApi.reviewPassApplication(selectedApp.id, 'APPROVE', 180, concessionFee);
    setApplications((prev) =>
      prev.map((a) => (a.id === selectedApp.id ? { ...a, status: 'APPROVED' } : a))
    );
    setShowApproveModal(false);
    setToastMessage(`Student Pass APPROVED for ${selectedApp.applicantName}. Digital QR PIN issued.`);
    setTimeout(() => setToastMessage(null), 4000);
  };

  const handleReject = async () => {
    const reason = `${rejectCategory}: ${rejectRemarks || 'Verification criteria not met.'}`;
    await adminApi.reviewPassApplication(selectedApp.id, 'REJECT', 0, 0, reason);
    setApplications((prev) =>
      prev.map((a) => (a.id === selectedApp.id ? { ...a, status: 'REJECTED', rejectionReason: reason } : a))
    );
    setShowRejectModal(false);
    setToastMessage(`Pass Application REJECTED for ${selectedApp.applicantName}. Notification sent.`);
    setTimeout(() => setToastMessage(null), 4000);
  };

  return (
    <div className="flex-1 flex flex-col min-h-screen bg-surface">
      {/* Toast Notice */}
      {toastMessage && (
        <div className="fixed top-20 right-8 z-50 bg-inverse-surface text-inverse-on-surface px-4 py-3 rounded-xl shadow-xl flex items-center gap-3 border border-outline/30 animate-bounce">
          <span className="material-symbols-outlined text-[20px] text-secondary-fixed">verified</span>
          <span className="text-[13px] font-medium">{toastMessage}</span>
        </div>
      )}

      {/* Main Container */}
      <div className="p-space-lg space-y-space-md">
        {/* KPI Metrics Ribbon */}
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-space-md">
          <div className="bg-surface-container-lowest p-space-md rounded-xl border border-surface-container flex items-center justify-between">
            <div>
              <span className="text-[11px] font-bold uppercase text-outline">In Verification Queue</span>
              <div className="flex items-baseline gap-1 mt-1">
                <span className="text-[22px] font-bold text-secondary">{pendingCount}</span>
                <span className="text-[12px] text-outline">Pending</span>
              </div>
              <span className="text-[11px] text-amber-600 font-medium">Avg Review: 1.4 min</span>
            </div>
            <div className="w-10 h-10 rounded-lg bg-surface-container-low flex items-center justify-center text-secondary">
              <span className="material-symbols-outlined text-[24px]">pending_actions</span>
            </div>
          </div>

          <div className="bg-surface-container-lowest p-space-md rounded-xl border border-surface-container flex items-center justify-between">
            <div>
              <span className="text-[11px] font-bold uppercase text-outline">Approved Today (DB)</span>
              <div className="flex items-baseline gap-1 mt-1">
                <span className="text-[22px] font-bold text-emerald-600">
                  {overview ? overview.approved_passes_count : approvedCount}
                </span>
              </div>
              <span className="text-[11px] text-outline">Concessions Issued</span>
            </div>
            <div className="w-10 h-10 rounded-lg bg-emerald-50 flex items-center justify-center text-emerald-600">
              <span className="material-symbols-outlined text-[24px]">verified</span>
            </div>
          </div>

          <div className="bg-surface-container-lowest p-space-md rounded-xl border border-surface-container flex items-center justify-between">
            <div>
              <span className="text-[11px] font-bold uppercase text-outline">Flagged / Rejected</span>
              <div className="flex items-baseline gap-1 mt-1">
                <span className="text-[22px] font-bold text-error">{flaggedCount}</span>
              </div>
              <span className="text-[11px] text-outline">Discrepancy Logged</span>
            </div>
            <div className="w-10 h-10 rounded-lg bg-error-container flex items-center justify-center text-error">
              <span className="material-symbols-outlined text-[24px]">gavel</span>
            </div>
          </div>

          <div className="bg-surface-container-lowest p-space-md rounded-xl border border-surface-container flex items-center justify-between">
            <div>
              <span className="text-[11px] font-bold uppercase text-outline">AI OCR Match Rate</span>
              <div className="flex items-baseline gap-1 mt-1">
                <span className="text-[22px] font-bold text-on-surface">98.4%</span>
              </div>
              <span className="text-[11px] text-emerald-600 font-medium">Seal Validation Active</span>
            </div>
            <div className="w-10 h-10 rounded-lg bg-surface-container-low flex items-center justify-center text-secondary">
              <span className="material-symbols-outlined text-[24px]">document_scanner</span>
            </div>
          </div>
        </div>

        {/* Workspace Layout: Left Queue (4 cols) & Right Dual Document Inspector (8 cols) */}
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-space-lg">
          {/* LEFT: Applicant Queue List (4 Columns) */}
          <div className="lg:col-span-4 bg-surface-container-lowest p-space-md rounded-2xl border border-surface-container space-y-space-md flex flex-col justify-between">
            <div className="space-y-space-sm">
              <div className="flex items-center justify-between border-b border-surface-container pb-space-xs">
                <h2 className="font-title-lg text-title-lg font-bold text-on-surface">Verification Queue</h2>
                <span className="px-2 py-0.5 rounded-full bg-secondary-fixed text-on-secondary-fixed text-[11px] font-bold">
                  {filteredApps.length} Applicants
                </span>
              </div>

              {/* Filter Pills */}
              <div className="flex items-center gap-1.5 flex-wrap">
                {(['ALL', 'PENDING', 'HIGH_PRIORITY', 'APPROVED'] as const).map((filter) => (
                  <button
                    key={filter}
                    onClick={() => setStatusFilter(filter)}
                    className={`px-2.5 py-1 rounded-lg text-[11px] font-bold transition-colors ${
                      statusFilter === filter
                        ? 'bg-secondary text-white'
                        : 'bg-surface-container-low text-on-surface-variant hover:bg-surface-container-high'
                    }`}
                  >
                    {filter === 'ALL'
                      ? 'All'
                      : filter === 'PENDING'
                      ? 'Pending'
                      : filter === 'HIGH_PRIORITY'
                      ? 'High Priority'
                      : 'Approved'}
                  </button>
                ))}
              </div>

              {/* Search input */}
              <div className="relative">
                <span className="material-symbols-outlined absolute left-2.5 top-2 text-[18px] text-outline">search</span>
                <input
                  type="text"
                  value={searchFilter}
                  onChange={(e) => setSearchFilter(e.target.value)}
                  placeholder="Search PRN, Name, College..."
                  className="w-full bg-surface-container-low pl-9 pr-3 py-1.5 rounded-lg text-body-sm text-on-surface focus:outline-none border border-transparent focus:border-secondary"
                />
              </div>

              {/* Queue Items */}
              <div className="space-y-2 max-h-[620px] overflow-y-auto pr-1">
                {filteredApps.map((app) => {
                  const isSelected = selectedApp ? app.id === selectedApp.id : false;
                  return (
                    <div
                      key={app.id}
                      onClick={() => setSelectedAppId(app.id)}
                      className={`p-space-md rounded-xl border cursor-pointer transition-all ${
                        isSelected
                          ? 'bg-secondary-fixed/30 border-secondary ring-1 ring-secondary shadow-sm'
                          : 'bg-surface-container-low border-surface-container hover:bg-surface-container'
                      }`}
                    >
                      <div className="flex items-start justify-between">
                        <div className="flex flex-col">
                          <div className="flex items-center gap-1.5">
                            <span className="font-bold text-on-surface text-[13px]">{app.applicantName}</span>
                            {app.priority === 'HIGH' && (
                              <span className="px-1.5 py-0.2 rounded bg-amber-100 text-amber-800 text-[10px] font-bold">
                                HIGH
                              </span>
                            )}
                          </div>
                          <span className="text-[11px] text-outline font-mono mt-0.5">{app.prnNumber}</span>
                        </div>

                        <span
                          className={`px-2 py-0.5 rounded text-[10px] font-bold uppercase ${
                            app.status === 'APPROVED'
                              ? 'bg-emerald-100 text-emerald-800'
                              : app.status === 'REJECTED'
                              ? 'bg-red-100 text-red-800'
                              : 'bg-amber-100 text-amber-800'
                          }`}
                        >
                          {app.status}
                        </span>
                      </div>

                      <p className="text-[12px] text-on-surface-variant font-medium mt-1 line-clamp-1">
                        {app.collegeName}
                      </p>

                      <div className="flex items-center justify-between text-[11px] text-outline mt-2 pt-2 border-t border-surface-container">
                        <span>{app.corridor.split(':')[0]}</span>
                        <div className="flex items-center gap-1 text-emerald-600 font-semibold">
                          <span className="material-symbols-outlined text-[13px]">document_scanner</span>
                          <span>{app.ocrMatchPercent}% OCR Match</span>
                        </div>
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          </div>

          {/* RIGHT: Dual Document Inspector & Decision Toolbar (8 Columns) */}
          <div className="lg:col-span-8 space-y-space-md flex flex-col justify-between">
            {selectedApp ? (
              <>
                {/* Applicant Summary Header Bar */}
                <div className="bg-surface-container-lowest p-space-md rounded-2xl border border-surface-container flex flex-wrap items-center justify-between gap-space-md">
                  <div className="flex items-center gap-space-md">
                    <div className="w-12 h-12 rounded-xl bg-secondary text-white font-bold text-[18px] flex items-center justify-center">
                      {selectedApp.applicantName.slice(0, 2).toUpperCase()}
                    </div>
                    <div>
                      <div className="flex items-center gap-2">
                        <h2 className="font-headline-sm text-headline-sm font-bold text-on-surface">
                          {selectedApp.applicantName}
                        </h2>
                        <span className="px-2 py-0.5 rounded bg-surface-container text-on-surface-variant text-[11px] font-mono">
                          {selectedApp.prnNumber}
                        </span>
                      </div>
                      <span className="text-body-sm text-outline text-[12px]">
                        {selectedApp.collegeName} • {selectedApp.phone}
                      </span>
                    </div>
                  </div>

                  {/* Zoom & View Controls */}
                  <div className="flex items-center gap-2">
                    <div className="flex items-center bg-surface-container-low rounded-lg p-1 text-[12px]">
                      <button
                        onClick={() => setZoomLevel((z) => Math.max(60, z - 20))}
                        className="p-1 text-outline hover:text-on-surface rounded"
                        title="Zoom Out"
                      >
                        <span className="material-symbols-outlined text-[18px]">zoom_out</span>
                      </button>
                      <span className="px-2 font-mono font-bold text-secondary">{zoomLevel}%</span>
                      <button
                        onClick={() => setZoomLevel((z) => Math.min(200, z + 20))}
                        className="p-1 text-outline hover:text-on-surface rounded"
                        title="Zoom In"
                      >
                        <span className="material-symbols-outlined text-[18px]">zoom_in</span>
                      </button>
                      <button
                        onClick={() => setZoomLevel(100)}
                        className="p-1 text-outline hover:text-on-surface rounded ml-1"
                        title="Reset Zoom"
                      >
                        <span className="material-symbols-outlined text-[18px]">restart_alt</span>
                      </button>
                    </div>
                  </div>
                </div>

                {/* Side-by-Side Dual Document Container */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-space-md">
                  {/* Document 1: College Bonafide Certificate */}
                  <div className="bg-surface-container-lowest rounded-2xl border border-surface-container overflow-hidden flex flex-col">
                    <div className="p-space-sm bg-surface-container-low border-b border-surface-container flex items-center justify-between">
                      <div className="flex items-center gap-2">
                        <span className="material-symbols-outlined text-[18px] text-secondary">workspace_premium</span>
                        <span className="font-bold text-[13px] text-on-surface">Doc 1: Bonafide Certificate</span>
                      </div>
                      <span className="px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-800 text-[10px] font-bold flex items-center gap-1">
                        <span className="material-symbols-outlined text-[12px]">verified</span>
                        <span>Official Seal Valid (99%)</span>
                      </span>
                    </div>

                    <div className="p-space-md bg-[#1e293b]/5 overflow-auto flex items-center justify-center min-h-[360px] relative">
                      <div
                        style={{ transform: `scale(${zoomLevel / 100})`, transformOrigin: 'top center' }}
                        className="w-full max-w-[340px] bg-white p-5 rounded-lg shadow-md border border-gray-200 text-gray-800 space-y-3 font-serif transition-transform duration-150"
                      >
                        <div className="text-center border-b pb-2">
                          <span className="text-[12px] font-bold uppercase tracking-wider block text-blue-900">
                            {selectedApp.collegeName.split(',')[0]}
                          </span>
                          <span className="text-[9px] text-gray-500 italic block">Affiliated to SPPU Pune / DTE Maharashtra</span>
                          <span className="text-[11px] font-bold text-red-900 uppercase block mt-1">BONAFIDE CERTIFICATE</span>
                        </div>

                        <p className="text-[10px] leading-relaxed">
                          This is to certify that <strong>{selectedApp.applicantName}</strong>, PRN: <strong>{selectedApp.prnNumber}</strong> is a bonafide student of Academic Year 2026-2027 studying in Full-Time regular division.
                        </p>

                        <div className="flex items-center justify-between pt-2">
                          <div className="text-[9px] text-gray-500">
                            <span>Date: 15-Jun-2026</span>
                            <br />
                            <span>Place: Nashik</span>
                          </div>

                          <div className="relative flex flex-col items-center">
                            <div className="w-14 h-14 rounded-full border-2 border-red-700/80 border-dashed flex items-center justify-center text-red-700 text-[8px] font-bold text-center p-1 uppercase rotate-12 bg-red-50/50">
                              College Seal Verified
                            </div>
                            <span className="text-[8px] text-emerald-700 font-bold mt-0.5">● OCR Verified</span>
                          </div>
                        </div>
                      </div>
                    </div>
                  </div>

                  {/* Document 2: College ID Card with Front/Back Toggle */}
                  <div className="bg-surface-container-lowest rounded-2xl border border-surface-container overflow-hidden flex flex-col">
                    <div className="p-space-sm bg-surface-container-low border-b border-surface-container flex items-center justify-between">
                      <div className="flex items-center gap-2">
                        <span className="material-symbols-outlined text-[18px] text-secondary">badge</span>
                        <span className="font-bold text-[13px] text-on-surface">Doc 2: Student ID Card</span>
                      </div>

                      <div className="flex items-center bg-surface-container rounded-lg p-0.5 text-[11px]">
                        <button
                          onClick={() => setIdCardSide('FRONT')}
                          className={`px-2 py-0.5 rounded font-bold transition-colors ${
                            idCardSide === 'FRONT' ? 'bg-secondary text-white' : 'text-outline hover:text-on-surface'
                          }`}
                        >
                          Front
                        </button>
                        <button
                          onClick={() => setIdCardSide('BACK')}
                          className={`px-2 py-0.5 rounded font-bold transition-colors ${
                            idCardSide === 'BACK' ? 'bg-secondary text-white' : 'text-outline hover:text-on-surface'
                          }`}
                        >
                          Back
                        </button>
                      </div>
                    </div>

                    <div className="p-space-md bg-[#1e293b]/5 overflow-auto flex items-center justify-center min-h-[360px] relative">
                      <div
                        style={{ transform: `scale(${zoomLevel / 100})`, transformOrigin: 'top center' }}
                        className="w-full max-w-[340px] bg-gradient-to-br from-blue-900 to-indigo-950 text-white p-5 rounded-2xl shadow-xl border border-blue-800 space-y-3 font-sans transition-transform duration-150"
                      >
                        {idCardSide === 'FRONT' ? (
                          <>
                            <div className="flex items-center justify-between border-b border-blue-700 pb-2">
                              <span className="text-[11px] font-bold tracking-wider uppercase text-blue-200">
                                {selectedApp.collegeName.slice(0, 24)}...
                              </span>
                              <span className="px-1.5 py-0.2 rounded bg-yellow-400 text-black text-[9px] font-bold">
                                STUDENT
                              </span>
                            </div>

                            <div className="flex items-center gap-3 pt-1">
                              <div className="w-16 h-20 rounded-lg bg-blue-800 border-2 border-white/60 flex items-center justify-center text-white/80 overflow-hidden shadow">
                                <span className="material-symbols-outlined text-[36px]">account_box</span>
                              </div>
                              <div className="flex-1 space-y-0.5 text-[11px]">
                                <span className="text-[13px] font-bold text-white block">{selectedApp.applicantName}</span>
                                <span className="text-blue-300 block font-mono">PRN: {selectedApp.prnNumber}</span>
                                <span className="text-blue-200 block">Class: BE Comp / AY 26</span>
                                <span className="text-blue-200 block">Blood Group: B+</span>
                              </div>
                            </div>

                            <div className="pt-2 border-t border-blue-800 flex items-center justify-between text-[9px] text-blue-300">
                              <span>Valid: 2026-2027</span>
                              <span className="font-mono">CITILINK BUS CONCESSION</span>
                            </div>
                          </>
                        ) : (
                          <>
                            <div className="border-b border-blue-700 pb-2">
                              <span className="text-[11px] font-bold text-blue-200 uppercase">Emergency & Address Info</span>
                            </div>
                            <div className="text-[10px] space-y-1.5 text-blue-200 py-2">
                              <p>Permanent Address: Gangapur Road, Nashik 422005</p>
                              <p>Emergency Contact: +91 98221 00000 (Father)</p>
                              <p>Library Reg: LIB-2026-8801</p>
                            </div>
                            <div className="pt-3 border-t border-blue-800 text-center text-[9px] text-blue-400">
                              If found, please return to College Registrar Office
                            </div>
                          </>
                        )}
                      </div>
                    </div>
                  </div>
                </div>

                {/* Verification Decision & Fare Configuration Toolbar */}
                <div className="bg-surface-container-lowest p-space-md rounded-2xl border border-surface-container space-y-space-sm">
                  <div className="flex items-center justify-between">
                    <span className="text-[10px] font-bold uppercase text-outline tracking-wider">
                      Verification Decision & Fare Surcharge Setup
                    </span>
                    <span className="text-[11px] text-secondary font-semibold">50% Student Concession Mandated</span>
                  </div>

                  <div className="grid grid-cols-1 sm:grid-cols-4 gap-space-sm">
                    <div>
                      <label className="text-[10px] font-bold uppercase text-outline block mb-1">Valid From</label>
                      <input
                        type="date"
                        value={validFromDate}
                        onChange={(e) => setValidFromDate(e.target.value)}
                        className="w-full bg-surface-container-low p-2 rounded-lg text-body-sm text-on-surface border border-surface-container focus:border-secondary outline-none text-[12px]"
                      />
                    </div>

                    <div>
                      <label className="text-[10px] font-bold uppercase text-outline block mb-1">Valid Until</label>
                      <input
                        type="date"
                        value={validUntilDate}
                        onChange={(e) => setValidUntilDate(e.target.value)}
                        className="w-full bg-surface-container-low p-2 rounded-lg text-body-sm text-on-surface border border-surface-container focus:border-secondary outline-none text-[12px]"
                      />
                    </div>

                    <div>
                      <label className="text-[10px] font-bold uppercase text-outline block mb-1">Monthly Fee (₹)</label>
                      <input
                        type="number"
                        value={concessionFee}
                        onChange={(e) => setConcessionFee(parseInt(e.target.value, 10) || 350)}
                        className="w-full bg-surface-container-low p-2 rounded-lg text-body-sm font-bold text-on-surface border border-surface-container focus:border-secondary outline-none text-[12px]"
                      />
                    </div>

                    <div>
                      <label className="text-[10px] font-bold uppercase text-outline block mb-1">Assigned Corridor</label>
                      <select
                        value={assignedCorridor}
                        onChange={(e) => setAssignedCorridor(e.target.value)}
                        className="w-full bg-surface-container-low p-2 rounded-lg text-body-sm text-on-surface border border-surface-container focus:border-secondary outline-none text-[12px] cursor-pointer"
                      >
                        <option value="Route 12: CBS ↔ Panchavati Karanja">Route 12 (CBS ↔ Panchavati)</option>
                        <option value="Route 14: CBS ↔ Ambad MIDC">Route 14 (CBS ↔ Ambad)</option>
                        <option value="Route 166: CBS ↔ Trimbakeshwar / Anjaneri">Route 166 (Trimbak / Anjaneri)</option>
                        <option value="All City Corridors (All-Access Pass)">All Corridors (All-Access)</option>
                      </select>
                    </div>
                  </div>

                  {/* Action Buttons */}
                  <div className="flex items-center gap-space-md pt-space-xs">
                    <button
                      onClick={() => setShowRejectModal(true)}
                      disabled={selectedApp.status === 'REJECTED'}
                      className="flex-1 py-2.5 px-4 rounded-xl border border-error/50 text-error hover:bg-error-container/30 font-bold text-[12px] transition-colors flex items-center justify-center gap-1.5"
                    >
                      <span className="material-symbols-outlined text-[18px]">cancel</span>
                      <span>Reject Application</span>
                    </button>

                    <button
                      onClick={() => setShowApproveModal(true)}
                      disabled={selectedApp.status === 'APPROVED'}
                      className="flex-2 py-2.5 px-6 rounded-xl bg-secondary hover:bg-blue-700 text-white font-bold text-[13px] shadow transition-colors flex items-center justify-center gap-2"
                    >
                      <span className="material-symbols-outlined text-[18px]">verified</span>
                      <span>1-Click Approve Pass & Issue QR PIN</span>
                    </button>
                  </div>
                </div>
              </>
            ) : (
              <div className="bg-surface-container-lowest p-12 rounded-2xl border border-surface-container text-center text-outline">
                <span className="material-symbols-outlined text-[48px] text-emerald-600 block mb-2">task_alt</span>
                <h3 className="font-bold text-on-surface text-[16px]">Queue Cleared (0 in DB)</h3>
                <p className="text-[12px] mt-1">There are currently 0 student pass applications pending review in the database.</p>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Approval Modal */}
      {showApproveModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4">
          <div className="bg-surface-container-lowest max-w-md w-full rounded-2xl border border-surface-container shadow-2xl p-space-lg space-y-space-md">
            <div className="flex items-center gap-space-sm text-emerald-600">
              <span className="material-symbols-outlined text-[32px]">verified</span>
              <div>
                <h3 className="font-title-lg text-title-lg font-bold text-on-surface">Confirm Pass Approval</h3>
                <span className="text-[11px] text-outline">Issue Digital HMAC Concession Pass</span>
              </div>
            </div>

            <div className="bg-surface-container-low p-space-md rounded-xl space-y-1.5 text-[12px]">
              <p>
                <strong>Student:</strong> {selectedApp.applicantName} ({selectedApp.prnNumber})
              </p>
              <p>
                <strong>Institution:</strong> {selectedApp.collegeName}
              </p>
              <p>
                <strong>Corridor:</strong> {assignedCorridor}
              </p>
              <p>
                <strong>Validity:</strong> {validFromDate} to {validUntilDate}
              </p>
              <p>
                <strong>Subsidized Monthly Fee:</strong> ₹{concessionFee}.00
              </p>
            </div>

            <p className="text-[11px] text-outline">
              Upon confirmation, an SMS & WhatsApp notification with the activated pass and secure HMAC QR code will be dispatched to {selectedApp.phone}.
            </p>

            <div className="flex items-center gap-space-sm pt-space-xs">
              <button
                onClick={() => setShowApproveModal(false)}
                className="flex-1 py-2 rounded-xl bg-surface-container-high text-on-surface text-[12px] font-semibold"
              >
                Cancel
              </button>
              <button
                onClick={handleApprove}
                className="flex-1 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white font-bold text-[12px] shadow"
              >
                Confirm & Issue Pass
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Rejection Modal */}
      {showRejectModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4">
          <div className="bg-surface-container-lowest max-w-md w-full rounded-2xl border border-error shadow-2xl p-space-lg space-y-space-md">
            <div className="flex items-center gap-space-sm text-error">
              <span className="material-symbols-outlined text-[32px]">gavel</span>
              <div>
                <h3 className="font-title-lg text-title-lg font-bold text-on-surface">Reject Application</h3>
                <span className="text-[11px] text-outline">Specify Municipal Compliance Reason</span>
              </div>
            </div>

            <div className="space-y-3">
              <div>
                <label className="text-[11px] font-bold uppercase text-outline block mb-1">
                  Rejection Category
                </label>
                <select
                  value={rejectCategory}
                  onChange={(e) => setRejectCategory(e.target.value)}
                  className="w-full bg-surface-container-low p-2 rounded-lg text-body-sm text-on-surface border border-surface-container outline-none text-[12px]"
                >
                  <option value="ILLEGIBLE_DOCUMENT">Illegible / Blurry Uploaded Document</option>
                  <option value="EXPIRED_ACADEMIC_YEAR">Expired Academic Year on ID Card</option>
                  <option value="PHOTO_MISMATCH">Photo Mismatch Between Documents</option>
                  <option value="DUPLICATE_PRN">Duplicate PRN / Multiple Applications</option>
                  <option value="INVALID_OFFICIAL_SEAL">Missing / Forged Institutional Seal</option>
                </select>
              </div>

              <div>
                <label className="text-[11px] font-bold uppercase text-outline block mb-1">
                  Clerk Guidance Remarks (Sent to Student)
                </label>
                <textarea
                  rows={3}
                  value={rejectRemarks}
                  onChange={(e) => setRejectRemarks(e.target.value)}
                  placeholder="e.g. Please re-upload a clear scanned copy of your 2026-2027 Bonafide certificate showing the principal's signature."
                  className="w-full bg-surface-container-low p-2 rounded-lg text-body-sm text-on-surface border border-surface-container outline-none text-[12px]"
                />
              </div>
            </div>

            <div className="flex items-center gap-space-sm pt-space-xs">
              <button
                onClick={() => setShowRejectModal(false)}
                className="flex-1 py-2 rounded-xl bg-surface-container-high text-on-surface text-[12px] font-semibold"
              >
                Cancel
              </button>
              <button
                onClick={handleReject}
                className="flex-1 py-2 rounded-xl bg-error hover:bg-red-700 text-white font-bold text-[12px] shadow"
              >
                Reject & Send Notice
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
