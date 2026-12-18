import { useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { CheckCircle2, CloudUpload, FileText, Loader2, X } from "lucide-react";
import api, { errMsg } from "../api/client";
import { Alert, PageHeader } from "../components/ui";
import { ALLOWED, MAX_MB, fmtSize } from "../utils";

const STEPS = [
  { id: "uploading", label: "Uploading file" },
  { id: "processing", label: "Extracting and indexing text" },
  { id: "analyzing", label: "Starting AI analysis" },
];

export default function UploadPage() {
  const navigate = useNavigate(); const inputRef = useRef();
  const [file, setFile] = useState(null); const [title, setTitle] = useState("");
  const [error, setError] = useState(""); const [drag, setDrag] = useState(false);
  const [stage, setStage] = useState("idle"); const [progress, setProgress] = useState(0);
  const busy = stage !== "idle";

  const pick = (f) => {
    setError("");
    if (!f) return;
    const ext = f.name.split(".").pop().toLowerCase();
    if (!ALLOWED.includes(ext)) return setError(`.${ext} files are not supported. Use PDF, DOCX or TXT.`);
    if (f.size === 0) return setError("This file is empty.");
    if (f.size > MAX_MB * 1024 * 1024) return setError(`File is too large (${fmtSize(f.size)}). The limit is ${MAX_MB} MB.`);
    setFile(f);
  };

  const run = async () => {
    setError("");
    try {
      setStage("uploading"); setProgress(0);
      const fd = new FormData(); fd.append("file", file); if (title.trim()) fd.append("title", title.trim());
      const { data: doc } = await api.post("/documents/", fd, { onUploadProgress: (e) => setProgress(Math.round((e.loaded / (e.total || file.size)) * 100)) });
      setStage("processing");
      const processed = await api.post(`/documents/${doc.id}/process/`, null, { validateStatus: (s) => s === 200 || s === 422 });
      if (processed.data.status === "failed") {
        setStage("idle");
        return setError(processed.data.error_message || "The document could not be processed.");
      }
      setStage("analyzing");
      await api.post(`/documents/${doc.id}/analyze/`);
      navigate(`/documents/${doc.id}`);
    } catch (e) { setStage("idle"); setError(errMsg(e)); }
  };

  const stepIndex = STEPS.findIndex((s) => s.id === stage);

  return (
    <>
      <PageHeader title="Upload a document" subtitle="PDF, DOCX or TXT, up to 15 MB." />
      <div className="mx-auto max-w-2xl space-y-5">
        {error && <Alert>{error}</Alert>}

        {!file ? (
          <div onDragOver={(e) => { e.preventDefault(); setDrag(true); }} onDragLeave={() => setDrag(false)}
            onDrop={(e) => { e.preventDefault(); setDrag(false); pick(e.dataTransfer.files[0]); }}
            className={`card flex flex-col items-center border-2 border-dashed px-6 py-16 text-center transition-colors ${drag ? "border-brand bg-brand-tint" : "border-slate-300"}`}>
            <div className="mb-4 grid h-16 w-16 place-items-center rounded-2xl bg-brand-tint text-brand"><CloudUpload size={30} /></div>
            <p className="text-lg font-bold text-slate-900">Drag and drop your file here</p>
            <p className="mt-1 text-sm text-slate-500">or</p>
            <button className="btn btn-primary mt-3" onClick={() => inputRef.current.click()}>Browse files</button>
            <input ref={inputRef} type="file" hidden accept=".pdf,.docx,.txt" onChange={(e) => pick(e.target.files[0])} />
          </div>
        ) : (
          <div className="card space-y-5 p-6">
            <div className="flex items-center gap-4 rounded-xl bg-slate-50 p-4">
              <div className="grid h-12 w-12 place-items-center rounded-xl bg-white text-brand shadow-sm"><FileText size={24} /></div>
              <div className="min-w-0 flex-1"><p className="truncate font-semibold text-slate-900">{file.name}</p><p className="text-sm text-slate-500">{fmtSize(file.size)}</p></div>
              {!busy && <button aria-label="Remove file" className="rounded-lg p-2 text-slate-400 hover:bg-white hover:text-slate-700" onClick={() => setFile(null)}><X size={18} /></button>}
            </div>
            <div>
              <label className="label" htmlFor="title">Title <span className="font-normal text-slate-400">(optional)</span></label>
              <input id="title" className="input" maxLength={255} placeholder={file.name.replace(/\.[^.]+$/, "")} value={title} onChange={(e) => setTitle(e.target.value)} disabled={busy} />
            </div>

            {busy && (
              <ol className="space-y-3 rounded-xl border border-slate-200 p-4">
                {STEPS.map((s, i) => (
                  <li key={s.id} className="flex items-center gap-3 text-sm">
                    {i < stepIndex ? <CheckCircle2 size={18} className="text-emerald-500" /> : i === stepIndex ? <Loader2 size={18} className="animate-spin text-brand" /> : <span className="h-[18px] w-[18px] rounded-full border-2 border-slate-200" />}
                    <span className={i <= stepIndex ? "font-semibold text-slate-800" : "text-slate-400"}>{s.label}{s.id === "uploading" && stage === "uploading" ? ` – ${progress}%` : ""}</span>
                  </li>
                ))}
                <div className="h-2 overflow-hidden rounded-full bg-slate-100"><div className="h-2 rounded-full bg-brand transition-all" style={{ width: `${stage === "uploading" ? progress : 100}%` }} /></div>
              </ol>
            )}
            <button className="btn btn-primary w-full" onClick={run} disabled={busy}>{busy ? "Working…" : "Analyze document"}</button>
          </div>
        )}
      </div>
    </>
  );
}
