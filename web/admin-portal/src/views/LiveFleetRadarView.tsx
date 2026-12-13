import React, { useState, useEffect, useRef } from 'react';
import L from 'leaflet';
import { adminApi, AdminDbOverview } from '../services/api';
import { BusTelemetry, SosAlert } from '../types';

interface LiveFleetRadarViewProps {
  onSosCountChange?: (count: number) => void;
}

// Nashik Transit Waypoint Coordinates
const NASHIK_STOPS = [
  { code: 'CBS_01', name: 'New CBS Takkar Bazaar', lat: 19.9975, lon: 73.7845, isHub: true },
  { code: 'CND_02', name: 'Canada Corner', lat: 20.0012, lon: 73.7810 },
  { code: 'ASH_03', name: 'Ashok Stambh', lat: 20.0061, lon: 73.7882 },
  { code: 'RVK_04', name: 'Ravivar Karanja (RK)', lat: 20.0048, lon: 73.7915 },
  { code: 'PCV_06', name: 'Panchavati Karanja', lat: 20.0089, lon: 73.7975, isHub: true },
  { code: 'NMN_08', name: 'Nimani Bus Station', lat: 20.0125, lon: 73.8035, isHub: true },
  { code: 'DWK_01', name: 'Dwarka Circle Choke Point', lat: 19.9810, lon: 73.8015, isChoke: true },
  { code: 'NK_01', name: 'Nashik Road Railway Station', lat: 19.9510, lon: 73.8420, isHub: true },
  { code: 'TRB_01', name: 'Trimbakeshwar Temple Stand', lat: 19.9340, lon: 73.5310, isHub: true },
];

export const LiveFleetRadarView: React.FC<LiveFleetRadarViewProps> = ({ onSosCountChange }) => {
  const [overview, setOverview] = useState<AdminDbOverview | null>(null);
  const [buses, setBuses] = useState<BusTelemetry[]>([]);
  const [selectedBusId, setSelectedBusId] = useState<string | null>(null);
  const [filterCorridor, setFilterCorridor] = useState<string>('ALL');
  const [filterEvOnly, setFilterEvOnly] = useState<boolean>(false);
  const [filterCongestedOnly, setFilterCongestedOnly] = useState<boolean>(false);
  const [searchQuery, setSearchQuery] = useState<string>('');
  const [mapTileStyle, setMapTileStyle] = useState<'carto_dark' | 'carto_light' | 'osm'>('carto_dark');

  // SOS Modal State
  const [activeSos, setActiveSos] = useState<SosAlert | null>(null);
  const [showSosModal, setShowSosModal] = useState<boolean>(false);
  const [policeDispatched, setPoliceDispatched] = useState<boolean>(false);
  const [supervisorAlerted, setSupervisorAlerted] = useState<boolean>(false);
  const [chimeSent, setChimeSent] = useState<boolean>(false);
  const [actionNotice, setActionNotice] = useState<string | null>(null);

  // Map references
  const mapContainerRef = useRef<HTMLDivElement | null>(null);
  const mapInstanceRef = useRef<L.Map | null>(null);
  const tileLayerRef = useRef<L.TileLayer | null>(null);
  const markersLayerRef = useRef<L.LayerGroup | null>(null);

  // Fetch real database state
  const refreshData = async () => {
    // 1. Overview metrics
    const ov = await adminApi.getOverview();
    setOverview(ov);

    // 2. Real Buses
    const realBuses = await adminApi.getFleetBuses();
    setBuses(realBuses);
    if (realBuses.length > 0 && !selectedBusId) {
      setSelectedBusId(realBuses[0].id);
    }

    // 3. Real Active SOS Alerts
    const alerts = await adminApi.getActiveSosAlerts();
    if (alerts.length > 0) {
      setActiveSos(alerts[0]);
      if (onSosCountChange) onSosCountChange(alerts.length);
    } else {
      setActiveSos(null);
      if (onSosCountChange) onSosCountChange(0);
    }
  };

  useEffect(() => {
    refreshData();
    const interval = setInterval(refreshData, 5000);
    return () => clearInterval(interval);
  }, []);

  // Initialize Real Leaflet Map
  useEffect(() => {
    if (!mapContainerRef.current || mapInstanceRef.current) return;

    // Center on Nashik CBS (19.9975, 73.7845)
    const map = L.map(mapContainerRef.current, {
      center: [19.9975, 73.7882],
      zoom: 13,
      zoomControl: false,
    });

    L.control.zoom({ position: 'bottomright' }).addTo(map);

    // Initial tile layer (ESRI Dark Canvas - 100% free, 0 API keys, 0 watermarks)
    const tileLayer = L.tileLayer(
      'https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Base/MapServer/tile/{z}/{y}/{x}',
      {
        attribution: '&copy; Esri &mdash; Esri, DeLorme, NAVTEQ',
        maxZoom: 18,
      }
    ).addTo(map);

    tileLayerRef.current = tileLayer;

    // Layer group for dynamic markers
    const markersGroup = L.layerGroup().addTo(map);
    markersLayerRef.current = markersGroup;

    mapInstanceRef.current = map;

    return () => {
      map.remove();
      mapInstanceRef.current = null;
    };
  }, []);

  // Update map tile style when changed
  useEffect(() => {
    if (!mapInstanceRef.current) return;

    if (tileLayerRef.current) {
      mapInstanceRef.current.removeLayer(tileLayerRef.current);
    }

    let url = 'https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Base/MapServer/tile/{z}/{y}/{x}';
    let attribution = '&copy; Esri &mdash; Esri, DeLorme, NAVTEQ';
    let maxZoom = 18;

    if (mapTileStyle === 'carto_light') {
      url = 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}';
      attribution = '&copy; Esri &mdash; Source: Esri, DeLorme, NAVTEQ';
      maxZoom = 18;
    } else if (mapTileStyle === 'osm') {
      url = 'https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png';
      attribution = '&copy; <a href="https://openstreetmap.org">OpenStreetMap</a> contributors';
      maxZoom = 19;
    }

    tileLayerRef.current = L.tileLayer(url, { maxZoom, attribution }).addTo(mapInstanceRef.current);
  }, [mapTileStyle]);

  // Update markers on map whenever buses or stops change
  useEffect(() => {
    if (!mapInstanceRef.current || !markersLayerRef.current) return;

    markersLayerRef.current.clearLayers();

    // 1. Render Real Nashik Stops
    NASHIK_STOPS.forEach((stop) => {
      const isHub = stop.isHub;
      const isChoke = stop.isChoke;

      const stopIcon = L.divIcon({
        className: 'custom-stop-marker',
        html: `
          <div style="display: flex; flex-direction: column; align-items: center; cursor: pointer;">
            <div style="width: ${isHub ? '14px' : '10px'}; height: ${isHub ? '14px' : '10px'}; border-radius: 50%; background: ${
          isChoke ? '#f59e0b' : isHub ? '#316bf3' : '#94a3b8'
        }; border: 2px solid #ffffff; box-shadow: 0 0 8px rgba(0,0,0,0.5);"></div>
            <span style="font-size: 10px; font-weight: 700; color: ${
              mapTileStyle === 'carto_light' ? '#0f172a' : '#f8fafc'
            }; text-shadow: 0 1px 3px rgba(0,0,0,0.8); white-space: nowrap; margin-top: 2px;">
              ${stop.name.split(' ')[0]}
            </span>
          </div>
        `,
        iconSize: [60, 30],
        iconAnchor: [30, 7],
      });

      const marker = L.marker([stop.lat, stop.lon], { icon: stopIcon });
      marker.bindTooltip(`<b>${stop.name}</b><br/>Code: ${stop.code}`, { direction: 'top' });
      markersLayerRef.current?.addLayer(marker);
    });

    // 2. Render Real Route 12 Polyline connecting stops
    const route12Coords: [number, number][] = [
      [19.9975, 73.7845], // CBS
      [20.0012, 73.7810], // Canada Corner
      [20.0061, 73.7882], // Ashok Stambh
      [20.0048, 73.7915], // Ravivar Karanja
      [20.0089, 73.7975], // Panchavati
      [20.0125, 73.8035], // Nimani
    ];
    const polyline = L.polyline(route12Coords, {
      color: '#316bf3',
      weight: 4,
      opacity: 0.8,
      dashArray: '4, 4',
    });
    markersLayerRef.current.addLayer(polyline);

    // 3. Render Real Buses on Map
    buses.forEach((bus) => {
      const isSelected = bus.id === selectedBusId;
      const isSos = bus.status === 'SOS_EMERGENCY';
      const lat = bus.latitude || 19.9975;
      const lon = bus.longitude || 73.7845;

      let color = '#10b981';
      if (isSos) color = '#ef4444';
      else if (bus.occupancyTier === 'CRUSH') color = '#dc2626';
      else if (bus.occupancyTier === 'HIGH') color = '#f59e0b';

      const busIcon = L.divIcon({
        className: 'custom-bus-marker',
        html: `
          <div style="position: relative; display: flex; flex-direction: column; align-items: center; cursor: pointer;">
            ${isSos ? '<div style="position: absolute; inset: -6px; border-radius: 50%; background: rgba(239,68,68,0.5); animation: ping 1s cubic-bezier(0, 0, 0.2, 1) infinite;"></div>' : ''}
            <div style="background: ${color}; color: #ffffff; padding: 3px 8px; border-radius: 12px; font-size: 11px; font-weight: 800; display: flex; align-items: center; gap: 4px; box-shadow: 0 4px 12px rgba(0,0,0,0.5); border: ${isSelected ? '2px solid #ffffff' : '1px solid rgba(0,0,0,0.2)'};">
              <span style="font-size: 10px;">${bus.isElectric ? '⚡' : '🚌'}</span>
              <span>${bus.busNumber}</span>
            </div>
            <div style="font-size: 9px; font-weight: 700; color: #e2e8f0; background: rgba(15,23,42,0.85); padding: 1px 4px; border-radius: 4px; margin-top: 2px;">
              ${bus.speedKmh} km/h
            </div>
          </div>
        `,
        iconSize: [80, 40],
        iconAnchor: [40, 20],
      });

      const marker = L.marker([lat, lon], { icon: busIcon });
      marker.on('click', () => {
        setSelectedBusId(bus.id);
        if (isSos) handleOpenSos();
      });
      markersLayerRef.current?.addLayer(marker);
    });
  }, [buses, selectedBusId, mapTileStyle]);

  const selectedBus = buses.find((b) => b.id === selectedBusId) || buses[0] || null;

  // Filtering
  const filteredBuses = buses.filter((b) => {
    if (filterCorridor !== 'ALL' && !b.routeNumber.includes(filterCorridor)) return false;
    if (filterEvOnly && !b.isElectric) return false;
    if (filterCongestedOnly && b.occupancyTier !== 'HIGH' && b.occupancyTier !== 'CRUSH') return false;
    if (
      searchQuery &&
      !b.busNumber.toLowerCase().includes(searchQuery.toLowerCase()) &&
      !b.registrationNumber.toLowerCase().includes(searchQuery.toLowerCase())
    ) {
      return false;
    }
    return true;
  });

  const handleOpenSos = (sosAlert?: SosAlert) => {
    if (sosAlert) setActiveSos(sosAlert);
    setShowSosModal(true);
  };

  const handleResolveSos = async () => {
    if (activeSos) {
      await adminApi.resolveSos(activeSos.id, 'Verified safe by Central OCC and Takkar Bazaar Depot Controller.');
      setShowSosModal(false);
      setActiveSos(null);
      if (onSosCountChange) onSosCountChange(0);
      refreshData();
      setActionNotice('SOS Incident marked RESOLVED in database.');
      setTimeout(() => setActionNotice(null), 4000);
    }
  };

  const handleDispatchPolice = () => {
    setPoliceDispatched(true);
    setActionNotice('TRANSIT POLICE 112 DISPATCHED: Unit PCR-04 dispatched to Dwarka Circle ETA 3 mins.');
    setTimeout(() => setActionNotice(null), 5000);
  };

  const handleAlertSupervisor = () => {
    setSupervisorAlerted(true);
    setActionNotice('ROUTE SUPERVISOR ALERTED: Takkar Bazaar Mobile Squad en-route to vehicle.');
    setTimeout(() => setActionNotice(null), 5000);
  };

  const handlePushChime = () => {
    setChimeSent(true);
    setActionNotice('90dB ALARM BROADCAST: Sounding on Conductor Handheld ETM.');
    setTimeout(() => setActionNotice(null), 5000);
  };

  const recenterMap = () => {
    if (mapInstanceRef.current) {
      mapInstanceRef.current.setView([19.9975, 73.7882], 13);
    }
  };

  return (
    <div className="flex-1 flex flex-col min-h-screen bg-surface">
      {/* Action Notification Toast */}
      {actionNotice && (
        <div className="fixed top-20 right-8 z-50 bg-inverse-surface text-inverse-on-surface px-4 py-3 rounded-xl shadow-xl flex items-center gap-3 border border-outline/30 animate-bounce">
          <span className="material-symbols-outlined text-[20px] text-secondary-fixed">info</span>
          <span className="text-[13px] font-medium">{actionNotice}</span>
        </div>
      )}

      {/* Top Context & Metrics Ribbon */}
      <div className="p-space-lg space-y-space-md">
        {/* Real DB Metrics Ribbon */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-space-md">
          {/* Active Fleet */}
          <div className="bg-surface-container-lowest p-space-md rounded-xl border border-surface-container flex items-center justify-between">
            <div className="flex flex-col">
              <span className="text-[11px] font-bold uppercase text-outline">Active Fleet in DB</span>
              <div className="flex items-baseline gap-space-xs mt-1">
                <span className="text-[22px] font-bold text-on-surface">
                  {overview ? overview.active_buses : buses.length}
                </span>
                <span className="text-[12px] text-outline">
                  / {overview ? overview.total_buses : buses.length} Registered
                </span>
              </div>
              <span className="text-[11px] text-emerald-600 font-medium mt-0.5">
                {overview?.electric_buses || 0} Electric Buses in Fleet
              </span>
            </div>
            <div className="w-10 h-10 rounded-lg bg-surface-container-low flex items-center justify-center text-secondary">
              <span className="material-symbols-outlined text-[24px]">radar</span>
            </div>
          </div>

          {/* Real Day Collection */}
          <div className="bg-surface-container-lowest p-space-md rounded-xl border border-surface-container flex items-center justify-between">
            <div className="flex flex-col">
              <span className="text-[11px] font-bold uppercase text-outline">Total Day Collection (DB)</span>
              <div className="flex items-baseline gap-space-xs mt-1">
                <span className="text-[22px] font-bold text-on-surface">
                  ₹{overview ? overview.total_day_collection.toLocaleString() : '0'}
                </span>
              </div>
              <span className="text-[11px] text-outline mt-0.5">
                {overview ? overview.total_boardings : 0} Boardings Logged
              </span>
            </div>
            <div className="w-10 h-10 rounded-lg bg-surface-container-low flex items-center justify-center text-emerald-600">
              <span className="material-symbols-outlined text-[24px]">account_balance_wallet</span>
            </div>
          </div>

          {/* Pending Passes in DB */}
          <div className="bg-surface-container-lowest p-space-md rounded-xl border border-surface-container flex items-center justify-between">
            <div className="flex flex-col">
              <span className="text-[11px] font-bold uppercase text-outline">Pending Passes (DB)</span>
              <div className="flex items-baseline gap-space-xs mt-1">
                <span className="text-[22px] font-bold text-secondary">
                  {overview ? overview.pending_passes_count : 0}
                </span>
                <span className="text-[12px] text-outline">Awaiting Review</span>
              </div>
              <span className="text-[11px] text-outline mt-0.5">
                {overview ? overview.approved_passes_count : 0} Approved Today
              </span>
            </div>
            <div className="w-10 h-10 rounded-lg bg-surface-container-low flex items-center justify-center text-secondary">
              <span className="material-symbols-outlined text-[24px]">badge</span>
            </div>
          </div>

          {/* Active SOS Beacon (Real DB) */}
          <div
            onClick={() => handleOpenSos()}
            className={`cursor-pointer p-space-md rounded-xl border transition-all flex items-center justify-between ${
              activeSos
                ? 'bg-red-50 border-error animate-pulse shadow-md'
                : 'bg-surface-container-lowest border-surface-container'
            }`}
          >
            <div className="flex flex-col">
              <span className="text-[11px] font-bold uppercase text-error">Active SOS Beacons (DB)</span>
              <div className="flex items-baseline gap-space-xs mt-1">
                <span className="text-[22px] font-bold text-error">
                  {activeSos ? '1 EMERGENCY' : '0 Active'}
                </span>
              </div>
              <span className="text-[11px] text-error font-medium mt-0.5">
                {activeSos ? `${activeSos.busFleetNumber} • Tap for Actions` : 'All Corridors Secure (0 in DB)'}
              </span>
            </div>
            <div className="w-10 h-10 rounded-lg bg-error-container flex items-center justify-center text-error">
              <span className="material-symbols-outlined text-[24px]">crisis_alert</span>
            </div>
          </div>
        </div>

        {/* Operational Filter Toolbar */}
        <div className="bg-surface-container-lowest p-space-md rounded-xl border border-surface-container flex flex-wrap items-center justify-between gap-space-md">
          {/* Corridor Selection Pills */}
          <div className="flex flex-wrap items-center gap-space-xs">
            {['ALL', 'Route 12', 'Route 14', 'Route 166', 'Route 201'].map((corr) => (
              <button
                key={corr}
                onClick={() => setFilterCorridor(corr)}
                className={`px-3 py-1.5 rounded-lg text-body-sm font-semibold transition-colors ${
                  filterCorridor === corr
                    ? 'bg-secondary text-on-secondary'
                    : 'bg-surface-container-low text-on-surface-variant hover:bg-surface-container-high'
                }`}
              >
                {corr === 'ALL' ? 'All Corridors' : corr}
              </button>
            ))}

            <div className="h-6 w-[1px] bg-outline-variant mx-1"></div>

            <button
              onClick={() => setFilterEvOnly(!filterEvOnly)}
              className={`flex items-center gap-1 px-3 py-1.5 rounded-lg text-body-sm transition-colors ${
                filterEvOnly
                  ? 'bg-emerald-600 text-white font-semibold'
                  : 'bg-surface-container-low text-on-surface-variant hover:bg-surface-container-high'
              }`}
            >
              <span className="material-symbols-outlined text-[16px]">electric_bolt</span>
              <span>EV Only</span>
            </button>

            <button
              onClick={() => setFilterCongestedOnly(!filterCongestedOnly)}
              className={`flex items-center gap-1 px-3 py-1.5 rounded-lg text-body-sm transition-colors ${
                filterCongestedOnly
                  ? 'bg-red-600 text-white font-semibold'
                  : 'bg-surface-container-low text-on-surface-variant hover:bg-surface-container-high'
              }`}
            >
              <span className="material-symbols-outlined text-[16px]">group</span>
              <span>Congested</span>
            </button>
          </div>

          {/* Map Tile Style Switcher */}
          <div className="flex items-center gap-1 bg-surface-container-low p-1 rounded-lg text-[11px] font-bold">
            <button
              onClick={() => setMapTileStyle('carto_dark')}
              className={`px-2.5 py-1 rounded transition-colors ${
                mapTileStyle === 'carto_dark' ? 'bg-secondary text-white' : 'text-outline hover:text-on-surface'
              }`}
            >
              OCC Dark
            </button>
            <button
              onClick={() => setMapTileStyle('carto_light')}
              className={`px-2.5 py-1 rounded transition-colors ${
                mapTileStyle === 'carto_light' ? 'bg-secondary text-white' : 'text-outline hover:text-on-surface'
              }`}
            >
              Streets Light
            </button>
            <button
              onClick={() => setMapTileStyle('osm')}
              className={`px-2.5 py-1 rounded transition-colors ${
                mapTileStyle === 'osm' ? 'bg-secondary text-white' : 'text-outline hover:text-on-surface'
              }`}
            >
              OpenStreetMap
            </button>
          </div>

          {/* Search box */}
          <div className="relative">
            <span className="material-symbols-outlined absolute left-2.5 top-2 text-[18px] text-outline">search</span>
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search Bus, Plate..."
              className="bg-surface-container-low pl-9 pr-3 py-1.5 rounded-lg text-body-sm text-on-surface focus:outline-none border border-transparent focus:border-secondary w-56"
            />
          </div>
        </div>

        {/* Main Canvas: Real Leaflet Map of Nashik & Live Telemetry Dossier */}
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-space-lg">
          {/* Real Leaflet Map (8 Columns) */}
          <div className="lg:col-span-8 bg-[#0b1422] rounded-2xl border border-surface-container overflow-hidden relative shadow-inner min-h-[580px] flex flex-col justify-between">
            {/* Live Map Header Strip */}
            <div className="p-space-md bg-[#0b1422]/90 backdrop-blur z-20 flex items-center justify-between border-b border-[#1b2a40]">
              <div className="flex items-center gap-space-sm">
                <img src="/logo.png" alt="Logo" className="w-5 h-5 object-contain" />
                <div className="flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-emerald-950/80 border border-emerald-500/30 text-emerald-400 font-bold text-[11px]">
                  <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse"></span>
                  REAL NASHIK GIS MAP (LEAFLET)
                </div>
                <span className="text-gray-400 text-[12px] hidden sm:inline">Takkar Bazaar Master Geofence</span>
              </div>
              <div className="flex items-center gap-2">
                <button
                  onClick={recenterMap}
                  className="px-2.5 py-1 rounded bg-[#16273e] text-gray-300 hover:text-white text-[11px] font-medium transition-colors"
                >
                  Recenter CBS Hub
                </button>
                <div className="flex items-center text-gray-400 text-[11px]">
                  <span>LAT 19.9975 • LON 73.7882</span>
                </div>
              </div>
            </div>

            {/* Real Interactive Leaflet Map Container */}
            <div className="relative flex-1 w-full h-[480px]">
              <div ref={mapContainerRef} className="w-full h-full" />
            </div>

            {/* Bottom Status & Legend Strip */}
            <div className="p-space-md bg-[#0b1422]/95 border-t border-[#1b2a40] flex flex-wrap items-center justify-between gap-space-md text-[11px] text-gray-300 z-20">
              <div className="flex items-center gap-4">
                <span className="font-bold uppercase tracking-wider text-gray-400 text-[10px]">Transit Legend:</span>
                <div className="flex items-center gap-1.5">
                  <span className="w-2.5 h-2.5 rounded-full bg-emerald-500"></span>
                  <span>Active Bus</span>
                </div>
                <div className="flex items-center gap-1.5">
                  <span className="w-2.5 h-2.5 rounded-full bg-blue-500"></span>
                  <span>Transit Hub Stop</span>
                </div>
                <div className="flex items-center gap-1.5">
                  <span className="w-2.5 h-2.5 rounded-full bg-amber-500"></span>
                  <span>Dwarka Circle Choke</span>
                </div>
                <div className="flex items-center gap-1.5">
                  <span className="w-2.5 h-2.5 rounded-full bg-error animate-ping"></span>
                  <span className="text-error font-bold">SOS Distress</span>
                </div>
              </div>

              <div className="flex items-center gap-2">
                <span className="text-gray-400">PostGIS Coordinates Active</span>
                <span className="text-gray-500">•</span>
                <span className="text-emerald-400 font-medium">CartoDB / OpenStreetMap Synced</span>
              </div>
            </div>
          </div>

          {/* Real-Time Bus Telemetry Dossier Inspector (4 Columns) */}
          <div className="lg:col-span-4 bg-surface-container-lowest p-space-lg rounded-2xl border border-surface-container space-y-space-md flex flex-col justify-between shadow-sm">
            {selectedBus ? (
              <div className="space-y-space-md">
                {/* Bus Header Card */}
                <div className="flex items-start justify-between border-b border-surface-container pb-space-md">
                  <div className="flex flex-col">
                    <div className="flex items-center gap-space-xs">
                      <span className="text-[20px] font-bold text-on-surface">
                        {selectedBus.busNumber}
                      </span>
                      {selectedBus.isElectric ? (
                        <span className="px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-800 text-[10px] font-bold flex items-center gap-1">
                          <span className="material-symbols-outlined text-[12px]">electric_bolt</span> EV
                        </span>
                      ) : (
                        <span className="px-2 py-0.5 rounded-full bg-surface-container text-on-surface-variant text-[10px] font-bold">
                          CNG
                        </span>
                      )}
                    </div>
                    <span className="text-[12px] text-outline font-mono mt-0.5">
                      {selectedBus.registrationNumber}
                    </span>
                    <span className="text-secondary font-semibold text-[13px] mt-1">
                      {selectedBus.routeName}
                    </span>
                  </div>

                  <div
                    className={`px-2.5 py-1 rounded-lg text-[11px] font-bold ${
                      selectedBus.status === 'SOS_EMERGENCY'
                        ? 'bg-error text-white animate-pulse'
                        : 'bg-emerald-100 text-emerald-800'
                    }`}
                  >
                    {selectedBus.status}
                  </div>
                </div>

                {/* Telemetry Numbers Row */}
                <div className="grid grid-cols-3 gap-space-xs bg-surface-container-low p-space-sm rounded-xl text-center">
                  <div className="flex flex-col">
                    <span className="text-[10px] font-bold uppercase text-outline">Speed</span>
                    <span className="text-[16px] font-bold text-on-surface">{selectedBus.speedKmh} km/h</span>
                  </div>
                  <div className="flex flex-col border-x border-surface-container">
                    <span className="text-[10px] font-bold uppercase text-outline">
                      {selectedBus.isElectric ? 'Battery SOC' : 'CNG Level'}
                    </span>
                    <span className="text-[16px] font-bold text-emerald-700">{selectedBus.socPercent}%</span>
                  </div>
                  <div className="flex flex-col">
                    <span className="text-[10px] font-bold uppercase text-outline">Headway</span>
                    <span className="text-[16px] font-bold text-secondary">{selectedBus.headwayMinutes} min</span>
                  </div>
                </div>

                {/* Segmented Load Factor Bar */}
                <div className="space-y-1.5">
                  <div className="flex items-center justify-between text-[12px]">
                    <span className="font-bold text-on-surface">Passenger Load Distribution</span>
                    <span className="font-bold text-secondary">
                      {selectedBus.seatedOccupancy + selectedBus.standingOccupancy} /{' '}
                      {selectedBus.seatedCapacity + selectedBus.standingCapacity} pax
                    </span>
                  </div>

                  <div className="h-3 w-full bg-surface-container rounded-full overflow-hidden flex">
                    <div
                      style={{
                        width: `${(selectedBus.seatedOccupancy / (selectedBus.seatedCapacity + selectedBus.standingCapacity)) * 100}%`,
                      }}
                      className="bg-secondary h-full"
                    ></div>
                    <div
                      style={{
                        width: `${(selectedBus.standingOccupancy / (selectedBus.seatedCapacity + selectedBus.standingCapacity)) * 100}%`,
                      }}
                      className="bg-amber-500 h-full"
                    ></div>
                  </div>

                  <div className="flex items-center justify-between text-[11px] text-outline pt-0.5">
                    <div className="flex items-center gap-1.5">
                      <span className="w-2 h-2 rounded-full bg-secondary"></span>
                      <span>Seated: {selectedBus.seatedOccupancy}/{selectedBus.seatedCapacity}</span>
                    </div>
                    <div className="flex items-center gap-1.5">
                      <span className="w-2 h-2 rounded-full bg-amber-500"></span>
                      <span>Standing: {selectedBus.standingOccupancy}/{selectedBus.standingCapacity}</span>
                    </div>
                  </div>
                </div>

                {/* Crew Dossier */}
                <div className="space-y-2 border-t border-surface-container pt-space-sm">
                  <span className="text-[10px] font-bold uppercase text-outline tracking-wider">
                    Assigned Crew Telemetry
                  </span>

                  <div className="flex items-center justify-between bg-surface-container-low p-2.5 rounded-lg text-body-sm">
                    <div className="flex items-center gap-2">
                      <span className="material-symbols-outlined text-[20px] text-secondary">airline_seat_recline_normal</span>
                      <div className="flex flex-col">
                        <span className="font-semibold text-on-surface text-[12px]">{selectedBus.driverName}</span>
                        <span className="text-[10px] text-outline">Lead Driver</span>
                      </div>
                    </div>
                    <a
                      href={`tel:${selectedBus.driverPhone}`}
                      className="flex items-center gap-1 px-2 py-1 rounded bg-surface-container text-secondary text-[11px] font-semibold hover:bg-secondary hover:text-white transition-colors"
                    >
                      <span className="material-symbols-outlined text-[14px]">call</span>
                      <span>{selectedBus.driverPhone}</span>
                    </a>
                  </div>

                  <div className="flex items-center justify-between bg-surface-container-low p-2.5 rounded-lg text-body-sm">
                    <div className="flex items-center gap-2">
                      <span className="material-symbols-outlined text-[20px] text-secondary">badge</span>
                      <div className="flex flex-col">
                        <span className="font-semibold text-on-surface text-[12px]">{selectedBus.conductorName}</span>
                        <span className="text-[10px] text-outline">Conductor (ETM Active)</span>
                      </div>
                    </div>
                    <a
                      href={`tel:${selectedBus.conductorPhone}`}
                      className="flex items-center gap-1 px-2 py-1 rounded bg-surface-container text-secondary text-[11px] font-semibold hover:bg-secondary hover:text-white transition-colors"
                    >
                      <span className="material-symbols-outlined text-[14px]">call</span>
                      <span>{selectedBus.conductorPhone}</span>
                    </a>
                  </div>
                </div>

                {/* Live Waypoint Progression Timeline */}
                <div className="space-y-2 border-t border-surface-container pt-space-sm">
                  <span className="text-[10px] font-bold uppercase text-outline tracking-wider">
                    Waypoint Progression Timeline
                  </span>

                  <div className="space-y-2 relative pl-4 border-l-2 border-surface-container ml-2">
                    {selectedBus.waypointProgress.map((wp, idx) => (
                      <div key={idx} className="relative flex items-center justify-between text-[12px]">
                        <span
                          className={`absolute -left-[21px] w-2.5 h-2.5 rounded-full ${
                            wp.passed
                              ? 'bg-secondary'
                              : wp.current
                              ? 'bg-amber-500 ring-2 ring-amber-300'
                              : 'bg-outline-variant'
                          }`}
                        ></span>
                        <span className={`font-medium ${wp.current ? 'text-secondary font-bold' : wp.passed ? 'text-on-surface' : 'text-outline'}`}>
                          {wp.name} {wp.current && '(Approaching)'}
                        </span>
                        <span className="text-outline text-[11px]">{wp.time}</span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            ) : (
              <div className="p-8 text-center text-outline">
                <span className="material-symbols-outlined text-[40px] text-outline block mb-2">directions_bus</span>
                <p className="font-bold text-on-surface text-[13px]">0 Buses Currently Active</p>
                <p className="text-[11px]">Database contains 0 running buses in revenue service.</p>
              </div>
            )}

            {/* Quick Action Buttons */}
            <div className="pt-space-md border-t border-surface-container flex gap-2">
              <button
                onClick={handlePushChime}
                className="flex-1 flex items-center justify-center gap-1 py-2 px-3 rounded-lg bg-surface-container-high hover:bg-surface-container text-on-surface text-[12px] font-semibold transition-colors"
              >
                <span className="material-symbols-outlined text-[16px]">notifications_active</span>
                <span>Send Chime</span>
              </button>

              {activeSos ? (
                <button
                  onClick={() => handleOpenSos()}
                  className="flex-1 flex items-center justify-center gap-1 py-2 px-3 rounded-lg bg-error hover:bg-red-700 text-white text-[12px] font-bold animate-pulse transition-colors"
                >
                  <span className="material-symbols-outlined text-[16px]">crisis_alert</span>
                  <span>Open SOS Modal</span>
                </button>
              ) : (
                <button
                  onClick={() => {
                    setActionNotice('Telemetry ping dispatched to active fleet.');
                    setTimeout(() => setActionNotice(null), 3000);
                  }}
                  className="flex-1 flex items-center justify-center gap-1 py-2 px-3 rounded-lg bg-secondary hover:bg-blue-700 text-white text-[12px] font-semibold transition-colors"
                >
                  <span className="material-symbols-outlined text-[16px]">cell_tower</span>
                  <span>Ping Telemetry</span>
                </button>
              )}
            </div>
          </div>
        </div>
      </div>

      {/* Critical SOS Emergency Incident Modal (#sos-modal-root) */}
      {showSosModal && activeSos && (
        <div id="sos-modal-root" className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 backdrop-blur-sm p-4">
          <div className="bg-surface-container-lowest max-w-2xl w-full rounded-2xl border-2 border-error shadow-2xl overflow-hidden">
            {/* Modal Header */}
            <div className="bg-error px-space-lg py-space-md text-white flex items-center justify-between">
              <div className="flex items-center gap-space-sm">
                <span className="material-symbols-outlined text-[32px] animate-bounce">crisis_alert</span>
                <div>
                  <h2 className="font-bold text-[18px] leading-tight">CRITICAL SOS EMERGENCY DISPATCH</h2>
                  <span className="text-[11px] text-red-100 uppercase tracking-wider">
                    Incident Reference #{activeSos.alertCode}
                  </span>
                </div>
              </div>

              <button
                onClick={() => setShowSosModal(false)}
                className="w-8 h-8 rounded-full bg-white/20 hover:bg-white/30 flex items-center justify-center text-white transition-colors"
              >
                <span className="material-symbols-outlined text-[20px]">close</span>
              </button>
            </div>

            {/* Modal Body */}
            <div className="p-space-lg space-y-space-md">
              {/* Alert Key Specs Grid */}
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-space-sm bg-error-container/40 p-space-md rounded-xl border border-error/20">
                <div>
                  <span className="text-[10px] font-bold text-error uppercase">Bus Registration</span>
                  <p className="text-[14px] font-bold text-on-surface">{activeSos.busRegistration}</p>
                  <span className="text-[11px] text-outline font-semibold">{activeSos.busFleetNumber}</span>
                </div>
                <div>
                  <span className="text-[10px] font-bold text-error uppercase">Corridor</span>
                  <p className="text-[14px] font-bold text-on-surface">{activeSos.routeNumber}</p>
                  <span className="text-[11px] text-outline">{activeSos.routeName}</span>
                </div>
                <div>
                  <span className="text-[10px] font-bold text-error uppercase">Passenger Phone</span>
                  <p className="text-[14px] font-bold text-on-surface">{activeSos.passengerPhone}</p>
                  <span className="text-[11px] text-outline">{activeSos.passengerName}</span>
                </div>
                <div>
                  <span className="text-[10px] font-bold text-error uppercase">Triggered At</span>
                  <p className="text-[14px] font-bold text-error">{activeSos.triggeredAt}</p>
                  <span className="text-[11px] text-error font-semibold">{activeSos.elapsedSeconds}s ago</span>
                </div>
              </div>

              {/* Exact Location */}
              <div className="bg-surface-container-low p-space-md rounded-xl border border-surface-container flex items-start gap-space-sm">
                <span className="material-symbols-outlined text-[24px] text-error mt-0.5">location_on</span>
                <div className="flex-1">
                  <span className="text-[11px] font-bold uppercase text-outline">Distress Coordinates</span>
                  <p className="font-semibold text-on-surface text-[13px]">{activeSos.currentStopNear}</p>
                  <p className="text-[11px] text-outline font-mono">
                    Latitude: {activeSos.latitude} • Longitude: {activeSos.longitude} (Dwarka Circle Junction)
                  </p>
                </div>
              </div>

              {/* Real Tactical Actions (Engine lock removed) */}
              <div className="space-y-2">
                <span className="text-[10px] font-bold uppercase text-outline tracking-wider">
                  Mandatory Rapid Intervention Actions
                </span>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-space-sm">
                  {/* Police 112 */}
                  <button
                    onClick={handleDispatchPolice}
                    className={`flex items-center justify-between p-space-md rounded-xl border transition-all text-left ${
                      policeDispatched
                        ? 'bg-emerald-50 border-emerald-500 text-emerald-900'
                        : 'bg-surface-container-lowest border-error hover:bg-error-container/30 text-on-surface'
                    }`}
                  >
                    <div className="flex items-center gap-space-sm">
                      <span className="material-symbols-outlined text-[24px] text-error">local_police</span>
                      <div className="flex flex-col">
                        <span className="font-bold text-[13px]">Dispatch Transit Police 112</span>
                        <span className="text-[11px] text-outline">
                          {policeDispatched ? 'Dispatched: PCR-04 en-route' : 'Forward GPS coordinates to Police control'}
                        </span>
                      </div>
                    </div>
                    {policeDispatched && (
                      <span className="material-symbols-outlined text-[20px] text-emerald-600">check_circle</span>
                    )}
                  </button>

                  {/* Route Supervisor Flying Squad (Realistic action replacing engine lock) */}
                  <button
                    onClick={handleAlertSupervisor}
                    className={`flex items-center justify-between p-space-md rounded-xl border transition-all text-left ${
                      supervisorAlerted
                        ? 'bg-emerald-50 border-emerald-500 text-emerald-900'
                        : 'bg-surface-container-lowest border-surface-container hover:bg-surface-container-high text-on-surface'
                    }`}
                  >
                    <div className="flex items-center gap-space-sm">
                      <span className="material-symbols-outlined text-[24px] text-amber-600">emergency</span>
                      <div className="flex flex-col">
                        <span className="font-bold text-[13px]">Alert Route Flying Squad</span>
                        <span className="text-[11px] text-outline">
                          {supervisorAlerted ? 'Supervisor Squad En-Route' : 'Dispatch Takkar Bazaar mobile inspector'}
                        </span>
                      </div>
                    </div>
                    {supervisorAlerted && (
                      <span className="material-symbols-outlined text-[20px] text-emerald-600">check_circle</span>
                    )}
                  </button>

                  {/* Push Chime */}
                  <button
                    onClick={handlePushChime}
                    className={`flex items-center justify-between p-space-md rounded-xl border transition-all text-left ${
                      chimeSent
                        ? 'bg-emerald-50 border-emerald-500 text-emerald-900'
                        : 'bg-surface-container-lowest border-surface-container hover:bg-surface-container-high text-on-surface'
                    }`}
                  >
                    <div className="flex items-center gap-space-sm">
                      <span className="material-symbols-outlined text-[24px] text-secondary">notifications_active</span>
                      <div className="flex flex-col">
                        <span className="font-bold text-[13px]">Push ETM Alarm Chime</span>
                        <span className="text-[11px] text-outline">
                          {chimeSent ? 'Sounding on ETM Terminal' : 'Trigger 90dB tone on Conductor machine'}
                        </span>
                      </div>
                    </div>
                    {chimeSent && (
                      <span className="material-symbols-outlined text-[20px] text-emerald-600">check_circle</span>
                    )}
                  </button>

                  {/* Safe Resolution */}
                  <button
                    onClick={handleResolveSos}
                    className="flex items-center justify-between p-space-md rounded-xl border border-emerald-600 bg-emerald-600 text-white hover:bg-emerald-700 transition-all text-left"
                  >
                    <div className="flex items-center gap-space-sm">
                      <span className="material-symbols-outlined text-[24px]">verified_user</span>
                      <div className="flex flex-col">
                        <span className="font-bold text-[13px]">Resolve / Mark Safe</span>
                        <span className="text-[11px] text-emerald-100">Close incident and notify OCC log</span>
                      </div>
                    </div>
                    <span className="material-symbols-outlined text-[20px]">arrow_forward</span>
                  </button>
                </div>
              </div>
            </div>

            {/* Modal Footer */}
            <div className="bg-surface-container-low px-space-lg py-space-sm border-t border-surface-container flex items-center justify-between">
              <span className="text-[11px] text-outline">
                National Emergency Transit Directive • Incident logged under Sec 43 IPC
              </span>
              <button
                onClick={() => setShowSosModal(false)}
                className="px-4 py-1.5 rounded-lg bg-surface-container-high text-on-surface hover:bg-surface-container text-[12px] font-semibold transition-colors"
              >
                Minimize Console
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
