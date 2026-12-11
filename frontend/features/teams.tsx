"use client";
import Link from "next/link";
import { useContext, useRows } from "@/hooks/use-data";
import { text } from "@/lib/api";
import { format, metric } from "@/lib/format";
import { Heading, Section, State, Strip, More } from "@/components/editorial";
import { Portrait } from "@/components/media";
import { Filters, filterParams } from "@/components/filters";
import { Plot } from "@/components/charts";
import { DataTable, Pagination } from "@/components/table";
export function Teams() {
  const ctx = useContext();
  const query = useRows("/analytics/team-leaderboard", {
    ...ctx.context,
    ...filterParams(ctx.search, ["search", "page"]),
    sort_by: "team_name",
    sort_order: "asc",
    page_size: 12,
  });
  return (
    <>
      <Heading
        index="04 · National team intelligence"
        title="The Art of the Game."
      >
        <p>
          National identities. Different ways to play. Explore the teams and the
          balance behind their tournament.
        </p>
      </Heading>
      <Filters team />
      <State query={query} empty={!query.data?.data.length}>
        {query.data && (
          <>
            <div className="team-grid">
              {query.data.data.map((r) => (
                <article className="team-tile" key={String(r.team_id)}>
                  <Portrait
                    name={text(r, "team_name")}
                    media={r.team_media}
                    flag
                  />
                  <h2>
                    <Link href={ctx.href(`/teams/${r.team_id}`)}>
                      {text(r, "team_name")}
                    </Link>
                  </h2>
                  <p>
                    {format(r.matches_played)} matches · {format(r.goals_for)}{" "}
                    goals
                  </p>
                  <p className="muted">
                    xG {format(r.xg, 2)} / xGA {format(r.xga, 2)}
                  </p>
                </article>
              ))}
            </div>
            <Pagination data={query.data.pagination} />
          </>
        )}
      </State>
    </>
  );
}
export function TeamProfile({ id }: { id: string }) {
  const ctx = useContext();
  const query = useRows(`/teams/${id}/stats`, ctx.context);
  const all = useRows("/analytics/team-leaderboard", {
    ...ctx.context,
    page_size: 100,
  });
  const history = useRows(`/teams/${id}/matches`, {
    ...ctx.context,
    page_size: 20,
    page: ctx.search.get("page") || 1,
    sort_by: "match_date",
    sort_order: "desc",
  });
  const row = query.data?.data[0];
  return (
    <>
      <More href="/teams">Back to Team Intelligence</More>
      <State query={query} empty={!row}>
        {row && (
          <>
            <Heading
              index="04 · Team intelligence"
              title={text(row, "team_name")}
            >
              <p className="identity">
                <Portrait
                  flag
                  name={text(row, "team_name")}
                  media={row.team_media}
                />
                The Art of the Game.
              </p>
              <p>
                A national identity, told through football. Historical
                tournament analysis.
              </p>
            </Heading>
            <Strip
              row={row}
              keys={[
                "matches_played",
                "wins",
                "draws",
                "losses",
                "goals_for",
                "goals_against",
              ]}
            />
            <div className="editorial-grid">
              <Section title="Attacking vs. Defensive Matrix">
                <p className="muted">
                  Higher xG per match is better; lower xGA per match is better.
                  Defence is reversed vertically, so the top-right is favorable.
                </p>
                <State query={all} empty={!all.data?.data.length}>
                  {all.data && <Plot rows={all.data.data} kind="scatter" />}
                </State>
              </Section>
              <Section title="The Balance of Performance">
                <Strip row={row} keys={["xg", "xga", "xg_difference"]} />
                <dl className="lab-facts">
                  <dt>Clean sheets</dt>
                  <dd>{format(row.clean_sheets)}</dd>
                  <dt>Pass completion</dt>
                  <dd>
                    {metric("pass_completion_pct", row.pass_completion_pct)}
                  </dd>
                  <dt>xG / match</dt>
                  <dd>{format(row.xg_per_match, 2)}</dd>
                  <dt>xGA / match</dt>
                  <dd>{format(row.xga_per_match, 2)}</dd>
                  <dt>Shootout wins / losses</dt>
                  <dd>
                    {format(row.shootout_wins)} / {format(row.shootout_losses)}
                  </dd>
                </dl>
                <p className="methodology">
                  Wins, draws and losses use normal/extra-time scores. Shootout
                  wins and losses are counted separately. Goals and xG exclude
                  shootout kicks.
                </p>
              </Section>
            </div>
          </>
        )}
      </State>
      <Section title="Match Archive">
        <State query={history} empty={!history.data?.data.length}>
          {history.data && (
            <DataTable
              data={history.data}
              fields={[
                "match_date",
                "opponent_team_name",
                "goals_for",
                "goals_against",
                "match_result",
                "shootout_result",
                "xg",
                "xga",
              ]}
              sort={false}
            />
          )}
        </State>
      </Section>
    </>
  );
}
