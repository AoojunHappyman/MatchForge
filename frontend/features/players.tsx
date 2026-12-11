"use client";
import { useContext, useRows } from "@/hooks/use-data";
import { text } from "@/lib/api";
import { format } from "@/lib/format";
import {
  Heading,
  Section,
  State,
  Strip,
  Pair,
  More,
} from "@/components/editorial";
import { Portrait, Credit } from "@/components/media";
import { Filters, filterParams, playerFilters } from "@/components/filters";
import { DataTable } from "@/components/table";
import { Plot } from "@/components/charts";
export const playerFields = [
  "player_name",
  "team_name",
  "primary_position",
  "minutes_played",
  "goals",
  "assists",
  "xg",
  "xa",
  "xg_per90",
  "pass_completion_pct",
];
export function Players() {
  const ctx = useContext();
  const query = useRows("/analytics/player-leaderboard", {
    ...ctx.context,
    min_minutes: 180,
    sort_by: "xg",
    sort_order: "desc",
    ...filterParams(ctx.search, playerFilters),
    page_size: 20,
  });
  return (
    <>
      <Heading
        index="02 · Player research database"
        title="Beyond the Numbers."
      >
        <p>
          Find the players behind the performance. Filter the historical cohort
          and explore a detailed statistical dossier.
        </p>
      </Heading>
      <Filters player />
      <p className="eyebrow">
        {query.data?.pagination.total ?? "—"} eligible players · minutes include
        stoppage time
      </p>
      <State query={query} empty={!query.data?.data.length}>
        {query.data && (
          <DataTable data={query.data} fields={playerFields} rank />
        )}
      </State>
      <p className="methodology">
        Eligibility is applied before sorting. Equal values use stable player
        IDs to order rows; ordinal position is not a percentile.
      </p>
    </>
  );
}
export function PlayerProfile({ id }: { id: string }) {
  const ctx = useContext();
  const stats = useRows(`/players/${id}/stats`, {
    ...ctx.context,
    page_size: 20,
  });
  const history = useRows(`/players/${id}/matches`, {
    ...ctx.context,
    sort_by: "match_date",
    sort_order: "asc",
    page_size: 20,
    page: ctx.search.get("page") || 1,
  });
  const row = stats.data?.data[0];
  return (
    <>
      <More href="/players">Back to Player Explorer</More>
      <State query={stats} empty={!row}>
        {row && (
          <>
            <div className="profile-hero">
              <div>
                <Portrait
                  name={text(row, "player_name")}
                  media={row.media}
                  large
                  priority
                />
                <Credit media={row.media} />
              </div>
              <div>
                <p className="eyebrow">03 · Scouting dossier</p>
                <h1>{text(row, "player_name")}</h1>
                <p className="identity">
                  <Portrait
                    name={text(row, "team_name")}
                    media={row.team_media}
                    flag
                  />
                  {text(row, "team_name")} · {text(row, "primary_position")}
                </p>
                <p className="mono muted">
                  {format(row.appearances)} appearances · {format(row.starts)}{" "}
                  starts · {format(row.minutes_played, 1)} minutes
                </p>
                <p className="muted">
                  Portrait is illustrative and may date from a different season.
                </p>
              </div>
            </div>
            <Strip
              row={row}
              keys={["goals", "assists", "xg", "xa", "chances_created"]}
            />
            <div className="three-col">
              <Section label="01 · Finishing intelligence" title="Goals vs. xG">
                <Pair label="Goals / xG" a={row.goals} b={row.xg} />
              </Section>
              <Section
                label="02 · Creative intelligence"
                title="Assists vs. xA"
              >
                <Pair label="Assists / xA" a={row.assists} b={row.xa} />
              </Section>
              <Section label="03 · Performance intensity" title="Per-90 Output">
                <dl className="lab-facts">
                  {["goals_per90", "xg_per90", "xa_per90", "shots_per90"].map(
                    (k) => (
                      <div className="contents" key={k}>
                        <dt>{k.replaceAll("_", " ")}</dt>
                        <dd>{format(row[k], 2)}</dd>
                      </div>
                    ),
                  )}
                </dl>
              </Section>
            </div>
            <Section title="Passing Performance">
              <Strip
                row={row}
                keys={[
                  "passes_attempted",
                  "passes_completed",
                  "pass_completion_pct",
                ]}
              />
            </Section>
          </>
        )}
      </State>
      <Section label="04 · Tournament journey" title="Match-by-Match xG">
        <State query={history} empty={!history.data?.data.length}>
          {history.data && (
            <>
              <Plot
                kind="line"
                rows={history.data.data}
                x="match_date"
                a="xg"
              />
              <DataTable
                data={history.data}
                fields={[
                  "match_date",
                  "opponent_team_name",
                  "minutes_played",
                  "goals",
                  "assists",
                  "xg",
                  "xa",
                ]}
                sort={false}
              />
            </>
          )}
        </State>
      </Section>
    </>
  );
}
