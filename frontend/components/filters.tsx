"use client";
import { z } from "zod";
import { useContext, useData, useRows } from "@/hooks/use-data";
import { text, type Params } from "@/lib/api";
import { Button } from "@/components/ui/button";
export function filterParams(search: URLSearchParams, keys: string[]): Params {
  return Object.fromEntries(
    keys
      .filter((k) => search.has(k))
      .map((k) => [k, search.get(k) || undefined]),
  );
}
export const playerFilters = [
  "search",
  "team_id",
  "position",
  "min_minutes",
  "min_passes",
  "sort_by",
  "sort_order",
  "page",
];
export function Filters({
  player = false,
  match = false,
  team = false,
  eligibility = false,
}: {
  player?: boolean;
  match?: boolean;
  team?: boolean;
  eligibility?: boolean;
}) {
  const ctx = useContext();
  const teams = useRows("/teams", { ...ctx.context, page_size: 100 });
  const options = useData(
    "/analytics/options",
    z.object({
      data: z.object({
        positions: z.array(z.string()),
        stages: z.array(z.string()),
      }),
    }),
    ctx.context,
  );
  return (
    <form
      className="filters"
      onSubmit={(e) => {
        e.preventDefault();
        const form = new FormData(e.currentTarget);
        ctx.set({ search: String(form.get("search") || "") });
      }}
    >
      {!match && (
        <label>
          Search
          <div className="search-control">
            <input
              key={ctx.search.get("search") || ""}
              name="search"
              defaultValue={ctx.search.get("search") || ""}
              placeholder={team ? "Find a team…" : "Find a player…"}
              maxLength={100}
            />
            <Button type="submit">Search</Button>
          </div>
        </label>
      )}
      {!team && (
        <label>
          Team
          <select
            aria-label="Team"
            value={ctx.search.get("team_id") || ""}
            onChange={(e) => ctx.set({ team_id: e.target.value })}
          >
            <option value="">All teams</option>
            {teams.data?.data.map((r) => (
              <option key={String(r.team_id)} value={String(r.team_id)}>
                {text(r, "team_name")}
              </option>
            ))}
          </select>
        </label>
      )}
      {player && (
        <label>
          Position
          <select
            aria-label="Position"
            value={ctx.search.get("position") || ""}
            onChange={(e) => ctx.set({ position: e.target.value })}
          >
            <option value="">All positions</option>
            {options.data?.data.positions.map((p) => (
              <option key={p}>{p}</option>
            ))}
          </select>
        </label>
      )}
      {player && (
        <label>
          Minimum minutes
          <select
            aria-label="Minimum minutes"
            value={ctx.search.get("min_minutes") ?? "180"}
            onChange={(e) => ctx.set({ min_minutes: e.target.value })}
          >
            {[0, 90, 180, 270, 450, 600].map((n) => (
              <option key={n} value={n}>
                {n} minutes
              </option>
            ))}
          </select>
        </label>
      )}
      {eligibility && (
        <label>
          Minimum passes
          <select
            aria-label="Minimum passes"
            value={ctx.search.get("min_passes") || "0"}
            onChange={(e) => ctx.set({ min_passes: e.target.value })}
          >
            {[0, 50, 100, 200, 500].map((n) => (
              <option key={n} value={n}>
                {n} passes
              </option>
            ))}
          </select>
        </label>
      )}
      {match && (
        <label>
          Stage
          <select
            aria-label="Stage"
            value={ctx.search.get("stage") || ""}
            onChange={(e) => ctx.set({ stage: e.target.value })}
          >
            <option value="">All stages</option>
            {options.data?.data.stages.map((p) => (
              <option key={p}>{p}</option>
            ))}
          </select>
        </label>
      )}
      <Button
        type="button"
        onClick={() =>
          ctx.set(
            Object.fromEntries(
              [...playerFilters, "stage"].map((k) => [k, undefined]),
            ),
          )
        }
      >
        Reset
      </Button>
    </form>
  );
}
