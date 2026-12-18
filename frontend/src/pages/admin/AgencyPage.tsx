import { useState } from "react";
import { Link } from "react-router-dom";

import { api, ApiError } from "../../shared/api";
import type { Agency } from "../../shared/types";
import { useAsync } from "../../shared/useAsync";
import { Field, TextInput } from "../../shared/ui";

export default function AgencyPage() {
  const { state, reload } = useAsync(() => api.adminAgencies(), "admin-agencies");
  const [name, setName] = useState("");
  const [phone, setPhone] = useState("");
  const [email, setEmail] = useState("");
  const [website, setWebsite] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  async function handleSubmit(event: React.FormEvent) {
    event.preventDefault();
    setError(null);
    setMessage(null);
    try {
      await api.createAgency({
        name,
        phone: phone || null,
        email: email || null,
        website: website || null,
      });
      setName("");
      setPhone("");
      setEmail("");
      setWebsite("");
      setMessage("Агентство сохранено");
      reload();
    } catch (caught) {
      if (caught instanceof ApiError && caught.fields.length > 0) {
        setError(caught.fields[0].message);
      } else {
        setError("Укажите хотя бы один контакт");
      }
    }
  }

  return (
    <div className="page">
      <h1>Агентство</h1>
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
      </div>

      {message ? <div className="notice notice--success">{message}</div> : null}
      {error ? (
        <div className="notice notice--error" role="alert">
          {error}
        </div>
      ) : null}

      <section className="card" style={{ marginBottom: 16 }}>
        <h2>Новое агентство</h2>
        <form onSubmit={handleSubmit}>
          <div className="form-grid">
            <Field label="Название">
              <TextInput value={name} onChange={setName} />
            </Field>
            <Field label="Телефон">
              <TextInput value={phone} onChange={setPhone} />
            </Field>
            <Field label="Email">
              <TextInput value={email} onChange={setEmail} />
            </Field>
            <Field label="Сайт">
              <TextInput value={website} onChange={setWebsite} />
            </Field>
          </div>
          <button className="btn btn--primary" type="submit">
            Сохранить
          </button>
        </form>
      </section>

      <section className="card">
        <h2>Агентства</h2>
        {state.status === "loading" ? (
          <p className="muted">Загрузка…</p>
        ) : state.status === "error" ? (
          <p className="muted">Не удалось загрузить</p>
        ) : (
          <ul>
            {state.data?.items.map((agency: Agency) => (
              <li key={agency.id}>
                {agency.name} — {agency.phone ?? agency.email ?? agency.website ?? "без контактов"}
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
