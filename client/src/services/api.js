import axios from "axios";

// Set VITE_API_URL at build time for deployments (e.g. https://scrapper-api.onrender.com).
const baseURL = (import.meta.env.VITE_API_URL || "http://localhost:8000").replace(/\/+$/, "");

const api = axios.create({
  baseURL,
  headers: {
    "Content-Type": "application/json",
  },
});

export default api;
