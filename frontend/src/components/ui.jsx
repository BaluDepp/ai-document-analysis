import { Loader2 } from "lucide-react";

const BADGE = {
  uploaded: "bg-slate-100 text-slate-600", pending: "bg-slate-100 text-slate-600",
  processing: "bg-amber-100 text-amber-800", processed: "bg-emerald-100 text-emerald-700",
  completed: "bg-emerald-100 text-emerald-700", failed: "bg-rose-100 text-rose-700",
};
export const StatusBadge = ({ status }) => (
  <span className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-semibold capitalize ${BADGE[status] || BADGE.pending}`}>
    {status === "processing" && <Loader2 size={12} className="animate-spin" />}
    {status}
  </span>
);

export const Spinner = ({ label }) => (
  <div className="flex items-center justify-center gap-3 py-16 text-slate-500">
    <Loader2 className="animate-spin" size={22} /> {label && <span className="text-sm">{label}</span>}
  </div>
);

export const Alert = ({ children, tone = "error" }) => (
  <div role="alert" className={`rounded-xl border px-4 py-3 text-sm ${tone === "error" ? "border-rose-200 bg-rose-50 text-rose-700" : "border-amber-200 bg-amber-50 text-amber-800"}`}>
    {children}
  </div>
);

export const Empty = ({ icon: Icon, title, text, children }) => (
  <div className="flex flex-col items-center px-6 py-14 text-center">
    <div className="mb-4 grid h-14 w-14 place-items-center rounded-2xl bg-brand-tint text-brand"><Icon size={26} /></div>
    <h3 className="text-lg font-bold text-slate-900">{title}</h3>
    <p className="mt-1 max-w-sm text-sm text-slate-500">{text}</p>
    <div className="mt-5">{children}</div>
  </div>
);

export const PageHeader = ({ title, subtitle, children }) => (
  <div className="mb-6 flex flex-wrap items-end justify-between gap-3">
    <div>
      <h1 className="text-2xl font-extrabold tracking-tight text-slate-900 sm:text-3xl">{title}</h1>
      {subtitle && <p className="mt-1 text-slate-500">{subtitle}</p>}
    </div>
    <div className="flex gap-2">{children}</div>
  </div>
);
