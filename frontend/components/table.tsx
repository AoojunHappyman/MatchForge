"use client";
/* TanStack Table owns its mutable table instance; React Compiler is not enabled. */
/* eslint-disable react-hooks/incompatible-library */
import Link from "next/link";
import {
  flexRender,
  getCoreRowModel,
  useReactTable,
  type ColumnDef,
} from "@tanstack/react-table";
import { ArrowDown, ArrowUp, ChevronLeft, ChevronRight } from "lucide-react";
import { useContext } from "@/hooks/use-data";
import { type Collection, type Row, text } from "@/lib/api";
import { labels, metric } from "@/lib/format";
import { Portrait } from "@/components/media";
import { Button } from "@/components/ui/button";
export function DataTable({
  data,
  fields,
  sort = true,
  rank = false,
  caption = "Historical tournament statistics",
}: {
  data: Collection;
  fields: string[];
  sort?: boolean;
  rank?: boolean;
  caption?: string;
}) {
  const ctx = useContext();
  const columns: ColumnDef<Row>[] = fields.map((key) => ({
    id: key,
    accessorKey: key,
    header: () =>
      sort ? (
        <button
          className="sort"
          onClick={() =>
            ctx.set({
              sort_by: key,
              sort_order:
                ctx.search.get("sort_by") === key &&
                ctx.search.get("sort_order") === "desc"
                  ? "asc"
                  : "desc",
            })
          }
        >
          {labels[key] || key.replaceAll("_", " ")}{" "}
          {ctx.search.get("sort_by") === key &&
            (ctx.search.get("sort_order") === "asc" ? (
              <ArrowUp size={12} />
            ) : (
              <ArrowDown size={12} />
            ))}
        </button>
      ) : (
        labels[key] || key.replaceAll("_", " ")
      ),
    cell: ({ row }) => {
      const r = row.original;
      if (key === "player_name")
        return (
          <Link className="identity" href={ctx.href(`/players/${r.player_id}`)}>
            <Portrait name={text(r, key)} media={r.media} />
            {text(r, key)}
          </Link>
        );
      if (key === "team_name" || key === "opponent_team_name")
        return (
          <Link
            className="identity"
            href={ctx.href(
              `/teams/${r[key === "team_name" ? "team_id" : "opponent_team_id"]}`,
            )}
          >
            <Portrait
              flag
              name={text(r, key)}
              media={key === "team_name" ? r.team_media : r.opponent_team_media}
            />
            {text(r, key)}
          </Link>
        );
      if (key === "match_date")
        return (
          <Link href={ctx.href(`/matches/${r.match_id}`)}>{text(r, key)}</Link>
        );
      return typeof r[key] === "number" ? metric(key, r[key]) : text(r, key);
    },
  }));
  if (rank)
    columns.unshift({
      id: "rank",
      header: "Order",
      cell: ({ row }) => (
        <span className="muted">
          {String(
            (data.pagination.page - 1) * data.pagination.page_size +
              row.index +
              1,
          ).padStart(2, "0")}
        </span>
      ),
    });
  const table = useReactTable({
    data: data.data,
    columns,
    getCoreRowModel: getCoreRowModel(),
    manualPagination: true,
    manualSorting: true,
  });
  return (
    <>
      <div
        className="table-scroll"
        tabIndex={0}
        role="region"
        aria-label={caption}
      >
        <table>
          <caption className="sr-only">{caption}</caption>
          <thead>
            {table.getHeaderGroups().map((g) => (
              <tr key={g.id}>
                {g.headers.map((h) => (
                  <th
                    key={h.id}
                    scope="col"
                    aria-sort={
                      ctx.search.get("sort_by") === h.id
                        ? ctx.search.get("sort_order") === "asc"
                          ? "ascending"
                          : "descending"
                        : undefined
                    }
                  >
                    {flexRender(h.column.columnDef.header, h.getContext())}
                  </th>
                ))}
              </tr>
            ))}
          </thead>
          <tbody>
            {table.getRowModel().rows.map((row) => (
              <tr key={row.id}>
                {row.getVisibleCells().map((cell) => (
                  <td key={cell.id}>
                    {flexRender(cell.column.columnDef.cell, cell.getContext())}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <Pagination data={data.pagination} />
    </>
  );
}

export function Pagination({ data }: { data: Collection["pagination"] }) {
  const ctx = useContext();
  return (
    <div className="pagination">
      <span>
        {data.total
          ? `${(data.page - 1) * data.page_size + 1}–${Math.min(data.page * data.page_size, data.total)}`
          : "0"}{" "}
        of {data.total} records
      </span>
      <div>
        <Button
          aria-label="Previous page"
          disabled={data.page <= 1}
          onClick={() => ctx.set({ page: data.page - 1 }, false)}
        >
          <ChevronLeft size={16} />
        </Button>
        <span className="page-number">
          {data.page} / {Math.max(data.total_pages, 1)}
        </span>
        <Button
          aria-label="Next page"
          disabled={data.page >= data.total_pages}
          onClick={() => ctx.set({ page: data.page + 1 }, false)}
        >
          <ChevronRight size={16} />
        </Button>
      </div>
    </div>
  );
}
