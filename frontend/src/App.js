import { jsx as _jsx, jsxs as _jsxs } from "react/jsx-runtime";
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import ChatPage from "./pages/ChatPage";
import DocumentsPage from "./pages/DocumentsPage";
import WorkflowsPage from "./pages/WorkflowsPage";
import ProjectsPage from "./pages/ProjectsPage";
import Layout from "./components/Layout";
export default function App() {
    return (_jsx(BrowserRouter, { children: _jsx(Routes, { children: _jsxs(Route, { path: "/", element: _jsx(Layout, {}), children: [_jsx(Route, { index: true, element: _jsx(Navigate, { to: "/projects", replace: true }) }), _jsx(Route, { path: "projects", element: _jsx(ProjectsPage, {}) }), _jsx(Route, { path: "projects/:projectId/chat", element: _jsx(ChatPage, {}) }), _jsx(Route, { path: "projects/:projectId/documents", element: _jsx(DocumentsPage, {}) }), _jsx(Route, { path: "projects/:projectId/workflows", element: _jsx(WorkflowsPage, {}) })] }) }) }));
}
//# sourceMappingURL=App.js.map