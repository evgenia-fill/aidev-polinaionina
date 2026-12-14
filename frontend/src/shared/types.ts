// Типы ответов API — docs/api.md. Поля в snake_case, как отдаёт backend.

export interface IdName {
  id: number;
  name: string;
}

export interface City {
  id: number;
  name: string;
  timezone: string;
}

export interface AgencyRef {
  id: number;
  name: string;
}

export interface Rating {
  value: number | null;
  reviews_count: number;
}

export interface NearestDate {
  starts_at: string;
  timezone: string;
}

export interface ExcursionItem {
  id: number;
  title: string;
  agency: AgencyRef;
  price_rub: number;
  duration_hours: number;
  rating: Rating;
  nearest_date: NearestDate;
  photo_url: string | null;
}

export type Sort = "price" | "rating" | "nearest_date";

export interface QueryEcho {
  place_id: number;
  date: string | null;
  agency_id: number | null;
  price_from: number | null;
  price_to: number | null;
  sort: Sort;
  page: number;
}

export interface ExcursionPage {
  query: QueryEcho;
  total: number;
  page: number;
  per_page: number;
  items: ExcursionItem[];
}

export interface Contacts {
  phone?: string | null;
  email?: string | null;
  website?: string | null;
}

export interface ReviewItem {
  score: number;
  text: string | null;
  created_at: string;
}

export interface ExcursionCard {
  id: number;
  title: string;
  status: string;
  agency: { id: number; name: string; contacts: Contacts };
  description: string;
  price_rub: number;
  duration_hours: number;
  has_meal: boolean;
  places: { id: number; name: string; position: number }[];
  dates: NearestDate[];
  photos: { id: number; url: string; alt: string | null }[];
  rating: Rating;
  reviews: { demo: boolean; items: ReviewItem[] };
}

export interface CompareItem {
  id: number;
  title: string;
  price_rub: number;
  duration_hours: number;
  has_meal: boolean;
  places: string[];
  rating: Rating;
  nearest_date: NearestDate;
}

export interface CompareResult {
  items: CompareItem[];
  removed: { id: number; reason: string; message: string }[];
}

export interface ApiFieldError {
  field: string;
  message: string;
}

// --- Администратор ----------------------------------------------------------

export interface AdminExcursion {
  id: number;
  title: string;
  status: string;
  agency_id: number;
  description: string;
  price_rub: number;
  duration_hours: number;
  has_meal: boolean;
  place_ids: number[];
  dates: string[];
  photos: { id: number; url: string; alt: string | null }[];
}

export interface AdminExcursionItem {
  id: number;
  title: string;
  agency: AgencyRef;
  status: string;
  price_rub: number;
  duration_hours: number;
  nearest_date: string | null;
}

export interface Agency {
  id: number;
  name: string;
  phone: string | null;
  email: string | null;
  website: string | null;
}

export interface Country {
  id: number;
  name: string;
}

export interface AdminCity {
  id: number;
  country_id: number;
  name: string;
  timezone: string;
}

export interface AdminPlace {
  id: number;
  city_id: number;
  name: string;
}

export interface AuditItem {
  id: number;
  action: string;
  entity_type: string;
  entity_id: number;
  admin_email: string;
  created_at: string;
}
