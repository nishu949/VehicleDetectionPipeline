CREATE TABLE IF NOT EXISTS vehicle_events (
    id SERIAL PRIMARY KEY,
    vehicle_id INTEGER NOT NULL,
    color VARCHAR(30),
    event_timestamp TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    direction VARCHAR(20)
);