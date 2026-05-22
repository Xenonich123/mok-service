import http from 'k6/http';
import { check, sleep, group } from 'k6';
import { Trend, Rate } from 'k6/metrics';

export const registerDuration = new Trend('register_duration');
export const loginDuration = new Trend('login_duration');
export const getUserDuration = new Trend('get_user_duration');

export const registerErrors = new Rate('register_errors');
export const loginErrors = new Rate('login_errors');
export const getUserErrors = new Rate('get_user_errors');

const BASE_URL = 'http://localhost:5000';

export const options = {
    scenarios: {
        load_test: {
            executor: 'ramping-vus',
            stages: [
                { duration: '1m', target: 5 },
                { duration: '1m', target: 10 },
                { duration: '1m', target: 20 },
                { duration: '1m', target: 30 },
                { duration: '1m', target: 40 },
                { duration: '1m', target: 50 },
                { duration: '1m', target: 0 },
            ],
        },
    },

    thresholds: {
        http_req_failed: ['rate<0.05'],
        http_req_duration: ['p(95)<1000'],
    },
};

export default function () {
    const uniqueId = `${__VU}-${__ITER}-${Date.now()}`;

    const user = {
        email: `user_${uniqueId}@test.com`,
        password: '123456',
        name: 'Test',
        lastname: 'User',
    };

    let token = null;

    group('register', function () {
        const payload = JSON.stringify({
            email: user.email,
            password: user.password,
            name: user.name,
            lastname: user.lastname,
        });

        const params = {
            headers: {
                'Content-Type': 'application/json',
            },
        };

        const res = http.post(`${BASE_URL}/register`, payload, params);

        registerDuration.add(res.timings.duration);

        const ok = check(res, {
            'register status is 200 or 201': (r) => r.status === 200 || r.status === 201,
        });

        registerErrors.add(!ok);

        if (!ok) {
            console.log('REGISTER STATUS:', res.status);
            console.log('REGISTER BODY:', res.body);
        }
    });

    group('login', function () {
        const payload = JSON.stringify({
            email: user.email,
            password: user.password,
        });

        const params = {
            headers: {
                'Content-Type': 'application/json',
            },
        };

        const res = http.post(`${BASE_URL}/login`, payload, params);

        loginDuration.add(res.timings.duration);

        const ok = check(res, {
            'login status is 200': (r) => r.status === 200,
        });

        loginErrors.add(!ok);

        if (!ok) {
            console.log('LOGIN STATUS:', res.status);
            console.log('LOGIN BODY:', res.body);
        }

        try {
            const body = res.json();

            token =
                body.token ||
                body.access_token ||
                body.accessToken ||
                null;
        } catch (e) {
            console.log('LOGIN JSON PARSE ERROR:', e.message);
        }
    });

    group('get user', function () {
        const params = {
            headers: {
                'Content-Type': 'application/json',
            },
        };

        if (token) {
            params.headers.Authorization = `Bearer ${token}`;
        }

        const res = http.get(`${BASE_URL}/user`, params);

        getUserDuration.add(res.timings.duration);

        const ok = check(res, {
            'get user status is 200': (r) => r.status === 200,
        });

        getUserErrors.add(!ok);

        if (!ok) {
            console.log('GET USER STATUS:', res.status);
            console.log('GET USER BODY:', res.body);
        }
    });

    sleep(1);
}