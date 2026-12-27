import { jsx as _jsx, jsxs as _jsxs } from "react/jsx-runtime";
import { useRef, useState } from "react";
import { useParams } from "react-router-dom";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { ragApi } from "../services/api";
export default function DocumentsPage() {
    const { projectId } = useParams();
    const qc = useQueryClient();
    const fileRef = useRef(null);
    const [query, setQuery] = useState("");
    const [answer, setAnswer] = useState(null);
    const [queryLoading, setQueryLoading] = useState(false);
    const { data: docs = [], isLoading } = useQuery({
        queryKey: ["documents", projectId],
        queryFn: () => ragApi.listDocuments(projectId),
    });
    const upload = useMutation({
        mutationFn: (file) => ragApi.uploadDocument(projectId, file),
        onSuccess: () => qc.invalidateQueries({ queryKey: ["documents", projectId] }),
    });
    const handleFileChange = (e) => {
        const file = e.target.files?.[0];
        if (file)
            upload.mutate(file);
    };
    const handleQuery = async () => {
        if (!query.trim())
            return;
        setQueryLoading(true);
        try {
            const res = await ragApi.query(query, projectId);
            setAnswer(res.answer);
        }
        finally {
            setQueryLoading(false);
        }
    };
    return (_jsxs("div", { className: "space-y-6", children: [_jsx("h1", { className: "text-2xl font-bold", children: "Knowledge Base" }), _jsxs("div", { className: "bg-gray-900 rounded-xl p-4 border border-gray-800 space-y-3", children: [_jsx("h2", { className: "font-semibold text-gray-300", children: "Upload Document" }), _jsx("p", { className: "text-xs text-gray-500", children: "Supported: PDF, DOCX, TXT \u2014 max 50 MB" }), _jsx("input", { ref: fileRef, type: "file", accept: ".pdf,.docx,.txt", onChange: handleFileChange, className: "hidden" }), _jsx("button", { onClick: () => fileRef.current?.click(), disabled: upload.isPending, className: "bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 px-4 py-2 rounded-lg text-sm font-medium", children: upload.isPending ? "Uploading…" : "Choose File" })] }), _jsxs("div", { className: "space-y-2", children: [_jsxs("h2", { className: "font-semibold text-gray-300", children: ["Documents (", docs.length, ")"] }), isLoading && _jsx("p", { className: "text-gray-400 text-sm", children: "Loading\u2026" }), docs.map((d) => (_jsxs("div", { className: "bg-gray-900 border border-gray-800 rounded-xl px-4 py-3 flex items-center justify-between", children: [_jsxs("div", { children: [_jsx("p", { className: "text-sm font-medium", children: d.filename }), _jsxs("p", { className: "text-xs text-gray-500", children: [d.status, " \u00B7 ", d.chunk_count, " chunks \u00B7 ", (d.file_size_bytes / 1024).toFixed(1), " KB"] })] }), _jsx("span", { className: `text-xs px-2 py-0.5 rounded-full ${d.status === "completed"
                                    ? "bg-green-900 text-green-300"
                                    : d.status === "failed"
                                        ? "bg-red-900 text-red-300"
                                        : "bg-yellow-900 text-yellow-300"}`, children: d.status })] }, d.id))), !isLoading && docs.length === 0 && (_jsx("p", { className: "text-gray-500 text-sm", children: "No documents yet." }))] }), _jsxs("div", { className: "bg-gray-900 rounded-xl p-4 border border-gray-800 space-y-3", children: [_jsx("h2", { className: "font-semibold text-gray-300", children: "Ask the Knowledge Base" }), _jsxs("div", { className: "flex gap-2", children: [_jsx("input", { className: "flex-1 bg-gray-800 rounded-lg px-3 py-2 text-sm outline-none focus:ring-2 focus:ring-indigo-500", placeholder: "Ask a question about your documents\u2026", value: query, onChange: (e) => setQuery(e.target.value), onKeyDown: (e) => e.key === "Enter" && handleQuery() }), _jsx("button", { onClick: handleQuery, disabled: queryLoading || !query.trim(), className: "bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 px-4 py-2 rounded-lg text-sm font-medium", children: queryLoading ? "Searching…" : "Ask" })] }), answer && (_jsx("div", { className: "bg-gray-800 rounded-lg p-4 text-sm text-gray-200 whitespace-pre-wrap", children: answer }))] })] }));
}
//# sourceMappingURL=DocumentsPage.js.map