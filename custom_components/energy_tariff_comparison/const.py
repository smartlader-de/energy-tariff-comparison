"""Constants for energy_tariff_comparison."""

from logging import Logger, getLogger

LOGGER: Logger = getLogger(__package__)

DOMAIN = "energy_tariff_comparison"
ATTRIBUTION = "Data provided by SMARD (Bundesnetzagentur), CC BY 4.0"

# Config keys
CONF_PLZ = "plz"
CONF_INTERVAL_DAYS = "interval_days"
CONF_CUSTOM_START = "custom_start"
CONF_CUSTOM_END = "custom_end"
CONF_ENERGY_ENTITY_ID = "energy_entity_id"
CONF_USE_ENERGY_DASHBOARD = "use_energy_dashboard"

# v2: Backend and contribution (optional)
CONF_BACKEND_URL = "backend_url"
CONF_BACKEND_API_KEY = "backend_api_key"
CONF_CONTRIBUTION_OPT_IN = "contribution_opt_in"

# Backtest interval presets (days)
INTERVAL_PRESETS = (7, 30, 90)
