import { test, expect, Page } from "@playwright/test";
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
const password = env["TRACEQA_ADMIN_PASSWORD"];
const browserErrors = new WeakMap<Page, string[]>();
const responseHistory = new WeakMap<
  Page,
  { at_ms: number; path: string; status: number }[]
>();
test.beforeEach(({ page }) => {
  const errors: string[] = [];
  browserErrors.set(page, errors);
  const responses: { at_ms: number; path: string; status: number }[] = [];
  responseHistory.set(page, responses);
  const started = performance.now();
  page.on("response", (response) =>
    responses.push({
      at_ms: Math.round(performance.now() - started),
      path: new URL(response.url()).pathname,
      status: response.status(),
    }),
  );
  page.on("pageerror", (error) => errors.push(error.message));
});
test.afterEach(async ({ page }, info) => {
  if (info.status !== info.expectedStatus)
    await info.attach("network-statuses", {
      body: JSON.stringify(responseHistory.get(page) || [], null, 2),
      contentType: "application/json",
    });
  expect(browserErrors.get(page) || []).toEqual([]);
});
async function login(page: Page) {
  await page.goto("/");
  await page
    .getByLabel("Correo electrónico", { exact: true })
    .fill("admin@example.com");
  await page.getByLabel("Contraseña", { exact: true }).fill(password);
  await page.getByRole("button", { name: "Acceder", exact: true }).click();
  await expect(
    page.getByRole("heading", { name: "Control de calidad del software" }),
  ).toBeVisible();
}
async function openModule(page: Page, path: string) {
  await page.goto(path);
  await expect(page.locator(".page-heading h1")).toBeVisible();
}
async function field(page: Page, label: string, value: string) {
  await page.getByRole("dialog").getByLabel(label, { exact: true }).fill(value);
}
async function save(page: Page) {
  await page
    .getByRole("dialog")
    .getByRole("button", { name: "Guardar", exact: true })
    .click();
  await expect(page.getByRole("dialog")).not.toBeVisible();
}
test("inicio y cierre de sesión", async ({ page }) => {
  await login(page);
  await page.getByRole("button", { name: "Menú de cuenta" }).click();
  await page
    .getByRole("button", { name: "Cerrar sesión", exact: true })
    .click();
  await expect(
    page.getByRole("button", { name: "Acceder", exact: true }),
  ).toBeVisible();
});
test("requisito, caso vinculado, ejecución y defecto con persistencia", async ({
  page,
}) => {
  await login(page);
  await openModule(page, "/requisitos");
  await page
    .getByRole("button", { name: "Nuevo requisito", exact: true })
    .click();
  await field(page, "Título *", "Validación E2E del portal");
  await field(page, "Área funcional *", "Validación");
  await field(
    page,
    "Criterios de aceptación",
    "El resultado debe quedar registrado.",
  );
  await save(page);
  await page.getByLabel("Buscar registros").fill("Validación E2E");
  await expect(
    page.getByText("Validación E2E del portal", { exact: true }),
  ).toBeVisible();
  await page.reload();
  await page.getByLabel("Buscar registros").fill("Validación E2E");
  await expect(
    page.getByText("Validación E2E del portal", { exact: true }),
  ).toBeVisible();
  await openModule(page, "/pruebas");
  await page
    .getByRole("button", { name: "Nuevo caso de prueba", exact: true })
    .click();
  await field(page, "Título *", "Caso E2E de trazabilidad");
  await field(
    page,
    "Pasos de la prueba",
    "1. Abrir portal. 2. Validar solicitud.",
  );
  await field(page, "Resultado esperado", "Solicitud registrada");
  const option = page
    .getByRole("dialog")
    .getByLabel("Requisitos relacionados")
    .locator("option")
    .filter({ hasText: "Validación E2E del portal" });
  const requirementId = await option.getAttribute("value");
  await page
    .getByRole("dialog")
    .getByLabel("Requisitos relacionados")
    .selectOption({ label: await option.innerText() });
  await save(page);
  await openModule(page, "/ejecuciones");
  await page
    .getByRole("button", { name: "Nueva ejecución", exact: true })
    .click();
  await field(page, "Título *", "Ejecución E2E con evidencia");
  const caseSelect = page
    .getByRole("dialog")
    .getByLabel("Caso de prueba *", { exact: true });
  const testOption = caseSelect
    .locator("option")
    .filter({ hasText: "Caso E2E de trazabilidad" });
  await caseSelect.selectOption({ label: await testOption.innerText() });
  await page
    .getByRole("dialog")
    .getByLabel("Resultado", { exact: true })
    .selectOption("Fallida");
  await field(page, "Entorno *", "QA aislado");
  await field(page, "Resultado obtenido", "Error reproducible de demostración");
  await save(page);
  await openModule(page, "/defectos");
  await page
    .getByRole("button", { name: "Nuevo defecto", exact: true })
    .click();
  await field(page, "Título *", "Defecto E2E de solicitud");
  const r = page.getByRole("dialog").getByLabel("Requisito", { exact: true });
  await r.selectOption({
    label: await r
      .locator("option")
      .filter({ hasText: "Validación E2E del portal" })
      .innerText(),
  });
  const t = page
    .getByRole("dialog")
    .getByLabel("Caso de prueba", { exact: true });
  await t.selectOption({
    label: await t
      .locator("option")
      .filter({ hasText: "Caso E2E de trazabilidad" })
      .innerText(),
  });
  await page
    .getByRole("dialog")
    .getByLabel("Severidad", { exact: true })
    .selectOption("Alta");
  await save(page);
  await page.getByLabel("Buscar registros").fill("Defecto E2E");
  await expect(
    page.getByText("Defecto E2E de solicitud", { exact: true }),
  ).toBeVisible();
  expect(requirementId).toBeTruthy();
});
test("filtros, detalle y paginación de matriz", async ({ page }) => {
  await login(page);
  await page.getByLabel("Buscar requisito", { exact: true }).fill("REQ-005");
  await expect(page.locator("t-matrix tbody tr")).toHaveCount(1);
  await page.getByRole("button", { name: "REQ-005", exact: true }).click();
  await expect(
    page.getByRole("heading", { name: "Solicitud y seguimiento de servicios" }),
  ).toBeVisible();
  await page.getByRole("tab", { name: "Trazabilidad", exact: true }).click();
  await expect(
    page.getByText("Impacto del cambio:", { exact: false }),
  ).toBeVisible();
  await page.getByLabel("Buscar requisito", { exact: true }).fill("");
  await page
    .getByRole("button", { name: "Página siguiente de requisitos" })
    .click();
  await expect(page.locator(".page-number")).toHaveText("2");
});
test("quality gates bloquean aprobación sin evidencia suficiente", async ({
  page,
}) => {
  await login(page);
  await openModule(page, "/quality-gates");
  await page
    .getByRole("button", { name: "Evaluar release", exact: true })
    .click();
  await expect(page.getByRole("status")).toContainText("Evaluación registrada");
  await expect(
    page.getByText("Entrega bloqueada", { exact: true }),
  ).toBeVisible();
  await openModule(page, "/releases");
  await page.getByRole("button", { name: "Editar registro" }).first().click();
  await page
    .getByRole("dialog")
    .getByLabel("Estado", { exact: true })
    .selectOption("Aprobada");
  await field(
    page,
    "Evidencias de validación",
    "Evidencia insuficiente para forzar aprobación",
  );
  await page
    .getByRole("dialog")
    .getByRole("button", { name: "Guardar", exact: true })
    .click();
  await expect(page.getByRole("dialog").getByRole("alert")).toContainText(
    "cumplir todos los criterios",
  );
  await page.getByRole("button", { name: "Cerrar formulario" }).click();
});
test("descarga PDF y Excel", async ({ page }) => {
  await login(page);
  await openModule(page, "/informes");
  for (const type of ["PDF", "Excel"]) {
    const event = page.waitForEvent("download");
    await page
      .locator(".report-card")
      .first()
      .getByRole("button", { name: type, exact: true })
      .click();
    const download = await event;
    expect(download.suggestedFilename()).toMatch(
      type === "PDF" ? /\.pdf$/ : /\.xlsx$/,
    );
    await download.saveAs(
      `../docs/verification/e2e-executive.${type === "PDF" ? "pdf" : "xlsx"}`,
    );
    expect(await download.failure()).toBeNull();
  }
});
test("perfil, formato, tema y preferencias persistentes", async ({ page }) => {
  await login(page);
  await openModule(page, "/perfil");
  await page.getByLabel("Nombre", { exact: true }).fill("Equipo de validación");
  await page
    .getByRole("button", { name: "Guardar perfil", exact: true })
    .click();
  await page.getByRole("button", { name: "Apariencia", exact: true }).click();
  await page.getByRole("radio", { name: "Oscuro", exact: true }).check();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  await page.reload();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  await page.getByRole("button", { name: "Apariencia", exact: true }).click();
  await page.getByRole("radio", { name: "Claro", exact: true }).check();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "light");
});
test("importación JSON operativa sin conexión externa ficticia", async ({
  page,
}) => {
  await login(page);
  await openModule(page, "/integraciones");
  await page.getByLabel("Archivo de resultados").setInputFiles({
    name: "results.json",
    mimeType: "application/json",
    buffer: Buffer.from(
      JSON.stringify({
        release_id: 1,
        results: [{ test_case_id: 1, status: "Aprobada", duration: 1.2 }],
      }),
    ),
  });
  await page
    .getByRole("button", { name: "Validar e importar", exact: true })
    .click();
  await expect(page.getByRole("status")).toContainText(
    "1 resultados importados",
  );
});
test("contexto de proyecto se conserva entre módulos", async ({ page }) => {
  await login(page);
  await page
    .getByLabel("Proyecto seleccionado")
    .selectOption({ label: "Aplicación de Operaciones" });
  await page
    .getByRole("link", { name: "Requisitos", exact: true })
    .first()
    .click();
  await expect(page.getByLabel("Proyecto seleccionado")).toHaveValue("2");
  await page.reload();
  await expect(page.getByLabel("Proyecto seleccionado")).toHaveValue("2");
  await page.getByLabel("Proyecto seleccionado").selectOption("1");
});
for (const width of [1440, 1920, 768, 390]) {
  for (const theme of ["light", "dark"]) {
    test(`revisión visual ${width}px ${theme}`, async ({ page }) => {
      await page.addInitScript(
        (t) => localStorage.setItem("traceqa-theme", t),
        theme,
      );
      await login(page);
      await page.getByRole("button", { name: "Menú de cuenta" }).click();
      await page.getByLabel("Apariencia", { exact: true }).selectOption(theme);
      await page.getByRole("button", { name: "Menú de cuenta" }).click();
      await page.setViewportSize({ width, height: width < 600 ? 844 : 1080 });
      await expect(page.locator("html")).toHaveAttribute("data-theme", theme);
      if (process.env["TRACEQA_CAPTURE_SCREENSHOTS"] === "1")
        await page.screenshot({
          path: `../docs/screenshots/dashboard-${width}-${theme}.png`,
          fullPage: true,
        });
      expect(
        await page.evaluate(
          () => document.documentElement.scrollWidth <= window.innerWidth,
        ),
      ).toBe(true);
      const results = await new AxeBuilder({ page })
        .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"])
        .analyze();
      expect(results.violations).toEqual([]);
    });
  }
}

test("archivo con confirmación y teclado", async ({ page }) => {
  await login(page);
  await openModule(page, "/suites");
  await page.getByRole("button", { name: "Nueva suite", exact: true }).click();
  await field(page, "Título *", "Suite temporal E2E");
  await save(page);
  await page.getByLabel("Buscar registros").fill("Suite temporal E2E");
  await expect(
    page.getByText("Suite temporal E2E", { exact: true }),
  ).toBeVisible();
  await page
    .getByRole("row")
    .filter({ hasText: "Suite temporal E2E" })
    .getByRole("button", { name: "Archivar registro", exact: true })
    .click();
  await expect(page.getByRole("alertdialog")).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(page.getByRole("alertdialog")).not.toBeVisible();
  await page
    .getByRole("row")
    .filter({ hasText: "Suite temporal E2E" })
    .getByRole("button", { name: "Archivar registro", exact: true })
    .click();
  await page
    .getByRole("alertdialog")
    .getByRole("button", { name: "Archivar registro", exact: true })
    .click();
  await expect(page.getByRole("alertdialog")).not.toBeVisible();
  await expect(
    page.getByText("Suite temporal E2E", { exact: true }),
  ).not.toBeVisible();
});
