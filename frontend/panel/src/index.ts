import { customElement, state } from "lit/decorators.js";
import repoMeta from "virtual:ha-repo-meta";
import { HaPanelBase, haStandardPanelStyles, type HaRepoMeta } from "@faserf/ha-ui";
import { renderCustomView, type StandardSectionId } from "./views/custom-view";
import { renderHomeView } from "./views/home-view";

@customElement("oraclecloud-panel")
export class HaIntegrationPanel extends HaPanelBase {
  static styles = [...HaPanelBase.baseStyles, haStandardPanelStyles];

  @state() private _stdSection: StandardSectionId = "status";

  protected get repoMeta(): HaRepoMeta {
    return repoMeta;
  }

  private _handleRefresh = (): void => {
    this.getOverviewCallbacks().onReload();
    this.requestUpdate();
  };

  protected renderHomeSection() {
    return renderHomeView(this.hass, repoMeta, this._overview, this.getOverviewCallbacks());
  }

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
