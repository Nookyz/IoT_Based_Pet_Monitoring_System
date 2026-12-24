// Round axis values from 0 up to at least `max`, at most five of them. Counts have no fractions.
export function axisTicks(max: number): number[] {
  let step = 1;
  for (let power = 1; step * 4 < max; power *= 10) {
    for (const factor of [1, 2, 5]) {
      step = factor * power;
      if (step * 4 >= max) break;
    }
  }
  const count = Math.max(1, Math.ceil(max / step));
  return Array.from({ length: count + 1 }, (_, index) => index * step);
}
