# Product Requirements Document: Energy Tariff Comparison

## Problem & Goal

**Problem:** Home Assistant users cannot tell whether a dynamic or different electricity tariff would have been cheaper for them. There is no privacy-preserving way to pool real retail prices by region.

**Goal:** Build a Home Assistant integration that (1) backtests the user’s actual usage (from the recorder) against historic SMARD prices over a user-chosen interval, so they can see if a dynamic tariff or switching would have saved money, and (2) lets users opt in to contribute only their PLZ and current power price (how much they pay per unit) to a shared database—usage is never transmitted, only the price—to improve regional price visibility for everyone.

## Requirements

### Must-Have Features (v1)

1. **Backtest with user-chosen interval**
   - Use Home Assistant recorder for consumption history.
   - Use SMARD API for historic day-ahead prices (no API key; polite caching).
   - User selects backtest interval: presets (e.g. last 7, 30, 90 days) or custom start/end date.
   - Align usage and price series by time; compute “what would this have cost?” locally. No usage data leaves the device.

2. **Sensors and dedicated UI**
   - Expose sensors for automation (e.g. backtest result, savings amount/percent).
   - Dedicated UI (panel or cards) showing backtest results and comparison (e.g. “Last 30 days: dynamic would have cost X vs Y”).
   - User can change interval and re-run from the UI.

**Minimal config for v1:** PLZ (or region) for SMARD mapping, backtest interval (presets + optional custom range), and selection of which recorder/energy entity to use for usage.

### Deferred to Later Versions

- **Opt-in contribution:** Sending PLZ + current price to a backend (ack-only then aggregated).
- **Integration detection:** Tibber, Awattar, Ostrom, Octopus for current tariff and contribution payload.
- **Backend configuration:** Backend URL, API key, contribution opt-in.

### Technical Requirements

- **Platform:** Home Assistant custom integration (Python).
- **Data sources:** Recorder (usage); SMARD API (historic prices, base `https://www.smard.de/app`, filter/region per OpenAPI).
- **Region:** PLZ/region mapping to SMARD region (e.g. DE-LU, AT); start with regions SMARD supports.
- **Attribution:** SMARD data is CC BY 4.0; credit in integration docs and/or UI.

## Out of Scope (v1)

- Opt-in contribution (PLZ + price to backend).
- Integration detection (Tibber, Awattar, Ostrom, Octopus).
- Backend configuration and any server communication.

## Additional Context

None specified.

---

*Generated with Clavix Planning Mode*  
*Generated: 2025-03-07*
