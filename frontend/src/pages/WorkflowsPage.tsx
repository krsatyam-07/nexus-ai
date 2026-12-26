import { useState } from "react";
import { useParams } from "react-router-dom";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import ReactMarkdown from "react-markdown";
import { workflowsApi } from "../services/api";

export default function WorkflowsPage() {
  const { projectId } = useParams<{ projectId: string }>();
  const qc = useQueryClient();
  const [request, setRequest] = useState("");
  const [selectedRun, setSelectedRun] = useState<any>(null);

  const { data: runs = [], isLoading } = useQuery({
    queryKey: ["workflows", projectId],
    queryFn: () => workflowsApi.list(projectId!),
    refetchInterval: 5000, // poll every 5s while runs are pending
  });

  const start = useMutation({
    mutationFn: () => workflowsApi.start(projectId!, request),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["workflows", projectId] });
      setRequest("");
    },
  });

  const statusColor: Record<string, string> = {
    pending: "bg-yellow-900 text-yellow-300",
    running: "bg-blue-900 text-blue-300",
    completed: "bg-green-900 text-green-300",
    failed: "bg-red-900 text-red-300",
  };

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">Multi-Agent Workflows</h1>

      {/* Start workflow */}
      <div className="bg-gray-900 rounded-xl p-4 border border-gray-800 space-y-3">
        <h2 className="font-semibold text-gray-300">Start New Analysis</h2>
        <textarea
          className="w-full bg-gray-800 rounded-lg px-3 py-2 text-sm outline-none focus:ring-2 focus:ring-indigo-500 min-h-[80px]"
          placeholder="Describe what you want the agents to analyze…&#10;e.g. Analyze these architecture documents, identify security risks, and generate a report."
          value={request}
          onChange={(e) => setRequest(e.target.value)}
        />
        <button
          onClick={() => start.mutate()}
          disabled={!request.trim() || start.isPending}
          className="bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 px-4 py-2 rounded-lg text-sm font-medium"
        >
          {start.isPending ? "Starting agents…" : "Run Agents"}
        </button>
        <p className="text-xs text-gray-500">
          Agents: Planner → Research → Analysis → Verification → Report
        </p>
      </div>

      {/* Runs list */}
      <div className="space-y-3">
        <h2 className="font-semibold text-gray-300">Workflow Runs</h2>
        {isLoading && <p className="text-gray-400 text-sm">Loading…</p>}
        {runs.map((run: any) => (
          <div
            key={run.id}
            className="bg-gray-900 border border-gray-800 rounded-xl p-4 space-y-2 cursor-pointer hover:border-indigo-700"
            onClick={() => setSelectedRun(run.id === selectedRun?.id ? null : run)}
          >
            <div className="flex items-center justify-between">
              <p className="text-sm font-medium line-clamp-1">{run.user_request}</p>
              <span className={`text-xs px-2 py-0.5 rounded-full ${statusColor[run.status] || ""}`}>
                {run.status}
              </span>
            </div>
            <p className="text-xs text-gray-500">
              {new Date(run.started_at).toLocaleString()}
            </p>

            {/* Expanded report view */}
            {selectedRun?.id === run.id && run.status === "completed" && (
              <div className="mt-3 bg-gray-800 rounded-lg p-4 text-sm text-gray-200 prose prose-invert max-w-none">
                <ReactMarkdown>
                  {run.state_snapshot?.final_report?.markdown || "Report content loading…"}
                </ReactMarkdown>
              </div>
            )}
            {selectedRun?.id === run.id && run.status === "failed" && (
              <div className="mt-3 bg-red-950 rounded-lg p-3 text-sm text-red-300">
                {run.error_message || "Unknown error"}
              </div>
            )}
          </div>
        ))}
        {!isLoading && runs.length === 0 && (
          <p className="text-gray-500 text-sm">No workflow runs yet.</p>
        )}
      </div>
    </div>
  );
}
