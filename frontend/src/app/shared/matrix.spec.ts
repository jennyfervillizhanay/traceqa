import { TestBed } from "@angular/core/testing";
import { signal } from "@angular/core";
import { afterEach, expect, it, vi } from "vitest";
import { Api } from "../core/api";
import { MatrixTable } from "./matrix";
import { Matrix } from "../core/types";
afterEach(() => TestBed.resetTestingModule());
it("un detalle lento no sustituye al requisito seleccionado después", async () => {
  let first: (value: unknown) => void = () => {},
    second: (value: unknown) => void = () => {};
  const api = {
    snapshot: signal(null),
    projectId: signal(1),
    message: vi.fn(),
    get: vi.fn((path: string) =>
      path === "requirements/1"
        ? new Promise((r) => (first = r))
        : path === "requirements/2"
          ? new Promise((r) => (second = r))
          : Promise.resolve({ items: [{ id: 2 }] }),
    ),
  };
  TestBed.configureTestingModule({
    providers: [{ provide: Api, useValue: api }],
  });
  const table = TestBed.createComponent(MatrixTable).componentInstance;
  const a = table.select({ id: 1 } as Matrix);
  const b = table.select({ id: 2 } as Matrix);
  second({ id: 2, title: "Segundo" });
  await b;
  first({ id: 1, title: "Primero" });
  await a;
  expect(table.selected()?.id).toBe(2);
  expect(table.detail()?.id).toBe(2);
  expect(table.history()[0].id).toBe(2);
});
