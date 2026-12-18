import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { AlertTriangle, CheckCircle2, FileText, MessageSquare, Sparkles, Upload } from "lucide-react";
import api, { errMsg } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { Alert, Empty, PageHeader, Spinner, StatusBadge } from "../components/ui";
import { fmtSize, timeAgo } from "../utils";

const greeting = () => { const h = new Date().getHours(); return h < 12 ? "Good morning" : h < 18 ? "Good afternoon" : "Good evening"; };

function Stat({ icon: Icon, label, value, tone }) {
  return (
    <div className="card flex items-center gap-4 p-5">
      <div className={`grid h-12 w-12 place-items-center rounded-xl ${tone}`}><Icon size={22} /></div>
      <div><p className="text-2xl font-extrabold text-slate-900">{value}</p><p className="text-sm text-slate-500">{label}</p></div>
    </div>
  );
}

function activityFrom(docs) {
  const items = [];
  docs.forEach((d) => {
    items.push({ key: `u${d.id}`, text: `Uploaded “${d.title}”`, at: d.created_at });
    if (d.analysis_status === "completed") items.push({ key: `a${d.id}`, text: `Analysis ready for “${d.title}”`, at: d.updated_at });
    if (d.status === "failed" || d.analysis_status === "failed") items.push({ key: `f${d.id}`, text: `Problem with “${d.title}”`, at: d.updated_at });
  });
  return items.sort((a, b) => new Date(b.at) - new Date(a.at)).slice(0, 6);
}

export default function Dashboard() {
  const { user } = useAuth();
  const [stats, setStats] = useState(null); const [error, setError] = useState("");
  useEffect(() => { api.get("/documents/stats/").then((r) => setStats(r.data)).catch((e) => setError(errMsg(e))); }, []);
  if (error) return <Alert>{error}</Alert>;
  if (!stats) return <Spinner />;
  const first = user.full_name.split(" ")[0];
  const types = Object.entries(stats.by_type);
  const maxType = Math.max(1, ...types.map(([, n]) => n));
  const activity = activityFrom(stats.recent);

  return (
    <>
      <PageHeader title={`${greeting()}, ${first}`} subtitle="Here's where your study material stands.">
        <Link to="/upload" className="btn btn-primary"><Upload size={16} /> Upload document</Link>
        <Link to="/chat" className="btn btn-ghost"><MessageSquare size={16} /> AI Chat</Link>
      </PageHeader>

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <Stat icon={FileText} label="Documents uploaded" value={stats.total} tone="bg-brand-tint text-brand" />
        <Stat icon={CheckCircle2} label="Processed" value={stats.processed} tone="bg-emerald-50 text-emerald-600" />
        <Stat icon={Sparkles} label="Analyzed by AI" value={stats.analyzed} tone="bg-amber-50 text-amber-600" />
        <Stat icon={AlertTriangle} label="Need attention" value={stats.failed} tone="bg-rose-50 text-rose-600" />
      </div>

      {stats.total === 0 ? (
        <div className="card mt-6"><Empty icon={Upload} title="No documents yet" text="Upload a PDF, DOCX or TXT file to get a summary, practice questions and a chat assistant.">
          <Link to="/upload" className="btn btn-primary">Upload your first document</Link></Empty></div>
      ) : (
        <div className="mt-6 grid gap-6 lg:grid-cols-3">
          <section className="card p-5 lg:col-span-2">
            <div className="mb-3 flex items-center justify-between"><h2 className="font-bold text-slate-900">Recent documents</h2><Link to="/history" className="text-sm font-semibold text-brand">View all</Link></div>
            <ul className="divide-y divide-slate-100">
              {stats.recent.map((d) => (
                <li key={d.id}>
                  <Link to={`/documents/${d.id}`} className="flex items-center gap-3 rounded-xl px-2 py-3 hover:bg-slate-50">
                    <div className="grid h-10 w-10 shrink-0 place-items-center rounded-lg bg-slate-100 text-xs font-extrabold uppercase text-slate-600">{d.file_type}</div>
                    <div className="min-w-0 flex-1"><p className="truncate font-semibold text-slate-900">{d.title}</p><p className="text-xs text-slate-500">{fmtSize(d.file_size)} · {timeAgo(d.created_at)}</p></div>
                    <StatusBadge status={d.analysis_status === "completed" ? "completed" : d.status} />
                  </Link>
                </li>
              ))}
            </ul>
          </section>

          <div className="space-y-6">
            <section className="card p-5">
              <h2 className="mb-3 font-bold text-slate-900">Document statistics</h2>
              <div className="space-y-3">
                {types.map(([t, n]) => (
                  <div key={t}>
                    <div className="mb-1 flex justify-between text-sm"><span className="font-semibold uppercase text-slate-600">{t}</span><span className="text-slate-500">{n}</span></div>
                    <div className="h-2 rounded-full bg-slate-100"><div className="h-2 rounded-full bg-brand" style={{ width: `${(n / maxType) * 100}%` }} /></div>
                  </div>
                ))}
              </div>
            </section>
            <section className="card p-5">
              <h2 className="mb-3 font-bold text-slate-900">Recent activity</h2>
              <ul className="space-y-3">
                {activity.map((a) => (
                  <li key={a.key} className="flex gap-3 text-sm"><span className="mt-1.5 h-2 w-2 shrink-0 rounded-full bg-brand" /><div><p className="text-slate-700">{a.text}</p><p className="text-xs text-slate-400">{timeAgo(a.at)}</p></div></li>
                ))}
              </ul>
            </section>
          </div>
        </div>
      )}
    </>
  );
}
