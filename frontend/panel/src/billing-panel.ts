import {
  summary,
  type BillingHost,
  type Budget,
  type Report,
  type Account,
} from "./billing-data";
import { html, css, LitElement } from "lit";
import { monitorStyle } from "./monitor-style";

class OciBilling extends LitElement {
  static properties = {
    host: { attribute: false },
    locale: {},
    accounts: { state: true },
    busy: { state: true },
    failure: { state: true },
    range: { state: true },
    cooling: { state: true },
  };
  declare host: BillingHost;
  locale = "en";
  accounts: Account[] = [];
  busy = false;
  failure = false;
  range = 30;
  cooling = false;
  private release?: number;
  private started = false;
  private timer?: number;
  static styles = [
    monitorStyle,
    css`
      article {
        padding: 18px;
      }
      article > header {
        margin-bottom: 6px;
      }
      h3 {
        font-size: 15px;
        margin: 18px 0 8px;
      }
      header h3 {
        margin-inline-end: auto;
      }
      .cards {
        grid-template-columns: repeat(4, minmax(0, 1fr));
        gap: 1px;
        background: var(--divider-color, #ddd);
        padding: 1px;
        overflow: hidden;
      }
      .cards > div {
        background: var(--card-background-color, #fff);
        padding: 13px;
      }
      .cards b {
        font-size: clamp(15px, 2cqw, 22px);
        letter-spacing: -0.02em;
      }
      .cards > div:first-child {
        background: color-mix(
          in srgb,
          #1967d2 9%,
          var(--card-background-color, #fff)
        );
        color: var(--primary-color, #1967d2);
      }
      .bars {
        display: flex;
        gap: 3px;
        align-items: end;
        height: 112px;
        padding: 0 4px;
        background: repeating-linear-gradient(
          transparent 0 27px,
          var(--divider-color, #ddd) 27px 28px
        );
      }
      .bars div {
        flex: 1;
        min-width: 0;
        background: #4285ef;
        border-radius: 3px 3px 0 0;
      }
      .bars .negative {
        background: #079777;
      }
      .bars .gap {
        background: var(--divider-color, #bbb);
      }
      .scale {
        display: flex;
        justify-content: space-between;
        margin: 5px 0;
      }
      summary {
        cursor: pointer;
        font-weight: 600;
        padding: 12px 0;
      }
      details {
        border-top: 1px solid var(--divider-color, #ddd);
        margin-top: 10px;
      }
      table td,
      table td:nth-child(2),
      table td:nth-child(3) {
        color: inherit;
      }
      th {
        font-weight: 500;
        color: var(--secondary-text-color, #666);
      }
      td:first-child {
        overflow-wrap: anywhere;
        max-width: 38cqw;
      }
      td,
      th {
        padding: 8px 4px;
      }
      .warn {
        color: var(--warning-color, #ba6500);
        margin: 8px 0;
      }
      .meta {
        display: block;
        line-height: 1.7;
      }
      .plots {
        display: grid;
        grid-template-columns: 1.4fr 1fr;
        gap: 22px;
      }
      header button {
        font-size: 13px;
      }
      progress {
        height: 6px;
      }
      @container (max-width:680px) {
        .cards {
          grid-template-columns: repeat(2, minmax(0, 1fr));
        }
        .plots {
          grid-template-columns: 1fr;
          gap: 0;
        }
        article {
          padding: 10px;
        }
      }
    `,
  ];
  private t(en: string, zh: string) {
    return this.locale === "zh-Hans" ? zh : en;
  }
  connectedCallback() {
    super.connectedCallback();
    this.timer = window.setInterval(() => {
      if (
        !document.hidden &&
        this.accounts.some((a) => a.next * 1000 < Date.now())
      )
        void this.load(false);
    }, 60000);
  }
  disconnectedCallback() {
    super.disconnectedCallback();
    window.clearInterval(this.timer);
    window.clearTimeout(this.release);
    this.cooling = false;
  }
  protected updated() {
    if (!this.started && this.host?.user?.is_admin) {
      this.started = true;
      void this.load(false);
    }
  }
  private async load(refresh: boolean) {
    if (this.busy || !this.host?.user?.is_admin || (refresh && this.cooling))
      return;
    this.busy = true;
    this.failure = false;
    try {
      this.accounts = await this.host.callApi<Account[]>(
        "POST",
        "oraclecloud/billing",
        { refresh },
      );
      const wait = Math.min(
        60000,
        Math.max(
          0,
          ...this.accounts.map((a) => (a.checked + 60) * 1000 - Date.now()),
        ),
      );
      window.clearTimeout(this.release);
      this.cooling = wait > 0;
      if (wait)
        this.release = window.setTimeout(() => (this.cooling = false), wait);
    } catch {
      this.failure = true;
    } finally {
      this.busy = false;
    }
  }
  private cell(label: string, v: string) {
    return html`<div><small>${label}</small><b>${v}</b></div>`;
  }
  private number(n: number | null | undefined) {
    return n == null
      ? "—"
      : n.toLocaleString(this.locale, {
          minimumFractionDigits: 2,
          maximumFractionDigits: Math.abs(n) < 0.01 && n !== 0 ? 6 : 2,
        });
  }
  private plot(rows: { key: string; value: number | null }[], label: string) {
    const peak = Math.max(0, ...rows.map((r) => Math.abs(r.value ?? 0)));
    return html`<div>
      <h3>${label}</h3>
      ${
        rows.some((r) => r.value != null)
          ? html`<div class="bars">
                ${rows.map(({ key, value }) => html`<div title=${key + " · " + this.number(value)} class=${value == null ? "gap" : value < 0 ? "negative" : ""} style=${"height:" + Math.max(2, (Math.abs(value ?? 0) * 100) / (peak || 1)) + "%"}></div>`)}
              </div>
              <small class="scale"
                >${rows[0].key}<b
                  >${this.t("Peak |amount|", "峰值（绝对值）")}
                  ${this.number(peak)}</b
                >${rows.at(-1)?.key}</small
              >
              <details>
                <summary>${this.t("Period details", "逐期明细")}</summary>
                <table>
                  ${[...rows].reverse().map(
                    (r) =>
                      html`<tr>
                        <td>${r.key}</td>
                        <td>${this.number(r.value)}</td>
                      </tr>`,
                  )}
                </table>
              </details>`
          : html`<small>${this.t("No records", "暂无记录")}</small>`
      }
    </div>`;
  }
  private costs(r: Report, currency: string) {
    const s = summary(r, currency),
      t = this.t.bind(this),
      num = this.number.bind(this);
    const resources = (r.resources ?? [])
      .filter((x) => x[0] === currency)
      .sort((a, b) => b[2] - a[2]);
    return html`<header>
        <h3>${currency || t("Currency unavailable", "币种未返回")} · UTC</h3>
        <small
          >${t("Latest daily record", "最新日记录")} ${s.latest ?? "—"}</small
        >
      </header>
      <aside class="cards">
        ${[
          [t("Month to date", "本月累计"), s.current],
          [t("Last month", "上月费用"), s.last],
          [t("Year to date", "本年累计"), s.year],
          [t("Last 30 days", "近 30 天"), s.recent],
          [t("Today", "今日已入账"), s.today],
          [t("Yesterday", "昨日费用"), s.yesterday],
          [t("Last 7 days", "近 7 天"), s.week],
          [
            t("Average per reported day · 30 days", "近 30 天有记录日均"),
            s.average,
          ],
        ].map(([label, v]) =>
          this.cell(String(label), num(v as number | null)),
        )}
      </aside>
      <small class="meta"
        >${t("Month estimate", "本月估算")} ${num(s.estimate)} ·
        ${t("Annualized", "年化估算")} ${num(s.annual)}</small
      >
      <small class="meta"
        >${t("Month: average of at least 7 reported days excluding today and yesterday × calendar days. Annualized: last 3 closed months × 4.", "月估算按至少 7 个有记录日的日均费用乘本月天数，不含今天和昨天。年化按前三个完整月份的合计乘 4。")}</small
      >
      <header>
        <h3>${t("Cost history", "费用趋势")}</h3>
        ${[7, 30, 60].map((n) => html`<button aria-pressed=${n === this.range} @click=${() => (this.range = n)}>${n}${t(" days", " 天")}</button>`)}
      </header>
      <div class="plots">
        ${this.plot(s.series(this.range, false), t("Daily", "每日费用"))}${this.plot(s.series(12, true), t("Monthly · 12 months", "近 12 个月"))}
      </div>
      <small
        >${t("Blue: charges · Green: negative amounts · Grey: no record", "蓝色为支出，绿色为负金额，灰色为缺少记录")}</small
      >
      <h3>${t("Services", "服务费用")}</h3>
      <table>
        <thead>
          <tr>
            <th>${t("Service", "服务")}</th>
            <th>${t("This month", "本月")}</th>
            <th>${t("Last month", "上月")}</th>
            <th>${t("This year", "本年")}</th>
          </tr>
        </thead>
        <tbody>
          ${s.services.map(
            (row) =>
              html`<tr>
                <td>${row.key || t("Other", "其他")}</td>
                <td>${num(row.current)}</td>
                <td>${num(row.last)}</td>
                <td>${num(row.year)}</td>
              </tr>`,
          )}
        </tbody>
      </table>
      <h3>${t("Instance attribution · this month", "实例费用归属 · 本月")}</h3>
      ${
        resources.length
          ? html`<table>
              ${resources.map(
                ([, name, v]) =>
                  html`<tr>
                    <td>${name || t("Unassigned", "未归属")}</td>
                    <td>${num(v)}</td>
                  </tr>`,
              )}
            </table>`
          : t("No matching records", "暂无匹配记录")
      }
      <small class="meta"
        >${t("Only exact current instance IDs are matched. Storage and shared charges can remain unassigned.", "仅匹配当前实例的资源 ID。独立存储、共享费用及其他未匹配项目计入未归属。")}</small
      >`;
  }
  private budget(b: Budget) {
    const t = this.t.bind(this),
      num = this.number.bind(this);
    const pct =
      b.amount && b.amount > 0 && b.actual != null
        ? (100 * b.actual) / b.amount
        : null;
    return html`<h3>
        ${b.name} · ${b.cycle === "MONTHLY" ? t("Monthly", "按月") : b.cycle}
      </h3>
      <aside class="cards">
        ${this.cell(t("Budget", "预算"), num(b.amount))}${this.cell(t("Actual", "实际支出"), num(b.actual))}${this.cell(t("Forecast", "预计支出"), num(b.forecast))}${this.cell(t("Remaining", "剩余预算"), num(b.amount != null && b.actual != null ? b.amount - b.actual : null))}
      </aside>
      ${pct != null ? html`<b>${num(pct)}%</b><progress max="100" value=${pct}></progress>` : ""}
      ${b.amount != null && Math.max(b.actual ?? 0, b.forecast ?? 0) > b.amount ? html`<div class="warn">${t("Actual or forecast exceeds budget", "实际或预计支出已超过预算")}</div>` : ""}
      ${b.rules.map(([type, unit, n]) => html`<small class="meta">${type === "FORECAST" ? t("Forecast alert", "预测告警") : t("Actual alert", "实际支出告警")} · ${n}${unit === "PERCENTAGE" ? "%" : ""}</small>`)}
      ${b.error ? t("Could not read alert rules", "无法读取告警规则") : ""}`;
  }
  private account(a: Account) {
    const t = this.t.bind(this),
      r = a.report,
      i = a.inventory;
    const currencies = [
      ...new Set(
        [...(r.daily ?? []), ...(r.monthly ?? []), ...(r.resources ?? [])].map(
          (row) => row[0],
        ),
      ),
    ];
    const stamp = (v: number) =>
      new Date(v * 1000).toLocaleString(this.locale, {
        timeZone: "UTC",
        hourCycle: "h23",
      });
    const status: Record<string, string> = {
      denied: t("Permission denied", "读取权限不足"),
      scope: t("Check permissions or scope", "请检查权限和查询范围"),
      auth: t("Authentication failed", "身份验证失败"),
      limit: t("Rate limited", "请求限流"),
      query: t("Query rejected", "查询参数被拒绝"),
      failed: t("Request failed", "请求失败"),
    };
    const titles: Record<string, string> = {
      daily: t("Daily costs", "每日费用"),
      monthly: t("Monthly costs", "历史月份"),
      resources: t("Resources", "实例归属"),
      usage: t("Usage", "用量"),
      budgets: t("Budgets", "预算"),
      cost: t("Costs", "费用"),
    };
    const outdated = r.day !== new Date().toISOString().slice(0, 10);
    const outbound = (r.usage ?? []).filter(([, sku]) =>
      /outbound|egress|data transfer out/i.test(sku),
    );
    return html`<article>
      <header>
        <strong>${a.name}</strong
        ><small>${t("Tenancy costs", "租户费用")} · ${r.day} UTC</small>
      </header>
      <small class="meta"
        >${t("Reported charges can lag by 48 hours. Totals cover available records only and are not invoices.", "费用可能延迟 48 小时。合计仅含已返回记录，最终金额以发票为准。")}</small
      >
      ${outdated ? html`<div class="warn">${t("Snapshot date (UTC). Relative dates refer to", "当前为历史快照，今日、昨日等均以以下 UTC 日期为准")} ${r.day}</div>` : ""}
      ${Object.entries(a.stale ?? {}).map(([k, v]) => html`<div class="warn">${titles[k]} · ${t("Showing cached results from", "正在显示上次成功的数据")} ${stamp(v)} UTC</div>`)}
      ${Object.entries(r.errors).map(([k, v]) => html`<div class="warn">${titles[k]} · ${status[v]} ${["denied", "scope"].includes(v) && k !== "budgets" ? "(read usage-report in tenancy)" : ""}</div>`)}
      ${currencies.length ? currencies.map((c) => this.costs(r, c)) : html`<p>${t("No cost records available. Missing data does not mean zero charges.", "暂无费用记录。缺少数据不代表费用为零。")}</p>`}
      <h3>
        ${t("Resource inventory · configured compartment", "资源配置 · 当前区间")}
      </h3>
      ${i ? html`<aside class="cards">${this.cell(t("AMD E series", "AMD E 系列"), String(i.amd))}${this.cell("ARM", String(i.arm))}${this.cell("ARM OCPU", String(i.cores))}${this.cell(t("ARM memory", "ARM 内存"), i.ram + " GB")}${this.cell(t("Boot volumes", "系统盘合计"), i.boot == null ? "—" : i.boot + " GB")}${this.cell(t("Block volumes", "数据盘合计"), i.block == null ? "—" : i.block + " GB")}${this.cell(t("A1 remaining OCPU", "A1 剩余 OCPU"), String(i.core ?? "—"))}${this.cell(t("A1 remaining RAM", "A1 剩余内存"), i.memory == null ? "—" : i.memory + " GB")}</aside>` : t("Waiting for instances", "等待实例数据")}
      <small class="meta"
        >${t("Allocated capacity is not a free-tier allowance.", "A1 剩余量按服务限额减去已发现的分配量估算，不代表免费额度。")}</small
      >
      <h3>
        ${t("Outbound transfer · matching SKUs", "出站传输 · 匹配的计量项")}
      </h3>
      ${
        outbound.length
          ? html`<table>
              ${outbound.map(
                ([, sku, unit, n]) =>
                  html`<tr>
                    <td>${sku}</td>
                    <td>${this.number(n)} ${unit}</td>
                  </tr>`,
              )}
            </table>`
          : html`<small
              >${t("No outbound SKU identified", "未识别到出站计量项")}</small
            >`
      }
      <details>
        <summary>
          ${t("Metered usage · this month", "本月计量用量")}
          (${r.usage?.length ?? 0})
        </summary>
        <small
          >${t("Includes outbound traffic only when OCI reports a transfer SKU.", "出站流量以 OCI 返回的传输计费项为准。")}</small
        >
        <table>
          <thead>
            <tr>
              <th>${t("Service", "服务")}</th>
              <th>SKU</th>
              <th>${t("Quantity", "用量")}</th>
            </tr>
          </thead>
          <tbody>
            ${r.usage?.map(
              ([service, sku, unit, n]) =>
                html`<tr>
                  <td>${service}</td>
                  <td>${sku}</td>
                  <td>${this.number(n)} ${unit}</td>
                </tr>`,
            )}
          </tbody>
        </table>
      </details>
      <h3>${t("Budgets and alerts", "预算与告警")}</h3>
      ${r.budgets?.length ? r.budgets.map((b) => this.budget(b)) : r.errors.budgets ? "" : t("No budgets configured. Cost queries are independent.", "暂无预算，不影响费用查询。")}
      <small class="meta"
        >${t("Checked", "上次检查")} ${stamp(a.checked)} UTC ·
        ${t("Next check from", "预计下次检查")} ${stamp(a.next)} UTC</small
      >
      <a
        href="https://cloud.oracle.com/usage/cost-analysis"
        target="_blank"
        rel="noopener"
        >${t("OCI Cost Analysis", "OCI 成本分析")} ↗</a
      >
    </article>`;
  }
  protected render() {
    const t = this.t.bind(this);
    if (!this.host?.user?.is_admin)
      return html`<article>
        ${t("An HA administrator is required to view account costs.", "账户费用仅限 Home Assistant 管理员查看。")}
      </article>`;
    return html`<header>
        <strong>${t("Cost monitoring", "费用监控")}</strong
        ><button
          ?disabled=${this.busy || this.cooling}
          @click=${() => this.load(true)}
        >
          ${this.busy ? t("Loading…", "查询中…") : this.cooling ? t("Recently checked", "刚刚检查过") : t("Refresh billing", "刷新账单")}
        </button>
      </header>
      <div role="status">
        ${this.failure ? t("Billing request failed. Check integration status.", "账单刷新失败，页面如有数值则为上次查询结果。") : !this.busy && !this.accounts.length ? t("No loaded accounts", "暂无已加载账户") : ""}
      </div>
      ${this.accounts.map((a) => this.account(a))}`;
  }
}
customElements.define("oci-billing", OciBilling);
