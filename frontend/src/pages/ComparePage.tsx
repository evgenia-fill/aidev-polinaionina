import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";

import { clearCompare, removeFromCompare, useCompareIds } from "../features/comparison/store";
import { api } from "../shared/api";
import { formatDuration, formatPrice, formatDate, formatTime, formatRating } from "../shared/formatters";
import { useAsync } from "../shared/useAsync";
import { EmptyState, ErrorState, Header } from "../shared/ui";

export default function ComparePage() {
  const compareIds = useCompareIds();
  const [searchParams] = useSearchParams();
  const backSearch = searchParams.toString() ? `/?${searchParams.toString()}` : "/";
  const [removedNotice, setRemovedNotice] = useState(false);

  useEffect(() => {
    void api.postEvent("compare_open");
  }, []);

  const { state, reload } = useAsync(
    () => (compareIds.length >= 2 ? api.compare(compareIds) : Promise.resolve(null)),
    compareIds.join(","),
  );

  useEffect(() => {
    if (state.status === "success" && state.data && state.data.removed.length > 0) {
      state.data.removed.forEach((item) => removeFromCompare(item.id));
      setRemovedNotice(true);
    }
  }, [state]);

  return (
    <div className="page">
      <Header compareCount={compareIds.length} />
      <p className="small">
        <Link to={backSearch}>К поиску</Link>
      </p>
      <h1>Сравнение экскурсий</h1>

      {removedNotice ? (
        <div className="notice notice--warning">
          Экскурсия снята с публикации и убрана из сравнения
        </div>
      ) : null}

      {compareIds.length < 2 ? (
        <EmptyState message="Добавьте ещё хотя бы одну экскурсию" actionLabel="К поиску" onAction={() => window.location.href = backSearch} />
      ) : state.status === "loading" ? (
        <div className="card">
          <div className="skeleton" style={{ height: 200 }} />
        </div>
      ) : state.status === "error" ? (
        <ErrorState onRetry={reload} />
      ) : state.data && state.data.items.length >= 2 ? (
        <>
          <div className="table-wrap">
            <table className="compare">
              <thead>
                <tr>
                  <th>Параметр</th>
                  {state.data.items.map((item) => (
                    <th key={item.id}>
                      <Link to={`/excursions/${item.id}`}>{item.title}</Link>
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                <tr>
                  <th>Цена</th>
                  {state.data.items.map((item) => (
                    <td key={item.id}>{formatPrice(item.price_rub)}</td>
                  ))}
                </tr>
                <tr>
                  <th>Длительность</th>
                  {state.data.items.map((item) => (
                    <td key={item.id}>{formatDuration(item.duration_hours)}</td>
                  ))}
                </tr>
                <tr>
                  <th>Время начала</th>
                  {state.data.items.map((item) => (
                    <td key={item.id}>
                      {formatDate(item.nearest_date.starts_at)}
                      <br />
                      {formatTime(item.nearest_date.starts_at)}
                    </td>
                  ))}
                </tr>
                <tr>
                  <th>Места</th>
                  {state.data.items.map((item) => (
                    <td key={item.id}>{item.places.join(", ")}</td>
                  ))}
                </tr>
                <tr>
                  <th>Питание</th>
                  {state.data.items.map((item) => (
                    <td key={item.id}>{item.has_meal ? "Включено" : "Не включено"}</td>
                  ))}
                </tr>
                <tr>
                  <th>Рейтинг</th>
                  {state.data.items.map((item) => (
                    <td key={item.id}>
                      {formatRating(item.rating.value, item.rating.reviews_count)}
                    </td>
                  ))}
                </tr>
                <tr>
                  <th>Действия</th>
                  {state.data.items.map((item) => (
                    <td key={item.id}>
                      <div style={{ display: "grid", gap: 8 }}>
                        <button
                          className="btn btn--secondary"
                          onClick={() => removeFromCompare(item.id)}
                        >
                          Убрать
                        </button>
                        <Link className="btn btn--secondary" to={`/excursions/${item.id}?${searchParams.toString()}`}>
                          Открыть карточку
                        </Link>
                      </div>
                    </td>
                  ))}
                </tr>
              </tbody>
            </table>
          </div>
          <button
            className="btn btn--secondary"
            style={{ marginTop: 16 }}
            onClick={() => {
              clearCompare();
              setRemovedNotice(false);
            }}
          >
            Очистить сравнение
          </button>
        </>
      ) : (
        <EmptyState message="Добавьте ещё хотя бы одну экскурсию" />
      )}
    </div>
  );
}
