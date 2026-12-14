// HTTP-клиент к backend (docs/api.md). Фронт не ходит в БД и не знает SQL.
import type {
  AdminCity,
  AdminExcursion,
  AdminExcursionItem,
  AdminPlace,
  Agency,
  AgencyRef,
  AuditItem,
  City,
  CompareResult,
  Country,
  ExcursionCard,
  ExcursionPage,
  IdName,
  Sort,
} from "./types";

const BASE = import.meta.env.VITE_API_BASE ?? "/api/v1";

export interface ApiFieldError {
  field: string;
  message: string;
}

export class ApiError extends Error {
  readonly status: number;
  readonly code: string;
  readonly fields: ApiFieldError[];

  constructor(
    status: number,
    code: string,
    message: string,
    fields: ApiFieldError[] = [],
  ) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.fields = fields;
  }
}

interface RequestOptions {
  method?: string;
  body?: unknown | FormData;
  signal?: AbortSignal;
}

async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const isFormData = options.body instanceof FormData;
  const response = await fetch(`${BASE}${path}`, {
    method: options.method ?? "GET",
    credentials: "include",
    headers:
      options.body === undefined || isFormData
        ? {}
        : { "Content-Type": "application/json" },
    body: (
      options.body === undefined
        ? undefined
        : isFormData
          ? options.body
          : JSON.stringify(options.body)
    ) as BodyInit | undefined,
    signal: options.signal,
  });

  if (response.status === 204) {
    return undefined as T;
  }

  const text = await response.text();
  const data: unknown = text ? JSON.parse(text) : null;

  if (!response.ok) {
    const payload = data as
      | { error?: { code?: string; message?: string; fields?: ApiFieldError[] } }
      | null;
    throw new ApiError(
      response.status,
      payload?.error?.code ?? "internal_error",
      payload?.error?.message ?? "Внутренняя ошибка сервера",
      payload?.error?.fields ?? [],
    );
  }
  return data as T;
}

function query(params: Record<string, string | number | undefined | null>): string {
  const search = new URLSearchParams();
  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== "") {
      search.set(key, String(value));
    }
  });
  const result = search.toString();
  return result ? `?${result}` : "";
}

export interface SearchParams {
  place_id: number;
  date?: string | null;
  agency_id?: number | null;
  price_from?: number | null;
  price_to?: number | null;
  sort?: Sort;
  page?: number;
}

export const api = {
  // Гостевые чтения (Б-1…Б-3)
  countries: () => request<{ items: Country[] }>("/geo/countries"),
  cities: (countryId: number) =>
    request<{ items: City[] }>(`/geo/cities${query({ country_id: countryId })}`),
  places: (cityId: number) =>
    request<{ items: IdName[] }>(`/geo/places${query({ city_id: cityId })}`),
  agencies: () => request<{ items: AgencyRef[] }>("/agencies"),
  excursions: (params: SearchParams, signal?: AbortSignal) =>
    request<ExcursionPage>(
      `/excursions${query({
        place_id: params.place_id,
        date: params.date ?? undefined,
        agency_id: params.agency_id ?? undefined,
        price_from: params.price_from ?? undefined,
        price_to: params.price_to ?? undefined,
        sort: params.sort,
        page: params.page,
      })}`,
      { signal },
    ),
  excursion: (id: number) => request<ExcursionCard>(`/excursions/${id}`),
  compare: (ids: number[]) =>
    request<CompareResult>(`/excursions/compare${query({ ids: ids.join(",") })}`),
  postEvent: (type: string, excursionId?: number) =>
    request<void>("/events", {
      method: "POST",
      body: { type, excursion_id: excursionId ?? null },
    }),

  // Администратор (Б-4, Б-5, Б-6)
  login: (email: string, password: string) =>
    request<{ email: string }>("/admin/session", {
      method: "POST",
      body: { email, password },
    }),
  session: () => request<{ email: string }>("/admin/session"),
  logout: () => request<void>("/admin/session", { method: "DELETE" }),

  adminExcursions: () => request<{ items: AdminExcursionItem[] }>("/admin/excursions"),
  adminExcursion: (id: number) => request<AdminExcursion>(`/admin/excursions/${id}`),
  createExcursion: (body: unknown) =>
    request<{ id: number }>("/admin/excursions", { method: "POST", body }),
  patchExcursion: (id: number, body: unknown) =>
    request<{ id: number }>(`/admin/excursions/${id}`, { method: "PATCH", body }),
  publishExcursion: (id: number) =>
    request<{ status: string }>(`/admin/excursions/${id}/publish`, { method: "POST" }),
  unpublishExcursion: (id: number) =>
    request<{ status: string }>(`/admin/excursions/${id}/unpublish`, { method: "POST" }),
  addPhoto: (id: number, file: File, alt?: string) => {
    const body = new FormData();
    body.append("file", file);
    if (alt) {
      body.append("alt", alt);
    }
    return request<{ id: number; url: string; alt: string | null }>(
      `/admin/excursions/${id}/photos`,
      { method: "POST", body },
    );
  },
  deletePhoto: (excursionId: number, photoId: number) =>
    request<void>(`/admin/excursions/${excursionId}/photos/${photoId}`, { method: "DELETE" }),

  adminAgencies: () => request<{ items: Agency[] }>("/admin/agencies"),
  createAgency: (body: unknown) =>
    request<Agency>("/admin/agencies", { method: "POST", body }),
  patchAgency: (id: number, body: unknown) =>
    request<Agency>(`/admin/agencies/${id}`, { method: "PATCH", body }),

  adminCountries: () => request<{ items: Country[] }>("/admin/countries"),
  createCountry: (name: string) =>
    request<Country>("/admin/countries", { method: "POST", body: { name } }),
  adminCities: (countryId?: number) =>
    request<{ items: AdminCity[] }>(
      `/admin/cities${query({ country_id: countryId })}`,
    ),
  createCity: (body: unknown) =>
    request<AdminCity>("/admin/cities", { method: "POST", body }),
  adminPlaces: (cityId?: number) =>
    request<{ items: AdminPlace[] }>(`/admin/places${query({ city_id: cityId })}`),
  createPlace: (body: unknown) =>
    request<AdminPlace>("/admin/places", { method: "POST", body }),

  audit: (entityType?: string) =>
    request<{ items: AuditItem[]; total: number; page: number; per_page: number }>(
      `/admin/audit${query({ entity_type: entityType })}`,
    ),
};
