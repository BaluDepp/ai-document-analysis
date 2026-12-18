import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { FileText, MessageSquare, Search, Trash2, Upload } from "lucide-react";
import api, { errMsg } from "../api/client";
import { Alert, Empty, PageHeader, Spinner, StatusBadge } from "../components/ui";
import { fmtDate, fmtSize } from "../utils";

export default function HistoryPage() {
  const [docs, setDocs] = useState(null); const [error, setError] = useState(""); const [q, setQ] = useState("");
  useEffect(() => { api.get("/documents/").then((r) => setDocs(r.data)).catch((e) => setError(errMsg(e))); }, []);

  const remove = async (d) => {
    if (!window.confirm(`Delete “${d.title}”? Its analysis and chat history will be removed too.`)) return;
    try { await api.delete(`/documents/${d.id}/`); setDocs((x) => x.filter((y) => y.id !== d.id)); } catch (e) { setError(errMsg(e)); }
  };

  if (!docs && !error) return <Spinner />;
  const shown = (docs || []).filter((d) => `${d.title} ${d.original_filename}`.toLowerCase().includes(q.toLowerCase()));

  return (
    <>
      <PageHeader title="My documents" subtitle="Everything you've uploaded.">
        <Link to="/upload" className="btn btn-primary"><Upload size={16} /> Upload</Link>
      </PageHeader>
      {error && <div className="mb-4"><Alert>{error}</Alert></div>}
      {docs?.length === 0 ? (
        <div className="card"><Empty icon={FileText} title="Nothing here yet" text="Documents you upload will show up here."><Link to="/upload" className="btn btn-primary">Upload a document</Link></Empty></div>
      ) : docs && (
        <>
          <div className="relative mb-4 max-w-sm"><Search size={16} className="absolute left-3.5 top-3.5 text-slate-400" /><input className="input pl-10" placeholder="Search documents" value={q} onChange={(e) => setQ(e.target.value)} /></div>
          <div className="space-y-3">
            {shown.map((d) => (
              <div key={d.id} className="card flex flex-wrap items-center gap-4 p-4">
                <div className="grid h-12 w-12 shrink-0 place-items-center rounded-xl bg-slate-100 text-xs font-extrabold uppercase text-slate-600">{d.file_type}</div>
                <div className="min-w-0 flex-1 basis-56">
                  <p className="truncate font-bold text-slate-900">{d.title}</p>
                  <p className="truncate text-sm text-slate-500">{d.original_filename} · {fmtSize(d.file_size)} · {fmtDate(d.created_at)}</p>
                  {d.error_message && <p className="mt-1 text-sm text-rose-600">{d.error_message}</p>}
                </div>
                <div className="flex gap-4 text-xs text-slate-500">
                  <div><p className="mb-1">Processing</p><StatusBadge status={d.status} /></div>
                  <div><p className="mb-1">Analysis</p><StatusBadge status={d.analysis_status} /></div>
                </div>
                <div className="flex gap-2">
                  <Link to={`/documents/${d.id}`} className="btn btn-ghost">Open analysis</Link>
                  {d.status === "processed" && <Link to={`/chat/${d.id}`} className="btn btn-ghost"><MessageSquare size={16} /> Chat</Link>}
                  <button aria-label={`Delete ${d.title}`} className="btn btn-danger px-3" onClick={() => remove(d)}><Trash2 size={16} /></button>
                </div>
              </div>
            ))}
            {shown.length === 0 && <p className="py-8 text-center text-slate-500">No documents match “{q}”.</p>}
          </div>
        </>
      )}
    </>
  );
}
