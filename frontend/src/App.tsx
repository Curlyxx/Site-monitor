import type { ReactElement } from "react";
import { Navigate, Route, Routes, useNavigate } from "react-router-dom";
import { getToken, setToken } from "./api";
import Login from "./pages/Login";
import Monitors from "./pages/Monitors";
import MonitorDetail from "./pages/MonitorDetail";

function Private({ children }: { children: ReactElement }) {
  return getToken() ? children : <Navigate to="/login" replace />;
}

export default function App() {
  const navigate = useNavigate();
  const logout = () => {
    setToken(null);
    navigate("/login");
  };

  return (
    <>
      <header>
        <strong>site-monitor</strong>
        {getToken() && <button onClick={logout}>Salir</button>}
      </header>
      <main>
        <Routes>
          <Route path="/login" element={<Login />} />
          <Route path="/" element={<Private><Monitors /></Private>} />
          <Route path="/monitors/:id" element={<Private><MonitorDetail /></Private>} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>
    </>
  );
}