from flask import Flask, request, jsonify
from prometheus_client import Counter, Histogram, generate_latest, REGISTRY
import time
import random
import uuid

app = Flask(__name__)

users = {}
tokens = {}

REQUESTS = Counter(
    "api_requests_total",
    "Total API requests",
    ["method", "endpoint", "status"]
)

REQUEST_LATENCY = Histogram(
    "api_request_duration_seconds",
    "API request duration in seconds",
    ["method", "endpoint"]
)


@app.route("/metrics")
def metrics():
    return generate_latest(REGISTRY), 200, {
        "Content-Type": "text/plain; version=0.0.4"
    }


@app.route("/register", methods=["POST"])
@REQUEST_LATENCY.labels(method="POST", endpoint="/register").time()
def register():
    time.sleep(random.uniform(0.05, 0.2))

    data = request.get_json(silent=True)

    if not data:
        REQUESTS.labels("POST", "/register", "400").inc()
        return jsonify({"error": "Invalid JSON"}), 400

    required_fields = ["name", "lastname", "email", "password"]

    for field in required_fields:
        if field not in data:
            REQUESTS.labels("POST", "/register", "400").inc()
            return jsonify({"error": f"Missing field: {field}"}), 400

    email = data["email"]

    if email in users:
        REQUESTS.labels("POST", "/register", "409").inc()
        return jsonify({"error": "User already exists"}), 409

    users[email] = {
        "name": data["name"],
        "lastname": data["lastname"],
        "email": email,
        "password": data["password"]
    }

    REQUESTS.labels("POST", "/register", "201").inc()
    return jsonify({"message": "User registered", "email": email}), 201


@app.route("/login", methods=["POST"])
@REQUEST_LATENCY.labels(method="POST", endpoint="/login").time()
def login():
    time.sleep(random.uniform(0.05, 0.2))

    data = request.get_json(silent=True)

    if not data:
        REQUESTS.labels("POST", "/login", "400").inc()
        return jsonify({"error": "Invalid JSON"}), 400

    email = data.get("email")
    password = data.get("password")

    user = users.get(email)

    if not user or user["password"] != password:
        REQUESTS.labels("POST", "/login", "401").inc()
        return jsonify({"error": "Invalid credentials"}), 401

    token = str(uuid.uuid4())
    tokens[token] = email

    REQUESTS.labels("POST", "/login", "200").inc()
    return jsonify({"token": token}), 200


@app.route("/user", methods=["GET"])
@REQUEST_LATENCY.labels(method="GET", endpoint="/user").time()
def get_user():
    time.sleep(random.uniform(0.05, 0.2))

    auth_header = request.headers.get("Authorization", "")

    if not auth_header.startswith("Bearer "):
        REQUESTS.labels("GET", "/user", "401").inc()
        return jsonify({"error": "Missing token"}), 401

    token = auth_header.replace("Bearer ", "")
    email = tokens.get(token)

    if not email:
        REQUESTS.labels("GET", "/user", "403").inc()
        return jsonify({"error": "Invalid token"}), 403

    user = users[email]

    REQUESTS.labels("GET", "/user", "200").inc()
    return jsonify({
        "name": user["name"],
        "lastname": user["lastname"],
        "email": user["email"]
    }), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)