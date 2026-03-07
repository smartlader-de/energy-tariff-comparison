# Energy Tariff Comparison

Backtest your actual usage (from the recorder) against historic SMARD day-ahead prices to see if a dynamic tariff would have been cheaper.

## Features

- **Backtest** over 7, 30, or 90 days using your consumption (Energy Dashboard grid or a sensor) and SMARD prices
- **Sensors** for cost, consumption, interval, and optional contribution status
- **Opt-in contribution**: send only current price + PLZ to your backend (no usage data)

## Installation

1. Add this repository as a [HACS custom repository](https://hacs.xyz/docs/faq/custom_repositories/): **HACS → Integrations → ⋮ → Custom repositories** → add `https://github.com/smartlader-de/energy-tariff-comparison`.
2. Install **Energy Tariff Comparison** via HACS.
3. Restart Home Assistant and add the integration under **Settings → Devices & Services → Add Integration**.

## Updating

HACS will show an update when a new version is available. Update via **HACS → Integrations → Energy Tariff Comparison → Update**, then restart Home Assistant if prompted.

Version is shown in the integration manifest (`custom_components/energy_tariff_comparison/manifest.json`). For custom repos, HACS uses the version from the default branch.

## Documentation

See the [README](README.md) for configuration, dashboard setup, and contribution options.
