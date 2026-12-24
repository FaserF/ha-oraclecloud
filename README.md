<!-- readme:header-start -->
<!-- ha-marketplace:exclude-start -->
<p align="center">
  <img src="https://capsule-render.vercel.app/api?type=waving&color=03a9f4&height=200&section=header&text=Oracle%20Cloud%20Infrastructure&fontSize=44&fontColor=ffffff&fontAlignY=40&desc=Homeassistant%20Integration%20to%20interact%20with%20Oracle%20Cloud%20and%20manage%20VMs&descAlignY=68&descSize=18" alt="Oracle Cloud Infrastructure Banner" width="100%">
</p>
<!-- ha-marketplace:exclude-end -->

# Oracle Cloud Infrastructure

<!-- ha-marketplace:exclude-start -->
[![CI](https://github.com/FaserF/ha-oraclecloud/actions/workflows/ci.yml/badge.svg)](https://github.com/FaserF/ha-oraclecloud/actions/workflows/ci.yml)
[![Downloads (Current release)](https://img.shields.io/github/downloads/FaserF/ha-oraclecloud/latest/oraclecloud.zip?label=Downloads%20(Current%20release)&style=flat-square)](https://github.com/FaserF/ha-oraclecloud/releases)
[![GitHub Release](https://img.shields.io/github/v/release/FaserF/ha-oraclecloud?style=flat-square)](https://github.com/FaserF/ha-oraclecloud/releases)
[![License](https://img.shields.io/github/license/FaserF/ha-oraclecloud.svg?style=flat-square)](LICENSE)
[![Home Assistant Marketplace (fka HACS)](https://img.shields.io/badge/HA-Marketplace-blue.svg?style=flat-square)](https://my.home-assistant.io/redirect/marketplace_repository/?repository=FaserF/ha-oraclecloud&category=integration)
[![Add to Home Assistant](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=oraclecloud)
[![Documentation](https://img.shields.io/badge/docs-Astro_Starlight-blue.svg?style=flat-square)](https://faserf.github.io/ha-oraclecloud/)
<!-- ha-marketplace:exclude-end -->

Homeassistant Integration to interact with Oracle Cloud and manage VMs

## 🧭 Quick Links

| | | | |
| :--- | :--- | :--- | :--- |
| [📖 Docs](https://faserf.github.io/ha-oraclecloud/) | [✨ Features](#-features) | [📦 Installation](#-installation) | [🐛 Issues](https://github.com/FaserF/ha-oraclecloud/issues) |
| [🏠 All HA Projects](https://fabiseitz.de/ha) | [🤝 Contributing](#-contributing) | [❤️ Support](#-support-this-project) | [📄 License](#-license) |
<!-- readme:header-end -->

<!-- readme:docs-start -->
## 📖 Website, Live Demo & Documentation

> Explore the website & interactive documentation at **[https://faserf.github.io/ha-oraclecloud/](https://faserf.github.io/ha-oraclecloud/)** — featuring full-text search, dark/light mode, configuration guides, and FAQ.

[🛡️ Security](https://faserf.github.io/ha-oraclecloud/security/)
<!-- readme:docs-end -->

<!-- readme:auto-start -->

## 🏗️ Architecture Overview

Homeassistant Integration to interact with Oracle Cloud and manage VMs (`v1.1.5-dev0`)

- **Type:** `ha-integration`
- **Repository:** `https://github.com/FaserF/ha-oraclecloud`
- **HA Domain:** `oraclecloud` (`cloud_polling`)
- **Detected CLI Flags:** 3 option(s)

## 📋 Prerequisites

- Home Assistant `2024.12.0+`
- HACS / Home Assistant Marketplace (recommended) or manual copy

## 🚀 Quickstart

1. Install via **Home Assistant Marketplace (fka HACS)** or copy `custom_components/oraclecloud` into your HA `/config/custom_components/`.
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

## 🔗 Automatic FaserF Ecosystem Connectors

| Connector | Protocol | Integration |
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

> 💡 **Browse all FaserF Home Assistant integrations & add-ons:** [https://fabiseitz.de/ha](https://fabiseitz.de/ha)

<!-- ha-marketplace:exclude-end -->
<!-- readme:install-end -->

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
## 🤖 Autonomous Agent Commands

Interact with `faserf-hermes-agent[bot]` in issues and pull requests:

- `@faserf-hermes-agent review` — Request an on-demand automated code review.
- `@faserf-hermes-agent resolve` — Request autonomous investigation and bugfix PR generation.
- `@faserf-hermes-agent help` — Display supported commands and capabilities.

## 🤝 Contributing

Contributions, issues, and feature requests are welcome via the [issues page](https://github.com/FaserF/ha-oraclecloud/issues).

## 📄 License

Distributed under the [MIT License](LICENSE).
<!-- readme:footer-end -->
