import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";

import { api, ApiError } from "../../shared/api";
import { Field, TextInput } from "../../shared/ui";

export default function LoginPage() {
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(() =>
    sessionStorage.getItem("tropa.sessionExpired")
      ? "Сессия завершена. Войдите снова"
      : null,
  );
  const [loading, setLoading] = useState(false);

  async function handleSubmit(event: React.FormEvent) {
    event.preventDefault();
    setError(null);
    setLoading(true);
    try {
      await api.login(email, password);
      sessionStorage.removeItem("tropa.sessionExpired");
      navigate("/admin", { replace: true });
    } catch (caught) {
      if (caught instanceof ApiError) {
        if (caught.status === 423) {
          setError("Вход заблокирован на 15 минут");
        } else if (caught.status === 401) {
          setError("Неверный email или пароль");
        } else {
          setError("Неверный email или пароль");
        }
      } else {
        setError("Неверный email или пароль");
      }
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="page" style={{ maxWidth: 420, margin: "40px auto" }}>
      <h1>Вход для администратора</h1>
      {error ? (
        <div className="notice notice--error" role="alert">
          {error}
        </div>
      ) : null}
      <form onSubmit={handleSubmit}>
        <Field label="Email" htmlFor="email">
          <TextInput id="email" type="email" value={email} onChange={setEmail} />
        </Field>
        <Field label="Пароль" htmlFor="password">
          <TextInput id="password" type="password" value={password} onChange={setPassword} />
        </Field>
        <button className="btn btn--primary" type="submit" disabled={loading}>
          {loading ? "Вход…" : "Войти"}
        </button>
      </form>
      <p className="small" style={{ marginTop: 16 }}>
        <Link to="/">На главную</Link>
      </p>
    </div>
  );
}
