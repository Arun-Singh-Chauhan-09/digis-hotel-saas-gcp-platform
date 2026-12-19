// Drill 02: one noisy hotel next to two quiet ones. The test passes only if the quiet
// hotels never see a 429 and stay under the 300 ms latency SLO.
import http from 'k6/http';
import { check } from 'k6';

const BASE = __ENV.BASE_URL;
const keys = { 'hotel-alpine': __ENV.KEY_ALPINE, 'hotel-berlin': __ENV.KEY_BERLIN, 'hotel-lisbon': __ENV.KEY_LISBON };

function scenario(hotel, rate) {
  return { executor: 'constant-arrival-rate', rate, timeUnit: '1s', duration: '2m',
           preAllocatedVUs: Math.max(10, rate), exec: 'hit', env: { HOTEL: hotel }, tags: { hotel } };
}

export const options = {
  scenarios: {
    noisy: scenario('hotel-alpine', 200),
    berlin: scenario('hotel-berlin', 5),
    lisbon: scenario('hotel-lisbon', 5),
  },
  thresholds: {
    'http_req_duration{hotel:hotel-berlin}': ['p(95)<300'],
    'http_req_duration{hotel:hotel-lisbon}': ['p(95)<300'],
    'checks{hotel:hotel-berlin}': ['rate==1'],
    'checks{hotel:hotel-lisbon}': ['rate==1'],
  },
};

export function hit() {
  const hotel = __ENV.HOTEL;
  const res = http.get(`${BASE}/v1/hotels/${hotel}/bookings?limit=10`, { headers: { 'X-API-Key': keys[hotel] } });
  if (hotel !== 'hotel-alpine') {
    check(res, { 'quiet hotel not throttled': (r) => r.status === 200 });
  }
}
