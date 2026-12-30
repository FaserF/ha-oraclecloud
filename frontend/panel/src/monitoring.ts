import "./billing-panel";
import { trendChart } from "./trend-chart";
import { monitorStyle } from "./monitor-style";
import { html, LitElement } from "lit";

import { size, rates, trafficSummary, periods, type Sample } from "./traffic";
interface Entity {
  entity_id: string;
  state: string;
  last_updated: string;
  attributes: {
    oci_boot_size_gb?: number;
    oci_memory?: number;
    oci_ocpus?: number;
    oci_os?: string;
    oci_load?: number;
    oci_key?: string;
    oci_lifecycle?: string;
    unit_of_measurement?: string;
    budget_amount?: number;
    shape?: string;
    region?: string;
    availability_domain?: string;
  };
}
interface Host {
  config?: { time_zone: string };
  language: string;
  states: Record<string, Entity>;
  entities: Record<string, { platform: string; device_id: string }>;
  devices: Record<string, { name_by_user?: string; name?: string }>;
  callApi<T>(method: string, path: string): Promise<T>;
  callService(
    domain: string,
    service: string,
    data: { entity_id: string },
  ): Promise<unknown>;
}
type Group = Record<string, Entity>;
export function groups(h: Host) {
  const result = new Map<string, Group>();
  for (const [id, r] of Object.entries(h.entities ?? {})) {
    if (r.platform !== "oraclecloud" || !r.device_id) continue;
    const e = h.states[id],
      k = e?.attributes.oci_key;
    if (!k) continue;
    const g = result.get(r.device_id) ?? Object.create(null);
    g[k] = e;
    result.set(r.device_id, g);
  }
  return result;
}
const valid = (s?: string) => s && !["unknown", "unavailable"].includes(s);
const value = (e?: Entity) =>
  valid(e?.state)
    ? [e?.state, e?.attributes.unit_of_measurement].filter(Boolean).join(" ")
    : "—";
const trends = ["cpu_utilization", "network_bytes_out", "network_bytes_in"];

export class OciMonitor extends LitElement {
  locale = "en";
  static properties = {
    locale: {},
    host: { attribute: false },
    selected: { state: true },
    older: { state: true },
    cost: { type: Boolean },
    hours: { state: true },
    history: { state: true },
    message: { state: true },
    busy: { state: true },
  };
  declare host: Host;
  selected = sessionStorage.getItem("oci.device") || "";
  older: Record<string, Sample[]> = {};
  private oldKey = "";
  private archives = new Map<string, Record<string, Sample[]>>();
  private serial = 0;
  private lastFetch = 0;
  private loaded = "";
  cost = false;
  hours = [1, 6, 12, 24].includes(Number(sessionStorage.getItem("oci.hours")))
    ? Number(sessionStorage.getItem("oci.hours"))
    : 6;
  history: Record<string, Sample[]> = {};
  message = "";
  busy = false;
  private query = "";
  private start = 0;
  private timer?: number;
  private historyError = false;
  private resume = () => {
    if (!document.hidden && !this.cost) {
      this.query = "";
      this.requestUpdate();
    }
  };
  static styles = monitorStyle;
  private t(en: string, zh: string, de: string) {
    const lang = this.locale || "en";
    return lang.startsWith("zh") ? zh : lang.startsWith("de") ? de : en;
  }
  connectedCallback() {
    super.connectedCallback();
    document.addEventListener("visibilitychange", this.resume);
    this.timer = window.setInterval(this.resume, 60000);
  }
  disconnectedCallback() {
    super.disconnectedCallback();
    window.clearInterval(this.timer);
    document.removeEventListener("visibilitychange", this.resume);
    this.query = "";
    this.oldKey = "";
    this.serial++;
  }
  private devices() {
    const entries = [...groups(this.host)].filter(([, g]) =>
      this.cost
        ? g.budget_actual || g.budget_forecast || g.used_arm_ocpu
        : g.instance_state || g.cpu_utilization || g.public_ip,
    );
    return entries.sort(([a], [b]) => this.name(a).localeCompare(this.name(b)));
  }
  private name(id: string) {
    const d = this.host.devices?.[id];
    return d?.name_by_user || d?.name || id;
  }
  private current() {
    const a = this.devices();
    return a.find(([id]) => id === this.selected) ?? a[0];
  }
  private range() {
    return periods(
      Date.now(),
      this.host.config?.time_zone ||
        Intl.DateTimeFormat().resolvedOptions().timeZone,
    );
  }
  private async load(
    ids: string[],
    start: number,
    end: number,
  ): Promise<Record<string, Sample[]>> {
    const path =
      "history/period/" +
      new Date(start).toISOString() +
      "?minimal_response&no_attributes&end_time=" +
      encodeURIComponent(new Date(end).toISOString()) +
      "&filter_entity_id=" +
      encodeURIComponent(ids.join(","));
    const rows = await this.host.callApi<(Sample & { entity_id: string })[][]>(
      "GET",
      path,
    );
    return Object.fromEntries(
      rows.filter((r) => r.length).map((r) => [r[0].entity_id, r]),
    );
  }
  protected updated() {
    if (!this.host || document.hidden) return;
    const g = this.cost ? undefined : this.current()?.[1];
    const keys = [
      ...trends,
      "disk_bytes_read",
      "disk_bytes_written",
      "memory_utilization",
    ];
    const ids = keys
      .map((k) => g?.[k]?.entity_id)
      .filter((id): id is string => !!id);
    const q = ids.join(",");
    if (this.query === q) return;
    this.query = q;
    const serial = ++this.serial;
    if (!ids.length) return;
    const now = Date.now();
    if (this.loaded !== q) {
      this.start = now;
      this.historyError = false;
    }
    const net = trends
      .slice(1)
      .map((k) => g?.[k]?.entity_id)
      .filter((id): id is string => !!id);
    const first = this.range()[3][0],
      oldKey = first + ":" + Math.floor(now / 3600000) + ":" + net.join(",");
    if (this.oldKey !== oldKey && net.length) {
      this.older = this.archives.get(oldKey) ?? {};
      this.oldKey = oldKey;
      if (!this.archives.has(oldKey))
        this.load(net, first - 900000, now - 23 * 3600000)
          .then((data) => {
            if (this.oldKey === oldKey) {
              this.older = data;
              if (this.archives.size >= 3)
                this.archives.delete(this.archives.keys().next().value!);
              this.archives.set(oldKey, data);
            }
          })
          .catch(() => {
            if (this.oldKey === oldKey) this.oldKey = "";
          });
    }
    const cutoff = now - 24 * 3600000 - 900000;
    const incremental = this.loaded === q && this.lastFetch > now - 900000;
    const since = incremental ? this.lastFetch - 300000 : cutoff;
    this.load(ids, since, now)
      .then((data) => {
        if (serial !== this.serial) return;
        if (incremental)
          for (const id of ids) {
            const past = (this.history[id] ?? []).filter(
              (r) => Date.parse(r.last_changed) >= cutoff,
            );
            const recent = (data[id] ?? []).filter(
              (r) =>
                Date.parse(r.last_changed) >
                Math.max(
                  since,
                  Date.parse(past.at(-1)?.last_changed ?? "") || 0,
                ),
            );
            data[id] = past.concat(recent);
          }
        this.start = now;
        this.historyError = false;
        this.history = data;
        this.loaded = q;
        this.lastFetch = now;
      })
      .catch(() => {
        if (serial === this.serial) {
          this.historyError = true;
          this.requestUpdate();
        }
      });
  }
  private speed(e?: Entity) {
    if (!e) return "—";
    const rows = this.history[e.entity_id] ?? [];
    const last = rates(rows.slice(-2)).at(-1);
    return last && Date.now() - Date.parse(last.last_changed) < 900000
      ? size(Number(last.state), true)
      : "—";
  }
  private readonly totals = trafficSummary();
  private traffic(g: Group) {
    const t = this.t.bind(this);
    const sums = this.totals(
      trends.slice(1).map((k) => g[k]?.entity_id ?? ""),
      this.history,
      this.older,
      this.host.config?.time_zone ||
        Intl.DateTimeFormat().resolvedOptions().timeZone,
    );
    return html`<table>
        <thead>
          <tr>
            <th>${t("Traffic", "流量统计", "Verkehr")}</th>
            <th>${t("Upload", "上传", "Upload")}</th>
            <th>${t("Download", "下载", "Download")}</th>
            <th>${t("Total", "合计", "Gesamt")}</th>
          </tr>
        </thead>
        <tbody>
          ${[
            t("Today", "今日", "Heute"),
            t("Yesterday", "昨日", "Gestern"),
            t("This month", "本月", "Dieser Monat"),
            t("Last month", "上月", "Vormonat"),
          ].map((l, i) => {
            const [a, b] = sums.map((x) => x[i]);
            return html`<tr>
              <td>${l}${a.partial || b.partial ? " *" : ""}</td>
              <td>${size(a.sum)}</td>
              <td>${size(b.sum)}</td>
              <td>${size(a.sum + b.sum)}</td>
            </tr>`;
          })}
        </tbody>
      </table>
      <small
        >${t("HA history estimates · * incomplete · — unavailable", "按 HA 历史记录估算 · * 记录不完整 · — 暂无数据", "HA-Schätzung · * unvollständig · — keine Daten")}</small
      >`;
  }
  private async copy(ip: string) {
    try {
      await navigator.clipboard.writeText(ip);
      this.message = this.t("Copied", "已复制", "Kopiert");
    } catch {
      window.prompt(
        this.t("Copy public IP", "复制公网 IP", "Öffentliche IP kopieren"),
        ip,
      );
    }
  }
  private async run(e: Entity, label: string, name: string) {
    if (this.busy || !window.confirm(label + " · " + name + "?")) return;
    this.busy = true;
    this.message = "";
    try {
      await this.host.callService("button", "press", {
        entity_id: e.entity_id,
      });
      this.message =
        name +
        " · " +
        label +
        " · " +
        this.t("Request sent", "请求已发送", "Anfrage gesendet");
    } catch {
      this.message = this.t(
        "Action failed",
        "操作失败",
        "Aktion fehlgeschlagen",
      );
    } finally {
      this.busy = false;
    }
  }
  private chart(e: Entity | undefined, label: string, color: string) {
    return trendChart(
      e ? (this.history[e.entity_id] ?? []) : [],
      !!e?.attributes.oci_key?.startsWith("network_bytes"),
      label,
      color,
      this.start,
      this.hours,
      this.host.config?.time_zone,
      this.locale,
      this.t("Peak", "峰值", "Spitze"),
      this.t("No history", "暂无历史记录", "Kein Verlauf"),
    );
  }
  protected render() {
    if (!this.host) return html``;
    if (this.cost)
      return html`<oci-billing
        .host=${this.host}
        .locale=${this.locale}
      ></oci-billing>`;
    const t = this.t.bind(this);
    const all = this.devices();
    const items = this.cost || !all.length ? all : [this.current()];
    const cell = (label: string, v: string) =>
      html`<div><small>${label}</small><b>${v}</b></div>`;
    const fmt = (s?: string) =>
      s && Number.isFinite(Date.parse(s))
        ? new Date(s).toLocaleString(this.locale, {
            timeZone: this.host.config?.time_zone,
            hourCycle: "h23",
          })
        : "—";
    return html`${
        !this.cost && all.length > 1
          ? html`<nav class="hosts">
              ${all.map(
                ([id, g]) =>
                  html`<button
                    aria-pressed=${id === items[0][0]}
                    @click=${() => {
                      this.selected = id;
                      sessionStorage.setItem("oci.device", id);
                      this.message = "";
                    }}
                  >
                    <i
                      class=${(g.instance_state?.state ?? g.cpu_utilization?.attributes.oci_lifecycle) === "RUNNING" ? "live" : ""}
                    ></i
                    >${this.name(id)}
                  </button>`,
              )}
            </nav>`
          : ""
      }
      <div role="status">${this.message}</div>
      ${this.historyError ? html`<small>${t("History refresh failed. Any charts shown use previous records.", "历史刷新失败，如有曲线则来自上次记录，稍后自动重试。", "Verlauf nicht aktuell")}</small>` : ""}
      ${
        !items.length
          ? t(
              "No matching entities. Check integration settings and enabled sensors.",
              "暂无对应实体，请检查集成配置及传感器是否已启用。",
              "Keine passenden Entitäten. Sensoren und Einstellungen prüfen.",
            )
          : items.map(([id, g]) => {
              const d = this.host.devices?.[id],
                name = d?.name_by_user || d?.name || "OCI";
              const s = g.instance_state,
                status =
                  s?.state ??
                  (g.cpu_utilization ?? g.public_ip).attributes.oci_lifecycle,
                running = status === "RUNNING",
                attr = (s ?? g.cpu_utilization ?? g.public_ip).attributes;
              const mem = g.memory_utilization;
              const capacity = attr.oci_memory;
              const percent = Number(mem?.state);
              const gb = (n: number) =>
                Number.isFinite(n) ? Number(n.toFixed(2)) + " GB" : "—";
              const memory = t("Memory", "内存", "Speicher");
              const labels = [
                "CPU",
                t("Upload", "上传", "Upload"),
                t("Download", "下载", "Download"),
                t("Disk read", "磁盘读取", "Lesen"),
                t("Disk write", "磁盘写入", "Schreiben"),
              ];
              const action = (k: string, l: string, ok: boolean) =>
                html`<button
                  ?disabled=${this.busy || !ok || !g[k] || g[k].state === "unavailable"}
                  @click=${() => this.run(g[k], l, name)}
                >
                  ${l}
                </button>`;
              const known = capacity && Number.isFinite(percent);
              const disk =
                valid(g.disk_utilization?.state) &&
                Number.isFinite(Number(g.disk_utilization.state));
              const boot = attr.oci_boot_size_gb;
              return html`<article class="instance">
                <header>
                  <strong>${name}</strong>${attr.region}<span
                    class=${running ? "on" : ""}
                    >${running ? t("Running", "运行中", "Läuft") : status === "STOPPED" ? t("Stopped", "已停止", "Gestoppt") : (status ?? "—")}</span
                  >

                  <nav class="controls">
                    ${action("start", t("Start", "启动", "Start"), status === "STOPPED")}${action("stop", t("Stop", "关机", "Stoppen"), running)}${action("reboot", t("Soft reboot", "正常重启", "Neustart"), running)}
                  </nav>
                </header>
                <section class="facts">
                  ${cell(t("Shape", "机型", "Form"), attr.shape || value(g.shape))}
                  ${cell(t("Availability domain", "可用性域", "Verfügbarkeitsdomäne"), attr.availability_domain || value(g.availability_domain))}
                  ${cell(t("Public IP", "公网 IP", "Öffentliche IP"), value(g.public_ip))}
                  ${cell(t("OS image", "系统镜像", "Systemabbild"), attr.oci_os || t("Unknown", "未获取", "Unbekannt"))}
                  ${cell("OCPU", String(attr.oci_ocpus ?? "—"))}
                  ${cell(t("Private IP", "内网 IP", "Private IP"), value(g.private_ip))}
                  ${cell(t("Created", "创建时间", "Erstellt"), fmt(g.time_created?.state))}
                  ${cell(t("State updated", "状态更新", "Aktualisiert"), fmt((s ?? g.cpu_utilization ?? g.public_ip).last_updated))}
                  ${cell(t("Load · 1 min", "1 分钟负载", "Last · 1 min"), String(attr.oci_load ?? value(g.load_average)))}
                </section>
                <aside class="memory">
                  <div>
                    ${cell(t("Memory usage", "内存使用率", "Speicherbelegung"), value(mem))}${Number.isFinite(percent) ? html`<progress max="100" value=${percent}></progress>` : ""}
                  </div>
                  ${cell(t("Total memory", "总内存", "Gesamtspeicher"), capacity ? gb(capacity) : value(g.memory_total))}
                  ${cell(t("Used memory", "已用内存", "Belegt"), known ? gb((capacity * percent) / 100) : value(g.memory_used))}
                  ${cell(t("Free (est.)", "可用内存（估算）", "Frei (geschätzt)"), known ? gb(capacity * (1 - percent / 100)) : value(g.memory_free))}
                  <div class=${disk || boot ? "" : "missing"}>
                    ${cell(disk ? t("Disk usage", "磁盘使用率", "Plattenbelegung") : t("Boot volume size", "系统盘容量", "Boot-Volume-Größe"), disk ? value(g.disk_utilization) : boot ? gb(boot) : t("No data", "暂无数据", "Keine Daten"))}
                  </div>
                </aside>
                <aside class="metrics">
                  ${[...trends, "disk_bytes_read", "disk_bytes_written"].map((k, i) => html`<div style=${i === 1 ? "color:#0b977d" : i === 2 ? "color:#4285ef" : ""}>${cell(labels[i], i ? (running ? this.speed(g[k]) : "—") : value(g[k]))}${!i && valid(g[k]?.state) ? html`<progress max="100" value=${g[k].state}></progress>` : ""}</div>`)}
                </aside>
                <header class="history">
                  <strong>${t("History", "历史趋势", "Verlauf")}</strong>${[
                    1, 6, 12, 24,
                  ].map(
                    (n) =>
                      html`<button
                        aria-pressed=${n === this.hours}
                        @click=${() => {
                          this.hours = n;
                          sessionStorage.setItem("oci.hours", String(n));
                        }}
                      >
                        ${n} ${t("h", "小时", "Std.")}
                      </button>`,
                  )}
                </header>
                <footer>
                  ${this.chart(mem, memory, "#9564db")}${trends.map((k, i) => this.chart(g[k], labels[i], i === 1 ? "#0b977d" : "#4285ef"))}
                </footer>
                ${this.traffic(g)}
                <nav>
                  <button
                    ?disabled=${!valid(g.public_ip?.state)}
                    @click=${() => this.copy(g.public_ip.state)}
                  >
                    ${t("Copy public IP", "复制公网 IP", "Öffentliche IP kopieren")}
                  </button>
                  <a
                    href="https://cloud.oracle.com/compute/instances"
                    target="_blank"
                    rel="noopener"
                    >${t("Oracle Cloud Console", "Oracle Cloud 控制台", "Oracle Cloud Konsole")}
                    ↗</a
                  >
                </nav>
              </article>`;
            })
      }`;
  }
}
customElements.define("oci-monitor", OciMonitor);
