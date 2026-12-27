import { jsx as _jsx, jsxs as _jsxs } from "react/jsx-runtime";
import { useState } from "react";
import { useParams } from "react-router-dom";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import ReactMarkdown from "react-markdown";
import { workflowsApi } from "../services/api";
export default function WorkflowsPage() {
    const { projectId } = useParams();
    const qc = useQueryClient();
    const [request, setRequest] = useState("");
    const [selectedRun, setSelectedRun] = useState(null);
    const { data: runs = [], isLoading } = useQuery({
        queryKey: ["workflows", projectId],
        queryFn: () => workflowsApi.list(projectId),
        refetchInterval: 5000, // poll every 5s while runs are pending
    });
    const start = useMutation({
        mutationFn: () => workflowsApi.start(projectId, request),
        onSuccess: () => {
            qc.invalidateQueries({ queryKey: ["workflows", projectId] });
            setRequest("");
        },
    });
    const statusColor = {
        pending: "bg-yellow-900 text-yellow-300",
        running: "bg-blue-900 text-blue-300",
        completed: "bg-green-900 text-green-300",
        failed: "bg-red-900 text-red-300",
    };
    return (_jsxs("div", { className: "space-y-6", children: [_jsx("h1", { className: "text-2xl font-bold", children: "Multi-Agent Workflows" }), _jsxs("div", { className: "bg-gray-900 rounded-xl p-4 border border-gray-800 space-y-3", children: [_jsx("h2", { className: "font-semibold text-gray-300", children: "Start New Analysis" }), _jsx("textarea", { className: "w-full bg-gray-800 rounded-lg px-3 py-2 text-sm outline-none focus:ring-2 focus:ring-indigo-500 min-h-[80px]", placeholder: "Describe what you want the agents to analyze\u2026\ne.g. Analyze these architecture documents, identify security risks, and generate a report.", value: request, onChange: (e) => setRequest(e.target.value) }), _jsx("button", { onClick: () => start.mutate(), disabled: !request.trim() || start.isPending, className: "bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 px-4 py-2 rounded-lg text-sm font-medium", children: start.isPending ? "Starting agents…" : "Run Agents" }), _jsx("p", { className: "text-xs text-gray-500", children: "Agents: Planner \u2192 Research \u2192 Analysis \u2192 Verification \u2192 Report" })] }), _jsxs("div", { className: "space-y-3", children: [_jsx("h2", { className: "font-semibold text-gray-300", children: "Workflow Runs" }), isLoading && _jsx("p", { className: "text-gray-400 text-sm", children: "Loading\u2026" }), runs.map((run) => (_jsxs("div", { className: "bg-gray-900 border border-gray-800 rounded-xl p-4 space-y-2 cursor-pointer hover:border-indigo-700", onClick: () => setSelectedRun(run.id === selectedRun?.id ? null : run), children: [_jsxs("div", { className: "flex items-center justify-between", children: [_jsx("p", { className: "text-sm font-medium line-clamp-1", children: run.user_request }), _jsx("span", { className: `text-xs px-2 py-0.5 rounded-full ${statusColor[run.status] || ""}`, children: run.status })] }), _jsx("p", { className: "text-xs text-gray-500", children: new Date(run.started_at).toLocaleString() }), selectedRun?.id === run.id && run.status === "completed" && (_jsx("div", { className: "mt-3 bg-gray-800 rounded-lg p-4 text-sm text-gray-200 prose prose-invert max-w-none", children: _jsx(ReactMarkdown, { children: run.state_snapshot?.final_report?.markdown || "Report content loading…" }) })), selectedRun?.id === run.id && run.status === "failed" && (_jsx("div", { className: "mt-3 bg-red-950 rounded-lg p-3 text-sm text-red-300", children: run.error_message || "Unknown error" }))] }, run.id))), !isLoading && runs.length === 0 && (_jsx("p", { className: "text-gray-500 text-sm", children: "No workflow runs yet." }))] })] }));
}
//# sourceMappingURL=WorkflowsPage.js.map