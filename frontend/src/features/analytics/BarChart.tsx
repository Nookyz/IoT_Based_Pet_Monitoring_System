import { useId, useState, type KeyboardEvent } from "react";
import { axisTicks } from "./scale";

export interface Bar {
  label: string; // full name, for the tooltip and the table
  tick: string | null; // short name under the axis, null: none
  value: number;
}

interface Props {
  title: string;
  category: string; // what the bars are, the heading of the first table column
  unit: string; // what is counted
  bars: Bar[];
}

export function BarChart({ title, category, unit, bars }: Props) {
  const [active, setActive] = useState<number | null>(null);
  const titleId = useId();
  const ticks = axisTicks(Math.max(...bars.map((bar) => bar.value)));
  const top = ticks[ticks.length - 1];
  const shown = active === null ? undefined : bars[active];

  function onKeyDown(event: KeyboardEvent) {
    const last = bars.length - 1;
    const next: Record<string, number> = {
      ArrowLeft: Math.max(0, (active ?? last) - 1),
      ArrowRight: Math.min(last, (active ?? -1) + 1),
      Home: 0,
      End: last,
    };
    if (!(event.key in next)) return;
    event.preventDefault();
    setActive(next[event.key]);
  }

  return (
    <section className="chart">
      <h2 id={titleId}>{title}</h2>
      <div
        className="plot"
        role="group"
        aria-labelledby={titleId}
        aria-description="Use the arrow keys to read the bars"
        tabIndex={0}
        onKeyDown={onKeyDown}
        onFocus={(event) => {
          if (event.currentTarget.matches(":focus-visible"))
            setActive(bars.length - 1);
        }}
        onBlur={() => setActive(null)}
        onPointerLeave={() => setActive(null)}
      >
        {ticks.map((tick) => (
          <div
            key={tick}
            className="gridline"
            style={{ bottom: `${(tick / top) * 100}%` }}
          >
            <span>{tick}</span>
          </div>
        ))}
        <div className="bars">
          {bars.map((bar, index) => (
            <div
              key={bar.label}
              className={index === active ? "bar active" : "bar"}
              onPointerEnter={() => setActive(index)}
              onPointerDown={() => setActive(index)}
            >
              <div style={{ height: `${(bar.value / top) * 100}%` }} />
              {bar.tick !== null ? <span>{bar.tick}</span> : null}
            </div>
          ))}
        </div>
        {shown && active !== null ? (
          <div
            className="tooltip"
            role="status"
            style={{
              // Moves from left-aligned to right-aligned, so it never leaves the chart.
              left: `${((active + 0.5) / bars.length) * 100}%`,
              transform: `translateX(-${((active + 0.5) / bars.length) * 100}%)`,
            }}
          >
            <strong>{shown.value}</strong> {shown.label}
          </div>
        ) : null}
      </div>
      <details>
        <summary>Show as a table</summary>
        <table>
          <thead>
            <tr>
              <th scope="col">{category}</th>
              <th scope="col">{unit}</th>
            </tr>
          </thead>
          <tbody>
            {bars.map((bar) => (
              <tr key={bar.label}>
                <th scope="row">{bar.label}</th>
                <td>{bar.value}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </details>
    </section>
  );
}
