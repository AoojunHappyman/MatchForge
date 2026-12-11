"use client";
import Link from "next/link";
import { z } from "zod";
import { useContext, useData, useRows } from "@/hooks/use-data";
import { rowSchema, text, type Row } from "@/lib/api";
import { format, labels } from "@/lib/format";
import { Heading, Section, State, Pair, More } from "@/components/editorial";
import { Portrait } from "@/components/media";
import { Filters, filterParams } from "@/components/filters";
import { DataTable, Pagination } from "@/components/table";
export function MatchList({ rows }: { rows: Row[] }) {
  const ctx = useContext();
  return (
    <div
      className="table-scroll"
      tabIndex={0}
      role="region"
      aria-label="Historical match results"
    >
      <table>
        <thead>
          <tr>
            <th>Date / stage</th>
            <th>Home</th>
            <th>Score</th>
            <th>Away</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={String(r.match_id)}>
              <td>
                <Link href={ctx.href(`/matches/${r.match_id}`)}>
                  {text(r, "match_date")}
                  <small className="muted block">
                    {text(r, "competition_stage")}
                  </small>
                </Link>
              </td>
              <td>
                <span className="identity">
                  <Portrait
                    flag
                    name={text(r, "home_team_name")}
                    media={r.home_team_media}
                  />
                  {text(r, "home_team_name")}
                </span>
              </td>
              <td>
                <Link
                  className="mono"
                  href={ctx.href(`/matches/${r.match_id}`)}
                >
                  {format(r.home_score)} – {format(r.away_score)}
                </Link>
              </td>
              <td>
                <span className="identity">
                  <Portrait
                    flag
                    name={text(r, "away_team_name")}
                    media={r.away_team_media}
                  />
                  {text(r, "away_team_name")}
                </span>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
export function Matches() {
  const ctx = useContext();
  const query = useRows("/matches", {
    ...ctx.context,
    ...filterParams(ctx.search, ["team_id", "stage", "page"]),
    sort_by: "match_date",
    sort_order: "desc",
    page_size: 12,
  });
  return (
    <>
      <Heading
        index="05 · Matchday programme & report"
        title="The Matchday Report."
      >
        <p>
          Revisit the moments. Understand the performance. The complete
          historical match archive.
        </p>
      </Heading>
      <Filters match />
      <State query={query} empty={!query.data?.data.length}>
        {query.data && (
          <>
            <MatchList rows={query.data.data} />
            <Pagination data={query.data.pagination} />
          </>
        )}
      </State>
    </>
  );
}
export function MatchProfile({ id }: { id: string }) {
  const ctx = useContext();
  const match = useData(`/matches/${id}`, z.object({ data: rowSchema }));
  const teams = useRows(`/matches/${id}/teams`, {
    ...ctx.context,
    page_size: 2,
  });
  const players = useRows(`/matches/${id}/players`, {
    ...ctx.context,
    ...filterParams(ctx.search, ["page", "sort_by", "sort_order"]),
    sort_by: ctx.search.get("sort_by") || "xg",
    sort_order: ctx.search.get("sort_order") || "desc",
    page_size: 20,
  });
  const row = match.data?.data;
  const home = teams.data?.data.find((r) => r.is_home),
    away = teams.data?.data.find((r) => r.is_home === false);
  return (
    <>
      <More href="/matches">Back to Match Archive</More>
      <Heading
        index="05 · Matchday programme & report"
        title="The Matchday Report."
      />
      <State query={match} empty={!row}>
        {row && (
          <div className="scoreboard">
            <p className="eyebrow">
              {text(row, "competition_stage")} · {text(row, "match_date")} ·{" "}
              {text(row, "stadium_name")}
            </p>
            <div className="scoreline">
              <span className="identity">
                {text(row, "home_team_name")}
                <Portrait
                  flag
                  name={text(row, "home_team_name")}
                  media={row.home_team_media}
                />
              </span>
              <strong className="score">
                {format(row.home_score)} – {format(row.away_score)}
              </strong>
              <span className="identity">
                <Portrait
                  flag
                  name={text(row, "away_team_name")}
                  media={row.away_team_media}
                />
                {text(row, "away_team_name")}
              </span>
            </div>
            <p className="muted">
              Match goals · excludes penalty shootout kicks
            </p>
            {home?.shootout_result && (
              <p className="shootout">
                Penalty shootout:{" "}
                {home.shootout_result === "W"
                  ? text(row, "home_team_name")
                  : text(row, "away_team_name")}{" "}
                won. Kick score unavailable in the warehouse.
              </p>
            )}
          </div>
        )}
      </State>
      <Section title="Mirrored Match Metrics">
        <State query={teams} empty={!home || !away}>
          {home && away && (
            <>
              <p className="muted">
                {text(home, "team_name")} (left) · {text(away, "team_name")}{" "}
                (right). Shared scale within each metric.
              </p>
              {[
                "xg",
                "shots",
                "shots_on_target",
                "pass_completion_pct",
                "chances_created",
              ].map((k) => (
                <Pair key={k} label={labels[k]} a={home[k]} b={away[k]} />
              ))}
            </>
          )}
        </State>
      </Section>
      <Section title="Player Performance Matrix">
        <State query={players} empty={!players.data?.data.length}>
          {players.data && (
            <DataTable
              data={players.data}
              fields={[
                "player_name",
                "team_name",
                "minutes_played",
                "goals",
                "assists",
                "xg",
                "xa",
                "chances_created",
              ]}
            />
          )}
        </State>
      </Section>
    </>
  );
}
