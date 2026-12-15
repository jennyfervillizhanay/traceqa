import { TestBed } from "@angular/core/testing";
import { provideRouter } from "@angular/router";
import { signal } from "@angular/core";
import { afterEach, expect, it, vi } from "vitest";
import { Dashboard } from "./dashboard";
import { Api } from "../core/api";
afterEach(() => TestBed.resetTestingModule());
it("incluye los seis estados en la distribución visible y accesible", async () => {
  const snapshot = {
    metrics: {
      requirements: 0,
      covered: 0,
      planned: 6,
      executed: 4,
      passed: 1,
      failed: 1,
      pending: 1,
      open_defects: 0,
      critical: 0,
      coverage: 0,
      approval: 50,
      progress: 66.7,
      traceability: 0,
      mandatory: 100,
    },
    distribution: {
      Aprobada: 1,
      Fallida: 1,
      Pendiente: 1,
      "En ejecución": 1,
      Bloqueada: 1,
      Omitida: 1,
    },
    matrix: [],
    gates: [],
    ready: false,
    priorities: [],
    suites: [],
    trend: [],
    orphan_tests: [],
  };
  const api = {
    snapshot: signal(snapshot),
    releases: signal([]),
    releaseId: signal(null),
    projectId: signal(1),
    user: signal(null),
    context: () => ({ project_id: 1 }),
    get: vi.fn().mockResolvedValue({ items: [] }),
    message: vi.fn(),
  };
  TestBed.configureTestingModule({
    providers: [provideRouter([]), { provide: Api, useValue: api }],
  });
  const fixture = TestBed.createComponent(Dashboard);
  fixture.detectChanges();
  await fixture.whenStable();
  const row = Array.from(
    fixture.nativeElement.querySelectorAll(
      ".legend > div",
    ) as NodeListOf<HTMLElement>,
  ).find(
    (row) => row.querySelector("dt")?.textContent?.trim() === "Otros estados",
  );
  expect(row?.querySelector("dd")?.textContent?.trim()).toBe("3");
  expect(
    fixture.nativeElement.querySelector(".donut").getAttribute("aria-label"),
  ).toContain("En ejecución: 1");
  expect(
    fixture.nativeElement.querySelector(".donut").getAttribute("aria-label"),
  ).toContain("Omitidas: 1");
});
