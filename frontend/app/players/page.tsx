import { Players } from "@/features/players";
import { ServerData, dataset, type Search } from "@/lib/server-data";
export const metadata = { title: "Player Explorer" };
export default async function Page({
  searchParams,
}: {
  searchParams: Promise<Search>;
}) {
  const search = await searchParams,
    context = await dataset(search, "/players");
  const filters = Object.fromEntries(
    [
      "search",
      "team_id",
      "position",
      "min_minutes",
      "min_passes",
      "sort_by",
      "sort_order",
      "page",
    ]
      .filter((k) => typeof search[k] === "string")
      .map((k) => [k, search[k] as string]),
  );
  return (
    <ServerData
      requests={[
        {
          path: "/analytics/player-leaderboard",
          params: {
            ...context,
            min_minutes: 180,
            sort_by: "xg",
            sort_order: "desc",
            ...filters,
            page_size: 20,
          },
        },
      ]}
    >
      <Players />
    </ServerData>
  );
}
