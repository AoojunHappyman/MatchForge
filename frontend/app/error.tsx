"use client";
import { Button } from "@/components/ui/button";
export default function ErrorPage({ reset }: { reset: () => void }) {
  return (
    <div role="alert" className="state">
      <h1>Unable to display this page.</h1>
      <Button onClick={reset}>Retry</Button>
    </div>
  );
}
