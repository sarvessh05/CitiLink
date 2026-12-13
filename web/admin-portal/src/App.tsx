import React, { useState, useEffect } from 'react';
import { BrowserRouter, Routes, Route, Navigate, useLocation } from 'react-router-dom';
import { Sidebar } from './components/layout/Sidebar';
import { Header } from './components/layout/Header';
import { adminApi } from './services/api';
import { LiveFleetRadarView } from './views/LiveFleetRadarView';
import { RouteDispatchOptimizerView } from './views/RouteDispatchOptimizerView';
import { FleetAssetInventoryView } from './views/FleetAssetInventoryView';
import { StudentPassQueueView } from './views/StudentPassQueueView';
import { EmergencySosConsoleView } from './views/EmergencySosConsoleView';
import { RevenueReconciliationView } from './views/RevenueReconciliationView';
import { PassengerFlowHeatmapView } from './views/PassengerFlowHeatmapView';
import { GeofenceStageFaresView } from './views/GeofenceStageFaresView';
import { DepotSettingsView } from './views/DepotSettingsView';
import { LoginView } from './views/LoginView';

const Layout: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const location = useLocation();
  const [pendingPassCount, setPendingPassCount] = useState<number>(0);
  const [sosActive, setSosActive] = useState<boolean>(false);
  const [activeSosBus, setActiveSosBus] = useState<string | null>(null);

  useEffect(() => {
    const fetchOccRealData = async () => {
      try {
        const overview = await adminApi.getOverview();
        if (overview) {
          setPendingPassCount(overview.pending_passes_count ?? 0);
        }
        const alerts = await adminApi.getActiveSosAlerts();
        if (alerts && alerts.length > 0) {
          setSosActive(true);
          setActiveSosBus(alerts[0].busFleetNumber || 'BUS');
        } else {
          setSosActive(false);
          setActiveSosBus(null);
        }
      } catch {
        setPendingPassCount(0);
        setSosActive(false);
        setActiveSosBus(null);
      }
    };

    fetchOccRealData();
    const interval = setInterval(fetchOccRealData, 4000);
    return () => clearInterval(interval);
  }, []);

  // Map route to title
  const getRouteInfo = (pathname: string) => {
    switch (pathname) {
      case '/radar':
        return { title: 'Live Fleet Radar & SOS Dispatch Console', subtitle: 'Godavari Basin & Nashik Arterials Telemetry' };
      case '/dispatch':
        return { title: 'Route Dispatch & Surge Optimizer', subtitle: 'Dynamic Headway Management & Shravan Rush Mitigation' };
      case '/inventory':
        return { title: 'Fleet & Bus Asset Inventory', subtitle: 'Electric & CNG Fleet Registry • OBD-II Hardware Mesh' };
      case '/passes':
        return { title: 'Student Pass Verification Queue', subtitle: 'Dual-Document OCR Inspection & Concession Issuance' };
      case '/sos':
        return { title: 'Emergency SOS Console', subtitle: 'High-Priority Distress Monitoring & Transit Police Protocol 112' };
      case '/revenue':
        return { title: 'Revenue & ETM Reconciliation Dashboard', subtitle: 'Tri-Party Fiscal Settlement • Citizen App, Handheld ETM, Vault' };
      case '/heatmaps':
        return { title: 'Passenger Flow Heatmaps', subtitle: 'Hourly Density & Corridor Yield Analysis' };
      case '/geofences':
        return { title: 'Geofences & Stage Fares', subtitle: 'PostGIS Radial Boundaries & Municipal Tariff Slabs' };
      case '/settings':
        return { title: 'Depot Settings & Telemetry APIs', subtitle: 'FastAPI Backend Configuration & Soundbox Registry' };
      default:
        return { title: 'CitiLink Control OCC', subtitle: 'Municipal Transit Operations' };
    }
  };

  const { title, subtitle } = getRouteInfo(location.pathname);

  return (
    <div className="flex min-h-screen bg-surface">
      <Sidebar pendingPassCount={pendingPassCount} hasActiveSos={sosActive} />
      <div className="flex-1 flex flex-col pl-72">
        <Header
          title={title}
          subtitle={subtitle}
          hasActiveSos={sosActive}
          activeSosBus={activeSosBus}
          onTriggerSosModal={() => {
            // If already on /radar or /sos, view handles it, otherwise navigate to /radar
            if (window.location.pathname !== '/radar' && window.location.pathname !== '/sos') {
              window.location.href = '/radar';
            }
          }}
        />
        <main className="flex-1 flex flex-col">
          {children}
        </main>
      </div>
    </div>
  );
};

export const App: React.FC = () => {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<LoginView />} />
        <Route
          path="/radar"
          element={
            <Layout>
              <LiveFleetRadarView />
            </Layout>
          }
        />
        <Route
          path="/dispatch"
          element={
            <Layout>
              <RouteDispatchOptimizerView />
            </Layout>
          }
        />
        <Route
          path="/inventory"
          element={
            <Layout>
              <FleetAssetInventoryView />
            </Layout>
          }
        />
        <Route
          path="/passes"
          element={
            <Layout>
              <StudentPassQueueView />
            </Layout>
          }
        />
        <Route
          path="/sos"
          element={
            <Layout>
              <EmergencySosConsoleView />
            </Layout>
          }
        />
        <Route
          path="/revenue"
          element={
            <Layout>
              <RevenueReconciliationView />
            </Layout>
          }
        />
        <Route
          path="/heatmaps"
          element={
            <Layout>
              <PassengerFlowHeatmapView />
            </Layout>
          }
        />
        <Route
          path="/geofences"
          element={
            <Layout>
              <GeofenceStageFaresView />
            </Layout>
          }
        />
        <Route
          path="/settings"
          element={
            <Layout>
              <DepotSettingsView />
            </Layout>
          }
        />
        <Route path="*" element={<Navigate to="/radar" replace />} />
      </Routes>
    </BrowserRouter>
  );
};
