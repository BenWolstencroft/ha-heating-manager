"""Constants for the Heating Manager integration."""

DOMAIN = "heating_manager"

# Config keys
CONF_BOILER_ENTITY = "boiler_entity"
CONF_BOILER_MODE = "boiler_mode"
CONF_MANUAL_ON_TEMPERATURE = "manual_on_temperature"
CONF_MANUAL_OFF_TEMPERATURE = "manual_off_temperature"
CONF_CHECK_VALVE_STATE = "check_valve_state"
CONF_IGNORE_HVAC_ACTION = "ignore_hvac_action"
CONF_IGNORE_ABOVE_TARGET = "ignore_above_target"
CONF_MIN_VALVE_POSITION_THRESHOLD = "min_valve_position_threshold"
CONF_MIN_TRVS_HEATING = "min_trvs_heating"
CONF_USE_DYNAMIC_TEMPERATURE = "use_dynamic_temperature"
CONF_POLLING_INTERVAL = "polling_interval"
CONF_TRV_CONFIG = "trv_config"

# TRV pairing config keys
CONF_TRV_ENTITY = "trv_entity"
CONF_TEMPERATURE_SENSOR = "temperature_sensor"
CONF_HUMIDITY_SENSOR = "humidity_sensor"
CONF_FEED_EXTERNAL_TEMP = "feed_external_temp"

# Boiler modes
BOILER_MODE_THERMOSTAT = "thermostat"
BOILER_MODE_TOGGLE = "toggle"

# Defaults
DEFAULT_MANUAL_ON_TEMPERATURE = 21
DEFAULT_MANUAL_OFF_TEMPERATURE = 14
DEFAULT_POLLING_INTERVAL = 300
DEFAULT_MIN_VALVE_POSITION_THRESHOLD = 0
DEFAULT_MIN_TRVS_HEATING = 1
