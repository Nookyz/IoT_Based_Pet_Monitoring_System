import { useState } from "react";
import { ConnectionNotice } from "../components/ConnectionNotice";
import { PageHeader } from "../components/PageHeader";
import { BarChart, type Bar } from "../features/analytics/BarChart";
import { useEventStats } from "../features/analytics/useEventStats";
import { useCameras } from "../features/cameras/CamerasContext";
import { usePets } from "../features/pets/PetsContext";
import type { DayCounts, EventCounts, EventStats } from "../types/stats";

const PERIODS = [7, 30, 90];
const TYPES = ["cat", "motion"] as const;
type EventType = (typeof TYPES)[number];

// The dates have no time, so they are read and written in UTC.
const DAY = new Intl.DateTimeFormat("en-GB", {
  day: "numeric",
  month: "short",
  timeZone: "UTC",
});
const WEEKDAY = new Intl.DateTimeFormat("en-GB", {
  weekday: "short",
  timeZone: "UTC",
});

const hourText = (hour: number) => `${String(hour).padStart(2, "0")}:00`;
const hourRange = (hour: number) =>
  `${hourText(hour)}–${hourText((hour + 1) % 24)}`;

function dayBars(days: DayCounts[], type: EventType): Bar[] {
  const every = days.length <= 7 ? 1 : Math.round(days.length / 6);
  return days.map((day, index) => {
    const date = new Date(day.date);
    const weekday = WEEKDAY.format(date);
    const named = (days.length - 1 - index) % every === 0;
    return {
      label: `${weekday}, ${DAY.format(date)}`,
      tick: !named ? null : days.length <= 7 ? weekday : DAY.format(date),
      value: day[type],
    };
  });
}

const hourBars = (hours: EventCounts[], type: EventType): Bar[] =>
  hours.map((hour, index) => ({
    label: hourRange(index),
    tick: index % 6 === 0 ? hourText(index) : null,
    value: hour[type],
  }));

function Figures({ stats, type }: { stats: EventStats; type: EventType }) {
  const { days, hours } = stats;
  const total = days.reduce((sum, day) => sum + day[type], 0);
  const busiest = hours.reduce(
    (best, hour, index) => (hour[type] > hours[best][type] ? index : best),
    0,
  );
  const figures = [
    ["Today", days[days.length - 1][type]],
    [`Last ${days.length} days`, total],
    ["Most active hour", total > 0 ? hourRange(busiest) : "—"],
  ];
  return (
    <dl className="figures">
      {figures.map(([label, value]) => (
        <div key={label}>
          <dt>{label}</dt>
          <dd>{value}</dd>
        </div>
      ))}
    </dl>
  );
}

export function AnalyticsPage() {
  const { cameras } = useCameras();
  const { eventTitle } = usePets();
  const [days, setDays] = useState(PERIODS[0]);
  const [type, setType] = useState<EventType>("cat");
  const [cameraId, setCameraId] = useState<string | null>(null);
  const { stats, error, loading } = useEventStats(days, cameraId);

  const cameraOptions = [
    { id: null, name: "All cameras" },
    ...cameras.map(({ id, name }) => ({ id, name })),
  ];
  const kept = stats?.retention_days ?? null;

  return (
    <>
      <PageHeader
        title="Analytics"
        description="How often your cameras saw something, and when."
      />
      <div className="toolbar filters">
        <div className="chips" role="group" aria-label="Period">
          {PERIODS.map((period) => (
            <button
              key={period}
              type="button"
              className="chip"
              aria-pressed={period === days}
              onClick={() => setDays(period)}
            >
              {period} days
            </button>
          ))}
        </div>
        <div className="chips" role="group" aria-label="What to count">
          {TYPES.map((option) => (
            <button
              key={option}
              type="button"
              className="chip"
              aria-pressed={option === type}
              onClick={() => setType(option)}
            >
              {eventTitle(option)}
            </button>
          ))}
        </div>
        {cameras.length > 1 ? (
          <div className="chips" role="group" aria-label="Camera">
            {cameraOptions.map((camera) => (
              <button
                key={camera.id ?? ""}
                type="button"
                className="chip"
                aria-pressed={camera.id === cameraId}
                onClick={() => setCameraId(camera.id)}
              >
                {camera.name}
              </button>
            ))}
          </div>
        ) : null}
      </div>

      {error ? <ConnectionNotice error={error} /> : null}
      {!stats && loading ? <p className="muted">Loading statistics…</p> : null}
      {stats ? (
        <div className={loading ? "analytics stale" : "analytics"}>
          <Figures stats={stats} type={type} />
          {stats.days.every((day) => day[type] === 0) ? (
            <div className="empty">
              <h2>Nothing in this period</h2>
              <p>
                {eventTitle(type)}: no events yet. The charts appear with the
                first one.
              </p>
            </div>
          ) : (
            <>
              <BarChart
                title="By day"
                category="Day"
                unit="Events"
                bars={dayBars(stats.days, type)}
              />
              <BarChart
                title="By hour of the day"
                category="Hour"
                unit="Events"
                bars={hourBars(stats.hours, type)}
              />
            </>
          )}
          <p className="muted small">
            After an event a camera pauses for a while, so this is how often
            something was seen, not for how long.
            {kept !== null && kept < stats.days.length
              ? ` Events are kept for ${kept} days, older days are empty.`
              : null}
          </p>
        </div>
      ) : null}
    </>
  );
}
