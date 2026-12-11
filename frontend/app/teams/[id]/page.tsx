import { notFound } from "next/navigation";
import { TeamProfile } from "@/features/teams";
export default async function Page({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;
  if (!/^[1-9]\d*$/.test(id)) notFound();
  return <TeamProfile id={id} />;
}
