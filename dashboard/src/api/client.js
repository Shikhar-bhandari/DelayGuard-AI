import axios from "axios";

const api = axios.create({ baseURL: "http://localhost:8000" });

export const getProjects    = ()           => api.get("/projects").then(r => r.data);
export const getProject     = (id)         => api.get(`/projects/${id}`).then(r => r.data);
export const getAlerts      = ()           => api.get("/alerts").then(r => r.data);
export const postSimulate   = (body)       => api.post("/simulate", body).then(r => r.data);
export const getNarration   = (projectId) => api.get(`/narration/${projectId}`).then(r => r.data);

// Agent endpoints
export const agentScan    = ()                     => api.get("/agent/scan").then(r => r.data);
export const agentRecover = (project_id)           => api.post("/agent/recover", { project_id }).then(r => r.data);
export const agentChat    = (project_id, messages) => api.post("/agent/chat", { project_id, messages }).then(r => r.data);

// Feedback endpoint
export const submitFeedback = (project_id, rec_type, vote, note = "") =>
  api.post("/feedback", { project_id, rec_type, vote, note }).then(r => r.data);

