import { createContext, useContext, useEffect, useState } from "react";
import api from "../api/client";

const AuthContext = createContext(null);
export const useAuth = () => useContext(AuthContext);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(!!localStorage.getItem("token"));

  useEffect(() => {
    if (!localStorage.getItem("token")) return;
    api.get("/auth/me/").then((r) => setUser(r.data)).catch(() => localStorage.removeItem("token")).finally(() => setLoading(false));
  }, []);

  const finish = (data) => { localStorage.setItem("token", data.token); setUser(data.user); };
  const login = async (email, password) => finish((await api.post("/auth/login/", { email, password })).data);
  const register = async (full_name, email, password) => finish((await api.post("/auth/register/", { full_name, email, password })).data);
  const logout = async () => {
    try { await api.post("/auth/logout/"); } catch { /* token may already be invalid */ }
    localStorage.removeItem("token"); setUser(null);
  };

  return <AuthContext.Provider value={{ user, loading, login, register, logout }}>{children}</AuthContext.Provider>;
}
