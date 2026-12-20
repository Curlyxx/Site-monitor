import { useState } from "react";
import type { FormEvent } from "react";
import { useNavigate } from "react-router-dom";
import { api, setToken } from "../api";

export default function Login() {
  const [mode, setMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  async function submit(e: FormEvent) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      if (mode === "register") await api.register(email, password);
      const data = await api.login(email, password);
      setToken(data.access_token);
      navigate("/");
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setLoading(false);
    }
  }

  return (
    <form onSubmit={submit} className="card narrow">
      <h2>{mode === "login" ? "Iniciar sesión" : "Crear cuenta"}</h2>
      <input type="email" placeholder="Email" value={email}
        onChange={(e) => setEmail(e.target.value)} required autoFocus />
      <input type="password" placeholder="Contraseña (mín. 8)" value={password}
        onChange={(e) => setPassword(e.target.value)} minLength={8} maxLength={128} required />
      {error && <p className="error">{error}</p>}
      <button disabled={loading}>{mode === "login" ? "Entrar" : "Registrarme"}</button>
      <a href="#" onClick={(e) => { e.preventDefault(); setMode(mode === "login" ? "register" : "login"); }}>
        {mode === "login" ? "No tengo cuenta" : "Ya tengo cuenta"}
      </a>
    </form>
  );
}