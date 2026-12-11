import { z } from "zod";
export const mediaSchema = z.object({
  image_url: z.url(),
  source_url: z.url(),
  license: z.string(),
  license_url: z.string().nullable(),
  author: z.string().nullable(),
  attribution: z.string().nullable(),
  asset_type: z.string(),
  external_entity_id: z.string(),
});
export type Media = z.infer<typeof mediaSchema>;
const scalar = z.union([z.string(), z.number(), z.boolean(), z.null()]);
export const rowSchema = z
  .object({
    media: mediaSchema.nullish(),
    team_media: mediaSchema.nullish(),
    home_team_media: mediaSchema.nullish(),
    away_team_media: mediaSchema.nullish(),
    opponent_team_media: mediaSchema.nullish(),
  })
  .catchall(scalar);
export type Row = z.infer<typeof rowSchema>;
export const collectionSchema = z.object({
  data: z.array(rowSchema),
  pagination: z.object({
    page: z.number(),
    page_size: z.number(),
    total: z.number(),
    total_pages: z.number(),
  }),
});
export type Collection = z.infer<typeof collectionSchema>;
export type Params = Record<string, string | number | undefined>;
export function queryString(params: Params) {
  const q = new URLSearchParams();
  Object.keys(params)
    .sort()
    .forEach((k) => {
      const v = params[k];
      if (v !== undefined && v !== "") q.set(k, String(v));
    });
  return q.toString();
}
export async function api<T>(
  path: string,
  schema: z.ZodType<T>,
  params: Params = {},
  signal?: AbortSignal,
): Promise<T> {
  if (!path.startsWith("/") || path.includes("://"))
    throw new Error("Invalid API path");
  const timeout = AbortSignal.timeout(15000);
  const response = await fetch(`/api/v1${path}?${queryString(params)}`, {
    signal: signal ? AbortSignal.any([signal, timeout]) : timeout,
    headers: { Accept: "application/json" },
  });
  if (!response.ok)
    throw new Error(
      response.status === 404
        ? "This record is not available."
        : response.status === 422
          ? "These filters are not supported."
          : "The data service is unavailable. Please retry.",
    );
  const parsed = schema.safeParse(await response.json());
  if (!parsed.success)
    throw new Error(
      "The data service returned an unsupported response. Please retry.",
    );
  return parsed.data;
}
export function number(row: Row, key: string): number | null {
  const value = row[key];
  return typeof value === "number" ? value : null;
}
export function text(row: Row, key: string): string {
  const value = row[key];
  return typeof value === "string" ? value : "N/A";
}
