import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";

import { api, ApiError } from "../../shared/api";
import type { AgencyRef, AdminPlace, IdName } from "../../shared/types";
import { Field, Select, TextInput } from "../../shared/ui";

const SECTION = "Что включено и что оплачивается отдельно";

function toIso(local: string): string {
  return new Date(local).toISOString();
}

export default function ExcursionFormPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const excursionId = id ? Number(id) : null;

  const [agencies, setAgencies] = useState<AgencyRef[]>([]);
  const [places, setPlaces] = useState<AdminPlace[]>([]);
  const [cities, setCities] = useState<IdName[]>([]);

  const [agencyId, setAgencyId] = useState("");
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [price, setPrice] = useState("");
  const [duration, setDuration] = useState("");
  const [hasMeal, setHasMeal] = useState(false);
  const [placeIds, setPlaceIds] = useState<number[]>([]);
  const [dates, setDates] = useState<string[]>([]);
  const [dateInput, setDateInput] = useState("");
  const [photoFile, setPhotoFile] = useState<File | null>(null);
  const [photos, setPhotos] = useState<{ id: number; url: string; alt: string | null }[]>([]);
  const [fileInputKey, setFileInputKey] = useState(0);

  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});
  const [blockers, setBlockers] = useState<string[]>([]);
  const [message, setMessage] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [savedId, setSavedId] = useState<number | null>(excursionId);

  useEffect(() => {
    api.adminAgencies().then((r) => setAgencies(r.items)).catch(() => undefined);
    api.adminPlaces().then((r) => setPlaces(r.items)).catch(() => undefined);
    api.adminCities().then((r) => setCities(r.items)).catch(() => undefined);
  }, []);

  useEffect(() => {
    if (!excursionId) {
      return;
    }
    api
      .adminExcursion(excursionId)
      .then((excursion) => {
        setAgencyId(String(excursion.agency_id));
        setTitle(excursion.title);
        setDescription(excursion.description);
        setPrice(String(excursion.price_rub));
        setDuration(String(excursion.duration_hours));
        setHasMeal(excursion.has_meal);
        setPlaceIds(excursion.place_ids);
        setDates(excursion.dates.map((value) => value.slice(0, 16)));
        setSavedId(excursion.id);
        setPhotos(excursion.photos);
      })
      .catch(() => undefined);
  }, [excursionId]);

  function buildBody() {
    return {
      agency_id: Number(agencyId),
      title,
      description,
      price_rub: Number(price),
      duration_hours: Number(duration),
      has_meal: hasMeal,
      place_ids: placeIds,
      dates: dates.map(toIso),
    };
  }

  function applyError(error: unknown) {
    setBlockers([]);
    if (error instanceof ApiError) {
      if (error.status === 409) {
        setBlockers(error.fields.map((f) => f.message));
        return;
      }
      const mapped: Record<string, string> = {};
      error.fields.forEach((f) => {
        mapped[f.field] = f.message;
      });
      setFieldErrors(mapped);
    }
  }

  async function saveDraft() {
    setSaving(true);
    setFieldErrors({});
    setMessage(null);
    setBlockers([]);
    try {
      if (savedId) {
        await api.patchExcursion(savedId, buildBody());
        setMessage("Черновик сохранён");
      } else {
        const created = await api.createExcursion(buildBody());
        setSavedId(created.id);
        setMessage("Черновик создан");
        navigate(`/admin/excursions/${created.id}`, { replace: true });
      }
    } catch (error) {
      applyError(error);
    } finally {
      setSaving(false);
    }
  }

  async function publish() {
    if (!savedId) {
      setMessage("Сначала сохраните черновик");
      return;
    }
    setSaving(true);
    setBlockers([]);
    setMessage(null);
    try {
      await api.publishExcursion(savedId);
      setMessage("Экскурсия опубликована");
    } catch (error) {
      applyError(error);
    } finally {
      setSaving(false);
    }
  }

  async function addPhoto() {
    if (!savedId || !photoFile) {
      return;
    }
    try {
      const photo = await api.addPhoto(savedId, photoFile);
      setPhotos((prev) => [...prev, photo]);
      setPhotoFile(null);
      setFileInputKey((value) => value + 1);
    } catch (error) {
      applyError(error);
    }
  }

  async function removePhoto(photoId: number) {
    if (!savedId) {
      return;
    }
    try {
      await api.deletePhoto(savedId, photoId);
      setPhotos((prev) => prev.filter((photo) => photo.id !== photoId));
    } catch (error) {
      applyError(error);
    }
  }

  return (
    <div className="page">
      <h1>{savedId ? "Экскурсия" : "Новая экскурсия"}</h1>
      <p className="small">
        <Link to="/admin">К списку экскурсий</Link>
      </p>

      {message ? <div className="notice notice--success">{message}</div> : null}
      {blockers.length > 0 ? (
        <div className="notice notice--error" role="alert">
          <p>Публикация невозможна: заполните обязательные поля</p>
          <ul>
            {blockers.map((text, index) => (
              <li key={index}>{text}</li>
            ))}
          </ul>
        </div>
      ) : null}

      <div className="form-grid">
        <Field label="Агентство" error={fieldErrors.agency_id}>
          <Select
            value={agencyId}
            onChange={setAgencyId}
            options={[
              { value: "", label: "Выберите агентство" },
              ...agencies.map((a) => ({ value: String(a.id), label: a.name })),
            ]}
          />
        </Field>
        <Field label="Название" error={fieldErrors.title}>
          <TextInput value={title} onChange={setTitle} />
        </Field>
        <Field label="Цена, ₽" error={fieldErrors.price_rub}>
          <TextInput value={price} onChange={setPrice} inputMode="numeric" />
        </Field>
        <Field label="Длительность, ч" error={fieldErrors.duration_hours}>
          <TextInput value={duration} onChange={setDuration} inputMode="numeric" />
        </Field>
      </div>

      <Field label="Описание" error={fieldErrors.description}>
        <textarea
          className="field__input"
          style={{ minHeight: 120, padding: 12 }}
          value={description}
          onChange={(event) => setDescription(event.target.value)}
        />
      </Field>
      <p className="small muted">Включите раздел «{SECTION}».</p>

      <label className="field" style={{ display: "flex", gap: 8, alignItems: "center" }}>
        <input type="checkbox" checked={hasMeal} onChange={(e) => setHasMeal(e.target.checked)} />
        Питание включено
      </label>

      <h2>Места</h2>
      <div className="chips">
        {places.map((place) => {
          const active = placeIds.includes(place.id);
          const city = cities.find((c) => c.id === place.city_id);
          return (
            <button
              key={place.id}
              type="button"
              className={active ? "chip chip--active" : "chip"}
              onClick={() =>
                setPlaceIds((prev) =>
                  prev.includes(place.id)
                    ? prev.filter((value) => value !== place.id)
                    : [...prev, place.id],
                )
              }
            >
              {place.name}
              {city ? ` (${city.name})` : ""}
            </button>
          );
        })}
      </div>

      <h2 style={{ marginTop: 16 }}>Даты и время</h2>
      <div style={{ display: "flex", gap: 8, alignItems: "flex-end", flexWrap: "wrap" }}>
        <Field label="Дата и время">
          <TextInput type="datetime-local" value={dateInput} onChange={setDateInput} />
        </Field>
        <button
          type="button"
          className="btn btn--secondary"
          style={{ marginBottom: 12 }}
          onClick={() => {
            if (dateInput) {
              setDates((prev) => [...prev, dateInput]);
              setDateInput("");
            }
          }}
        >
          Добавить дату
        </button>
      </div>
      <ul>
        {dates.map((value, index) => (
          <li key={`${value}-${index}`}>
            {value}{" "}
            <button
              type="button"
              className="btn btn--secondary"
              onClick={() => setDates((prev) => prev.filter((_, i) => i !== index))}
            >
              Убрать
            </button>
          </li>
        ))}
      </ul>

      <h2>Фото</h2>
      <p className="small muted">Загружено фото: {photos.length} из 10</p>
      {photos.length >= 10 ? (
        <div className="notice notice--warning" role="alert">
          Достигнут лимит в 10 фото. Чтобы добавить другое, сначала удалите одно из загруженных.
        </div>
      ) : null}
      {photos.length > 0 ? (
        <div style={{ display: "grid", gap: 12, marginBottom: 16 }}>
          {photos.map((photo) => (
            <div key={photo.id} className="card" style={{ padding: 12 }}>
              <img
                src={photo.url}
                alt={photo.alt ?? title}
                className="photo"
                style={{ width: "100%", aspectRatio: "4 / 3" }}
              />
              <button
                type="button"
                className="btn btn--secondary"
                style={{ marginTop: 12, width: "100%" }}
                onClick={() => removePhoto(photo.id)}
              >
                Удалить
              </button>
            </div>
          ))}
        </div>
      ) : null}
      {savedId ? (
        <div style={{ display: "flex", gap: 8, alignItems: "flex-end", flexWrap: "wrap" }}>
          <Field label="Фото">
            <input
              key={fileInputKey}
              type="file"
              accept="image/png,image/jpeg,image/webp"
              onChange={(e) => setPhotoFile(e.target.files?.[0] ?? null)}
            />
          </Field>
          <button
            type="button"
            className="btn btn--secondary"
            style={{ marginBottom: 12 }}
            onClick={addPhoto}
            disabled={!photoFile || photos.length >= 10}
          >
            Добавить фото
          </button>
        </div>
      ) : (
        <p className="small muted">Сначала сохраните черновик, чтобы добавить фото.</p>
      )}

      <div style={{ display: "flex", gap: 8, marginTop: 16, flexWrap: "wrap" }}>
        <button className="btn btn--secondary" onClick={saveDraft} disabled={saving}>
          Сохранить черновик
        </button>
        <button className="btn btn--primary" onClick={publish} disabled={saving}>
          Опубликовать
        </button>
      </div>
    </div>
  );
}
