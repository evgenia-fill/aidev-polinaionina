// Форматирование для человека (НФТ-5). API отдаёт числа и ISO-строки.

const priceFormatter = new Intl.NumberFormat("ru-RU");

/** Цена вида «1 500 ₽». */
export function formatPrice(value: number): string {
  return `${priceFormatter.format(value)} ₽`;
}

/** Дата вида «05.12.2026». Момент уже приведён к поясу города backend'ом. */
export function formatDate(iso: string): string {
  const match = /^(\d{4})-(\d{2})-(\d{2})/.exec(iso);
  if (!match) {
    return iso;
  }
  return `${match[3]}.${match[2]}.${match[1]}`;
}

/** Время вида «10:00 (местное время)». */
export function formatTime(iso: string): string {
  const match = /T(\d{2}):(\d{2})/.exec(iso);
  if (!match) {
    return "";
  }
  return `${match[1]}:${match[2]} (местное время)`;
}

/** Русская форма числа: plural(2, ["час", "часа", "часов"]) -> «часа». */
export function plural(count: number, forms: [string, string, string]): string {
  const n = Math.abs(count) % 100;
  const n1 = n % 10;
  if (n > 10 && n < 20) {
    return forms[2];
  }
  if (n1 > 1 && n1 < 5) {
    return forms[1];
  }
  if (n1 === 1) {
    return forms[0];
  }
  return forms[2];
}

/** Длительность вида «2 часа». */
export function formatDuration(hours: number): string {
  return `${hours} ${plural(hours, ["час", "часа", "часов"])}`;
}

/** Рейтинг вида «4,5 (24 отзыва)» или «Нет оценок» (БП-4). */
export function formatRating(value: number | null, reviewsCount: number): string {
  if (value === null || reviewsCount === 0) {
    return "Нет оценок";
  }
  const formatted = value.toFixed(1).replace(".", ",");
  return `${formatted} (${reviewsCount} ${plural(reviewsCount, [
    "отзыв",
    "отзыва",
    "отзывов",
  ])})`;
}

/** Количество отзывов для карточки: «24 отзыва». */
export function formatReviewsCount(count: number): string {
  return `${count} ${plural(count, ["отзыв", "отзыва", "отзывов"])}`;
}
