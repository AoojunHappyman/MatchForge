"use client";
import { z } from "zod";
import { useContext, useData } from "@/hooks/use-data";
import { format } from "@/lib/format";
import { Heading, Section, State } from "@/components/editorial";
const publication = z.object({
  competition_id: z.number(),
  season_id: z.number(),
  run_id: z.string(),
  gold_run_id: z.string(),
  source_revision: z.string(),
  published_at: z.string(),
});
const labSchema = z.object({
  data: z.object({
    publications: z.array(publication),
    catalogue: z.array(z.object({ name: z.string(), records: z.number() })),
    runs: z.array(
      z.object({
        run_id: z.string(),
        command: z.string(),
        started_at: z.string().nullable(),
        finished_at: z.string().nullable(),
        duration_seconds: z.number().nullable(),
        status: z.string(),
        match_count: z.number().nullable(),
      }),
    ),
    benchmarks: z.array(
      z.object({
        run_id: z.string(),
        match_count: z.number(),
        input_events: z.number(),
        output_records: z.number(),
        total_seconds: z.number(),
        transformation_seconds: z.number(),
        validation_seconds: z.number(),
        spark_version: z.string(),
        cache_state: z.string(),
        hardware: z.object({
          platform: z.string(),
          cpu_count: z.number(),
          processor: z.string(),
        }),
        spark: z.object({
          master: z.string(),
          driver_memory: z.string(),
          shuffle_partitions: z.number(),
        }),
      }),
    ),
    quality: z.array(
      z.object({
        run_id: z.string(),
        status: z.string(),
        warning_count: z.number().nullable().optional(),
        checks: z
          .array(
            z.object({
              table: z.string(),
              rule: z.string(),
              status: z.string(),
              records: z.number().nullable(),
              severity: z.string(),
            }),
          )
          .optional(),
        tables: z.record(
          z.string(),
          z.object({
            output_records: z.number().nullable(),
            duplicate_keys: z.number().nullable(),
          }),
        ),
      }),
    ),
    media_coverage: z.object({ player: z.number(), team: z.number() }),
  }),
});
export function DataLab() {
  const ctx = useContext();
  const query = useData("/metadata/data-lab", labSchema, ctx.context);
  const data = query.data?.data;
  return (
    <>
      <Heading
        index="07 · Engineering transparency"
        title="Behind the Beautiful Game."
      >
        <p>
          From open football events to reproducible intelligence. Follow the
          data, inspect the evidence, understand the limits.
        </p>
      </Heading>
      <Section title="The Data Architecture">
        <div className="architecture">
          StatsBomb → Bronze → Silver → Gold → PostgreSQL → FastAPI → Next.js
        </div>
        <p className="methodology">
          Native PySpark transformations produce the authoritative Gold metrics.
          PostgreSQL serves the validated publication; this interface formats
          those values.
        </p>
      </Section>
      <State query={query} empty={!data?.publications.length}>
        {data && (
          <>
            <div className="two-col">
              <Section title="Dataset Catalogue">
                <div className="table-scroll">
                  <table>
                    <thead>
                      <tr>
                        <th>Published table</th>
                        <th>Records</th>
                      </tr>
                    </thead>
                    <tbody>
                      {data.catalogue.map((r) => (
                        <tr key={r.name}>
                          <td>{r.name}</td>
                          <td>{format(r.records)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
                <p className="methodology">
                  Shared player and team dimensions retain warehouse-wide
                  identity coverage.
                </p>
              </Section>
              <Section title="Publication Record">
                {data.publications.map((p) => (
                  <div className="run" key={p.run_id}>
                    <p>
                      Competition {p.competition_id} / season {p.season_id}
                    </p>
                    <p>
                      Published: <time>{p.published_at}</time>
                    </p>
                    <p className="mono">Gold run: {p.gold_run_id}</p>
                    <a
                      href={`https://github.com/statsbomb/open-data/tree/${p.source_revision}`}
                    >
                      View pinned StatsBomb source
                    </a>
                  </div>
                ))}
              </Section>
            </div>
            <div className="two-col">
              <Section title="Pipeline Observatory">
                <p className="methodology">
                  Recorded successful runs linked to this publication. This is
                  an execution archive, not live monitoring.
                </p>
                {data.runs.length ? (
                  data.runs.map((r) => (
                    <div className="run" key={r.run_id}>
                      <p>
                        <strong>{r.command.toUpperCase()}</strong> · {r.status}{" "}
                        · {format(r.duration_seconds, 2)} seconds
                      </p>
                      <p>{r.finished_at}</p>
                      <small className="mono">{r.run_id}</small>
                    </div>
                  ))
                ) : (
                  <p>
                    Verified run reports are unavailable in this deployment.
                  </p>
                )}
              </Section>
              <Section title="Data Quality">
                {data.quality.length ? (
                  data.quality.map((q) => (
                    <div key={q.run_id}>
                      <h3>{q.status}</h3>
                      <p>
                        {format(q.warning_count)} recorded warnings ·{" "}
                        {format(q.checks?.length)} validation checks
                      </p>
                      <details className="chart-data">
                        <summary>Inspect validation evidence</summary>
                        <div className="table-scroll">
                          <table>
                            <thead>
                              <tr>
                                <th>Table / rule</th>
                                <th>Status</th>
                                <th>Affected records</th>
                              </tr>
                            </thead>
                            <tbody>
                              {q.checks?.map((c, i) => (
                                <tr key={i}>
                                  <td>
                                    {c.table} / {c.rule}
                                  </td>
                                  <td>
                                    {c.status} · {c.severity}
                                  </td>
                                  <td>{format(c.records)}</td>
                                </tr>
                              ))}
                            </tbody>
                          </table>
                        </div>
                      </details>
                      <p className="methodology">
                        Recorded Gold validation checks schema, primary-key
                        uniqueness, referential integrity and metric
                        reconciliation before publication.
                      </p>
                      <dl className="lab-facts">
                        {Object.entries(q.tables).map(([name, t]) => (
                          <div className="contents" key={name}>
                            <dt>{name}</dt>
                            <dd>{format(t.output_records)} rows</dd>
                          </div>
                        ))}
                      </dl>
                    </div>
                  ))
                ) : (
                  <p>
                    Quality report unavailable. No passing status is inferred.
                  </p>
                )}
                <p className="methodology">
                  Reversed source position intervals are excluded and reported
                  as warnings when present. Minutes include observed stoppage
                  time.
                </p>
              </Section>
            </div>
            <Section title="Measured Benchmarks">
              {data.benchmarks.length ? (
                data.benchmarks.map((b) => (
                  <article key={b.run_id}>
                    <dl className="stat-strip">
                      <div>
                        <dt>Matches</dt>
                        <dd>{b.match_count}</dd>
                      </div>
                      <div>
                        <dt>Input events</dt>
                        <dd>{format(b.input_events)}</dd>
                      </div>
                      <div>
                        <dt>Total seconds</dt>
                        <dd>{format(b.total_seconds, 2)}</dd>
                      </div>
                      <div>
                        <dt>Transform seconds</dt>
                        <dd>{format(b.transformation_seconds, 2)}</dd>
                      </div>
                    </dl>
                    <p className="methodology">
                      {b.hardware.platform}; {b.hardware.processor};{" "}
                      {b.hardware.cpu_count} logical CPUs. Spark{" "}
                      {b.spark_version}, {b.spark.master}, driver{" "}
                      {b.spark.driver_memory}, {b.spark.shuffle_partitions}{" "}
                      shuffle partitions. {b.cache_state}. Local observations,
                      not a production capacity claim.
                    </p>
                  </article>
                ))
              ) : (
                <p>Measured benchmark metadata unavailable.</p>
              )}
            </Section>
            <Section title="Media Provenance">
              <p>
                {data.media_coverage.team} verified team flags ·{" "}
                {data.media_coverage.player} verified player portraits.
              </p>
              <p className="methodology">
                Wikidata names and citizenship are checked against curated
                StatsBomb mappings. Wikimedia Commons supplies per-image source,
                author and licence. Only verified, licensed assets are served.
                Image credits accompany featured portraits; all assets and
                licences are listed in the repository media report. Portraits
                may depict a different season. Unresolved players use initials.
                No licensed historical team photograph is currently selected:
                team pages use an editorial typographic hero. Flag symbols may
                carry non-copyright usage restrictions.
              </p>
            </Section>
          </>
        )}
      </State>
      <Section title="Methodology">
        <dl className="methodology">
          <dt>Goals & expected goals</dt>
          <dd>
            StatsBomb shot xG is preserved. Player goals exclude own goals; team
            goals include them. Penalty shootout kicks are excluded from match
            goals, shots and xG.
          </dd>
          <dt>Expected assists & chances</dt>
          <dd>
            xA sums the linked assisted-shot xG. Chances created follow the
            existing Gold assist and key-pass definition.
          </dd>
          <dt>Minutes & per-90</dt>
          <dd>
            Minutes use valid observed position intervals, including stoppage
            time. Per-90 values come directly from Gold and can differ from
            providers that cap minutes at 90 or 120.
          </dd>
          <dt>Missing data</dt>
          <dd>
            Nulls display N/A. Actual zero values remain zero. No live results,
            predicted scores or invented events are presented.
          </dd>
          <dt>Attribution</dt>
          <dd>
            Football data by{" "}
            <a href="https://github.com/statsbomb/open-data">
              StatsBomb Open Data
            </a>
            . Images by individual Wikimedia Commons contributors under the
            licence shown with each asset.
          </dd>
        </dl>
      </Section>
    </>
  );
}
