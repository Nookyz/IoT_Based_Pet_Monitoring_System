export interface EventCounts {
  motion: number;
  cat: number;
}

export interface DayCounts extends EventCounts {
  date: string; // YYYY-MM-DD in the requested timezone
}

export interface EventStats {
  days: DayCounts[]; // oldest first, today is the last
  hours: EventCounts[]; // 24 items
  retention_days: number | null; // null: events are kept forever
}

export interface StatsQuery {
  days: number;
  timezone: string;
  cameraId?: string | null;
}
