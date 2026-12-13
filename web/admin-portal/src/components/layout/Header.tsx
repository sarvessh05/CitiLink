import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { adminApi, clearAdminToken } from '../../services/api';
import { AdminUser } from '../../types';

interface HeaderProps {
  title: string;
  subtitle?: string;
  onTriggerSosModal?: () => void;
  hasActiveSos?: boolean;
  activeSosBus?: string | null;
}

export const Header: React.FC<HeaderProps> = ({
  title,
  subtitle = 'Central OCC Terminal • Takkar Bazaar Depot',
  onTriggerSosModal,
  hasActiveSos = false,
  activeSosBus = null,
}) => {
  const navigate = useNavigate();
  const [currentUser] = useState<AdminUser | null>(adminApi.getCurrentUser());
  const [timeStr, setTimeStr] = useState<string>('');

  useEffect(() => {
    const updateTime = () => {
      const now = new Date();
      setTimeStr(
        now.toLocaleTimeString('en-IN', {
          hour: '2-digit',
          minute: '2-digit',
          second: '2-digit',
          hour12: false,
        }) + ' IST'
      );
    };
    updateTime();
    const timer = setInterval(updateTime, 1000);
    return () => clearInterval(timer);
  }, []);

  const handleLogout = () => {
    clearAdminToken();
    navigate('/login');
  };

  return (
    <header className="h-16 px-space-xl bg-surface-container-lowest border-b border-surface-container flex items-center justify-between sticky top-0 z-40">
      {/* Title & Subtitle */}
      <div className="flex flex-col">
        <h1 className="font-title-lg text-title-lg text-on-surface font-bold tracking-tight">{title}</h1>
        <span className="font-label-sm text-label-sm text-outline text-[11px]">{subtitle}</span>
      </div>

      {/* Center Operational Context */}
      <div className="hidden lg:flex items-center gap-space-md">
        {hasActiveSos && (
          <button
            onClick={onTriggerSosModal}
            className="flex items-center gap-space-xs px-3 py-1.5 rounded-lg bg-error-container text-on-error-container hover:bg-error hover:text-white transition-all animate-pulse"
          >
            <span className="material-symbols-outlined text-[18px]">crisis_alert</span>
            <span className="font-label-md text-label-md font-bold text-[12px]">
              CRITICAL SOS BEACON ({activeSosBus || 'EMERGENCY'})
            </span>
          </button>
        )}

        <div className="flex items-center gap-space-xs px-3 py-1.5 rounded-lg bg-surface-container-low text-on-surface-variant text-[12px] font-medium">
          <span className="material-symbols-outlined text-[16px] text-secondary">schedule</span>
          <span>{timeStr || '14:30:00 IST'}</span>
        </div>

        <div className="flex items-center gap-space-xs px-3 py-1.5 rounded-lg bg-surface-container-low text-on-surface-variant text-[12px] font-medium">
          <span className="material-symbols-outlined text-[16px] text-green-600">verified</span>
          <span>Telemetry Stream: 100% Synced</span>
        </div>
      </div>

      {/* Admin Profile & Actions */}
      <div className="flex items-center gap-space-md">
        <div className="flex items-center gap-space-sm pl-space-md border-l border-surface-container">
          <div className="w-8 h-8 rounded-full bg-secondary text-white flex items-center justify-center font-bold text-[12px]">
            SD
          </div>
          <div className="hidden sm:flex flex-col text-left">
            <span className="font-title-md text-title-md text-on-surface font-semibold text-[13px] leading-tight">
              {currentUser?.fullName || 'Chief Controller'}
            </span>
            <span className="font-label-sm text-label-sm text-outline text-[10px]">Depot Admin OCC</span>
          </div>

          <button
            onClick={handleLogout}
            title="Logout"
            className="p-1.5 text-outline hover:text-error hover:bg-surface-container-high rounded-lg transition-colors ml-2"
          >
            <span className="material-symbols-outlined text-[18px]">logout</span>
          </button>
        </div>
      </div>
    </header>
  );
};
