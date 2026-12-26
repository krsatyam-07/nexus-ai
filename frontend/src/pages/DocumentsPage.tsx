import { useRef, useState } from "react";
import { useParams } from "react-router-dom";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { ragApi } from "../services/api";

export default function DocumentsPage() {
  const { projectId } = useParams<{ projectId: string }>();
  const qc = useQueryClient();
  const fileRef = useRef<HTMLInputElement>(null);
  const [query, setQuery] = useState("");
  const [answer, setAnswer] = useState<string | null>(null);
  const [queryLoading, setQueryLoading] = useState(false);

  const { data: docs = [], isLoading } = useQuery({
    queryKey: ["documents", projectId],
    queryFn: () => ragApi.listDocuments(projectId!),
  });

  const upload = useMutation({
    mutationFn: (file: File) => ragApi.uploadDocument(projectId!, file),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["documents", projectId] }),
  });

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) upload.mutate(file);
  };

  const handleQuery = async () => {
    if (!query.trim()) return;
    setQueryLoading(true);
    try {
      const res = await ragApi.query(query, projectId!);
      setAnswer(res.answer);
    } finally {
      setQueryLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">Knowledge Base</h1>

      {/* Upload */}
      <div className="bg-gray-900 rounded-xl p-4 border border-gray-800 space-y-3">
        <h2 className="font-semibold text-gray-300">Upload Document</h2>
        <p className="text-xs text-gray-500">Supported: PDF, DOCX, TXT — max 50 MB</p>
        <input ref={fileRef} type="file" accept=".pdf,.docx,.txt" onChange={handleFileChange} className="hidden" />
        <button
          onClick={() => fileRef.current?.click()}
          disabled={upload.isPending}
          className="bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 px-4 py-2 rounded-lg text-sm font-medium"
        >
          {upload.isPending ? "Uploading…" : "Choose File"}
        </button>
      </div>

      {/* Document list */}
      <div className="space-y-2">
        <h2 className="font-semibold text-gray-300">Documents ({docs.length})</h2>
        {isLoading && <p className="text-gray-400 text-sm">Loading…</p>}
        {docs.map((d: any) => (
          <div key={d.id} className="bg-gray-900 border border-gray-800 rounded-xl px-4 py-3 flex items-center justify-between">
            <div>
              <p className="text-sm font-medium">{d.filename}</p>
              <p className="text-xs text-gray-500">
                {d.status} · {d.chunk_count} chunks · {(d.file_size_bytes / 1024).toFixed(1)} KB
              </p>
            </div>
            <span
              className={`text-xs px-2 py-0.5 rounded-full ${
                d.status === "completed"
                  ? "bg-green-900 text-green-300"
                  : d.status === "failed"
                  ? "bg-red-900 text-red-300"
                  : "bg-yellow-900 text-yellow-300"
              }`}
            >
              {d.status}
            </span>
          </div>
        ))}
        {!isLoading && docs.length === 0 && (
          <p className="text-gray-500 text-sm">No documents yet.</p>
        )}
      </div>

      {/* RAG Query */}
      <div className="bg-gray-900 rounded-xl p-4 border border-gray-800 space-y-3">
        <h2 className="font-semibold text-gray-300">Ask the Knowledge Base</h2>
        <div className="flex gap-2">
          <input
            className="flex-1 bg-gray-800 rounded-lg px-3 py-2 text-sm outline-none focus:ring-2 focus:ring-indigo-500"
            placeholder="Ask a question about your documents…"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && handleQuery()}
          />
          <button
            onClick={handleQuery}
            disabled={queryLoading || !query.trim()}
            className="bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 px-4 py-2 rounded-lg text-sm font-medium"
          >
            {queryLoading ? "Searching…" : "Ask"}
          </button>
        </div>
        {answer && (
          <div className="bg-gray-800 rounded-lg p-4 text-sm text-gray-200 whitespace-pre-wrap">{answer}</div>
        )}
      </div>
    </div>
  );
}
