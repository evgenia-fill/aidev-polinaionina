import { beforeEach, describe, expect, it } from "vitest";

import {
  addToCompare,
  clearCompare,
  getCompareIds,
  removeFromCompare,
  toggleCompare,
} from "./store";

const KEY = "tropa.compare";

beforeEach(() => {
  localStorage.clear();
  clearCompare();
});

describe("список сравнения (ФТ-17…ФТ-22)", () => {
  it("добавляет экскурсии и сохраняет в localStorage", () => {
    addToCompare(1);
    addToCompare(2);
    expect(getCompareIds()).toEqual([1, 2]);
    expect(JSON.parse(localStorage.getItem(KEY) ?? "[]")).toEqual([1, 2]);
  });

  it("не добавляет пятую экскурсию (лимит 4)", () => {
    [1, 2, 3, 4].forEach((id) => addToCompare(id));
    const result = addToCompare(5);
    expect(result.ok).toBe(false);
    expect(result.reason).toBe("limit");
    expect(getCompareIds()).toEqual([1, 2, 3, 4]);
  });

  it("повторное добавление не дублирует", () => {
    addToCompare(1);
    const result = addToCompare(1);
    expect(result.ok).toBe(true);
    expect(result.reason).toBe("exists");
    expect(getCompareIds()).toEqual([1]);
  });

  it("удаление убирает экскурсию", () => {
    addToCompare(1);
    addToCompare(2);
    removeFromCompare(1);
    expect(getCompareIds()).toEqual([2]);
  });

  it("переключение добавляет и убирает", () => {
    toggleCompare(1);
    expect(getCompareIds()).toEqual([1]);
    toggleCompare(1);
    expect(getCompareIds()).toEqual([]);
  });
});
