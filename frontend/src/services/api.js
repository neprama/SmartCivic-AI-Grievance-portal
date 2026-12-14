import axios from 'axios';

const API_BASE = '/api';
const TOKEN_STORAGE_KEY = 'smartcivic_token';

const apiClient = axios.create({
  baseURL: API_BASE,
  headers: {
    'Content-Type': 'application/json',
  },
});

export const getAuthToken = () => {
  try {
    return localStorage.getItem(TOKEN_STORAGE_KEY);
  } catch {
    return null;
  }
};

export const setAuthToken = (token) => {
  try {
    if (token) {
      localStorage.setItem(TOKEN_STORAGE_KEY, token);
    } else {
      localStorage.removeItem(TOKEN_STORAGE_KEY);
    }
  } catch {
    // ignore storage errors in restricted environments
  }
};

apiClient.interceptors.request.use((config) => {
  const token = getAuthToken();
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export const loginUser = async (payload) => {
  const res = await apiClient.post('/auth/login', payload);
  return res.data;
};

export const registerCitizen = async (payload) => {
  const res = await apiClient.post('/auth/register', payload);
  return res.data;
};

export const getSessionUser = async () => {
  const res = await apiClient.get('/auth/me');
  return res.data;
};

export const getKPIs = async () => {
  const res = await apiClient.get('/kpis');
  return res.data;
};

export const getConfig = async () => {
  const res = await apiClient.get('/config');
  return res.data;
};

export const getComplaints = async (params = {}) => {
  const res = await apiClient.get('/complaints', { params });
  return res.data;
};

export const getMyComplaints = async (params = {}) => {
  const res = await apiClient.get('/my/complaints', { params });
  return res.data;
};

export const getComplaintDetail = async (id) => {
  const res = await apiClient.get(`/complaints/${encodeURIComponent(id)}`);
  return res.data;
};

export const updateComplaintStatus = async (id, payload) => {
  const res = await apiClient.patch(`/complaints/${encodeURIComponent(id)}/status`, payload);
  return res.data;
};

export const deleteComplaint = async (id) => {
  const res = await apiClient.delete(`/complaints/${encodeURIComponent(id)}`);
  return res.data;
};

export const deleteComplaintPhoto = async (id) => {
  const res = await apiClient.delete(`/complaints/${encodeURIComponent(id)}/photo`);
  return res.data;
};

export const analyzeGrievance = async (formData) => {
  const res = await apiClient.post('/complaints/analyze', formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
  });
  return res.data;
};

export default apiClient;
