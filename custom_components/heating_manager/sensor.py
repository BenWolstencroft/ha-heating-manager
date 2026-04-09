"""Sensor platform for Heating Manager."""
from __future__ import annotations

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import PERCENTAGE, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import HeatingManagerCoordinator


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Heating Manager sensors."""
    coordinator: HeatingManagerCoordinator = hass.data[DOMAIN][entry.entry_id]

    async_add_entities([
        HeatingManagerStatusSensor(coordinator, entry),
        HeatingManagerTRVsHeatingSensor(coordinator, entry),
        HeatingManagerAvgValveSensor(coordinator, entry),
        HeatingManagerTargetTempSensor(coordinator, entry),
    ])


class HeatingManagerSensorBase(CoordinatorEntity[HeatingManagerCoordinator], SensorEntity):
    """Base class for Heating Manager sensors."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: HeatingManagerCoordinator,
        entry: ConfigEntry,
        key: str,
    ) -> None:
        """Initialize."""
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name="Heating Manager",
            manufacturer="Ben Wolstencroft",
            model="Heating Manager",
            sw_version="1.0.0",
            entry_type=DeviceEntryType.SERVICE,
        )


class HeatingManagerStatusSensor(HeatingManagerSensorBase):
    """Sensor showing heating/idle status."""

    _attr_name = "Status"
    _attr_icon = "mdi:radiator"

    def __init__(self, coordinator, entry) -> None:
        """Initialize."""
        super().__init__(coordinator, entry, "status")

    @property
    def native_value(self) -> str | None:
        """Return current status."""
        if self.coordinator.data is None:
            return None
        return self.coordinator.data.get("status")

    @property
    def icon(self) -> str:
        """Return icon based on status."""
        if self.coordinator.data and self.coordinator.data.get("status") == "heating":
            return "mdi:radiator"
        return "mdi:radiator-off"


class HeatingManagerTRVsHeatingSensor(HeatingManagerSensorBase):
    """Sensor showing count of TRVs currently heating."""

    _attr_name = "TRVs Heating"
    _attr_icon = "mdi:counter"
    _attr_native_unit_of_measurement = "TRVs"
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator, entry) -> None:
        """Initialize."""
        super().__init__(coordinator, entry, "trvs_heating")

    @property
    def native_value(self) -> int | None:
        """Return count of heating TRVs."""
        if self.coordinator.data is None:
            return None
        return self.coordinator.data.get("trvs_heating")


class HeatingManagerAvgValveSensor(HeatingManagerSensorBase):
    """Sensor showing average valve position of heating TRVs."""

    _attr_name = "Average Valve Position"
    _attr_icon = "mdi:valve"
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator, entry) -> None:
        """Initialize."""
        super().__init__(coordinator, entry, "avg_valve_position")

    @property
    def native_value(self) -> float | None:
        """Return average valve position."""
        if self.coordinator.data is None:
            return None
        return self.coordinator.data.get("avg_valve_position")


class HeatingManagerTargetTempSensor(HeatingManagerSensorBase):
    """Sensor showing current boiler target temperature."""

    _attr_name = "Target Temperature"
    _attr_icon = "mdi:thermometer"
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
    _attr_device_class = SensorDeviceClass.TEMPERATURE
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator, entry) -> None:
        """Initialize."""
        super().__init__(coordinator, entry, "target_temp")

    @property
    def native_value(self) -> float | None:
        """Return target temperature."""
        if self.coordinator.data is None:
            return None
        return self.coordinator.data.get("target_temp")
