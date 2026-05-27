import { Navigate, Route, Routes, useLocation } from "react-router-dom";
import { AuthProvider, useAuth } from "./context/AuthContext.jsx";
import AppLayout from "./components/AppLayout.jsx";
import LoginPage from "./pages/LoginPage.jsx";
import DashboardPage from "./pages/DashboardPage.jsx";
import ResourcePage from "./pages/ResourcePage.jsx";
import AutomationPage from "./pages/AutomationPage.jsx";
import AssistantPage from "./pages/AssistantPage.jsx";
import ReportsPage from "./pages/ReportsPage.jsx";
import PhaseTwoPage from "./pages/PhaseTwoPage.jsx";
import ProfilePage from "./pages/ProfilePage.jsx";
import OrganizationPage from "./pages/OrganizationPage.jsx";
import WorkToolsPage from "./pages/WorkToolsPage.jsx";
import DevOpsPage from "./pages/DevOpsPage.jsx";
import ExecutionCenterPage from "./pages/ExecutionCenterPage.jsx";
import EnterpriseAIPage from "./pages/EnterpriseAIPage.jsx";
import CollaborationPage from "./pages/CollaborationPage.jsx";
import ProductIterationPage from "./pages/ProductIterationPage.jsx";
import WorkflowBoardPage from "./pages/WorkflowBoardPage.jsx";
import TraceabilityPage from "./pages/TraceabilityPage.jsx";
import IterationQualityPage from "./pages/IterationQualityPage.jsx";
import FutureFeaturesPage from "./pages/FutureFeaturesPage.jsx";
import LandingPage from "./pages/LandingPage.jsx";
import BackendWorkbenchPage from "./pages/BackendWorkbenchPage.jsx";
const legacyAppPaths = new Set([
  "/dashboard",
  "/backend-workbench",
  "/projects",
  "/products",
  "/workflow",
  "/traceability",
  "/iteration-quality",
  "/requirements",
  "/test-cases",
  "/bugs",
  "/automation",
  "/assistant",
  "/reports",
  "/organization",
  "/work-tools",
  "/devops",
  "/execution",
  "/enterprise-ai",
  "/collaboration",
  "/phase-two",
  "/profile",
  "/future-features",
]);

function ProtectedRoute({ children }) {
  const { user, loading } = useAuth();
  if (loading) {
    return <div className="flex min-h-screen items-center justify-center text-slate-300">Loading 灵测AI...</div>;
  }
  return user ? children : <Navigate to="/login" replace />;
}

function LegacyAppRedirect() {
  const location = useLocation();
  if (legacyAppPaths.has(location.pathname)) {
    return <Navigate to={`/app${location.pathname}`} replace />;
  }
  return <Navigate to="/" replace />;
}
export default function App() {
  return (
    <AuthProvider>
      <Routes>
        <Route path="/" element={<LandingPage />} />
        <Route path="/login" element={<LoginPage />} />
        <Route
          path="/app"
          element={
            <ProtectedRoute>
              <AppLayout />
            </ProtectedRoute>
          }
        >
          <Route index element={<Navigate to="/app/dashboard" replace />} />
          <Route path="dashboard" element={<DashboardPage />} />
          <Route path="backend-workbench" element={<BackendWorkbenchPage />} />
          <Route path="projects" element={<ResourcePage type="projects" />} />
          <Route path="products" element={<ProductIterationPage />} />
          <Route path="workflow" element={<WorkflowBoardPage />} />
          <Route path="traceability" element={<TraceabilityPage />} />
          <Route path="iteration-quality" element={<IterationQualityPage />} />
          <Route path="requirements" element={<ResourcePage type="requirements" />} />
          <Route path="test-cases" element={<ResourcePage type="testCases" />} />
          <Route path="bugs" element={<ResourcePage type="bugs" />} />
          <Route path="automation" element={<AutomationPage />} />
          <Route path="assistant" element={<AssistantPage />} />
          <Route path="reports" element={<ReportsPage />} />
          <Route path="organization" element={<OrganizationPage />} />
          <Route path="work-tools" element={<WorkToolsPage />} />
          <Route path="devops" element={<DevOpsPage />} />
          <Route path="execution" element={<ExecutionCenterPage />} />
          <Route path="enterprise-ai" element={<EnterpriseAIPage />} />
          <Route path="collaboration" element={<CollaborationPage />} />
          <Route path="phase-two" element={<PhaseTwoPage />} />
          <Route path="profile" element={<ProfilePage />} />
          <Route path="future-features" element={<FutureFeaturesPage />} />
        </Route>
        <Route path="*" element={<LegacyAppRedirect />} />
      </Routes>
    </AuthProvider>
  );
}
