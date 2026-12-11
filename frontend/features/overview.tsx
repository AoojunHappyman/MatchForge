"use client";
import Link from "next/link";
import { z } from "zod";
import { useContext, useData, useRows } from "@/hooks/use-data";
import { type Row, text } from "@/lib/api";
import { format } from "@/lib/format";
import { Heading, Section, State, Strip, More } from "@/components/editorial";
import { Portrait, Credit } from "@/components/media";
import { Plot } from "@/components/charts";
import { MatchList } from "@/features/matches";
export function Ranking({ rows, metric }: { rows: Row[]; metric: string }) {
  const ctx = useContext();
  return (
    <ol className="rank-list">
      {rows.map((r, i) => (
        <li key={String(r.player_id)}>
          <span className="mono muted">{String(i + 1).padStart(2, "0")}</span>
          <Link className="identity" href={ctx.href(`/players/${r.player_id}`)}>
            <Portrait name={text(r, "player_name")} media={r.media} />
            <span>
              {text(r, "player_name")}
              <small className="muted block">{text(r, "team_name")}</small>
            </span>
          </Link>
          <span className="value">{format(r[metric])}</span>
        </li>
      ))}
    </ol>
  );
}
const overviewSchema = z.object({
  data: z.object({
    matches: z.number(),
    teams: z.number(),
    players: z.number(),
    players_indexed: z.number(),
    goals: z.number().nullable(),
    xg: z.number().nullable(),
    shots: z.number().nullable(),
  }),
});
export function Overview() {
  const ctx = useContext();
  const summary = useData("/analytics/overview", overviewSchema, ctx.context);
  const scorers = useRows("/analytics/player-leaderboard", {
    ...ctx.context,
    min_minutes: 0,
    sort_by: "goals",
    sort_order: "desc",
    page_size: 4,
  });
  const creators = useRows("/analytics/player-leaderboard", {
    ...ctx.context,
    min_minutes: 0,
    sort_by: "chances_created",
    sort_order: "desc",
    page_size: 4,
  });
  const teams = useRows("/analytics/team-leaderboard", {
    ...ctx.context,
    sort_by: "xg",
    sort_order: "desc",
    page_size: 8,
  });
  const matches = useRows("/matches", {
    ...ctx.context,
    sort_by: "match_date",
    sort_order: "desc",
    page_size: 4,
  });
  const lead = scorers.data?.data[0];
  return (
    <>
      <div className="hero">
        <Heading
          index="01 · Tournament intelligence"
          title="The Game, Decoded."
        >
          <p>
            Every goal has a story. Every pass, a purpose. Explore the patterns
            behind international football, through the lens of open data.
          </p>
          <p className="eyebrow">Historical results · Selected competition</p>
        </Heading>
        <State query={scorers} empty={!lead}>
          {lead && (
            <div>
              <Link href={ctx.href(`/players/${lead.player_id}`)}>
                <Portrait
                  name={text(lead, "player_name")}
                  media={lead.media}
                  large
                  priority
                />
                <p className="feature-name">{text(lead, "player_name")}</p>
              </Link>
              <span className="eyebrow">
                {text(lead, "team_name")} · {format(lead.goals)} goals
              </span>
              <Credit media={lead.media} />
            </div>
          )}
        </State>
      </div>
      <State query={summary} empty={summary.data?.data.matches === 0}>
        {summary.data && (
          <Strip
            row={summary.data.data}
            keys={["matches", "players_indexed", "teams", "goals", "xg"]}
          />
        )}
      </State>
      <div className="editorial-grid">
        <Section
          label="01 · The tournament in perspective"
          title="Goals vs. Expected Goals"
        >
          <p className="muted">
            Eight teams with the highest xG. Actual team goals include own
            goals; shootouts are excluded.
          </p>
          <State query={teams} empty={!teams.data?.data.length}>
            {teams.data && <Plot rows={teams.data.data} />}
          </State>
          <More href="/teams">Explore every national team</More>
        </Section>
        <div>
          <Section title="Top Goalscorers">
            <State query={scorers} empty={!lead}>
              {scorers.data && (
                <Ranking rows={scorers.data.data} metric="goals" />
              )}
            </State>
          </Section>
          <Section title="Leading Chance Creators">
            <State query={creators} empty={!creators.data?.data.length}>
              {creators.data && (
                <Ranking rows={creators.data.data} metric="chances_created" />
              )}
            </State>
          </Section>
        </div>
      </div>
      <div className="editorial-grid">
        <Section title="Recent Historical Results">
          <State query={matches} empty={!matches.data?.data.length}>
            {matches.data && <MatchList rows={matches.data.data} />}
          </State>
          <More href="/matches">Full match archive</More>
        </Section>
        <Section title="Methodology & Coverage">
          <dl className="lab-facts">
            <dt>Players with appearances</dt>
            <dd>{format(summary.data?.data.players)}</dd>
            <dt>Shots, excluding shootouts</dt>
            <dd>{format(summary.data?.data.shots)}</dd>
            <dt>Source</dt>
            <dd>StatsBomb Open Data</dd>
          </dl>
          <p className="methodology">
            Minutes include observed stoppage time. Expected goals and assists
            retain the published Gold definitions. Indexed player coverage is
            warehouse-wide; participating players follow the selected
            tournament.
          </p>
          <More href="/data-lab">Inside the data</More>
        </Section>
      </div>
    </>
  );
}
