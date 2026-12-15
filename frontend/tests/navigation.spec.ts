import { test, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import { readFileSync } from "node:fs";
const env = Object.fromEntries(
  readFileSync(new URL("../../.env", import.meta.url), "utf8")
    .trim()
    .split("\n")
    .map((line) => {
      const i = line.indexOf("=");
      return [line.slice(0, i), line.slice(i + 1)];
    }),
);
const routes = [
  "/",
  "/proyectos",
  "/requisitos",
  "/pruebas",
  "/suites",
  "/ciclos",
  "/ejecuciones",
  "/defectos",
  "/trazabilidad",
  "/quality-gates",
  "/releases",
  "/cronograma",
  "/integraciones",
  "/informes",
  "/auditoria",
  "/perfil",
  "/configuracion",
];
for (const width of [390, 768, 1440, 1920]) {
  for (const theme of ["light", "dark"]) {
    test(`navegación y accesibilidad ${width}px ${theme}`, async ({ page }) => {
      // This case audits 17 complete document loads, including accessibility scans.
      test.setTimeout(600000);
      const errors: string[] = [];
      page.on("pageerror", (error) => errors.push(error.message));
      await page.goto("/");
      await page
        .getByLabel("Correo electrónico", { exact: true })
        .fill("admin@example.com");
      await page
        .getByLabel("Contraseña", { exact: true })
        .fill(env["TRACEQA_ADMIN_PASSWORD"]);
      await page.getByRole("button", { name: "Acceder", exact: true }).click();
      await expect(page.locator(".page-heading h1")).toBeVisible();
      await page.getByRole("button", { name: "Menú de cuenta" }).click();
      await page.getByLabel("Apariencia", { exact: true }).selectOption(theme);
      await page.getByRole("button", { name: "Menú de cuenta" }).click();
      await page.setViewportSize({ width, height: width < 600 ? 844 : 1080 });
      for (const route of routes) {
        await page.goto(route);
        await expect(page.locator(".page-heading h1"), route).toBeVisible();
        await expect(page.locator("html")).toHaveAttribute("data-theme", theme);
        const logo = page.locator(".brand img:visible");
        await expect(logo).toHaveAttribute(
          "src",
          `/branding/traceqa-${theme}.svg`,
        );
        expect(
          await logo.evaluate(
            (img: HTMLImageElement) => img.complete && img.naturalWidth > 0,
          ),
        ).toBe(true);
        expect(
          await logo.evaluate((el) => ({
            background: getComputedStyle(el).backgroundColor,
            shadow: getComputedStyle(el).boxShadow,
            radius: getComputedStyle(el).borderRadius,
          })),
        ).toEqual({
          background: "rgba(0, 0, 0, 0)",
          shadow: "none",
          radius: "0px",
        });
        expect(
          await page.evaluate(
            () => document.documentElement.scrollWidth <= window.innerWidth,
          ),
          route + " desbordamiento",
        ).toBe(true);
        const results = await new AxeBuilder({ page })
          .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"])
          .analyze();
        expect(results.violations, route).toEqual([]);
      }
      expect(errors).toEqual([]);
    });
  }
}
test("modo sistema responde al dispositivo y persiste", async ({ page }) => {
  await page.goto("/");
  await page
    .getByLabel("Correo electrónico", { exact: true })
    .fill("admin@example.com");
  await page
    .getByLabel("Contraseña", { exact: true })
    .fill(env["TRACEQA_ADMIN_PASSWORD"]);
  await page.getByRole("button", { name: "Acceder", exact: true }).click();
  await expect(page.locator(".page-heading h1")).toBeVisible();
  await page.getByRole("button", { name: "Menú de cuenta" }).click();
  await page.getByLabel("Apariencia", { exact: true }).selectOption("system");
  await page.getByRole("button", { name: "Menú de cuenta" }).click();
  await page.emulateMedia({ colorScheme: "dark" });
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  await page.emulateMedia({ colorScheme: "light" });
  await expect(page.locator("html")).toHaveAttribute("data-theme", "light");
  await page.reload();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "light");
  expect(await page.evaluate(() => localStorage.getItem("traceqa-theme"))).toBe(
    "system",
  );
});
