"use client";
import { useQuery } from "@tanstack/react-query";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { z } from "zod";
import { api, collectionSchema, queryString, type Params } from "@/lib/api";
export function useData<T>(
  path: string,
  schema: z.ZodType<T>,
  params: Params = {},
  enabled = true,
) {
  return useQuery({
    queryKey: [path, queryString(params)],
    queryFn: ({ signal }) => api(path, schema, params, signal),
    enabled,
    staleTime: 300000,
    retry: 1,
  });
}
export function useRows(path: string, params: Params = {}) {
  return useData(path, collectionSchema, params);
}
export function changedParams(current: string, changes: Params, reset = true) {
  const q = new URLSearchParams(current);
  if (reset) q.delete("page");
  Object.entries(changes).forEach(([k, v]) => {
    if (v === undefined || v === "") q.delete(k);
    else q.set(k, String(v));
  });
  return q.toString();
}
export function useContext() {
  const search = useSearchParams(),
    router = useRouter(),
    path = usePathname();
  const context: Params = {
    competition_id: search.get("competition_id") || undefined,
    season_id: search.get("season_id") || undefined,
  };
  return {
    search,
    context,
    set: (values: Params, reset = true) =>
      router.push(
        `${path}?${changedParams(search.toString(), values, reset)}`,
        { scroll: false },
      ),
    href: (target: string) => `${target}?${queryString(context)}`,
  };
}
