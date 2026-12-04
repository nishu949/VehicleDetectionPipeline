
import { useEffect, useState } from "react";

import "./App.css";

function App() {
  const [analytics, setAnalytics] = useState({
    total: 0,
    colors: [],
    recent: [],
    sessionId: null,
    sessionTotal: 0,
    sessionColors: [],
    sessionRecent: [],
    sessions: []
  });

  const [selectedSessionId, setSelectedSessionId] = useState("");
  const [error, setError] = useState("");
  const [lastUpdated, setLastUpdated] = useState("");
  const [searchTerm, setSearchTerm] = useState("");



  // Fetch analytics every 5 seconds
  useEffect(() => {
    const fetchAnalytics = async () => {
      try {
        let apiUrl = "http://localhost:5000/api/analytics";

        if (selectedSessionId) {
          apiUrl += `?session_id=${encodeURIComponent(selectedSessionId)}`;
        }

        const response = await fetch(apiUrl);

        if (!response.ok) {
          throw new Error("API request failed");
        }

        const data = await response.json();

        setAnalytics({
          total: data.total ?? 0,
          colors: Array.isArray(data.colors) ? data.colors : [],
          recent: Array.isArray(data.recent) ? data.recent : [],
          sessionId: data.sessionId ?? null,
          sessionTotal: data.sessionTotal ?? 0,
          sessionColors: Array.isArray(data.sessionColors)
            ? data.sessionColors
            : [],
          sessionRecent: Array.isArray(data.sessionRecent)
            ? data.sessionRecent
            : [],
          sessions: Array.isArray(data.sessions)
            ? data.sessions
            : []
        });

        if (!selectedSessionId && data.sessionId) {
          setSelectedSessionId(data.sessionId);
        }

        setError("");
        setLastUpdated(new Date().toLocaleTimeString());

      } catch (err) {
        console.error("Analytics API error:", err);
        setError("Unable to connect to analytics API. Check whether the backend is running.");
      }
    };

    fetchAnalytics();

    const interval = setInterval(fetchAnalytics, 5000);

    return () => clearInterval(interval);
  }, [selectedSessionId]);



  const sessions = analytics.sessions;
  const sessionColors = analytics.sessionColors;
  const sessionRecent = analytics.sessionRecent;
  const historicalRecent = analytics.recent;

  const maxCount = Math.max(
    1,
    ...sessionColors.map((item) => Number(item.count) || 0)
  );

  const totalSessionColors = sessionColors.reduce(
    (sum, item) => sum + (Number(item.count) || 0),
    0
  );

  // Search filtering
  const filterEvents = (events) => {
    const search = searchTerm.toLowerCase().trim();

    if (!search) return events;

    return events.filter((event) =>
      [
        event.id,
        event.vehicle_id,
        event.vehicle_type,
        event.color,
        event.direction,
        event.session_id
      ]
        .join(" ")
        .toLowerCase()
        .includes(search)
    );
  };

  const filteredSessionEvents = filterEvents(sessionRecent);
  const filteredHistoricalEvents = filterEvents(historicalRecent);

  const formatDate = (value) => {
    if (!value) return "--";

    const date = new Date(value);

    return Number.isNaN(date.getTime())
      ? "--"
      : date.toLocaleString();
  };

  const shortSessionId = (id) => {
    return id ? `${id.slice(0, 8)}...` : "Unknown";
  };

  return (
    <div className="dashboard">

      {/* Top navigation */}
      <header className="topbar">
        <div className="brand">
          <div className="brand-icon">VA</div>

          <div>
            <h1>Vehicle Analytics</h1>
            <p>Intelligent traffic monitoring platform</p>
          </div>
        </div>

        <div className={`connection-status ${error ? "offline" : "online"}`}>
          <span className="status-dot"></span>
          {error ? "API Disconnected" : "API Connected"}
        </div>
      </header>

      {error && (
        <div className="error-message">
          <strong>Connection issue</strong>
          <span>{error}</span>
        </div>
      )}

      <main>

        {/* Page introduction */}
        <section className="page-intro">
          <div>
            <span className="eyebrow">TRAFFIC INTELLIGENCE</span>
            <h2>Monitoring Overview</h2>
            <p>Monitor vehicle activity and analyse traffic events in real time.</p>
          </div>

          <div className="updated-info">
            <span className="updated-indicator"></span>
            Updated: {lastUpdated || "--"}
          </div>
        </section>

        {/* Summary cards */}
        <section className="metrics">

          <div className="metric">
            <div className="metric-top">
              <span className="metric-icon green">↗</span>
              <span className="metric-caption">ALL TIME</span>
            </div>
            <p>Total Historical Events</p>
            <strong>{Number(analytics.total).toLocaleString()}</strong>
            <small>All recorded pipeline events</small>
          </div>

          <div className="metric">
            <div className="metric-top">
              <span className="metric-icon blue">◉</span>
              <span className="metric-caption">CURRENT VIEW</span>
            </div>
            <p>Session Events</p>
            <strong>{Number(analytics.sessionTotal).toLocaleString()}</strong>
            <small>Events in selected session</small>
          </div>

          <div className="metric">
            <div className="metric-top">
              <span className="metric-icon amber">▤</span>
              <span className="metric-caption">HISTORY</span>
            </div>
            <p>Available Sessions</p>
            <strong>{sessions.length}</strong>
            <small>Recorded pipeline runs</small>
          </div>

          <div className="metric">
            <div className="metric-top">
              <span className="metric-icon purple">◈</span>
              <span className="metric-caption">SELECTED SESSION</span>
            </div>
            <p>Colour Categories</p>
            <strong>{sessionColors.length}</strong>
            <small>Detected colour groups</small>
          </div>

        </section>

        {/* Main dashboard grid */}
        <section className="main-grid">

          {/* Live feed */}
          <div className="panel video-panel">

            <div className="panel-heading">
              <div>
                <span className="eyebrow">CAMERA MONITORING</span>
                <h3>Live Traffic Feed</h3>
                <p>Live stream provided by MediaMTX</p>
              </div>

              <span className="live-label">
                <span className="status-dot"></span>
                LIVE
              </span>
            </div>

            <img
              src="http://localhost:5001/video_feed"
              alt="Live vehicle detection"
              className="live-video"
            />

            <div className="video-footer">
              <span><span className="small-dot"></span> Traffic camera</span>
              <span>RTSP → MediaMTX → HLS</span>
            </div>

          </div>

          {/* Session selector */}
          <div className="panel session-panel">

            <div className="panel-heading">
              <div>
                <span className="eyebrow">PIPELINE HISTORY</span>
                <h3>Session Analytics</h3>
                <p>Choose a pipeline run</p>
              </div>
            </div>

            <label htmlFor="sessionSelect">Select session</label>

            <select
              id="sessionSelect"
              value={selectedSessionId}
              onChange={(event) => setSelectedSessionId(event.target.value)}
            >
              {sessions.length === 0 && (
                <option value="">No sessions available</option>
              )}

              {sessions.map((session) => (
                <option
                  key={session.session_id}
                  value={session.session_id}
                >
                  {shortSessionId(session.session_id)} — {session.vehicle_count ?? 0} events
                </option>
              ))}
            </select>

            <div className="session-summary">
              <span>Selected session ID</span>
              <strong>{selectedSessionId || "No session selected"}</strong>
            </div>

            <div className="session-summary">
              <span>Events in this session</span>
              <strong>{analytics.sessionTotal}</strong>
            </div>

            <div className="session-summary">
              <span>Records displayed</span>
              <strong>{sessionRecent.length}</strong>
            </div>

          </div>

        </section>

        {/* Colour distribution */}
        <section className="panel">

          <div className="panel-heading">
            <div>
              <span className="eyebrow">VEHICLE INSIGHTS</span>
              <h3>Vehicle Colour Distribution</h3>
              <p>Colour classification results for the selected session</p>
            </div>

            <span className="record-label">
              {totalSessionColors.toLocaleString()} classified records
            </span>
          </div>

          {sessionColors.length === 0 ? (
            <p className="empty-message">
              No colour data available for this session.
            </p>
          ) : (
            <div className="colour-grid">
              {sessionColors.map((item, index) => {
                const count = Number(item.count) || 0;
                const percentage = totalSessionColors
                  ? (count / totalSessionColors) * 100
                  : 0;

                const width = (count / maxCount) * 100;

                return (
                  <div className="colour-item" key={`${item.color}-${index}`}>
                    <div className="colour-details">
                      <strong>{item.color || "Unknown"}</strong>
                      <span>
                        {count} <small>({percentage.toFixed(1)}%)</small>
                      </span>
                    </div>

                    <div className="bar-background">
                      <div
                        className="bar-fill"
                        style={{ width: `${width}%` }}
                      />
                    </div>
                  </div>
                );
              })}
            </div>
          )}

        </section>

        {/* Search */}
        <section className="search-panel">
          <div>
            <h3>Detection Records</h3>
            <p>Search by vehicle ID, vehicle type, colour, direction or record ID.</p>
          </div>

          <input
            type="search"
            placeholder="Search detection records..."
            value={searchTerm}
            onChange={(event) => setSearchTerm(event.target.value)}
          />
        </section>

        {/* Recent session events */}
        <section className="panel">

          <div className="panel-heading">
            <div>
              <span className="eyebrow">CURRENT PIPELINE RUN</span>
              <h3>Recent Session Events</h3>
              <p>Latest detection records for the selected session</p>
            </div>

            <span className="record-label">
              {filteredSessionEvents.length} records
            </span>
          </div>

          <div className="table-wrapper">
            <table>
              <thead>
                <tr>
                  <th>Record ID</th>
                  <th>Vehicle ID</th>
                  <th>Vehicle Type</th>
                  <th>Colour</th>
                  <th>Timestamp</th>
                  <th>Direction</th>
                </tr>
              </thead>

              <tbody>
                {filteredSessionEvents.length === 0 ? (
                  <tr>
                    <td colSpan="6" className="empty-message">
                      No matching events found.
                    </td>
                  </tr>
                ) : (
                  filteredSessionEvents.map((event) => (
                    <tr key={event.id}>
                      <td>#{event.id}</td>
                      <td>{event.vehicle_id}</td>
                      <td>
                        <span className="vehicle-type-tag">
                          {event.vehicle_type || "Unknown"}
                        </span>
                      </td>
                      <td>
                        <span className="colour-tag">
                          {event.color || "Unknown"}
                        </span>
                      </td>
                      <td>{formatDate(event.event_timestamp)}</td>
                      <td>{event.direction || "Unknown"}</td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>

          <div className="table-footer">
            <span>Automatic refresh every 5 seconds</span>
            <span>Last updated: {lastUpdated || "--"}</span>
          </div>

        </section>

        {/* Historical events */}
        <section className="panel">

          <div className="panel-heading">
            <div>
              <span className="eyebrow">COMPLETE HISTORY</span>
              <h3>All Historical Events</h3>
              <p>Latest records across all pipeline sessions</p>
            </div>

            <span className="record-label">
              {filteredHistoricalEvents.length} records
            </span>
          </div>

          <div className="table-wrapper">
            <table>
              <thead>
                <tr>
                  <th>Record ID</th>
                  <th>Vehicle ID</th>
                  <th>Vehicle Type</th>
                  <th>Colour</th>
                  <th>Timestamp</th>
                  <th>Direction</th>
                  <th>Session</th>
                </tr>
              </thead>

              <tbody>
                {filteredHistoricalEvents.length === 0 ? (
                  <tr>
                    <td colSpan="7" className="empty-message">
                      No matching historical records found.
                    </td>
                  </tr>
                ) : (
                  filteredHistoricalEvents.map((event) => (
                    <tr key={event.id}>
                      <td>#{event.id}</td>
                      <td>{event.vehicle_id}</td>
                      <td>
                        <span className="vehicle-type-tag">
                          {event.vehicle_type || "Unknown"}
                        </span>
                      </td>
                      <td>
                        <span className="colour-tag">
                          {event.color || "Unknown"}
                        </span>
                      </td>
                      <td>{formatDate(event.event_timestamp)}</td>
                      <td>{event.direction || "Unknown"}</td>
                      <td>
                        {event.session_id
                          ? shortSessionId(event.session_id)
                          : "Legacy"}
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>

        </section>

      </main>

      <footer>
        <strong>Vehicle Analytics</strong>
        <span>Real-Time Vehicle Analytics Pipeline</span>
      </footer>

    </div>
  );
}

export default App;
