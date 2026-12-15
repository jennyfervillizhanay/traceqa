import { test, expect, Page } from "@playwright/test";
import { readFileSync } from "node:fs";
const values = Object.fromEntries(
  readFileSync(new URL("../../.local-credentials", import.meta.url), "utf8")
    .trim()
    .split("\n")
    .map((line) => {
      const i = line.indexOf(": ");
      return [line.slice(0, i), line.slice(i + 2)];
    }),
);
async function login(page: Page, navigate = true) {
  if (navigate) await page.goto("/");
  await page
    .getByLabel("Correo electrónico", { exact: true })
    .fill(values["Correo"]);
  await page
    .getByLabel("Contraseña", { exact: true })
    .fill(values["Contraseña"]);
  await page.getByRole("button", { name: "Acceder", exact: true }).click();
  await expect(page.locator(".page-heading h1")).toBeVisible();
}
async function signedOut(page: Page) {
  await expect(
    page.getByRole("button", { name: "Acceder", exact: true }),
  ).toBeVisible();
  await expect(
    page.locator(".topnav,.metrics,.notifications, t-matrix"),
  ).toHaveCount(0);
  await expect(
    page.getByText("Inicia sesión para continuar.", { exact: true }),
  ).toHaveCount(0);
}
test("un 401 retira dashboard, datos y paneles; un nuevo acceso no conserva el aviso", async ({
  page,
}) => {
  await login(page);
  await page.route("**/api/v1/notifications", (route) =>
    route.fulfill({
      status: 401,
      contentType: "application/json",
      body: '{"detail":"Inicia sesión para continuar."}',
    }),
  );
  await page
    .getByRole("button", { name: "Notificaciones", exact: true })
    .click();
  await signedOut(page);
  await page.unroute("**/api/v1/notifications");
  await login(page, false);
  await expect(page.locator(".toast.error")).toHaveCount(0);
});
test("revocación real del servidor se detecta al volver a la ventana", async ({
  page,
}) => {
  await login(page);
  const status = await page.evaluate(async () => {
    const me = await (await fetch("/api/v1/auth/me")).json();
    const sessions = await (await fetch("/api/v1/auth/sessions")).json();
    const current = sessions.find((s: { current: boolean }) => s.current);
    return (
      await fetch(`/api/v1/auth/sessions/${current.id}`, {
        method: "DELETE",
        headers: { "X-CSRF-Token": me.csrf },
      })
    ).status;
  });
  expect(status).toBe(200);
  await page.evaluate(() => window.dispatchEvent(new Event("focus")));
  await signedOut(page);
  await page.reload();
  await signedOut(page);
});
test("cerrar sesión en otra pestaña retira inmediatamente su contenido", async ({
  page,
  context,
}) => {
  await login(page);
  const second = await context.newPage();
  await second.goto("/");
  await expect(second.locator(".metrics")).toBeVisible();
  await page.getByRole("button", { name: "Menú de cuenta" }).click();
  await page
    .getByRole("button", { name: "Cerrar sesión", exact: true })
    .click();
  await signedOut(page);
  await signedOut(second);
});
test("la caducidad informada por el servidor cierra la vista sin interacción", async ({
  page,
}) => {
  await page.route("**/api/v1/auth/login", async (route) => {
    const response = await route.fetch();
    const body = await response.json();
    await route.fulfill({
      response,
      json: { ...body, expires_at: new Date(Date.now() + 2500).toISOString() },
    });
  });
  await login(page);
  await signedOut(page);
});
test("una respuesta pendiente después de salir no vuelve a mostrar datos", async ({
  page,
}) => {
  await login(page);
  let release: () => void = () => {};
  let started: () => void = () => {};
  const waiting = new Promise<void>((resolve) => {
    started = resolve;
  });
  const delivered = page.waitForResponse((response) =>
    response.url().endsWith("/api/v1/notifications"),
  );
  await page.route("**/api/v1/notifications", async (route) => {
    started();
    await new Promise<void>((resolve) => {
      release = resolve;
    });
    await route.fulfill({
      json: [{ id: 999, read: false, title: "Dato protegido tardío" }],
    });
  });
  await page
    .getByRole("button", { name: "Notificaciones", exact: true })
    .click();
  await waiting;
  await page.getByRole("button", { name: "Menú de cuenta" }).click();
  await page
    .getByRole("button", { name: "Cerrar sesión", exact: true })
    .click();
  await signedOut(page);
  release();
  await delivered;
  await signedOut(page);
  await expect(page.getByText("Dato protegido tardío")).toHaveCount(0);
});
