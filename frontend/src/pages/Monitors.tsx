import { useEffect, useState } from "react";
import type { FormEvent } from "react";
import { Link } from "react-router-dom";
import { api } from "../api";
import type { Monitor, MonitorInput } from "../api";

const msg = (e: unknown) => (e instanceof Error ? e.message : String(e));
const empty: MonitorInput = { name: "", url: "", interval_seconds: 300 };

export default function Monitors() {
  const [items, setItems] = useState<Monitor[]>([]);
  const [form, setForm] = useState<MonitorInput>(empty);
  const [editId, setEditId] = useState<number | null>(null);
  const [edit, setEdit] = useState<MonitorInput>(empty);
  const [error, setError] = useState("");

  const load = () => api.listMonitors().then(setItems).catch((e) => setError(msg(e)));
  useEffect(() => { load(); }, []);

  async function run(fn: () => Promise<unknown>) {
    setError("");
    try { await fn(); await load(); } catch (err) { setError(msg(err)); }
  }

  function create(e: FormEvent) {
    e.preventDefault();
    run(async () => { await api.createMonitor(form); setForm(empty); });
  }

  function startEdit(m: Monitor) {
    setEditId(m.id);
    setEdit({ name: m.name, url: m.url, interval_seconds: m.interval_seconds });
  }

  function saveEdit(e: FormEvent) {
    e.preventDefault();
    if (editId === null) return;
    run(async () => { await api.updateMonitor(editId, edit); setEditId(null); });
  }

  const status = (m: Monitor) =>
    !m.is_active ? "⏸ Pausado" : m.is_up === null ? "⏳ Sin datos" : m.is_up ? "🟢 Up" : "🔴 Down";

  return (
    <>
      <form onSubmit={create} className="card row">
        <input placeholder="Nombre" value={form.name} maxLength={100}
          onChange={(e) => setForm({ ...form, name: e.target.value })} required />
        <input placeholder="https://ejemplo.com" value={form.url}
          onChange={(e) => setForm({ ...form, url: e.target.value })} required />
        <input type="number" min={60} max={86400} value={form.interval_seconds} title="Intervalo (s)"
          onChange={(e) => setForm({ ...form, interval_seconds: Number(e.target.value) })} />
        <button>Agregar</button>
      </form>
      {error && <p className="error">{error}</p>}

      <div className="card">
        {items.length === 0 ? <p>Aún no tienes monitores.</p> : (
          <table>
            <thead><tr><th>Nombre</th><th>URL</th><th>Cada</th><th>Estado</th><th></th></tr></thead>
            <tbody>
              {items.map((m) =>
                editId === m.id ? (
                  <tr key={m.id}>
                    <td colSpan={5}>
                      <form onSubmit={saveEdit} className="row">
                        <input value={edit.name} maxLength={100}
                          onChange={(e) => setEdit({ ...edit, name: e.target.value })} required />
                        <input value={edit.url}
                          onChange={(e) => setEdit({ ...edit, url: e.target.value })} required />
                        <input type="number" min={60} max={86400} value={edit.interval_seconds}
                          onChange={(e) => setEdit({ ...edit, interval_seconds: Number(e.target.value) })} />
                        <button>Guardar</button>
                        <button type="button" onClick={() => setEditId(null)}>Cancelar</button>
                      </form>
                    </td>
                  </tr>
                ) : (
                  <tr key={m.id}>
                    <td><Link to={`/monitors/${m.id}`}>{m.name}</Link></td>
                    <td>{m.url}</td>
                    <td>{m.interval_seconds}s</td>
                    <td>{status(m)}</td>
                    <td className="row">
                      <button onClick={() => startEdit(m)}>Editar</button>
                      <button onClick={() => run(() => api.updateMonitor(m.id, { is_active: !m.is_active }))}>
                        {m.is_active ? "Pausar" : "Activar"}
                      </button>
                      <button className="danger" onClick={() => confirm("¿Borrar?") && run(() => api.deleteMonitor(m.id))}>
                        Borrar
                      </button>
                    </td>
                  </tr>
                )
              )}
            </tbody>
          </table>
        )}
      </div>
    </>
  );
}