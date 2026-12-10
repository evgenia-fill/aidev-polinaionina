// Список сравнения в localStorage (ФТ-17…ФТ-22, БП-5). Максимум 4 экскурсии.
import { useSyncExternalStore } from "react";

const STORAGE_KEY = "tropa.compare";
export const MAX_COMPARE = 4;

type Listener = () => void;

let ids: number[] = load();
const listeners = new Set<Listener>();

function load(): number[] {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) {
      return [];
    }
    const parsed: unknown = JSON.parse(raw);
    if (!Array.isArray(parsed)) {
      return [];
    }
    return parsed.filter((value): value is number => Number.isInteger(value));
  } catch {
    return [];
  }
}

function persist(): void {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(ids));
  } catch {
    // приватный режим: список сравнения просто не переживёт перезагрузку
  }
}

function emit(): void {
  listeners.forEach((listener) => listener());
}

/** Стабильная ссылка на список — для useSyncExternalStore. */
export function getCompareIds(): number[] {
  return ids;
}

export function isCompared(id: number): boolean {
  return ids.includes(id);
}

export type AddResult = { ok: boolean; reason?: "limit" | "exists" };

export function addToCompare(id: number): AddResult {
  if (ids.includes(id)) {
    return { ok: true, reason: "exists" };
  }
  if (ids.length >= MAX_COMPARE) {
    return { ok: false, reason: "limit" };
  }
  ids = [...ids, id];
  persist();
  emit();
  return { ok: true };
}

export function removeFromCompare(id: number): void {
  ids = ids.filter((value) => value !== id);
  persist();
  emit();
}

export function toggleCompare(id: number): AddResult {
  if (ids.includes(id)) {
    removeFromCompare(id);
    return { ok: true };
  }
  return addToCompare(id);
}

export function clearCompare(): void {
  ids = [];
  persist();
  emit();
}

export function subscribe(listener: Listener): () => void {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

/** Реактивный список сравнения для компонентов. */
export function useCompareIds(): number[] {
  return useSyncExternalStore(subscribe, getCompareIds, getCompareIds);
}
