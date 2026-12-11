
const API_BASE_URL = "http://127.0.0.1:8000";

// Get available bus trips
function getTrips(params = {}) {
    const query = new URLSearchParams();

    if (params.origin) {
        query.append("origin", params.origin);
    }

    if (params.destination) {
        query.append("destination", params.destination);
    }

    if (params.max_fare) {
        query.append("max_fare", params.max_fare);
    }

    return fetch(`${API_BASE_URL}/trips?${query.toString()}`)
        .then(response => {
            if (!response.ok) {
                throw new Error("Could not load trips");
            }

            return response.json();
        });
}

// Login passenger
function loginUser(email, password) {
    return fetch(`${API_BASE_URL}/auth/login`, {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify({
            email: email,
            password: password
        })
    }).then(response => {
        return response.json().then(data => {
            if (!response.ok) {
                throw new Error(data.detail || "Login failed");
            }

            return data;
        });
    });
}

// Book a seat
function bookTrip(tripId, token) {
    return fetch(`${API_BASE_URL}/bookings`, {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
            "Authorization": `Bearer ${token}`
        },
        body: JSON.stringify({
            trip_id: Number(tripId),
            seats: 1
        })
    }).then(response => {
        return response.json().then(data => {
            if (!response.ok) {
                throw new Error(data.detail || "Booking failed");
            }

            return data;
        });
    });
}
