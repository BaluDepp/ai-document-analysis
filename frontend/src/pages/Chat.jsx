import { useEffect, useRef, useState } from "react";
import { Link, Navigate, useNavigate, useParams } from "react-router-dom";
import Markdown from "../components/Markdown";
import { BookText, ChevronDown, Eraser, FileText, Globe, Loader2, MessageSquare, Send, Upload } from "lucide-react";
import api, { errMsg } from "../api/client";
import { Alert, Empty, Spinner } from "../components/ui";

const GENERAL_SUGGESTIONS = ["Explain this like I'm 12", "Quiz me on the main ideas, one question at a time", "What should I study first for an exam on this?", "Give me a real-world example of the main concept"];
const SUGGESTIONS = ["Summarize this document", "Generate 5 multiple-choice questions", "Give me interview questions on this topic", "Explain the main concept in simple English"];

function Sources({ sources }) {
  const [open, setOpen] = useState(false);
  if (!sources?.length) return null;
  return (
    <div className="mt-2">
      <button onClick={() => setOpen(!open)} className="flex items-center gap-1 text-xs font-semibold text-slate-500 hover:text-slate-800">
        <FileText size={12} /> Based on {sources.length} {sources.length === 1 ? "passage" : "passages"} <ChevronDown size={12} className={open ? "rotate-180" : ""} />
      </button>
      {open && <ul className="mt-2 space-y-2">{sources.map((s) => <li key={s.chunk} className="rounded-lg bg-slate-50 p-2.5 text-xs text-slate-600"><b>Passage {s.chunk}:</b> {s.excerpt}…</li>)}</ul>}
    </div>
  );
}

export default function Chat() {
  const { id } = useParams(); const navigate = useNavigate();
  const [docs, setDocs] = useState(null); const [messages, setMessages] = useState([]);
  const [text, setText] = useState(""); const [sending, setSending] = useState(false);
  const [loadingChat, setLoadingChat] = useState(false); const [error, setError] = useState("");
  const endRef = useRef();
  const [mode, setModeState] = useState(() => localStorage.getItem("chatMode") === "general" ? "general" : "document");
  const setMode = (m) => { setModeState(m); localStorage.setItem("chatMode", m); };

  useEffect(() => { api.get("/documents/").then((r) => setDocs(r.data.filter((d) => d.status === "processed"))).catch((e) => setError(errMsg(e))); }, []);

  useEffect(() => {
    if (!id) return;
    setLoadingChat(true); setMessages([]); setError("");
    api.get(`/chat/${id}/`).then((r) => setMessages(r.data.messages)).catch((e) => setError(errMsg(e))).finally(() => setLoadingChat(false));
  }, [id]);

  useEffect(() => { endRef.current?.scrollIntoView({ behavior: "smooth" }); }, [messages, sending]);

  if (!docs && !error) return <Spinner />;
  if (docs && docs.length === 0) return <div className="card"><Empty icon={MessageSquare} title="No documents to chat with" text="Upload and process a document first, then ask questions about it here."><Link to="/upload" className="btn btn-primary"><Upload size={16} /> Upload a document</Link></Empty></div>;
  if (docs && !id) return <Navigate to={`/chat/${docs[0].id}`} replace />;
  const current = docs?.find((d) => String(d.id) === id);

  const send = async (msg) => {
    msg = (msg ?? text).trim(); if (!msg || sending) return;
    setError(""); setText(""); setSending(true);
    setMessages((m) => [...m, { id: `tmp${Date.now()}`, role: "user", content: msg }]);
    try {
      const { data } = await api.post(`/chat/${id}/`, {
        message: msg, mode,
        client_time: new Date().toLocaleString("en-US", { dateStyle: "full", timeStyle: "long" }),
        timezone: Intl.DateTimeFormat().resolvedOptions().timeZone,
      });
      setMessages((m) => [...m.filter((x) => !String(x.id).startsWith("tmp")), data.user_message, data.assistant_message]);
    } catch (e) {
      setMessages((m) => m.filter((x) => !String(x.id).startsWith("tmp")));
      setText(msg); setError(errMsg(e));
    } finally { setSending(false); }
  };

  const clear = async () => {
    if (!window.confirm("Clear the chat history for this document?")) return;
    try { await api.delete(`/chat/${id}/`); setMessages([]); } catch (e) { setError(errMsg(e)); }
  };

  return (
    <div className="grid h-[calc(100vh-7.5rem)] gap-4 lg:grid-cols-[16rem_1fr] lg:h-[calc(100vh-5rem)]">
      <aside className="card hidden overflow-y-auto p-3 lg:block">
        <p className="px-2 pb-2 text-sm font-bold text-slate-900">Documents</p>
        {docs.map((d) => (
          <button key={d.id} onClick={() => navigate(`/chat/${d.id}`)} className={`mb-1 w-full truncate rounded-xl px-3 py-2.5 text-left text-sm font-semibold transition-colors ${String(d.id) === id ? "bg-brand-tint text-brand-dark" : "text-slate-600 hover:bg-slate-50"}`}>{d.title}</button>
        ))}
      </aside>

      <section className="card flex min-h-0 flex-col">
        <div className="flex items-center gap-3 border-b border-slate-100 px-4 py-3">
          <select className="input lg:hidden" value={id} onChange={(e) => navigate(`/chat/${e.target.value}`)} aria-label="Select document">
            {docs.map((d) => <option key={d.id} value={d.id}>{d.title}</option>)}
          </select>
          <div className="hidden min-w-0 flex-1 lg:block"><p className="truncate font-bold text-slate-900">{current?.title}</p><p className="text-xs text-slate-500">{mode === "document" ? "Answers come from this document only" : "Document first, general knowledge when needed"}</p></div>
          <Link to={`/documents/${id}`} className="btn btn-ghost hidden shrink-0 sm:inline-flex">Analysis</Link>
          <button className="btn btn-ghost shrink-0" onClick={clear} disabled={!messages.length} aria-label="Clear chat history"><Eraser size={16} /><span className="hidden sm:inline">Clear chat</span></button>
        </div>

        <div className="flex-1 space-y-5 overflow-y-auto px-4 py-5 sm:px-6">
          {loadingChat && <Spinner />}
          {!loadingChat && messages.length === 0 && (
            <div className="mx-auto max-w-md pt-8 text-center">
              <h2 className="text-xl font-extrabold text-slate-900">Ask anything about <span className="mark">{current?.title}</span></h2>
              <p className="mt-2 text-sm text-slate-500">{mode === "document" ? "If the answer isn't in your document, I'll say so instead of guessing." : "Ask about the document or anything else. I'll label what comes from general knowledge."}</p>
              <div className="mt-5 flex flex-wrap justify-center gap-2">
                {(mode === "document" ? SUGGESTIONS : GENERAL_SUGGESTIONS).map((s) => <button key={s} onClick={() => send(s)} className="rounded-full border border-slate-200 px-3.5 py-1.5 text-sm font-semibold text-slate-600 hover:border-brand hover:text-brand-dark">{s}</button>)}
              </div>
            </div>
          )}
          {messages.map((m) => (
            <div key={m.id} className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}>
              <div className={`max-w-[88%] rounded-2xl px-4 py-3 sm:max-w-[75%] ${m.role === "user" ? "bg-brand text-white" : "bg-slate-100 text-slate-800"}`}>
                {m.role === "user" ? <p className="whitespace-pre-wrap text-sm">{m.content}</p> : <><Markdown>{m.content}</Markdown><Sources sources={m.sources} /></>}
              </div>
            </div>
          ))}
          {sending && <div className="flex justify-start"><div className="flex items-center gap-2 rounded-2xl bg-slate-100 px-4 py-3 text-sm text-slate-500"><Loader2 size={16} className="animate-spin" /> Reading your document…</div></div>}
          <div ref={endRef} />
        </div>

        {error && <div className="px-4 pb-2"><Alert>{error}</Alert></div>}
        <div role="radiogroup" aria-label="Answer source" className="flex gap-2 border-t border-slate-100 px-3 pt-3 sm:px-4">
          {[["document", BookText, "Document only"], ["general", Globe, "Ask anything"]].map(([m, Icon, label]) => (
            <button key={m} type="button" role="radio" aria-checked={mode === m} onClick={() => setMode(m)}
              className={`flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-semibold transition-colors ${mode === m ? "border-brand bg-brand-tint text-brand-dark" : "border-slate-200 text-slate-500 hover:border-slate-300"}`}>
              <Icon size={13} /> {label}
            </button>
          ))}
        </div>
        <form onSubmit={(e) => { e.preventDefault(); send(); }} className="flex items-end gap-2 p-3 sm:p-4">
          <textarea rows={1} className="input max-h-40 resize-none" placeholder={mode === "document" ? "Ask about your document…" : "Ask anything…"} value={text} maxLength={2000}
            onChange={(e) => setText(e.target.value)} onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); send(); } }} />
          <button className="btn btn-primary h-[42px] shrink-0" disabled={sending || !text.trim()} aria-label="Send message"><Send size={16} /></button>
        </form>
      </section>
    </div>
  );
}
