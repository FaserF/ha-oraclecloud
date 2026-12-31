<!-- readme:header-start -->
<!-- ha-marketplace:exclude-start -->
<p align="center">
  <img src="https://opengraph.githubassets.com/1/FaserF/ha-oraclecloud" alt="Oracle Cloud Infrastructure Banner" width="100%">
</p>
<!-- ha-marketplace:exclude-end -->

# Oracle Cloud Infrastructure

<!-- ha-marketplace:exclude-start -->
[![CI](https://img.shields.io/github/actions/workflow/status/FaserF/ha-oraclecloud/ci.yml?label=CI&style=flat-square)](https://github.com/FaserF/ha-oraclecloud/actions/workflows/ci.yml)
[![Downloads](https://img.shields.io/github/downloads/FaserF/ha-oraclecloud/latest/oraclecloud.zip?label=Downloads&style=flat-square)](https://github.com/FaserF/ha-oraclecloud/releases)
[![GitHub Release](https://img.shields.io/github/v/release/FaserF/ha-oraclecloud?style=flat-square)](https://github.com/FaserF/ha-oraclecloud/releases)
[![License](https://img.shields.io/github/license/FaserF/ha-oraclecloud?style=flat-square)](LICENSE)
[![Home Assistant Marketplace](https://img.shields.io/badge/HA-Marketplace-blue?style=flat-square)](https://my.home-assistant.io/redirect/marketplace_repository/?repository=FaserF/ha-oraclecloud&category=integration)
[![Add to Home Assistant](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=oraclecloud)
[![Documentation](https://img.shields.io/badge/docs-Documentation-blue?style=flat-square)](https://faserf.github.io/ha-oraclecloud/)
<!-- ha-marketplace:exclude-end -->

Homeassistant Integration to interact with Oracle Cloud and manage VMs

## 🧭 Quick Links

[📖 Docs](https://faserf.github.io/ha-oraclecloud/) · [🚀 Quickstart](#-quickstart) · [📦 Installation](#-installation) · [🐛 Issues](https://github.com/FaserF/ha-oraclecloud/issues) · [🏠 All HA Projects](https://faserf.github.io/hassio-addons/store/) · [🤝 Contributing](#-contributing) · [❤️ Support](#-support-this-project) · [📄 License](#-license)
<!-- readme:header-end -->

<!-- readme:docs-start -->
## 📖 Website, Live Demo & Documentation

> Explore the documentation at **[https://faserf.github.io/ha-oraclecloud/](https://faserf.github.io/ha-oraclecloud/)** — configuration guides, usage examples, and troubleshooting.

[🛡️ Security](https://faserf.github.io/ha-oraclecloud/security/)
<!-- readme:docs-end -->

<!-- readme:auto-start -->

## 🏗️ Overview

Homeassistant Integration to interact with Oracle Cloud and manage VMs

- **Home Assistant Domain:** `oraclecloud` (`cloud_polling`)

## 📋 Prerequisites

- Home Assistant `2024.12.0+`
- HACS / Home Assistant Marketplace (recommended) or manual copy

## 🚀 Quickstart

1. Install via **Home Assistant Marketplace** or copy `custom_components/oraclecloud` into your HA `/config/custom_components/`.
2. Restart Home Assistant.
3. Go to **Settings → Devices & Services → Add Integration** and select **Oracle Cloud Infrastructure**.

## ⚙️ Configuration

| Key | Scope | Type | Description |
| :--- | :--- | :--- | :--- |
| `tenancy` | `config:user, config:reconfigure, options:init` | `string/auto` | Tenancy OCID |
| `user` | `config:user, config:reconfigure, options:init` | `string/auto` | User OCID |
| `fingerprint` | `config:user, config:reauth_confirm, config:reconfigure, options:init` | `string/auto` | Fingerprint |
| `region` | `config:user, config:reauth_confirm, config:reconfigure, options:init` | `string/auto` | Region (e.g., eu-frankfurt-1) |
| `key_content` | `config:user, config:reauth_confirm, config:reconfigure, options:init` | `string/auto` | Private Key (PEM format) |
| `compartment` | `config:user, config:reauth_confirm, config:reconfigure, options:init` | `string/auto` | Compartment OCID (optional) |
| `privacy_accepted` | `config:privacy` | `string/auto` | I understand and accept this data processing |
| `sentinel_issues_opt_in` | `config:privacy` | `string/auto` | Optional: Share redacted error & diagnostic reports via HA Sentinel |
| `sentinel_analytics_opt_in` | `config:privacy` | `string/auto` | Optional: Share anonymous usage counters via HA Sentinel |

## Instance and cost monitoring

Open the Oracle Cloud Infrastructure panel. Choose **English** (default) or
**简体中文** in the top bar. The browser remembers the panel language locally.
Existing Home Assistant entity names and IDs stay unchanged.

### Instance monitoring

Select a host to see its configuration, memory, CPU and I/O history. Start,
stop and soft reboot use the existing button entities and ask for confirmation.
The selected host and chart range persist in the current browser tab.

- Enable the relevant sensors and include them in Recorder for history.
  Rates are estimates from consecutive counter readings. Counter resets and
  gaps over 15 minutes are excluded. An asterisk marks incomplete traffic data.
- Traffic follows the Home Assistant time zone. Network counters include
  traffic that may be outside the scope of billable egress.
- When disk utilization is missing, the panel displays provisioned boot volume
  capacity if OCI permits reading boot attachments and volumes. Capacity is
  cached for six hours. Failed lookups retry after 15 minutes.

### Cost monitoring

Home Assistant administrators can open **Cost monitoring** to query OCI using
the configured credentials. Costs cover the tenancy. The resource inventory
covers the configured compartment. Match charges to current instances by OCID.
Shared costs and unmatched resources appear under **Unassigned**.

- OCI Cost Analysis requires permission to read usage reports in the tenancy.
  Budget and alert access are separate. A budget is optional.
- Cost periods use UTC. Charges can take up to 48 hours to appear. A dash
  indicates missing records. Estimates and service limits do not establish
  the final invoice or free-tier eligibility.
- The first visit starts background checks. Aggregates persist in Home
  Assistant storage per entry for up to 12 hours or until UTC midnight.
  Partial failures shorten the retry interval to one hour. Manual checks
  have a 60-second cooldown. Removing the entry deletes its billing cache.
- During throttling or temporary failures, affected sections may show a
  timestamped same-day snapshot. Access errors do not reuse those sections.

See [OCI Cost Analysis](https://docs.oracle.com/en-us/iaas/Content/Billing/Concepts/costanalysisoverview.htm)
for permissions and reporting periods.

## 🔌 Integrations & Protocols

| Integration | Protocol | Description |
| :--- | :--- | :--- |
| **Home Assistant Supervisor / Core** | `native` | Standardized `faserf-ha-templates` / `faserf-addon-sdk` lifecycle & repairs |

## 🛠️ Troubleshooting

- `cannot_connect`: Failed to connect to Oracle Cloud API
- `invalid_auth`: Invalid authentication credentials
- `invalid_url`: Invalid URL format.
- `no_results`: No matching results found. Please adjust your search.
- `privacy_required`: Please confirm the data processing notice to continue.
- `timeout`: Connection timed out. Please try again.
- `unknown`: Unexpected error

<!-- readme:auto-end -->

<!-- readme:install-start -->
<!-- ha-marketplace:exclude-start -->
## 📦 Installation

### Home Assistant Marketplace (fka HACS) (Recommended)

1. Open **Home Assistant Marketplace** (or **HACS**) in Home Assistant.
2. Search for **ha-oraclecloud** (or add `https://github.com/FaserF/ha-oraclecloud` as a custom repository).
3. Download the integration and restart Home Assistant.
4. Add the integration via **Settings → Devices & Services → Add Integration** (`oraclecloud`).

> 💡 **Browse all FaserF Home Assistant integrations & add-ons:** [https://faserf.github.io/hassio-addons/store/](https://faserf.github.io/hassio-addons/store/)

<!-- ha-marketplace:exclude-end -->
<!-- readme:install-end -->

<!-- readme:ecosystem-start -->
## 🌐 FaserF Ecosystem

Part of the **FaserF Home Assistant Ecosystem** — discover more integrations and Supervisor apps in the **[Unified HA Store](https://faserf.github.io/hassio-addons/store/)**.

[Store Listing](https://faserf.github.io/hassio-addons/store/ha-oraclecloud/) · [Browse All HA Apps & Integrations](https://faserf.github.io/hassio-addons/store/) · [Optional: HA Sentinel Docs](https://faserf.github.io/ha-sentinel/)
<!-- readme:ecosystem-end -->

<!-- readme:support-start -->
## ❤️ Support This Project

> I maintain this project in my **free time** — bug hunting, new features, and testing on real hardware. Every donation helps keep open-source projects independent and 100% free.

<div align="center">

[![GitHub Sponsors](https://img.shields.io/badge/Sponsor%20on-GitHub-%23EA4AAA?style=for-the-badge&logo=github-sponsors&logoColor=white)](https://github.com/sponsors/FaserF)&nbsp;&nbsp;
[![PayPal](https://img.shields.io/badge/Donate%20via-PayPal-%2300457C?style=for-the-badge&logo=paypal&logoColor=white)](https://paypal.me/FaserF)

</div>

More sponsorship options: [https://github.com/sponsors/FaserF](https://github.com/sponsors/FaserF)
<!-- readme:support-end -->

<!-- readme:footer-start -->
## 🤝 Contributing

Contributions, issues, and feature requests are welcome via the [issues page](https://github.com/FaserF/ha-oraclecloud/issues).

## 📄 License

Distributed under the [MIT License](LICENSE).
<!-- readme:footer-end -->
