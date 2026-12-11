"use client";
import {
  BarChart,
  Bar,
  CartesianGrid,
  Legend,
  LineChart,
  Line,
  ResponsiveContainer,
  ScatterChart,
  Scatter,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { Row } from "@/lib/api";
import { metric, labels } from "@/lib/format";
export function Plot({
  rows,
  kind = "bar",
  x = "team_name",
  a = "goals_for",
  b = "xg",
}: {
  rows: Row[];
  kind?: "bar" | "line" | "scatter";
  x?: string;
  a?: string;
  b?: string;
}) {
  return (
    <>
      <div
        className="chart"
        role="img"
        aria-label={
          kind === "scatter"
            ? "Team attack xG per match (higher is better) versus defence xGA per match (lower is better)"
            : `${labels[a] || a} compared with ${labels[b] || b}`
        }
      >
        <ResponsiveContainer width="100%" height="100%">
          {kind === "bar" ? (
            <BarChart
              data={rows}
              layout="vertical"
              margin={{ left: 10, right: 20 }}
            >
              <CartesianGrid strokeDasharray="2 4" horizontal={false} />
              <XAxis type="number" domain={[0, "auto"]} />
              <YAxis
                type="category"
                dataKey={x}
                width={95}
                tick={{ fontSize: 12 }}
              />
              <Tooltip />
              <Legend />
              <Bar
                dataKey={a}
                name={labels[a] || a}
                fill="var(--primary)"
                isAnimationActive={false}
              />
              <Bar
                dataKey={b}
                name={labels[b] || b}
                fill="var(--secondary)"
                isAnimationActive={false}
              />
            </BarChart>
          ) : kind === "line" ? (
            <LineChart data={rows} margin={{ left: 0, right: 20, bottom: 20 }}>
              <CartesianGrid strokeDasharray="2 4" />
              <XAxis dataKey={x} tick={{ fontSize: 11 }} />
              <YAxis domain={[0, "auto"]} />
              <Tooltip />
              <Line
                dataKey={a}
                name={labels[a] || a}
                stroke="var(--primary)"
                strokeWidth={2}
                isAnimationActive={false}
              />
            </LineChart>
          ) : (
            <ScatterChart margin={{ left: 12, right: 20, top: 10, bottom: 30 }}>
              <CartesianGrid strokeDasharray="2 4" />
              <XAxis
                type="number"
                dataKey="xg_per_match"
                name="Attack xG / match"
                domain={[0, "auto"]}
                label={{
                  value: "Attack: xG / match → better",
                  position: "bottom",
                  offset: 10,
                }}
              />
              <YAxis
                type="number"
                dataKey="xga_per_match"
                name="Defence xGA / match"
                domain={[0, "auto"]}
                reversed
                label={{
                  value: "Defence: lower xGA is better",
                  angle: -90,
                  position: "insideLeft",
                  fontSize: 11,
                }}
              />
              <Tooltip
                cursor={{ strokeDasharray: "3 3" }}
                content={({ active, payload }) => {
                  const row = payload?.[0]?.payload as Row | undefined;
                  return active && row ? (
                    <div className="chart-tooltip">
                      <strong>{String(row.team_name)}</strong>
                      <p>
                        xG / match: {metric("xg_per_match", row.xg_per_match)}
                        <br />
                        xGA / match:{" "}
                        {metric("xga_per_match", row.xga_per_match)}
                      </p>
                    </div>
                  ) : null;
                }}
              />
              <Scatter
                data={rows}
                name="Teams"
                fill="var(--primary)"
                isAnimationActive={false}
              />
            </ScatterChart>
          )}
        </ResponsiveContainer>
      </div>
      <details className="chart-data">
        <summary>View chart values</summary>
        <div className="table-scroll">
          <table>
            <thead>
              <tr>
                <th>{x.replaceAll("_", " ")}</th>
                <th>{kind === "scatter" ? "xG / match" : labels[a] || a}</th>
                {kind !== "line" && (
                  <th>{kind === "scatter" ? "xGA / match" : labels[b] || b}</th>
                )}
              </tr>
            </thead>
            <tbody>
              {rows.map((r, i) => (
                <tr key={i}>
                  <td>{String(r[x] ?? "N/A")}</td>
                  <td>
                    {metric(
                      kind === "scatter" ? "xg_per_match" : a,
                      r[kind === "scatter" ? "xg_per_match" : a],
                    )}
                  </td>
                  {kind !== "line" && (
                    <td>
                      {metric(
                        kind === "scatter" ? "xga_per_match" : b,
                        r[kind === "scatter" ? "xga_per_match" : b],
                      )}
                    </td>
                  )}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </details>
    </>
  );
}
