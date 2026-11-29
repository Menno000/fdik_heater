# FDIK Diesel Heater — Home Assistant integration

[![Validate](https://github.com/Menno000/fdik_heater/actions/workflows/validate.yml/badge.svg)](https://github.com/Menno000/fdik_heater/actions/workflows/validate.yml)
[![hacs](https://img.shields.io/badge/HACS-custom-41BDF5.svg)](https://hacs.xyz)
[![Ko-fi](https://img.shields.io/badge/Ko--fi-support-ff5e5b?logo=ko-fi&logoColor=white)](https://ko-fi.com/mennomoon)

Control and monitor Chinese diesel air heaters that use the **`com.xie.parkingheater`**
app, over Bluetooth LE, locally, with no cloud.

Developed against an **FDIK Air Parking Heater, Item No. A5.0** (12–24 V, 5 kW) that
advertises as `Heater5025`.

> **Why this exists.** This heater speaks a protocol that no existing project supports.
> The widely used [`diesel-heater-ble`](https://pypi.org/project/diesel-heater-ble/)
> library implements an `AA55` variant that is **8 bytes and carries a PIN**. These
> heaters use a **6-byte variant with no PIN**. Same two header bytes, completely
> different layout — which is why AirHeaterCC, AirHeaterPro, AirHeaterBLE and the
> existing Home Assistant integrations all connect to the heater and then get nothing
> back. The full protocol is documented in [PROTOCOL.md](PROTOCOL.md).

## Does this fit my heater?

It fits if **`com.xie.parkingheater`** is the app that works for you. Signs that point
this way:

- The heater advertises as `Heater` followed by four digits, with **no `-MAC` suffix**.
- Its BLE advertisement carries **no service UUID**.
- It exposes service `fff0` with `fff2` (write) and `fff1` (notify).
- Other apps connect but show no data.

## What you get

| Entity | Notes |
|---|---|
| Room temperature | whole degrees Celsius |
| Supply voltage | whole volts |
| State | off / heating / cooldown / ventilation |
| Power button | the protocol only has a toggle, same as the panel and the app |
| Up / Down | the app's **+** and **−** |
| Manual mode | the app's *M-mode* |
| Thermostat mode | the app's *TCT-mode* |

**The fuel pump command is deliberately not exposed.** The protocol has one
(`AA 55 03 BB 04 C1`, the app's *Manual oiling*), but pumping diesel is not something
that belongs behind an automation. Prime the heater at the heater.

## Requirements

- Home Assistant with Bluetooth: a local adapter or an **ESPHome Bluetooth proxy**.
- No Python dependencies. The integration uses the Bluetooth stack Home Assistant
  already ships.

## Installation

### HACS (one click)

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Menno000&repository=fdik_heater&category=integration)

The button opens this repository straight in your own HACS. Click **Download**, then
restart Home Assistant.

<details>
<summary>By hand, if the button does not work</summary>

1. HACS → three dots → **Custom repositories**
2. Repository `https://github.com/Menno000/fdik_heater`, category **Integration**
3. Install, then restart Home Assistant.

</details>

### Manual

Copy `custom_components/fdik_heater` into your Home Assistant `config/custom_components`
directory and restart.

## Setup

Settings → Devices & Services → **Add integration** → *FDIK Diesel Heater*.

The heater is usually discovered by name. If it is not, enter the Bluetooth address by
hand — these heaters advertise no service UUID, so automatic discovery is not guaranteed.

## Known limitations

- **One connection at a time.** While your phone is connected, the heater stops
  advertising entirely and Home Assistant cannot reach it. Closing the app is not always
  enough; on Android the process can keep the GATT connection open.
- **Whole numbers only.** The protocol carries no decimals for temperature or voltage.
- **No target temperature.** The protocol has relative up/down, not an absolute setpoint.
- `AA55ED`, a third reply type the app knows about, has never been observed. If your
  heater sends one, please open an issue with the bytes — see PROTOCOL.md.

## Credits

Protocol reverse engineered from the unobfuscated `com.xie.parkingheater` APK and
verified against real hardware over an ESPHome Bluetooth proxy. Full method and all
measurements are in [PROTOCOL.md](PROTOCOL.md).

## Support this work

Nobody had documented this protocol. Finding the right app, pulling it apart and
verifying every byte against a real heater took a full day, and the result is free for
anyone with one of these heaters.

If it saved you an afternoon, or got your heater into Home Assistant where it belongs,
a coffee is genuinely appreciated:

**[☕ Support on Ko-fi](https://ko-fi.com/mennomoon)**

Found a heater this does not work with? Open an issue with the bytes — see
[PROTOCOL.md](PROTOCOL.md) for what to capture. That helps just as much.

## License

MIT
