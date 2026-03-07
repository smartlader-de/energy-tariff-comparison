# Energy Tariff Comparison

Home Assistant integration that backtests your actual usage (from the recorder) against historic SMARD day-ahead prices so you can see if a dynamic tariff would have been cheaper.

## Features

- **Backtest**: Uses your energy consumption (selected sensor) and SMARD historic prices for a chosen interval (7, 30, or 90 days).
- **Sensors**: Backtest total cost, total consumption, interval start/end, and error message (if any).
- **Service**: Call `energy_tariff_comparison.run_backtest` to refresh the backtest on demand (e.g. from a button or script).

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

Copy `custom_components/energy_tariff_comparison` into your Home Assistant `custom_components` folder, or install via HACS (if published). Restart Home Assistant, then add the integration via **Settings → Devices & Services → Add Integration → Energy Tariff Comparison**.

Configure your postal code (PLZ), backtest interval (7/30/90 days), and the energy consumption sensor to use. The integration will fetch usage from the recorder and prices from SMARD and run the backtest.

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
