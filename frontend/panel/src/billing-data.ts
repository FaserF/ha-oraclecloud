type CostRow = [string, string, string, number];
export type Budget = {
  name: string;
  amount: number | null;
  actual: number | null;
  forecast: number | null;
  cycle: string;
  rules: [string, string, number][];
  error?: string;
};
export interface Report {
  day: string;
  daily?: CostRow[];
  monthly?: CostRow[];
  resources?: [string, string, number][];
  usage?: [string, string, string, number][];
  budgets?: Budget[];
  errors: Record<string, string>;
}
export interface Account {
  name: string;
  report: Report;
  checked: number;
  stale?: Record<string,number>;
  next: number;
  inventory?: Record<string, number | null>;
}
export interface BillingHost {
  user?: { is_admin: boolean };
  callApi<T>(method: string, path: string, body: object): Promise<T>;
}
const addCosts = (values: number[]) =>
  values.length ? values.reduce((a, b) => a + b, 0) : null;
const isoDay = (d: Date) => d.toISOString().slice(0, 10);
export function summary(report: Report, currency: string) {
  const today = report.day,
    now = new Date(today + "T00:00:00Z");
  const day = (n: number) => isoDay(new Date(+now - n * 86400000));
  const month = (n: number) =>
    isoDay(
      new Date(Date.UTC(now.getUTCFullYear(), now.getUTCMonth() - n, 1)),
    ).slice(0, 7);
  const daily = (report.daily ?? []).filter(
    (r) => r[0] === currency && r[1] <= today,
  );
  const previous = (report.monthly ?? []).filter(
    (r) => r[0] === currency && r[1] < month(0),
  );
  const current = daily.filter((r) => r[1].startsWith(month(0)));
  const year = [
    ...previous.filter((r) => r[1].startsWith(today.slice(0, 4))),
    ...current,
  ];
  const sum = (rows: CostRow[]) => addCosts(rows.map((r) => r[3]));
  const span = (days: number) =>
    sum(daily.filter((r) => r[1] >= day(days - 1)));
  const service = (rows: CostRow[], key: string) =>
    sum(rows.filter((r) => r[2] === key));
  const last = previous.filter((r) => r[1] === month(1));
  const yearComplete =
    !!report.daily && (!!report.monthly || now.getUTCMonth() === 0);
  const days = new Set(daily.filter((r) => r[1] >= day(29)).map((r) => r[1]))
    .size;
  const complete = current.filter((r) => r[1] <= day(2));
  const dayCount = new Set(complete.map((r) => r[1])).size;
  const monthDays = new Date(
    Date.UTC(now.getUTCFullYear(), now.getUTCMonth() + 1, 0),
  ).getUTCDate();
  const closed = [1, 2, 3].map((n) =>
    sum(previous.filter((r) => r[1] === month(n))),
  );
  const services = Array.from(
    new Set([...current, ...last, ...year].map((r) => r[2])),
  )
    .map((key) => ({
      key,
      current: service(current, key),
      last: service(last, key),
      year: yearComplete ? service(year, key) : null,
    }))
    .sort((a, b) => (b.current ?? 0) - (a.current ?? 0));
  return {
    current: sum(current),
    last: sum(last),
    year: yearComplete ? sum(year) : null,
    average: days ? (span(30) ?? 0) / days : null,
    estimate:
      dayCount >= 7 ? ((sum(complete) ?? 0) / dayCount) * monthDays : null,
    annual: closed.every((n) => n != null)
      ? closed.reduce<number>((a, b) => a + (b ?? 0), 0) * 4
      : null,
    today: span(1),
    yesterday: sum(daily.filter((r) => r[1] === day(1))),
    week: span(7),
    recent: span(30),
    services,
    latest: daily
      .map((r) => r[1])
      .sort()
      .at(-1),
    series: (n: number, monthly: boolean) =>
      Array.from({ length: n }, (_, i) => {
        const offset = n - 1 - i;
        const key = monthly ? month(offset) : day(offset);
        const rows = monthly
          ? offset
            ? previous.filter((r) => r[1] === key)
            : current
          : daily.filter((r) => r[1] === key);
        return { key, value: sum(rows) };
      }),
  };
}
