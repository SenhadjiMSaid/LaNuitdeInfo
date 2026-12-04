import {
  Bot,
  BrainCircuit,
  Building2,
  HeartPulse,
  Orbit,
  Sprout,
  Waves,
  Zap,
  type LucideIcon,
} from "lucide-react";
import { getRoomColor } from "@/data/museum";
import { cssVars } from "./museum-context";

const ICONS: Record<string, LucideIcon> = {
  "room-health": HeartPulse,
  "room-minds": BrainCircuit,
  "room-daily": Bot,
  "room-planet": Sprout,
  "room-power": Zap,
  "room-cities": Building2,
  "room-cosmos": Orbit,
  "room-ocean": Waves,
};

// Le signe seul, sans le cercle qui l'entoure (utilisé pour les médaillons du hall).
export function RoomGlyph({ roomId, size = 22 }: { roomId: string; size?: number }) {
  const Icon = ICONS[roomId] ?? Orbit;
  return <Icon size={size} strokeWidth={1.4} aria-hidden="true" />;
}

export function RoomIcon({
  roomId,
  size = 22,
  compact = false,
  className = "",
}: {
  roomId: string;
  size?: number;
  compact?: boolean;
  className?: string;
}) {
  const Icon = ICONS[roomId] ?? Orbit;
  return (
    <span
      className={`room-icon ${compact ? "is-compact" : ""} ${className}`}
      style={cssVars({ "--room-color": getRoomColor(roomId) })}
      aria-hidden="true"
    >
      <Icon size={size} strokeWidth={1.5} />
    </span>
  );
}
