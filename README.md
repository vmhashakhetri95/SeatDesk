## 1. Run

## 2. Configuration

Create a `.env` file in the project root by copying `.env.example`.

### Environment Variables

| Variable | Description | Default |
|---|---|---|
| JWT_SECRET | Secret key used for JWT authentication. Use a secure secret of at least 32 characters. | Development placeholder |
| JWT_EXPIRE_MINUTES | JWT token expiration time in minutes. | 60 |
| LLM_MODE | Selects the language model mode. | mock |
| GEMINI_API_KEY | API key for hosted Gemini integration, if supported. | Empty |

### Database

The application uses SQLite for local development. The sample database is created and populated using `python load_seed.py`.

### AI Configuration

`LLM_MODE=mock` uses the supplied offline mock implementation. It does not require a paid API key.

Do not commit `.env` or any real API keys to GitHub. Change the development JWT secret before any deployment.

## 3. API Endpoint Table

| Method | Endpoint | Description | Success | Common Failure |
|---|---|---|---|---|
| GET | /health | Health check | 200 | — |
| POST | /auth/register | Register a user | 201 | 400, 409 |
| POST | /auth/login | Log in | 200 | 401 |
| GET | /auth/me | Get current user | 200 | 401 |
| GET | /trips | Search trips | 200 | — |
| GET | /trips/{trip_id} | Get trip details | 200 | 404 |
| POST | /bookings | Create a booking | 201 | 401, 404, 409 |
| GET | /bookings | Get user bookings | 200 | 401 |
| POST | /bookings/{booking_id}/pay | Pay for a booking | 200 | 401, 404, 409 |
| PATCH | /bookings/{booking_id}/status | Update booking status | 200 | 401, 403, 404 |
| POST | /bookings/{booking_id}/cancel | Cancel a booking | 200 | 401, 404, 409 |
| GET | /operator/summary | Operator summary | 200 | 401, 403 |
| POST | /operator/release-stale-holds | Release stale holds | 200 | 401, 403 |
| GET | /routes/{route_id}/timetable | Combined operator timetable | 200 | 404 |
| POST | /ai/search | Natural-language trip search | 200 | 502 |
| GET | /advisories/search | Search travel advisories | 200 | 422 |

## 4. Algorithms

The project implements the following algorithms in `algo.py`.

| Algorithm | Purpose | Time Complexity | Space Complexity |
|---|---|---|---|
| `merge_sorted` | Merge two already sorted lists using two pointers. | O(n + m) | O(n + m) |
| `second_highest_fare` | Find the second-highest distinct fare in one pass. | O(n) | O(1) |
| `duplicate_bookings` | Identify duplicate passenger-trip pairs using a dictionary. | O(n + d log d) | O(n) |
| `pairs_for_budget_nested` | Find fare pairs matching a budget using nested loops. | O(n² + k) | O(k) |
| `pairs_for_budget_hashed` | Find fare pairs using dictionary-based lookup. | O(n + k log k) | O(n + k) |
| `cosine_similarity` | Calculate similarity between two vectors. | O(n) | O(1) |

Where:
- `n` = number of input elements.
- `m` = number of elements in the second sorted list.
- `d` = number of distinct passenger-trip pairs.
- `k` = number of matching fare pairs.

### Additional Search Algorithms

- **Trip search:** Filters available trips using route, fare, bus type and departure criteria.
- **Advisory search:** Uses mock embeddings and cosine similarity to rank travel advisories. Results are sorted by descending similarity score.

### SQL Reports

| Report | Result |
|---|---|
| R1 | PASS – 10 routes; all booking, seat and amount totals match the reference, in the correct order. |
| R2 | PASS – AC Seater: INR 67,750; AC Sleeper: INR 70,000. |
| R3 | PASS – 4 trips correctly show zero bookings. |
| R4 | PASS – All 12 held booking IDs match the reference. |
| R5 | PASS – 90 charges totaling INR 195,670; 12 refunds totaling INR 12,965. |

### Requirements
- Python 3.11 or higher
- pip

### Installation

Clone the repository and open its project folder in the terminal.

Create a virtual environment:

```powershell
python -m venv venv