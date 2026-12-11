import {
  HydrationBoundary,
  QueryClient,
  dehydrate,
} from "@tanstack/react-query";
import { redirect } from "next/navigation";
import { z } from "zod";
import { collectionSchema, queryString, type Params } from "@/lib/api";

export type Search = Record<string, string | string[] | undefined>;
export async function serverGet(path: string, params: Params) {
  const origin = new URL(process.env.API_BASE_URL || "http://127.0.0.1:8000")
    .origin;
  const response = await fetch(
    `${origin}/api/v1${path}?${queryString(params)}`,
    { signal: AbortSignal.timeout(10000), cache: "no-store" },
  );
  if (!response.ok) throw new Error("Data service unavailable");
  return response.json();
}
export async function dataset(search: Search, path: string): Promise<Params> {
  const params: Params = Object.fromEntries(
    Object.entries(search).filter(([, v]) => typeof v === "string"),
  ) as Params;
  if (!params.competition_id || !params.season_id) {
    let first;
    try {
      first = collectionSchema.parse(
        await serverGet("/competitions", {
          competition_id: params.competition_id,
          page_size: 1,
        }),
      ).data[0];
    } catch {
      return {
        competition_id: params.competition_id,
        season_id: params.season_id,
      };
    }
    if (first)
      redirect(
        `${path}?${queryString({ ...params, competition_id: String(first.competition_id), season_id: String(first.season_id) })}`,
      );
  }
  return { competition_id: params.competition_id, season_id: params.season_id };
}
export type Prefetch = { path: string; params: Params; schema?: z.ZodType };
export async function ServerData({
  requests,
  children,
}: {
  requests: Prefetch[];
  children: React.ReactNode;
}) {
  const client = new QueryClient();
  await Promise.all(
    requests.map(({ path, params, schema = collectionSchema }) =>
      client.prefetchQuery({
        queryKey: [path, queryString(params)],
        queryFn: async () => schema.parse(await serverGet(path, params)),
        staleTime: 300000,
      }),
    ),
  );
  return (
    <HydrationBoundary state={dehydrate(client)}>{children}</HydrationBoundary>
  );
}
