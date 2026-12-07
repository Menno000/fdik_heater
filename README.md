<h1 align="center">FDIK Diesel Heater — Home Assistant integration</h1>

<p align="center">
  <a href="https://ko-fi.com/mennomoon">
    <img src="https://storage.ko-fi.com/cdn/kofi3.png?v=3" alt="Buy Me a Coffee at ko-fi.com" height="80">
  </a>
</p>

<p align="center">
  <b>Nobody had documented this protocol. Now it is, and your heater works in Home Assistant.</b><br>
  Tracking down the right app, pulling it apart and verifying every byte against a real
  heater took a full day.<br>If that saved you one, a coffee keeps this going. ☕
</p>

<p align="center">
  <a href="https://github.com/Menno000/fdik_heater/actions/workflows/validate.yml"><img src="https://github.com/Menno000/fdik_heater/actions/workflows/validate.yml/badge.svg" alt="Validate"></a>
  <a href="https://hacs.xyz"><img src="https://img.shields.io/badge/HACS-default-41BDF5.svg" alt="HACS default"></a>
  <img src="https://img.shields.io/github/v/release/Menno000/fdik_heater" alt="Release">
  <img src="https://img.shields.io/github/license/Menno000/fdik_heater" alt="License">
</p>

---

> [!IMPORTANT]
> **The heater accepts only one Bluetooth connection at a time.**
> Your phone app and Home Assistant cannot be connected together. While the phone is
> connected, the heater stops advertising and Home Assistant cannot reach it. Closing the
> app is not always enough: on Android the app can keep the connection open in the
> background. Force-stop the app, or turn Bluetooth off on the phone.

Control and monitor Chinese diesel air heaters that use the **`com.xie.parkingheater`**
app, over Bluetooth LE, locally, with no cloud.

Developed against an **FDIK Air Parking Heater, Item No. A5.0** (12–24 V, 5 kW) that
advertises as `Heater5025`.

> **Why this exists.** This heater speaks a protocol that no existing project supported.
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
| Mode | manual / thermostat |
| Level | 1–6, the H-number on the heater's display |
| Target temperature | only in thermostat mode |
| Fault | none, or what went wrong: ignition failed, flameout, glow plug, fuel pump, fan, overheating, voltage, temperature sensor |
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

### HACS

This integration is in the default HACS store.

1. Open **HACS** in Home Assistant.
2. Search for **FDIK Diesel Heater** and click **Download**.
3. Restart Home Assistant.

Or open it directly in your own HACS:

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Menno000&repository=fdik_heater&category=integration)

### Manual

Copy `custom_components/fdik_heater` into your Home Assistant `config/custom_components`
directory and restart.

## Setup

**First close the phone app** (see the note at the top), then:
Settings → Devices & Services → **Add integration** → *FDIK Diesel Heater*.

The heater is usually discovered by name. If it is not, enter the Bluetooth address by
hand — these heaters advertise no service UUID, so automatic discovery is not guaranteed.

## Known limitations

- **One connection at a time.** Phone app or Home Assistant, never both. See the note at
  the top.
- **Whole numbers only.** The protocol carries no decimals for temperature or voltage.
- **No absolute setpoint.** You can read the target temperature, but only change it with
  up/down, the same as the panel and the app.
- **No burner temperature.** The heater's own display shows it, but it is not sent over
  Bluetooth. The app does not show it either.

> **Tip:** the *Fault* sensor makes a good automation trigger, for example a phone
> notification when ignition fails.

## AI agent skill

[`skills/fdik-heater-ble/SKILL.md`](skills/fdik-heater-ble/SKILL.md) packs the protocol,
the safety rules and the known pitfalls into a skill for AI coding agents such as Claude
Code, Codex and Cursor. Copy the `fdik-heater-ble` folder into your agent's skills
directory (for Claude Code: `~/.claude/skills/` or `.claude/skills/` in a project) and
the agent knows how to talk to the heater.

## Credits

Protocol reverse engineered from the unobfuscated `com.xie.parkingheater` APK and
verified against real hardware over an ESPHome Bluetooth proxy. Full method and all
measurements are in [PROTOCOL.md](PROTOCOL.md).

## Support this work

<a href="https://ko-fi.com/mennomoon">
  <img src="https://storage.ko-fi.com/cdn/kofi3.png?v=3" alt="Buy Me a Coffee at ko-fi.com" height="64">
</a>

Found a heater this does not work with? Open an issue with the bytes — see
[PROTOCOL.md](PROTOCOL.md) for what to capture. That helps just as much.

## Supporters

Thank you to everyone who has bought me a coffee. Supporters are listed here with the
name they show publicly on Ko-fi.

*No one yet. Be the first.*

## License

MIT
