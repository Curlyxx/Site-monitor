import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api } from "../api";
import type { CheckResult, MonitorStats } from "../api";

export default function MonitorDetail() {
  const { id = "" } = useParams();
  const [results, setResults] = useState<CheckResult[]>([]);
  const [stats, setStats] = useState<MonitorStats | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    const load = () =>
      Promise.all([api.results(id), api.stats(id)])
        .then(([r, s]) => { setResults(r); setStats(s); })
        .catch((e) => setError(e instanceof Error ? e.message : String(e)));
    load();
    const t = setInterval(load, 15000);
    return () => clearInterval(t);
  }, [id]);

  return (
    <>
      <Link to="/">← Volver</Link>
      {error && <p className="error">{error}</p>}

      {stats && (
        <div className="card row">
          <div><small>Uptime ({stats.hours} h)</small><br />
            <strong>{stats.uptime_percent === null ? "-" : `${stats.uptime_percent}%`}</strong></div>
          <div><small>Chequeos</small><br /><strong>{stats.total_checks}</strong></div>
          <div><small>Fallidos</small><br /><strong>{stats.failed_checks}</strong></div>
          <div><small>Latencia prom.</small><br />
            <strong>{stats.avg_latency_ms === null ? "-" : `${stats.avg_latency_ms} ms`}</strong></div>
        </div>
      )}

      <div className="card">
        <table>
          <thead><tr><th>Fecha</th><th>Estado</th><th>Código</th><th>ms</th><th>Error</th></tr></thead>
          <tbody>
            {results.map((r) => (
              <tr key={r.id}>
                <td>{new Date(r.checked_at).toLocaleString()}</td>
                <td>{r.ok ? "🟢 Up" : "🔴 Down"}</td>
                <td>{r.status_code ?? "-"}</td>
                <td>{r.latency_ms ?? "-"}</td>
                <td>{r.error ?? ""}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}