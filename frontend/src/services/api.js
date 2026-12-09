const RAW_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";
export const API_BASE_URL = RAW_BASE_URL.replace(/\/+$/, "");
const SESSION_STORAGE_KEY = "lfd_part1_session";

export class ApiError extends Error {
  constructor(message, status = 0, details = null) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.details = details;
  }
}

function getSessionAuthHeaders() {
  try {
    const raw = localStorage.getItem(SESSION_STORAGE_KEY);
    if (!raw) return {};
    const parsed = JSON.parse(raw);
    const headers = {};
    if (parsed?.id) headers["X-User-Id"] = String(parsed.id);
    if (parsed?.email) headers["X-User-Email"] = String(parsed.email);
    return headers;
  } catch {
    return {};
  }
}

function extractErrorMessage(payload, fallback) {
  if (!payload) return fallback;
  if (typeof payload.detail === "string") return payload.detail;
  if (Array.isArray(payload.detail) && payload.detail.length > 0) {
    return payload.detail
      .map((entry) => {
        const field = entry.field || (Array.isArray(entry.loc) ? entry.loc.join(".") : "");
        const msg = entry.message || entry.msg || "Invalid input";
        return field ? `${field}: ${msg}` : msg;
      })
      .join(" | ");
  }
  return fallback;
}

async function request(path, options = {}) {
  const url = `${API_BASE_URL}${path}`;
  const mergedHeaders = {
    ...getSessionAuthHeaders(),
    ...(options.headers || {}),
  };

  let response;
  try {
    response = await fetch(url, { ...options, headers: mergedHeaders });
  } catch (err) {
    throw new ApiError(
      `Unable to reach backend server at ${API_BASE_URL}. Please ensure the FastAPI server is running.`,
      0,
      err
    );
  }

  let data = null;
  const contentType = response.headers.get("content-type") || "";
  if (contentType.includes("application/json")) {
    data = await response.json();
  }

  if (!response.ok) {
    throw new ApiError(
      extractErrorMessage(data, `Request failed with status ${response.status}`),
      response.status,
      data
    );
  }

  return data;
}

function uploadWithProgress(path, formData, onProgress) {
  const url = `${API_BASE_URL}${path}`;
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open("POST", url);

    const authHeaders = getSessionAuthHeaders();
    Object.entries(authHeaders).forEach(([key, value]) => {
      xhr.setRequestHeader(key, value);
    });

    if (xhr.upload && typeof onProgress === "function") {
      xhr.upload.onprogress = (event) => {
        if (event.lengthComputable) {
          const pct = Math.min(95, Math.round((event.loaded / event.total) * 100));
          onProgress(pct);
        }
      };
    }

    xhr.onload = () => {
      let data = null;
      try {
        data = xhr.responseText ? JSON.parse(xhr.responseText) : null;
      } catch {
        data = null;
      }

      if (xhr.status >= 200 && xhr.status < 300) {
        if (typeof onProgress === "function") onProgress(100);
        resolve(data);
      } else {
        reject(
          new ApiError(
            extractErrorMessage(data, `Request failed with status ${xhr.status}`),
            xhr.status,
            data
          )
        );
      }
    };

    xhr.onerror = () => {
      reject(
        new ApiError(
          `Unable to reach backend server at ${API_BASE_URL}. Please ensure the FastAPI server is running.`,
          0
        )
      );
    };

    xhr.send(formData);
  });
}

export function resolveImageUrl(imageUrl) {
  if (!imageUrl) return null;
  if (imageUrl.startsWith("http://") || imageUrl.startsWith("https://")) {
    return imageUrl;
  }
  return `${API_BASE_URL}${imageUrl.startsWith("/") ? "" : "/"}${imageUrl}`;
}

export const apiService = {
  checkHealth() {
    return request("/api/health", { method: "GET" });
  },

  reportLostItem(formData, onProgress) {
    if (typeof onProgress === "function") {
      return uploadWithProgress("/api/items/lost", formData, onProgress);
    }
    return request("/api/items/lost", {
      method: "POST",
      body: formData,
    });
  },

  reportFoundItem(formData, onProgress) {
    if (typeof onProgress === "function") {
      return uploadWithProgress("/api/items/found", formData, onProgress);
    }
    return request("/api/items/found", {
      method: "POST",
      body: formData,
    });
  },

  getItems(filters = {}) {
    const params = new URLSearchParams();
    if (filters.item_type) params.set("item_type", filters.item_type);
    if (filters.category) params.set("category", filters.category);
    if (filters.status) params.set("status", filters.status);
    if (filters.search) params.set("search", filters.search);
    const query = params.toString();
    return request(`/api/items${query ? `?${query}` : ""}`, { method: "GET" });
  },

  getItemById(itemId) {
    return request(`/api/items/${encodeURIComponent(itemId)}`, { method: "GET" });
  },

  findMatchesForLostItem(lostItemId) {
    return request(`/api/matching/find/${encodeURIComponent(lostItemId)}`, {
      method: "POST",
    });
  },

  getMatchResults(lostItemId, category) {
    const params = new URLSearchParams();
    if (category) params.set("category", category);
    const query = params.toString();
    return request(
      `/api/matching/results/${encodeURIComponent(lostItemId)}${query ? `?${query}` : ""}`,
      { method: "GET" }
    );
  },

  getAllMatches(category) {
    const params = new URLSearchParams();
    if (category) params.set("category", category);
    const query = params.toString();
    return request(`/api/matching/all${query ? `?${query}` : ""}`, { method: "GET" });
  },

  getNotifications(unreadOnly = false) {
    const query = unreadOnly ? "?unread_only=true" : "";
    return request(`/api/notifications${query}`, { method: "GET" });
  },

  markNotificationRead(notificationId) {
    return request(`/api/notifications/${encodeURIComponent(notificationId)}/read`, {
      method: "POST",
    });
  },

  startVerificationWorkflow(matchId) {
    return request(`/api/workflow/start/${encodeURIComponent(matchId)}`, {
      method: "POST",
    });
  },

  listVerificationSessions() {
    return request("/api/workflow/sessions", { method: "GET" });
  },

  getVerificationSession(sessionId) {
    return request(`/api/workflow/sessions/${encodeURIComponent(sessionId)}`, {
      method: "GET",
    });
  },

  submitVerificationAnswers(sessionId, answers) {
    return request(`/api/workflow/sessions/${encodeURIComponent(sessionId)}/verify`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ answers }),
    });
  },

  adminReviewSession(sessionId, decision, notes = "") {
    return request(`/api/workflow/sessions/${encodeURIComponent(sessionId)}/review`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ decision, notes }),
    });
  },

  coordinateRecovery(sessionId, payload) {
    return request(`/api/workflow/sessions/${encodeURIComponent(sessionId)}/recover`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
  },
};
