/* eslint-disable @next/next/no-img-element -- test double for next/image */
import React from "react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { z } from "zod";
import { api, queryString, mediaSchema } from "@/lib/api";
import { format, metric } from "@/lib/format";
import { changedParams } from "@/hooks/use-data";
import { Portrait } from "@/components/media";
vi.mock("next/image", () => ({
  default: ({
    src,
    alt,
    onError,
  }: {
    src: string;
    alt: string;
    onError: () => void;
  }) => <img src={src} alt={alt} onError={onError} />,
}));
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});
describe("formatting and URL state", () => {
  it("preserves missing versus zero", () => {
    expect(format(null)).toBe("N/A");
    expect(format(undefined)).toBe("N/A");
    expect(format(0)).toBe("0");
    expect(metric("xg", 0)).toBe("0.00");
    expect(metric("pass_completion_pct", null)).toBe("N/A");
  });
  it("orders stable query keys and preserves context", () => {
    expect(
      queryString({ season_id: 106, competition_id: 43, search: undefined }),
    ).toBe("competition_id=43&season_id=106");
    expect(changedParams("competition_id=43&page=8", { search: "Messi" })).toBe(
      "competition_id=43&search=Messi",
    );
    expect(
      changedParams("competition_id=43&page=8", { page: 9 }, false),
    ).toContain("page=9");
  });
});
describe("API client", () => {
  it("validates responses and supplies cancellation", async () => {
    const fetcher = vi
      .fn()
      .mockResolvedValue({ ok: true, json: async () => ({ data: 7 }) });
    vi.stubGlobal("fetch", fetcher);
    expect(await api("/test", z.object({ data: z.number() }))).toEqual({
      data: 7,
    });
    expect(fetcher.mock.calls[0][1].signal).toBeInstanceOf(AbortSignal);
  });
  it("rejects malformed responses", async () => {
    vi.stubGlobal(
      "fetch",
      vi
        .fn()
        .mockResolvedValue({ ok: true, json: async () => ({ data: "wrong" }) }),
    );
    await expect(
      api("/test", z.object({ data: z.number() })),
    ).rejects.toThrow();
  });
  it("returns a safe retry error", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({ ok: false, status: 503 }),
    );
    await expect(api("/test", z.unknown())).rejects.toThrow("unavailable");
  });
  it("does not swallow aborts", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockRejectedValue(new DOMException("Aborted", "AbortError")),
    );
    await expect(api("/test", z.unknown())).rejects.toThrow("Aborted");
  });
  it("requires media licensing fields", () => {
    expect(
      mediaSchema.safeParse({ image_url: "https://example.com/a" }).success,
    ).toBe(false);
  });
});
it("uses initials when a portrait is missing or fails", () => {
  const { rerender } = render(<Portrait name="Test Player" />);
  expect(
    screen.getByLabelText("Test Player: image unavailable"),
  ).toHaveTextContent("TP");
  rerender(
    <Portrait
      name="Test Player"
      media={{
        image_url: "https://upload.wikimedia.org/a.jpg",
        source_url: "https://commons.wikimedia.org/wiki/File:A",
        license: "CC BY 4.0",
        license_url: null,
        author: "A",
        attribution: "A",
        asset_type: "portrait",
        external_entity_id: "Q1",
      }}
    />,
  );
  fireEvent.error(screen.getByAltText("Test Player portrait"));
  expect(screen.getByLabelText("Test Player: image unavailable")).toBeVisible();
});
