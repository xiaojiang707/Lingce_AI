import axios from "axios";

export const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api";

export const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 120000,
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("ai-testflow-token") || sessionStorage.getItem("ai-testflow-token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export const authApi = {
  login: (payload) => api.post("/auth/login", payload).then((res) => res.data),
  register: (payload) => api.post("/auth/register", payload).then((res) => res.data),
  me: () => api.get("/auth/me").then((res) => res.data),
  changePassword: (payload) => api.post("/auth/change-password", payload).then((res) => res.data),
  auditLogs: () => api.get("/auth/audit-logs").then((res) => res.data),
  wechatConfig: () => api.get("/auth/wechat/config").then((res) => res.data),
  wechatMockLogin: (payload) => api.post("/auth/wechat/mock-login", payload).then((res) => res.data),
};

export const resourceApi = (path) => ({
  list: () => api.get(path).then((res) => res.data),
  create: (payload) => api.post(path, payload).then((res) => res.data),
  update: (id, payload) => api.put(`${path}/${id}`, payload).then((res) => res.data),
  remove: (id) => api.delete(`${path}/${id}`).then((res) => res.data),
});

export const dashboardApi = {
  summary: () => api.get("/dashboard/summary").then((res) => res.data),
};

export const aiApi = {
  analyzeRequirement: (text) => api.post("/ai/analyze-requirement", { text }).then((res) => res.data),
  generateCases: (text) => api.post("/ai/generate-cases", { text }).then((res) => res.data),
  analyzeBug: (text) => api.post("/ai/analyze-bug", { text }).then((res) => res.data),
  requirementQuality: (text) => api.post("/ai/requirement-quality", { text }).then((res) => res.data),
  releaseRisk: (text) => api.post("/ai/release-risk", { text }).then((res) => res.data),
  dailyReport: () => api.post("/ai/daily-report").then((res) => res.data),
  chat: (message, history = []) => api.post("/ai/chat", { message, history }).then((res) => res.data),
};

export const automationApi = {
  tasks: () => api.get("/automation/tasks").then((res) => res.data),
  create: (payload) => api.post("/automation/tasks", payload).then((res) => res.data),
  run: (id) => api.post(`/automation/tasks/${id}/run`).then((res) => res.data),
  runs: () => api.get("/automation/runs").then((res) => res.data),
  cancelRun: (id) => api.post(`/automation/runs/${id}/cancel`).then((res) => res.data),
  schedules: () => api.get("/automation/schedules").then((res) => res.data),
  createSchedule: (payload) => api.post("/automation/schedules", payload).then((res) => res.data),
  updateSchedule: (id, payload) => api.put(`/automation/schedules/${id}`, payload).then((res) => res.data),
  deleteSchedule: (id) => api.delete(`/automation/schedules/${id}`).then((res) => res.data),
  pauseSchedule: (id) => api.post(`/automation/schedules/${id}/pause`).then((res) => res.data),
  resumeSchedule: (id) => api.post(`/automation/schedules/${id}/resume`).then((res) => res.data),
  runScheduleNow: (id) => api.post(`/automation/schedules/${id}/run-now`).then((res) => res.data),
  scheduleRuns: () => api.get("/automation/schedule-runs").then((res) => res.data),
};

export const reportsApi = {
  list: () => api.get("/reports").then((res) => res.data),
  detail: (id) => api.get(`/reports/${id}`).then((res) => res.data),
  generate: (payload) => api.post("/reports/generate", payload).then((res) => res.data),
  export: (id, format = "markdown") => api.get(`/reports/${id}/export`, { params: { format }, responseType: "blob" }).then((res) => res.data),
};

export const phase2Api = {
  profile: () => api.get("/profile").then((res) => res.data),
  updateProfile: (payload) => api.put("/profile", payload).then((res) => res.data),
  integrations: () => api.get("/integrations").then((res) => res.data),
  agents: () => api.get("/agents").then((res) => res.data),
  runAgent: (id) => api.post(`/agents/${id}/run`).then((res) => res.data),
  schedules: () => api.get("/schedules").then((res) => res.data),
  files: (params = {}) => api.get("/files", { params }).then((res) => res.data),
  fileDetail: (id) => api.get(`/files/${id}`).then((res) => res.data),
  filePreview: (id) => api.get(`/files/${id}/preview`).then((res) => res.data),
  uploadFile: (formData) => api.post("/files/upload", formData, { headers: { "Content-Type": "multipart/form-data" } }).then((res) => res.data),
  downloadFile: (id) => api.get(`/files/${id}/download`, { responseType: "blob" }).then((res) => res.data),
  deleteFile: (id) => api.delete(`/files/${id}`).then((res) => res.data),
  reparseFile: (id) => api.post(`/files/${id}/reparse`).then((res) => res.data),
  fileAiSummary: (id) => api.post(`/files/${id}/ai-summary`).then((res) => res.data),
  linkFile: (id, payload) => api.put(`/files/${id}/link`, payload).then((res) => res.data),
  mockUpload: (payload) => api.post("/files/mock-upload", payload).then((res) => res.data),
  collaboration: () => api.get("/collaboration").then((res) => res.data),
  permissions: () => api.get("/permissions").then((res) => res.data),
  devops: () => api.get("/devops").then((res) => res.data),
  mobileAutomation: () => api.get("/mobile-automation").then((res) => res.data),
};

export const productOpsApi = {
  notifications: () => api.get("/notifications").then((res) => res.data),
  markNotificationRead: (id) => api.put(`/notifications/${id}/read`).then((res) => res.data),
  comments: (entityType, entityId) => api.get(`/comments/${entityType}/${entityId}`).then((res) => res.data),
  createComment: (entityType, entityId, payload) => api.post(`/comments/${entityType}/${entityId}`, payload).then((res) => res.data),
  testIntegration: (provider, payload) => api.post(`/integrations/${provider}/test`, payload).then((res) => res.data),
};

export const orgApi = {
  overview: () => api.get("/org/overview").then((res) => res.data),
  inviteMember: (payload) => api.post("/org/members/invite", payload).then((res) => res.data),
  updateMemberRole: (id, role_key) => api.put(`/org/members/${id}/role`, { role_key }).then((res) => res.data),
  updateMemberStatus: (id, status) => api.put(`/org/members/${id}/status`, { status }).then((res) => res.data),
  assignProjectMember: (payload) => api.post("/org/project-members", payload).then((res) => res.data),
  myPermissions: () => api.get("/org/my-permissions").then((res) => res.data),
};

export const workToolApi = {
  providers: () => api.get("/work-tools/providers").then((res) => res.data),
  connections: () => api.get("/work-tools/connections").then((res) => res.data),
  createConnection: (payload) => api.post("/work-tools/connections", payload).then((res) => res.data),
  testConnection: (id) => api.post(`/work-tools/connections/${id}/test`).then((res) => res.data),
  syncConnection: (id) => api.post(`/work-tools/connections/${id}/sync`).then((res) => res.data),
  items: (id) => api.get(`/work-tools/connections/${id}/items`).then((res) => res.data),
  importItem: (id) => api.post(`/work-tools/items/${id}/import`).then((res) => res.data),
  syncHistory: () => api.get("/work-tools/sync-history").then((res) => res.data),
};

export const devopsApi = {
  repositories: () => api.get("/devops/repositories").then((res) => res.data),
  createRepository: (payload) => api.post("/devops/repositories", payload).then((res) => res.data),
  testRepository: (id) => api.post(`/devops/repositories/${id}/test`).then((res) => res.data),
  pipelines: () => api.get("/devops/pipelines").then((res) => res.data),
  createPipeline: (payload) => api.post("/devops/pipelines", payload).then((res) => res.data),
  triggerPipeline: (id) => api.post(`/devops/pipelines/${id}/trigger`).then((res) => res.data),
  builds: () => api.get("/devops/builds").then((res) => res.data),
  analyzeBuildLog: (id) => api.post(`/devops/builds/${id}/analyze-log`).then((res) => res.data),
};

export const executionApi = {
  environments: () => api.get("/execution/environments").then((res) => res.data),
  createEnvironment: (payload) => api.post("/execution/environments", payload).then((res) => res.data),
  suites: () => api.get("/execution/suites").then((res) => res.data),
  createSuite: (payload) => api.post("/execution/suites", payload).then((res) => res.data),
  plans: () => api.get("/execution/plans").then((res) => res.data),
  createPlan: (payload) => api.post("/execution/plans", payload).then((res) => res.data),
  runPlan: (id) => api.post(`/execution/plans/${id}/run`).then((res) => res.data),
  runs: () => api.get("/execution/runs").then((res) => res.data),
  runDetail: (id) => api.get(`/execution/runs/${id}`).then((res) => res.data),
  analyzeRun: (id) => api.post(`/execution/runs/${id}/ai-analysis`).then((res) => res.data),
};

export const enterpriseAiApi = {
  providers: () => api.get("/enterprise-ai/providers").then((res) => res.data),
  createProvider: (payload) => api.post("/enterprise-ai/providers", payload).then((res) => res.data),
  testProvider: (id) => api.post(`/enterprise-ai/providers/${id}/test`).then((res) => res.data),
  templates: () => api.get("/enterprise-ai/prompt-templates").then((res) => res.data),
  createTemplate: (payload) => api.post("/enterprise-ai/prompt-templates", payload).then((res) => res.data),
  invoke: (payload) => api.post("/enterprise-ai/invoke", payload).then((res) => res.data),
  invocations: () => api.get("/enterprise-ai/invocations").then((res) => res.data),
  usage: () => api.get("/enterprise-ai/usage").then((res) => res.data),
  audit: () => api.get("/enterprise-ai/audit").then((res) => res.data),
  fallbackPolicy: () => api.get("/enterprise-ai/fallback-policy").then((res) => res.data),
};

export const collabApi = {
  providers: () => api.get("/collab/providers").then((res) => res.data),
  channels: () => api.get("/collab/channels").then((res) => res.data),
  createChannel: (payload) => api.post("/collab/channels", payload).then((res) => res.data),
  testChannel: (id) => api.post(`/collab/channels/${id}/test`).then((res) => res.data),
  alertRules: () => api.get("/collab/alert-rules").then((res) => res.data),
  createAlertRule: (payload) => api.post("/collab/alert-rules", payload).then((res) => res.data),
  sendDailyReport: (payload) => api.post("/collab/daily-reports/send", payload).then((res) => res.data),
  approvals: () => api.get("/collab/approvals").then((res) => res.data),
  createApproval: (payload) => api.post("/collab/approvals", payload).then((res) => res.data),
  decideApproval: (id, decision) => api.put(`/collab/approvals/${id}/decision`, { decision }).then((res) => res.data),
  messages: () => api.get("/collab/messages").then((res) => res.data),
};

export const enterpriseWorkflowApi = {
  products: resourceApi("/products"),
  iterations: resourceApi("/iterations"),
  modules: resourceApi("/modules"),
  board: () => api.get("/workflow/board").then((res) => res.data),
  traceability: () => api.get("/workflow/traceability").then((res) => res.data),
  releaseGate: () => api.get("/workflow/release-gate").then((res) => res.data),
  createReleaseReport: () => api.post("/workflow/release-gate/report").then((res) => res.data),
  createReleaseApproval: () => api.post("/workflow/release-gate/approval").then((res) => res.data),
  sendReleaseNotification: () => api.post("/workflow/release-gate/notify").then((res) => res.data),
  requirementDetail: (id) => api.get(`/requirements/${id}/detail`).then((res) => res.data),
  transitionRequirement: (id, status) => api.post(`/requirements/${id}/transition`, { status }).then((res) => res.data),
  generateRequirementCases: (id) => api.post(`/requirements/${id}/generate-cases`).then((res) => res.data),
  createRequirementBug: (id, payload) => api.post(`/requirements/${id}/bugs`, payload).then((res) => res.data),
  bugDetail: (id) => api.get(`/bugs/${id}/detail`).then((res) => res.data),
  testCaseDetail: (id) => api.get(`/test-cases/${id}/detail`).then((res) => res.data),
  generateBugRegressionCase: (id) => api.post(`/bugs/${id}/generate-regression-case`).then((res) => res.data),
  runBugRegression: (id) => api.post(`/bugs/${id}/run-regression`).then((res) => res.data),
  reviewTestCase: (id, review_status) => api.post(`/test-cases/${id}/review`, { review_status }).then((res) => res.data),
  transitionBug: (id, status) => api.post(`/bugs/${id}/transition`, { status }).then((res) => res.data),
};
