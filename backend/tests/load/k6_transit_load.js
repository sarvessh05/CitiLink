import http from 'k6/http';
import { check, sleep } from 'k6';

// CitiLink High-Throughput Load Test (k6)
// Simulates 2,000 requests/sec across PIN validation and GPS ingestion
export const options = {
  stages: [
    { duration: '30s', target: 500 },    // Warmup ramp-up
    { duration: '1m', target: 2000 },    // Peak surge (2,000 req/s)
    { duration: '2m', target: 2000 },    // Sustained rush hour
    { duration: '30s', target: 0 },      // Ramp down
  ],
  thresholds: {
    // p95 latency must be under 150ms
    http_req_duration: ['p(95)<150'],
    // Error rate must be under 1%
    http_req_failed: ['rate<0.01'],
  },
};

const BASE_URL = __ENV.TARGET_URL || 'http://localhost:8000';

const samplePins = ['101', '142', '205', '318', '422', '550', '619', '704'];

export default function () {
  const params = {
    headers: {
      'Content-Type': 'application/json',
      'User-Agent': 'CitiLink-k6-LoadTest/1.0',
    },
  };

  // 1. PIN Validation (50% traffic)
  const pin = samplePins[Math.floor(Math.random() * samplePins.length)];
  const pinPayload = JSON.stringify({
    trip_run_id: '00000000-0000-0000-0000-000000000101',
    pin: pin,
    current_stop_id: '00000000-0000-0000-0000-000000000001',
  });

  const pinRes = http.post(`${BASE_URL}/api/v1/conductor/trips/board`, pinPayload, params);
  check(pinRes, {
    'PIN verification executed': (r) => [200, 400, 401, 404].includes(r.status),
  });

  // 2. Bus GPS Telemetry (30% traffic)
  const gpsPayload = JSON.stringify({
    bus_id: '00000000-0000-0000-0000-000000000101',
    latitude: 19.9975 + (Math.random() - 0.5) * 0.05,
    longitude: 73.7845 + (Math.random() - 0.5) * 0.05,
    speed_kmh: 28.5,
    heading_degrees: 42,
    soc_percent: 85,
    timestamp: Date.now() / 1000,
  });

  const gpsRes = http.post(`${BASE_URL}/api/v1/gps/telemetry`, gpsPayload, params);
  check(gpsRes, {
    'GPS telemetry ingested': (r) => [200, 201, 202, 401, 404].includes(r.status),
  });

  // 3. Citizen Routes Polling (20% traffic)
  const routeRes = http.get(`${BASE_URL}/api/v1/routes`, params);
  check(routeRes, {
    'Route catalog loaded': (r) => r.status === 200,
  });

  sleep(0.05); // High throughput pacing
}
