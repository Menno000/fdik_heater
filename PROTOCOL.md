# FDIK A5.0 — BLE-protocol, volledig ontcijferd

Kachel: **FDIK Air Parking Heater**, Item No. **A5.0**, 12–24 V, 5,0 kW.
BLE-naam **`Heater5025`**, MAC `EC:B1:AC:00:78:57`.
App: **`com.xie.parkingheater` v1.0.1** (Android én iOS).

Ontcijferd 29-11-2026. Alles hieronder is **gemeten of letterlijk uit de app gelezen**,
niet afgeleid — behalve waar expliciet "aanname" staat.

> ⚠️ Dit protocol staat in **geen enkel** openbaar project. De bekende HA-integraties
> (`diesel-heater-ble`, AirHeaterBLE/CC/Pro) kennen het niet en kúnnen deze kachel niet
> bedienen. Zie `WAAROM_INTEGRATIES_FALEN.md`.

## Transport

| | |
|---|---|
| Service | `0000fff0-0000-1000-8000-00805f9b34fb` |
| Schrijven | `0000fff2` (werkt ook op `fff1`) |
| Notificaties | `0000fff1`, CCCD `0x2902` moet expliciet op `01 00` |
| Advertentie | `02 01 06 \| 07 ff ec b1 ac 00 78 57 \| 0b 09 "Heater5025"` |

De advertentie bevat **geen service-UUID**, en de "manufacturer data" (ID `0xB1EC`) is
gewoon het MAC-adres. Automatische herkenning op service-UUID of fabrikant-ID werkt dus
niet; je moet het MAC-adres kennen.

⚠️ Een GATT-**read** van `fff1` loopt vast en verbreekt de verbinding. Niet doen.
⚠️ De kachel accepteert **één verbinding tegelijk** en stopt dan met adverteren.

## Frame-opbouw

```
AA 55 <lengte> <commando> <waarde> <controlegetal>
```

**Controlegetal = som van alle voorgaande bytes, & 0xFF.** Geldt voor zenden én ontvangen.

## Commando's

Letterlijk uit de statische velden van `com.xie.parkingheater.bluetooth.Command`:

| Veld | Frame | Functie | Knop in de app |
|---|---|---|---|
| `HEART` | `AA 55 02 CC 00 CD` | status opvragen | — (automatisch) |
| `START` | `AA 55 03 BB 01 BE` | aan / uit | aan-uitknop |
| `ADD` | `AA 55 03 BB 02 BF` | omhoog | **+** |
| `SUB` | `AA 55 03 BB 03 C0` | omlaag | **−** |
| `YOUBENG` | `AA 55 03 BB 04 C1` | ⛔ brandstofpomp (油泵) | *Manual oiling* |
| `SHOUDONG` | `AA 55 03 BB 05 C2` | handmatige stand (手动) | *M-mode* |
| `HENGWEN` | `AA 55 03 BB 06 C3` | constante temperatuur (恒温) | *TCT-mode* |

⛔ **`AA 55 03 BB 04 C1` pompt brandstof.** Nooit in een automatisering, nooit zonder
dat er iemand bij de kachel staat.

## Antwoord `AA55BD`

```
aa 55 bd 00 32 0c fa
 |  |  |  |  |  |  +-- controlegetal
 |  |  |  |  |  +----- spanning in volt           0x0C = 12  -> 12 V
 |  |  |  |  +-------- kamertemperatuur + 30      0x32 = 50  -> 20 °C
 |  |  |  +----------- toestand                   0x00       -> uit
 |  |  +-------------- antwoordtype BD
 +--+----------------- header
```

**Bevestigd** door de app-schermafbeelding naast de meting te leggen: de app toonde op
datzelfde moment `State Halt`, `PV 12V`, `RT 20°C`.

De temperatuur heeft dus een **vaste offset van 30**, dezelfde conventie als het
ABBA-protocol. Alleen gehele graden en gehele volts.

### Toestandsbyte

Uit `MainActivity.getStatusStr`:

| Waarde | Chinees | Betekenis |
|---|---|---|
| `00` | 停机 tingji | uit / gestopt (*Halt*) |
| `01` | 加热 jiare | verwarmen |
| `02` | 吹冷 chuileng | uitblazen / koelen |
| `04` | 通风 tongfeng | ventileren |
| anders | — | onbekend |

## Antwoord `AA55DD` — bevestiging op een commando

Gevangen 29-11-2026 17:38, direct na het versturen van `START`:

```
aa 55 dd 00 03 03 e2        controlegetal klopt (aa+55+dd+00+03+03 = 0x1E2)
```

De kachel stuurt dit **ongevraagd** als antwoord op een bedieningscommando, niet op
een statusvraag. De betekenis van `00 03 03` is nog onbekend.

⚠️ **Belangrijk voor implementaties:** dit frame komt binnen terwijl je mogelijk op een
statusantwoord wacht. Behandel het niet als status — filter op het type-byte `BD`,
anders slaan alle waarden om naar onbeschikbaar. Precies die fout zat in de eerste
versie van de integratie hier.

## Nog open

**`AA55ED`** is nog nooit waargenomen. De app bevat het sjabloon
`AA 55 ED 02 0A 0B CS`; `MainActivity$mReceive$1.onReceive` behandelt het als derde
antwoordtype. Vermoedelijk komt het pas als de kachel echt draait (verwarmen/uitblazen).

Ook nog niet waargenomen: de toestandswaarden `01` verwarmen, `02` uitblazen en
`04` ventileren. Alleen `00` (uit) is tot nu toe echt gezien.

## Hoe dit ontcijferd is

1. De werkende app gevonden op een oude Galaxy S8+ via `adb shell pm list packages`.
2. APK getrokken: `adb pull /data/app/com.xie.parkingheater-*/base.apk`.
3. De app is **niet geobfusceerd**. Klassen: `bluetooth/Command`, `Constant`, `DataUtil`,
   `MyBleService`.
4. Zelf een minimale DEX-lezer geschreven (`tools/dexread.py`, `tools/statics.py`) omdat
   er geen jadx of androguard beschikbaar was. `statics.py` leest de `encoded_array` met
   de statische veldwaarden — daar staan de commandoframes letterlijk in.
5. Geverifieerd op de echte kachel via de ESPHome BLE-proxy (`tools/poll_via_proxy.py`).

## Praktische valkuilen (allemaal zelf tegengekomen)

- **De app blijft de verbinding vasthouden** nadat je hem sluit; het proces blijft als
  GATT-client geregistreerd. `adb shell am force-stop com.xie.parkingheater` lost dat op.
  Zolang de telefoon verbonden is, **adverteert de kachel niet** en kan niemand anders hem
  vinden.
- `aioesphomeapi`: gebruik `subscribe_bluetooth_le_raw_advertisements`, niet de gewone
  variant (die geeft niets). `bluetooth_device_connect` heeft de `feature_flags` van de
  proxy nodig (`(await cli.device_info()).bluetooth_proxy_feature_flags`) en
  `has_cache=False`.
- Schrijf de CCCD zelf; `start_notify` alleen is niet betrouwbaar. Met retries, want hij
  faalt soms.
- Op −71 tot −80 dBm valt de link regelmatig weg. Een run waarin álle writes falen met
  `BluetoothGATTAPIError` telt niet — herhaal de meting.
