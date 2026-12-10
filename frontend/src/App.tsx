import { useEffect, useState } from "react";
import { Navigate, Route, Routes, useLocation } from "react-router-dom";

import { api, ApiError } from "./shared/api";
import { EmptyState } from "./shared/ui";
import AgencyPage from "./pages/admin/AgencyPage";
import ComparePage from "./pages/ComparePage";
import ExcursionFormPage from "./pages/admin/ExcursionFormPage";
import ExcursionPage from "./pages/ExcursionPage";
import ExcursionsPage from "./pages/admin/ExcursionsPage";
import LoginPage from "./pages/admin/LoginPage";
import ReferencePage from "./pages/admin/ReferencePage";
import SearchPage from "./pages/SearchPage";

/** Защита админских экранов: без действующей сессии — редирект на вход (ФТ-29). */
function RequireAdmin({ children }: { children: React.ReactNode }) {
  const location = useLocation();
  const [state, setState] = useState<"checking" | "ok" | "denied">("checking");

  useEffect(() => {
    let active = true;
    api
      .session()
      .then(() => active && setState("ok"))
      .catch((error: unknown) => {
        if (!active) {
          return;
        }
        setState("denied");
        if (error instanceof ApiError && error.status === 401) {
          sessionStorage.setItem("tropa.sessionExpired", "1");
        }
      });
    return () => {
      active = false;
    };
  }, []);

  if (state === "checking") {
    return <div className="page">Загрузка…</div>;
  }
  if (state === "denied") {
    return <Navigate to="/admin/login" state={{ from: location.pathname }} replace />;
  }
  return <>{children}</>;
}

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<SearchPage />} />
      <Route path="/excursions/:id" element={<ExcursionPage />} />
      <Route path="/compare" element={<ComparePage />} />

      <Route path="/admin/login" element={<LoginPage />} />
      <Route
        path="/admin"
        element={
          <RequireAdmin>
            <ExcursionsPage />
          </RequireAdmin>
        }
      />
      <Route
        path="/admin/excursions/new"
        element={
          <RequireAdmin>
            <ExcursionFormPage />
          </RequireAdmin>
        }
      />
      <Route
        path="/admin/excursions/:id"
        element={
          <RequireAdmin>
            <ExcursionFormPage />
          </RequireAdmin>
        }
      />
      <Route
        path="/admin/agencies"
        element={
          <RequireAdmin>
            <AgencyPage />
          </RequireAdmin>
        }
      />
      <Route
        path="/admin/reference"
        element={
          <RequireAdmin>
            <ReferencePage />
          </RequireAdmin>
        }
      />

      <Route
        path="*"
        element={
          <div className="page">
            <EmptyState message="Страница не найдена" />
          </div>
        }
      />
    </Routes>
  );
}
