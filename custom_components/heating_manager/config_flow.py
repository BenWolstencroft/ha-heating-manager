"""Config flow for Heating Manager integration."""
from __future__ import annotations

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.components.climate import DOMAIN as CLIMATE_DOMAIN
from homeassistant.components.sensor import DOMAIN as SENSOR_DOMAIN
from homeassistant.const import CONF_ENTITY_ID
from homeassistant.helpers import selector

from .const import (
    BOILER_MODE_THERMOSTAT,
    BOILER_MODE_TOGGLE,
    CONF_BOILER_ENTITY,
    CONF_BOILER_MODE,
    CONF_CHECK_VALVE_STATE,
    CONF_FEED_EXTERNAL_TEMP,
    CONF_HUMIDITY_SENSOR,
    CONF_IGNORE_ABOVE_TARGET,
    CONF_IGNORE_HVAC_ACTION,
    CONF_MANUAL_OFF_TEMPERATURE,
    CONF_MANUAL_ON_TEMPERATURE,
    CONF_MIN_TRVS_HEATING,
    CONF_MIN_VALVE_POSITION_THRESHOLD,
    CONF_POLLING_INTERVAL,
    CONF_TEMPERATURE_SENSOR,
    CONF_TRV_CONFIG,
    CONF_TRV_ENTITY,
    CONF_USE_DYNAMIC_TEMPERATURE,
    DEFAULT_MANUAL_OFF_TEMPERATURE,
    DEFAULT_MANUAL_ON_TEMPERATURE,
    DEFAULT_MIN_TRVS_HEATING,
    DEFAULT_MIN_VALVE_POSITION_THRESHOLD,
    DEFAULT_POLLING_INTERVAL,
    DOMAIN,
)


class HeatingManagerConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Heating Manager."""

    VERSION = 1

    @staticmethod
    def async_get_options_flow(
        config_entry: config_entries.ConfigEntry,
    ) -> config_entries.OptionsFlow:
        """Get the options flow handler."""
        return HeatingManagerOptionsFlow(config_entry)

    async def async_step_user(self, user_input=None):
        """Handle the initial setup step."""
        # Only allow a single instance
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()

        if user_input is not None:
            return self.async_create_entry(
                title="Heating Manager",
                data={},
                options={
                    CONF_BOILER_ENTITY: user_input[CONF_BOILER_ENTITY],
                    CONF_BOILER_MODE: user_input[CONF_BOILER_MODE],
                    CONF_MANUAL_ON_TEMPERATURE: user_input[CONF_MANUAL_ON_TEMPERATURE],
                    CONF_MANUAL_OFF_TEMPERATURE: user_input[CONF_MANUAL_OFF_TEMPERATURE],
                    CONF_USE_DYNAMIC_TEMPERATURE: user_input[CONF_USE_DYNAMIC_TEMPERATURE],
                    CONF_CHECK_VALVE_STATE: user_input[CONF_CHECK_VALVE_STATE],
                    CONF_IGNORE_HVAC_ACTION: user_input[CONF_IGNORE_HVAC_ACTION],
                    CONF_IGNORE_ABOVE_TARGET: user_input[CONF_IGNORE_ABOVE_TARGET],
                    CONF_MIN_VALVE_POSITION_THRESHOLD: user_input[CONF_MIN_VALVE_POSITION_THRESHOLD],
                    CONF_MIN_TRVS_HEATING: user_input[CONF_MIN_TRVS_HEATING],
                    CONF_POLLING_INTERVAL: user_input[CONF_POLLING_INTERVAL],
                    CONF_TRV_CONFIG: [],
                },
            )

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_BOILER_ENTITY): selector.EntitySelector(
                        selector.EntitySelectorConfig(
                            domain=[CLIMATE_DOMAIN, "switch", "input_boolean"]
                        )
                    ),
                    vol.Required(
                        CONF_BOILER_MODE, default=BOILER_MODE_THERMOSTAT
                    ): selector.SelectSelector(
                        selector.SelectSelectorConfig(
                            options=[
                                selector.SelectOptionDict(
                                    value=BOILER_MODE_THERMOSTAT,
                                    label="Thermostat",
                                ),
                                selector.SelectOptionDict(
                                    value=BOILER_MODE_TOGGLE,
                                    label="Toggle (on/off switch)",
                                ),
                            ],
                            mode=selector.SelectSelectorMode.DROPDOWN,
                        )
                    ),
                    vol.Required(
                        CONF_MANUAL_ON_TEMPERATURE,
                        default=DEFAULT_MANUAL_ON_TEMPERATURE,
                    ): selector.NumberSelector(
                        selector.NumberSelectorConfig(
                            min=15, max=35, step=1, unit_of_measurement="°C"
                        )
                    ),
                    vol.Required(
                        CONF_MANUAL_OFF_TEMPERATURE,
                        default=DEFAULT_MANUAL_OFF_TEMPERATURE,
                    ): selector.NumberSelector(
                        selector.NumberSelectorConfig(
                            min=5, max=20, step=1, unit_of_measurement="°C"
                        )
                    ),
                    vol.Required(
                        CONF_USE_DYNAMIC_TEMPERATURE, default=True
                    ): selector.BooleanSelector(),
                    vol.Required(
                        CONF_CHECK_VALVE_STATE, default=True
                    ): selector.BooleanSelector(),
                    vol.Required(
                        CONF_IGNORE_HVAC_ACTION, default=False
                    ): selector.BooleanSelector(),
                    vol.Required(
                        CONF_IGNORE_ABOVE_TARGET, default=False
                    ): selector.BooleanSelector(),
                    vol.Required(
                        CONF_MIN_VALVE_POSITION_THRESHOLD,
                        default=DEFAULT_MIN_VALVE_POSITION_THRESHOLD,
                    ): selector.NumberSelector(
                        selector.NumberSelectorConfig(
                            min=0, max=100, step=1, unit_of_measurement="%"
                        )
                    ),
                    vol.Required(
                        CONF_MIN_TRVS_HEATING,
                        default=DEFAULT_MIN_TRVS_HEATING,
                    ): selector.NumberSelector(
                        selector.NumberSelectorConfig(min=1, max=20, step=1)
                    ),
                    vol.Required(
                        CONF_POLLING_INTERVAL,
                        default=DEFAULT_POLLING_INTERVAL,
                    ): selector.NumberSelector(
                        selector.NumberSelectorConfig(
                            min=10, max=3600, step=10, unit_of_measurement="s"
                        )
                    ),
                }
            ),
        )


class HeatingManagerOptionsFlow(config_entries.OptionsFlow):
    """Handle options flow for Heating Manager."""

    def __init__(self, config_entry: config_entries.ConfigEntry) -> None:
        """Initialize options flow."""
        self._trv_to_add: dict | None = None

    async def async_step_init(self, user_input=None):
        """Manage the main options."""
        if user_input is not None:
            # Save the boiler settings, preserve TRV config
            trv_config = self.config_entry.options.get(CONF_TRV_CONFIG, [])
            return self.async_create_entry(
                title="",
                data={**user_input, CONF_TRV_CONFIG: trv_config},
            )

        options = self.config_entry.options

        return self.async_show_menu(
            step_id="init",
            menu_options=["boiler_settings", "add_trv", "remove_trv"],
        )

    async def async_step_boiler_settings(self, user_input=None):
        """Handle boiler settings."""
        if user_input is not None:
            trv_config = self.config_entry.options.get(CONF_TRV_CONFIG, [])
            return self.async_create_entry(
                title="",
                data={**user_input, CONF_TRV_CONFIG: trv_config},
            )

        options = self.config_entry.options

        return self.async_show_form(
            step_id="boiler_settings",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_BOILER_ENTITY,
                        default=options.get(CONF_BOILER_ENTITY, ""),
                    ): selector.EntitySelector(
                        selector.EntitySelectorConfig(
                            domain=[CLIMATE_DOMAIN, "switch", "input_boolean"]
                        )
                    ),
                    vol.Required(
                        CONF_BOILER_MODE,
                        default=options.get(CONF_BOILER_MODE, BOILER_MODE_THERMOSTAT),
                    ): selector.SelectSelector(
                        selector.SelectSelectorConfig(
                            options=[
                                selector.SelectOptionDict(
                                    value=BOILER_MODE_THERMOSTAT,
                                    label="Thermostat",
                                ),
                                selector.SelectOptionDict(
                                    value=BOILER_MODE_TOGGLE,
                                    label="Toggle (on/off switch)",
                                ),
                            ],
                            mode=selector.SelectSelectorMode.DROPDOWN,
                        )
                    ),
                    vol.Required(
                        CONF_MANUAL_ON_TEMPERATURE,
                        default=options.get(
                            CONF_MANUAL_ON_TEMPERATURE, DEFAULT_MANUAL_ON_TEMPERATURE
                        ),
                    ): selector.NumberSelector(
                        selector.NumberSelectorConfig(
                            min=15, max=35, step=1, unit_of_measurement="°C"
                        )
                    ),
                    vol.Required(
                        CONF_MANUAL_OFF_TEMPERATURE,
                        default=options.get(
                            CONF_MANUAL_OFF_TEMPERATURE, DEFAULT_MANUAL_OFF_TEMPERATURE
                        ),
                    ): selector.NumberSelector(
                        selector.NumberSelectorConfig(
                            min=5, max=20, step=1, unit_of_measurement="°C"
                        )
                    ),
                    vol.Required(
                        CONF_USE_DYNAMIC_TEMPERATURE,
                        default=options.get(CONF_USE_DYNAMIC_TEMPERATURE, True),
                    ): selector.BooleanSelector(),
                    vol.Required(
                        CONF_CHECK_VALVE_STATE,
                        default=options.get(CONF_CHECK_VALVE_STATE, True),
                    ): selector.BooleanSelector(),
                    vol.Required(
                        CONF_IGNORE_HVAC_ACTION,
                        default=options.get(CONF_IGNORE_HVAC_ACTION, False),
                    ): selector.BooleanSelector(),
                    vol.Required(
                        CONF_IGNORE_ABOVE_TARGET,
                        default=options.get(CONF_IGNORE_ABOVE_TARGET, False),
                    ): selector.BooleanSelector(),
                    vol.Required(
                        CONF_MIN_VALVE_POSITION_THRESHOLD,
                        default=options.get(
                            CONF_MIN_VALVE_POSITION_THRESHOLD,
                            DEFAULT_MIN_VALVE_POSITION_THRESHOLD,
                        ),
                    ): selector.NumberSelector(
                        selector.NumberSelectorConfig(
                            min=0, max=100, step=1, unit_of_measurement="%"
                        )
                    ),
                    vol.Required(
                        CONF_MIN_TRVS_HEATING,
                        default=options.get(
                            CONF_MIN_TRVS_HEATING, DEFAULT_MIN_TRVS_HEATING
                        ),
                    ): selector.NumberSelector(
                        selector.NumberSelectorConfig(min=1, max=20, step=1)
                    ),
                    vol.Required(
                        CONF_POLLING_INTERVAL,
                        default=options.get(
                            CONF_POLLING_INTERVAL, DEFAULT_POLLING_INTERVAL
                        ),
                    ): selector.NumberSelector(
                        selector.NumberSelectorConfig(
                            min=10, max=3600, step=10, unit_of_measurement="s"
                        )
                    ),
                }
            ),
        )

    async def async_step_add_trv(self, user_input=None):
        """Handle adding a TRV pairing."""
        errors = {}

        if user_input is not None:
            trv_entity = user_input[CONF_TRV_ENTITY]
            trv_config = list(self.config_entry.options.get(CONF_TRV_CONFIG, []))

            # Check for duplicates
            if any(t[CONF_TRV_ENTITY] == trv_entity for t in trv_config):
                errors["base"] = "trv_already_configured"
            else:
                new_trv = {
                    CONF_TRV_ENTITY: trv_entity,
                    CONF_TEMPERATURE_SENSOR: user_input.get(CONF_TEMPERATURE_SENSOR, ""),
                    CONF_HUMIDITY_SENSOR: user_input.get(CONF_HUMIDITY_SENSOR, ""),
                    CONF_FEED_EXTERNAL_TEMP: user_input.get(CONF_FEED_EXTERNAL_TEMP, False),
                }
                trv_config.append(new_trv)

                # Preserve all other options, update TRV config
                new_options = dict(self.config_entry.options)
                new_options[CONF_TRV_CONFIG] = trv_config
                return self.async_create_entry(title="", data=new_options)

        return self.async_show_form(
            step_id="add_trv",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_TRV_ENTITY): selector.EntitySelector(
                        selector.EntitySelectorConfig(domain=CLIMATE_DOMAIN)
                    ),
                    vol.Optional(CONF_TEMPERATURE_SENSOR): selector.EntitySelector(
                        selector.EntitySelectorConfig(
                            domain=SENSOR_DOMAIN,
                            device_class="temperature",
                        )
                    ),
                    vol.Optional(CONF_HUMIDITY_SENSOR): selector.EntitySelector(
                        selector.EntitySelectorConfig(
                            domain=SENSOR_DOMAIN,
                            device_class="humidity",
                        )
                    ),
                    vol.Required(
                        CONF_FEED_EXTERNAL_TEMP, default=False
                    ): selector.BooleanSelector(),
                }
            ),
            errors=errors,
        )

    async def async_step_remove_trv(self, user_input=None):
        """Handle removing a TRV pairing."""
        trv_config = list(self.config_entry.options.get(CONF_TRV_CONFIG, []))

        if not trv_config:
            return self.async_abort(reason="no_trvs_configured")

        if user_input is not None:
            trv_entity = user_input[CONF_TRV_ENTITY]
            trv_config = [t for t in trv_config if t[CONF_TRV_ENTITY] != trv_entity]

            new_options = dict(self.config_entry.options)
            new_options[CONF_TRV_CONFIG] = trv_config
            return self.async_create_entry(title="", data=new_options)

        # Build list of configured TRVs for selection
        trv_options = [
            selector.SelectOptionDict(
                value=t[CONF_TRV_ENTITY],
                label=t[CONF_TRV_ENTITY],
            )
            for t in trv_config
        ]

        return self.async_show_form(
            step_id="remove_trv",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_TRV_ENTITY): selector.SelectSelector(
                        selector.SelectSelectorConfig(
                            options=trv_options,
                            mode=selector.SelectSelectorMode.DROPDOWN,
                        )
                    ),
                }
            ),
        )
