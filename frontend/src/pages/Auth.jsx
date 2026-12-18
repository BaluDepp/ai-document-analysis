import { useState } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";
import { BookOpenCheck, Loader2 } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { errMsg } from "../api/client";
import { Alert } from "../components/ui";

function Shell({ title, subtitle, children, footer }) {
  return (
    <div className="grid min-h-full lg:grid-cols-2">
      <div className="hidden flex-col justify-between bg-ink p-12 text-white lg:flex">
        <div className="flex items-center gap-2.5">
          <div className="grid h-10 w-10 place-items-center rounded-xl bg-mark text-ink"><BookOpenCheck size={22} /></div>
          <span className="text-xl font-extrabold">StudyLens</span>
        </div>
        <div>
          <h2 className="max-w-md text-4xl font-extrabold leading-tight">Turn your notes into something you can <span className="mark text-white">actually study</span>.</h2>
          <p className="mt-4 max-w-md text-slate-300">Upload a PDF, DOCX or TXT. Get a summary, key topics, practice questions, and a chat assistant that answers from your own material.</p>
        </div>
        <p className="text-sm text-slate-400">Answers always come from your document, never from guesswork.</p>
      </div>
      <div className="flex items-center justify-center px-6 py-12">
        <div className="w-full max-w-sm">
          <h1 className="text-3xl font-extrabold tracking-tight text-slate-900">{title}</h1>
          <p className="mt-1 mb-7 text-slate-500">{subtitle}</p>
          {children}
          <p className="mt-6 text-center text-sm text-slate-500">{footer}</p>
        </div>
      </div>
    </div>
  );
}

function useSubmit(fn) {
  const [error, setError] = useState(""); const [busy, setBusy] = useState(false); const navigate = useNavigate();
  const submit = async (e) => {
    e.preventDefault(); setError(""); setBusy(true);
    try { await fn(); navigate("/dashboard"); } catch (err) { setError(errMsg(err)); } finally { setBusy(false); }
  };
  return { error, busy, submit };
}

const Submit = ({ busy, children }) => (
  <button className="btn btn-primary w-full" disabled={busy}>{busy && <Loader2 size={16} className="animate-spin" />}{children}</button>
);

export function Login() {
  const { user, login } = useAuth();
  const [email, setEmail] = useState(""); const [password, setPassword] = useState("");
  const { error, busy, submit } = useSubmit(() => login(email, password));
  if (user) return <Navigate to="/dashboard" replace />;
  return (
    <Shell title="Welcome back" subtitle="Sign in to continue studying." footer={<>New here? <Link to="/register" className="font-semibold text-brand">Create an account</Link></>}>
      <form onSubmit={submit} className="space-y-4">
        {error && <Alert>{error}</Alert>}
        <div><label className="label" htmlFor="email">Email</label><input id="email" type="email" required className="input" value={email} onChange={(e) => setEmail(e.target.value)} autoComplete="email" /></div>
        <div><label className="label" htmlFor="pw">Password</label><input id="pw" type="password" required className="input" value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="current-password" /></div>
        <Submit busy={busy}>Sign in</Submit>
      </form>
    </Shell>
  );
}

export function Register() {
  const { user, register } = useAuth();
  const [name, setName] = useState(""); const [email, setEmail] = useState(""); const [password, setPassword] = useState("");
  const { error, busy, submit } = useSubmit(() => register(name, email, password));
  if (user) return <Navigate to="/dashboard" replace />;
  return (
    <Shell title="Create your account" subtitle="It takes a few seconds." footer={<>Already registered? <Link to="/login" className="font-semibold text-brand">Sign in</Link></>}>
      <form onSubmit={submit} className="space-y-4">
        {error && <Alert>{error}</Alert>}
        <div><label className="label" htmlFor="name">Full name</label><input id="name" required className="input" value={name} onChange={(e) => setName(e.target.value)} autoComplete="name" /></div>
        <div><label className="label" htmlFor="email">Email</label><input id="email" type="email" required className="input" value={email} onChange={(e) => setEmail(e.target.value)} autoComplete="email" /></div>
        <div><label className="label" htmlFor="pw">Password</label><input id="pw" type="password" required minLength={8} className="input" value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="new-password" />
          <p className="mt-1 text-xs text-slate-500">At least 8 characters, not too common.</p></div>
        <Submit busy={busy}>Create account</Submit>
      </form>
    </Shell>
  );
}
