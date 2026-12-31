export type Sample = { last_changed: string; state: string };
export function size(mib: number, rate = false) {
  if (!Number.isFinite(mib)) return "—";
  let v = mib * 1048576,
    i = 0;
  while (v >= 1024 && i < 4) {
    v /= 1024;
    i++;
  }
  return (
    v.toFixed(2) +
    " " +
    ["B", "KiB", "MiB", "GiB", "TiB"][i] +
    (rate ? "/s" : "")
  );
}
export function rates(rows: Sample[]) {
  return rows.map((r, i) => {
    const prev = rows[i - 1];
    const dt = prev
      ? (Date.parse(r.last_changed) - Date.parse(prev.last_changed)) / 1000
      : 0;
    const diff = Number(r.state) - Number(prev?.state);
    return {
      last_changed: r.last_changed,
      state: dt > 0 && dt <= 900 && diff >= 0 ? String(diff / dt) : "unknown",
    };
  });
}
// Convert local midnight in the HA time zone to a UTC instant, including DST.
export function periods(now: number, zone: string) {
  const fmt = new Intl.DateTimeFormat("sv-SE", {
    timeZone: zone,
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
    hourCycle: "h23",
  });
  function wall(timestamp: number) {
    const p = Object.fromEntries(
      fmt.formatToParts(timestamp).map((x) => [x.type, Number(x.value)]),
    );
    return Date.UTC(p.year, p.month - 1, p.day, p.hour, p.minute, p.second);
  }
  const d = new Date(wall(now));
  function start(day: number, month = 0) {
    const target = Date.UTC(d.getUTCFullYear(), d.getUTCMonth() + month, day);
    let t = target;
    for (let i = 0; i < 3; i++) t += target - wall(t);
    return t;
  }
  const today = start(d.getUTCDate()),
    first = start(1);
  return [
    [today, now],
    [start(d.getUTCDate() - 1), today],
    [first, now],
    [start(1, -1), first],
  ];
}
export function total(rows: Sample[], from: number, to: number) {
  let sum = 0,
    coverage = 0;
  for (let i = 1; i < rows.length; i++) {
    const a = Date.parse(rows[i - 1].last_changed),
      b = Date.parse(rows[i].last_changed);
    const diff = Number(rows[i].state) - Number(rows[i - 1].state);
    const overlap = Math.min(to, b) - Math.max(from, a);
    if (overlap > 0 && b - a <= 900000 && diff >= 0) {
      sum += (diff * overlap) / (b - a);
      coverage += overlap;
    }
  }
  return { sum: coverage ? sum : NaN, partial: coverage < to - from - 180000 };
}

// Keep expensive month totals local to the current card and history snapshots.
export function trafficSummary() {
  let key = "";
  let previous: Record<string, Sample[]> | undefined,
    older: Record<string, Sample[]> | undefined;
  let result: ReturnType<typeof total>[][] = [];
  return (
    ids: string[],
    recent: Record<string, Sample[]>,
    archive: Record<string, Sample[]>,
    zone: string,
  ) => {
    const now = Date.now();
    const next = ids.join(",") + ":" + zone + ":" + Math.floor(now / 60000);
    if (previous === recent && older === archive && key === next) return result;
    const ranges = periods(now, zone);
    key = next;
    previous = recent;
    older = archive;
    result = ids.map((id) => {
      const latest = recent[id] ?? [];
      const all = [
        ...(archive[id] ?? []).filter(
          (r) =>
            !latest.length ||
            Date.parse(r.last_changed) < Date.parse(latest[0].last_changed),
        ),
        ...latest,
      ];
      return ranges.map(([a, b]) => total(all, a, b));
    });
    return result;
  };
}
