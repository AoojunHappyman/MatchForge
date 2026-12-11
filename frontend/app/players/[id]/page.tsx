import { notFound } from "next/navigation";
import { PlayerProfile } from "@/features/players";
export default async function Page({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;
  if (!/^[1-9]\d*$/.test(id)) notFound();
  return <PlayerProfile id={id} />;
}
