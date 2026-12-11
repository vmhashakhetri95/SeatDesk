
-- ==========================================
-- R1: Route-wise booking summary
-- ==========================================

SELECT
    r.origin,
    r.destination,
    COUNT(b.id) AS bookings,
    SUM(b.seats) AS seats,
    SUM(b.amount_inr) AS amount_inr
FROM routes r
JOIN trips t ON r.id = t.route_id
JOIN bookings b ON t.id = b.trip_id
WHERE b.status != 'cancelled'
GROUP BY r.id, r.origin, r.destination

ORDER BY
    CASE r.origin
        WHEN 'Bengaluru' THEN 1
        WHEN 'Chennai' THEN 2
        WHEN 'Goa' THEN 3
        WHEN 'Hyderabad' THEN 4
        WHEN 'Mumbai' THEN 5
        WHEN 'Pune' THEN 6
    END,
    CASE r.destination
        WHEN 'Chennai' THEN 1
        WHEN 'Hyderabad' THEN 2
        WHEN 'Bengaluru' THEN 3
        WHEN 'Mumbai' THEN 4
        WHEN 'Goa' THEN 5
        WHEN 'Pune' THEN 6
    END;

-- ==========================================
-- R2: Bus types with revenue greater than 60000
-- ==========================================

SELECT
    t.bus_type,
    SUM(b.amount_inr) AS total_amount
FROM trips t
JOIN bookings b ON t.id = b.trip_id
WHERE b.status != 'cancelled'
GROUP BY t.bus_type
HAVING SUM(b.amount_inr) > 60000;


-- ==========================================
-- R3: Trips without any bookings
-- ==========================================

SELECT
    t.id,
    r.origin,
    r.destination,
    COUNT(b.id) AS bookings
FROM trips t
JOIN routes r ON t.route_id = r.id
LEFT JOIN bookings b ON t.id = b.trip_id
GROUP BY t.id, r.origin, r.destination
HAVING COUNT(b.id) = 0;


-- ==========================================
-- R4: Held bookings older than 15 minutes
-- ==========================================

SELECT
    id,
    created_at
FROM bookings
WHERE status = 'held'
AND created_at < '2026-12-01 08:45:00';


-- ==========================================
-- R5: Ledger summary
-- ==========================================

SELECT
    entry_type,
    COUNT(*) AS entries,
    SUM(amount_inr) AS total_amount
FROM ledger
GROUP BY entry_type;
