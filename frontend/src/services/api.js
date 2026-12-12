/**
 * MediSwitch Native JavaScript Fetch API Client
 * Connects React frontend to Django REST Framework at http://127.0.0.1:8000/api
 */
const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000/api";

const ACCESS_KEY = "mediswitch_access_token";
const REFRESH_KEY = "mediswitch_refresh_token";
const USER_KEY = "mediswitch_user";

export function getAccessToken() {
  return localStorage.getItem(ACCESS_KEY);
}

export function getRefreshToken() {
  return localStorage.getItem(REFRESH_KEY);
}

export function getStoredUser() {
  try {
    const raw = localStorage.getItem(USER_KEY);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

export function saveAuthSession(user, tokens) {
  if (user) localStorage.setItem(USER_KEY, JSON.stringify(user));
  if (tokens?.access) localStorage.setItem(ACCESS_KEY, tokens.access);
  if (tokens?.refresh) localStorage.setItem(REFRESH_KEY, tokens.refresh);
}

export function clearAuthSession() {
  localStorage.removeItem(ACCESS_KEY);
  localStorage.removeItem(REFRESH_KEY);
  localStorage.removeItem(USER_KEY);
}

async function tryRefreshAccessToken() {
  const refresh = getRefreshToken();
  if (!refresh) return null;

  try {
    const res = await fetch(`${API_BASE_URL}/auth/refresh/`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ refresh }),
    });
    if (!res.ok) {
      clearAuthSession();
      return null;
    }
    const data = await res.json();
    if (data.access) {
      localStorage.setItem(ACCESS_KEY, data.access);
      return data.access;
    }
    return null;
  } catch {
    return null;
  }
}

function extractFirstError(obj) {
  for (const key of Object.keys(obj)) {
    const val = obj[key];
    if (Array.isArray(val) && val.length > 0) return `${key}: ${val[0]}`;
    if (typeof val === "string") return val;
  }
  return null;
}

export async function apiRequest(endpoint, options = {}) {
  const {
    method = "GET",
    body = null,
    auth = true,
    isFormData = false,
    retryOn401 = true,
  } = options;

  const headers = {};
  if (!isFormData) {
    headers["Content-Type"] = "application/json";
  }

  if (auth) {
    const token = getAccessToken();
    if (token) headers["Authorization"] = `Bearer ${token}`;
  }

  const fetchOptions = { method, headers };
  if (body !== null) {
    fetchOptions.body = isFormData ? body : JSON.stringify(body);
  }

  const url = `${API_BASE_URL}${endpoint.startsWith("/") ? endpoint : `/${endpoint}`}`;
  const response = await fetch(url, fetchOptions);

  if (response.status === 401 && auth && retryOn401 && getRefreshToken()) {
    const newAccess = await tryRefreshAccessToken();
    if (newAccess) return apiRequest(endpoint, { ...options, retryOn401: false });
  }

  const contentType = response.headers.get("content-type") || "";
  const data = contentType.includes("application/json")
    ? await response.json()
    : await response.text();

  if (!response.ok) {
    const message =
      (data && typeof data === "object" && (data.detail || extractFirstError(data))) ||
      `Request failed (${response.status})`;
    const error = new Error(message);
    error.status = response.status;
    error.data = data;
    throw error;
  }

  return data;
}

export const api = {
  health: () => apiRequest("/health/", { auth: false }),
  login: (identifier, password) =>
    apiRequest("/auth/login/", { method: "POST", auth: false, body: { identifier, password } }),
  register: (payload) =>
    apiRequest("/auth/register/", { method: "POST", auth: false, body: payload }),
  me: () => apiRequest("/auth/me/"),
  getAuditLogs: (params = "") => apiRequest(`/audit-logs/${params}`),
  getAdminUsers: () => apiRequest("/admin/users/"),

  // Module A
  searchMedicines: ({ q = "", dosage_form = "", release_type = "" } = {}) => {
    const qs = new URLSearchParams();
    if (q) qs.set("q", q);
    if (dosage_form) qs.set("dosage_form", dosage_form);
    if (release_type) qs.set("release_type", release_type);
    const suffix = qs.toString() ? `?${qs.toString()}` : "";
    return apiRequest(`/medicines/${suffix}`, { auth: false });
  },
  getMedicineDetail: (id) => apiRequest(`/medicines/${id}/`, { auth: false }),
  getMedicineSubstitutes: (id) => apiRequest(`/medicines/${id}/substitutes/`, { auth: false }),
  addMedicinePrice: (id, payload) =>
    apiRequest(`/medicines/${id}/prices/`, { method: "POST", body: payload }),

  // Module B
  getFirstAidCategories: () => apiRequest("/first-aid/categories/", { auth: false }),
  getFirstAidGuides: ({ language = "", category = "", q = "" } = {}) => {
    const qs = new URLSearchParams();
    if (language) qs.set("language", language);
    if (category) qs.set("category", category);
    if (q) qs.set("q", q);
    const suffix = qs.toString() ? `?${qs.toString()}` : "";
    return apiRequest(`/first-aid/guides/${suffix}`, { auth: false });
  },
  getFirstAidGuideDetail: (guideId) =>
    apiRequest(`/first-aid/guides/${guideId}/`, { auth: false }),

  // Module C
  getPrescriptions: () => apiRequest("/prescriptions/"),
  getPrescriptionDetail: (id) => apiRequest(`/prescriptions/${id}/`),
  analyzePrescription: (file) => {
    const formData = new FormData();
    formData.append("file", file);
    return apiRequest("/prescriptions/analyze/", {
      method: "POST",
      body: formData,
      isFormData: true,
    });
  },
  confirmPrescription: (id, payload) =>
    apiRequest(`/prescriptions/${id}/confirm/`, { method: "PUT", body: payload }),
  deletePrescription: (id) => apiRequest(`/prescriptions/${id}/`, { method: "DELETE" }),

  // Module D
  discoverPharmacies: ({ q = "", area = "", lat = "", lng = "" } = {}) => {
    const qs = new URLSearchParams();
    if (q) qs.set("q", q);
    if (area) qs.set("area", area);
    if (lat !== "" && lat !== null) qs.set("lat", lat);
    if (lng !== "" && lng !== null) qs.set("lng", lng);
    const suffix = qs.toString() ? `?${qs.toString()}` : "";
    return apiRequest(`/delivery/pharmacies/${suffix}`, { auth: false });
  },
  registerPharmacy: (payload) =>
    apiRequest("/delivery/pharmacies/register/", { method: "POST", body: payload }),
  getMyPharmacyDashboard: () => apiRequest("/delivery/pharmacy/mine/"),
  upsertPharmacyInventory: (pharmacyId, payload) =>
    apiRequest(`/delivery/pharmacy/${pharmacyId}/inventory/`, { method: "POST", body: payload }),
  getOrders: () => apiRequest("/delivery/orders/"),
  createOrder: (payload) => apiRequest("/delivery/orders/", { method: "POST", body: payload }),
  updateOrderStatus: (orderId, payload) =>
    apiRequest(`/delivery/orders/${orderId}/status/`, { method: "PATCH", body: payload }),
  getAdminPharmacies: () => apiRequest("/delivery/admin/pharmacies/"),
  verifyPharmacy: (pharmacyId, verification_status) =>
    apiRequest(`/delivery/admin/pharmacies/${pharmacyId}/verify/`, {
      method: "PATCH",
      body: { verification_status },
    }),
};
