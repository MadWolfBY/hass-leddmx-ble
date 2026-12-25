from __future__ import annotations

import asyncio
import logging
from typing import Any

from bleak import BleakClient
from bleak_retry_connector import establish_connection

from homeassistant.components import bluetooth
from homeassistant.components.light import (
    ATTR_BRIGHTNESS,
    ATTR_EFFECT,
    ATTR_RGB_COLOR,
    ColorMode,
    LightEntity,
    LightEntityFeature,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_ADDRESS, CONF_NAME
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from .const import CHAR_UUID, DOMAIN, EFFECT_LIST

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    address = entry.data[CONF_ADDRESS]
    name = entry.data.get(CONF_NAME, f"LEDDMX {address}")
    async_add_entities([LedDmxLight(hass, address, name, entry.entry_id)])


class LedDmxLight(LightEntity, RestoreEntity):
    _attr_has_entity_name = True
    _attr_name = None
    _attr_supported_color_modes = {ColorMode.RGB}
    _attr_color_mode = ColorMode.RGB
    _attr_supported_features = LightEntityFeature.EFFECT
    _attr_effect_list = EFFECT_LIST

    def __init__(
        self, hass: HomeAssistant, address: str, name: str, entry_id: str
    ) -> None:
        self.hass = hass
        self._address = address.upper()
        self._attr_unique_id = f"{self._address}_light"
        self._attr_is_on = False
        self._attr_brightness = 255
        self._attr_rgb_color = (255, 255, 255)
        self._attr_effect: str | None = None
        self._lock = asyncio.Lock()
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, self._address)},
            name=name,
            manufacturer="LEDDMX",
            model="LEDDMX-03",
        )

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        if (last_state := await self.async_get_last_state()) is not None:
            self._attr_is_on = last_state.state == "on"
            if (b := last_state.attributes.get(ATTR_BRIGHTNESS)) is not None:
                self._attr_brightness = b
            if (rgb := last_state.attributes.get(ATTR_RGB_COLOR)) is not None:
                self._attr_rgb_color = tuple(rgb)
            if (eff := last_state.attributes.get(ATTR_EFFECT)) is not None:
                self._attr_effect = eff

    async def _send_packets(self, packets: list[bytes]) -> None:
        async with self._lock:
            ble_device = bluetooth.async_ble_device_from_address(
                self.hass, self._address, connectable=True
            )
            if not ble_device:
                raise HomeAssistantError(
                    f"Device {self._address} is unavailable via Bluetooth"
                )
            client = await establish_connection(
                BleakClient, ble_device, self._address
            )
            try:
                for pkt in packets:
                    await client.write_gatt_char(CHAR_UUID, pkt, response=False)
                    await asyncio.sleep(0.1)
            finally:
                await client.disconnect()

    async def async_turn_on(self, **kwargs: Any) -> None:
        packets: list[bytes] = []

        if not self._attr_is_on:
            packets.append(bytes.fromhex("7B0004010000FF00BF"))

        if ATTR_RGB_COLOR in kwargs:
            r, g, b = kwargs[ATTR_RGB_COLOR]
            self._attr_rgb_color = (r, g, b)
            self._attr_effect = None
            packets.append(bytes([0x7B, 0xFF, 0x07, r, g, b, 0x00, 0xFF, 0xBF]))

        if ATTR_BRIGHTNESS in kwargs:
            brightness = kwargs[ATTR_BRIGHTNESS]
            self._attr_brightness = brightness
            pct = max(1, min(100, round(brightness * 100 / 255)))
            b1 = (pct * 32) // 100
            packets.append(bytes([0x7B, 0xFF, 0x01, b1, pct, 0x00, 0xFF, 0xFF, 0xBF]))

        if ATTR_EFFECT in kwargs:
            effect = kwargs[ATTR_EFFECT]
            self._attr_effect = effect
            eff_num = int(effect.split(" ")[0])
            packets.append(
                bytes([0x7B, 0xFF, 0x03, eff_num, 0xFF, 0xFF, 0xFF, 0xFF, 0xBF])
            )

        if packets:
            await self._send_packets(packets)

        self._attr_is_on = True
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._send_packets([bytes.fromhex("7B0004000000FF00BF")])
        self._attr_is_on = False
        self.async_write_ha_state()
