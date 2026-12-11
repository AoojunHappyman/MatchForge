"use client";
import Link from "next/link";
import { ArrowRight, RefreshCw } from "lucide-react";
import { Button } from "@/components/ui/button";
import { format, labels, metric } from "@/lib/format";
import { type Row } from "@/lib/api";
import { useContext } from "@/hooks/use-data";
export function Heading({
  index,
  title,
  children,
}: {
  index: string;
  title: string;
  children?: React.ReactNode;
}) {
  return (
    <header className="heading">
      <p className="eyebrow">
        {index} · Football intelligence / Historical archive
      </p>
      <h1>{title}</h1>
      {children && <div className="intro">{children}</div>}
    </header>
  );
}
export function Section({
  label,
  title,
  children,
}: {
  label?: string;
  title: string;
  children: React.ReactNode;
}) {
  return (
    <section className="section">
      {label && <p className="eyebrow">{label}</p>}
      <h2>{title}</h2>
      {children}
    </section>
  );
}
export function Strip({
  row,
  keys,
}: {
  row: Row | Record<string, unknown>;
  keys: string[];
}) {
  return (
    <dl className="stat-strip">
      {keys.map((key) => (
        <div key={key}>
          <dt>{labels[key] || key.replaceAll("_", " ")}</dt>
          <dd>{metric(key, row[key])}</dd>
        </div>
      ))}
    </dl>
  );
}
type QueryState = {
  isPending: boolean;
  isError: boolean;
  error: Error | null;
  refetch: () => unknown;
};
export function State({
  query,
  empty,
  children,
}: {
  query: QueryState;
  empty?: boolean;
  children: React.ReactNode;
}) {
  if (query.isPending)
    return (
      <div role="status" className="loading">
        Loading the archive
        <span className="skeleton" />
      </div>
    );
  if (query.isError)
    return (
      <div role="alert" className="state">
        <h2>Unable to load this section</h2>
        <p>{query.error?.message}</p>
        <Button onClick={() => query.refetch()}>
          <RefreshCw size={16} /> Retry
        </Button>
      </div>
    );
  if (empty)
    return (
      <div className="state">
        <h2>No matching records</h2>
        <p>Try another team, season or eligibility threshold.</p>
      </div>
    );
  return <>{children}</>;
}
export function More({
  href,
  children,
}: {
  href: string;
  children: React.ReactNode;
}) {
  const ctx = useContext();
  return (
    <Link className="more" href={ctx.href(href)}>
      {children}
      <ArrowRight size={14} />
    </Link>
  );
}
export function Pair({
  label,
  a,
  b,
}: {
  label: string;
  a: unknown;
  b: unknown;
}) {
  const values = [a, b].filter((v): v is number => typeof v === "number");
  const max = Math.max(...values, 1);
  return (
    <div className="pair">
      <span className="mono">{format(a, 2)}</span>
      <span className="bar reverse">
        <i
          style={{ width: `${typeof a === "number" ? (a / max) * 100 : 0}%` }}
        />
      </span>
      <span>{label}</span>
      <span className="bar gold">
        <i
          style={{ width: `${typeof b === "number" ? (b / max) * 100 : 0}%` }}
        />
      </span>
      <span className="mono">{format(b, 2)}</span>
    </div>
  );
}
