import { html } from "lit";
import { rates, size, type Sample } from "./traffic";
export function trendChart(
  raw: Sample[],
  rate: boolean,
  label: string,
  color: string,
  end: number,
  hours: number,
  zone: string | undefined,
  locale: string,
  peakLabel: string,
  empty: string,
) {
  const begin = end - hours * 3600000;
  const rows = (rate ? rates(raw) : raw).filter(
    (r) => Date.parse(r.last_changed) >= begin,
  );
  const peak = rows.reduce((p, r) => Math.max(p, Number(r.state) || 0), 0);
  const clock = new Intl.DateTimeFormat(locale, {
    hour: "2-digit",
    minute: "2-digit",
    hourCycle: "h23",
    timeZone: zone,
  });
  const points = rows.filter((r) => Number.isFinite(Number(r.state)));
  const inspect = (event: PointerEvent) => {
    const svg = event.currentTarget as SVGSVGElement;
    const label = svg.parentElement?.querySelector("output");
    if (!label || !points.length) return;
    const bounds = svg.getBoundingClientRect();
    const time =
      begin + ((event.clientX - bounds.left) / bounds.width) * (end - begin);
    let l = 0,
      h = points.length - 1;
    while (l < h) {
      const mid = (l + h) >> 1;
      if (Date.parse(points[mid].last_changed) < time) l = mid + 1;
      else h = mid;
    }
    const closest =
      l > 0 &&
      time - Date.parse(points[l - 1].last_changed) <
        Date.parse(points[l].last_changed) - time
        ? points[l - 1]
        : points[l];
    const timestamp = Date.parse(closest.last_changed);
    label.textContent =
      clock.format(timestamp) +
      " · " +
      (rate ? size(Number(closest.state), true) : closest.state + " %");
    label.hidden = false;
  };
  const hide = (event: PointerEvent) => {
    const label = (
      event.currentTarget as SVGSVGElement
    ).parentElement?.querySelector("output");
    if (label) label.hidden = true;
  };
  let move = true;
  const path = rows
    .map((r) => {
      if (!Number.isFinite(Number(r.state))) {
        move = true;
        return "";
      }
      const cmd = move ? "M" : "L";
      move = false;
      return (
        cmd +
        Math.max(0, (Date.parse(r.last_changed) - begin) / 36000 / hours) +
        "," +
        (98 - (88 * Number(r.state)) / (peak || 1)) +
        (cmd === "M" ? "l0,0" : "")
      );
    })
    .join(" ");
  return html`<figure>
    <header>
      <strong>${label}</strong
      ><small
        >${path ? peakLabel + " " + (rate ? size(peak, true) : peak + " %") : ""}</small
      >
    </header>
    ${path ? html`<output hidden></output><svg @pointermove=${inspect} @pointerdown=${inspect} @pointerleave=${hide} @pointercancel=${hide} viewBox="0 0 100 100" preserveAspectRatio="none"><path d=${path} fill="none" stroke=${color} stroke-linecap="round" stroke-width="1.6" vector-effect="non-scaling-stroke" /></svg><small class="axis"><time>${clock.format(begin)}</time><time>${clock.format((begin + end) / 2)}</time><time>${clock.format(end)}</time></small>` : empty}
  </figure>`;
}
