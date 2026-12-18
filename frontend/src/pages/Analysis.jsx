import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import Markdown from "../components/Markdown";
import { BookOpen, CheckCircle2, ChevronDown, GraduationCap, HelpCircle, ListChecks, Lightbulb, Loader2, MessageSquare, RefreshCw, Sparkles, Tags, XCircle } from "lucide-react";
import api, { errMsg } from "../api/client";
import { Alert, PageHeader, Spinner, StatusBadge } from "../components/ui";

const TABS = [
  { id: "summary", label: "Summary", icon: BookOpen },
  { id: "topics", label: "Topics", icon: Tags },
  { id: "points", label: "Key points", icon: ListChecks },
  { id: "questions", label: "Study questions", icon: HelpCircle },
  { id: "mcq", label: "Multiple choice", icon: GraduationCap },
  { id: "explain", label: "Explain a topic", icon: Lightbulb },
];

function Summary({ a }) {
  return <div className="reading mx-auto max-w-2xl space-y-4 text-slate-800">{a.summary.split(/\n{2,}/).map((p, i) => <p key={i}>{p}</p>)}</div>;
}

function Topics({ a, onExplain }) {
  return (
    <div className="grid gap-4 sm:grid-cols-2">
      {a.topics.map((t) => (
        <div key={t.name} className="flex flex-col rounded-xl border border-slate-200 p-4">
          <h3 className="font-bold text-slate-900"><span className="mark">{t.name}</span></h3>
          <p className="mt-1.5 flex-1 text-sm text-slate-600">{t.description}</p>
          <button onClick={() => onExplain(t.name)} className="mt-3 self-start text-sm font-semibold text-brand hover:underline">Explain this topic</button>
        </div>
      ))}
    </div>
  );
}

const KeyPoints = ({ a }) => (
  <ul className="mx-auto max-w-2xl space-y-3">
    {a.key_points.map((p, i) => (
      <li key={i} className="flex gap-3"><CheckCircle2 size={20} className="mt-0.5 shrink-0 text-brand" /><span className="reading text-[1rem]">{p}</span></li>
    ))}
  </ul>
);

function Questions({ a }) {
  const [open, setOpen] = useState({});
  return (
    <div className="mx-auto max-w-2xl space-y-3">
      {a.study_questions.map((q) => (
        <div key={q.id} className="rounded-xl border border-slate-200">
          <button className="flex w-full items-start justify-between gap-3 p-4 text-left" onClick={() => setOpen((o) => ({ ...o, [q.id]: !o[q.id] }))} aria-expanded={!!open[q.id]}>
            <span className="font-semibold text-slate-900">{q.question}</span>
            <ChevronDown size={18} className={`mt-1 shrink-0 text-slate-400 transition-transform ${open[q.id] ? "rotate-180" : ""}`} />
          </button>
          {open[q.id] && <div className="reading border-t border-slate-100 bg-slate-50 p-4 text-slate-700">{q.answer}</div>}
        </div>
      ))}
    </div>
  );
}

function MCQs({ a }) {
  const [picked, setPicked] = useState({});
  const answered = Object.keys(picked).length;
  const score = a.mcqs.filter((q) => picked[q.id] === q.correct).length;
  if (!a.mcqs.length) return <p className="text-center text-slate-500">No multiple-choice questions were generated. Try re-running the analysis.</p>;
  return (
    <div className="mx-auto max-w-2xl space-y-5">
      <div className="flex items-center justify-between rounded-xl bg-brand-tint px-4 py-3 text-sm font-semibold text-brand-dark">
        <span>{answered} of {a.mcqs.length} answered</span><span>Score: {score}/{answered}</span>
      </div>
      {a.mcqs.map((q, qi) => (
        <div key={q.id} className="rounded-xl border border-slate-200 p-4">
          <p className="mb-3 font-semibold text-slate-900">{qi + 1}. {q.question}</p>
          <div className="space-y-2">
            {q.options.map((opt, i) => {
              const letter = "ABCD"[i]; const chosen = picked[q.id]; const done = !!chosen;
              const style = !done ? "border-slate-200 hover:border-brand hover:bg-brand-tint/50"
                : letter === q.correct ? "border-emerald-400 bg-emerald-50"
                : letter === chosen ? "border-rose-300 bg-rose-50" : "border-slate-200 opacity-60";
              return (
                <button key={letter} disabled={done} onClick={() => setPicked((p) => ({ ...p, [q.id]: letter }))}
                  className={`flex w-full items-start gap-3 rounded-xl border px-3.5 py-2.5 text-left text-sm transition-colors ${style}`}>
                  <span className="mt-px grid h-6 w-6 shrink-0 place-items-center rounded-md bg-white text-xs font-bold text-slate-600 shadow-sm">{letter}</span>
                  <span className="flex-1">{opt}</span>
                  {done && letter === q.correct && <CheckCircle2 size={18} className="text-emerald-600" />}
                  {done && letter === chosen && letter !== q.correct && <XCircle size={18} className="text-rose-500" />}
                </button>
              );
            })}
          </div>
          {picked[q.id] && <p className="mt-3 rounded-lg bg-slate-50 p-3 text-sm text-slate-700"><b>{picked[q.id] === q.correct ? "Correct. " : `Correct answer: ${q.correct}. `}</b>{q.explanation}</p>}
        </div>
      ))}
    </div>
  );
}

function Explain({ docId, topics, initial }) {
  const [topic, setTopic] = useState(""); const [results, setResults] = useState({});
  const [busy, setBusy] = useState(false); const [error, setError] = useState(""); const [current, setCurrent] = useState("");

  const run = useCallback(async (t) => {
    t = t.trim(); if (!t) return;
    setError(""); setCurrent(t);
    if (results[t.toLowerCase()]) return;
    setBusy(true);
    try {
      const { data } = await api.post(`/documents/${docId}/explain/`, { topic: t });
      setResults((r) => ({ ...r, [t.toLowerCase()]: data.explanation }));
    } catch (e) { setError(errMsg(e)); } finally { setBusy(false); }
  }, [docId, results]);

  useEffect(() => { if (initial) { setTopic(initial); run(initial); } /* eslint-disable-next-line */ }, [initial]);

  return (
    <div className="mx-auto max-w-2xl">
      <form onSubmit={(e) => { e.preventDefault(); run(topic); }} className="flex gap-2">
        <input className="input" placeholder="Type a topic, or pick one below" value={topic} onChange={(e) => setTopic(e.target.value)} maxLength={200} />
        <button className="btn btn-primary shrink-0" disabled={busy || !topic.trim()}>{busy ? <Loader2 size={16} className="animate-spin" /> : <Lightbulb size={16} />} Explain</button>
      </form>
      <div className="mt-3 flex flex-wrap gap-2">
        {topics.map((t) => <button key={t.name} onClick={() => { setTopic(t.name); run(t.name); }} className={`rounded-full border px-3 py-1 text-sm font-semibold transition-colors ${current === t.name ? "border-brand bg-brand-tint text-brand-dark" : "border-slate-200 text-slate-600 hover:border-brand"}`}>{t.name}</button>)}
      </div>
      {error && <div className="mt-4"><Alert>{error}</Alert></div>}
      {busy && <Spinner label="Writing a simple explanation…" />}
      {!busy && results[current.toLowerCase()] && (
        <div className="reading mt-6 rounded-xl bg-slate-50 p-5"><Markdown style={{ fontFamily: "inherit", fontSize: "inherit" }}>{results[current.toLowerCase()]}</Markdown></div>
      )}
    </div>
  );
}

export default function Analysis() {
  const { id } = useParams();
  const [doc, setDoc] = useState(null); const [a, setA] = useState(null);
  const [error, setError] = useState(""); const [tab, setTab] = useState("summary"); const [explainFor, setExplainFor] = useState("");
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    try {
      const [d, an] = await Promise.all([api.get(`/documents/${id}/`), api.get(`/documents/${id}/analysis/`)]);
      setDoc(d.data); setA(an.data);
    } catch (e) { setError(errMsg(e)); }
  }, [id]);

  useEffect(() => { setDoc(null); setA(null); setError(""); setTab("summary"); load(); }, [load]);
  useEffect(() => {
    if (a?.status !== "processing") return;
    const t = setInterval(load, 2500);
    return () => clearInterval(t);
  }, [a?.status, load]);

  const start = async () => {
    setBusy(true); setError("");
    try {
      if (doc.status !== "processed") {
        const p = await api.post(`/documents/${id}/process/`, null, { validateStatus: (s) => s === 200 || s === 422 });
        if (p.data.status === "failed") { setError(p.data.error_message); await load(); return; }
      }
      await api.post(`/documents/${id}/analyze/`);
      await load();
    } catch (e) { setError(errMsg(e)); } finally { setBusy(false); }
  };

  if (error && !doc) return <Alert>{error}</Alert>;
  if (!doc || !a) return <Spinner />;
  const analyzing = a.status === "processing";

  return (
    <>
      <PageHeader title={doc.title} subtitle={`${doc.original_filename} · ${doc.word_count.toLocaleString()} words`}>
        {doc.status === "processed" && <Link to={`/chat/${doc.id}`} className="btn btn-primary"><MessageSquare size={16} /> Chat with document</Link>}
        {doc.status === "processed" && !analyzing && a.status !== "pending" && <button className="btn btn-ghost" onClick={start} disabled={busy}><RefreshCw size={16} /> Re-run analysis</button>}
      </PageHeader>
      {error && <div className="mb-4"><Alert>{error}</Alert></div>}

      {doc.status === "failed" && <div className="mb-4"><Alert>{doc.error_message || "Processing failed."}</Alert></div>}

      {analyzing && <div className="card"><Spinner label="Analyzing your document. This usually takes 20 to 60 seconds…" /></div>}

      {!analyzing && a.status === "failed" && (
        <div className="card space-y-4 p-6"><Alert>{a.error_message || "The analysis failed."}</Alert><button className="btn btn-primary" onClick={start} disabled={busy}><RefreshCw size={16} /> Try again</button></div>
      )}

      {!analyzing && a.status === "pending" && (
        <div className="card flex flex-col items-center px-6 py-14 text-center">
          <div className="mb-4 grid h-14 w-14 place-items-center rounded-2xl bg-brand-tint text-brand"><Sparkles size={26} /></div>
          <h3 className="text-lg font-bold">{doc.status === "processed" ? "Ready to analyze" : "This document hasn't been processed yet"}</h3>
          <p className="mt-1 mb-5 max-w-sm text-sm text-slate-500">You'll get a summary, topics, key points, study questions and multiple-choice questions.</p>
          <button className="btn btn-primary" onClick={start} disabled={busy}>{busy && <Loader2 size={16} className="animate-spin" />} {doc.status === "processed" ? "Generate analysis" : "Process and analyze"}</button>
        </div>
      )}

      {!analyzing && a.status === "completed" && (
        <div className="card">
          <div role="tablist" className="flex gap-1 overflow-x-auto border-b border-slate-200 px-3 pt-3">
            {TABS.map(({ id: tid, label, icon: Icon }) => (
              <button key={tid} role="tab" aria-selected={tab === tid} onClick={() => setTab(tid)}
                className={`flex shrink-0 items-center gap-2 rounded-t-xl border-b-2 px-3.5 py-2.5 text-sm font-semibold transition-colors ${tab === tid ? "border-brand text-brand-dark" : "border-transparent text-slate-500 hover:text-slate-800"}`}>
                <Icon size={16} /> {label}
              </button>
            ))}
          </div>
          <div className="p-5 sm:p-8">
            {tab === "summary" && <Summary a={a} />}
            {tab === "topics" && <Topics a={a} onExplain={(t) => { setExplainFor(t); setTab("explain"); }} />}
            {tab === "points" && <KeyPoints a={a} />}
            {tab === "questions" && <Questions a={a} />}
            {tab === "mcq" && <MCQs a={a} />}
            {tab === "explain" && <Explain docId={id} topics={a.topics} initial={explainFor} />}
          </div>
        </div>
      )}
      <p className="mt-4 text-xs text-slate-400"><StatusBadge status={doc.status} /> <span className="ml-1">AI-generated content can contain mistakes, so check important facts against your document.</span></p>
    </>
  );
}
