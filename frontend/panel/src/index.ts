import { html, type PropertyValues } from "lit";
import "./monitoring";
import { localize } from "./locale";
import { customElement, state } from "lit/decorators.js";
import repoMeta from "virtual:ha-repo-meta";
import {
  HaPanelBase,
  haStandardPanelStyles,
  type HaRepoMeta,
} from "@faserf/ha-ui";
import { renderCustomView, type StandardSectionId } from "./views/custom-view";

@customElement("oraclecloud-panel")
export class HaIntegrationPanel extends HaPanelBase {
  static styles = [...HaPanelBase.baseStyles, haStandardPanelStyles];

  @state() private _stdSection: StandardSectionId = "status";

  private language =
    localStorage.getItem("oraclecloud.panel.language") === "zh-Hans"
      ? "zh-Hans"
      : "en";
  protected get isGerman() {
    return false;
  }
  protected get topBarActions() {
    return html`<select
      aria-label="Panel language / 面板语言"
      style="color:var(--primary-text-color);background:var(--card-background-color);border:1px solid var(--divider-color);border-radius:8px;padding:6px"
      @change=${(event: Event) => {
        localStorage.setItem(
          "oraclecloud.panel.language",
          (event.target as HTMLSelectElement).value,
        );
        window.location.reload();
      }}
    >
      <option value="en" ?selected=${this.language === "en"}>English</option>
      <option value="zh-Hans" ?selected=${this.language === "zh-Hans"}>
        简体中文
      </option>
    </select>`;
  }
  protected updated(changed: PropertyValues) {
    super.updated(changed);
    if (this.language === "zh-Hans")
      queueMicrotask(() => localize(this.renderRoot));
  }
  protected getDomainTabs() {
    const zh = this.language === "zh-Hans";
    const language = this.language;
    const view = (cost: boolean) =>
      html`<oci-monitor
        .host=${this.hass}
        .locale=${language}
        .cost=${cost}
      ></oci-monitor>`;
    return [
      {
        id: "custom",
        label: zh ? "详情" : "Details",
        icon: html`<ha-icon icon="mdi:star-outline"></ha-icon>`,
        render: () => this.renderCustomSection(),
      },
      {
        id: "instances",
        label: zh ? "实例" : "Instances",
        icon: html`<ha-icon icon="mdi:monitor-dashboard"></ha-icon>`,
        render: () => view(false),
      },
      {
        id: "costs",
        label: zh ? "费用" : "Costs",
        icon: html`<ha-icon icon="mdi:cash-multiple"></ha-icon>`,
        render: () => view(true),
      },
    ];
  }
  protected get repoMeta(): HaRepoMeta {
    return repoMeta;
  }

  private _handleRefresh = (): void => {
    this.getOverviewCallbacks().onReload();
    this.requestUpdate();
  };

  protected renderCustomSection() {
    return renderCustomView(repoMeta, {
      hass: this.hass,
      activeSection: this._stdSection,
      onSectionChange: (sec) => {
        this._stdSection = sec;
      },
      onRefresh: this._handleRefresh,
      loading: this._overview.loading,
      error: this._overview.error,
    });
  }
}
