import { useState } from "react";
import { Link } from "react-router-dom";

import { api, ApiError } from "../../shared/api";
import { useAsync } from "../../shared/useAsync";
import { Field, Select, TextInput } from "../../shared/ui";

export default function ReferencePage() {
  const { state, reload } = useAsync(
    () =>
      Promise.all([api.adminCountries(), api.adminCities(), api.adminPlaces()]).then(
        ([countries, cities, places]) => ({
          countries: countries.items,
          cities: cities.items,
          places: places.items,
        }),
      ),
    "admin-reference",
  );

  const data = state.status === "success" ? state.data : undefined;

  const [countryName, setCountryName] = useState("");
  const [cityName, setCityName] = useState("");
  const [cityCountryId, setCityCountryId] = useState("");
  const [cityTimezone, setCityTimezone] = useState("");
  const [placeName, setPlaceName] = useState("");
  const [placeCityId, setPlaceCityId] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  async function run(action: () => Promise<unknown>, success: string) {
    setError(null);
    setMessage(null);
    try {
      await action();
      setMessage(success);
      reload();
    } catch (caught) {
      if (caught instanceof ApiError && caught.fields.length > 0) {
        setError(caught.fields[0].message);
      } else {
        setError("Проверьте параметры");
      }
    }
  }

  return (
    <div className="page">
      <h1>Справочник</h1>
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

      <div className="grid">
        <section className="card">
          <h2>Страны</h2>
          <Field label="Название страны">
            <TextInput value={countryName} onChange={setCountryName} />
          </Field>
          <button
            className="btn btn--primary"
            onClick={() =>
              run(async () => {
                await api.createCountry(countryName);
                setCountryName("");
              }, "Страна добавлена")
            }
          >
            Добавить страну
          </button>
          <ul>
            {data?.countries.map((country) => (
              <li key={country.id}>{country.name}</li>
            ))}
          </ul>
        </section>

        <section className="card">
          <h2>Города</h2>
          <Field label="Страна">
            <Select
              value={cityCountryId}
              onChange={setCityCountryId}
              options={[
                { value: "", label: "Выберите страну" },
                ...(data?.countries ?? []).map((c) => ({
                  value: String(c.id),
                  label: c.name,
                })),
              ]}
            />
          </Field>
          <Field label="Название города">
            <TextInput value={cityName} onChange={setCityName} />
          </Field>
          <Field label="Часовой пояс">
            <TextInput value={cityTimezone} onChange={setCityTimezone} placeholder="Asia/Yekaterinburg" />
          </Field>
          <button
            className="btn btn--primary"
            onClick={() =>
              run(async () => {
                await api.createCity({
                  country_id: Number(cityCountryId),
                  name: cityName,
                  timezone: cityTimezone,
                });
                setCityName("");
                setCityTimezone("");
              }, "Город добавлен")
            }
          >
            Добавить город
          </button>
          <ul>
            {data?.cities.map((city) => (
              <li key={city.id}>
                {city.name} — {city.timezone}
              </li>
            ))}
          </ul>
        </section>

        <section className="card">
          <h2>Места</h2>
          <Field label="Город">
            <Select
              value={placeCityId}
              onChange={setPlaceCityId}
              options={[
                { value: "", label: "Выберите город" },
                ...(data?.cities ?? []).map((c) => ({
                  value: String(c.id),
                  label: c.name,
                })),
              ]}
            />
          </Field>
          <Field label="Название места">
            <TextInput value={placeName} onChange={setPlaceName} />
          </Field>
          <button
            className="btn btn--primary"
            onClick={() =>
              run(async () => {
                await api.createPlace({ city_id: Number(placeCityId), name: placeName });
                setPlaceName("");
              }, "Место добавлено")
            }
          >
            Добавить место
          </button>
          <ul>
            {data?.places.map((place) => (
              <li key={place.id}>{place.name}</li>
            ))}
          </ul>
        </section>
      </div>
    </div>
  );
}
