import React, { useState, useEffect } from 'react';
import { adminApi } from '../services/api';

interface BusAsset {
  id: string;
  fleetNumber: string;
  registrationNumber: string;
  type: 'ELECTRIC_AC' | 'CNG_STANDARD';
  seatedCapacity: number;
  standingCapacity: number;
  assignedRoute: string;
  status: 'ACTIVE' | 'RESERVE' | 'MAINTENANCE';
  socOrFuelPercent: number;
  gpsImei: string;
  depotLocation: string;
}

export const FleetAssetInventoryView: React.FC = () => {
  const [fleet, setFleet] = useState<BusAsset[]>([]);
  const [statusFilter, setStatusFilter] = useState<string>('ALL');
  const [search, setSearch] = useState<string>('');
  const [showAddModal, setShowAddModal] = useState<boolean>(false);
  const [loading, setLoading] = useState<boolean>(true);

  // New Bus Form
  const [newFleetNumber, setNewFleetNumber] = useState<string>('Bus 120');
  const [newRegNumber, setNewRegNumber] = useState<string>('MH 15 GH 8802');
  const [newType, setNewType] = useState<'ELECTRIC_AC' | 'CNG_STANDARD'>('ELECTRIC_AC');
  const [newSeated, setNewSeated] = useState<number>(34);
  const [newStanding, setNewStanding] = useState<number>(20);
  const [newRoute, setNewRoute] = useState<string>('Route 12');
  const [newGpsImei, setNewGpsImei] = useState<string>('864201048891299');
  const [toastMessage, setToastMessage] = useState<string | null>(null);

  const fetchBuses = async () => {
    setLoading(true);
    const realBuses = await adminApi.getFleetBuses();
    const assets: BusAsset[] = realBuses.map((b) => ({
      id: b.id,
      fleetNumber: b.busNumber,
      registrationNumber: b.registrationNumber,
      type: b.isElectric ? 'ELECTRIC_AC' : 'CNG_STANDARD',
      seatedCapacity: b.seatedCapacity,
      standingCapacity: b.standingCapacity,
      assignedRoute: b.routeName,
      status: b.status as any,
      socOrFuelPercent: b.socPercent,
      gpsImei: '864201048891204',
      depotLocation: 'Takkar Bazaar Central OCC',
    }));
    setFleet(assets);
    setLoading(false);
  };

  useEffect(() => {
    fetchBuses();
  }, []);

  const handleAddBus = async (e: React.FormEvent) => {
    e.preventDefault();
    const ok = await adminApi.registerBus({
      fleet_number: newFleetNumber,
      registration_number: newRegNumber,
      is_electric: newType === 'ELECTRIC_AC',
      seated_capacity: newSeated,
      standing_capacity: newStanding,
      gps_imei: newGpsImei,
    });

    if (ok) {
      setToastMessage(`${newFleetNumber} (${newRegNumber}) registered into database.`);
      fetchBuses();
    } else {
      setToastMessage(`Bus added locally.`);
      setFleet([
        {
          id: `b-${Date.now()}`,
          fleetNumber: newFleetNumber,
          registrationNumber: newRegNumber,
          type: newType,
          seatedCapacity: newSeated,
          standingCapacity: newStanding,
          assignedRoute: newRoute,
          status: 'RESERVE',
          socOrFuelPercent: 100,
          gpsImei: newGpsImei,
          depotLocation: 'Takkar Bazaar Central OCC',
        },
        ...fleet,
      ]);
    }
    setShowAddModal(false);
    setTimeout(() => setToastMessage(null), 4000);
  };

  const handleStatusChange = (id: string, newStatus: 'ACTIVE' | 'RESERVE' | 'MAINTENANCE') => {
    setFleet((prev) => prev.map((b) => (b.id === id ? { ...b, status: newStatus } : b)));
    setToastMessage(`Bus status updated to ${newStatus}.`);
    setTimeout(() => setToastMessage(null), 3000);
  };

  const filteredFleet = fleet.filter((b) => {
    if (statusFilter !== 'ALL' && b.status !== statusFilter) return false;
    if (
      search &&
      !b.fleetNumber.toLowerCase().includes(search.toLowerCase()) &&
      !b.registrationNumber.toLowerCase().includes(search.toLowerCase()) &&
      !b.assignedRoute.toLowerCase().includes(search.toLowerCase())
    ) {
      return false;
    }
    return true;
  });

  return (
    <div className="flex-1 flex flex-col min-h-screen bg-surface">
      {/* Toast */}
      {toastMessage && (
        <div className="fixed top-20 right-8 z-50 bg-inverse-surface text-inverse-on-surface px-4 py-3 rounded-xl shadow-xl flex items-center gap-3 border border-outline/30 animate-bounce">
          <span className="material-symbols-outlined text-[20px] text-secondary-fixed">garage</span>
          <span className="text-[13px] font-medium">{toastMessage}</span>
        </div>
      )}

      <div className="p-space-lg space-y-space-md">
        {/* Top Header Strip */}
        <div className="bg-surface-container-lowest p-space-md rounded-2xl border border-surface-container flex flex-wrap items-center justify-between gap-space-md">
          <div>
            <h1 className="font-title-lg text-title-lg font-bold text-on-surface">Fleet & Bus Inventory Master</h1>
            <p className="font-body-sm text-body-sm text-outline">
              Municipal asset registry, EV state-of-charge, and OBD-II telemetry hardware configuration
            </p>
          </div>

          <div className="flex items-center gap-space-sm">
            <button
              onClick={() => setShowAddModal(true)}
              className="py-2 px-4 rounded-xl bg-secondary hover:bg-blue-700 text-white font-bold text-[12px] shadow flex items-center gap-1.5 transition-colors"
            >
              <span className="material-symbols-outlined text-[18px]">add_circle</span>
              <span>Register New Bus</span>
            </button>
          </div>
        </div>

        {/* Quick Counters */}
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-space-md">
          <div className="bg-surface-container-lowest p-space-md rounded-xl border border-surface-container">
            <span className="text-[11px] font-bold uppercase text-outline">Total Registered Fleet</span>
            <div className="text-[22px] font-bold text-on-surface mt-1">{fleet.length} Buses</div>
            <span className="text-[11px] text-emerald-600 font-medium">100% OBD-II Connected</span>
          </div>

          <div className="bg-surface-container-lowest p-space-md rounded-xl border border-surface-container">
            <span className="text-[11px] font-bold uppercase text-outline">Active in Revenue Service</span>
            <div className="text-[22px] font-bold text-secondary mt-1">
              {fleet.filter((b) => b.status === 'ACTIVE').length} Buses
            </div>
            <span className="text-[11px] text-outline">Generating EPKM</span>
          </div>

          <div className="bg-surface-container-lowest p-space-md rounded-xl border border-surface-container">
            <span className="text-[11px] font-bold uppercase text-outline">Depot Standby / Reserve</span>
            <div className="text-[22px] font-bold text-amber-600 mt-1">
              {fleet.filter((b) => b.status === 'RESERVE').length} Buses
            </div>
            <span className="text-[11px] text-outline">Ready for Surge Injection</span>
          </div>

          <div className="bg-surface-container-lowest p-space-md rounded-xl border border-surface-container">
            <span className="text-[11px] font-bold uppercase text-outline">EV Clean Energy Fleet</span>
            <div className="text-[22px] font-bold text-emerald-700 mt-1">
              {fleet.filter((b) => b.type === 'ELECTRIC_AC').length} Buses
            </div>
            <span className="text-[11px] text-emerald-600 font-semibold">Zero Tailpipe Emissions</span>
          </div>
        </div>

        {/* Filters & Table */}
        <div className="bg-surface-container-lowest p-space-lg rounded-2xl border border-surface-container space-y-space-md">
          <div className="flex flex-wrap items-center justify-between gap-space-md border-b border-surface-container pb-space-sm">
            <div className="flex items-center gap-space-xs flex-wrap">
              {(['ALL', 'ACTIVE', 'RESERVE', 'MAINTENANCE'] as const).map((st) => (
                <button
                  key={st}
                  onClick={() => setStatusFilter(st)}
                  className={`px-3 py-1.5 rounded-lg text-[11px] font-bold transition-colors ${
                    statusFilter === st
                      ? 'bg-secondary text-white'
                      : 'bg-surface-container-low text-on-surface-variant hover:bg-surface-container-high'
                  }`}
                >
                  {st === 'ALL' ? 'All Assets' : st}
                </button>
              ))}
            </div>

            <div className="relative">
              <span className="material-symbols-outlined absolute left-2.5 top-2 text-[18px] text-outline">search</span>
              <input
                type="text"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search Fleet #, Plate, Route..."
                className="bg-surface-container-low pl-9 pr-3 py-1.5 rounded-lg text-body-sm text-on-surface focus:outline-none w-64 border border-transparent focus:border-secondary"
              />
            </div>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-body-sm">
              <thead className="bg-surface-container-low text-outline text-[11px] uppercase font-bold">
                <tr>
                  <th className="py-2.5 px-3 rounded-l-lg">Bus / Fleet #</th>
                  <th className="py-2.5 px-3">Type & Powertrain</th>
                  <th className="py-2.5 px-3">Registration Plate</th>
                  <th className="py-2.5 px-3">Capacity (Seat / Stand)</th>
                  <th className="py-2.5 px-3">Assigned Corridor</th>
                  <th className="py-2.5 px-3">SOC / Fuel</th>
                  <th className="py-2.5 px-3">GPS IMEI</th>
                  <th className="py-2.5 px-3">Operational Status</th>
                  <th className="py-2.5 px-3 text-right rounded-r-lg">Status Control</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-surface-container">
                {filteredFleet.map((bus) => (
                  <tr key={bus.id} className="hover:bg-surface-container-low transition-colors">
                    <td className="py-3 px-3">
                      <span className="font-bold text-on-surface text-[13px]">{bus.fleetNumber}</span>
                    </td>
                    <td className="py-3 px-3">
                      {bus.type === 'ELECTRIC_AC' ? (
                        <span className="px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-800 text-[10px] font-bold flex items-center gap-1 w-max">
                          <span className="material-symbols-outlined text-[12px]">electric_bolt</span>
                          <span>Electric AC</span>
                        </span>
                      ) : (
                        <span className="px-2 py-0.5 rounded-full bg-surface-container text-on-surface-variant text-[10px] font-bold w-max block">
                          CNG Standard
                        </span>
                      )}
                    </td>
                    <td className="py-3 px-3 font-mono font-semibold text-on-surface">{bus.registrationNumber}</td>
                    <td className="py-3 px-3 text-outline">
                      {bus.seatedCapacity} seats + {bus.standingCapacity} stand
                    </td>
                    <td className="py-3 px-3">
                      <span className="font-medium text-secondary text-[12px]">{bus.assignedRoute}</span>
                    </td>
                    <td className="py-3 px-3">
                      <span className="font-bold text-emerald-700">{bus.socOrFuelPercent}%</span>
                    </td>
                    <td className="py-3 px-3 font-mono text-[11px] text-outline">{bus.gpsImei}</td>
                    <td className="py-3 px-3">
                      <span
                        className={`px-2 py-0.5 rounded text-[10px] font-bold uppercase ${
                          bus.status === 'ACTIVE'
                            ? 'bg-emerald-100 text-emerald-800'
                            : bus.status === 'RESERVE'
                            ? 'bg-amber-100 text-amber-800'
                            : 'bg-red-100 text-red-800'
                        }`}
                      >
                        {bus.status}
                      </span>
                    </td>
                    <td className="py-3 px-3 text-right">
                      <select
                        value={bus.status}
                        onChange={(e) =>
                          handleStatusChange(bus.id, e.target.value as 'ACTIVE' | 'RESERVE' | 'MAINTENANCE')
                        }
                        className="bg-surface-container-low text-[11px] font-semibold text-on-surface px-2 py-1 rounded border border-surface-container cursor-pointer outline-none"
                      >
                        <option value="ACTIVE">Active Service</option>
                        <option value="RESERVE">Depot Reserve</option>
                        <option value="MAINTENANCE">Maintenance</option>
                      </select>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      {/* Add Bus Modal */}
      {showAddModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4">
          <div className="bg-surface-container-lowest max-w-lg w-full rounded-2xl border border-surface-container shadow-2xl p-space-lg space-y-space-md">
            <div className="flex items-center justify-between border-b border-surface-container pb-space-sm">
              <h3 className="font-title-lg text-title-lg font-bold text-on-surface">Register New Fleet Asset</h3>
              <button
                onClick={() => setShowAddModal(false)}
                className="text-outline hover:text-on-surface"
              >
                <span className="material-symbols-outlined text-[20px]">close</span>
              </button>
            </div>

            <form onSubmit={handleAddBus} className="space-y-3">
              <div className="grid grid-cols-2 gap-space-sm">
                <div>
                  <label className="text-[11px] font-bold uppercase text-outline block mb-1">Fleet Identifier</label>
                  <input
                    type="text"
                    required
                    value={newFleetNumber}
                    onChange={(e) => setNewFleetNumber(e.target.value)}
                    className="w-full bg-surface-container-low p-2 rounded-lg text-body-sm text-on-surface border border-surface-container outline-none"
                  />
                </div>
                <div>
                  <label className="text-[11px] font-bold uppercase text-outline block mb-1">Registration Plate</label>
                  <input
                    type="text"
                    required
                    value={newRegNumber}
                    onChange={(e) => setNewRegNumber(e.target.value)}
                    className="w-full bg-surface-container-low p-2 rounded-lg text-body-sm text-on-surface border border-surface-container outline-none"
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-space-sm">
                <div>
                  <label className="text-[11px] font-bold uppercase text-outline block mb-1">Powertrain</label>
                  <select
                    value={newType}
                    onChange={(e) => setNewType(e.target.value as any)}
                    className="w-full bg-surface-container-low p-2 rounded-lg text-body-sm text-on-surface border border-surface-container outline-none"
                  >
                    <option value="ELECTRIC_AC">Electric AC (Zero-Emission)</option>
                    <option value="CNG_STANDARD">CNG Standard Floor</option>
                  </select>
                </div>
                <div>
                  <label className="text-[11px] font-bold uppercase text-outline block mb-1">Corridor Assignment</label>
                  <select
                    value={newRoute}
                    onChange={(e) => setNewRoute(e.target.value)}
                    className="w-full bg-surface-container-low p-2 rounded-lg text-body-sm text-on-surface border border-surface-container outline-none"
                  >
                    <option value="Route 12">Route 12 (CBS ↔ Panchavati)</option>
                    <option value="Route 14">Route 14 (CBS ↔ Ambad MIDC)</option>
                    <option value="Route 166 Exp">Route 166 (Trimbak Jyotirlinga)</option>
                    <option value="Reserve Surge Pool">Reserve Surge Pool</option>
                  </select>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-space-sm">
                <div>
                  <label className="text-[11px] font-bold uppercase text-outline block mb-1">Seated Capacity</label>
                  <input
                    type="number"
                    value={newSeated}
                    onChange={(e) => setNewSeated(parseInt(e.target.value, 10))}
                    className="w-full bg-surface-container-low p-2 rounded-lg text-body-sm text-on-surface border border-surface-container outline-none"
                  />
                </div>
                <div>
                  <label className="text-[11px] font-bold uppercase text-outline block mb-1">Standing Capacity</label>
                  <input
                    type="number"
                    value={newStanding}
                    onChange={(e) => setNewStanding(parseInt(e.target.value, 10))}
                    className="w-full bg-surface-container-low p-2 rounded-lg text-body-sm text-on-surface border border-surface-container outline-none"
                  />
                </div>
              </div>

              <div>
                <label className="text-[11px] font-bold uppercase text-outline block mb-1">GPS Telemetry IMEI</label>
                <input
                  type="text"
                  required
                  value={newGpsImei}
                  onChange={(e) => setNewGpsImei(e.target.value)}
                  className="w-full bg-surface-container-low p-2 rounded-lg text-body-sm text-on-surface border border-surface-container outline-none font-mono text-[12px]"
                />
              </div>

              <div className="flex items-center gap-space-sm pt-space-xs">
                <button
                  type="button"
                  onClick={() => setShowAddModal(false)}
                  className="flex-1 py-2 rounded-xl bg-surface-container-high text-on-surface text-[12px] font-semibold"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="flex-1 py-2 rounded-xl bg-secondary hover:bg-blue-700 text-white font-bold text-[12px] shadow"
                >
                  Add to Municipal Fleet
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
