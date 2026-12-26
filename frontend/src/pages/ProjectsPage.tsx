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

  if (isLoading) return <p className="text-gray-400">Loading projects…</p>;

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">Projects</h1>

      {/* Create form */}
      <div className="bg-gray-900 rounded-xl p-4 space-y-3 border border-gray-800">
        <h2 className="font-semibold text-gray-300">New Project</h2>
        <input
          className="w-full bg-gray-800 rounded-lg px-3 py-2 text-sm outline-none focus:ring-2 focus:ring-indigo-500"
          placeholder="Project name"
          value={name}
          onChange={(e) => setName(e.target.value)}
        />
        <input
          className="w-full bg-gray-800 rounded-lg px-3 py-2 text-sm outline-none focus:ring-2 focus:ring-indigo-500"
          placeholder="Description (optional)"
          value={desc}
          onChange={(e) => setDesc(e.target.value)}
        />
        <button
          onClick={() => create.mutate()}
          disabled={!name.trim() || create.isPending}
          className="bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 px-4 py-2 rounded-lg text-sm font-medium"
        >
          {create.isPending ? "Creating…" : "Create Project"}
        </button>
      </div>

      {/* Project list */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {projects.map((p: any) => (
          <div
            key={p.id}
            className="bg-gray-900 border border-gray-800 rounded-xl p-4 space-y-3 hover:border-indigo-700 transition-colors"
          >
            <h3 className="font-semibold">{p.name}</h3>
            <p className="text-sm text-gray-400">{p.description || "No description"}</p>
            <div className="flex gap-2 text-xs">
              <button
                onClick={() => navigate(`/projects/${p.id}/chat`)}
                className="bg-indigo-700 hover:bg-indigo-600 px-3 py-1 rounded-lg"
              >
                Chat
              </button>
              <button
                onClick={() => navigate(`/projects/${p.id}/documents`)}
                className="bg-gray-700 hover:bg-gray-600 px-3 py-1 rounded-lg"
              >
                Documents
              </button>
              <button
                onClick={() => navigate(`/projects/${p.id}/workflows`)}
                className="bg-gray-700 hover:bg-gray-600 px-3 py-1 rounded-lg"
              >
                Agents
              </button>
            </div>
          </div>
        ))}
      </div>

      {projects.length === 0 && (
        <p className="text-gray-500 text-sm">No projects yet. Create one above.</p>
      )}
    </div>
  );
}
