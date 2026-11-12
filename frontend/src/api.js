import axios from "axios";

const baseURL = (import.meta.env.VITE_API_URL || "http://127.0.0.1:8000").replace(/\/$/, "");
export const api = axios.create({ baseURL });

// Send the saved sign-in token with every request.
api.interceptors.request.use((config) => {
  const token = localStorage.getItem("token");
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

// An expired or invalid token sends the person back to sign in.
api.interceptors.response.use(
  (res) => res,
  (err) => {
    const wasLogin = err.config?.url?.includes("/auth/login");
    if (err.response?.status === 401 && !wasLogin) {
      localStorage.removeItem("token");
      window.dispatchEvent(new Event("auth:expired"));
    }
    return Promise.reject(err);
  }
);

// Lists come back one page at a time; the total is in a header.
export async function getPage(path, params) {
  const res = await api.get(path, { params });
  return { items: res.data, total: Number(res.headers["x-total-count"] ?? res.data.length) };
}
export const getTasks = (params) => getPage("/tasks", params);
export const getEscalations = (params) => getPage("/escalations", params);
export const getData = (path) => api.get(path).then((r) => r.data);
