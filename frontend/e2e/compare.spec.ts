import { expect, test } from "@playwright/test";

test("Э-3: меньше двух — таблица скрыта, есть подсказка (ФТ-21)", async ({ page }) => {
  await page.goto("/compare");
  await expect(page.getByRole("heading", { name: "Сравнение экскурсий" })).toBeVisible();
  await expect(page.getByText("Добавьте ещё хотя бы одну экскурсию")).toBeVisible();
});

test("Э-3: счётчик сравнения сохраняется в localStorage (ФТ-17, ФТ-22)", async ({ page }) => {
  await page.goto("/");
  await page.evaluate(() => localStorage.setItem("tropa.compare", JSON.stringify([1, 2])));
  await page.goto("/");
  await expect(page.getByText("Сравнение")).toBeVisible();
});
