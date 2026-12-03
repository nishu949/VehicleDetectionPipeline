
const http = require("http");
const { Pool } = require("pg");

const pool = new Pool({
    host: "127.0.0.1",
    port: 5433,
    database: "vehicle_analytics",
    user: "vehicle_user",
    password: "root123"
});

const server = http.createServer(async (req, res) => {

    res.setHeader("Access-Control-Allow-Origin", "*");
    res.setHeader("Content-Type", "application/json");

    const url = new URL(req.url, "http://localhost:5000");

    if (url.pathname === "/api/analytics" && req.method === "GET") {

        try {

            // --------------------------------------------------
            // 1. Total events across all sessions
            // --------------------------------------------------

            const total = await pool.query(
                "SELECT COUNT(*) FROM vehicle_events"
            );

            // --------------------------------------------------
            // 2. Find the latest session
            // --------------------------------------------------

            const latestSession = await pool.query(`
                SELECT session_id
                FROM vehicle_events
                WHERE session_id IS NOT NULL
                ORDER BY event_timestamp DESC
                LIMIT 1
            `);

            const latestSessionId =
                latestSession.rows.length > 0
                    ? latestSession.rows[0].session_id
                    : null;

            // Use requested session ID, or latest session by default
            const selectedSessionId =
                url.searchParams.get("session_id") || latestSessionId;

            // --------------------------------------------------
            // 3. Count events in selected session
            // --------------------------------------------------

            let sessionTotal = { rows: [{ count: "0" }] };
            let sessionColors = { rows: [] };
            let sessionRecent = { rows: [] };

            if (selectedSessionId) {

                sessionTotal = await pool.query(
                    `SELECT COUNT(*)
                     FROM vehicle_events
                     WHERE session_id = $1`,
                    [selectedSessionId]
                );

                // Colour distribution for selected session
                sessionColors = await pool.query(
                    `SELECT color, COUNT(*) AS count
                     FROM vehicle_events
                     WHERE session_id = $1
                     GROUP BY color
                     ORDER BY count DESC`,
                    [selectedSessionId]
                );

                // Recent events for selected session
                sessionRecent = await pool.query(
                    `SELECT *
                     FROM vehicle_events
                     WHERE session_id = $1
                     ORDER BY event_timestamp DESC
                     LIMIT 10`,
                    [selectedSessionId]
                );
            }

            // --------------------------------------------------
            // 4. Historical colour distribution
            // --------------------------------------------------

            const colors = await pool.query(`
                SELECT color, COUNT(*) AS count
                FROM vehicle_events
                GROUP BY color
                ORDER BY count DESC
            `);

            // --------------------------------------------------
            // 5. Historical recent events
            // --------------------------------------------------

            const recent = await pool.query(`
                SELECT *
                FROM vehicle_events
                ORDER BY event_timestamp DESC
                LIMIT 10
            `);

            // --------------------------------------------------
            // 6. List all available sessions
            // --------------------------------------------------

            const sessions = await pool.query(`
                SELECT
                    session_id,
                    COUNT(*) AS vehicle_count,
                    MAX(event_timestamp) AS last_event
                FROM vehicle_events
                WHERE session_id IS NOT NULL
                GROUP BY session_id
                ORDER BY last_event DESC
            `);

            // --------------------------------------------------
            // 7. Send response
            // --------------------------------------------------

            res.end(JSON.stringify({

                // Existing dashboard fields - preserved
                total: total.rows[0].count,
                colors: colors.rows,
                recent: recent.rows,

                // New session-wise fields
                sessionId: selectedSessionId,
                sessionTotal: sessionTotal.rows[0].count,
                sessionColors: sessionColors.rows,
                sessionRecent: sessionRecent.rows,
                sessions: sessions.rows

            }));

        } catch (error) {

            console.error("Analytics API error:", error);

            res.statusCode = 500;

            res.end(JSON.stringify({
                error: "Database query failed"
            }));
        }

    } else {

        res.statusCode = 404;

        res.end(JSON.stringify({
            error: "Not found"
        }));
    }
});

server.listen(5000, () => {
    console.log("API running at http://localhost:5000");
});
