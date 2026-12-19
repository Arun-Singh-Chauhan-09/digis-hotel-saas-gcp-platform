// Steady background traffic for drill 03 (one hotel, 10 req/s).
import http from 'k6/http';

export const options = {
  scenarios: { steady: { executor: 'constant-arrival-rate', rate: 10, timeUnit: '1s',
                         duration: __ENV.DURATION || '5m', preAllocatedVUs: 20 } },
};

export default function () {
  http.get(`${__ENV.BASE_URL}/v1/hotels/hotel-berlin/bookings?limit=10`, { headers: { 'X-API-Key': __ENV.KEY_BERLIN } });
}
