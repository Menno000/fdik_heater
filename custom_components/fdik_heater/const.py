"""Constanten en frame-opbouw voor de FDIK-dieselkachel.

Protocol ontcijferd uit de app com.xie.parkingheater v1.0.1 en geverifieerd op een
FDIK A5.0. Zie PROTOCOL.md.
"""

from __future__ import annotations

from typing import Final

DOMAIN: Final = "fdik_heater"

SERVICE_UUID: Final = "0000fff0-0000-1000-8000-00805f9b34fb"
WRITE_UUID: Final = "0000fff2-0000-1000-8000-00805f9b34fb"
NOTIFY_UUID: Final = "0000fff1-0000-1000-8000-00805f9b34fb"

# Vaste offset waarmee de kachel de kamertemperatuur verstuurt.
TEMP_OFFSET: Final = 30

# Hoe vaak de status wordt opgevraagd.
UPDATE_INTERVAL: Final = 30

# Hoe lang op een antwoord gewacht wordt.
RESPONSE_TIMEOUT: Final = 5.0


def build(length: int, command: int, value: int) -> bytes:
    """Bouw een frame: AA 55 <lengte> <commando> <waarde> <controlegetal>.

    Het controlegetal is de som van alle voorgaande bytes, afgekapt op 8 bits.
    """
    body = bytes([0xAA, 0x55, length, command, value])
    return body + bytes([sum(body) & 0xFF])


# Commando's, letterlijk overeenkomend met de velden in de app-klasse
# com.xie.parkingheater.bluetooth.Command.
CMD_STATUS: Final = build(0x02, 0xCC, 0x00)  # HEART    aa5502cc00cd
CMD_POWER: Final = build(0x03, 0xBB, 0x01)  # START     aa5503bb01be
CMD_UP: Final = build(0x03, 0xBB, 0x02)  # ADD          aa5503bb02bf
CMD_DOWN: Final = build(0x03, 0xBB, 0x03)  # SUB        aa5503bb03c0
CMD_MANUAL: Final = build(0x03, 0xBB, 0x05)  # SHOUDONG aa5503bb05c2
CMD_THERMOSTAT: Final = build(0x03, 0xBB, 0x06)  # HENGWEN aa5503bb06c3

# ⛔ AA 55 03 BB 04 C1 is YOUBENG, de brandstofpomp. Die wordt met opzet NIET
# als entiteit aangeboden: hij pompt diesel en hoort niet in een automatisering.

# Toestandsbyte, uit MainActivity.getStatusStr van de app.
STATE_OFF: Final = 0x00  # 停机 tingji
STATE_HEATING: Final = 0x01  # 加热 jiare
STATE_COOLDOWN: Final = 0x02  # 吹冷 chuileng
STATE_VENTILATION: Final = 0x04  # 通风 tongfeng

STATE_NAMES: Final[dict[int, str]] = {
    STATE_OFF: "off",
    STATE_HEATING: "heating",
    STATE_COOLDOWN: "cooldown",
    STATE_VENTILATION: "ventilation",
}

RUNNING_STATES: Final = (STATE_HEATING, STATE_COOLDOWN, STATE_VENTILATION)


# Antwoordtypes. Alleen BD draagt de status; DD komt als bevestiging op een
# bedieningscommando (gezien: aa55dd000303e2), ED is nog nooit waargenomen.
REPLY_STATUS: Final = 0xBD
REPLY_ACK: Final = 0xDD
REPLY_UNKNOWN_ED: Final = 0xED


def is_valid(data: bytes) -> bool:
    """Is dit een compleet frame met een kloppend controlegetal?"""
    return (
        len(data) >= 7
        and data[0] == 0xAA
        and data[1] == 0x55
        and (sum(data[:-1]) & 0xFF) == data[-1]
    )


def parse(data: bytes) -> dict[str, int | str] | None:
    """Ontleed een statusframe. Geeft None bij alles wat geen geldige status is."""
    if not is_valid(data) or data[2] != REPLY_STATUS:
        return None
    return {
        "state": data[3],
        "state_name": STATE_NAMES.get(data[3], "unknown"),
        "temperature": data[4] - TEMP_OFFSET,
        "voltage": data[5],
    }
