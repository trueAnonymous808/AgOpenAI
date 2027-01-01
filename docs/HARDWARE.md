# Installation help: checked hardware facts

Collected 2026-12-31. Nothing here was tried on real hardware during this collection.

## How to read this file

Every fact ends with a confidence letter and a source key.

| Letter | Meaning |
|---|---|
| **S** | read in the schematic, netlist or firmware source |
| **M** | maker's or project's own documentation |
| **F+** | forum, several people |
| **F1** | forum, one person |

"not found" means it was looked for and not found. Do not fill it with a guess.

Source keys (full address = key + rest):

- `DOCS:` https://docs.agopengps.com/
- `FORUM:` https://discourse.agopengps.com/t/
- `STD:` https://github.com/AgOpenGPS-Official/Board_Teensy_AiO-Standard-v4 , folder `PCB Build/AIO v4.5 Std/`
- `MIC:` https://github.com/AgOpenGPS-Official/Board_Teensy_AiO-Micro-v4 , folder `PCB Build/AIO v4.5 Micro/`
- `BOARDS:` https://github.com/AgOpenGPS-Official/Boards (commit c8a3da7)
- `FW:` local repo `AOGConfigOMatic/FirmwareSource/`. These are **modified** firmwares (network update, GNSS bridge, steer safety added), see `FW:README.md`
- `AOW:` local repo `AgOpenWeb/`
- `V41PDF` FORUM forum upload https://discourse.agopengps.com/uploads/short-url/cBL0Kw3tQiP8f8YRoSF1qxCfM6C.pdf ("PCB V4.1 Ampseal Pinout", June 2023 Rev 1.01)

---

## A. The box (All-in-One board, "AiO")

### Versions

| Version | How to tell | Notes | Conf. / source |
|---|---|---|---|
| v2.x (2.4 / 2.5), Standard or Micro | has room for **two** CAN transceivers; AMPSEAL 18/19 = second CAN | older, weaker tracks | M `DOCS:hardware/steering-options/canbus/`, `DOCS:hardware/boards/all-in-one-boards/v2-issues-and-fixes/` |
| v4.x Standard (4.1 ... 4.5) | takes the standard-size F9P board (SimpleRTK2B); room for one CAN transceiver; more LEDs, stronger tracks | v4.1 Std needs a track cut for 24 V motors, v4.5 does not | M `DOCS:hardware/boards/all-in-one-boards/choosing-and-ordering/`, `.../v4-issues-and-fixes/` |
| v4.x Micro | takes SimpleRTK2B **Micro** boards (XBee shape); has an on-board fuse holder | same functions as Standard | M same page; S `MIC:` schematic and BOM |
| v5.0a ("AiO 26" firmware) | not found | firmware repo exists, schematic and AMPSEAL pinout **not found** | M https://github.com/AgOpenGPS-Official/Firmware_Teensy_AiO_26 ; https://github.com/m-elias/AOG-AiO-RVC-100hz |
| Clones / other makers' boards | not found | may use another pinout; do not assume | not checked |

- Exact silk-screen marking that names each version: **not found**.
- The Keya, CANBUS and normal firmwares are different programs; a firmware for another board uses other pins and the motor may move unexpectedly. S `AOW:Shared/AgOpenWeb.RemoteServer/wwwroot/js/agio.js:17-18`

### What is on a v4.5 board (one sentence each)

| Part | What it does | Conf. / source |
|---|---|---|
| Teensy 4.1 (with Ethernet) | the microcontroller: reads the sensors and drives the steering. | M `DOCS:hardware/components/teensy-4-1/` |
| ADS1115 | 16-bit converter that reads the wheel angle sensor (WAS). | S `STD:` schematic p.2 |
| Cytron MD13S (plugs on) | motor driver for a steering motor or an add-on valve block; 6-30 V, 13 A continuous, 30 A peak for 10 s, inputs 3.3/5 V. | M Cytron manual https://www.electrokit.com/upload/product/41018/41018267/MD13S%20User's%20Manual.pdf |
| BNO085 IMU (plugs on) | measures roll, pitch and heading; wired by I2C (address 0x4A or 0x4B), jumper for serial "RVC" mode. | S `STD:` p.4; M BNO08x datasheet https://www.ceva-ip.com/wp-content/uploads/BNO080_085-Datasheet.pdf |
| u-blox F9P sockets (1 or 2), or UM982 / Bynav socket (Std) | holds the GNSS receiver(s). | S `STD:` p.5 |
| Ethernet socket (RJ45) | link to the tablet/PC. | S `STD:` p.1 |
| MCP2562 | CAN transceiver (one channel on v4.x), with a 120 ohm resistor behind jumper JP2. | S `STD:` p.8 |
| TC4427 | driver used only for a Danfoss valve (needs jumpers). | M `DOCS:hardware/steering-options/danfoss-valve/` |
| ACS712-05B | current sensor in the Cytron supply line. | S `STD:` p.10 |
| Optocouplers | isolate steer, work and remote inputs and the speed pulse output. | S `STD:` p.6 |
| Lock output transistor (IRF5305) | switches 12 V on AMPSEAL pin 7 while steering is engaged. | S `STD:` p.3; M V41PDF |
| Regulators (Std) | two K7805M-1000R3 (GNSS 5 V; Teensy and IMU 5 V) and one MC7805 (5 V for the WAS). | S `STD:` p.1 and BOM |
| Regulators (Micro) | K7805M (Teensy/IMU 5 V), K7803M (3.3 V), MC7805 (WAS 5 V). | S `MIC:` schematic and BOM |
| Status LEDs | PWR/ETH, GPS/RTK, AS/ACT, red or green. | M `DOCS:hardware/boards/all-in-one-boards/reading-leds/` |

- Relays on the AiO board: none in the v4.5 parts list. A relay for a valve or for motor freewheel is **external**, switched by pin 7. S `STD:` BOM; M `DOCS:hardware/steering-options/hydraulic-valve/`
- Machine/section relays are a separate board. M `DOCS:hardware/boards/implement-boards/`

### Fuses and supply

- Supply: 12 V from the tractor on pin 22 ("+12v in"). M `DOCS:hardware/boards/all-in-one-boards/pinout/`
- Micro v4.5: fit a Mini ATO blade fuse in the holder. **Value: not found.** M `MIC:READ ME.txt`
- Standard v4.5: no fuse holder found in its BOM or schematic, so fuse the feed outside the box. S `STD:` BOM
- Pin 18 (separate Cytron supply): fuse max 10 A. M `DOCS:hardware/steering-options/diy-motor/`, V41PDF
- Pin 22 fuse value: not given ("appropriate"). M pinout page, V41PDF
- Pin 20 (12 V out): at most 1 A. M pinout page
- 24 V on pin 22: **not found** that it is allowed. Treat pin 22 as 12 V. 12/24 V is named only for the motor supply (pin 18). M V41PDF
- LED18 on the Std board is labelled "INVERTED 12V!" (lights if the supply is the wrong way round). S `STD:` p.1
- Draw: board with GNSS about 2.5 W (0.2 A at 12 V); with motor allow 3 A. M `DOCS:hardware/boards/all-in-one-boards/electrical-testing-and-validation/`
- **Never have USB connected to the Teensy and 12 V on the board at the same time** (unless the Teensy's power track is cut or a USB isolator is used). M same page

---

## B. AMPSEAL 23-pin connector

Header on the board: TE 776087-1. Plug on the harness: TE 770680-1. S `STD:` BOM; M `DOCS:hardware/boards/all-in-one-boards/other-pieces/`

### How the pins are numbered

Looking **into the board's header, pins facing you**, orientation as in the project's picture (M `STD:Ampseal pinout.jpg`, the Micro file is the same picture):

```
   1   2   3   4   5   6   7   8      top row
     9  10  11  12  13  14  15        middle row
  16  17  18  19  20  21  22  23      bottom row
```

- The docs' Keya wiring drawing uses the same view: pin 16 is leftmost in the bottom row. M `DOCS:hardware/steering-options/keya-motor/`
- The **wire side (back) of the harness plug** has the same left-right order. This is derived from geometry, **not read in any source**. The **mating face** of the plug is mirrored.
- The testing page says the WAS 5 V is the "rightmost visible pin on the ampseal from the back" (M electrical-testing page). "Back" is not defined and can seem to contradict the drawing. **Before connecting anything, find pin 1 with a meter (5 V against ground) and check the numbers moulded on the plug.**
- Ground pins 4, 21 and 23 are common. M pinout page

### B1. AiO v4.5, Standard and Micro (identical on pins 1-23)

Source (S): netlist read from `STD:EasyEDA files/SCH_AIO v4 Std 2024-02-05.json` and `MIC:EasyEDA files/SCH_AIO v4 Micro 2024-02-05.json`, part J2. Cross-check (M): `Ampseal pinout.jpg` in the same folders.

| Pin | Net name | Goes to | Notes (M = pinout page / V41PDF unless marked) |
|---|---|---|---|
| 1 | 5v_WAS | WAS supply | 5 V output |
| 2 | WAS_H | WAS signal | single-ended or differential "+"; 0-5 V |
| 3 | WAS_L | differential "-" | normally not used; 0-5 V |
| 4 | GND | WAS ground | |
| 5 | LEFT | motor wire / valve / Danfoss signal | Cytron output |
| 6 | RIGHT | motor wire / valve | Cytron output |
| 7 | LOCK | valve lock relay, freewheel relay, Danfoss supply | switched 12 V when engaged, as long as "Invert relays" is off; with it on it is the other way round: 12 V while it does **not** steer. S `FW:AIO_v4_Firmware/Autosteer.ino:470-479,500-509` |
| 8 | SteerPin | steer switch or button | other side to ground |
| 9 | WorkPin | work switch (on/off, not momentary) | other side to ground |
| 10 | Pres/Rem | pressure sensor or count (turn) sensor | jumper chooses; 0-5 V max with "pressure" |
| 11 | A12B | Teensy A12 through a jumper | unprotected, 3.3 V logic |
| 12 | A13B | Teensy A13 through a jumper | unprotected, 3.3 V logic |
| 13 | A14B | Teensy A14 through a jumper | unprotected, 3.3 V logic |
| 14 | SPEED+ | speed pulse out + | |
| 15 | SPEED- | speed pulse out - | |
| 16 | CanH1 | CAN high | |
| 17 | CanL1 | CAN low | |
| 18 | CYTRON_AUX (Std) / Cytron_PWR (Micro) | separate motor supply 12/24 V | fused max 10 A, with isolation switch; works only if the board is set to take it |
| 19 | (no net) | not connected | |
| 20 | +12v_board | 12 V out | max 1 A |
| 21 | GND | ground | |
| 22 | +12v_in | battery + | fused, with isolation switch |
| 23 | GND | battery - | |

Differences between sources for v4:

- The docs pinout page calls pin 6 "Right/Lock" and says lock "was only available on v2.5 and lower". The v4.5 netlist and V41PDF have **pin 6 = Right, pin 7 = Lock**. Follow the netlist.
- **v4.1 Standard:** a track has to be cut before 24 V go on pin 18, it touches the 12 V input. M `DOCS:hardware/boards/all-in-one-boards/v4-issues-and-fixes/`
- The setup of pin 18: the Micro needs a wire from "Pwr" to either "12V power for Cytron" (from the fused input) or "Pin 18". The Std READ ME says pin 18 is ready as delivered, and pin 22 needs two pads soldered. M `MIC:READ ME.txt`, `STD:READ ME.txt`
- V41PDF says "Do Not Use" for 11, 12, 13 and 19.
- The boards also have a footprint for a 12-pin DT13-12PA connector instead of the AMPSEAL. **Its pin order differs between Std and Micro.** Never use the table above for it. S both netlists

### B2. AiO v4.1

V41PDF (M) agrees with B1 on every pin it names.

### B3. AiO v2.x (2.4 / 2.5)

Sources (M): `DOCS:hardware/boards/all-in-one-boards/pinout/` and `BOARDS:TeensyModules/AIO v2.5/All In One Board Help.pdf`. No netlist for the v2.4 Std/Micro boards was read.

| Pins | Same as B1? |
|---|---|
| 1-5, 7-15, 20-23 | same names |
| 6 | "Lock/Right" (chosen by a jumper on the board) |
| 16 / 17 | CAN1 high / low |
| 18 | **CAN2 high** (on v4 this is motor power!) |
| 19 | **CAN2 low** |

24 V for the motor go to a screw terminal of its own ("24v IN", U23 in the v2.4 parts list) with a jumper (JP4), **never to pin 18**. The diode at the normal input carries 3 A; a 12 V motor of 5-6 A needs extra wires.
M parts lists in `BOARDS:TeensyModules`, `DOCS:hardware/boards/all-in-one-boards/v2-issues-and-fixes/`

**Disagreement, dangerous:** the file `BOARDS:TeensyModules/AIO v2.5/EasyEDA/*.zip` (title "Micro v2" / "Micro V3.0 Basic Motor") shows pin 16 as "24V Cytron Power IN" in the schematic, and pins 16-19 unconnected on its PCB. S. Identify the board before plugging CAN or power into 16.

### B4. v5.0a

**Not found.** Give no pin numbers for it.

---

## C. Wheel angle sensor (WAS)

### Types

| Sensor | Wiring to AMPSEAL (sensor pin → AMPSEAL) | Conf. |
|---|---|---|
| Land Rover height sensor (e.g. RQH100030), "popular and cheap" | 5 → 1 (5 V), 4 → 2 (signal), 1 → 4 (GND) | M `DOCS:hardware/components/wheel-angle-sensor/` |
| Kyocera AVX 9168000010 (Hall) | 1 → 1, 4 → 2, 2 → 4 | M same |
| Kyocera AVX 9197000010, with arm (Hall) | 5 → 1, 4 → 2, 1 → 4 | M same |
| John Deere RE575331 (Sensata 9360), spring loaded so it takes up slack | pinout: see picture on the page | M same |
| Linear displacement sensor along the steering ram (combines) | must be longer than the exposed ram travel, or it is torn out | M same |
| Sensor already on the tractor / CAN-bus steering | may be usable; CAN steering needs no own WAS | M same, `DOCS:hardware/steering-options/` |

Check the plug of the sensor you actually have; a wrongly pinned plug is a known problem. M same page

### Electrical

- Supply: 5 V from pin 1. S `STD:` p.1-2
- Signal: keep within 0-5 V. The input has 1.5 kohm series resistor, 10 nF and clamp diodes to the 5 V rail. S `STD:` p.2
- Typical: about 2.5 V straight ahead, 0.5 V at one end, 4.5 V at the other, changing smoothly. F1 `FORUM:983` (BrianTee_Admin)
- Some sensors are open (IP40): not waterproof. F1 `FORUM:983` (Kaupoi)

### Where to mount

| Machine | Advice | Conf. |
|---|---|---|
| Front axle with kingpins | in/on top of the kingpin, under the kingpin, or a linkage from the knuckle; all are used | F+ `FORUM:wheel-angle-sensor-installation-examples-lots-of-pictures/10163` |
| Kingpin, John Deere | spring-loaded Deere sensor inside the kingpin | F1 `FORUM:10163` page 3 (WildBuckwheat) |
| Steering cylinder (incl. double-ended) | linear sensor alongside the ram. Specific advice for a double-ended cylinder: **not found** | M WAS page. One forum caveat: on a suspended axle the piston may rotate and disturb it, F1 `FORUM:10163` page 3 |
| Articulated | short arm on the sensor, linked far from the pivot so the sensor uses its range; link bar long enough for the two halves to roll differently | F1 `FORUM:983` (Larsvest) |
| Tracked | no wheel angle to measure. Reported ways: sensor on the steering wheel; or imitate the factory steering-wheel sensors (JD 8000T); no standard recipe | F+ `FORUM:1906`, `FORUM:7526/9` (works on JD 8320T), `FORUM:3336/14` (idea only) |
| Four-wheel steer | **not found** | |

### Linkage rules

| Rule | Why | Conf. |
|---|---|---|
| Arm, link and axle form a parallelogram (sensor arm pivot matched to the axle pivot) | otherwise left and right read differently and steering struggles | F1 `FORUM:16235/11` (greenex94). A planning tool: `FORUM:21062` |
| Sensor mid-voltage with wheels straight | the software zero cannot correct a mount that is far off | F1 `FORUM:step-by-step-guide-for-beginners/202`; 2.5 V: F1 `FORUM:983` |
| Use a good part of the sensor's range (half of it is used successfully) | more counts per degree | F1 `FORUM:10163` page 3 (WildBuckwheat), `FORUM:983` |
| No play | the sensor is how the program knows the wheel angle; a loose one is named as a cause of steering running away | S `AOW:Shared/AgOpenWeb.Services/AutoSteer/AutoSteerService.cs` (runaway message); spring-loaded sensor takes up slack: M WAS page |
| Protect sensor and wires from mud, stones, water | exposed fixed wires are damaged | F1 `FORUM:10163` page 3 (clbarclay) |

### What goes wrong

- Broken wire / dead converter: the modified firmware cuts steering after 3 bad reads (single-ended: raw below 20 or above 14000). Differential mode can only detect a converter that does not answer. S `FW:common/AogSteerSafety.h:27-60`. **Original firmware may not do this.**
- Sensor reversed: angle reads the wrong sign. Left turn must read negative, right positive; fix with "Invert WAS". S `FW:AIO_v4_Firmware/Autosteer.ino:429-441`
- Motor or WAS the wrong way round: wheels run away from the target; AgOpenWeb switches steering off and says to check Invert Motor / Invert WAS. S `AOW:...AutoSteerService.cs` `TellRunaway`
- Sensor off centre: tractor drives straight but offset from the line. F1 `FORUM:202`

### Counts per degree and zero

- angle = (raw - 6805 ± zero offset) / counts per degree; left (negative) angles are then multiplied by the Ackermann factor. Raw is about 0 at 0 V and 13333 at 5 V. S `FW:AIO_v4_Firmware/Autosteer.ino:435-446`, `FW:common/AogSteerSafety.h:27-30`
- Zero: drive straight, press "Zero WAS" (">0<" in AgOpenGPS). M `DOCS:software/agopengps-orientation/auto-steer/`; S `AOW:...wwwroot/js/wizards.js` (step `was`)
- Counts per degree: higher value = program shows fewer degrees per sensor change. Range 1-255. Set it by driving a circle: the program computes the real angle from the diameter (AgOpenGPS "REC"; AgOpenWeb wizard step "cpd", RTK fix recommended, about 5 km/h). M auto-steer page; S `AOW:...wizards.js`, `i18n/en.json:423`
  - Note: the docs page words it "the higher the value, the further the wheels turn for each degree". Both describe the same setting.
- Circle formula by hand (bicycle model, with wheelbase): F1 `FORUM:2518`

---

## D. GNSS antenna

### One or two

- One antenna + IMU performs very well and is the advised start; two antennas help at low speed. M `DOCS:hardware/components/gnss-receivers/`
- One antenna: heading is only known while moving. M `DOCS:software/agopengps-orientation/configuration/`
- Dual: two receivers and antennas, or a UM982 with two antennas; no IMU needed. M `DOCS:hardware/what-to-buy/`, `.../imu-inertial-measurement-unit/`

### Where

- Outside, clear view of the sky. M `DOCS:troubleshooting/`
- Flat metal under the antenna, about DVD size, for the small patch type (ANN-MB). M `DOCS:hardware/components/choosing-an-antenna/`; the ANN-MB1 is measured on a 12 cm ground plane, M datasheet https://cdn.sparkfun.com/assets/3/3/3/8/d/ANN-MB1_DataSheet_UBX-21005551.pdf
- Required distance from roof edges, other metal, beacons or radio antennas: **not found**.
- Front/back position, **forum disagrees** (F+ `FORUM:gps-antenna-placement/16121`, `FORUM:390`):
  - as far forward on the roof as possible (some; an AG Leader installer's advice)
  - mid-roof just forward of the rear axle, as factory systems (NorthernFarmer)
  - directly above the fixed axle, easiest to measure (chazawalla)
  - over the pivot gives slow distance feedback; over the front wheels gives quick feedback (BrianTee, for Pure Pursuit)
- Tall loose cab (suspended): one user got better results with antennas on the hood. F1 `FORUM:20679`
- Cable: ANN-MB1 comes with 5 m RG-174 and SMA plug (about 7 dB loss L1). M datasheet above. A short SMA extension is used to reach a standard F9P on the board. M `.../other-pieces/`

### The three numbers the program needs

| Setting | How to measure | Why | Conf. |
|---|---|---|---|
| Antenna height | ground to antenna | with roll, corrects the sideways lean on slopes | M configuration page |
| Pivot distance | antenna to the pivot axle, plus = ahead, minus = behind. Tractor: rear axle; harvester: front axle; articulated: the joint between the two halves (so AgOpenOS counts it; its picture showed the front axle up to 26.12.31.5) | guidance is calculated from that point | M same |
| Offset | antenna to the centre line, left or right. Dual: the position antenna is the **right** one | so the line is under the tractor's middle | M same; `AOW:...i18n/en.json:159-160` |

Also needed: wheelbase (front to rear axle). M same

### Dual antenna

- At least 150 cm apart. M `DOCS:hardware/components/gnss-receivers/`
- Usual layout across the roof (left/right): right antenna = position (board socket "Single/Dual-Right"). M configuration page; S `STD:` p.5
- UM982 across the cab: set heading offset 90 in the receiver and keep the app's dual heading offset at 0; enter the measured baseline (cm). 90° wrong reads as driving sideways, 180° wrong as reversing. S `AOW:Docs/GPS_RECEIVERS.md:98-119`; `AOGConfigOMatic/AOGConfigOMatic/ConfigUM982D.txt:8-11`
- Across or along? Across gives roll, along gives steadier heading. F1 `FORUM:390/26`

---

## E. The box and the IMU

- IMU on the board upright/level, its X or Y axis lined up with the driving direction; 0, 90, 180 or 270 degrees are possible, then choose X/Y and invert in software. M `DOCS:hardware/components/imu-inertial-measurement-unit/`
- AgOpenWeb asks to check the IMU is mounted level. S `AOW:...i18n/en.json:17`
- A box mounted sideways and upside down: one suggestion "upside down: reverse roll; turned 90°: swap roll and pitch", not confirmed; the builder ended up remounting. F1 `FORUM:15037`
- Fix it rigidly, then set "Zero Roll" with the tractor on level ground (or AgOpenWeb's two-pass method on one spot). M configuration page; S `AOW:...i18n/en.json:1263`
- Height: low is better, e.g. beside the seat, because cab sway adds false roll in turns. F+ `FORUM:11229/6-7` (CommonRail as quoted; WildBuckwheat: theoretically better, may not be noticeable)
- Vibration: results differ; BNO08x is reported less sensitive than older sensors. F+ `FORUM:9763/15`, `FORUM:2993/62`
- Disagreement: an older project note calls the steer board "the worst possible place" for the IMU. M `BOARDS:Misc/Wirings/README.md`; current docs put it on the board.
- Magnetic/heat/water distances for the box: **not found**. The box should be a closed enclosure (3D printed, electrical box or Hammond). M `.../other-pieces/`. AMPSEAL connector itself is sealed, the RJ45 opening is not rated: **not found**.

---

## F. Steering actuator

| Situation | Option | Needs | Conf. |
|---|---|---|---|
| Tractor "autosteer ready" with CAN steering | CAN bus | MCP2562 on board or CAN board; no WAS, no Cytron | M `DOCS:hardware/steering-options/`, `.../canbus/` |
| Factory Danfoss autosteer valve | Danfoss | TC4427 + jumpers; no Cytron; WAS | M `.../danfoss-valve/` |
| Factory PWM valve (not Danfoss) | Cytron drives it | Cytron, WAS | M `.../steering-options/` |
| Not ready | Keya motor (replaces the steering wheel, CAN) | own 12 V with off switch, Keya firmware, WAS | M `.../keya-motor/` |
| Not ready | DIY motor | motor, mount, Cytron, WAS; 24 V motor needs a step-up converter | M `.../diy-motor/` |
| Not ready, compatible hydraulics | own valve block | OC or LS block, pressure or turn sensor, Cytron, lock relay, WAS | M `.../hydraulic-valve/` |

### Motors

- Examples: Phidgets 24 V (588 rpm, 5.1 kg·cm), MFA 986D 12 V (3.3 kg·cm, 5-7 A peak). M `.../diy-motor/`
- An idle motor on the Cytron brakes the steering wheel; cures: mechanical release, a relay on Lock (pin 7) in one motor wire, or the Cytron PWM2 freewheel mod. M same
- Keya pins: 1 = +12 V via off switch, 2 = ground, 6 = CAN-H → AMPSEAL 16, 7 = CAN-L → AMPSEAL 17 (same numbers on the 7-pin and 8-pin plug). **Do not power the Keya through the board.** M `.../keya-motor/`
- Keya CAN speed in this firmware 250 kbit/s (some look-alikes use 500). S `FW:Keya_chriskinal/MKeyaCANBUS.ino:46-47`

### Hydraulics

- Count hoses on the steering unit: 4 = open centre (OC), valve between pump and steering lines; 5 = load sensing (LS), LS valve with tee, parallel on P and T, between LS and steering lines. Flow example: 60 l for 150-200 hp. Some tractors need special valves (Fendt static, John Deere 4xxx, Case Quadtrac). M `.../hydraulic-valve/`
- In the OC block a relief valve limits steering pressure. M same
- Lock: use a relay on pin 7; driving the lock coils straight from the board has caused smoke in some cases. Danfoss: drive the lock from the board, **not** through a relay. M hydraulic and danfoss pages
- Danfoss PVE signal: about 50 % = straight, 15-25 % full left, 75-85 % full right; only the left output steers. PVE connector pinouts differ by plug type (AMP, Deutsch, DIN): check your module. M `.../danfoss-valve/`
- Where the pressure sensor sits: in the open-centre block, in the line to the steering unit's P port; there the pressure rises when the wheel is turned by hand. In a left or right line it would see the pressure of the automatic steering, too (inference). For load sensing: **not found**. M same
- Pressure sensor (3 pin): 1 signal → pin 10, 2 ground, 3 5 V; jumper "Pressure". Count sensor (2 pin): between pin 10 and ground; jumper "Remote". M hydraulic page
- Starting gains: P 15 (small) to 40 (big), max limit 100-180, minimum to move 38-40. M same
- Release hydraulic pressure before work; it stays with the engine off; never feel for leaks by hand. M `DOCS:safety/`
- "Hydraulic work must be done by a professional": **not found** as a statement in these sources.

### Safety that must be there

- Kick-out by hand on the steering wheel: turn sensor, pressure sensor or current sensor, plus the steer switch. M `DOCS:safety/`
- A way to cut power to motor or valve at once. M same
- Isolation switch and fuses on pin 22 and pin 18 feeds. M V41PDF
- Own advice, no source: steering off and engine running, the wheel must turn by hand as easily as before, both ways; and pin 7 must show 0 V while it does not steer.
- Not certified; never on public roads; test again after every wiring, firmware or settings change. M `DOCS:safety/`

---

## G. Wiring rules

| Topic | Rule | Conf. |
|---|---|---|
| Supply | from the battery, fused, with isolation switch; ground back to battery (pin 23) | M V41PDF |
| Fuses | fuse every power connection | M `DOCS:safety/` |
| Contact size | AMPSEAL contacts take 20-16 AWG, up to 1.5 mm² | M TE spec 114-16016 https://www.thierry-lequeu.fr/data/ENG-SS-114-16016-G.pdf (copy of TE's document) |
| WAS / switch wires | 0.5 mm² | M `.../ampseal-wiring-harness/` |
| Motor and main power | 0.75-1 mm²; 1.5 mm² is hard to fit | M same, `.../diy-motor/` |
| Cable type | heat and oil resistant (YSLY-JZ used) | M wiring-harness page |
| Crimping | proper crimp tool; contact must click and sit almost flush | M same |
| Ground | pins 4, 21, 23 are common | M pinout page |
| Shielding | **not found** | |
| CAN termination | 120 ohm at both ends of the bus, twisted pair; stubs max 0.3 m | M TI SLLA270 https://www.ti.com/lit/an/slla270/slla270.pdf |
| CAN on the board | 120 ohm only if jumper JP2 is closed; tapping into a tractor's bus usually needs none added (the bus has two already: check with a meter) | S `STD:` p.8. The "usually" follows from the two-ends rule, not from an AgOpenGPS page |
| Ethernet | **cable**, never Wi-Fi between module and computer | M `AOW:Docs/MODULE_LINK.md` |
| Module address | 192.168.5.126, tablet 192.168.5.10 in the docs example | M `DOCS:software/setup/ethernet/` |
| Steer switch | pin 8 to ground; switch or button (set in software) | M pinout, auto-steer pages |
| Work switch | pin 9 to ground; on/off switch, not momentary | M V41PDF |

### What must not go above 5 V (or 3.3 V)

| Input | Limit | Conf. |
|---|---|---|
| Pins 2, 3 (WAS) | 5 V (ADS1115 input max is supply + 0.3 V) | M https://www.ti.com/lit/ds/symlink/ads1115.pdf ; S `STD:` p.2 |
| Pin 10 with "pressure" jumper | 0-5 V sensor (divider 6.2k/12k); 4-20 mA also with its jumper | S `STD:` p.10; M `STD:READ ME.txt` |
| Pins 11, 12, 13 | **3.3 V**: they go straight to the Teensy, which is not 5 V tolerant | S `STD:` p.9; M https://www.pjrc.com/store/teensy41.html |
| Pins 8, 9 | switch to ground only; no voltage needed | S `STD:` p.6 |
| v2.x pin 10 | made for 20 mA sensors; needs a resistor change for voltage sensors | M v2-issues page |

---

## H. Order of fitting and first tests

The order is assembled from the pages named; no single source gives this exact list.

1. Try the software in simulator; choose the steering option. M `DOCS:getting-started/`
2. Bench test the bare board with a meter and a current-limited supply (start about 3 V and 0.05 A, then raise to 14-15 V max); check 5 V on the WAS pin and the regulator voltages. M electrical-testing page
3. Load the firmware and set up the receiver **with 12 V off** if over USB. M getting-started, electrical-testing
4. Tractor off: fit steering actuator, WAS, antenna(s), box; run the harness; fuses and isolation switch in. M getting-started
5. Power on without the motor able to move anything. Check LEDs: PWR/ETH green = network. M reading-leds
6. Connect AgOpenWeb/AgIO by cable; check the steer module answers. M `AOW:Docs/MODULE_LINK.md`
7. Turn the steering by hand: angle must move smoothly, left negative, right positive, centre near 0 after "Zero WAS". S firmware, AgOpenWeb wizard
8. Switches: steer and work LEDs on the board follow the switches. S `STD:` p.6
9. Antenna height, pivot, offset, wheelbase entered; RTK fix (GPS/RTK LED green). M configuration, reading-leds
10. IMU: axis, invert roll, "Zero Roll" on level ground. M configuration
11. Motor direction test with room around the tractor and a hand ready on the power switch; wrong way = "Invert Motor". AgOpenWeb wizard steps: roll, WAS, motor, max angle, CPD (circle), Ackermann, gains. S `AOW:...wwwroot/js/wizards.js`
12. **Before it may steer:** steering stops when you turn the wheel by hand (sensor set), when you use the steer switch, and you can cut power at once. M `DOCS:safety/`
13. First drive slowly, in an open field, staying in the seat. M getting-started, safety

Firmware limits that stop steering (modified firmware): no steer command for 750 ms; angle beyond ±50°; speed over 25 km/h; WAS fault. S `FW:common/AogSteerSafety.h:15-43`, `FW:AIO_v4_Firmware/Autosteer.ino:283-290,448-455`

---

## I. Questions to ask the farmer (8)

| # | Question | How the answer changes the advice |
|---|---|---|
| 1 | Make, model, year? Factory "autosteer ready"? | ready with CAN → CAN option, no own WAS; Danfoss valve → Danfoss setup; factory PWM valve → Cytron; no → Keya, DIY motor or valve block (F). Special cases: Fendt, JD 4xxx, Case Quadtrac |
| 2 | How is it steered: front wheels, articulated, tracks, rear or all wheels? | WAS place (C); pivot axle for the antenna (D); tracks: no standard recipe; rear/all-wheel steer: no checked recipe, say so |
| 3 | Motor on the wheel or hydraulic? If hydraulic, how many hoses on the steering unit (4 or 5)? | motor: Keya vs Cytron motor; 4 = OC valve, 5 = LS valve; sensor for hand override |
| 4 | Which board and version do you have, what is printed on it, which receiver? | which pinout table (B1/B3, none for v5); CAN2 or motor power on pin 18; F9P, UM982; if unknown, give no pin numbers |
| 5 | One antenna or two? Cab suspended? Roof metal or plastic/glass? | IMU needed or not; ground plate under antenna; antenna place; dual needs 150 cm and offset settings |
| 6 | 12 V or 24 V electrics, and where can you take fused power with a switch? | pin 22 is 12 V; 24 V only for motor supply via pin 18 (check board setup); step-up converter for 24 V motor |
| 7 | Is there a WAS or other steering sensor already? Where is free space at the axle/ram, is the axle suspended? | reuse vs add; kingpin, linkage or linear sensor |
| 8 | Do you want work switch / section control / ISOBUS or speed signal to an implement? | pin 9, pins 14/15, extra implement board |

---

## J. What the module reports live

PGN = the message type in AgOpenGPS's network protocol. Lines refer to `FW:AIO_v4_Firmware/` unless stated.

| Data | Carried in | Source (S) | Shown by AgOpenWeb? (S, under `AOW:Shared/`) |
|---|---|---|---|
| Wheel angle (degrees) | PGN 253, 40 Hz loop | `Autosteer.ino:622-646` | yes: `AgOpenWeb.RemoteServer/wwwroot/js/config-panels.js:291`, chart `js/overlays.js:621` |
| Switches (bit 0 work, bit 1 steer, bit 2 remote) | PGN 253 byte 11 | `:397-401, 635` | used: `AgOpenWeb.Services/AutoSteer/AutoSteerService.cs:503-590`. A live on/off lamp for each in the web page: **not found** |
| Motor power (PWM 0-255) | PGN 253 byte 12 | `:636` | yes, chart: `AgOpenWeb.RemoteServer/SceneProjector.cs:435` |
| IMU in PGN 253 | sends 9999 / 8888 = "none" | `:626-633` | ignored |
| IMU heading, roll, pitch, yaw rate | in the `$PANDA` GPS sentence (dual: `$PAOGI`) | `zHandlers.ino:96-190, 261-262` | roll yes: `wwwroot/js/hud-tools.js:9-13`, `network.js:404`; IMU heading chart `transport.js:179`. Pitch display: not found |
| IMU between fixes (roll min/max, rate) | PGN 0xB2 (modified firmware) | `FW:common/AogImuSummary.h` | used: `AutoSteerService.cs:462-465` |
| Pressure or current value (0-255) | PGN 250, only if that sensor is switched on | `:649-667` | yes, as percent: `AgOpenWeb.RemoteServer/SceneProjector.cs:517`; kick-out `AutoSteerService.cs:601-630` |
| Raw WAS counts (raw - 6800), angle, switches | PGN 126 "hello" reply, sent when asked | `:751-764` | module presence only: `AgOpenWeb.Services/UdpCommunicationService.cs:718-723`. **Raw counts shown: not found** |
| Firmware name and build date | PGN 0xB1, answer to query (modified firmware only) | `FW:common/AogNetUpdate.h:11-16`, `zGnssBridge.ino:126` | yes, module configurator: `wwwroot/js/agio.js:15`, `AgOpenWeb.Services/Configurator/NetFirmwareUpdater.cs` |
| Original firmware version | **not found** | | |
| Current in amps | not as amps. Keya: size of motor current × 2.5 (max 255) in PGN 250 | `FW:common/AogSteerSafety.h` `aogKeyaCurrent`, `Keya_chriskinal/MAutosteer.ino:394-405` | as percent |
| Supply voltage, temperature | not sent. Keya voltage/temperature queries are commented out | `Keya_chriskinal/MKeyaCANBUS.ino:338-339` | no |

Module to program layout: M `AOW:Docs/PGN.md:119-150, 836-860`.
