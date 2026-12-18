import { useEffect, useMemo, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";

import { addToCompare, isCompared, useCompareIds } from "../features/comparison/store";
import { api } from "../shared/api";
import { formatDuration, formatPrice, formatDate } from "../shared/formatters";
import type { AgencyRef, City, Country, ExcursionItem, IdName, Sort } from "../shared/types";
import { useAsync } from "../shared/useAsync";
import {
  CompareBar,
  EmptyState,
  ErrorState,
  Field,
  Header,
  LoadingState,
  Rating,
  Select,
  TextInput,
} from "../shared/ui";

interface Query {
  place_id: number;
  date: string | null;
  agency_id: number | null;
  price_from: number | null;
  price_to: number | null;
  sort: Sort;
  page: number;
}

const SORT_OPTIONS = [
  { value: "price", label: "Сначала дешёвые" },
  { value: "rating", label: "По рейтингу" },
  { value: "nearest_date", label: "По ближайшей дате" },
];

function validatePrice(value: string): string | undefined {
  if (value === "") {
    return undefined;
  }
  if (!/^\d+$/.test(value) || Number(value) <= 0) {
    return "Укажите целое число больше 0";
  }
  return undefined;
}

function ExcursionCard({ item, onAdd, searchParams }: { item: ExcursionItem; onAdd: (id: number) => void; searchParams: URLSearchParams }) {
  const [photoFailed, setPhotoFailed] = useState(false);
  const compared = isCompared(item.id);

  return (
    <article className="card">
      {item.photo_url && !photoFailed ? (
        <img
          className="photo"
          src={item.photo_url}
          alt={item.title}
          onError={() => setPhotoFailed(true)}
        />
      ) : (
        <div className="photo-fallback" role="img" aria-label="Фото недоступно">
          <span>Фото недоступно</span>
        </div>
      )}
      <h2 style={{ marginTop: 12 }}>
        <Link to={`/excursions/${item.id}?${searchParams.toString()}`}>{item.title}</Link>
      </h2>
      <p className="small muted" style={{ margin: 0 }}>
        {item.agency.name}
      </p>
      <p className="small" style={{ margin: "8px 0" }}>
        <Rating value={item.rating.value} reviewsCount={item.rating.reviews_count} />
        {" · "}
        {formatDuration(item.duration_hours)}
        {" · "}
        {formatDate(item.nearest_date.starts_at)}
      </p>
      <p style={{ margin: "8px 0" }}>
        <span className="price">{formatPrice(item.price_rub)}</span>{" "}
        <span className="small muted">за человека</span>
      </p>
      <button
        className="btn btn--secondary"
        onClick={() => onAdd(item.id)}
        disabled={compared}
      >
        {compared ? "В сравнении" : "Добавить к сравнению"}
      </button>
    </article>
  );
}

export default function SearchPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const navigate = useNavigate();
  const compareIds = useCompareIds();

  const [countries, setCountries] = useState<Country[]>([]);
  const [cities, setCities] = useState<City[]>([]);
  const [places, setPlaces] = useState<IdName[]>([]);
  const [agencies, setAgencies] = useState<AgencyRef[]>([]);

  const [countryId, setCountryId] = useState(searchParams.get("country_id") ?? "");
  const [cityId, setCityId] = useState(searchParams.get("city_id") ?? "");
  const [placeId, setPlaceId] = useState(searchParams.get("place_id") ?? "");
  const [date, setDate] = useState(searchParams.get("date") ?? "");
  const [agencyId, setAgencyId] = useState(searchParams.get("agency_id") ?? "");
  const [priceFrom, setPriceFrom] = useState(searchParams.get("price_from") ?? "");
  const [priceTo, setPriceTo] = useState(searchParams.get("price_to") ?? "");
  const [sort, setSort] = useState<Sort>((searchParams.get("sort") as Sort) || "price");
  const [page, setPage] = useState(Number(searchParams.get("page") ?? "1") || 1);
  const [limitNotice, setLimitNotice] = useState(false);

  useEffect(() => {
    api.countries().then((result) => setCountries(result.items)).catch(() => undefined);
    api.agencies().then((result) => setAgencies(result.items)).catch(() => undefined);
  }, []);

  useEffect(() => {
    if (!countryId) {
      setCities([]);
      return;
    }
    api.cities(Number(countryId)).then((result) => setCities(result.items)).catch(() => undefined);
  }, [countryId]);

  useEffect(() => {
    if (!cityId) {
      setPlaces([]);
      return;
    }
    api.places(Number(cityId)).then((result) => setPlaces(result.items)).catch(() => undefined);
  }, [cityId]);

  const priceFromError = validatePrice(priceFrom);
  const priceToError = validatePrice(priceTo);
  const priceOrderError =
    !priceFromError && !priceToError && priceFrom && priceTo && Number(priceFrom) > Number(priceTo)
      ? "От не может быть больше До"
      : undefined;

  const query: Query | null = useMemo(() => {
    if (!placeId || priceFromError || priceToError || priceOrderError) {
      return null;
    }
    return {
      place_id: Number(placeId),
      date: date || null,
      agency_id: agencyId ? Number(agencyId) : null,
      price_from: priceFrom ? Number(priceFrom) : null,
      price_to: priceTo ? Number(priceTo) : null,
      sort,
      page,
    };
  }, [placeId, date, agencyId, priceFrom, priceTo, sort, page, priceFromError, priceToError, priceOrderError]);

  // ФТ-10: параметры и страница отражаются в адресе.
  useEffect(() => {
    const next = new URLSearchParams();
    if (countryId) next.set("country_id", countryId);
    if (cityId) next.set("city_id", cityId);
    if (placeId) next.set("place_id", placeId);
    if (date) next.set("date", date);
    if (agencyId) next.set("agency_id", agencyId);
    if (priceFrom) next.set("price_from", priceFrom);
    if (priceTo) next.set("price_to", priceTo);
    next.set("sort", sort);
    next.set("page", String(page));
    setSearchParams(next, { replace: true });
  }, [countryId, cityId, placeId, date, agencyId, priceFrom, priceTo, sort, page, setSearchParams]);

  const { state, reload } = useAsync(
    () => (query ? api.excursions(query) : Promise.resolve(null)),
    JSON.stringify(query),
  );

  function resetFilters() {
    setCountryId("");
    setCityId("");
    setPlaceId("");
    setDate("");
    setAgencyId("");
    setPriceFrom("");
    setPriceTo("");
    setSort("price");
    setPage(1);
    setLimitNotice(false);
  }

  function handleCompare() {
    if (compareIds.length >= 2) {
      navigate("/compare");
    }
  }

  function handleAdd(id: number) {
    const result = addToCompare(id);
    if (!result.ok && result.reason === "limit") {
      setLimitNotice(true);
    }
  }

  const total = state.status === "success" && state.data ? state.data.total : 0;
  const items = state.status === "success" && state.data ? state.data.items : [];
  const lastPage = Math.max(1, Math.ceil(total / 20));

  return (
    <div className="page">
      <Header compareCount={compareIds.length} />

      <section className="card" style={{ marginBottom: 16 }}>
        <h1>Поиск экскурсий</h1>
        <div className="form-grid">
          <Field label="Страна" htmlFor="country">
            <Select
              id="country"
              value={countryId}
              onChange={(value) => {
                setCountryId(value);
                setCityId("");
                setPlaceId("");
              }}
              options={[
                { value: "", label: "Выберите страну" },
                ...countries.map((c) => ({ value: String(c.id), label: c.name })),
              ]}
            />
          </Field>
          <Field label="Город" htmlFor="city">
            <Select
              id="city"
              value={cityId}
              onChange={(value) => {
                setCityId(value);
                setPlaceId("");
              }}
              options={[
                { value: "", label: "Выберите город" },
                ...cities.map((c) => ({ value: String(c.id), label: c.name })),
              ]}
            />
          </Field>
          <Field label="Место" htmlFor="place">
            <Select
              id="place"
              value={placeId}
              onChange={(value) => {
                setPlaceId(value);
                setPage(1);
              }}
              options={[
                { value: "", label: "Выберите место" },
                ...places.map((p) => ({ value: String(p.id), label: p.name })),
              ]}
            />
          </Field>
          <Field label="Дата" htmlFor="date">
            <TextInput id="date" type="date" value={date} onChange={(v) => { setDate(v); setPage(1); }} />
          </Field>
          <Field label="Агентство" htmlFor="agency">
            <Select
              id="agency"
              value={agencyId}
              onChange={(value) => {
                setAgencyId(value);
                setPage(1);
              }}
              options={[
                { value: "", label: "Все агентства" },
                ...agencies.map((a) => ({ value: String(a.id), label: a.name })),
              ]}
            />
          </Field>
          <Field label="Сортировка" htmlFor="sort">
            <Select
              id="sort"
              value={sort}
              onChange={(value) => {
                setSort(value as Sort);
                setPage(1);
              }}
              options={SORT_OPTIONS}
            />
          </Field>
          <Field label="Цена от" error={priceFromError}>
            <TextInput value={priceFrom} onChange={(v) => { setPriceFrom(v); setPage(1); }} inputMode="numeric" />
          </Field>
          <Field label="Цена до" error={priceToError ?? priceOrderError}>
            <TextInput value={priceTo} onChange={(v) => { setPriceTo(v); setPage(1); }} inputMode="numeric" />
          </Field>
        </div>
      </section>

      {limitNotice ? (
        <div className="notice notice--warning" role="alert">
          Можно сравнить не более 4 экскурсий
        </div>
      ) : null}

      {!placeId ? (
        <EmptyState message="Выберите место, чтобы увидеть экскурсии" />
      ) : state.status === "loading" ? (
        <LoadingState />
      ) : state.status === "error" ? (
        <ErrorState onRetry={reload} />
      ) : items.length === 0 ? (
        <EmptyState message="Ничего не найдено" actionLabel="Сбросить фильтры" onAction={resetFilters} />
      ) : (
        <>
          <h2>Найдено {total} экскурсий</h2>
          <div className="grid">
            {items.map((item) => (
              <ExcursionCard key={item.id} item={item} onAdd={handleAdd} searchParams={searchParams} />
            ))}
          </div>

          {lastPage > 1 ? (
            <div className="compare-bar" style={{ justifyContent: "center", gap: 16 }}>
              <button
                className="btn btn--secondary"
                disabled={page <= 1}
                onClick={() => setPage((value) => Math.max(1, value - 1))}
              >
                Назад
              </button>
              <span>
                Страница {page} из {lastPage}
              </span>
              <button
                className="btn btn--secondary"
                disabled={page >= lastPage}
                onClick={() => setPage((value) => value + 1)}
              >
                Вперёд
              </button>
            </div>
          ) : null}

          <CompareBar count={compareIds.length} onCompare={handleCompare} disabled={compareIds.length < 2} />
        </>
      )}

      <p className="small muted" style={{ marginTop: 16 }}>
        Демонстрационные данные. Цена и расписание по данным агентства, уточняйте.
      </p>
    </div>
  );
}
