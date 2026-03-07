# Implementation Plan

**Project**: energy-tariff-comparison  
**Generated**: 2025-03-07  
**Updated**: 2025-03-07 (context refresh + Phase 9 deferred)

## Technical Context & Standards

- **Architecture**: Home Assistant custom integration (single component, coordinator + platforms)
- **Framework**: Home Assistant 2025.x, Python 3.x
- **Patterns**: Config flow → ConfigEntry + runtime data (data.py) → DataUpdateCoordinator → platform (sensor); API client in separate module (aiohttp); optional Energy Dashboard source via `energy.data.async_get_manager`
- **Usage sources**: (1) Single entity via `recorder_usage.async_get_usage_series` (history); (2) Energy Dashboard grid via `energy_dashboard.async_get_grid_consumption_statistic_ids` + `recorder_usage.async_get_usage_series_from_statistics` (recorder statistics_during_period)
- **Conventions**: `custom_components/energy_tariff_comparison/`; Voluptuous + selector in config_flow; CoordinatorEntity for sensors; const.py for DOMAIN, CONF_*, INTERVAL_PRESETS
- **Existing layout**: `__init__.py`, `config_flow.py`, `coordinator.py`, `data.py`, `const.py`, `entity.py`, `sensor.py`, `recorder_usage.py`, `backtest.py`, `smard.py`, `energy_dashboard.py`, `api.py`, `manifest.json`, `translations/en.json`; optional `binary_sensor.py`, `switch.py` (not in PLATFORMS)

---

## Phase 1: Rename blueprint to energy_tariff_comparison

- [x] **Rename integration folder and domain** (ref: Technical Requirements)
  Task ID: phase-1-rename-01
  > **Implementation**: Rename `custom_components/integration_blueprint/` to `custom_components/energy_tariff_comparison/`. Update every file in that folder: replace string `integration_blueprint` with `energy_tariff_comparison`, `Integration Blueprint` / `Integration blueprint` with `Energy Tariff Comparison`, `Blueprint` (when meaning the product) with `Energy Tariff Comparison`, and class/module names `Blueprint*` / `IntegrationBlueprint*` with `EnergyTariffComparison*` (or `Etc*` where appropriate).
  > **Details**: Start with `const.py` (DOMAIN), `manifest.json` (domain, name), `data.py` (type alias, class names), `__init__.py` (imports, PLATFORMS), `config_flow.py` (handler class name), `coordinator.py` (coordinator class name), `entity.py` (entity base class name), `sensor.py` (sensor class name), `api.py` (client class and exception names). Update `hacs.json` and `.github` workflows if they reference the domain. Do not change binary_sensor/switch logic yet; they can stay stubbed or be removed from PLATFORMS in a later task.

- [x] **Drop v1-irrelevant platforms and update PLATFORMS** (ref: Must-Have Features v1)
  Task ID: phase-1-rename-02
  > **Implementation**: Edit `custom_components/energy_tariff_comparison/__init__.py`. Set `PLATFORMS = [Platform.SENSOR]` only (remove BINARY_SENSOR and SWITCH for v1). Ensure `async_setup_entry` and `async_unload_entry` only forward SENSOR.
  > **Details**: Optional: move or delete `binary_sensor.py` and `switch.py` so they are not loaded; or keep files but do not register them. Prefer removing from PLATFORMS and leaving files in place for possible later use.

---

## Phase 2: Config flow and data model (v1)

- [x] **Add v1 constants and config keys** (ref: Minimal config for v1)
  Task ID: phase-2-config-01
  > **Implementation**: Edit `custom_components/energy_tariff_comparison/const.py`. Add `CONF_PLZ`, `CONF_INTERVAL_DAYS`, `CONF_CUSTOM_START`, `CONF_CUSTOM_END`, `CONF_ENERGY_ENTITY_ID`. Add `ATTRIBUTION` for SMARD (e.g. "Data provided by SMARD (Bundesnetzagentur), CC BY 4.0"). Add `INTERVAL_PRESETS = (7, 30, 90)` or a list of preset labels/values for the schema.
  > **Details**: Keep `LOGGER` and `DOMAIN`. Remove or replace old ATTRIBUTION with SMARD text.

- [x] **Rewrite config flow for PLZ, interval, and energy entity** (ref: Must-Have 1, Minimal config)
  Task ID: phase-2-config-02
  > **Implementation**: Edit `custom_components/energy_tariff_comparison/config_flow.py`. Replace username/password schema with: required `CONF_PLZ` (text), required `CONF_INTERVAL_DAYS` (select: 7, 30, 90 days), optional `CONF_CUSTOM_START` and `CONF_CUSTOM_END` (date selectors, shown when "custom" is selected if you add a custom option), required `CONF_ENERGY_ENTITY_ID` (entity selector restricted to sensor entities with device_class energy or state_class measurement, or use entity selector for sensor domain). Remove credential validation; use `async_create_entry` with the new data. Set `unique_id` to a fixed value (e.g. `"energy_tariff_comparison"`) so only one config entry is allowed.
  > **Details**: Use `selector.EntitySelector` (and optionally `selector.EntityFilterSelector`) for the energy entity. If you do not implement custom date range in v1, use only preset 7/30/90 and omit custom start/end.

- [x] **Update data.py for v1 config and runtime data** (ref: Architecture)
  Task ID: phase-2-config-03
  > **Implementation**: Edit `custom_components/energy_tariff_comparison/data.py`. Change `IntegrationBlueprintData` (or renamed type) to hold: coordinator (EnergyTariffComparisonCoordinator), optional smard_client (or keep client inside coordinator). Remove username/password and API client from data if no longer used. ConfigEntry type alias should reflect entry.data containing CONF_PLZ, CONF_INTERVAL_DAYS, CONF_ENERGY_ENTITY_ID, and optionally CONF_CUSTOM_START/CONF_CUSTOM_END.
  > **Details**: Ensure `entry.runtime_data` is set in `__init__.py` with the new structure (coordinator, and whatever the coordinator needs to access config).

---

## Phase 3: SMARD API client

- [x] **Implement SMARD client module** (ref: Technical Requirements, Data sources)
  Task ID: phase-3-smard-01
  > **Implementation**: Create or replace `custom_components/energy_tariff_comparison/smard.py`. Implement a class (e.g. `SmardClient`) with `async_get_indices(filter_id, region, resolution)` calling `GET https://www.smard.de/app/chart_data/{filter}/{region}/index_{resolution}.json` and returning list of timestamps; and `async_get_timeseries(filter_id, region, resolution, timestamp)` calling `GET .../chart_data/{filter}/{region}/{filter}_{region}_{resolution}_{timestamp}.json` and returning list of [timestamp_ms, value]. Use aiohttp session (injected), timeout ~10s, no API key. Map PLZ to (filter_id, region): start with a simple mapping (e.g. German PLZ prefix or country → filter 4169, region "DE-LU"); document that AT, CH, etc. can be added later. Add minimal error handling (HTTP errors, empty response).
  > **Details**: Filter 4169 = Marktpreis DE-LU, resolution "hour". Cache indices and series in memory per (region, resolution, timestamp) to avoid repeated requests within the same update cycle. Do not add backend/contribution logic (out of scope v1).

- [x] **Add PLZ/region mapping constant or helper** (ref: Region mapping)
  Task ID: phase-3-smard-02
  > **Implementation**: In `const.py` or `smard.py`, add a mapping from user-input region or PLZ to SMARD (filter_id, region). For v1, support at least DE-LU (filter 4169, region "DE-LU"). Provide a function like `get_smard_region_for_plz(plz: str) -> tuple[int, str]` or use a fixed default for v1 (e.g. always 4169, "DE-LU") and document extension point.
  > **Details**: PRD says "PLZ/region mapping to SMARD (e.g. DE-LU, AT)"; start with one region to ship, then expand.

---

## Phase 4: Recorder usage fetcher

- [x] **Implement recorder usage fetcher** (ref: Backtest with user-chosen interval)
  Task ID: phase-4-recorder-01
  > **Implementation**: Create `custom_components/energy_tariff_comparison/recorder_usage.py`. Implement an async function or small class that, given `hass`, `entity_id`, and `start`, `end` datetimes, returns usage over that interval in a form suitable for the backtest (e.g. list of (datetime, kWh) per hour). Use Home Assistant recorder/history APIs: e.g. `recorder.get_instance(hass)` and statistics or history API to get state changes for the entity; compute deltas per hour (or use statistics if the entity has state_class measurement and last_reset or is a monotonic counter). Prefer `homeassistant.components.recorder` and documented history/statistics helpers so that the integration works with HA's recorder.
  > **Details**: Handle missing or sparse data (e.g. return partial list or raise a clear error so coordinator can set a user-visible state). Align timezone with SMARD (e.g. UTC or Europe/Berlin as per SMARD series).

---

## Phase 5: Backtest engine

- [x] **Implement backtest logic module** (ref: Backtest with user-chosen interval)
  Task ID: phase-5-backtest-01
  > **Implementation**: Create `custom_components/energy_tariff_comparison/backtest.py`. Implement a pure function or class that takes: `usage_series: list[tuple[datetime, float]]` (timestamp, kWh) and `price_series: list[tuple[datetime, float]]` (timestamp, price per kWh or per MWh—document unit). Align series by hour (or by SMARD period); for each period compute cost = usage_kwh * price_per_kwh; sum total cost. Return a small dataclass or dict with e.g. `total_cost`, `total_kwh`, `period_count`. No I/O; timezone handling must be consistent (e.g. both series in same timezone).
  > **Details**: SMARD prices are typically EUR/MWh; convert to EUR/kWh (divide by 1000) before multiplying by kWh. Handle mismatched lengths (e.g. interpolate or only use overlapping timestamps).

---

## Phase 6: Coordinator orchestration

- [x] **Implement coordinator to run backtest** (ref: Architecture, Must-Have 1)
  Task ID: phase-6-coordinator-01
  > **Implementation**: Edit `custom_components/energy_tariff_comparison/coordinator.py`. Replace or refactor the coordinator so that `_async_update_data` (1) reads config (PLZ, interval presets or custom start/end, energy_entity_id), (2) resolves interval to start/end datetimes, (3) calls recorder_usage to get usage series, (4) calls SMARD client to get price series for that range (using indices then one or more timeseries requests, then flatten), (5) runs backtest with usage and price series, (6) returns a dict with e.g. `backtest_total_cost`, `backtest_total_kwh`, `backtest_interval_start`, `backtest_interval_end`, `backtest_error` (optional, for user-visible message). Inject SMARD client and hass into coordinator; get config from `config_entry.data`.
  > **Details**: Remove dependency on old API client (username/password). Use DataUpdateCoordinator update_interval (e.g. 1 hour or more) to avoid hammering SMARD; on-demand refresh will be triggered by a service in Phase 8. Handle recorder or SMARD failures by returning partial data or setting backtest_error in the returned dict so sensors can show "unavailable" or a message.

- [x] **Wire coordinator and SMARD in __init__.py** (ref: Architecture)
  Task ID: phase-6-coordinator-02
  > **Implementation**: Edit `custom_components/energy_tariff_comparison/__init__.py`. Instantiate SmardClient (with async_get_clientsession(hass)) and pass it into the coordinator; set entry.runtime_data to the new data structure (coordinator only, or coordinator + client). Remove old API client and credential passing. Ensure coordinator.async_config_entry_first_refresh() is still called and PLATFORMS are forwarded.
  > **Details**: Ensure config_entry is available to coordinator for CONF_PLZ, CONF_ENERGY_ENTITY_ID, CONF_INTERVAL_DAYS, etc.

---

## Phase 7: Sensors (v1)

- [x] **Expose backtest result sensors** (ref: Must-Have 2 – Sensors)
  Task ID: phase-7-sensors-01
  > **Implementation**: Edit `custom_components/energy_tariff_comparison/sensor.py`. Replace placeholder entity descriptions with sensors for: backtest total cost (currency), backtest total usage (energy kWh), backtest interval start/end (timestamp or date), and optionally backtest_error (message). Read values from `coordinator.data` (the dict returned by coordinator). Use appropriate device_class and state_class (e.g. monetary for cost, energy for kWh). Update entity base class to use the renamed coordinator and const.ATTRIBUTION (SMARD).
  > **Details**: Follow existing pattern: SensorEntityDescription with key, name, icon; async_setup_entry adds one entity per description; native_value and extra_state_attributes from coordinator.data. If coordinator.data is None or has backtest_error, set state to "unavailable" or show the error in attributes.

- [x] **Update entity base and translations** (ref: Must-Have 2)
  Task ID: phase-7-sensors-02
  > **Implementation**: Edit `custom_components/energy_tariff_comparison/entity.py` to use the new coordinator type and const.ATTRIBUTION. Edit `custom_components/energy_tariff_comparison/translations/en.json` to add translation keys for config flow (PLZ, interval, energy entity) and any sensor names/errors used in the UI.
  > **Details**: Ensure device_info and unique_id still work (e.g. unique_id = f"{coordinator.config_entry.entry_id}_{entity_description.key}" for multiple sensors).

---

## Phase 8: Service and UI documentation

- [x] **Add run_backtest service and optional re-run** (ref: Must-Have 2 – User can change interval and re-run)
  Task ID: phase-8-ui-01
  > **Implementation**: Register a service (e.g. `energy_tariff_comparison.run_backtest`) in `__init__.py` or a new `services.py` that triggers the coordinator's `async_request_refresh()` for the single config entry. Optionally allow service data to override interval (only if you support custom start/end in config). Document in translations or README how to call the service (e.g. from a script or button).
  > **Details**: Use `hass.services.async_register(DOMAIN, "run_backtest", ...)`. Handler should get the config entry and call `coordinator.async_request_refresh()`.

- [x] **Document dedicated UI (Lovelace card)** (ref: Must-Have 2 – dedicated UI)
  Task ID: phase-8-ui-02
  > **Implementation**: Add to integration documentation (e.g. README or docs in the repo) a "Recommended dashboard" section: YAML or UI config for a Lovelace card that shows the backtest sensors (entity card or markdown with entity states) and a button or script that calls `energy_tariff_comparison.run_backtest`. If the project has a `info.md` or HACS info, mention that users can add this card to their dashboard to see backtest results and re-run without opening config.
  > **Details**: Do not implement a custom frontend panel unless specified; v1 "dedicated UI" is satisfied by sensors + service + documented card. Include SMARD attribution (CC BY 4.0) in the docs or in the card copy.

---

## Phase 9: Deferred (v2) – Opt-in contribution & integration detection

*Ref: PRD "Deferred to Later Versions"; design doc §3.4, §4.*

- [x] **Add backend and contribution config keys** (ref: Deferred – Backend configuration)
  Task ID: phase-9-v2-01
  > **Implementation**: Edit `custom_components/energy_tariff_comparison/const.py`. Add `CONF_BACKEND_URL`, `CONF_BACKEND_API_KEY`, `CONF_CONTRIBUTION_OPT_IN`. Add default/placeholder values if needed.
  > **Details**: Keep v1 config keys unchanged. Do not add validation or UI yet; only constants.

- [x] **Extend config flow for backend and opt-in** (ref: Deferred – Backend configuration, Opt-in contribution)
  Task ID: phase-9-v2-02
  > **Implementation**: Edit `custom_components/energy_tariff_comparison/config_flow.py`. Add optional steps or fields: backend URL (text, optional), API key (password, optional), contribution opt-in (boolean, default False). Store in entry.data. Ensure reconfig/options flow can update these without breaking existing entries (defaults for missing keys).
  > **Details**: Use `selector.TextSelector` for URL; use `selector.BooleanSelector` for opt-in. Validation: if contribution opt-in is True, backend URL should be required or show a warning.

- [x] **Implement backend API client for contribute** (ref: Deferred – Opt-in contribution)
  Task ID: phase-9-v2-03
  > **Implementation**: Create or extend `custom_components/energy_tariff_comparison/api.py` (or a new `backend_client.py`). Implement async function or class that POSTs to a configurable URL (e.g. `POST /v1/contribute`) with body `{ "plz": "<CONF_PLZ>", "price_now": <float>, "currency": "EUR", "source": "<detected or manual>" }`. Use aiohttp from `async_get_clientsession(hass)`. Accept optional API key header. No retry logic required for v2; log failures. Do not block coordinator or sensors on backend availability.
  > **Details**: Signature e.g. `async def submit_contribution(hass, backend_url: str, plz: str, price_now: float, api_key: str | None = None) -> bool`. Return True on 2xx, False otherwise. Document expected backend contract in docstring or README.

- [x] **Detect current price from Tibber/Awattar/Ostrom/Octopus** (ref: Deferred – Integration detection)
  Task ID: phase-9-v2-04
  > **Implementation**: Create `custom_components/energy_tariff_comparison/current_tariff.py` (or equivalent). Implement logic to discover loaded integrations (e.g. `hass.config_entries.async_entries("tibber")`) and, for each known domain (tibber, awattar, ostrom, octopus), find an entity that provides current electricity price (state in EUR/kWh or similar). Use entity registry or known entity_id patterns per integration; prefer documented entity IDs from HA integration docs. Return structured data e.g. `{ "price": float, "source": str, "entity_id": str | None }` or None if none found.
  > **Details**: Do not depend on internal component APIs; use only public HA APIs (state, entity registry). If multiple integrations present, prefer one (e.g. first configured) or expose all for UI to choose. This data will feed "current tariff" display and contribution payload.

- [x] **Wire contribution into coordinator or periodic job** (ref: Deferred – Opt-in contribution)
  Task ID: phase-9-v2-05
  > **Implementation**: Edit `custom_components/energy_tariff_comparison/coordinator.py` or `__init__.py`. When contribution is opted in and backend URL is set: after coordinator refresh (or on a separate timer), read current price (from current_tariff module or sensor), then call backend client to submit PLZ + price. Do not send usage. Store last contribution result (success/failure, timestamp) in coordinator data or a small state so a sensor can expose "contribution status" if required by PRD.
  > **Details**: Keep contribution best-effort; never block backtest or raise to user unless PRD specifies. Consider rate limiting (e.g. once per hour) to avoid hammering backend.

- [x] **Add contribution status sensor and UI copy** (ref: Design doc – Sensors and UI)
  Task ID: phase-9-v2-06
  > **Implementation**: Edit `custom_components/energy_tariff_comparison/sensor.py`. Add optional sensor for contribution status (e.g. "last success", "last failure", "opted out"). Edit `translations/en.json` and README to document contribution feature and how to enable/disable it.
  > **Details**: Only add this sensor if PRD/design explicitly requires it for v2; otherwise defer to a later phase.

---

*Generated by Clavix /clavix-plan*
