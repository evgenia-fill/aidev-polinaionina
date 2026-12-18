// Общие UI-компоненты (docs/design.md §2.6). Стили — CSS-классы из global.css.
import type { ChangeEvent, ReactNode } from "react";
import { Link } from "react-router-dom";

import { formatRating } from "./formatters";

export function Field({
  label,
  error,
  children,
  htmlFor,
}: {
  label: string;
  error?: string;
  children: ReactNode;
  htmlFor?: string;
}) {
  return (
    <div className="field">
      <label className="field__label" htmlFor={htmlFor}>
        {label}
      </label>
      {children}
      {error ? <span className="field__error">{error}</span> : null}
    </div>
  );
}

export function TextInput({
  id,
  value,
  onChange,
  type = "text",
  placeholder,
  inputMode,
}: {
  id?: string;
  value: string;
  onChange: (value: string) => void;
  type?: string;
  placeholder?: string;
  inputMode?: "text" | "numeric" | "decimal";
}) {
  return (
    <input
      id={id}
      className="field__input"
      type={type}
      inputMode={inputMode}
      placeholder={placeholder}
      value={value}
      onChange={(event: ChangeEvent<HTMLInputElement>) => onChange(event.target.value)}
    />
  );
}

export function Select({
  id,
  value,
  onChange,
  options,
}: {
  id?: string;
  value: string;
  onChange: (value: string) => void;
  options: { value: string; label: string }[];
}) {
  return (
    <select
      id={id}
      className="field__select"
      value={value}
      onChange={(event) => onChange(event.target.value)}
    >
      {options.map((option) => (
        <option key={option.value} value={option.value}>
          {option.label}
        </option>
      ))}
    </select>
  );
}

export function Rating({ value, reviewsCount }: { value: number | null; reviewsCount: number }) {
  return <span className="rating">{formatRating(value, reviewsCount)}</span>;
}

export function Price({ value }: { value: number }) {
  return <span className="price">{value.toLocaleString("ru-RU")} ₽</span>;
}

export function Header({ compareCount }: { compareCount: number }) {
  return (
    <header className="header">
      <Link to="/" className="logo">
        <span className="logo__mark" aria-hidden="true">
          Т
        </span>
        Тропа
      </Link>
      <Link to="/compare" className="btn btn--secondary">
        Сравнение
        {compareCount > 0 ? <span className="badge-counter">{compareCount}</span> : null}
      </Link>
    </header>
  );
}

export function CompareBar({
  count,
  onCompare,
  disabled,
}: {
  count: number;
  onCompare: () => void;
  disabled: boolean;
}) {
  return (
    <div className="compare-bar">
      <span>
        Выбрано {count} из 4
      </span>
      <button className="btn btn--primary" onClick={onCompare} disabled={disabled}>
        Сравнить
      </button>
    </div>
  );
}

export function SkeletonCard() {
  return (
    <div className="card" aria-hidden="true">
      <div className="skeleton" style={{ height: 180, marginBottom: 12 }} />
      <div className="skeleton" style={{ height: 20, width: "60%", marginBottom: 8 }} />
      <div className="skeleton" style={{ height: 16, width: "40%" }} />
    </div>
  );
}

export function LoadingState({ count = 3 }: { count?: number }) {
  return (
    <div className="grid" aria-busy="true" aria-label="Загрузка">
      {Array.from({ length: count }, (_, index) => (
        <SkeletonCard key={index} />
      ))}
    </div>
  );
}

export function EmptyState({
  message,
  actionLabel,
  onAction,
}: {
  message: string;
  actionLabel?: string;
  onAction?: () => void;
}) {
  return (
    <div className="state">
      <p>{message}</p>
      {actionLabel && onAction ? (
        <button className="btn btn--secondary" onClick={onAction}>
          {actionLabel}
        </button>
      ) : null}
    </div>
  );
}

export function ErrorState({ onRetry }: { onRetry: () => void }) {
  return (
    <div className="state">
      <p>Не удалось загрузить</p>
      <button className="btn btn--secondary" onClick={onRetry}>
        Повторить
      </button>
    </div>
  );
}

export function Lightbox({
  photos,
  index,
  onClose,
  onPrev,
  onNext,
}: {
  photos: { url: string; alt: string | null }[];
  index: number;
  onClose: () => void;
  onPrev: () => void;
  onNext: () => void;
}) {
  const photo = photos[index];
  return (
    <div
      className="lightbox"
      role="dialog"
      aria-modal="true"
      aria-label={photo.alt ?? "Фото"}
      onClick={onClose}
    >
      <button
        type="button"
        className="lightbox__arrow"
        aria-label="Предыдущее фото"
        disabled={index <= 0}
        onClick={(event) => {
          event.stopPropagation();
          onPrev();
        }}
      >
        ‹
      </button>
      <img src={photo.url} alt={photo.alt ?? ""} />
      <button
        type="button"
        className="lightbox__arrow"
        aria-label="Следующее фото"
        disabled={index >= photos.length - 1}
        onClick={(event) => {
          event.stopPropagation();
          onNext();
        }}
      >
        ›
      </button>
    </div>
  );
}

export function StatusBadge({ status }: { status: string }) {
  const published = status === "published";
  return (
    <span className={published ? "status status--published" : "status status--draft"}>
      {published ? "Опубликована" : "Черновик"}
    </span>
  );
}
