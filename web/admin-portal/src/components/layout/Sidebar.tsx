import React from 'react';
import { NavLink } from 'react-router-dom';

interface SidebarProps {
  pendingPassCount?: number;
  hasActiveSos?: boolean;
}

export const Sidebar: React.FC<SidebarProps> = ({
  pendingPassCount = 0,
  hasActiveSos = false,
}) => {
  const getLinkClasses = ({ isActive }: { isActive: boolean }) =>
    `flex items-center gap-space-sm px-space-sm py-space-sm rounded-lg transition-colors font-body-md text-body-md ${
      isActive
        ? 'bg-secondary text-on-secondary font-title-md'
        : 'text-on-surface-variant hover:bg-surface-container-high hover:text-on-surface'
    }`;

  return (
    <aside className="fixed left-0 top-0 h-full w-72 bg-surface-container-lowest shadow-[0_1px_8px_rgba(0,0,0,0.04)] z-50 flex flex-col justify-between overflow-y-auto">
      <div className="flex flex-col">
        {/* Logo & OCC Title */}
        <div className="h-16 px-space-lg flex items-center gap-space-sm bg-surface-container-low border-b border-surface-container">
          <img src="/logo.png" alt="CitiLink Logo" className="w-9 h-9 object-contain rounded-lg shadow-sm" />
          <div className="flex flex-col">
            <span className="font-title-md text-title-md text-on-surface leading-tight font-bold">CitiLink Control</span>
            <span className="font-label-sm text-label-sm text-secondary tracking-widest uppercase font-bold text-[10px]">Operations OCC</span>
          </div>
        </div>

        {/* Navigation Sections */}
        <nav className="px-space-md py-space-md space-y-space-md">
          {/* Operations */}
          <div className="space-y-space-xs">
            <div className="px-space-sm py-space-xs font-label-sm text-label-sm text-outline uppercase tracking-wider text-[11px] font-bold">
              Operations
            </div>
            <NavLink to="/radar" className={getLinkClasses}>
              <span className="material-symbols-outlined text-[20px]">radar</span>
              <span>Live Fleet Radar</span>
            </NavLink>
            <NavLink to="/dispatch" className={getLinkClasses}>
              <span className="material-symbols-outlined text-[20px]">alt_route</span>
              <span>Route Dispatch & Injector</span>
            </NavLink>
            <NavLink to="/inventory" className={getLinkClasses}>
              <span className="material-symbols-outlined text-[20px]">garage</span>
              <span>Fleet & Bus Inventory</span>
            </NavLink>
          </div>

          {/* Verification & Safety */}
          <div className="space-y-space-xs">
            <div className="px-space-sm py-space-xs font-label-sm text-label-sm text-outline uppercase tracking-wider text-[11px] font-bold">
              Verification & Safety
            </div>
            <NavLink
              to="/passes"
              className={({ isActive }) =>
                `flex items-center justify-between px-space-sm py-space-sm rounded-lg transition-colors font-body-md text-body-md ${
                  isActive
                    ? 'bg-secondary text-on-secondary font-title-md'
                    : 'text-on-surface-variant hover:bg-surface-container-high hover:text-on-surface'
                }`
              }
            >
              <div className="flex items-center gap-space-sm">
                <span className="material-symbols-outlined text-[20px]">badge</span>
                <span>Pass Verification Queue</span>
              </div>
              <span
                className={`px-space-xs py-0.5 rounded-full font-label-sm text-label-sm text-[11px] font-bold ${
                  pendingPassCount > 0
                    ? 'bg-secondary-fixed text-on-secondary-fixed'
                    : 'bg-surface-container-high text-outline'
                }`}
              >
                {pendingPassCount}
              </span>
            </NavLink>

            <NavLink
              to="/sos"
              className={({ isActive }) =>
                `flex items-center justify-between px-space-sm py-space-sm rounded-lg transition-colors font-body-md text-body-md ${
                  isActive
                    ? 'bg-error text-white font-title-md'
                    : 'text-on-surface-variant hover:bg-surface-container-high hover:text-on-surface'
                }`
              }
            >
              <div className="flex items-center gap-space-sm">
                <span className={`material-symbols-outlined text-[20px] ${hasActiveSos ? 'text-error' : ''}`}>crisis_alert</span>
                <span>Emergency SOS Console</span>
              </div>
              {hasActiveSos && (
                <span className="flex h-2.5 w-2.5 relative">
                  <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-error opacity-75"></span>
                  <span className="relative inline-flex rounded-full h-2.5 w-2.5 bg-error"></span>
                </span>
              )}
            </NavLink>
          </div>

          {/* Financials & Analytics */}
          <div className="space-y-space-xs">
            <div className="px-space-sm py-space-xs font-label-sm text-label-sm text-outline uppercase tracking-wider text-[11px] font-bold">
              Financials & Analytics
            </div>
            <NavLink to="/revenue" className={getLinkClasses}>
              <span className="material-symbols-outlined text-[20px]">point_of_sale</span>
              <span>ETM & UPI Reconciliation</span>
            </NavLink>
            <NavLink to="/heatmaps" className={getLinkClasses}>
              <span className="material-symbols-outlined text-[20px]">grouped_bar_chart</span>
              <span>Passenger Flow Heatmap</span>
            </NavLink>
          </div>

          {/* System Configuration */}
          <div className="space-y-space-xs">
            <div className="px-space-sm py-space-xs font-label-sm text-label-sm text-outline uppercase tracking-wider text-[11px] font-bold">
              System Configuration
            </div>
            <NavLink to="/geofences" className={getLinkClasses}>
              <span className="material-symbols-outlined text-[20px]">fence</span>
              <span>Geofences & Stage Fares</span>
            </NavLink>
            <NavLink to="/settings" className={getLinkClasses}>
              <span className="material-symbols-outlined text-[20px]">tune</span>
              <span>Depot Settings & APIs</span>
            </NavLink>
          </div>
        </nav>
      </div>

      {/* Gateway telemetry pill */}
      <div className="p-space-md bg-surface-container-low m-space-md rounded-xl space-y-space-xs border border-surface-container">
        <div className="flex items-center gap-space-xs text-on-surface-variant">
          <span className="material-symbols-outlined text-[16px] text-secondary">satellite_alt</span>
          <span className="font-label-sm text-label-sm uppercase tracking-wide font-bold text-[10px]">GPS Mesh Gateway</span>
        </div>
        <p className="font-body-sm text-body-sm text-on-surface-variant text-[11px] leading-tight">
          Nashik Smart City Transit Cloud Core v4.2.1 • 99.98% uptime
        </p>
      </div>
    </aside>
  );
};
