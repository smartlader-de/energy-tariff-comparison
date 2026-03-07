# Tibber integration analysis for Energy Tariff Comparison v2

**Purpose:** Understand what the [Home Assistant Tibber integration](https://github.com/home-assistant/core/tree/dev/homeassistant/components/tibber) exposes and how data is stored in HA, so we can correctly export/use it in the energy-tariff-comparison v2 (usage source for backtest).

---

## 1. What Tibber exposes

The Tibber component uses **OAuth2** (Data API scopes) and two data sources:

- **GraphQL API** (legacy): homes, subscriptions, hourly consumption/production, prices, real-time Pulse.
- **Data API** (`client.data_api`): devices (chargers, energy systems, inverters, thermostats, vehicles, etc.) with many sensors.

### 1.1 Platforms and entities

| Platform   | Source        | What’s exposed |
|-----------|----------------|----------------|
| **Sensor** | GraphQL        | Per **home**: electricity price (with attributes: min/avg/max price, grid company, estimated annual consumption), `month_cost`, `month_cons`, `peak_hour`, `peak_hour_time`. Real-time **Pulse** (if `has_real_time_consumption`): power, min/max/average power, accumulated consumption/production (current hour and total), cost, reward, voltages/currents L1–L3, signal strength, power factor. |
| **Sensor** | Data API       | Per **device**: 50+ sensor types – e.g. `cellular.rssi`, `storage.stateOfCharge`, `powerFlow.battery.power`, `powerFlow.grid.power`, `powerFlow.load.power`, `energyFlow.hour.grid.imported` / `.exported`, `energyFlow.hour.load.consumed`, many battery/grid/load energy flows (hour and month), charging current, thermostat temps, etc. |
| **Binary sensor** | Data API | Per device: `connector.status`, `charging.status`, `onOff`, `isOnline`. |
| **Notify** | –              | Tibber push notifications. |

Important for **usage (kWh)** and **cost**:

- **GraphQL (per home):**
  - **Hourly consumption/production** are fetched by `TibberDataCoordinator` (legacy; note: the current dev branch uses `TibberDataAPICoordinator` for device list, but the **statistics** insertion in `coordinator.py` still references the legacy `TibberDataCoordinator` pattern with `home.hourly_consumption_data` / `home.hourly_production_data` and `home.get_historic_data()`). So in code, **consumption/production/cost statistics** are still derived from the **home** object (GraphQL).
  - Real-time Pulse sensors: `accumulatedConsumption`, `accumulatedProduction`, `lastMeterConsumption`, `lastMeterProduction`, `accumulatedCost`, `accumulatedReward` (these are **state** of sensor entities).
- **Data API (per device):**
  - Energy flows like `energyFlow.hour.grid.imported`, `energyFlow.hour.grid.exported`, `energyFlow.hour.load.consumed`, etc. (sensor **state**).

So Tibber exposes both **sensor entities** (state) and **statistics** (see below).

### 1.2 Statistics written by Tibber (recorder)

The Tibber coordinator (`coordinator.py`) inserts **external statistics** via `async_add_external_statistics`. For each **home** (GraphQL):

- **Statistic IDs** (pattern `tibber:energy_<type>_<home_id_no_dash>`):
  - `tibber:energy_consumption_<home_id>` – hourly consumption (kWh), `has_sum=True`, unit `kWh`.
  - `tibber:energy_totalcost_<home_id>` – hourly cost, `has_sum=True`, unit = home currency (e.g. EUR).
  - If production data exists:
    - `tibber:energy_production_<home_id>` – hourly production (kWh).
    - `tibber:energy_profit_<home_id>` – hourly profit (currency).

Data source: `home.hourly_consumption_data` / `home.hourly_production_data` (last 30 days) or `home.get_historic_data(5*365*24, production=...)` for initial backfill. Each statistic stores **hourly** points with `state`, `sum`, and `start` time.

So: **Tibber stores long-term usage and cost in the recorder’s statistics table**, not only in sensor state history.

---

## 2. How Tibber data is stored in Home Assistant

| Data kind | Where it’s stored | How to read it |
|-----------|-------------------|----------------|
| **Hourly consumption/cost (per home)** | Recorder **statistics** (`statistics` table) | `statistics_during_period()` with `statistic_id` like `tibber:energy_consumption_<home_id>`, `tibber:energy_totalcost_<home_id>`. Use `sum` for cumulative or delta between consecutive hours for hourly kWh/cost. |
| **Real-time and monthly sensors (per home)** | Recorder **state history** (sensor state changes) | `history.get_significant_states()` with `entity_id` of the Tibber sensor (e.g. electricity price, month_cons, or Pulse sensors). |
| **Data API device sensors** | Recorder **state history** | Same: `entity_id` + `history.get_significant_states()`. |

So we have two ways to get “usage” for backtest:

1. **By entity (current v1 approach):** Pick a Tibber **sensor** entity; use `history.get_significant_states()` and derive hourly deltas from cumulative state (as in `recorder_usage.async_get_usage_series`). Good for Pulse meters (`accumulatedConsumption` / `lastMeterConsumption`) or any cumulative energy sensor.
2. **By statistic_id (Tibber-native):** Use Tibber’s **statistics** for consumption and cost. Query `statistics_during_period(..., statistic_ids=[statistic_id], period="hour")` and use the `sum` (or deltas) for kWh and cost. This matches how Tibber itself stores data and avoids depending on sensor update frequency.

---

## 3. Recommendations for v2 export / usage source

- **Keep entity-based usage (current):**  
  Continue to support selecting an **energy entity** and using `async_get_usage_series` (state history). This works for Tibber Pulse sensors (e.g. `sensor.<home_name>_accumulated_consumption` or `last_meter_consumption`) and for any other integration’s cumulative energy sensor.

- **Add optional statistic_id-based usage (v2):**  
  Allow the user to choose a **statistic** as the usage (and optionally cost) source. For Tibber:
  - **Consumption:** `tibber:energy_consumption_<home_id>` (strip dashes from `home_id` in the ID).
  - **Cost (if needed for “current tariff” or comparison):** `tibber:energy_totalcost_<home_id>`.
  - Implementation: in `recorder_usage` (or a small helper), if config stores a `statistic_id`, call `statistics_during_period` and convert to the same `list[tuple[datetime, float]]` format (hourly kWh or hourly cost) so the rest of the backtest pipeline stays unchanged.

- **Config flow / UI:**  
  - Entity selector: restrict to `sensor` domain; optionally filter by `device_class=energy` or by integration `tibber` so Tibber sensors are easy to find.  
  - If we add statistic_id: use the **statistics** registry to list available statistics (e.g. filter by `source=tibber` and name/ID containing “consumption” / “totalcost”). Allow user to pick “Tibber home consumption (statistics)” vs “Sensor entity (state history)”.

- **Which Tibber entities are good for “usage” today (entity-based):**  
  - Real-time: `sensor.<name>_accumulated_consumption`, `sensor.<name>_last_meter_consumption` (Pulse).  
  - Data API: e.g. `energyFlow.hour.grid.imported` or `energyFlow.hour.load.consumed` (if that’s what the user wants to compare).  
  Document in our integration that Tibber users can pick either a Tibber consumption sensor or (in v2) the Tibber consumption statistic.

- **Cost for “current tariff” / contribution:**  
  Read from Tibber’s **electricity price** sensor (state) and/or from attributes. Cost series for backtest can come from Tibber’s **statistics** (`tibber:energy_totalcost_*`) if we add statistic_id support, or from the same entity-based logic if the user selects a cost sensor.

---

## 4. Summary table (Tibber → HA storage)

| Tibber data | HA storage | Identifier | Use in v2 |
|-------------|------------|------------|-----------|
| Hourly consumption (per home) | Statistics | `tibber:energy_consumption_<home_id>` | Optional statistic-based usage source. |
| Hourly cost (per home) | Statistics | `tibber:energy_totalcost_<home_id>` | Optional cost series or “current tariff” source. |
| Hourly production/profit | Statistics | `tibber:energy_production_*`, `tibber:energy_profit_*` | Optional for solar/export comparisons. |
| Real-time power/energy (Pulse) | State history | Entity IDs of Tibber sensors | Entity-based usage (current). |
| Data API device sensors | State history | Entity IDs of Tibber Data API sensors | Entity-based usage (current). |
| Current price | State + attributes | Electricity price sensor entity | Current tariff and contribution. |

This gives a clear picture of what Tibber exposes and how to use it for v2: keep entity-based usage, add optional statistic_id-based usage (and cost) using Tibber’s recorder statistics, and document recommended Tibber entities and statistic IDs for the backtest.
