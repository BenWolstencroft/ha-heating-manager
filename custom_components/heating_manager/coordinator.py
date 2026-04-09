"""DataUpdateCoordinator for Heating Manager."""
from __future__ import annotations

import logging
from datetime import timedelta
from typing import Any

from homeassistant.components.climate import (
    ATTR_HVAC_ACTION,
    SERVICE_SET_PRESET_MODE,
    SERVICE_SET_TEMPERATURE,
    HVACAction,
)
from homeassistant.const import (
    ATTR_TEMPERATURE,
    STATE_UNAVAILABLE,
    STATE_UNKNOWN,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator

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

_LOGGER = logging.getLogger(__name__)


class HeatingManagerCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Coordinator that polls TRV states and manages boiler."""

    def __init__(self, hass: HomeAssistant, entry) -> None:
        """Initialize the coordinator."""
        self._entry = entry
        polling_interval = entry.options.get(CONF_POLLING_INTERVAL, DEFAULT_POLLING_INTERVAL)

        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=timedelta(seconds=polling_interval),
        )

    @property
    def options(self) -> dict:
        """Return current options."""
        return self._entry.options

    async def _async_update_data(self) -> dict[str, Any]:
        """Poll TRVs and manage boiler."""
        options = self.options
        trv_configs = options.get(CONF_TRV_CONFIG, [])
        boiler_entity = options.get(CONF_BOILER_ENTITY, "")
        boiler_mode = options.get(CONF_BOILER_MODE, BOILER_MODE_THERMOSTAT)
        manual_on_temp = options.get(CONF_MANUAL_ON_TEMPERATURE, DEFAULT_MANUAL_ON_TEMPERATURE)
        manual_off_temp = options.get(CONF_MANUAL_OFF_TEMPERATURE, DEFAULT_MANUAL_OFF_TEMPERATURE)
        check_valve_state = options.get(CONF_CHECK_VALVE_STATE, True)
        ignore_hvac_action = options.get(CONF_IGNORE_HVAC_ACTION, False)
        ignore_above_target = options.get(CONF_IGNORE_ABOVE_TARGET, False)
        min_valve_threshold = options.get(CONF_MIN_VALVE_POSITION_THRESHOLD, DEFAULT_MIN_VALVE_POSITION_THRESHOLD)
        min_trvs = options.get(CONF_MIN_TRVS_HEATING, DEFAULT_MIN_TRVS_HEATING)
        use_dynamic_temp = options.get(CONF_USE_DYNAMIC_TEMPERATURE, True)

        heating_trvs = []
        valve_positions = []
        trv_details = []

        for trv_cfg in trv_configs:
            trv_entity = trv_cfg[CONF_TRV_ENTITY]
            temp_sensor = trv_cfg.get(CONF_TEMPERATURE_SENSOR, "")
            humidity_sensor = trv_cfg.get(CONF_HUMIDITY_SENSOR, "")
            feed_external = trv_cfg.get(CONF_FEED_EXTERNAL_TEMP, False)

            state = self.hass.states.get(trv_entity)
            if state is None or state.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
                _LOGGER.warning("TRV %s is unavailable", trv_entity)
                continue

            attrs = state.attributes
            current_temp = attrs.get("current_temperature")
            target_temp = attrs.get(ATTR_TEMPERATURE)

            # Read external sensor values
            ext_temp = None
            ext_humidity = None
            if temp_sensor:
                ext_state = self.hass.states.get(temp_sensor)
                if ext_state and ext_state.state not in (STATE_UNAVAILABLE, STATE_UNKNOWN):
                    try:
                        ext_temp = float(ext_state.state)
                    except (ValueError, TypeError):
                        pass

            if humidity_sensor:
                hum_state = self.hass.states.get(humidity_sensor)
                if hum_state and hum_state.state not in (STATE_UNAVAILABLE, STATE_UNKNOWN):
                    try:
                        ext_humidity = float(hum_state.state)
                    except (ValueError, TypeError):
                        pass

            # Feed external temperature to TRV if configured
            if feed_external and ext_temp is not None:
                await self._feed_external_temp(trv_entity, ext_temp)

            # Use external temp for demand assessment if available
            effective_temp = ext_temp if ext_temp is not None else current_temp

            # Skip TRVs above target
            if ignore_above_target and effective_temp is not None and target_temp is not None:
                try:
                    if float(effective_temp) > float(target_temp):
                        _LOGGER.debug(
                            "TRV %s: temp %.1f > target %.1f, skipping",
                            trv_entity, float(effective_temp), float(target_temp),
                        )
                        trv_details.append({
                            "entity_id": trv_entity,
                            "is_heating": False,
                            "current_temp": effective_temp,
                            "target_temp": target_temp,
                            "external_temp": ext_temp,
                            "external_humidity": ext_humidity,
                            "valve_position": None,
                            "skipped": "above_target",
                        })
                        continue
                except (ValueError, TypeError):
                    pass

            # Determine if TRV is demanding heat
            is_heating = False
            current_position = self._get_valve_position(trv_entity)

            if ignore_hvac_action:
                if current_position is not None and current_position > min_valve_threshold:
                    is_heating = True
            else:
                hvac_action = attrs.get(ATTR_HVAC_ACTION)
                if hvac_action == HVACAction.HEATING:
                    valve_open = True
                    if check_valve_state:
                        valve_open = self._get_valve_state(trv_entity)

                    if valve_open:
                        if min_valve_threshold > 0 and current_position is not None:
                            is_heating = current_position > min_valve_threshold
                        else:
                            is_heating = True

            if is_heating:
                heating_trvs.append(trv_entity)
                if current_position is not None:
                    valve_positions.append(current_position)

            trv_details.append({
                "entity_id": trv_entity,
                "is_heating": is_heating,
                "current_temp": effective_temp,
                "target_temp": target_temp,
                "external_temp": ext_temp,
                "external_humidity": ext_humidity,
                "valve_position": current_position,
                "skipped": None,
            })

        # Calculate averages
        avg_valve_position = None
        if valve_positions:
            avg_valve_position = _round_up_to_nearest_25(
                sum(valve_positions) / len(valve_positions)
            )

        # Determine if demand is sufficient
        sufficient_demand = len(heating_trvs) >= min_trvs

        # Control boiler
        target_temp_out = None
        if boiler_entity and sufficient_demand:
            if boiler_mode == BOILER_MODE_THERMOSTAT:
                if use_dynamic_temp and avg_valve_position is not None:
                    target_temp_out = self._calculate_dynamic_temperature(
                        avg_valve_position, boiler_entity, manual_on_temp, manual_off_temp
                    )
                else:
                    target_temp_out = manual_on_temp
                await self._set_boiler_thermostat(boiler_entity, target_temp_out)
            else:
                await self._turn_on_toggle(boiler_entity)
        elif boiler_entity:
            if boiler_mode == BOILER_MODE_THERMOSTAT:
                target_temp_out = manual_off_temp
                await self._set_boiler_thermostat(boiler_entity, manual_off_temp)
            else:
                await self._turn_off_toggle(boiler_entity)

        return {
            "status": "heating" if sufficient_demand else "idle",
            "trvs_heating": len(heating_trvs),
            "heating_trv_entities": heating_trvs,
            "avg_valve_position": avg_valve_position,
            "target_temp": target_temp_out,
            "trv_details": trv_details,
        }

    async def _feed_external_temp(self, trv_entity: str, temperature: float) -> None:
        """Push external temperature reading to a TRV's external input."""
        if "." not in trv_entity:
            return

        _, name = trv_entity.split(".", 1)

        # Try setting the external temperature input number entity
        ext_input_entity = f"number.{name}_external_temperature_input"
        state = self.hass.states.get(ext_input_entity)
        if state is not None:
            await self.hass.services.async_call(
                "number",
                "set_value",
                {"entity_id": ext_input_entity, "value": round(temperature, 1)},
            )
            _LOGGER.debug(
                "Fed external temp %.1f°C to %s", temperature, ext_input_entity
            )

            # Also set the temperature sensor select to external if it's on internal
            sensor_select_entity = f"select.{name}_temperature_sensor_select"
            select_state = self.hass.states.get(sensor_select_entity)
            if select_state is not None and select_state.state == "internal":
                await self.hass.services.async_call(
                    "select",
                    "select_option",
                    {"entity_id": sensor_select_entity, "option": "external"},
                )
                _LOGGER.info(
                    "Switched %s to external temperature sensor", sensor_select_entity
                )

    def _get_valve_state(self, trv_entity: str) -> bool:
        """Check if the physical valve is open."""
        if "." not in trv_entity:
            return True

        _, name = trv_entity.split(".", 1)
        patterns = [
            f"binary_sensor.{name}_valve_state",
            f"binary_sensor.{name.replace('_trv', '')}_valve_state",
            f"sensor.{name}_valve_state",
        ]

        for entity_id in patterns:
            state = self.hass.states.get(entity_id)
            if state is not None:
                val = state.state.lower()
                if val in ("open", "opened", "on", "true"):
                    return True
                if val in ("closed", "off", "false"):
                    return False
                return True

        return True  # No sensor found, assume open

    def _get_valve_position(self, trv_entity: str) -> float | None:
        """Get valve position percentage."""
        if "." not in trv_entity:
            return None

        _, name = trv_entity.split(".", 1)
        patterns = [
            f"sensor.{name}_position",
            f"sensor.{name.replace('_trv', '')}_position",
            f"number.{name}_position",
        ]

        for entity_id in patterns:
            state = self.hass.states.get(entity_id)
            if state is not None:
                try:
                    return float(state.state)
                except (ValueError, TypeError):
                    continue

        return None

    def _calculate_dynamic_temperature(
        self,
        avg_valve_position: float,
        boiler_entity: str,
        manual_on_temp: float,
        manual_off_temp: float,
    ) -> float:
        """Calculate target temperature based on average valve position."""
        if avg_valve_position <= 0:
            return manual_off_temp

        # Get current boiler temperature
        current_boiler_temp = manual_off_temp
        state = self.hass.states.get(boiler_entity)
        if state is not None:
            current_temp = state.attributes.get("current_temperature")
            if current_temp is not None:
                try:
                    current_boiler_temp = float(current_temp)
                except (ValueError, TypeError):
                    pass

        if avg_valve_position <= 25:
            target_at_0 = current_boiler_temp
            target_at_25 = current_boiler_temp + 0.5
            target_temp = target_at_0 + (target_at_25 - target_at_0) * (avg_valve_position / 25)
        else:
            target_at_25 = current_boiler_temp + 0.5
            target_temp = target_at_25 + (manual_on_temp - target_at_25) * (
                (avg_valve_position - 25) / 75
            )

        target_temp = max(manual_off_temp, min(manual_on_temp, target_temp))
        return round(target_temp * 2) / 2  # Round to nearest 0.5°C

    async def _set_boiler_thermostat(self, entity_id: str, temperature: float) -> None:
        """Set boiler thermostat to target temperature."""
        temperature = round(temperature * 2) / 2
        state = self.hass.states.get(entity_id)
        if state is not None:
            attrs = state.attributes
            current_temp = attrs.get(ATTR_TEMPERATURE, 0)
            current_preset = attrs.get("preset_mode", "none")

            if current_temp == temperature and current_preset != "schedule":
                return

            # Set preset to manual/none first
            for preset in ("none", "manual", "away"):
                try:
                    await self.hass.services.async_call(
                        "climate",
                        SERVICE_SET_PRESET_MODE,
                        {"entity_id": entity_id, "preset_mode": preset},
                    )
                    break
                except Exception:
                    continue

        await self.hass.services.async_call(
            "climate",
            SERVICE_SET_TEMPERATURE,
            {"entity_id": entity_id, ATTR_TEMPERATURE: temperature},
        )

    async def _turn_on_toggle(self, entity_id: str) -> None:
        """Turn on boiler toggle."""
        state = self.hass.states.get(entity_id)
        if state is not None and state.state == "on":
            return
        domain = entity_id.split(".")[0] if "." in entity_id else "switch"
        await self.hass.services.async_call(
            domain, "turn_on", {"entity_id": entity_id}
        )

    async def _turn_off_toggle(self, entity_id: str) -> None:
        """Turn off boiler toggle."""
        state = self.hass.states.get(entity_id)
        if state is not None and state.state == "off":
            return
        domain = entity_id.split(".")[0] if "." in entity_id else "switch"
        await self.hass.services.async_call(
            domain, "turn_off", {"entity_id": entity_id}
        )


def _round_up_to_nearest_25(value: float) -> float:
    """Round up a percentage to the nearest 25% bucket."""
    if value <= 0:
        return 0
    if value <= 25:
        return 25
    if value <= 50:
        return 50
    if value <= 75:
        return 75
    return 100
