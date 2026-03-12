// ─── Config ──────────────────────────────────────────────────────────────────
const API_BASE = "http://localhost:8000";

// ─── Auth Helpers ─────────────────────────────────────────────────────────────
function getToken() {
  return localStorage.getItem("pg_token");
}
function getUser() {
  return JSON.parse(localStorage.getItem("pg_user") || "null");
}
function setAuth(token, user) {
  localStorage.setItem("pg_token", token);
  localStorage.setItem("pg_user", JSON.stringify(user));
}
function clearAuth() {
  localStorage.removeItem("pg_token");
  localStorage.removeItem("pg_user");
  window.location.href = "login.html";
}
function logout() {
  clearAuth();
}

function requireAuth(role) {
  const user = getUser();
  if (!user || !getToken()) {
    window.location.href = "login.html";
    return null;
  }
  if (role && user.role !== role) {
    alert("Access denied.");
    window.location.href = "login.html";
    return null;
  }
  return user;
}

// ─── API Helpers ──────────────────────────────────────────────────────────────
async function api(method, path, body) {
  const headers = { "Content-Type": "application/json" };
  const token = getToken();
  if (token) headers["Authorization"] = `Bearer ${token}`;
  const res = await fetch(API_BASE + path, {
    method,
    headers,
    body: body ? JSON.stringify(body) : undefined,
  });
  // Auto-logout on invalid/expired token
  if (res.status === 401) {
    clearAuth();
    throw new Error("Session expired. Please login again.");
  }
  const data = await res.json();
  if (!res.ok) throw new Error(data.detail || "Request failed");
  return data;
}
const get = (path) => api("GET", path);
const post = (path, body) => api("POST", path, body);
const put = (path, body) => api("PUT", path, body);
const del = (path) => api("DELETE", path);

// ─── Toast ────────────────────────────────────────────────────────────────────
function toast(msg, type = "success") {
  const el = document.createElement("div");
  el.textContent = msg;
  el.style.cssText = `
    position:fixed; bottom:24px; right:24px; z-index:9999;
    background:${type === "success" ? "#16a34a" : "#dc2626"};
    color:#fff; padding:12px 20px; border-radius:8px;
    font-size:14px; box-shadow:0 4px 12px rgba(0,0,0,.2);
    animation: fadeIn .2s ease;
  `;
  document.body.appendChild(el);
  setTimeout(() => el.remove(), 3500);
}

// ─── Shared Nav ───────────────────────────────────────────────────────────────
function renderNav(activePage) {
  const user = getUser();
  if (!user) return;

  const navs = {
    tenant: [
      { href: "tenant.html", label: "🏠 Search PG" },
      { href: "bookings.html", label: "📋 Bookings" },
      { href: "payments.html", label: "💳 Payments" },
      { href: "complaints.html", label: "🔔 Complaints" },
    ],
    owner: [
      { href: "owner.html", label: "🏢 Properties" },
      { href: "owner-rooms.html", label: "🚪 Rooms" },
      { href: "owner-bookings.html", label: "📋 Bookings" },
      { href: "owner-payments.html", label: "💳 Payments" },
      { href: "owner-complaints.html", label: "🔔 Complaints" },
    ],
    admin: [
      { href: "admin.html", label: "📊 Dashboard" },
      { href: "admin-users.html", label: "👥 Users" },
      { href: "admin-properties.html", label: "🏢 Properties" },
      { href: "admin-complaints.html", label: "🔔 Complaints" },
    ],
  };

  const links = navs[user.role] || [];
  const el = document.getElementById("nav-links");
  if (!el) return;
  el.innerHTML =
    links
      .map(
        (l) =>
          `<a href="${l.href}" class="${l.href === activePage ? "active" : ""}">${l.label}</a>`,
      )
      .join("") +
    `<a href="#" onclick="logout()" style="color:#f87171;">⬅ Logout</a>`;
}
