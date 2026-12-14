# Binary & Configuration Schema Report

This report documents the observed file formats, encodings, byte offsets, record strides, data types, field semantics, and baseline values for `config.cfg`, `SkillInfos.bin`, `ComboInfos.bin`, `learned.bin`, and `Style.bin` in `xiandao839-star/config`.

## 1. File Inventory

| File | Size (bytes) | SHA-256 | Container / Format | Header | Record Count | Record Stride | Checksum / Footer |
| :--- | ---: | :--- | :--- | :--- | ---: | ---: | :--- |
| `config.cfg` | 13,224 | `71c11fcf7c61fca58403fadcb7edd63da11e6ef1f6c36882b56f9f73b1e50166` | Single-line Base64 wrapping GB18030 INI | None (`[0]` section at line 1) | 40 sections / 609 keys | Variable text lines (LF) | None |
| `SkillInfos.bin` | 257,052 | `90f3c8588055837c963c4fd8d31498eff9b31189baa79e82f01721f44344eceb` | Fixed-stride LE binary array | `uint32` count (`0x000000fd`) | 253 | 1,016 bytes (`0x3f8`) | None (`4 + 253 * 1016 = 257,052`) |
| `ComboInfos.bin` | 46,444 | `bbf5948ab853dc673bb5aa517ab6a547ddd5fa8476ee36c2064f9cb49eb60f6f` | Fixed-stride LE binary array | `uint32` count (`0x000000d7`) | 215 | 216 bytes (`0x0d8`) | None (`4 + 215 * 216 = 46,444`) |
| `learned.bin` | 98,564 | `0127e51e02070f0dbaef252ef7440be075eaaff4a6944475326ffa9fd15e3492` | Fixed-stride LE binary array | `uint32` count (`0x000001c0`) | 448 | 220 bytes (`0x0dc`) | None (`4 + 448 * 220 = 98,564`) |
| `Style.bin` | 448 | `62e08475fef6e9dbe3f6f69f8bec06b9842323445afc69d8b4e825a3b395d63a` | Flat LE `float32[4]` color table | None | 28 RGBA vectors (112 floats) | 16 bytes (`0x010`) | None (`28 * 16 = 448`) |

---

## 2. `config.cfg` Layout & Parameter Map

### 2.1 Outer & Inner Encoding

- **Outer layer**: Continuous single-line ASCII Base64 string (`13,224` bytes, no line breaks, `==` padding at EOF).
  - First 64 bytes hex: `57 7a 42 64 43 6d 46 70 62 54 31 30 63 6e 56 6c 43 6d 46 70 62 56 39 6b 61 58 4e 30 59 57 35 6a 5a 54 30 78 4d 44 41 75 4d 44 41 77 4d 44 41 77 43 6d 46 70 62 56 39 72 5a 58 6b 39 4d 54 59 79` (`WzBdCmFpbT10cnVl...`)
  - Last 32 bytes hex: `4f 54 4d 75 4f 44 41 77 4d 44 41 7a 43 74 66 63 76 36 71 35 32 44 31 30 63 6e 56 6c 43 67 3d 3d` (`OTMuODAwMDAzCtfcv6q52D10cnVlCg==`)
- **Inner decoded layer**: `9,916` bytes of `GB18030` (also 100% round-trip compatible with `GBK`) INI text using Unix LF (`0x0a`) line endings (`649` lines total, trailing `\n`, `0` CRLF).
  - Decoded first 64 bytes hex: `5b 30 5d 0a 61 69 6d 3d 74 72 75 65 0a 61 69 6d 5f 64 69 73 74 61 6e 63 65 3d 31 30 30 2e 30 30 30 30 30 30 0a 61 69 6d 5f 6b 65 79 3d 31 36 32 0a 61 69 6d 5f 70 6f 73 3d 31 0a 70 72 65 64 69`
  - Decoded lines 1–6 text:
    ```ini
    [0]
    aim=true
    aim_distance=100.000000
    aim_key=162
    aim_pos=1
    predict=true
    ```

### 2.2 Section & Value Type Breakdown

- **Total lines**: `649` (`40` unique `[Section]` headers + `609` `key=value` entries)
- **Value types**:
  - `bool` (`true` / `false`): `443` entries
  - `float` (`%.6f` decimal format): `108` entries
  - `int` (decimal integer: virtual key codes, ports, baud rates, modes): `55` entries
  - `str` (IP addresses & device UUID): `3` entries (`[DHZBOX] IP`, `[KmboxNet] IP`, `[KmboxNet] UUID`)

### 2.3 Key Numeric Parameters in `config.cfg`

| Category | Section(s) | Key(s) | Data Type | Current Value(s) | Semantics & Tuning Role |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Delay / Timing Offset | `[白刀]` | `蓝顶时机修正` | `float` (s) | `0.030000` (30 ms) | Blue-clash timing offset; scaled by `--delay-scale` |
| Delay / Timing Offset | `[博弈]` | `CCA延迟` | `float` (s) | `0.080000` (80 ms) | CCA trigger delay; scaled by `--delay-scale` |
| Delay / Timing Offset | `[连招]` | `钩锁时机修正` | `float` (s) | `0.000000` | Grapple timing offset; scaled by `--delay-scale` |
| Delay / Timing Offset | `[拟人]` | `嫖刀时机修正` | `float` (s) | `0.050000` (50 ms) | Timing offset; scaled by `--delay-scale` |
| Delay / Timing Offset | `[振刀]` | `敌人延迟` | `float` (s) | `0.050000` (50 ms) | Enemy reaction delay; scaled by `--delay-scale` |
| Delay / Timing Offset | `[振刀]` | `额外时间` | `float` (s) | `0.150000` (150 ms) | Extra parry timing offset; scaled by `--delay-scale` |
| Delay / Timing Offset | `[振刀]` | `额外时间_闪避` | `float` (s) | `0.000000` | Extra dodge timing offset; scaled by `--delay-scale` |
| Detection Radius / Range | `[0]`, `[104]`, `[108]`–`[113]` | `aim_distance` | `float` | `100.000000` | Per-ID target detection distance; scaled by `--range-mult` |
| Detection Radius / Range | `[多人模式]` | `检测范围` | `float` | `10.000000` | Multi-target detection radius; scaled by `--range-mult` |
| Detection Radius / Range | `[盲区指针]` | `检测距离`, `绘制范围` | `float` | `100.000000`, `500.000000` | Off-screen indicator detection & draw radii; scaled by `--range-mult` |
| Detection Radius / Range | `[预警提示]` | `警告距离` | `float` | `100.000000` | Alert detection radius; scaled by `--range-mult` |
| Detection Radius / Range | `[追击]` | `最大追击距离` | `float` | `100.000000` | Max chase detection distance; scaled by `--range-mult` |
| Detection Radius / Range | `[自瞄]` | `自瞄范围` | `float` | `193.800003` | Global aim detection radius; scaled by `--range-mult` |
| Window Duration | `[博弈]` | `最小蓄力时间`, `最大蓄力时间` | `float` (s) | `1.320000`, `1.320000` | Charge hold bounds (preserved) |
| Lead / Smoothing / Speed | `[0]`, `[104]`, `[108]`–`[113]` | `predict_time`, `predict_value`, `smooth_x/y`, `speed_x/y` | `float` | `0.000000`–`0.105000`, `0.0`–`1.04`, `15.0`–`50.0`, `5.0`–`10.0` | Prediction & cursor response weights (preserved) |
| Weights / Probabilities | `[拟人]`, `[振刀]`, `[追击状态]` | `*概率`, `1.0*`, `2.0*`, `保留精力` | `float` | `0.310000`–`2.000000` | Decision weights & stamina reserve (preserved) |
| Angular Limits | `[振刀]` | `角度限制` | `float` (deg) | `100.459999` | Angular sector bound (preserved in default mode; `360.000000` in `--super-preset` / `--beast-ranged`) |
| Record / Preset IDs & Keys | `[0]..[113]`, `[热键]`, `[游戏按键]`, hardware sections | `aim_key`, `aim_pos`, `Port`, `UUID`, etc. | `int` / `str` | `0`, `1`, `162`, `5120`, `5F3A5C53`, etc. | Identifiers, keycodes, device settings |

### 2.4 Ranged Engagement, Tracking, Head-Priority & Combat Toggles (40-Section Inspection)

Inspection of all 40 sections (`[0]`, `[104]`, `[108]`–`[113]`, `[自瞄]`, `[博弈]`, `[振刀]`, `[白刀]`, `[追击]`, `[追击状态]`, `[连招]`, etc.; note `[Activator]` is absent from this 40-section `config.cfg`) uncovered the following ranged, tracking, and engagement parameters used by `--beast-ranged`:

| Section(s) | Key | Type | Baseline Value(s) | Role & `--beast-ranged` Target |
| :--- | :--- | :--- | :--- | :--- |
| `[0]`, `[104]`, `[108]`–`[113]` | `aim` | `bool` | `true` (all 8) | Per-weapon aim assist enable (`true`) |
| `[0]`, `[104]`, `[108]`–`[113]` | `predict` | `bool` | `true` (all 8) | Projectile lead prediction toggle (`true`) |
| `[0]`, `[104]`, `[108]`–`[113]` | `aim_pos` | `int` | `1` (`[0],[110]–[112]`), `0` (`[104],[108],[113]`), `2` (`[109]`) | Bone target priority index (`1` = head priority across all 8 profiles) |
| `[0]`, `[104]`, `[108]`–`[113]` | `smooth_x`, `smooth_y` | `float` | `15.000000`–`50.000000` | Tracking smoothing (`3.500000` for rapid lock-on) |
| `[0]`, `[104]`, `[108]`–`[113]` | `speed_x`, `speed_y` | `float` | `5.000000`–`10.000000` | Tracking cursor speed (`25.000000`) |
| `[0]`, `[104]`, `[108]`–`[113]` | `predict_time`, `predict_value` | `float` | `0.000000`–`0.105000`, `0.000000`–`1.040000` | Ballistic lead time (s) and velocity scale |
| `[自瞄]` | `总开关`, `判断技能`, `判断远程`, `显示范围` | `bool` | `true` | Master aimbot, skill check, ranged engagement check, FOV overlay (`true`) |
| `[自瞄]` | `自瞄范围` | `float` | `193.800003` | Global aim FOV / detection radius (`* 1.35` = `261.630004`) |
| `[追击]` | `开关`, `追击攻击` | `bool` | `true` | Chase / ranged-follow engagement toggles (`true`) |
| `[追击]` | `最小追击距离`, `最大追击距离` | `float` | `14.000000`, `100.000000` | Min (`10.0`–`15.0m` band -> `14.000000`) & max (`* 1.35` -> `135.000000`) chase bounds |
| `[追击状态]` | `保留精力` | `float` | `2.000000` | Stamina reserve during chase (`0.280000`) |
| `[博弈]` | `最小蓄力时间`, `最大蓄力时间` | `float` | `1.320000`, `1.320000` | Focus charge bounds (`0.550000`, `1.550000`) |
| `[连招]` | `枪斗术`, `自动处决` | `bool` | `true` | Ranged/gun-kata combo & auto-execute toggles (`true`) |
| `[多人模式]` | `检测范围` | `float` | `10.000000` | Multi-target detection threshold (`* 1.35` = `13.500000`) |

> [!NOTE]
> Under `--beast-ranged`, shortening `smooth_x` / `smooth_y` from 2-digit (`15.000000`–`50.000000`) to 1-digit (`3.500000`) in `[104]` decreases the unpadded `GB18030` payload by `2` bytes (`9,916 -> 9,914` bytes). `tuner.py` preserves exact `13,224`-byte Base64 container alignment by padding trailing `\n` (`0x0a`) bytes at EOF (`9,916` bytes decoded), which INI parsers ignore while keeping every key-value line and `%.6f` formatting exact.

---

## 3. Record-Based Binary Files Overview (`SkillInfos.bin`, `ComboInfos.bin`, `learned.bin`)

These three `.bin` files share the same little-endian packed array framing:

- **File Header (`0x0000..0x0003`, 4 bytes)**: `uint32` little-endian `record_count`. No magic signature, no separate string table, and no trailing checksum or alignment footer.
- **Records (`0x0004..EOF`)**: Contiguous fixed-stride structures (`record_count * record_stride` bytes). Every record begins with a fixed-size `UTF-16LE` (`wchar_t[]`) NUL-terminated identifier string buffer (zero-padded to full buffer size), followed immediately by 4-byte aligned IEEE-754 `float32` little-endian fields.

---

## 4. `SkillInfos.bin` Layout

- **File Header**: `0x0000..0x0003` -> `uint32` LE = `253` (`fd 00 00 00`)
- **Record Stride**: `1,016` bytes (`0x3f8`), 4-byte and 8-byte aligned (`4 + 253 * 1016 = 257,052` bytes)

### 4.1 Record Field Map (`0x000..0x3f7`)

| Offset | Size | Type | Field Name | Non-zero Count | Observed Range | Semantics & Scaling |
| :--- | ---: | :--- | :--- | ---: | :--- | :--- |
| `0x000` (`0`) | 1,000 B | `wchar_t[500]` (UTF-16LE) | `name` | 253 / 253 | 25–76 chars (`0x098..0x3e7` all `0x00`) | Skill/animation identifier key |
| `0x3e8` (`1000`) | 4 B | `float32` LE | `range` | 183 / 253 | `5.5` – `30.0` (70 entries `0.0`) | Detection radius (meters); scaled by `--range-mult` when `> 0` |
| `0x3ec` (`1004`) | 4 B | `float32` LE | `angle` | 253 / 253 | `59.2` – `360.0` | Detection sector FOV (degrees); preserved |
| `0x3f0` (`1008`) | 4 B | `float32` LE | `reserved` | 0 / 253 | `0.0` | Unused / zero-initialized slot; preserved |
| `0x3f4` (`1012`) | 4 B | `float32` LE | `delayMs` | 48 / 253 | `25.3` – `200.0` ms | Millisecond trigger delay threshold; scaled by `--delay-scale` |

### 4.2 Verbatim Hex Samples (`SkillInfos.bin`)

**File Header (`0x0000..0x003f`)**:
```text
fd 00 00 00 66 00 65 00 6d 00 61 00 6c 00 65 00 5f 00 68 00 65 00 72 00 6f 00 5f 00 79 00 61 00 6f 00 64 00 61 00 6f 00 6a 00 69 00 5f 00 61 00 74 00 74 00 61 00 63 00 6b 00 5f 00 30 00 31 00
```

**Sample Records (tail bytes `0x3e8..0x3f7`)**:

| Index | `name` | Tail Hex (`+0x3e8..+0x3f7`) | `range` (`+0x3e8`) | `angle` (`+0x3ec`) | `reserved` (`+0x3f0`) | `delayMs` (`+0x3f4`) |
| ---: | :--- | :--- | ---: | ---: | ---: | ---: |
| 0 | `female_hero_yaodaoji_attack_01` | `00 00 00 00 00 00 70 42 00 00 00 00 00 00 48 42` | 0.0 | 60.0 | 0.0 | 50.0 |
| 9 | `female_hero_yaodaoji_jump_uniqueskill_01_02` | `00 00 a0 41 00 00 b4 42 00 00 00 00 00 00 c8 42` | 20.0 | 90.0 | 0.0 | 100.0 |
| 24 | `female_hero_blindswordswoman_jump_attack_04_copy_01` | `00 00 b0 40 00 00 b4 42 00 00 00 00 00 00 00 00` | 5.5 | 90.0 | 0.0 | 0.0 |
| 65 | `male_hero_spiritsman_jump_uniqueskill_01` | `00 00 00 00 00 00 b4 42 00 00 00 00 00 00 00 00` | 0.0 | 90.0 | 0.0 | 0.0 |

---

## 5. `ComboInfos.bin` Layout

- **File Header**: `0x0000..0x0003` -> `uint32` LE = `215` (`d7 00 00 00`)
- **Record Stride**: `216` bytes (`0x0d8`), 4-byte and 8-byte aligned (`4 + 215 * 216 = 46,444` bytes)

### 5.1 Record Field Map (`0x000..0x0d7`)

| Offset | Size | Type | Field Name | Non-zero Count | Observed Range | Semantics & Scaling |
| :--- | ---: | :--- | :--- | ---: | :--- | :--- |
| `0x000` (`0`) | 200 B | `wchar_t[100]` (UTF-16LE) | `name` | 215 / 215 | 23–47 chars (`0x05e..0x0c7` all `0x00`) | Combo animation identifier key |
| `0x0c8` (`200`) | 4 B | `float32` LE | `range` | 215 / 215 | `4.1` – `30.0` | Detection radius (meters); scaled by `--range-mult` |
| `0x0cc` (`204`) | 4 B | `float32` LE | `angle` | 215 / 215 | `59.2` – `360.0` | Detection sector FOV (degrees); preserved |
| `0x0d0` (`208`) | 4 B | `float32` LE | `reserved` | 0 / 215 | `0.0` | Unused / zero-initialized slot; preserved |
| `0x0d4` (`212`) | 4 B | `float32` LE (or raw `uint32`) | `delayMs` | 15 valid / 215 (+3 artifacts) | `25.3` – `200.0` ms | Millisecond trigger delay threshold; valid floats (`>= 1e-3`) scaled by `--delay-scale` |

> [!NOTE]
> Three records in `ComboInfos.bin` (`[0]` `male_fan_attack_light_03`, `[54]` `male_dagger_attack_heavy_03`, and `[136]` `male_dualhalberd_attack_light_09`) contain the raw 4-byte pattern `6d 00 61 00` (`0x0061006d`, UTF-16LE `"ma"`, subnormal IEEE-754 float `8.908196e-39`) at `+0x0d4` from the original binary export. `tuner.py` preserves these raw 4 bytes verbatim.

### 5.2 Verbatim Hex Samples (`ComboInfos.bin`)

**File Header (`0x0000..0x003f`)**:
```text
d7 00 00 00 6d 00 61 00 6c 00 65 00 5f 00 66 00 61 00 6e 00 5f 00 61 00 74 00 74 00 61 00 63 00 6b 00 5f 00 6c 00 69 00 67 00 68 00 74 00 5f 00 30 00 33 00 00 00 00 00 00 00 00 00 00 00 00 00
```

**Sample Records (tail bytes `0x0c8..0x0d7`)**:

| Index | `name` | Tail Hex (`+0x0c8..+0x0d7`) | `range` (`+0x0c8`) | `angle` (`+0x0cc`) | `reserved` (`+0x0d0`) | `delayMs` (`+0x0d4`) |
| ---: | :--- | :--- | ---: | ---: | ---: | :--- |
| 0 | `male_fan_attack_light_03` | `00 00 b0 40 00 00 b4 42 00 00 00 00 6d 00 61 00` | 5.5 | 90.0 | 0.0 | `0x0061006d` (artifact) |
| 2 | `male_fan_attack_hold_light_01` | `cd cc fc 40 66 66 c4 42 00 00 00 00 33 33 ce 42` | 7.9 | 98.2 | 0.0 | `103.1` |
| 24 | `male_sw_attack_heavy_copy_03_02` | `00 00 20 41 00 00 b4 42 00 00 00 00 00 00 00 00` | 10.0 | 90.0 | 0.0 | `0.0` |
| 54 | `male_dagger_attack_heavy_03` | `00 00 b0 40 00 00 b4 42 00 00 00 00 6d 00 61 00` | 5.5 | 90.0 | 0.0 | `0x0061006d` (artifact) |

---

## 6. `learned.bin` Layout

- **File Header**: `0x0000..0x0003` -> `uint32` LE = `448` (`c0 01 00 00`)
- **Record Stride**: `220` bytes (`0x0dc`), 4-byte aligned (`4 + 448 * 220 = 98,564` bytes)

### 6.1 Record Field Map (`0x000..0x0db`)

| Offset | Size | Type | Field Name | Non-zero Count | Observed Range | Semantics & Scaling |
| :--- | ---: | :--- | :--- | ---: | :--- | :--- |
| `0x000` (`0`) | 200 B | `wchar_t[100]` (UTF-16LE) | `name` | 448 / 448 | 31–61 chars (`0x07a..0x0c7` all `0x00`) | Learned animation identifier key |
| `0x0c8` (`200`) | 4 B | `float32` LE | `range` | 448 / 448 | `5.5` (446 records), `10.0` (2 records) | Detection radius (meters); scaled by `--range-mult` |
| `0x0cc` (`204`) | 4 B | `float32` LE | `angle` | 448 / 448 | `45.0, 60.0, 90.0, 120.0, 180.0` | Detection sector FOV (degrees); preserved |
| `0x0d0` (`208`) | 4 B | `float32` LE | `delayMs` | 2 / 448 | `0.0` (446), `50.0` (records `[64]`, `[256]`) | Millisecond trigger delay threshold; scaled by `--delay-scale` |
| `0x0d4` (`212`) | 4 B | `float32` LE | `windowStart` | 448 / 448 | `0.200000` – `9.33333` s | Active parry/hit window start timestamp (seconds); preserved |
| `0x0d8` (`216`) | 4 B | `float32` LE | `windowEnd` | 448 / 448 | `0.500000` – `14.9333` s (`windowEnd - windowStart` in `0.10..5.60` s) | Active parry/hit window end timestamp (seconds); preserved |

### 6.2 Verbatim Hex Samples (`learned.bin`)

**File Header (`0x0000..0x003f`)**:
```text
c0 01 00 00 6d 00 6f 00 5f 00 70 00 76 00 65 00 5f 00 61 00 5f 00 77 00 61 00 74 00 65 00 72 00 5f 00 74 00 77 00 69 00 6e 00 62 00 6c 00 61 00 64 00 65 00 73 00 5f 00 61 00 74 00 74 00 61 00
```

**Sample Records (tail bytes `0x0c8..0x0db`)**:

| Index | `name` | Tail Hex (`+0x0c8..+0x0db`) | `range` (`+0x0c8`) | `angle` (`+0x0cc`) | `delayMs` (`+0x0d0`) | `windowStart` (`+0x0d4`) | `windowEnd` (`+0x0d8`) |
| ---: | :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| 0 | `mo_pve_a_water_twinblades_attack_b2_02_pre` | `00 00 b0 40 00 00 34 43 00 00 00 00 8c 25 3f 3f 3a 6d 60 3f` | 5.5 | 180.0 | 0.0 | 0.746667 | 0.876667 |
| 6 | `male_hero_huwei_tigerleap_attack_01_pre` | `00 00 b0 40 00 00 b4 42 00 00 00 00 9a 99 99 3e 00 00 00 3f` | 5.5 | 90.0 | 0.0 | 0.300000 | 0.500000 |
| 64 | `mo_pve_a_tengtiaoren_axe_attack_light_05_pre` | `00 00 20 41 00 00 70 42 00 00 48 42 66 66 c6 3f 0e 11 11 40` | 10.0 | 60.0 | 50.0 | 1.550000 | 2.266666 |
| 256 | `mo_pve_a_jinren_rod_attack_light_02_pre` | `00 00 20 41 00 00 70 42 00 00 48 42 68 5a d8 3f 15 3a 6d 40` | 10.0 | 60.0 | 50.0 | 1.690259 | 3.706670 |

---

## 7. `Style.bin` Layout

- **Header / Footer**: None (`448` bytes total = `28 * 16` bytes, no leading `uint32` count, no trailing checksum).
- **Structure**: Flat array of `28` `float32[4]` (`ImVec4`) little-endian RGBA color tuples (`112` `float32` values total, all bounded in `[0.0, 1.0]`). Stores UI accent/background colors and item/rarity palette colors (`tuner.py` parses and serializes all 28 RGBA vectors verbatim without scaling).

### 7.1 Field Map & Verbatim Hex Samples (`Style.bin`)

| Offset | Index | Raw Bytes (`16 B`, LE) | Decoded `(R, G, B, A)` (`float32[4]`) | Notes |
| :--- | ---: | :--- | :--- | :--- |
| `0x000` | 0 | `00 00 00 00 78 d1 05 3f 00 00 80 3f 00 00 80 3f` | `(0.000000, 0.522727, 1.000000, 1.000000)` | Accent blue |
| `0x010` | 1 | `00 00 80 3d 00 00 80 3d 00 00 80 3d 00 00 80 3f` | `(0.062500, 0.062500, 0.062500, 1.000000)` | Dark panel background |
| `0x060` | 6 | `f7 f6 76 3f c2 c1 41 3f 87 86 86 3e 00 00 80 3f` | `(0.964706, 0.756863, 0.262745, 1.000000)` | Gold highlight |
| `0x0b0` | 11 | `3d 0a d7 3e 0a d7 a3 3c 7b 14 6e 3f 00 00 80 3f` | `(0.420000, 0.020000, 0.930000, 1.000000)` | Purple tier color |
| `0x190` | 25 | `d0 45 57 3f 00 00 00 00 00 00 80 3f 00 00 80 3f` | `(0.840909, 0.000000, 1.000000, 1.000000)` | Magenta accent |
| `0x1a0` | 26 | `00 00 80 3f 00 00 00 00 50 17 9d 3e 00 00 80 3f` | `(1.000000, 0.000000, 0.306818, 1.000000)` | Rose accent |
| `0x1b0` | 27 | `00 00 80 3f 00 00 80 3f 00 00 80 3f 00 00 80 3f` | `(1.000000, 1.000000, 1.000000, 1.000000)` | Opaque white |

---

## 8. `config.cfg` Boolean Flags (Combat, Parry, Combo & Chase Inspection)

Inspection of all `43` boolean entries under `[白刀]`, `[博弈]`, `[多人模式]`, `[连招]`, `[振刀]`, `[追击]`, and `[追击状态]` (plus keyword-matched entries across all 40 sections of the `13,224`-byte `config.cfg`) for `--clutch-1v3`:

### 8.1 Boolean Inventory Across Inspected Sections

| Section | Line(s) | Keys | Baseline Value | Count |
| :--- | :--- | :--- | :--- | ---: |
| `[白刀]` | L121–L123, L125–L139 | `常规后摇`, `激进模式`, `开关`, `拖刀闪`, `抓长闪`, `抓倒地`, `抓短闪`, `抓攻击`, `抓击飞`, `抓空手`, `抓磐石`, `抓起身`, `抓切刀`, `抓受伤`, `抓跳跃`, `抓下蹲`, `抓站立`, `抓振刀` | `true` | 18 |
| `[博弈]` | L142, L146 | `断闪`, `总开关` | `true` | 2 |
| `[多人模式]` | L177 | `开关` | `true` | 1 |
| `[连招]` | L391–L392 | `枪斗术`, `自动处决` | `true` | 2 |
| `[振刀]` | L490, L494, L496, L498–L499 | `极限距离闪振` (`true`), `开关` (`true`), `不按方向键` (`false`), `人机模拟真人` (`false`), `自动视角` (`false`) | `true` (2), `false` (3) | 5 |
| `[追击]` | L604–L605 | `开关`, `追击攻击` | `true` | 2 |
| `[追击状态]` | L610–L622 | `倒地`, `攻击后摇`, `击飞`, `近距离跟闪`, `开关`, `空手`, `起身`, `受伤`, `通用后摇`, `下蹲`, `血量劣势不追`, `站立`, `振刀` | `true` | 13 |

### 8.2 Keyword-Matched Boolean Toggles (`--clutch-1v3`)

Boolean keys outside `[0]`, `[104]`, `[108]`–`[113]`, `[自瞄]`, and `[Activator]` matching `("跳振", "空振", "闪振", "闪避振", "多人", "群振", "多目标", "处决", "追击", "反振", "蓝顶", "自动振刀")`:

| Line | Section | Key | Baseline Value | Matched Keyword | `--clutch-1v3` Value |
| ---: | :--- | :--- | :--- | :--- | :--- |
| L379 | `[可交互]` | `任务-追击` | `true` | `追击` | `true` |
| L392 | `[连招]` | `自动处决` | `true` | `处决` | `true` |
| L462 | `[蓄力]` | `多人不出蓄力` | `true` | `多人` | `true` |
| L494 | `[振刀]` | `极限距离闪振` | `true` | `闪振` | `true` |
| L605 | `[追击]` | `追击攻击` | `true` | `追击` | `true` |

---

## 9. `--full-1v3-master` Section Dump & `SkillInfos.bin` Zero-Range Audit

Inspection of all requested 1v3 automation/HUD sections across the `40`-section, `649`-line [`config.cfg`](config.cfg) (`13,224` bytes Base64 / `9,916` bytes decoded GB18030) and all `70` records with `range == 0.0` in [`SkillInfos.bin`](SkillInfos.bin) (`253` records total).

> [!NOTE]
> Three section headers listed in the `--full-1v3-master` specification (`[护甲]`, `[技能振刀]`, and `[Activator]`) do **not** exist in this `40`-section `config.cfg` (similarly, keys literally named `跳振`, `振刀自瞄`, `先闪后振`, delay keys under `[反振]`, and boolean keys inside `[盲区指针]`/`[预警提示]` are absent). Closest existing counterparts reside under `[装备]` (`护甲-Lv1`–`护甲-Lv5`), `[道具]`, `[自动技能]`, `[基础绘制]` (`盲区预警`, `盲区指针`), and `[振刀]` (`自动视角`). Under `--full-1v3-master`, `[装备]` tier filters, `[道具]`, and `[自动技能]` are preserved untouched.

### 9.1 Full Key-Value Dump of Requested & Related Sections (`config.cfg`)

| Section | Presence | Line | Key | Type | Baseline Value | `--full-1v3-master` Action |
| :--- | :--- | ---: | :--- | :--- | :--- | :--- |
| `[反振]` | Present (10 keys, 0 delay keys) | L179 | `哈迪出蓄` | `bool` | `true` | `true` (enabled) |
| `[反振]` | Present | L180 | `季莹莹出蓄` | `bool` | `true` | `true` (enabled) |
| `[反振]` | Present | L181 | `慢蓄力不压长闪` | `bool` | `true` | `true` (enabled) |
| `[反振]` | Present | L182 | `视野内多个目标不出蓄` | `bool` | `true` | `true` (enabled) |
| `[反振]` | Present | L183 | `蓄力抓背身` | `bool` | `false` | `true` (enabled) |
| `[反振]` | Present | L184 | `蓄力抓攻击` | `bool` | `true` | `true` (enabled) |
| `[反振]` | Present | L185 | `蓄力抓闪` | `bool` | `true` | `true` (enabled) |
| `[反振]` | Present | L186 | `蓄力抓受伤` | `bool` | `true` | `true` (enabled) |
| `[反振]` | Present | L187 | `蓄力抓振` | `bool` | `true` | `true` (enabled) |
| `[反振]` | Present | L188 | `张起灵出蓄` | `bool` | `true` | `true` (enabled) |
| `[护甲]` | **Absent** | — | *(no `[护甲]` section)* | — | — | Documented absent (`护甲-Lv1`..`Lv5` in `[装备]` preserved) |
| `[技能振刀]` | **Absent** | — | *(no `[技能振刀]` section)* | — | — | Documented absent (`[自动技能]`/`[技能]` preserved) |
| `[Activator]` | **Absent** | — | *(no `[Activator]` section)* | — | — | Documented absent (`[道具]`/`[游戏按键]` preserved) |
| `[多人模式]` | Present (2 keys) | L176 | `检测范围` | `float` | `10.000000` | `15.000000` |
| `[多人模式]` | Present | L177 | `开关` | `bool` | `true` | `true` (enabled) |
| `[盲区指针]` | Present (3 keys, 0 bool keys) | L394 | `绘制范围` | `float` | `500.000000` | `550.000000` |
| `[盲区指针]` | Present | L395 | `检测距离` | `float` | `100.000000` | `115.000000` |
| `[盲区指针]` | Present | L396 | `信息大小` | `float` | `30.000000` | `30.000000` (preserved) |
| `[预警提示]` | Present (2 keys, 0 bool keys) | L487 | `警告距离` | `float` | `100.000000` | `115.000000` (`* 1.15`) |
| `[预警提示]` | Present | L488 | `信息大小` | `float` | `22.100000` | `22.100000` (preserved) |

#### Closest Counterpart Keys Inspected (for Missing Section Coverage)

- **`[装备]` Armor Tier Safety Filter (L525–L529, preserved)**: `护甲-Lv1=false` (`bool`), `护甲-Lv2=false` (`bool`), `护甲-Lv3=true` (`bool`), `护甲-Lv4=true` (`bool`), `护甲-Lv5=true` (`bool`).
- **`[道具]` Consumables & Upgrades (L150–L167, preserved)**: `道具-暗潮币=true`, `道具-大包凝血丸=false`, `道具-飞索线轴=false`, `道具-高级护甲粉末=false`, `道具-护甲粉末=false`, `道具-雷池铜钱=true`, `道具-凝血丸=false`, `道具-武备匣=false`, `扩容-道具扩容=true`, `扩容-魂玉扩容=true`, `扩容-武器扩容=true`, `鹰雕像解密=true`, `增益-刺梨=true`, `增益-蒲公英=false`, `增益-沙梨圣果=true`, `增益-沙叻=true`, `增益-雪莲=false`, `增益-萤火虫=true` (all `bool`).
- **`[自动技能]` Auto-Skill Triggers (L624–L642, preserved)**: `按下侧键才用=true`, `白刃取·夺=true`, `白刃取·摔=true`, `冰心诀=true`, `冰心诀·寒潮=true`, `大变活人=true`, `大变活人·袭=true`, `技能只顶技能=true`, `季莹莹F3=false`, `金钟罩·振刀=true`, `昆仑决·封=true`, `昆仑决·禁疗=true`, `燎原劲=true`, `燎原劲·化劲=true`, `燎原劲·巨焰=false`, `陷阵·猛志=true`, `幽冥火·突焰=false`, `镇山林=true`, `织雾·瞬=false` (all `bool`).
- **`[基础绘制]` Blind-Spot Toggles (L307–L308, enabled)**: `盲区预警=true` (`bool`), `盲区指针=true` (`bool`).
- **`[振刀]` Auto-Aim Angle Toggle (L499)**: `自动视角=false` (`bool` -> `true` under `--full-1v3-master`).

### 9.2 `SkillInfos.bin` Records with Baseline `range == 0.0` (70 / 253)

All `70` zero-range records (`0x00000000` at `+0x3e8`); `49` match `delayMs > 0.0` (`8` records) or `"uniqueskill"`/`"skill"` (`41` records) and receive default `range = 10.0` (`00 00 20 41`), while `21` non-skill records stay `0.0`:

| Index | `name` (`UTF-16LE`) | Baseline `angle` | Baseline `delayMs` | Activation Match Reason | `--full-1v3-master` `range` |
| ---: | :--- | ---: | ---: | :--- | :--- |
| 0 | `female_hero_yaodaoji_attack_01` | 60 | 50 | `delayMs=50>0` | `10.0` |
| 1 | `female_hero_yaodaoji_jump_attack_01` | 60 | 50 | `delayMs=50>0` | `10.0` |
| 2 | `female_hero_yaodaoji_attack_01_branch_01` | 60 | 50 | `delayMs=50>0` | `10.0` |
| 3 | `female_hero_yaodaoji_jump_attack_01_branch_01` | 60 | 50 | `delayMs=50>0` | `10.0` |
| 4 | `female_hero_yaodaoji_attack_01_branch_02` | 60 | 50 | `delayMs=50>0` | `10.0` |
| 5 | `female_hero_yaodaoji_jump_attack_01_branch_02` | 60 | 50 | `delayMs=50>0` | `10.0` |
| 43 | `female_hero_cuisanniang_uniqueskill_01` | 90 | 0 | `"uniqueskill"` | `10.0` |
| 44 | `female_hero_cuisanniang_jump_uniqueskill_01_recover` | 90 | 0 | `"uniqueskill"` | `10.0` |
| 64 | `male_hero_spiritsman_uniqueskill_01` | 90 | 0 | `"uniqueskill"` | `10.0` |
| 65 | `male_hero_spiritsman_jump_uniqueskill_01` | 90 | 0 | `"uniqueskill"` | `10.0` |
| 66 | `male_hero_spiritsman_uniqueskill_01_copy_01` | 90 | 0 | `"uniqueskill"` | `10.0` |
| 67 | `male_hero_spiritsman_jump_uniqueskill_01_copy_01` | 90 | 0 | `"uniqueskill"` | `10.0` |
| 68 | `male_hero_spiritsman_uniqueskill_01_copy_02` | 90 | 0 | `"uniqueskill"` | `10.0` |
| 69 | `male_hero_spiritsman_jump_uniqueskill_01_copy_02` | 90 | 0 | `"uniqueskill"` | `10.0` |
| 105 | `female_hero_onmyoji_uniqueskill_01_copy_02` | 90 | 0 | `"uniqueskill"` | `10.0` |
| 106 | `female_hero_onmyoji_jump_uniqueskill_01_copy_02` | 90 | 0 | `"uniqueskill"` | `10.0` |
| 107 | `female_hero_onmyoji_attack_04_san` | 90 | 0 | none (basic/non-skill) | `0.0` (preserved) |
| 108 | `female_hero_onmyoji_attack_04_san_branch_01` | 90 | 0 | none (basic/non-skill) | `0.0` (preserved) |
| 109 | `female_hero_onmyoji_attack_04_san_branch_02` | 90 | 0 | none (basic/non-skill) | `0.0` (preserved) |
| 110 | `female_hero_shenmiao_attack_01_90` | 90 | 0 | none (basic/non-skill) | `0.0` (preserved) |
| 111 | `female_hero_shenmiao_jump_attack_01_90` | 90 | 0 | none (basic/non-skill) | `0.0` (preserved) |
| 112 | `female_hero_shenmiao_attack_01_branch_01_90` | 90 | 0 | none (basic/non-skill) | `0.0` (preserved) |
| 113 | `female_hero_shenmiao_jump_attack_01_branch_01_90` | 90 | 0 | none (basic/non-skill) | `0.0` (preserved) |
| 116 | `female_shenmiao_mech_attack_03_pre` | 90 | 0 | none (basic/non-skill) | `0.0` (preserved) |
| 117 | `male_hero_wolfman_uniqueskill_01` | 90 | 0 | `"uniqueskill"` | `10.0` |
| 118 | `male_hero_wolfman_uniqueskill_01_copy_01` | 90 | 0 | `"uniqueskill"` | `10.0` |
| 119 | `male_hero_wolfman_uniqueskill_01_copy_02` | 90 | 0 | `"uniqueskill"` | `10.0` |
| 128 | `male_hero_huwei_uniqueskill_01` | 360 | 0 | `"uniqueskill"` | `10.0` |
| 129 | `male_hero_huwei_jump_uniqueskill_01` | 360 | 0 | `"uniqueskill"` | `10.0` |
| 142 | `male_hero_huwei_uniqueskill_01_branch_01` | 360 | 0 | `"uniqueskill"` | `10.0` |
| 143 | `male_hero_huwei_jump_uniqueskill_01_branch_01` | 360 | 0 | `"uniqueskill"` | `10.0` |
| 150 | `female_hero_jiyingying_uniqueskill_01` | 90 | 0 | `"uniqueskill"` | `10.0` |
| 151 | `female_hero_jiyingying_jump_uniqueskill_01` | 90 | 0 | `"uniqueskill"` | `10.0` |
| 152 | `female_hero_jiyingying_uniqueskill_01_branch_01` | 90 | 0 | `"uniqueskill"` | `10.0` |
| 153 | `female_hero_jiyingying_jump_uniqueskill_01_branch_01` | 90 | 0 | `"uniqueskill"` | `10.0` |
| 154 | `female_hero_jiyingying_uniqueskill_01_branch_02` | 360 | 0 | `"uniqueskill"` | `10.0` |
| 155 | `female_hero_jiyingying_jump_uniqueskill_01_branch_02` | 360 | 0 | `"uniqueskill"` | `10.0` |
| 171 | `female_hero_yulinglong_attack_01` | 360 | 0 | none (basic/non-skill) | `0.0` (preserved) |
| 172 | `female_hero_yulinglong_jump_attack_01` | 360 | 0 | none (basic/non-skill) | `0.0` (preserved) |
| 173 | `female_hero_yulinglong_attack_01_branch_01` | 60 | 50 | `delayMs=50>0` | `10.0` |
| 174 | `female_hero_yulinglong_jump_attack_01_branch_01` | 60 | 50 | `delayMs=50>0` | `10.0` |
| 179 | `male_hero_liulian_attack_01` | 90 | 0 | none (basic/non-skill) | `0.0` (preserved) |
| 180 | `male_hero_liulian_jump_attack_01` | 90 | 0 | none (basic/non-skill) | `0.0` (preserved) |
| 198 | `female_hero_caixishi_uniqueskill_01` | 90 | 0 | `"uniqueskill"` | `10.0` |
| 199 | `female_hero_caixishi_jump_uniqueskill_01` | 90 | 0 | `"uniqueskill"` | `10.0` |
| 200 | `female_hero_caixishi_uniqueskill_01_branch_01` | 90 | 0 | `"uniqueskill"` | `10.0` |
| 201 | `female_hero_caixishi_jump_uniqueskill_01_branch_01` | 90 | 0 | `"uniqueskill"` | `10.0` |
| 206 | `female_hero_weiqing_attack_01` | 360 | 0 | none (basic/non-skill) | `0.0` (preserved) |
| 207 | `female_hero_weiqing_jump_attack_01` | 360 | 0 | none (basic/non-skill) | `0.0` (preserved) |
| 210 | `female_hero_weiqing_attack_01_copy_01` | 90 | 0 | none (basic/non-skill) | `0.0` (preserved) |
| 211 | `female_hero_weiqing_jump_attack_01_extend_01_copy_01` | 90 | 0 | none (basic/non-skill) | `0.0` (preserved) |
| 212 | `female_hero_weiqing_attack_01_extend_01_copy_01` | 90 | 0 | none (basic/non-skill) | `0.0` (preserved) |
| 213 | `female_hero_weiqing_uniqueskill_01` | 90 | 0 | `"uniqueskill"` | `10.0` |
| 214 | `female_hero_weiqing_jump_uniqueskill_01` | 90 | 0 | `"uniqueskill"` | `10.0` |
| 217 | `female_hero_weiqing_uniqueskill_01_copy_01` | 90 | 0 | `"uniqueskill"` | `10.0` |
| 218 | `female_hero_weiqing_jump_uniqueskill_01_copy_01` | 90 | 0 | `"uniqueskill"` | `10.0` |
| 222 | `male_hero_hadi_attack_01_branch_01` | 90 | 0 | none (basic/non-skill) | `0.0` (preserved) |
| 223 | `male_hero_hadi_jump_attack_01_branch_01` | 90 | 0 | none (basic/non-skill) | `0.0` (preserved) |
| 224 | `male_hero_hadi_uniqueskill_01` | 90 | 0 | `"uniqueskill"` | `10.0` |
| 225 | `male_hero_hadi_jump_uniqueskill_01` | 90 | 0 | `"uniqueskill"` | `10.0` |
| 226 | `male_hero_hadi_uniqueskill_01_branch_01` | 90 | 0 | `"uniqueskill"` | `10.0` |
| 227 | `male_hero_hadi_jump_uniqueskill_01_branch_01` | 90 | 0 | `"uniqueskill"` | `10.0` |
| 228 | `male_hero_hadi_uniqueskill_01_branch_02` | 90 | 0 | `"uniqueskill"` | `10.0` |
| 229 | `male_hero_hadi_jump_uniqueskill_01_branch_02` | 90 | 0 | `"uniqueskill"` | `10.0` |
| 244 | `male_hero_zhangqiling_attack_01_branch_01_extend_03` | 90 | 0 | none (basic/non-skill) | `0.0` (preserved) |
| 245 | `male_hero_zhangqiling_attack_01_branch_01_extend_01` | 90 | 0 | none (basic/non-skill) | `0.0` (preserved) |
| 246 | `male_hero_zhangqiling_jump_uniqueskill_01` | 90 | 0 | `"uniqueskill"` | `10.0` |
| 247 | `male_hero_zhangqiling_uniqueskill_01` | 90 | 0 | `"uniqueskill"` | `10.0` |
| 248 | `male_hero_zhangqiling_jump_uniqueskill_01_branch_01` | 90 | 0 | `"uniqueskill"` | `10.0` |
| 249 | `male_hero_zhangqiling_uniqueskill_01_branch_01` | 90 | 0 | `"uniqueskill"` | `10.0` |



## `[白刀]` and `[追击状态]` Complete Key-Value Inventory (Baseline `config.cfg`)

Added for `--iron-parry-1v3`: full baseline key-value inventory of `[白刀]` (19 keys) and `[追击状态]` (14 keys) decoded from root `config.cfg` (GB18030 INI wrapped in Base64).

### `[白刀]` (19 keys)

| Key | Type | Baseline Value |
| :--- | :--- | :--- |
| `常规后摇` | `bool` | `true` |
| `激进模式` | `bool` | `true` |
| `开关` | `bool` | `true` |
| `蓝顶时机修正` | `float` | `0.030000` |
| `拖刀闪` | `bool` | `true` |
| `抓长闪` | `bool` | `true` |
| `抓倒地` | `bool` | `true` |
| `抓短闪` | `bool` | `true` |
| `抓攻击` | `bool` | `true` |
| `抓击飞` | `bool` | `true` |
| `抓空手` | `bool` | `true` |
| `抓磐石` | `bool` | `true` |
| `抓起身` | `bool` | `true` |
| `抓切刀` | `bool` | `true` |
| `抓受伤` | `bool` | `true` |
| `抓跳跃` | `bool` | `true` |
| `抓下蹲` | `bool` | `true` |
| `抓站立` | `bool` | `true` |
| `抓振刀` | `bool` | `true` |

### `[追击状态]` (14 keys)

| Key | Type | Baseline Value |
| :--- | :--- | :--- |
| `保留精力` | `float` | `2.000000` |
| `倒地` | `bool` | `true` |
| `攻击后摇` | `bool` | `true` |
| `击飞` | `bool` | `true` |
| `近距离跟闪` | `bool` | `true` |
| `开关` | `bool` | `true` |
| `空手` | `bool` | `true` |
| `起身` | `bool` | `true` |
| `受伤` | `bool` | `true` |
| `通用后摇` | `bool` | `true` |
| `下蹲` | `bool` | `true` |
| `血量劣势不追` | `bool` | `true` |
| `站立` | `bool` | `true` |
| `振刀` | `bool` | `true` |

## Grappling Hook, Ranged Auto-Aim, and Weapon-Swap Key Inventory (`--idris-full-loop-v4`)

Baseline key-value dump from `config.cfg` for `[钩锁]` (absent), `[自瞄]`, `[0]`, `[104]`, `[108]`–`[113]`, and all keys matching `("钩锁", "切枪", "换枪", "爆头", "自瞄", "预判")`.

### `[钩锁]`
- Section not present in baseline `config.cfg` (`0` keys).

### `[自瞄]` (6 keys)
| Key | Type | Baseline Value |
| :--- | :--- | :--- |
| `判断技能` | `bool` | `true` |
| `判断远程` | `bool` | `true` |
| `通用热键` | `int` | `17` |
| `显示范围` | `bool` | `true` |
| `自瞄范围` | `float` | `193.800003` |
| `总开关` | `bool` | `true` |

### Ranged Weapon Sections (`[0]`, `[104]`, `[108]`–`[113]`)
| Section | `aim` | `aim_distance` | `aim_key` | `aim_pos` | `predict` | `predict_time` | `predict_value` | `smooth_x` | `smooth_y` | `speed_x` | `speed_y` |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `[0]` | `true` | `100.000000` | `162` | `1` | `true` | `0.000000` | `0.000000` | `25.000000` | `24.200001` | `5.000000` | `5.000000` |
| `[104]` | `true` | `100.000000` | `162` | `0` | `true` | `0.105000` | `1.040000` | `50.000000` | `50.000000` | `10.000000` | `10.000000` |
| `[108]` | `true` | `100.000000` | `162` | `0` | `true` | `0.100000` | `1.000000` | `15.000000` | `15.000000` | `5.000000` | `5.000000` |
| `[109]` | `true` | `100.000000` | `162` | `2` | `true` | `0.100000` | `1.000000` | `15.000000` | `15.000000` | `5.000000` | `5.000000` |
| `[110]` | `true` | `100.000000` | `162` | `1` | `true` | `0.100000` | `1.000000` | `15.000000` | `15.000000` | `5.000000` | `5.000000` |
| `[111]` | `true` | `100.000000` | `1` | `1` | `true` | `0.100000` | `1.000000` | `15.000000` | `15.000000` | `5.000000` | `5.000000` |
| `[112]` | `true` | `100.000000` | `162` | `1` | `true` | `0.100000` | `1.000000` | `23.299999` | `22.700001` | `5.000000` | `5.000000` |
| `[113]` | `true` | `100.000000` | `162` | `0` | `true` | `0.070000` | `1.000000` | `22.299999` | `22.200001` | `6.000000` | `6.100000` |

### Cross-Section Keys Matching `("钩锁", "切枪", "换枪", "爆头", "自瞄", "预判")`
| Section | Key | Type | Baseline Value |
| :--- | :--- | :--- | :--- |
| `[博弈]` | `钩锁颠勺按键` | `int` | `20` |
| `[连招]` | `钩锁时机修正` | `float` | `0.000000` |
| `[热键]` | `自瞄开关` | `int` | `123` |
| `[双刀流]` | `钩锁双压` | `bool` | `false` |
| `[游戏按键]` | `钩锁` | `int` | `81` |
| `[自瞄]` | `自瞄范围` | `float` | `193.800003` |

## 1-Click Batch Launcher CRLF & UAC `%~dp0` Working-Directory Fix

- [`tuner.py`](file:///home/antigravity/xiandao839-star/config/tuner.py) (`--auto-setup` via `_write_crlf_bat_files`) now generates `Toi_Uu_Toan_Dien_1_Cham.bat` and `Khoi_Phuc_Mac_Dinh.bat` with `encoding="utf-8"` (no BOM) and `newline="\r\n"` (Windows CRLF) for `cmd.exe` compatibility.
- Both `.bat` scripts perform a standard `net session >nul 2>&1` UAC elevation check (`Start-Process -FilePath '%~f0' -Verb RunAs`), immediately lock the working directory with `cd /d "%~dp0"`, quote all file paths, validate `python`/`tuner.py`/`naraka_potato.nip`/`tuned_output\`/`idris_booster.exe` with `if errorlevel 1` checks, and end every success/error branch with `echo.` and `pause`.

## 3-Tier No-Python Net-Cafe Launcher & `tuner.exe` Build Workflow

- **3-Tier Execution Priority ([`Toi_Uu_Toan_Dien_1_Cham.bat`](file:///home/antigravity/xiandao839-star/config/Toi_Uu_Toan_Dien_1_Cham.bat), [`Khoi_Phuc_Mac_Dinh.bat`](file:///home/antigravity/xiandao839-star/config/Khoi_Phuc_Mac_Dinh.bat), [`tuner.py`](file:///home/antigravity/xiandao839-star/config/tuner.py))**:
  1. **Tier 1 (`tuner.exe`)**: Uses standalone `"%~dp0tuner.exe"` directly if present (zero Python dependency).
  2. **Tier 2 (System Python)**: Falls back to `python` or `py -3` with `"%~dp0tuner.py"` when available and functional (`-c "import sys"` check bypasses Windows Store alias stubs).
  3. **Tier 3 (Net-Cafe Prebuilt `tuned_output\`)**: If neither `tuner.exe` nor Python exists, checks `"%~dp0tuned_output\"` for all 5 prebuilt files (`config.cfg`, `SkillInfos.bin`, `ComboInfos.bin`, `learned.bin`, `Style.bin`) and prints `[INFO] May khong co Python - Su dung bo 5 file cau hinh da xuat san trong tuned_output\`, continuing with PowerShell deployment, `naraka_potato.nip` import, Potato Registry optimization, and `idris_booster.exe` / Win32 PowerShell boost. Only errors when both runners and `tuned_output\` files are missing.
- **Automated Windows Executable Build ([`.github/workflows/build_exe.yml`](file:///home/antigravity/xiandao839-star/config/.github/workflows/build_exe.yml))**: Compiles `tuner.py` into `tuner.exe` on `windows-latest` via `pyinstaller --onefile --clean --name tuner tuner.py` on `push` to `main` or `workflow_dispatch`, uploading to workflow artifacts and the `latest` GitHub Release.
