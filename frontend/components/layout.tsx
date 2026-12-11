"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import { Menu, X } from "lucide-react";
import { useContext, useRows } from "@/hooks/use-data";
import { text } from "@/lib/api";
import { Button } from "@/components/ui/button";
const links = [
  ["/", "Overview"],
  ["/players", "Players"],
  ["/teams", "Teams"],
  ["/matches", "Matches"],
  ["/leaderboards", "Leaderboards"],
  ["/data-lab", "Data Lab"],
];
export function Masthead() {
  const ctx = useContext(),
    path = usePathname(),
    [open, setOpen] = useState(false);
  const competitions = useRows("/competitions", { page_size: 100 });
  const selected = String(
    ctx.context.competition_id ||
      competitions.data?.data[0]?.competition_id ||
      "",
  );
  const seasons = useRows(`/competitions/${selected || 1}/seasons`, {
    page_size: 100,
  });
  useEffect(() => {
    const first = competitions.data?.data[0];
    if (first && !ctx.context.competition_id)
      ctx.set({
        competition_id: String(first.competition_id),
        season_id: String(first.season_id),
      });
    else if (
      ctx.context.competition_id &&
      !ctx.context.season_id &&
      seasons.data?.data[0]
    )
      ctx.set({ season_id: String(seasons.data.data[0].season_id) });
  }, [competitions.data, seasons.data, ctx]);
  const items = [
    ...new Map(
      competitions.data?.data.map((r) => [r.competition_id, r]),
    ).values(),
  ];
  return (
    <header className="masthead">
      <a href="#main" className="skip">
        Skip to content
      </a>
      <div className="edition">
        <span>STATSBOMB OPEN DATA · HISTORICAL ARCHIVE</span>
        <div className="dataset-controls">
          <label>
            Competition
            <select
              aria-label="Competition"
              value={selected}
              onChange={(e) =>
                ctx.set({
                  competition_id: e.target.value,
                  season_id: undefined,
                  team_id: undefined,
                  page: undefined,
                })
              }
            >
              {items.map((r) => (
                <option
                  key={String(r.competition_id)}
                  value={String(r.competition_id)}
                >
                  {text(r, "competition_name")}
                </option>
              ))}
            </select>
          </label>
          <label>
            Season
            <select
              aria-label="Season"
              value={String(
                ctx.context.season_id || seasons.data?.data[0]?.season_id || "",
              )}
              onChange={(e) =>
                ctx.set({
                  competition_id: selected,
                  season_id: e.target.value,
                  team_id: undefined,
                })
              }
            >
              {seasons.data?.data.map((r) => (
                <option key={String(r.season_id)} value={String(r.season_id)}>
                  {text(r, "season_name")}
                </option>
              ))}
            </select>
          </label>
        </div>
      </div>
      <div className="masthead-main">
        <Link className="brand" href={ctx.href("/")}>
          MATCHFORGE
        </Link>
        <span className="tagline">The Beautiful Game, Engineered.</span>
        <Button
          className="mobile-toggle"
          aria-label={open ? "Close navigation" : "Open navigation"}
          aria-expanded={open}
          onClick={() => setOpen(!open)}
        >
          {open ? <X size={20} /> : <Menu size={20} />}
        </Button>
        <nav aria-label="Main navigation" className={open ? "nav open" : "nav"}>
          {links.map(([href, name]) => (
            <Link
              key={href}
              aria-current={
                (href === "/" ? path === "/" : path.startsWith(href))
                  ? "page"
                  : undefined
              }
              href={ctx.href(href)}
              onClick={() => setOpen(false)}
            >
              {name}
            </Link>
          ))}
        </nav>
      </div>
    </header>
  );
}
export function Footer() {
  return (
    <footer>
      <span className="brand">
        MATCHFORGE{" "}
        <span className="footer-tag">— THE BEAUTIFUL GAME, ENGINEERED.</span>
      </span>
      <p>
        Powered by PySpark · PostgreSQL · FastAPI
        <br />
        Football data:{" "}
        <a href="https://github.com/statsbomb/open-data">StatsBomb Open Data</a>
        <br />
        Historical analysis · No live feed
      </p>
    </footer>
  );
}
