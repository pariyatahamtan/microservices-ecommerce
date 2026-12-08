
import http from 'k6/http';
import { check, sleep } from 'k6';

export const options = {
    stages: [
        { duration: '30s', target: 10 },
        { duration: '1m', target: 10 },
        { duration: '30s', target: 0 },
    ],
    thresholds: {
        http_req_failed: ['rate<0.01'],
        http_req_duration: ['p(95)<1000'],
    },
};

export default function () {
    const response = http.get(
        'http://host.docker.internal:8082/users/health',
        {
            headers: {
                Host: 'ecommerce.local',
            },
        }
    );

    check(response, {
        'status is 200': (r) => r.status === 200,
        'service is healthy': (r) =>
            r.body.includes('"status":"healthy"'),
    });

    sleep(1);
}
