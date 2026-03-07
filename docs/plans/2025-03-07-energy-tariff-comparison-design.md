# Energy Tariff Comparison – Design

**Date:** 2025-03-07  
**Status:** Design validated

## 1. Purpose and scope

- **Backtest:** Answer “Would a dynamic (spot) tariff have been cheaper for me?” and “Would switching providers have made sense?” using the user’s **actual usage** from Home Assistant’s recorder and **historic tariff/spot prices**.
- **Same-supplier and cross-supplier:** Compare different tariffs (e.g. dynamic vs fixed) and, where data exists, different providers.
- **Privacy:** Usage never leaves the home. Optional contribution sends only **current price + PLZ** (postal code) to a backend the user/project controls.
- **Output:** Sensors (for automation) and a dedicated UI for backtest results and comparison.

## 2. Architecture and components

- **Single integration** (e.g. `energy_tariff_comparison`). No second custom component.
- **Config flow:** Optional backend URL, optional API key, opt-in contribution, **PLZ**, and **backtest interval** (see below).
- **Coordinators:**
  - **Tariff coordinator:** Fetches historic prices from **SMARD** (and later optionally aggregated data from backend). Caches by region and time range.
  - **Usage coordinator:** Reads usage from the **Home Assistant recorder** for the chosen backtest interval (no usage data is ever sent off-device).
  - **Integration detection:** Detects Tibber, Awattar, Ostrom, Octopus (and similar) and reads current price/tariff from their entities for “current tariff” and for the contribution payload.
- **Backtest engine:** Takes (usage time series, price time series) and computes cost per scenario. Runs when the user opens the UI or when the selected interval/region changes. All processing local.
- **Sensors:** Expose backtest results (e.g. “savings vs fixed”, “best tariff in period”), contribution status; usable in dashboards and automations.
- **UI:** Dedicated panel/cards for backtest results (e.g. “Last 30 days: dynamic would have saved X%”), comparison, and contribution opt-in/status.
- **Backend client:** If configured and opted in, POST current price + PLZ to the backend (ack-only for now). Later: optional GET of aggregated prices by region.

## 3. Data sources

### 3.1 Usage (local only)

- **Recorder:** Use Home Assistant’s recorder for energy/usage history. User selects which entity(ies) represent consumption (e.g. energy dashboard source or a specific sensor). Only this local history is used for the backtest; no usage is ever sent out.

### 3.2 Historic prices for backtest

- **SMARD (primary):** [Bundesnetzagentur SMARD](https://www.smard.de/) via the public API ([smard.api.bund.dev](https://smard.api.bund.dev/), base `https://www.smard.de/app`).
  - **No API key**, no documented rate limits; use polite caching and batching.
  - Day-ahead market prices: filter `4169` (DE-LU), `4170` (AT), `252`/`253` (DK1/DK2), etc. Region and resolution (e.g. `hour`) as per OpenAPI.
  - **Attribution:** SMARD data is CC BY 4.0; credit in integration docs and/or UI.
- **Region mapping:** User’s **PLZ** (and/or country) maps to the SMARD region/filter used for the backtest (e.g. DE-LU, AT).

### 3.3 User-selectable backtest interval

- User **chooses the backtest interval** in config or in the UI:
  - **Presets:** e.g. “Last 7 days”, “Last 30 days”, “Last 90 days”.
  - **Custom:** Optional start and end date (within recorder and SMARD data availability).
- Backtest runs over that interval only. Recorder usage and SMARD prices are aligned by time (hourly or quarter-hourly as available); no usage or prices leave the device except optional contribution (current price + PLZ).

### 3.4 Current tariff and contribution

- **Detected integrations:** Tibber, Awattar, Ostrom, Octopus, etc. If present, read current price (and optionally tariff name) from their entities. Used for “current tariff” display and for the contribution payload.
- **Contribution (opt-in):** If backend URL is set and user opts in, the integration sends only **current price + PLZ** to the user’s backend. Backend responds with ack only in the first phase; later it may return aggregated prices by region.

## 4. Backend API (minimal sketch)

- **Contribute (phase 1):**  
  `POST /v1/contribute` (or similar)  
  Body: e.g. `{ "plz": "10115", "price_now": 0.24, "currency": "EUR", "source": "tibber" }`  
  Response: `200 OK` or `201 Created`; body optional (e.g. `{ "received": true }`).
- **Aggregated (phase 2):**  
  `GET /v1/aggregated?region=DE-LU&from=...&to=...`  
  Response: time series of aggregated/average prices for the region and interval. Integration uses this only when implemented; no dependency in phase 1.

## 5. Sensors and UI

- **Sensors:** e.g. backtest savings amount/percent, “best tariff” in period, contribution status (on/off, last success). Exposed so dashboards and automations can use them.
- **UI:**
  - Backtest result for the **selected interval**: e.g. “With your usage, a dynamic tariff would have cost X vs your current Y (Z% difference).”
  - Option to change interval (presets + custom) and re-run.
  - Indication of data sources (recorder, SMARD, detected integrations).
  - Contribution opt-in and status when backend is configured.

## 6. Error handling and testing

- **Recorder:** Handle missing or sparse data for the chosen interval; show clear message if range is not covered.
- **SMARD:** Handle HTTP errors and empty series; cache to avoid repeated requests; respect “no key, be polite” usage.
- **Backend:** Treat contribution as best-effort; do not block backtest or UI on backend failure.
- **Testing:** Unit tests for backtest engine (given usage + price series, correct cost); integration tests with mocked recorder and SMARD responses; optional mock backend for contribute flow.

## 7. Out of scope for this design

- Exact UI mockups and copy.
- Full backend implementation (only API contract and behaviour are specified).
- Mapping table PLZ → SMARD region (to be implemented; may start with DE/AT/LU and expand).

---

**Summary:** Single HA integration; recorder for usage and **user-chosen interval**; **SMARD** for historic prices (no API key, polite usage); optional backend for contribution (current price + PLZ only) and later aggregated data; sensors + UI for backtest and comparison.
