import React from 'react';

export const PassengerFlowHeatmapView: React.FC = () => {
  const corridors = [
    { name: 'Route 12: CBS ↔ Panchavati', morningPax: 4200, eveningPax: 4800, epkm: 52.4, density: 'Crush (92%)' },
    { name: 'Route 14: CBS ↔ Ambad MIDC', morningPax: 3600, eveningPax: 3900, epkm: 48.1, density: 'High (84%)' },
    { name: 'Route 166: CBS ↔ Trimbakeshwar Exp', morningPax: 5400, eveningPax: 5900, epkm: 42.6, density: 'Severe Crush (142%)' },
    { name: 'Route 201: CBS ↔ Nashik Road Stn', morningPax: 4800, eveningPax: 5100, epkm: 54.0, density: 'High (88%)' },
  ];

  return (
    <div className="flex-1 flex flex-col min-h-screen bg-surface">
      <div className="p-space-lg space-y-space-md">
        <div className="bg-surface-container-lowest p-space-md rounded-2xl border border-surface-container flex flex-wrap items-center justify-between gap-space-md">
          <div>
            <h1 className="font-title-lg text-title-lg font-bold text-on-surface">Passenger Flow Heatmap & Density</h1>
            <p className="font-body-sm text-body-sm text-outline">
              Corridor boarding density, origin-destination matrices, and pilgrim peak movement patterns
            </p>
          </div>
          <span className="px-3 py-1 rounded bg-secondary-fixed text-on-secondary-fixed font-bold text-[12px]">
            Live Sensor Fusion
          </span>
        </div>

        {/* Heatmap Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-space-md">
          {corridors.map((c) => (
            <div key={c.name} className="bg-surface-container-lowest p-space-lg rounded-2xl border border-surface-container space-y-3">
              <div className="flex items-start justify-between">
                <div>
                  <h3 className="font-bold text-on-surface text-[14px]">{c.name}</h3>
                  <span className="text-[11px] text-outline">Average Yield: ₹{c.epkm} EPKM</span>
                </div>
                <span
                  className={`px-2 py-0.5 rounded text-[10px] font-bold uppercase ${
                    c.density.includes('Severe')
                      ? 'bg-red-100 text-red-800'
                      : 'bg-amber-100 text-amber-800'
                  }`}
                >
                  {c.density}
                </span>
              </div>

              {/* Density Bar */}
              <div className="space-y-1">
                <div className="flex justify-between text-[11px] text-outline">
                  <span>Morning Flow: {c.morningPax.toLocaleString()} pax</span>
                  <span>Evening Flow: {c.eveningPax.toLocaleString()} pax</span>
                </div>
                <div className="h-3 w-full bg-surface-container rounded-full overflow-hidden flex">
                  <div
                    style={{ width: `${(c.morningPax / (c.morningPax + c.eveningPax)) * 100}%` }}
                    className="bg-secondary h-full"
                  ></div>
                  <div
                    style={{ width: `${(c.eveningPax / (c.morningPax + c.eveningPax)) * 100}%` }}
                    className="bg-indigo-600 h-full"
                  ></div>
                </div>
              </div>

              <div className="flex items-center justify-between text-[11px] text-outline pt-1">
                <span>Peak Bottleneck: Dwarka Circle</span>
                <span className="text-emerald-600 font-semibold">ETM Tap-in/Tap-out Synced</span>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
