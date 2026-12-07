---
name: fdik-heater-ble
description: Talk to Chinese diesel air heaters that use the com.xie.parkingheater app (FDIK A5.0, BLE name "Heater" + 4 digits) over Bluetooth LE — build and parse the 6-byte AA55 frames, debug connections, write integrations. Use for FDIK heaters, "Heater5025"-style devices, or AA55 diesel heater frames that get no reply.
---

# FDIK diesel heater — BLE protocol

Use this skill when the user wants to read, control, debug or build an integration for a
Chinese diesel air heater that works with the **`com.xie.parkingheater`** app. Reference
hardware: **FDIK Air Parking Heater, Item No. A5.0** (12–24 V, 5 kW), BLE name
`Heater5025`.

Full write-up with method and all captures: `PROTOCOL.md` in
https://github.com/Menno000/fdik_heater. A working Home Assistant implementation is in
`custom_components/fdik_heater/` (`const.py` for frames and parsing, `coordinator.py`
for the connection).

Labels used below: **measured** = seen on the real heater, **app** = read from the APK,
**assumption** = not confirmed. Keep these labels when you pass information on, and do not
present an assumption as fact.

## Safety rules — follow these always

- ⛔ **Never send `AA 55 03 BB 04 C1`** (`YOUBENG`, the app's *Manual oiling*). It runs
  the fuel pump and pumps diesel. Do not put it in code paths, automations, tests, loops
  or examples that execute. If the user explicitly wants it, tell them it must only be
  sent with someone standing at the heater, and leave the sending to them.
- `START` is a **toggle**, not "on". Before sending it, read the state (`BD` frame) so you
  know which way it will go. Never send it blindly in a retry loop: a retried toggle can
  switch the heater back.
- Do not do a GATT **read** on `fff1` (measured: it hangs and drops the connection).

## Is this the right protocol?

It fits when:

- the device advertises as `Heater` + four digits, **without** a `-MAC` suffix;
- the advertisement carries **no service UUID** (measured);
- it exposes service `fff0` with `fff2` (write) and `fff1` (notify);
- other apps/libraries (`diesel-heater-ble`, AirHeaterBLE, AirHeaterCC, AirHeaterPro)
  connect and write without errors but never get a reply.

Those projects implement an **8-byte AA55 variant with a PIN**. This heater uses a
**6-byte variant with no PIN**. Same header, different layout.

## Transport

| | |
|---|---|
| Service | `0000fff0-0000-1000-8000-00805f9b34fb` |
| Write | `0000fff2-…` (`fff1` also works) |
| Notify | `0000fff1-…`; write CCCD `0x2902` = `01 00` explicitly |
| Discovery | match local name `Heater*` or the MAC; **not** service UUID or manufacturer ID |

Measured: the manufacturer data (ID `0xB1EC`) is just the MAC address.
Measured: **one connection at a time**; while a client is connected the heater stops
advertising.

## Frame format

```
AA 55 <length> <command> <value> <checksum>
checksum = sum(all preceding bytes) & 0xFF      (both directions, measured)
```

```python
def build(length: int, command: int, value: int) -> bytes:
    body = bytes([0xAA, 0x55, length, command, value])
    return body + bytes([sum(body) & 0xFF])

def is_valid(data: bytes) -> bool:
    return len(data) >= 7 and data[:2] == b"\xaa\x55" and sum(data[:-1]) & 0xFF == data[-1]
```

## Commands (app: `com.xie.parkingheater.bluetooth.Command`)

| Name | Frame | Function |
|---|---|---|
| `HEART` | `AA 55 02 CC 00 CD` | status request |
| `START` | `AA 55 03 BB 01 BE` | on/off **toggle** |
| `ADD` | `AA 55 03 BB 02 BF` | **+** (level or target temp) |
| `SUB` | `AA 55 03 BB 03 C0` | **−** |
| `YOUBENG` | `AA 55 03 BB 04 C1` | ⛔ fuel pump — see safety rules |
| `SHOUDONG` | `AA 55 03 BB 05 C2` | manual mode (M-mode) |
| `HENGWEN` | `AA 55 03 BB 06 C3` | thermostat mode (TCT-mode) |

There is **no absolute setpoint**. To reach a target, read the current value from a `DD`
frame and step with `ADD`/`SUB`, re-reading in between.

## Replies (all on `fff1`, dispatched on byte 2)

### `BD` — status

```
AA 55 BD <state> <room_temp + 30> <volts> CS
```

- Temperature: whole °C, offset 30 (`0x32` → 20 °C). Volts: whole volts. (measured)
- Burner temperature is **not** sent over BLE (app).

| State | Meaning | Status |
|---|---|---|
| `00` | off / halt | measured |
| `01` | heating (no separate start-up state) | measured |
| `02` | cooldown (~4.5 min after switching off, then `00`) | measured |
| `04` | ventilation | app only, not yet seen |

### `DD` — mode and level

```
AA 55 DD <mode> <value> <level> CS
```

| Mode | `value` | `level` |
|---|---|---|
| `00` manual | the level | 1–6 |
| `01` thermostat | target temp in °C, **no offset** | 1–6 |

Example payloads (measured): `00 03 03` manual level 3; `01 1f 03` thermostat 31 °C,
level 3.

### `ED` — fault (app; never captured from hardware yet)

```
AA 55 ED <code> .. .. CS
```

`02` voltage · `03` glow plug · `04` fuel pump · `05` overheat · `06` fan ·
`08` flameout · `09` temp sensor · `0A` ignition failed. Bytes after the code: unknown.
If you capture a real `ED` frame, suggest the user reports the raw bytes as an issue on
the repo.

## Parsing rules that matter (measured)

- `HEART` is answered **alternately with `BD` and `DD`**. A parser that only accepts `BD`
  loses temperature and voltage every other poll. Keep state per field and let each frame
  update only its own fields.
- During cooldown only `BD` comes back.
- The `DD` that arrives **right after a control command is an echo** and does not reflect
  the real level. Ignore it; the next regular `DD` is correct.
- Twice, the first `HENGWEN` press did nothing and the second worked (cause unknown).
  Verify the mode via `DD` after switching instead of assuming.

## Connection pitfalls (measured)

- **The phone app holds the connection** even after closing it. On Android:
  `adb shell am force-stop com.xie.parkingheater`, or turn phone Bluetooth off. If the
  heater cannot be found, check this first.
- `start_notify` alone is not reliable: write the CCCD yourself and retry on failure.
- Some BLE proxies fail on write-with-response; fall back to write-without-response.
- At −71 to −80 dBm the link drops regularly. Failed writes at weak signal say nothing
  about the protocol; repeat before concluding anything.
- `aioesphomeapi` (ESPHome proxy): use `subscribe_bluetooth_le_raw_advertisements`; for
  `bluetooth_device_connect` pass the proxy's `bluetooth_proxy_feature_flags` and
  `has_cache=False`.

## Minimal example (bleak)

```python
import asyncio
from bleak import BleakClient, BleakScanner

WRITE = "0000fff2-0000-1000-8000-00805f9b34fb"
NOTIFY = "0000fff1-0000-1000-8000-00805f9b34fb"
HEART = bytes.fromhex("aa5502cc00cd")

def on_notify(_, data: bytearray):
    f = bytes(data)
    if len(f) < 7 or sum(f[:-1]) & 0xFF != f[-1]:
        return
    if f[2] == 0xBD:
        print(f"state={f[3]:02x} temp={f[4] - 30}°C volt={f[5]}V")
    elif f[2] == 0xDD:
        print(f"mode={f[3]} value={f[4]} level={f[5]}")
    elif f[2] == 0xED:
        print(f"FAULT code={f[3]:02x}")

async def main():
    dev = await BleakScanner.find_device_by_filter(
        lambda d, ad: (d.name or "").startswith("Heater"), timeout=15
    )
    if dev is None:
        raise SystemExit("Not found. Is the phone app still connected?")
    async with BleakClient(dev) as client:
        await client.start_notify(NOTIFY, on_notify)
        for _ in range(4):  # BD and DD alternate
            await client.write_gatt_char(WRITE, HEART, response=False)
            await asyncio.sleep(1.5)

asyncio.run(main())
```

This example only polls status. Add control commands deliberately, with the safety rules
above.
