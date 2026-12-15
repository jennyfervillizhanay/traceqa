import { test, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import { readFileSync } from "node:fs";
const credentials = Object.fromEntries(
  readFileSync(new URL("../../.local-credentials", import.meta.url), "utf8")
    .trim()
    .split("\n")
    .map((line) => {
      const i = line.indexOf(": ");
      return [line.slice(0, i), line.slice(i + 2)];
    }),
);
test.use({ trace: "off" });
const sizes = [
  { name: "desktop", width: 1920, height: 1080 },
  { name: "laptop", width: 1366, height: 900 },
  { name: "tablet", width: 768, height: 1024 },
  { name: "mobile", width: 390, height: 844 },
];
for (const size of sizes) {
  for (const theme of ["light", "dark"]) {
    test(`login centrado ${size.name} preferencia ${theme}`, async ({
      page,
    }) => {
      const errors: string[] = [];
      page.on("pageerror", (error) => errors.push(error.message));
      page.on("console", (message) => {
        if (
          message.type() === "error" &&
          !message.text().includes("status of 401")
        )
          errors.push(message.text());
      });
      await page.addInitScript(
        (value) => localStorage.setItem("traceqa-theme", value),
        theme,
      );
      await page.setViewportSize(size);
      await page.goto("/");
      await expect(
        page.getByRole("heading", { name: "Iniciar sesión", exact: true }),
      ).toBeVisible();
      await page.evaluate(() => document.fonts.ready);
      await expect(
        page.getByLabel("Correo electrónico", { exact: true }),
      ).toHaveValue("");
      await expect(page.locator(".auth-brand")).toHaveAttribute(
        "src",
        "/branding/traceqa-signin.svg",
      );
      expect(
        await page
          .locator(".auth-brand")
          .evaluate(
            (img: HTMLImageElement) => img.complete && img.naturalWidth > 0,
          ),
      ).toBe(true);
      await expect(
        page.locator(".auth-visual, .auth-appearance, t-auth-workflow"),
      ).toHaveCount(0);
      await expect(page.locator("body")).not.toContainText(
        ".local-credentials",
      );
      await expect(page.locator("body")).not.toContainText(
        "Quality & Traceability",
      );
      const card = await page.locator(".auth-card").boundingBox();
      expect(card).not.toBeNull();
      expect(Math.abs(card!.x + card!.width / 2 - size.width / 2)).toBeLessThan(
        2,
      );
      expect(
        Math.abs(card!.y + card!.height / 2 - size.height / 2),
      ).toBeLessThan(2);
      expect(
        await page.evaluate(
          () => document.documentElement.scrollWidth <= innerWidth,
        ),
      ).toBe(true);
      expect(
        await page
          .locator(".auth-card")
          .evaluate((el) => getComputedStyle(el).backgroundColor),
      ).toBe("rgb(255, 255, 255)");
      if (process.env["TRACEQA_CAPTURE_SCREENSHOTS"] === "1")
        await page.screenshot({
          path: `../docs/screenshots/login-simple/login-${size.name}-${theme}.png`,
          fullPage: true,
        });
      const a11y = await new AxeBuilder({ page })
        .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"])
        .analyze();
      expect(a11y.violations).toEqual([]);
      expect(errors).toEqual([]);
    });
  }
}
test("validación y foco del formulario", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Acceder", exact: true }).click();
  await expect(
    page.getByLabel("Correo electrónico", { exact: true }),
  ).toBeFocused();
  await expect(
    page.getByText("Introduce un correo electrónico válido.", { exact: true }),
  ).toBeVisible();
  await page
    .getByLabel("Correo electrónico", { exact: true })
    .fill("persona@example.com");
  await page.getByRole("button", { name: "Acceder", exact: true }).click();
  await expect(page.getByLabel("Contraseña", { exact: true })).toBeFocused();
});
test("teclado, contraseña y atributos de autocompletado", async ({ page }) => {
  await page.goto("/");
  const email = page.getByLabel("Correo electrónico", { exact: true }),
    password = page.getByLabel("Contraseña", { exact: true });
  await expect(email).toHaveAttribute("autocomplete", "username");
  await expect(email).toHaveAttribute("name", "email");
  await expect(password).toHaveAttribute("autocomplete", "current-password");
  await expect(password).toHaveAttribute("name", "password");
  await password.fill("Dato ficticio de prueba");
  await email.focus();
  await page.keyboard.press("Tab");
  await expect(password).toBeFocused();
  await page.keyboard.press("Tab");
  await expect(
    page.getByRole("button", { name: "Mostrar contraseña", exact: true }),
  ).toBeFocused();
  await page.keyboard.press("Space");
  await expect(password).toHaveAttribute("type", "text");
  await expect(password).toHaveValue("Dato ficticio de prueba");
  await page.keyboard.press("Space");
  await expect(password).toHaveAttribute("type", "password");
  await page.keyboard.press("Tab");
  await expect(
    page.getByRole("button", { name: "Acceder", exact: true }),
  ).toBeFocused();
});
test("error genérico sin revelar detalles del servidor", async ({ page }) => {
  await page.route("**/api/v1/auth/login", (route) =>
    route.fulfill({
      status: 401,
      contentType: "application/json",
      body: JSON.stringify({ detail: "Detalle interno que no debe exponerse" }),
    }),
  );
  await page.goto("/");
  await page
    .getByLabel("Correo electrónico", { exact: true })
    .fill("persona@example.com");
  await page
    .getByLabel("Contraseña", { exact: true })
    .fill("Dato ficticio de prueba");
  await page.getByRole("button", { name: "Acceder", exact: true }).click();
  await expect(page.getByRole("alert")).toHaveText(
    "Correo o contraseña incorrectos.",
  );
  await expect(page.locator("body")).not.toContainText("Detalle interno");
});
test("carga bloquea el envío duplicado y respeta movimiento reducido", async ({
  page,
}) => {
  let release: () => void = () => {};
  await page.route("**/api/v1/auth/login", async (route) => {
    await new Promise<void>((resolve) => {
      release = resolve;
    });
    await route.fulfill({
      status: 401,
      contentType: "application/json",
      body: '{"detail":"Acceso denegado"}',
    });
  });
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/");
  await page
    .getByLabel("Correo electrónico", { exact: true })
    .fill("persona@example.com");
  await page
    .getByLabel("Contraseña", { exact: true })
    .fill("Dato ficticio de prueba");
  await page.getByRole("button", { name: "Acceder", exact: true }).click();
  await expect(
    page.getByRole("button", { name: "Accediendo…", exact: true }),
  ).toBeDisabled();
  expect(
    await page
      .locator(".auth-submit")
      .evaluate((el) => getComputedStyle(el).transitionDuration),
  ).toBe("0s");
  release();
  await expect(page.getByRole("alert")).toBeVisible();
});
test("sesión local: rechazo, acceso, persistencia y cierre", async ({
  page,
  context,
}) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.goto("/");
  await page
    .getByLabel("Correo electrónico", { exact: true })
    .fill(credentials["Correo"]);
  await page
    .getByLabel("Contraseña", { exact: true })
    .fill("Contraseña incorrecta de verificación");
  const rejected = page.waitForResponse((r) =>
    r.url().endsWith("/api/v1/auth/login"),
  );
  await page.getByRole("button", { name: "Acceder", exact: true }).click();
  expect((await rejected).status()).toBe(401);
  await expect(page.getByRole("alert")).toHaveText(
    "Correo o contraseña incorrectos.",
  );
  await page
    .getByLabel("Contraseña", { exact: true })
    .fill(credentials["Contraseña"]);
  const accepted = page.waitForResponse((r) =>
    r.url().endsWith("/api/v1/auth/login"),
  );
  await page.getByRole("button", { name: "Acceder", exact: true }).click();
  expect((await accepted).status()).toBe(200);
  await expect(page.locator(".page-heading h1")).toBeVisible();
  const cookie = (await context.cookies()).find(
    (c) => c.name === "traceqa_session",
  );
  expect(cookie?.httpOnly).toBe(true);
  expect(cookie?.sameSite).toBe("Strict");
  expect(cookie?.path).toBe("/api");
  await page.reload();
  await expect(page.locator(".page-heading h1")).toBeVisible();
  const another = await context.newPage();
  await another.goto("/");
  await expect(another.locator(".page-heading h1")).toBeVisible();
  await another.close();
  await page.getByRole("button", { name: "Menú de cuenta" }).click();
  await page
    .getByRole("button", { name: "Cerrar sesión", exact: true })
    .click();
  await expect(
    page.getByRole("button", { name: "Acceder", exact: true }),
  ).toBeVisible();
  expect(
    (await context.cookies()).some((c) => c.name === "traceqa_session"),
  ).toBe(false);
  expect((await page.request.get("/api/v1/auth/me")).status()).toBe(401);
  await page.reload();
  await expect(
    page.getByRole("button", { name: "Acceder", exact: true }),
  ).toBeVisible();
  expect(errors).toEqual([]);
});
test("autocompletado sin eventos permite iniciar sesión", async ({ page }) => {
  await page.goto("/");
  await page
    .getByLabel("Correo electrónico", { exact: true })
    .evaluate(
      (el: HTMLInputElement, value) => (el.value = value),
      credentials["Correo"],
    );
  await page
    .getByLabel("Contraseña", { exact: true })
    .evaluate(
      (el: HTMLInputElement, value) => (el.value = value),
      credentials["Contraseña"],
    );
  const response = page.waitForResponse((r) =>
    r.url().endsWith("/api/v1/auth/login"),
  );
  await page.getByRole("button", { name: "Acceder", exact: true }).click();
  expect((await response).status()).toBe(200);
  await expect(page.locator(".page-heading h1")).toBeVisible();
  await page.getByRole("button", { name: "Menú de cuenta" }).click();
  await page
    .getByRole("button", { name: "Cerrar sesión", exact: true })
    .click();
  await expect(
    page.getByRole("button", { name: "Acceder", exact: true }),
  ).toBeVisible();
});
