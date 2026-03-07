# Energy Tariff Comparison

Home Assistant integration that backtests your actual usage (from the recorder) against historic SMARD day-ahead prices so you can see if a dynamic tariff would have been cheaper.

## Features

- **Backtest**: Uses your energy consumption and SMARD historic prices for a chosen interval (7, 30, or 90 days). Consumption can come from **Energy Dashboard** (grid) or a **single sensor** you choose.
- **Sensors**: Backtest total cost, total consumption, interval start/end, error message (if any), and **contribution status** (when using opt-in contribution).
- **Service**: Call `energy_tariff_comparison.run_backtest` to refresh the backtest on demand (e.g. from a button or script).
- **Contribution (opt-in)**: If you enable contribution and set a backend URL, the integration can send only your **current price + PLZ** (no usage) to your backend, e.g. for regional price visibility. Requires Tibber, Awattar, Ostrom, or Octopus for current price; rate-limited to about once per hour.

## Data sources

- **Usage**: Home Assistant recorder (local only; no usage data is sent out).
- **Prices**: [SMARD](https://www.smard.de/) (Bundesnetzagentur), CC BY 4.0. No API key required.

## Recommended dashboard

Add a card to your Lovelace dashboard to see backtest results and re-run on demand:

1. **Entities card** – Add an entities card and include the sensors from `energy_tariff_comparison` (e.g. Backtest total cost, Backtest total consumption, Backtest interval start/end).
2. **Button to re-run** – Add a button card or script that calls the service `energy_tariff_comparison.run_backtest` so you can refresh the backtest without opening configuration.

Example button (YAML or UI):

```yaml
type: button
name: Refresh backtest
tap_action:
  action: call-service
  service: energy_tariff_comparison.run_backtest
```

## Installation

### Via HACS (recommended)

1. In HACS go to **Integrations** → **⋮** (top right) → **Custom repositories**.
2. Add `https://github.com/smartlader-de/energy-tariff-comparison` and set category **Integration**.
3. Install **Energy Tariff Comparison**, restart Home Assistant, then **Settings → Devices & Services → Add Integration → Energy Tariff Comparison**.

Updates will appear in HACS when you bump the version in `custom_components/energy_tariff_comparison/manifest.json` and push (e.g. to `0.1.1`).

### Manual

Copy `custom_components/energy_tariff_comparison` into your Home Assistant `custom_components` folder. Restart Home Assistant, then add the integration via **Settings → Devices & Services → Add Integration → Energy Tariff Comparison**.

Configure your postal code (PLZ), backtest interval (7/30/90 days), and where to get usage from: enable **Use Energy Dashboard (grid consumption)** to use the same grid source(s) as your [Energy dashboard](https://www.home-assistant.io/dashboards/energy/), or pick a single energy sensor. Usage is always read from the recorder; prices come from SMARD.

**Contribution (optional):** In the config flow or via **Configure** on the integration, you can enable **Opt in to contribute current price + PLZ to backend** and set a **Backend URL** (and optional API key). When enabled, the integration will send only your current electricity price (from Tibber, Awattar, Ostrom, or Octopus if present) and your PLZ to that URL (e.g. `POST …/v1/contribute`). No usage data is ever sent. You can disable it anytime by turning off the opt-in or clearing the backend URL.

## Attribution

Price data: [SMARD](https://www.smard.de/) – Strommarktdaten (Bundesnetzagentur), CC BY 4.0.

## Repository structure

| File / folder | Purpose |
|---------------|--------|
| `custom_components/energy_tariff_comparison/` | Integration code |
| `docs/plans/` | Design and planning docs |
| `requirements.txt` | Dev/lint dependencies |

## Next steps

- Add tests (e.g. `pytest-homeassistant-custom-component`).
- Add brand images to [Home Assistant brands](https://github.com/home-assistant/brands).
- Submit to [HACS](https://hacs.xyz/docs/publish/start) if desired.
