import { expect, test } from "@playwright/test";

// Требует запущенного backend с seed-данными (docs/design.md 2.5) и dev-сервера.
test("Э-1: поиск по месту показывает список", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Поиск экскурсий" })).toBeVisible();

  await page.getByLabel("Страна").selectOption({ label: "Россия" });
  await page.getByLabel("Город").selectOption({ label: "Екатеринбург" });
  await page.getByLabel("Место").selectOption({ label: "Озеро Шарташ" });

  await expect(page.getByText("Найдено")).toBeVisible();
  await expect(page.getByText("Прогулка вокруг Шарташа")).toBeVisible();
});

test("Э-1: параметры отражаются в адресе (ФТ-10)", async ({ page }) => {
  await page.goto("/");
  await page.getByLabel("Страна").selectOption({ label: "Россия" });
  await page.getByLabel("Город").selectOption({ label: "Екатеринбург" });
  await page.getByLabel("Место").selectOption({ label: "Озеро Шарташ" });

  await expect(page).toHaveURL(/place_id=/);
  await expect(page).toHaveURL(/sort=/);
});

test("Э-1: фильтры сохраняются при возврате из карточки экскурсии", async ({ page }) => {
  await page.goto("/");
  await page.getByLabel("Страна").selectOption({ label: "Россия" });
  await page.getByLabel("Город").selectOption({ label: "Екатеринбург" });
  await page.getByLabel("Место").selectOption({ label: "Озеро Шарташ" });

  await expect(page.getByRole("link", { name: "Прогулка вокруг Шарташа" })).toBeVisible();
  await page.getByRole("link", { name: "Прогулка вокруг Шарташа" }).click();

  await expect(page.getByRole("heading", { name: "Прогулка вокруг Шарташа" })).toBeVisible();
  await page.getByRole("link", { name: "К поиску" }).click();

  await expect(page).toHaveURL(/place_id=/);
  await expect(page.getByLabel("Место")).toHaveValue(/[0-9]+/);
  await expect(page.getByRole("link", { name: "Прогулка вокруг Шарташа" })).toBeVisible();
});

test("Э-1: нет горизонтальной прокрутки (НФТ-4)", async ({ page }) => {
  await page.goto("/");
  const hasOverflow = await page.evaluate(
    () => document.documentElement.scrollWidth > document.documentElement.clientWidth + 1,
  );
  expect(hasOverflow).toBe(false);
});
