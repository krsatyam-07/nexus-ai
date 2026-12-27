import { jsx as _jsx, jsxs as _jsxs } from "react/jsx-runtime";
import { Outlet, NavLink, useParams } from "react-router-dom";
export default function Layout() {
    return (_jsxs("div", { className: "min-h-screen bg-gray-950 text-gray-100 flex flex-col", children: [_jsxs("header", { className: "bg-gray-900 border-b border-gray-800 px-6 py-3 flex items-center gap-6", children: [_jsx("span", { className: "text-xl font-bold text-indigo-400", children: "NexusAI" }), _jsx("nav", { className: "flex gap-4 text-sm", children: _jsx(NavLink, { to: "/projects", className: ({ isActive }) => isActive ? "text-indigo-400 font-medium" : "text-gray-400 hover:text-gray-100", children: "Projects" }) })] }), _jsx("main", { className: "flex-1 p-6 max-w-6xl mx-auto w-full", children: _jsx(Outlet, {}) })] }));
}
//# sourceMappingURL=Layout.js.map