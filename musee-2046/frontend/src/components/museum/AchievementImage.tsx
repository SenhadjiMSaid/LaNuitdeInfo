import { useState } from "react";
import type { Achievement } from "@/data/museum";
import { RoomIcon } from "./RoomIcon";

type ImageSource = Pick<Achievement, "image" | "image_alt" | "room_id" | "title">;

export function AchievementImage({
  achievement,
  decorative = false,
  loading = "lazy",
  priority = false,
  className = "",
}: {
  achievement: ImageSource;
  decorative?: boolean;
  loading?: "lazy" | "eager";
  /** À réserver à la grande image visible en premier sur la page. */
  priority?: boolean;
  className?: string;
}) {
  const [failedSource, setFailedSource] = useState<string | null>(null);
  const source = achievement.image;

  // Sans illustration (ou si elle ne charge pas) : vignette aux couleurs de la salle.
  if (!source || failedSource === source) {
    return (
      <span className={`achievement-fallback ${className}`} aria-hidden="true">
        <RoomIcon roomId={achievement.room_id} size={42} />
        <strong>{achievement.title}</strong>
      </span>
    );
  }

  return (
    <img
      className={className}
      src={source}
      alt={decorative ? "" : achievement.image_alt}
      width={1600}
      height={1000}
      {...(priority ? { fetchPriority: "high" as const } : { loading })}
      draggable={false}
      onError={() => setFailedSource(source)}
    />
  );
}
