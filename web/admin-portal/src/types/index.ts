export type OccupancyTier = 'LOW' | 'MEDIUM' | 'HIGH' | 'CRUSH';

export interface BusTelemetry {
  id: string;
  busNumber: string;
  registrationNumber: string;
  routeNumber: string;
  routeName: string;
  speedKmh: number;
  socPercent: number; // State of Charge for EV / Fuel %
  isElectric: boolean;
  occupancyTier: OccupancyTier;
  seatedOccupancy: number;
  standingOccupancy: number;
  seatedCapacity: number;
  standingCapacity: number;
  headwayMinutes: number;
  gpsLatencySeconds: number;
  nextStop: string;
  etaNextStop: string;
  driverName: string;
  driverPhone: string;
  conductorName: string;
  conductorPhone: string;
  status: 'ACTIVE' | 'RESERVE' | 'MAINTENANCE' | 'SOS_EMERGENCY';
  mapX: number; // Percent or SVG coords
  mapY: number;
  latitude?: number;
  longitude?: number;
  headingDeg: number;
  waypointProgress: Array<{
    name: string;
    time: string;
    passed: boolean;
    current?: boolean;
  }>;
}

export interface RouteStopConfig {
  id: string;
  stopId: string;
  name: string;
  code: string;
  sequence: number;
  detectionRadiusMeters: number;
  stageFareInr: number;
  distanceKm: number;
}

export interface RouteConfig {
  id: string;
  routeNumber: string;
  name: string;
  corridorCode: string;
  direction: 'UP' | 'DOWN';
  activeFleetCount: number;
  avgHeadwayMinutes: number;
  peakLoadFactorPercent: number;
  onTimePercent: number;
  stops: RouteStopConfig[];
  buses: Array<{
    busId: string;
    busNumber: string;
    positionKm: number;
    headwayFromLeadMin: number;
    status: 'OPTIMAL' | 'BUNCHED' | 'DELAYED';
  }>;
}

export interface StudentPassApplication {
  id: string;
  applicantName: string;
  phone: string;
  email: string;
  collegeName: string;
  prnNumber: string;
  corridor: string;
  submittedAt: string;
  ocrMatchPercent: number;
  status: 'PENDING' | 'APPROVED' | 'REJECTED';
  priority: 'HIGH' | 'NORMAL';
  bonafideUrl: string;
  studentIdCardUrl: string;
  bonafideSealVerified: boolean;
  rejectionReason?: string;
}

export interface SosAlert {
  id: string;
  alertCode: string;
  passengerPhone: string;
  passengerName: string;
  busId: string;
  busRegistration: string;
  busFleetNumber: string;
  routeNumber: string;
  routeName: string;
  latitude: number;
  longitude: number;
  triggeredAt: string;
  elapsedSeconds: number;
  status: 'TRIGGERED' | 'ACKNOWLEDGED' | 'RESOLVED';
  speedKmh: number;
  currentStopNear: string;
  notes?: string;
}

export interface ConductorEtmAudit {
  id: string;
  conductorName: string;
  employeeId: string;
  etmDeviceNumber: string;
  busNumber: string;
  routeNumber: string;
  shift: 'Morning (06:00 - 14:00)' | 'Evening (14:00 - 22:00)';
  cashCollected: number;
  upiCollected: number;
  totalCollected: number;
  passengerCount: number;
  vaultStatus: 'RECONCILED' | 'PENDING_TURNIN' | 'DISCREPANCY';
  varianceAmount: number;
}

export interface AdminUser {
  id: string;
  username: string;
  fullName: string;
  role: 'ADMIN' | 'SUPER_ADMIN';
  depot: string;
}
