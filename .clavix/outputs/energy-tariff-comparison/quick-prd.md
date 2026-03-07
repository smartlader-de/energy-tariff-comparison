# Energy Tariff Comparison - Quick PRD

Build a Home Assistant custom integration that backtests the user’s actual usage (from the recorder) against historic SMARD day-ahead prices over a user-chosen interval (e.g. last 7/30/90 days or custom), so users can see if a dynamic tariff or switching would have saved money. v1 must include: (1) backtest with user-chosen interval using recorder + SMARD API (no API key; polite caching), and (2) sensors for automation plus a dedicated UI for backtest results and comparison. Minimal config: PLZ/region for SMARD mapping, interval selection, and choice of recorder/energy entity. Usage never leaves the device.

Tech: Python custom integration; Recorder for usage; SMARD API for historic prices; PLZ/region mapping to SMARD (e.g. DE-LU, AT). SMARD attribution (CC BY 4.0) in docs/UI.

Out of scope for v1: opt-in contribution (PLZ + price to backend), integration detection (Tibber, Awattar, etc.), and backend configuration. Those are planned for later versions.

---

*Generated with Clavix Planning Mode*  
*Generated: 2025-03-07*
