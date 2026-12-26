import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import ChatPage from "./pages/ChatPage";
import DocumentsPage from "./pages/DocumentsPage";
import WorkflowsPage from "./pages/WorkflowsPage";
import ProjectsPage from "./pages/ProjectsPage";
import Layout from "./components/Layout";

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Layout />}>
          <Route index element={<Navigate to="/projects" replace />} />
          <Route path="projects" element={<ProjectsPage />} />
          <Route path="projects/:projectId/chat" element={<ChatPage />} />
          <Route path="projects/:projectId/documents" element={<DocumentsPage />} />
          <Route path="projects/:projectId/workflows" element={<WorkflowsPage />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}
