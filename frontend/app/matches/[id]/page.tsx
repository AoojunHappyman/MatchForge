import { notFound } from "next/navigation";
import { MatchProfile } from "@/features/matches";
export default async function Page({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;
  if (!/^[1-9]\d*$/.test(id)) notFound();
  return <MatchProfile id={id} />;
}
