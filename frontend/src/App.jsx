import { Navigate, Route, Routes } from "react-router-dom";
import Layout from "./components/Layout";
import { Login, Register } from "./pages/Auth";
import Dashboard from "./pages/Dashboard";
import UploadPage from "./pages/Upload";
import Analysis from "./pages/Analysis";
import Chat from "./pages/Chat";
import HistoryPage from "./pages/History";

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route path="/register" element={<Register />} />
      <Route element={<Layout />}>
        <Route path="/dashboard" element={<Dashboard />} />
        <Route path="/upload" element={<UploadPage />} />
        <Route path="/documents/:id" element={<Analysis />} />
        <Route path="/chat/:id?" element={<Chat />} />
        <Route path="/history" element={<HistoryPage />} />
      </Route>
      <Route path="*" element={<Navigate to="/dashboard" replace />} />
    </Routes>
  );
}
