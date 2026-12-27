import { jsx as _jsx, jsxs as _jsxs } from "react/jsx-runtime";
import { useState, useRef, useEffect } from "react";
import { useParams } from "react-router-dom";
import ReactMarkdown from "react-markdown";
import { chatApi } from "../services/api";
export default function ChatPage() {
    const { projectId } = useParams();
    const [messages, setMessages] = useState([]);
    const [input, setInput] = useState("");
    const [loading, setLoading] = useState(false);
    const [conversationId, setConversationId] = useState();
    const bottomRef = useRef(null);
    useEffect(() => {
        bottomRef.current?.scrollIntoView({ behavior: "smooth" });
    }, [messages]);
    const send = async () => {
        if (!input.trim() || loading)
            return;
        const userMsg = input.trim();
        setInput("");
        setMessages((prev) => [...prev, { role: "user", content: userMsg }]);
        setLoading(true);
        try {
            const res = await chatApi.send(userMsg, conversationId, projectId);
            setConversationId(res.conversation_id);
            setMessages((prev) => [...prev, { role: "assistant", content: res.content }]);
        }
        catch {
            setMessages((prev) => [
                ...prev,
                { role: "assistant", content: "Error: could not reach the backend." },
            ]);
        }
        finally {
            setLoading(false);
        }
    };
    return (_jsxs("div", { className: "flex flex-col h-[80vh]", children: [_jsx("h1", { className: "text-xl font-bold mb-4", children: "Chat" }), _jsxs("div", { className: "flex-1 overflow-y-auto space-y-4 mb-4 pr-2", children: [messages.length === 0 && (_jsx("p", { className: "text-gray-500 text-sm", children: "Start a conversation\u2026" })), messages.map((m, i) => (_jsx("div", { className: `flex ${m.role === "user" ? "justify-end" : "justify-start"}`, children: _jsx("div", { className: `max-w-2xl rounded-xl px-4 py-3 text-sm ${m.role === "user"
                                ? "bg-indigo-700 text-white"
                                : "bg-gray-800 text-gray-100"}`, children: _jsx(ReactMarkdown, { children: m.content }) }) }, i))), loading && (_jsx("div", { className: "flex justify-start", children: _jsx("div", { className: "bg-gray-800 rounded-xl px-4 py-3 text-sm text-gray-400 animate-pulse", children: "Thinking\u2026" }) })), _jsx("div", { ref: bottomRef })] }), _jsxs("div", { className: "flex gap-2", children: [_jsx("input", { className: "flex-1 bg-gray-800 rounded-xl px-4 py-3 text-sm outline-none focus:ring-2 focus:ring-indigo-500", placeholder: "Ask anything\u2026", value: input, onChange: (e) => setInput(e.target.value), onKeyDown: (e) => e.key === "Enter" && !e.shiftKey && send() }), _jsx("button", { onClick: send, disabled: loading || !input.trim(), className: "bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 px-5 py-3 rounded-xl text-sm font-medium", children: "Send" })] })] }));
}
//# sourceMappingURL=ChatPage.js.map