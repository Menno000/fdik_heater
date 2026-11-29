"""BLE-verbinding en statusopvraging voor de FDIK-dieselkachel."""

from __future__ import annotations

import asyncio
import logging
from datetime import timedelta

from bleak import BleakClient
from bleak.exc import BleakError
from bleak_retry_connector import BleakClientWithServiceCache, establish_connection

from homeassistant.components import bluetooth
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import (
    CMD_STATUS,
    DOMAIN,
    NOTIFY_UUID,
    RESPONSE_TIMEOUT,
    UPDATE_INTERVAL,
    WRITE_UUID,
    parse,
)

_LOGGER = logging.getLogger(__name__)

# De link is vaak zwak (−70 tot −85 dBm). Eén mislukte poging zegt niets, dus
# elke uitwisseling krijgt een tweede kans op een verse verbinding.
ATTEMPTS = 2


class FdikCoordinator(DataUpdateCoordinator[dict]):
    """Houdt de verbinding met de kachel vast en vraagt periodiek de status op."""

    def __init__(self, hass: HomeAssistant, address: str, name: str) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN} {address}",
            update_interval=timedelta(seconds=UPDATE_INTERVAL),
        )
        self.address = address
        self.device_name = name
        self._client: BleakClient | None = None
        self._lock = asyncio.Lock()
        self._response: asyncio.Future[bytes] | None = None
        self._write_with_response = True

    # -- verbinding ---------------------------------------------------------

    def _on_notify(self, _sender, data: bytearray) -> None:
        frame = bytes(data)
        _LOGGER.debug("[%s] ontvangen: %s", self.address, frame.hex())
        if parse(frame) is None:
            # De kachel stuurt ook bevestigingen (AA55DD) en een nog onbekend
            # AA55ED-frame. Die mogen een lopende statusvraag niet beantwoorden,
            # anders gaan alle entiteiten onterecht op onbeschikbaar.
            _LOGGER.debug(
                "[%s] geen statusframe, genegeerd: %s", self.address, frame.hex()
            )
            return
        if self._response is not None and not self._response.done():
            self._response.set_result(frame)

    async def _ensure_connected(self) -> BleakClient:
        if self._client is not None and self._client.is_connected:
            return self._client

        ble_device = bluetooth.async_ble_device_from_address(
            self.hass, self.address, connectable=True
        )
        if ble_device is None:
            raise UpdateFailed(
                f"Kachel {self.address} is niet in bereik van een bluetooth-adapter of "
                "proxy. Staat de telefoon-app nog verbonden? De kachel accepteert er "
                "maar één tegelijk en adverteert dan niet meer."
            )

        client = await establish_connection(
            BleakClientWithServiceCache,
            ble_device,
            self.address,
            max_attempts=3,
        )
        await client.start_notify(NOTIFY_UUID, self._on_notify)
        self._client = client
        _LOGGER.debug("[%s] verbonden", self.address)
        return client

    async def _disconnect(self) -> None:
        client, self._client = self._client, None
        if client is None:
            return
        try:
            await client.disconnect()
        except Exception as err:  # noqa: BLE001 - opruimen mag nooit de boel breken
            _LOGGER.debug("[%s] loskoppelen mislukte: %s", self.address, err)

    # -- communicatie -------------------------------------------------------

    async def _write(self, client: BleakClient, frame: bytes) -> None:
        """Schrijf een frame; val terug op schrijven zonder bevestiging.

        Sommige BLE-proxy's struikelen over een bevestigde schrijfactie. Welke
        variant werkt wordt onthouden, zodat de volgende keer meteen goed gaat.
        """
        try:
            await client.write_gatt_char(
                WRITE_UUID, frame, response=self._write_with_response
            )
        except BleakError:
            self._write_with_response = not self._write_with_response
            _LOGGER.debug(
                "[%s] schrijven mislukt, nu met response=%s",
                self.address,
                self._write_with_response,
            )
            await client.write_gatt_char(
                WRITE_UUID, frame, response=self._write_with_response
            )

    async def _exchange(self, frame: bytes, expect_response: bool) -> bytes | None:
        """Stuur een frame en wacht desgewenst op het antwoord, met herkansing."""
        async with self._lock:
            last: Exception | None = None
            for attempt in range(1, ATTEMPTS + 1):
                try:
                    client = await self._ensure_connected()
                    loop = asyncio.get_running_loop()
                    self._response = loop.create_future() if expect_response else None
                    try:
                        await self._write(client, frame)
                        if not expect_response:
                            return None
                        return await asyncio.wait_for(
                            self._response, RESPONSE_TIMEOUT
                        )
                    finally:
                        self._response = None
                except UpdateFailed:
                    # Niet in bereik; een herkansing helpt daar niet tegen.
                    raise
                except (BleakError, TimeoutError, EOFError, OSError) as err:
                    last = err
                    _LOGGER.debug(
                        "[%s] poging %d/%d mislukt: %s",
                        self.address,
                        attempt,
                        ATTEMPTS,
                        err,
                    )
                    await self._disconnect()
                    if attempt < ATTEMPTS:
                        await asyncio.sleep(1.0)
            raise UpdateFailed(f"Geen contact met de kachel: {last}")

    async def async_send_command(self, frame: bytes) -> None:
        """Stuur een bedieningscommando en ververs daarna de status."""
        await self._exchange(frame, expect_response=False)
        # De kachel heeft even nodig voordat de nieuwe toestand in de status staat.
        await asyncio.sleep(1.0)
        await self.async_request_refresh()

    async def _async_update_data(self) -> dict:
        raw = await self._exchange(CMD_STATUS, expect_response=True)
        parsed = parse(raw or b"")
        if parsed is None:
            raise UpdateFailed(f"Onbegrepen antwoord: {(raw or b'').hex()}")
        return parsed

    async def async_shutdown(self) -> None:
        await super().async_shutdown()
        await self._disconnect()
