import { Overview } from "@/features/overview";
import { ServerData, dataset, type Search } from "@/lib/server-data";
import { z } from "zod";
export default async function Page({
  searchParams,
}: {
  searchParams: Promise<Search>;
}) {
  const context = await dataset(await searchParams, "/");
  return (
    <ServerData
      requests={[
        {
          path: "/analytics/overview",
          params: context,
          schema: z.object({
            data: z.object({
              matches: z.number(),
              teams: z.number(),
              players: z.number(),
              players_indexed: z.number(),
              goals: z.number().nullable(),
              xg: z.number().nullable(),
              shots: z.number().nullable(),
            }),
          }),
        },
        {
          path: "/analytics/player-leaderboard",
          params: {
            ...context,
            min_minutes: 0,
            sort_by: "goals",
            sort_order: "desc",
            page_size: 4,
          },
        },
        {
          path: "/analytics/player-leaderboard",
          params: {
            ...context,
            min_minutes: 0,
            sort_by: "chances_created",
            sort_order: "desc",
            page_size: 4,
          },
        },
        {
          path: "/analytics/team-leaderboard",
          params: {
            ...context,
            sort_by: "xg",
            sort_order: "desc",
            page_size: 8,
          },
        },
        {
          path: "/matches",
          params: {
            ...context,
            sort_by: "match_date",
            sort_order: "desc",
            page_size: 4,
          },
        },
      ]}
    >
      <Overview />
    </ServerData>
  );
}
