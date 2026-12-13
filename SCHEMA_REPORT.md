# Binary & Configuration Schema Report

This report documents the observed file formats, encodings, byte offsets, record strides, data types, field semantics, and baseline values for `config.cfg`, `SkillInfos.bin`, `ComboInfos.bin`, and `learned.bin` in `xiandao839-star/config`.

## 1. File Inventory

| File | Size (bytes) | SHA-256 | Container / Format | Header | Record Count | Record Stride | Checksum / Footer |
| :--- | ---: | :--- | :--- | :--- | ---: | ---: | :--- |
| `config.cfg` | 56,644 | `5a7f947c82761fb154ce6f2074eca6301e2198c509a43dc052f52cf0fbce4a15` | Single-line Base64 wrapping GB18030 INI | None (`[]` section at line 1) | 78 sections / 2,848 keys | Variable text lines (LF) | None |
| `SkillInfos.bin` | 404,372 | `9007666ab4b2b450f2b5e624cc85d626c2aaf99f22ca4b587734b4e016026a9e` | Fixed-stride LE binary array | `uint32` count (`0x0000018e`) | 398 | 1,016 bytes (`0x3f8`) | None (`4 + 398 * 1016 = 404,372`) |
| `ComboInfos.bin` | 80,572 | `50113b0f2d02e56b6292131a4c41ec02e992ce670fd0285a3bd31a925e099594` | Fixed-stride LE binary array | `uint32` count (`0x00000175`) | 373 | 216 bytes (`0x0d8`) | None (`4 + 373 * 216 = 80,572`) |
| `learned.bin` | 98,564 | `0127e51e02070f0dbaef252ef7440be075eaaff4a6944475326ffa9fd15e3492` | Fixed-stride LE binary array | `uint32` count (`0x000001c0`) | 448 | 220 bytes (`0x0dc`) | None (`4 + 448 * 220 = 98,564`) |

---

## 2. `config.cfg` Layout & Parameter Map

### 2.1 Outer & Inner Encoding

- **Outer layer**: Continuous single-line ASCII Base64 string (`56,644` bytes, no line breaks, `==` padding at EOF).
  - First 64 bytes hex: `57 31 30 4b 73 36 4f 35 35 72 72 7a 30 71 45 39 64 48 4a 31 5a 51 71 38 70 4c 33 34 78 4b 50 4b 76 54 31 30 63 6e 56 6c 43 73 43 32 74 71 58 4b 73 62 76 36 30 4e 37 56 2f 54 30 77 4c 6a 41 79` (`W10Ks6O5...`)
  - Last 32 bytes hex: `31 62 37 42 6f 6a 31 30 63 6e 56 6c 43 74 65 6c 31 66 47 31 74 6a 31 30 63 6e 56 6c 43 67 3d 3d` (`1b7Boj10cnVlCtel1fG1tj10cnVlCg==`)
- **Inner decoded layer**: `42,481` bytes of `GB18030` (also 100% round-trip compatible with `GBK`) INI text using Unix LF (`0x0a`) line endings (`2,926` lines total, trailing `\n`).
  - Decoded first 64 bytes hex: `5b 5d 0a b3 a3 b9 e6 ba f3 d2 a1 3d 74 72 75 65 0a bc a4 bd f8 c4 a3 ca bd 3d 74 72 75 65 0a c0 b6 b6 a5 ca b1 bb fa d0 de d5 fd 3d 30 2e 30 32 30 30 30 30 0a c2 fd d0 ee c1 a6 b2 bb d1 b9 b3 a4 c9 c1 3d`
  - Decoded lines 1–4 text:
    ```ini
    []
    常规后摇=true
    激进模式=true
    蓝顶时机修正=0.020000
    ```

### 2.2 Section & Value Type Breakdown

- **Total lines**: `2,926` (`78` unique `[Section]` headers + `2,848` `key=value` entries)
- **Value types**:
  - `bool` (`true` / `false`): `2,623` entries
  - `float` (`%.6f` decimal format): `142` entries
  - `int` (decimal integer: section/preset IDs, virtual key codes, ports, baud rates, modes): `80` entries
  - `str` (IP addresses & device UUID): `3` entries (`[DHZBOX] IP`, `[KmboxNet] IP`, `[KmboxNet] UUID`)

### 2.3 Key Numeric Parameters in `config.cfg`

| Category | Section(s) | Key(s) | Data Type | Current Value(s) | Semantics & Tuning Role |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Delay / Timing Offset | `[博弈]` | `CCA延迟` | `float` (s) | `0.050000` (50 ms) | CCA trigger delay; scaled by `--delay-scale` |
| Delay / Timing Offset | `[振刀]` | `敌人延迟` | `float` (s) | `0.060000` (60 ms) | Enemy reaction delay; scaled by `--delay-scale` |
| Delay / Timing Offset | `[振刀]` | `额外时间` | `float` (s) | `0.120000` (120 ms) | Extra parry timing offset; scaled by `--delay-scale` |
| Delay / Timing Offset | `[振刀]` | `额外时间_闪避` | `float` (s) | `0.040000` (40 ms) | Extra dodge timing offset; scaled by `--delay-scale` |
| Delay / Timing Offset | `[]`, 24 weapon/combat sections (`[白刀]`..`[匕首]`) | `蓝顶时机修正` | `float` (s) | `0.020000` / `0.030000` (20–30 ms) | Blue-clash timing offset; scaled by `--delay-scale` |
| Delay / Timing Offset | `[连招]`, `[拟人]` | `钩锁时机修正`, `蓄点嫖刀时机修正`, `嫖刀时机修正` | `float` (s) | `0.000000` | Timing correction offsets (0 s); scaled by `--delay-scale` |
| Detection Radius / Range | `[0]`, `[104]`, `[108]`–`[113]` | `aim_distance` | `float` | `100.000000` | Per-weapon/ID target detection distance; scaled by `--range-mult` |
| Detection Radius / Range | `[多人模式]` | `检测范围` | `float` | `10.000000` | Multi-target detection radius; scaled by `--range-mult` |
| Detection Radius / Range | `[盲区指针]` | `检测距离`, `绘制范围` | `float` | `100.000000`, `500.000000` | Off-screen indicator detection & draw radii; scaled by `--range-mult` |
| Detection Radius / Range | `[预警提示]` | `警告距离` | `float` | `100.000000` | Alert detection radius; scaled by `--range-mult` |
| Detection Radius / Range | `[追击]` | `最大追击距离` | `float` | `100.000000` | Max chase detection distance; scaled by `--range-mult` |
| Detection Radius / Range | `[自瞄]` | `自瞄范围` | `float` | `500.000000` | Global aim detection radius; scaled by `--range-mult` |
| Window Duration | `[博弈]` | `最小蓄力时间`, `最大蓄力时间` | `float` (s) | `0.350000`, `0.800000` | Charge hold bounds (preserved) |
| Lead / Smoothing / Speed | `[0]`, `[104]`, `[108]`–`[113]` | `predict_time`, `predict_value`, `smooth_x/y`, `speed_x/y` | `float` | `0.000000`–`0.106000`, `0.0`–`1.0`, `15.0`–`50.0`, `5.0`–`10.0` | Prediction & cursor response weights (preserved) |
| Weights / Probabilities | `[拟人]`, `[Activator]`, `[振刀]` | `*概率`, `*阈值`, `1.0*`, `2.0*`, `itemYinghuochongAnger` | `float` | `0.000000`–`1.000000` | Decision weights & resource thresholds (preserved) |
| Angular Limits | `[振刀]`, `[追击]` | `技能角度限制`, `角度限制`, `追击角度` | `float` (deg) | `360.000000`, `90.000000` | Angular sector bounds (preserved) |
| Record / Preset IDs & Keys | `[0]..[113]`, `[*连招]`, `[热键]`, `[游戏按键]`, hardware sections | `id`, `aim_key`, `aim_pos`, `Port`, `UUID`, etc. | `int` / `str` | `0`, `1`, `162`, `5120`, `5F3A5C53`, etc. | Identifiers, keycodes, device settings (preserved) |

---

## 3. Binary Files Overview (`SkillInfos.bin`, `ComboInfos.bin`, `learned.bin`)

All three `.bin` files share the same little-endian packed array framing:

- **File Header (`0x0000..0x0003`, 4 bytes)**: `uint32` little-endian `record_count`. No magic signature, no separate string table, and no trailing checksum or alignment footer.
- **Records (`0x0004..EOF`)**: Contiguous fixed-stride structures (`record_count * record_stride` bytes). Every record begins with a fixed-size `UTF-16LE` (`wchar_t[]`) NUL-terminated identifier string buffer (zero-padded to full buffer size), followed immediately by 4-byte aligned IEEE-754 `float32` little-endian fields.

---

## 4. `SkillInfos.bin` Layout

- **File Header**: `0x0000..0x0003` -> `uint32` LE = `398` (`8e 01 00 00`)
- **Record Stride**: `1,016` bytes (`0x3f8`), 4-byte and 8-byte aligned (`4 + 398 * 1016 = 404,372` bytes)

### 4.1 Record Field Map (`0x000..0x3f7`)

| Offset | Size | Type | Field Name | Non-zero Count | Observed Range | Semantics & Scaling |
| :--- | ---: | :--- | :--- | ---: | :--- | :--- |
| `0x000` (`0`) | 1,000 B | `wchar_t[500]` (UTF-16LE) | `name` | 398 / 398 | 25–76 chars (`0x098..0x3e7` all `0x00`) | Skill/animation identifier key |
| `0x3e8` (`1000`) | 4 B | `float32` LE | `range` | 352 / 398 | `1.0` – `30.0` (46 entries `0.0`) | Detection radius (meters); scaled by `--range-mult` when `> 0` |
| `0x3ec` (`1004`) | 4 B | `float32` LE | `angle` | 398 / 398 | `60.0` – `360.0` | Detection sector FOV (degrees); preserved |
| `0x3f0` (`1008`) | 4 B | `float32` LE | `reserved` | 0 / 398 | `0.0` | Unused / zero-initialized slot; preserved |
| `0x3f4` (`1012`) | 4 B | `float32` LE | `delayMs` | 42 / 398 | `40.3` – `150.0` (`40.3, 40.9, 50.0, 50.8, 94.2, 100.0, 150.0`) | Millisecond trigger delay threshold; scaled by `--delay-scale` |

### 4.2 Verbatim Hex Samples (`SkillInfos.bin`)

**File Header (`0x0000..0x003f`)**:
```text
8e 01 00 00 66 00 65 00 6d 00 61 00 6c 00 65 00 5f 00 68 00 65 00 72 00 6f 00 5f 00 79 00 61 00 6f 00 64 00 61 00 6f 00 6a 00 69 00 5f 00 61 00 74 00 74 00 61 00 63 00 6b 00 5f 00 30 00 31 00
```

**Sample Records (tail bytes `0x3e8..0x3f7`)**:

| Index | `name` | Tail Hex (`+0x3e8..+0x3f7`) | `range` (`+0x3e8`) | `angle` (`+0x3ec`) | `reserved` (`+0x3f0`) | `delayMs` (`+0x3f4`) |
| ---: | :--- | :--- | ---: | ---: | ---: | ---: |
| 0 | `female_hero_yaodaoji_attack_01` | `00 00 40 40 00 00 70 42 00 00 00 00 00 00 48 42` | 3.0 | 60.0 | 0.0 | 50.0 |
| 9 | `female_hero_yaodaoji_uniqueskill_attack_01_branch_03` | `cd cc 04 41 66 e6 0c 43 00 00 00 00 00 00 00 00` | 8.3 | 140.9 | 0.0 | 0.0 |
| 24 | `female_hero_yaodaoji_jump_uniqueskill_01_02_copy_02` | `00 00 a0 41 00 00 b4 42 00 00 00 00 00 00 c8 42` | 20.0 | 90.0 | 0.0 | 100.0 |
| 65 | `female_hero_desertassassin_attack_01_90_copy_04` | `00 00 a0 41 00 00 b4 43 00 00 00 00 00 00 16 43` | 20.0 | 360.0 | 0.0 | 150.0 |

---

## 5. `ComboInfos.bin` Layout

- **File Header**: `0x0000..0x0003` -> `uint32` LE = `373` (`75 01 00 00`)
- **Record Stride**: `216` bytes (`0x0d8`), 4-byte and 8-byte aligned (`4 + 373 * 216 = 80,572` bytes)

### 5.1 Record Field Map (`0x000..0x0d7`)

| Offset | Size | Type | Field Name | Non-zero Count | Observed Range | Semantics & Scaling |
| :--- | ---: | :--- | :--- | ---: | :--- | :--- |
| `0x000` (`0`) | 200 B | `wchar_t[100]` (UTF-16LE) | `name` | 373 / 373 | 23–50 chars (`0x064..0x0c7` all `0x00`) | Combo animation identifier key |
| `0x0c8` (`200`) | 4 B | `float32` LE | `range` | 373 / 373 | `4.4` – `30.0` | Detection radius (meters); scaled by `--range-mult` |
| `0x0cc` (`204`) | 4 B | `float32` LE | `angle` | 373 / 373 | `59.2` – `360.0` | Detection sector FOV (degrees); preserved |
| `0x0d0` (`208`) | 4 B | `float32` LE | `reserved` | 0 / 373 | `0.0` | Unused / zero-initialized slot; preserved |
| `0x0d4` (`212`) | 4 B | `float32` LE (or raw `uint32`) | `delayMs` | 23 valid / 373 (+3 artifacts) | `25.3` – `200.0` ms | Millisecond trigger delay threshold; valid floats (`>= 1e-3`) scaled by `--delay-scale` |

> [!NOTE]
> Three records in `ComboInfos.bin` (`[0]` `male_fan_attack_light_03`, `[87]` `male_dagger_attack_heavy_03`, and `[212]` `male_dualhalberd_attack_light_09`) contain the raw 4-byte pattern `6d 00 61 00` (`0x0061006d`, UTF-16LE `"ma"`, subnormal IEEE-754 float `8.908196e-39`) at `+0x0d4` due to uninitialized stack/buffer bytes in the original binary export. `tuner.py` preserves those exact 4 raw bytes verbatim rather than treating subnormal bytes as a delay float.

### 5.2 Verbatim Hex Samples (`ComboInfos.bin`)

**File Header (`0x0000..0x003f`)**:
```text
75 01 00 00 6d 00 61 00 6c 00 65 00 5f 00 66 00 61 00 6e 00 5f 00 61 00 74 00 74 00 61 00 63 00 6b 00 5f 00 6c 00 69 00 67 00 68 00 74 00 5f 00 30 00 33 00 00 00 00 00 00 00 00 00 00 00 00 00
```

**Sample Records (tail bytes `0x0c8..0x0d7`)**:

| Index | `name` | Tail Hex (`+0x0c8..+0x0d7`) | `range` (`+0x0c8`) | `angle` (`+0x0cc`) | `reserved` (`+0x0d0`) | `delayMs` (`+0x0d4`) |
| ---: | :--- | :--- | ---: | ---: | ---: | :--- |
| 0 | `male_fan_attack_light_03` | `00 00 b0 40 00 00 b4 42 00 00 00 00 6d 00 61 00` | 5.5 | 90.0 | 0.0 | `0x0061006d` (artifact) |
| 2 | `male_fan_attack_hold_light_01` | `cd cc fc 40 33 33 31 43 00 00 00 00 cd cc 91 42` | 7.9 | 177.2 | 0.0 | `72.9` |
| 24 | `male_sw_attack_hold_light_01` | `cd cc 1c 41 00 00 b4 43 00 00 00 00 cd cc 54 42` | 9.8 | 360.0 | 0.0 | `53.2` |
| 79 | `male_katana_hang_wall_attack_light_01_2` | `00 00 f0 41 66 e6 48 43 00 00 00 00 00 00 48 43` | 30.0 | 200.9 | 0.0 | `200.0` |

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
