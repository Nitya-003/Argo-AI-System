import "@testing-library/jest-dom/vitest";
import { cleanup } from "@testing-library/react";
import React from "react";
import { afterEach, vi } from "vitest";

class MockResizeObserver {
  observe() {}
  unobserve() {}
  disconnect() {}
}

if (typeof globalThis.ResizeObserver === "undefined") {
  globalThis.ResizeObserver = MockResizeObserver as unknown as typeof ResizeObserver;
}

class MockIntersectionObserver {
  observe() {}
  unobserve() {}
  disconnect() {}
  takeRecords() {
    return [];
  }
}

if (typeof globalThis.IntersectionObserver === "undefined") {
  globalThis.IntersectionObserver = MockIntersectionObserver as unknown as typeof IntersectionObserver;
}

// Recharts ResponsiveContainer measures DOM layout (0x0 in jsdom); provide deterministic size for SVG chart rendering
vi.mock("recharts", async () => {
  const actual = await vi.importActual<typeof import("recharts")>("recharts");
  return {
    ...actual,
    ResponsiveContainer: ({
      children,
      width = 600,
      height = 280,
    }: {
      children: React.ReactElement;
      width?: number | string;
      height?: number | string;
    }) => {
      const resolvedW = typeof width === "number" ? width : 640;
      const resolvedH = typeof height === "number" ? height : 280;
      return React.createElement(
        "div",
        { style: { width: resolvedW, height: resolvedH }, "data-testid": "recharts-responsive" },
        React.isValidElement(children)
          ? React.cloneElement(children as React.ReactElement<{ width?: number; height?: number }>, {
              width: resolvedW,
              height: resolvedH,
            })
          : children,
      );
    },
  };
});

afterEach(() => {
  cleanup();
  window.localStorage.clear();
});
