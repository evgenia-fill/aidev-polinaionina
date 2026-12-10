import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";

import { api } from "../../shared/api";
import { formatDate } from "../../shared/formatters";
import type { AdminExcursionItem } from "../../shared/types";
import { useAsync } from "../../shared/useAsync";
import { EmptyState, ErrorState, StatusBadge } from "../../shared/ui";

function AdminNav() {
  const navigate = useNavigate();
  return (
    <div className="admin-tabs">
      <Link className="btn btn--secondary" to="/admin">
        Экскурсии
      </Link>
      <Link className="btn btn--secondary" to="/admin/agencies">
        Агентства
      </Link>
      <Link className="btn btn--secondary" to="/admin/reference">
        Справочник
      </Link>
      <button
        className="btn btn--secondary"
        onClick={async () => {
          await api.logout().catch(() => undefined);
          navigate("/admin/login", { replace: true });
        }}
      >
        Выйти
      </button>
    </div>
  );
}

export default function ExcursionsPage() {
  const { state, reload } = useAsync(() => api.adminExcursions(), "admin-excursions");
  const [busyId, setBusyId] = useState<number | null>(null);

  async function toggleStatus(item: AdminExcursionItem) {
    setBusyId(item.id);
    try {
      if (item.status === "published") {
        await api.unpublishExcursion(item.id);
      } else {
        await api.publishExcursion(item.id);
      }
      reload();
    } finally {
      setBusyId(null);
    }
  }

  return (
    <div className="page">
      <h1>Экскурсии</h1>
      <AdminNav />
      <p>
        <Link className="btn btn--primary" to="/admin/excursions/new">
          Создать
        </Link>
      </p>

      {state.status === "loading" ? (
        <div className="card">
          <div className="skeleton" style={{ height: 160 }} />
        </div>
      ) : state.status === "error" ? (
        <ErrorState onRetry={reload} />
      ) : state.data && state.data.items.length === 0 ? (
        <EmptyState message="Экскурсий пока нет" actionLabel="Создать" onAction={() => { window.location.href = "/admin/excursions/new"; }} />
      ) : (
        <div className="table-wrap">
          <table className="compare">
            <thead>
              <tr>
                <th>Название</th>
                <th>Агентство</th>
                <th>Статус</th>
                <th>Ближайшая дата</th>
                <th>Действия</th>
              </tr>
            </thead>
            <tbody>
              {state.data?.items.map((item) => (
                <tr key={item.id}>
                  <td>
                    <Link to={`/admin/excursions/${item.id}`}>{item.title}</Link>
                  </td>
                  <td>{item.agency.name}</td>
                  <td>
                    <StatusBadge status={item.status} />
                  </td>
                  <td>{item.nearest_date ? formatDate(item.nearest_date) : "—"}</td>
                  <td>
                    <button
                      className="btn btn--secondary"
                      disabled={busyId === item.id}
                      onClick={() => toggleStatus(item)}
                    >
                      {item.status === "published" ? "В черновик" : "Опубликовать"}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
