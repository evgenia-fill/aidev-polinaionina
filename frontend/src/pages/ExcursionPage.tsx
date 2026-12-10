import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";

import { addToCompare, isCompared, useCompareIds } from "../features/comparison/store";
import { api, ApiError } from "../shared/api";
import { formatDate, formatDuration, formatPrice, formatTime } from "../shared/formatters";
import type { Contacts, ExcursionCard } from "../shared/types";
import { useAsync } from "../shared/useAsync";
import { EmptyState, ErrorState, Header, Lightbox, Rating } from "../shared/ui";

const SECTION = "Что включено и что оплачивается отдельно";

function splitDescription(description: string): { before: string; after: string } {
  const index = description.indexOf(SECTION);
  if (index === -1) {
    return { before: description, after: "" };
  }
  return {
    before: description.slice(0, index).trim(),
    after: description.slice(index + SECTION.length).replace(/^[:\s]+/, "").trim(),
  };
}

function phoneHref(phone: string): string {
  return `tel:${phone.replace(/[^+\d]/g, "")}`;
}

function ContactLinks({ contacts, excursionId }: { contacts: Contacts; excursionId: number }) {
  function track() {
    void api.postEvent("contact_click", excursionId);
  }
  return (
    <ul style={{ listStyle: "none", padding: 0, margin: 0, display: "grid", gap: 8 }}>
      {contacts.phone ? (
        <li>
          <a href={phoneHref(contacts.phone)} onClick={track}>
            {contacts.phone}
          </a>
        </li>
      ) : null}
      {contacts.email ? (
        <li>
          <a href={`mailto:${contacts.email}`} onClick={track}>
            {contacts.email}
          </a>
        </li>
      ) : null}
      {contacts.website ? (
        <li>
          <a href={contacts.website} target="_blank" rel="noreferrer" onClick={track}>
            {contacts.website}
          </a>
        </li>
      ) : null}
    </ul>
  );
}

function PhotoGallery({ card }: { card: ExcursionCard }) {
  const [failed, setFailed] = useState<Record<number, boolean>>({});
  const [openUrl, setOpenUrl] = useState<string | null>(null);

  if (card.photos.length === 0) {
    return (
      <div className="photo-fallback" role="img" aria-label="Фото недоступно">
        <span>Фото недоступно</span>
      </div>
    );
  }

  return (
    <div className="grid" style={{ gridTemplateColumns: "repeat(auto-fill, minmax(140px, 1fr))" }}>
      {card.photos.map((photo) => (
        <div key={photo.id}>
          {failed[photo.id] ? (
            <div className="photo-fallback" role="img" aria-label="Фото недоступно">
              <span>Фото недоступно</span>
            </div>
          ) : (
            <button
              type="button"
              onClick={() => setOpenUrl(photo.url)}
              style={{ padding: 0, border: "none", background: "none", cursor: "zoom-in" }}
            >
              <img
                className="photo"
                src={photo.url}
                alt={photo.alt ?? card.title}
                onError={() => setFailed((prev) => ({ ...prev, [photo.id]: true }))}
              />
            </button>
          )}
        </div>
      ))}
      {openUrl ? (
        <Lightbox url={openUrl} alt={card.title} onClose={() => setOpenUrl(null)} />
      ) : null}
    </div>
  );
}

export default function ExcursionPage() {
  const { id } = useParams();
  const excursionId = Number(id);
  const compareIds = useCompareIds();
  const compared = isCompared(excursionId);
  const [unavailable, setUnavailable] = useState(false);

  const { state, reload } = useAsync(() => api.excursion(excursionId), String(excursionId));

  useEffect(() => {
    if (Number.isInteger(excursionId)) {
      void api.postEvent("card_open", excursionId);
    }
  }, [excursionId]);

  useEffect(() => {
    if (state.status === "error") {
      api
        .excursion(excursionId)
        .catch((error: unknown) => {
          if (error instanceof ApiError && error.code === "excursion_unavailable") {
            setUnavailable(true);
          }
        });
    }
  }, [state.status, excursionId]);

  if (unavailable) {
    return (
      <div className="page">
        <Header compareCount={compareIds.length} />
        <EmptyState message="Экскурсия недоступна" actionLabel="К поиску" onAction={() => window.history.back()} />
      </div>
    );
  }

  if (state.status === "loading") {
    return (
      <div className="page">
        <Header compareCount={compareIds.length} />
        <div className="card">
          <div className="skeleton" style={{ height: 200, marginBottom: 12 }} />
          <div className="skeleton" style={{ height: 24, width: "50%" }} />
        </div>
      </div>
    );
  }

  if (state.status === "error") {
    return (
      <div className="page">
        <Header compareCount={compareIds.length} />
        <ErrorState onRetry={reload} />
      </div>
    );
  }

  const card = state.data;
  const { before, after } = splitDescription(card.description);

  return (
    <div className="page">
      <Header compareCount={compareIds.length} />

      <p className="small">
        <Link to="/">К поиску</Link>
      </p>

      <h1>{card.title}</h1>
      <p className="small muted">
        {card.agency.name} · <Rating value={card.rating.value} reviewsCount={card.rating.reviews_count} />
      </p>

      <section style={{ margin: "16px 0" }}>
        <PhotoGallery card={card} />
        <p className="small muted" style={{ marginTop: 8 }}>
          Демонстрационное фото
        </p>
      </section>

      <section className="card" style={{ marginBottom: 16 }}>
        <p>
          <span className="price">{formatPrice(card.price_rub)}</span>{" "}
          <span className="small muted">за человека</span>
        </p>
        <p className="small">
          {formatDuration(card.duration_hours)}
          {" · "}
          {card.has_meal ? "Питание включено" : "Питание не включено"}
        </p>

        <h2>Что включено и что оплачивается отдельно</h2>
        {before ? <p>{before}</p> : null}
        {after ? <p>{after}</p> : null}

        <h2>Ближайшие даты</h2>
        <ul>
          {card.dates.map((date) => (
            <li key={date.starts_at}>
              {formatDate(date.starts_at)}, {formatTime(date.starts_at)}
            </li>
          ))}
        </ul>

        <h2>Места</h2>
        <ol>
          {card.places.map((place) => (
            <li key={place.id}>{place.name}</li>
          ))}
        </ol>

        <button
          className="btn btn--secondary"
          onClick={() => addToCompare(card.id)}
          disabled={compared}
        >
          {compared ? "В сравнении" : "Добавить к сравнению"}
        </button>
      </section>

      <section className="card" style={{ marginBottom: 16 }}>
        <h2>Контакты агентства</h2>
        <ContactLinks contacts={card.agency.contacts} excursionId={card.id} />
      </section>

      <section className="card" style={{ marginBottom: 16 }}>
        <h2>Отзывы</h2>
        {card.reviews.items.length === 0 ? (
          <p className="muted">Отзывов пока нет</p>
        ) : (
          <ul>
            {card.reviews.items.map((review, index) => (
              <li key={index}>
                <strong>{review.score}</strong> {review.text ?? ""}
              </li>
            ))}
          </ul>
        )}
        {card.reviews.demo ? (
          <p className="small notice notice--warning" style={{ marginTop: 8 }}>
            Демонстрационные данные
          </p>
        ) : null}
      </section>

      <Link className="btn btn--primary" to="/compare">
        Открыть сравнение
      </Link>
    </div>
  );
}
