import { Outlet, NavLink, useParams } from "react-router-dom";

export default function Layout() {
  return (
    <div className="min-h-screen bg-gray-950 text-gray-100 flex flex-col">
      {/* Top Nav */}
      <header className="bg-gray-900 border-b border-gray-800 px-6 py-3 flex items-center gap-6">
        <span className="text-xl font-bold text-indigo-400">NexusAI</span>
        <nav className="flex gap-4 text-sm">
          <NavLink
            to="/projects"
            className={({ isActive }) =>
              isActive ? "text-indigo-400 font-medium" : "text-gray-400 hover:text-gray-100"
            }
          >
            Projects
          </NavLink>
        </nav>
      </header>

      {/* Main content */}
      <main className="flex-1 p-6 max-w-6xl mx-auto w-full">
        <Outlet />
      </main>
    </div>
  );
}
