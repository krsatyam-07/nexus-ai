import { jsx as _jsx, jsxs as _jsxs } from "react/jsx-runtime";
import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { useNavigate } from "react-router-dom";
import { projectsApi } from "../services/api";
export default function ProjectsPage() {
    const navigate = useNavigate();
    const qc = useQueryClient();
    const [name, setName] = useState("");
    const [desc, setDesc] = useState("");
    const { data: projects = [], isLoading } = useQuery({
        queryKey: ["projects"],
        queryFn: projectsApi.list,
    });
    const create = useMutation({
        mutationFn: () => projectsApi.create(name, desc),
        onSuccess: () => {
            qc.invalidateQueries({ queryKey: ["projects"] });
            setName("");
            setDesc("");
        },
    });
    if (isLoading)
        return _jsx("p", { className: "text-gray-400", children: "Loading projects\u2026" });
    return (_jsxs("div", { className: "space-y-6", children: [_jsx("h1", { className: "text-2xl font-bold", children: "Projects" }), _jsxs("div", { className: "bg-gray-900 rounded-xl p-4 space-y-3 border border-gray-800", children: [_jsx("h2", { className: "font-semibold text-gray-300", children: "New Project" }), _jsx("input", { className: "w-full bg-gray-800 rounded-lg px-3 py-2 text-sm outline-none focus:ring-2 focus:ring-indigo-500", placeholder: "Project name", value: name, onChange: (e) => setName(e.target.value) }), _jsx("input", { className: "w-full bg-gray-800 rounded-lg px-3 py-2 text-sm outline-none focus:ring-2 focus:ring-indigo-500", placeholder: "Description (optional)", value: desc, onChange: (e) => setDesc(e.target.value) }), _jsx("button", { onClick: () => create.mutate(), disabled: !name.trim() || create.isPending, className: "bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 px-4 py-2 rounded-lg text-sm font-medium", children: create.isPending ? "Creating…" : "Create Project" })] }), _jsx("div", { className: "grid gap-4 sm:grid-cols-2 lg:grid-cols-3", children: projects.map((p) => (_jsxs("div", { className: "bg-gray-900 border border-gray-800 rounded-xl p-4 space-y-3 hover:border-indigo-700 transition-colors", children: [_jsx("h3", { className: "font-semibold", children: p.name }), _jsx("p", { className: "text-sm text-gray-400", children: p.description || "No description" }), _jsxs("div", { className: "flex gap-2 text-xs", children: [_jsx("button", { onClick: () => navigate(`/projects/${p.id}/chat`), className: "bg-indigo-700 hover:bg-indigo-600 px-3 py-1 rounded-lg", children: "Chat" }), _jsx("button", { onClick: () => navigate(`/projects/${p.id}/documents`), className: "bg-gray-700 hover:bg-gray-600 px-3 py-1 rounded-lg", children: "Documents" }), _jsx("button", { onClick: () => navigate(`/projects/${p.id}/workflows`), className: "bg-gray-700 hover:bg-gray-600 px-3 py-1 rounded-lg", children: "Agents" })] })] }, p.id))) }), projects.length === 0 && (_jsx("p", { className: "text-gray-500 text-sm", children: "No projects yet. Create one above." }))] }));
}
//# sourceMappingURL=ProjectsPage.js.map