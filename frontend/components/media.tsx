"use client";
import Image from "next/image";
import { useState } from "react";
import type { Media } from "@/lib/api";
export function initials(name: string) {
  return name
    .split(" ")
    .filter(Boolean)
    .slice(0, 2)
    .map((s) => s[0])
    .join("");
}
export function Portrait({
  media,
  name,
  large = false,
  flag = false,
  priority = false,
}: {
  media?: Media | null;
  name: string;
  large?: boolean;
  flag?: boolean;
  priority?: boolean;
}) {
  const [failed, setFailed] = useState(false);
  return (
    <span
      className={`portrait ${large ? "portrait-large" : ""} ${flag ? "flag" : ""}`}
    >
      {media && !failed ? (
        <Image
          src={media.image_url}
          alt={flag ? `${name} flag` : `${name} portrait`}
          fill
          sizes={
            large ? "(max-width: 768px) 180px, 240px" : flag ? "28px" : "36px"
          }
          priority={priority}
          onError={() => setFailed(true)}
        />
      ) : (
        <span role="img" aria-label={`${name}: image unavailable`}>
          {initials(name)}
        </span>
      )}
    </span>
  );
}
export function Credit({ media }: { media?: Media | null }) {
  return media ? (
    <details className="credit">
      <summary>Image credit & licence</summary>
      <p>
        {media.attribution} ·{" "}
        <a href={media.source_url} target="_blank" rel="noreferrer">
          Source
        </a>{" "}
        ·{" "}
        {media.license_url ? (
          <a href={media.license_url} target="_blank" rel="noreferrer">
            {media.license}
          </a>
        ) : (
          media.license
        )}
      </p>
    </details>
  ) : (
    <small className="muted">Portrait unavailable · initials shown</small>
  );
}
