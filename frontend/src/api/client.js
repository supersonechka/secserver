import axios from 'axios';

const API_BASE = process.env.REACT_APP_API_URL || '';

export const api = axios.create({
  baseURL: API_BASE,
  headers: { 'Content-Type': 'application/json' },
  timeout: 30000,
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('access_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

let onUnauthorized = null;

export const setUnauthorizedHandler = (handler) => {
  onUnauthorized = handler;
};

api.interceptors.response.use(
  (response) => response,
  (error) => {
    const status = error.response?.status;
    const message =
      error.response?.data?.detail ||
      error.message ||
      'Ошибка при обращении к серверу';

    if (status === 401 && onUnauthorized) {
      localStorage.removeItem('access_token');
      localStorage.removeItem('user');
      onUnauthorized(message);
    }

    error.userMessage = message;
    return Promise.reject(error);
  }
);

export default api;
