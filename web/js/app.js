
const loginForm = document.getElementById("login-form");
const searchForm = document.getElementById("search-form");

const message = document.getElementById("message");
const tripList = document.getElementById("trip-list");

// Display messages
function showMessage(text) {
    message.textContent = text;
}

// Load and display trips
function loadTrips(showResultsMessage = true) {
    const origin = document.getElementById("origin").value.trim();
    const destination = document.getElementById("destination").value.trim();
    const maxFare = document.getElementById("max-fare").value.trim();

    // Validate maximum fare
    if (maxFare !== "" && (
        !/^[1-9]\d*$/.test(maxFare)
    )) {
        showMessage("Maximum fare must be a positive whole number");
        return;
    }

    const params = {
        origin: origin,
        destination: destination,
        max_fare: maxFare
    };

    getTrips(params)
        .then(data => {
            tripList.replaceChildren();

            if (showResultsMessage) {
                showMessage(`${data.total} trips found`);
}

            if (data.items.length === 0) {
                const empty = document.createElement("p");
                empty.className = "empty";
                empty.textContent = "No trips found";
                tripList.appendChild(empty);
                return;
            }

            data.items.forEach(trip => {
                const card = document.createElement("article");
                card.className = "trip-card";

                const title = document.createElement("h3");
                title.textContent =
                    `${trip.origin} to ${trip.destination}`;

                const operator = document.createElement("p");
                operator.textContent =
                    `Operator: ${trip.operator} | ${trip.bus_type}`;

                const departure = document.createElement("p");
                departure.textContent =
                    `Departure: ${trip.departure_at}`;

                const fare = document.createElement("p");
                fare.textContent = `Fare: INR ${trip.fare_inr}`;

                const seats = document.createElement("p");
                seats.textContent = `Seats left: ${trip.seats_left}`;

                const button = document.createElement("button");
                button.className = "book-btn";
                button.textContent = "Book Seat";
                button.dataset.tripId = trip.id;

                card.appendChild(title);
                card.appendChild(operator);
                card.appendChild(departure);
                card.appendChild(fare);
                card.appendChild(seats);
                card.appendChild(button);

                tripList.appendChild(card);
            });
        })
        .catch(error => {
            showMessage("Could not reach SeatDesk");
            console.error(error);
        });
}

// Login form
loginForm.addEventListener("submit", event => {
    event.preventDefault();

    const email = document.getElementById("email").value.trim();
    const password = document.getElementById("password").value;

    loginUser(email, password)
        .then(data => {
            localStorage.setItem("seatdesk_token", data.access_token);
            showMessage(`Logged in as ${email}`);
        })
        .catch(error => {
            showMessage(error.message);
        });
});

// Search form
searchForm.addEventListener("submit", event => {
    event.preventDefault();
    loadTrips();
});

// Book button event delegation
tripList.addEventListener("click", event => {
    const button = event.target.closest(".book-btn");

    if (!button || !tripList.contains(button)) {
        return;
    }

    const token = localStorage.getItem("seatdesk_token");

    if (!token) {
        showMessage("Please log in first");
        return;
    }

    const tripId = button.dataset.tripId;

    bookTrip(tripId, token)
        .then(data => {
            showMessage(
                `Seat held: booking #${data.id}, INR ${data.amount_inr}`
            );

            // Refresh trips without overwriting the booking message
            loadTrips(false);
        })
        .catch(error => {
            showMessage(error.message);
        });
});

// Load trips when page opens
loadTrips();
