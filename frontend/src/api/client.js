import axios from "axios";

const api = axios.create({ baseURL: import.meta.env.VITE_API_URL || "/api" });

api.interceptors.request.use((cfg) => {
  const token = localStorage.getItem("token");
  if (token) cfg.headers.Authorization = `Token ${token}`;
  return cfg;
});

api.interceptors.response.use(
  (r) => r,
  (err) => {
    const onAuthPage = ["/login", "/register"].includes(window.location.pathname);
    if (err.response?.status === 401 && !onAuthPage) {
      localStorage.removeItem("token");
      window.location.assign("/login");
    }
    return Promise.reject(err);
  }
);

/** Turn any axios error into a readable sentence. */
export function errMsg(e) {
  const d = e?.response?.data;
  if (!e?.response) return "Cannot reach the server. Make sure the backend is running on port 8000.";
  if (typeof d === "string") return `Server error (${e.response.status}). Check the backend terminal for details.`;
  if (d?.details) {
    const first = Object.values(d.details).flat()[0];
    if (typeof first === "string") return first;
  }
  return d?.error || "Something went wrong. Please try again.";
}

export default api;
