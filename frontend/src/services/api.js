const API_BASE_URL = "http://localhost:8000/api/v1";

class ApiService {
  constructor() {
    this.token = localStorage.getItem("medinsight_token") || null;
    this.role = localStorage.getItem("medinsight_role") || "user";
  }

  setToken(token, role) {
    this.token = token;
    this.role = role;
    if (token) {
      localStorage.setItem("medinsight_token", token);
      localStorage.setItem("medinsight_role", role);
    } else {
      localStorage.removeItem("medinsight_token");
      localStorage.removeItem("medinsight_role");
    }
  }

  getHeaders(isMultipart = false) {
    const headers = {};
    if (!isMultipart) {
      headers["Content-Type"] = "application/json";
    }
    if (this.token) {
      headers["Authorization"] = `Bearer ${this.token}`;
    }
    return headers;
  }

  async handleResponse(response) {
    if (response.status === 401) {
      this.setToken(null, "user");
      window.dispatchEvent(new Event("auth_change"));
      throw new Error("Session expired. Please log in again.");
    }
    
    const data = await response.json();
    if (!response.ok) {
      throw new Error(data.detail || "An error occurred while processing the request.");
    }
    return data;
  }

  async login(email, password) {
    const res = await fetch(`${API_BASE_URL}/auth/login`, {
      method: "POST",
      headers: this.getHeaders(),
      body: JSON.stringify({ email, password }),
    });
    const data = await this.handleResponse(res);
    this.setToken(data.access_token, data.role);
    window.dispatchEvent(new Event("auth_change"));
    return data;
  }

  async register(email, password, role = "user") {
    const res = await fetch(`${API_BASE_URL}/auth/register`, {
      method: "POST",
      headers: this.getHeaders(),
      body: JSON.stringify({ email, password, role }),
    });
    return this.handleResponse(res);
  }

  logout() {
    this.setToken(null, "user");
    window.dispatchEvent(new Event("auth_change"));
  }



  async submitQuery(question) {
    const res = await fetch(`${API_BASE_URL}/query`, {
      method: "POST",
      headers: this.getHeaders(),
      body: JSON.stringify({ question }),
    });
    return this.handleResponse(res);
  }

  async getQueryHistory() {
    const res = await fetch(`${API_BASE_URL}/query/history`, {
      method: "GET",
      headers: this.getHeaders(),
    });
    return this.handleResponse(res);
  }

  async getEvaluation(id) {
    const res = await fetch(`${API_BASE_URL}/evaluation/${id}`, {
      method: "GET",
      headers: this.getHeaders(),
    });
    return this.handleResponse(res);
  }

  async getSystemMetrics() {
    const res = await fetch(`${API_BASE_URL}/metrics`, {
      method: "GET",
      headers: this.getHeaders(),
    });
    return this.handleResponse(res);
  }

  async getHealthStatus() {
    const res = await fetch(`${API_BASE_URL}/health`, {
      method: "GET",
      headers: this.getHeaders(),
    });
    return this.handleResponse(res);
  }}

export const api = new ApiService();
