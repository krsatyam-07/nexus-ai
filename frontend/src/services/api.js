import axios from "axios";
import { fetchAuthSession } from "aws-amplify/auth";
const api = axios.create({
    baseURL: import.meta.env.VITE_API_URL || "http://localhost:8000",
});
// Attach the signed-in Cognito access token to API requests.
api.interceptors.request.use(async (config) => {
    const { tokens } = await fetchAuthSession();
    const token = tokens?.accessToken?.toString();
    if (token)
        config.headers.Authorization = `Bearer ${token}`;
    return config;
});
// ── Projects ──────────────────────────────────────────────────────────
export const projectsApi = {
    list: () => api.get("/api/v1/projects").then((r) => r.data),
    create: (name, description) => api.post("/api/v1/projects", { name, description }).then((r) => r.data),
    get: (id) => api.get(`/api/v1/projects/${id}`).then((r) => r.data),
    delete: (id) => api.delete(`/api/v1/projects/${id}`),
};
// ── Chat ──────────────────────────────────────────────────────────────
export const chatApi = {
    send: (message, conversationId, projectId) => api
        .post("/api/v1/chat", { message, conversation_id: conversationId, project_id: projectId })
        .then((r) => r.data),
    listConversations: () => api.get("/api/v1/conversations").then((r) => r.data),
    getMessages: (conversationId) => api.get(`/api/v1/conversations/${conversationId}/messages`).then((r) => r.data),
};
// ── RAG / Documents ───────────────────────────────────────────────────
export const ragApi = {
    uploadDocument: (projectId, file) => {
        const form = new FormData();
        form.append("file", file);
        return api
            .post(`/api/v1/documents?project_id=${projectId}`, form, {
            headers: { "Content-Type": "multipart/form-data" },
        })
            .then((r) => r.data);
    },
    listDocuments: (projectId) => api.get(`/api/v1/projects/${projectId}/documents`).then((r) => r.data),
    deleteDocument: (documentId) => api.delete(`/api/v1/documents/${documentId}`),
    query: (query, projectId, topK = 5) => api.post("/api/v1/rag/query", { query, project_id: projectId, top_k: topK }).then((r) => r.data),
};
// ── Agents / Workflows ────────────────────────────────────────────────
export const workflowsApi = {
    start: (projectId, userRequest) => api
        .post("/api/v1/workflows", { project_id: projectId, user_request: userRequest })
        .then((r) => r.data),
    get: (runId) => api.get(`/api/v1/workflows/${runId}`).then((r) => r.data),
    list: (projectId) => api.get(`/api/v1/projects/${projectId}/workflows`).then((r) => r.data),
};
export default api;
//# sourceMappingURL=api.js.map
