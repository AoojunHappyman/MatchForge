"use client";
import { useContext, useRows } from "@/hooks/use-data";
import { text } from "@/lib/api";
import { labels, metric } from "@/lib/format";
import { Heading, State } from "@/components/editorial";
import { Portrait, Credit } from "@/components/media";
import { Button } from "@/components/ui/button";
import { Filters, filterParams, playerFilters } from "@/components/filters";
import { DataTable } from "@/components/table";
const playerMetrics = [
  "goals",
  "assists",
  "xg",
  "xa",
  "xg_per90",
  "xa_per90",
  "chances_created",
  "pass_completion_pct",
];
const teamMetrics = [
  "goals_for",
  "xg",
  "xga",
  "xg_difference",
  "chances_created",
  "pass_completion_pct",
];
export function Leaderboards() {
  const ctx = useContext();
  const team = ctx.search.get("kind") === "team",
    kind = team ? "team" : "player",
    selected = ctx.search.get("sort_by") || (team ? "xg_difference" : "goals");
  const query = useRows(`/analytics/${kind}-leaderboard`, {
    ...ctx.context,
    ...(!team ? { min_minutes: 180 } : {}),
    ...filterParams(
      ctx.search,
      team
        ? ["search", "min_passes", "page", "sort_by", "sort_order"]
        : playerFilters,
    ),
    sort_by: selected,
    sort_order: ctx.search.get("sort_order") || "desc",
    page_size: 20,
  });
  const lead = query.data?.data[0];
  return (
    <>
      <Heading
        index="06 · Tournament rankings"
        title="The Standard of Excellence."
      >
        <p>
          A clear view of performance. Set an eligibility threshold, choose a
          metric, and explore the cohort.
        </p>
      </Heading>
      <div className="tabs" role="group" aria-label="Ranking type">
        {["player", "team"].map((k) => (
          <Button
            key={k}
            variant={kind === k ? "default" : "outline"}
            aria-pressed={kind === k}
            onClick={() =>
              ctx.set({
                ...Object.fromEntries(playerFilters.map((p) => [p, undefined])),
                kind: k,
              })
            }
          >
            {k === "player" ? "Player" : "Team"} rankings
          </Button>
        ))}
      </div>
      <label className="metric-select">
        Ranking metric{" "}
        <select
          aria-label="Ranking metric"
          value={selected}
          onChange={(e) =>
            ctx.set({ sort_by: e.target.value, sort_order: "desc" })
          }
        >
          {(team ? teamMetrics : playerMetrics).map((k) => (
            <option key={k} value={k}>
              {labels[k] || k}
            </option>
          ))}
        </select>
      </label>
      <Filters player={!team} team={team} eligibility />
      <p className="methodology">
        Eligibility is applied before ordering. Equal metric values use stable
        entity IDs; the displayed order does not imply a statistical tie-break.
        No shootout goals.
      </p>
      <State query={query} empty={!lead}>
        {query.data && lead && (
          <>
            {query.data.pagination.page === 1 && (
              <div className="leader">
                <span className="leader-rank">01</span>
                <div>
                  <Portrait
                    name={text(lead, team ? "team_name" : "player_name")}
                    media={lead.media}
                    large
                    flag={team}
                  />
                  {!team && <Credit media={lead.media} />}
                </div>
                <div>
                  <p className="eyebrow">Leading eligible {kind}</p>
                  <h2>{text(lead, team ? "team_name" : "player_name")}</h2>
                  <p className="mono">
                    {labels[selected]} · {metric(selected, lead[selected])}
                  </p>
                </div>
              </div>
            )}
            <DataTable
              data={query.data}
              fields={
                team
                  ? [
                      "team_name",
                      "matches_played",
                      "goals_for",
                      "xg",
                      "xga",
                      "xg_difference",
                      "pass_completion_pct",
                    ]
                  : [
                      "player_name",
                      "team_name",
                      "minutes_played",
                      "goals",
                      "assists",
                      "xg",
                      "xa",
                      "xg_per90",
                      "xa_per90",
                      "chances_created",
                      "pass_completion_pct",
                    ]
              }
              rank
            />
          </>
        )}
      </State>
    </>
  );
}
