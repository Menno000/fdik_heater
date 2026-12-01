# FDIK A5.0 — BLE protocol

Heater: **FDIK Air Parking Heater**, Item No. **A5.0**, 12–24 V, 5.0 kW.
BLE name **`Heater5025`**, MAC `EC:B1:AC:00:78:57`.
App: **`com.xie.parkingheater` v1.0.1** (Android and iOS).

First decoded 29-11-2026, extended 01-12-2026 after the first real burn test.

Every statement below carries one of three labels:

- **measured**: seen on the real heater
- **from the app**: read literally from the APK
- **assumption**: not yet confirmed

> As far as I could find, no other public project documented this protocol before.
> The known Home Assistant integrations and apps (`diesel-heater-ble`, AirHeaterBLE,
> AirHeaterCC, AirHeaterPro) implement an **8-byte `AA55` variant with a PIN**. This
> heater uses a **6-byte variant with no PIN**. The header bytes are the same and the
> layout is completely different. That is why those apps connect, write successfully,
> and never get a reply.

## Transport

| | |
|---|---|
| Service | `0000fff0-0000-1000-8000-00805f9b34fb` |
| Write | `0000fff2` (writing to `fff1` also works) |
| Notify | `0000fff1`; the CCCD `0x2902` must be set to `01 00` explicitly |
| Advertisement | `02 01 06 \| 07 ff ec b1 ac 00 78 57 \| 0b 09 "Heater5025"` |

**Measured.** The advertisement carries **no service UUID**. The "manufacturer data"
(ID `0xB1EC`) is just the MAC address. Discovery by service UUID or manufacturer ID
therefore does not work. Match on the local name (`Heater*`) or use the MAC address.

⚠️ **Measured.** A GATT **read** of `fff1` hangs and drops the connection. Do not read it.

⚠️ **Measured.** The heater accepts **one connection at a time**. While a client is
connected, it stops advertising.

## Frame format

```
AA 55 <length> <command> <value> <checksum>
```

**Checksum = sum of all preceding bytes, & 0xFF.** This holds in both directions
(measured on every frame).

## Commands

**From the app:** the static fields of `com.xie.parkingheater.bluetooth.Command`.

| Field | Frame | Function | Button in the app |
|---|---|---|---|
| `HEART` | `AA 55 02 CC 00 CD` | status request | — (sent automatically) |
| `START` | `AA 55 03 BB 01 BE` | on / off toggle | power button |
| `ADD` | `AA 55 03 BB 02 BF` | up | **+** |
| `SUB` | `AA 55 03 BB 03 C0` | down | **−** |
| `YOUBENG` | `AA 55 03 BB 04 C1` | ⛔ fuel pump (油泵) | *Manual oiling* |
| `SHOUDONG` | `AA 55 03 BB 05 C2` | manual mode (手动) | *M-mode* |
| `HENGWEN` | `AA 55 03 BB 06 C3` | thermostat mode (恒温) | *TCT-mode* |

⛔ **`AA 55 03 BB 04 C1` runs the fuel pump.** Never put it in an automation, and never
send it without someone standing at the heater. The integration deliberately does not
expose it.

There is no absolute setpoint command. Target temperature and level can only be changed
with relative **+** / **−** steps.

## Replies

The heater sends three reply types, all on `fff1`. **From the app:**
`MainActivity$mReceive$1.onReceive` dispatches on the third byte.

| Type | Content | When |
|---|---|---|
| `BD` | state, room temperature, voltage | in reply to `HEART` |
| `DD` | mode, target temperature or level, level | in reply to `HEART`, alternating with `BD`; also right after a command |
| `ED` | fault code | when there is a fault |

### `AA55BD` — status

```
aa 55 bd 00 32 0c fa
 |  |  |  |  |  |  +-- checksum
 |  |  |  |  |  +----- supply voltage in volts   0x0C = 12  -> 12 V
 |  |  |  |  +-------- room temperature + 30     0x32 = 50  -> 20 °C
 |  |  |  +----------- state                     0x00       -> off
 |  |  +-------------- reply type BD
 +--+----------------- header
```

**Measured.** Confirmed by comparing this capture with an app screenshot taken at the
same moment. The app showed `State Halt`, `PV 12V` and `RT 20°C`.

Temperature has a **fixed offset of 30**, the same convention as the ABBA protocol.
Values are whole degrees and whole volts only.

**From the app.** This is also the only temperature the app shows (`tvWendu`, fed by
byte 4). **Burner temperature is not sent over BLE at all.** It appears only on the
heater's own panel.

#### State byte

**From the app:** `MainActivity.getStatusStr`.

| Value | Chinese | Meaning | Seen on hardware |
|---|---|---|---|
| `00` | 停机 | off / halted (*Halt*) | **measured** |
| `01` | 加热 | heating | **measured** 01-12 |
| `02` | 吹冷 | cooldown | **measured** 01-12 |
| `04` | 通风 | ventilation | **not yet** |
| other | — | unknown | — |

**Measured on 01-12-2026:**

- **Heating.** State `01` appears from the first status reply after switching on. There
  is no separate start-up state. Supply voltage drops from 12 to 11 V while the glow
  plug and pump draw current.
- **Cooldown.** After switching off, state `02` lasted about 4.5 minutes, then the state
  went back to `00`. Sample frame: `aa 55 bd 02 32 0b fb`, which is cooldown at 20 °C
  and 11 V.

### `AA55DD` — mode and level

```
AA 55 DD <mode> <value> <level> CS
```

**From the app:** `MainActivity$mReceive$1.onReceive`.

| Mode | Chinese | `value` | `level` |
|---|---|---|---|
| `00` | 手动, manual (*M-mode*) | the level (档) | 1–6 |
| `01` | 恒温, thermostat (*TCT-mode*) | **target temperature in °C, no offset** | 1–6 |
| other | 未知 | unknown | — |

`level` is the H-number on the heater's display.

**Measured:**

| Frame payload | Meaning |
|---|---|
| `00 03 03` | manual, level 3 |
| `00 02 02` | manual, level 2 |
| `01 1f 03` | thermostat, target 31 °C, level 3 |
| `01 1e 06` | thermostat, target 30 °C, level 6 |
| `01 1c 03` | thermostat, target 28 °C, level 3 (the heater then raised the level to 4 on its own) |

**Measured.** `DD` alternates with `BD` and is **not** an acknowledgement:

- **Alternation.** While idle and while heating, the heater answers successive `HEART`
  requests alternately with `BD` and `DD`.
- **Cooldown.** During cooldown, only `BD` came back and no `DD`.
- **Echo.** The `DD` that arrives **directly after a control command** echoes the button
  press and does not reflect the real level. For example, pressing off gave
  `dd 01 11 05`, which matched neither the level before nor after. The next regular `DD`
  is correct again.

⚠️ **Implementations must handle both frame types.** A parser that only accepts `BD`
marks temperature and voltage as unavailable on every other poll. Keep the last `BD`
values and treat `DD` as a separate source of mode and level. The first release of this
integration had exactly that bug; v0.2.0 fixes it.

**Measured, cause unknown.** Twice, the first press of *thermostat mode* did nothing and
the second press worked.

### `AA55ED` — fault

```
AA 55 ED <code> .. .. CS
```

**From the app:** `MainActivity$mReceive$1.onReceive`, which maps the code to text.

| Code | Fault |
|---|---|
| `02` | supply voltage out of range |
| `03` | glow plug failure |
| `04` | fuel pump failure |
| `05` | overheating |
| `06` | fan failure |
| `08` | flameout (熄火) |
| `09` | temperature sensor failure |
| `0A` | ignition failed |
| other | unknown |

The app also contains a template `AA 55 ED 02 0A 0B CS`. What the bytes after the code
mean is unknown.

**Not yet measured.** No fault has occurred yet, so no `ED` frame has been captured from
the heater. If your heater sends one, please open an issue with the raw bytes.

## How this was decoded

1. **Found the working app.** It was on an old Android phone (`adb shell pm list packages`).
2. **Pulled the APK.** `adb pull /data/app/com.xie.parkingheater-*/base.apk`.
3. **Read the code.** The app is **not obfuscated**. The relevant classes are
   `bluetooth/Command`, `Constant`, `DataUtil`, `MyBleService` and `MainActivity`.
   - The command frames are stored literally in the static field values of `Command`.
   - The reply handling is in `MainActivity$mReceive$1.onReceive`.
   - The fault and state texts are in the app's string resources.
   - These were read with a small self-written DEX reader and Dalvik disassembler. Any
     standard tool such as jadx shows the same code.
4. **Verified on real hardware.** Each command and reply type was checked on the heater
   through an ESPHome Bluetooth proxy. This included a full burn cycle (on, heating,
   off, cooldown, off) on 01-12-2026.

## Practical pitfalls (all measured)

- **The app holds the connection.** The app keeps the connection open after you close
  it, because the process stays registered as a GATT client. Use
  `adb shell am force-stop com.xie.parkingheater` to release it. While the phone is
  connected, the heater does not advertise and nobody else can find it.
- **`aioesphomeapi` advertisements.** Use `subscribe_bluetooth_le_raw_advertisements`.
  The regular variant returns nothing.
- **`aioesphomeapi` connect.** `bluetooth_device_connect` needs the proxy's
  `feature_flags`, from `(await cli.device_info()).bluetooth_proxy_feature_flags`, and
  `has_cache=False`.
- **Write the CCCD yourself.** `start_notify` alone is not reliable. Retry the write,
  because it occasionally fails.
- **Weak signal.** At −71 to −80 dBm the link drops regularly. A run in which every
  write fails with `BluetoothGATTAPIError` says nothing about the protocol. Repeat the
  measurement.
