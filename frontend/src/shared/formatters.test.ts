import { describe, expect, it } from "vitest";

import { formatDate, formatDuration, formatPrice, formatRating, formatTime, plural } from "./formatters";

const nbsp = /\u00a0/g;

describe("formatters (НФТ-5)", () => {
  it("цена вида «1 500 ₽»", () => {
    expect(formatPrice(1500).replace(nbsp, " ")).toBe("1 500 ₽");
  });

  it("дата вида «05.12.2026»", () => {
    expect(formatDate("2026-12-05T10:00:00+05:00")).toBe("05.12.2026");
  });

  it("время вида «10:00 (местное время)»", () => {
    expect(formatTime("2026-12-05T10:00:00+05:00")).toBe("10:00 (местное время)");
  });

  it("длительность вида «2 часа»", () => {
    expect(formatDuration(2)).toBe("2 часа");
    expect(formatDuration(4)).toBe("4 часа");
    expect(formatDuration(1)).toBe("1 час");
    expect(formatDuration(5)).toBe("5 часов");
  });

  it("рейтинг вида «4,5 (24 отзыва)»", () => {
    expect(formatRating(4.5, 24)).toBe("4,5 (24 отзыва)");
  });

  it("без оценок — «Нет оценок»", () => {
    expect(formatRating(null, 0)).toBe("Нет оценок");
  });

  it("русские формы числа", () => {
    expect(plural(21, ["отзыв", "отзыва", "отзывов"])).toBe("отзыв");
    expect(plural(11, ["отзыв", "отзыва", "отзывов"])).toBe("отзывов");
  });
});
