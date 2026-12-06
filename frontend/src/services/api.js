import axios from "axios";
export const api = axios.create({ baseURL: "/api" });
api.interceptors.request.use((config) => {
  const token = sessionStorage.getItem("collegehub-token");
  if (token) config.headers.Authorization = "Bearer " + token;
  return config;
});
api.interceptors.response.use(
  (r) => r,
  (error) => {
    if (
      error.response?.status === 401 &&
      !error.config.url.includes("/login")
    ) {
      sessionStorage.removeItem("collegehub-token");
      window.dispatchEvent(new Event("session-ended"));
    }
    return Promise.reject(error);
  },
);
export const message = (e) =>
  e.response?.data?.message ||
  e.response?.data?.msg ||
  "Could not reach CollegeHub. Please try again.";
export async function all(path) {
  const rows = [];
  let page = 1;
  while (true) {
    const { data } = await api.get(path, { params: { page, per_page: 100 } });
    rows.push(...data.items);
    if (page >= data.pages) return rows;
    page++;
  }
}
