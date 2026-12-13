#!/usr/bin/env python3
"""Schema-preserving parser, tuner, and verifier for config.cfg, SkillInfos.bin, ComboInfos.bin, learned.bin, and Style.bin."""

from __future__ import annotations

import argparse
import base64
from dataclasses import dataclass
import hashlib
import math
from pathlib import Path
import struct
import sys


DELAY_SECTION_KEYS: frozenset[tuple[str, str]] = frozenset(
    {
        ("博弈", "CCA延迟"),
        ("振刀", "敌人延迟"),
        ("振刀", "额外时间"),
        ("振刀", "额外时间_闪避"),
    }
)

DELAY_ANY_SECTION_KEYS: frozenset[str] = frozenset(
    {
        "蓝顶时机修正",
        "钩锁时机修正",
        "蓄点嫖刀时机修正",
        "嫖刀时机修正",
    }
)

RANGE_SECTION_KEYS: frozenset[tuple[str, str]] = frozenset(
    {
        ("多人模式", "检测范围"),
        ("盲区指针", "检测距离"),
        ("盲区指针", "绘制范围"),
        ("预警提示", "警告距离"),
        ("追击", "最大追击距离"),
        ("自瞄", "自瞄范围"),
    }
)

SUPER_RANGE_MULT = 1.40
SUPER_ANGLE_DEG = 360.0
SUPER_WINDOW_START_THRESHOLD = 0.12
SUPER_WINDOW_START_DELTA = 0.05
SUPER_WINDOW_START_MIN = 0.05
SUPER_WINDOW_END_DELTA = 0.08


@dataclass(frozen=True)
class BinarySchema:
    filename: str
    str_bytes: int
    record_stride: int
    tail_format: str
    field_names: tuple[str, ...]
    range_index: int
    angle_index: int
    delay_index: int
    window_start_index: int | None = None
    window_end_index: int | None = None


BINARY_SCHEMAS: tuple[BinarySchema, ...] = (
    BinarySchema(
        filename="SkillInfos.bin",
        str_bytes=1000,
        record_stride=1016,
        tail_format="<4f",
        field_names=("range", "angle", "reserved", "delayMs"),
        range_index=0,
        angle_index=1,
        delay_index=3,
    ),
    BinarySchema(
        filename="ComboInfos.bin",
        str_bytes=200,
        record_stride=216,
        tail_format="<4f",
        field_names=("range", "angle", "reserved", "delayMs"),
        range_index=0,
        angle_index=1,
        delay_index=3,
    ),
    BinarySchema(
        filename="learned.bin",
        str_bytes=200,
        record_stride=220,
        tail_format="<5f",
        field_names=("range", "angle", "delayMs", "windowStart", "windowEnd"),
        range_index=0,
        angle_index=1,
        delay_index=2,
        window_start_index=3,
        window_end_index=4,
    ),
)


@dataclass
class BinaryRecord:
    raw_name_buf: bytes
    name: str
    raw_tail: bytearray
    schema: BinarySchema

    def get_uint32(self, idx: int) -> int:
        off = idx * 4
        return struct.unpack_from("<I", self.raw_tail, off)[0]

    def get_float(self, idx: int) -> float:
        off = idx * 4
        return struct.unpack_from("<f", self.raw_tail, off)[0]

    def set_float(self, idx: int, value: float) -> None:
        off = idx * 4
        struct.pack_into("<f", self.raw_tail, off, value)

    def get_raw_slot(self, idx: int) -> bytes:
        off = idx * 4
        return bytes(self.raw_tail[off : off + 4])

    @staticmethod
    def is_valid_positive_float(raw_slot: bytes) -> bool:
        uval = struct.unpack("<I", raw_slot)[0]
        if uval == 0:
            return False
        fval = struct.unpack("<f", raw_slot)[0]
        return math.isfinite(fval) and fval >= 1e-3

    def to_bytes(self) -> bytes:
        return self.raw_name_buf + bytes(self.raw_tail)


@dataclass
class BinaryTable:
    schema: BinarySchema
    count: int
    records: list[BinaryRecord]

    @classmethod
    def parse(cls, data: bytes, schema: BinarySchema) -> BinaryTable:
        if len(data) < 4:
            raise ValueError(f"{schema.filename}: file too short ({len(data)} bytes)")
        count = struct.unpack_from("<I", data, 0)[0]
        expected_len = 4 + count * schema.record_stride
        if len(data) != expected_len:
            raise ValueError(
                f"{schema.filename}: size mismatch: got {len(data)}, expected {expected_len} "
                f"for count={count} and stride={schema.record_stride}"
            )

        records: list[BinaryRecord] = []
        tail_size = schema.record_stride - schema.str_bytes
        for i in range(count):
            start = 4 + i * schema.record_stride
            rec_bytes = data[start : start + schema.record_stride]
            raw_name_buf = rec_bytes[: schema.str_bytes]
            raw_tail = bytearray(rec_bytes[schema.str_bytes : schema.str_bytes + tail_size])
            end = schema.str_bytes
            for j in range(0, schema.str_bytes, 2):
                if raw_name_buf[j : j + 2] == b"\x00\x00":
                    end = j
                    break
            name = raw_name_buf[:end].decode("utf-16le")
            records.append(
                BinaryRecord(
                    raw_name_buf=raw_name_buf,
                    name=name,
                    raw_tail=raw_tail,
                    schema=schema,
                )
            )
        return cls(schema=schema, count=count, records=records)

    def serialize(self) -> bytes:
        chunks = [struct.pack("<I", self.count)]
        chunks.extend(rec.to_bytes() for rec in self.records)
        return b"".join(chunks)

    def tune(self, delay_scale: float, range_mult: float) -> tuple[int, int]:
        ranges_updated = 0
        delays_updated = 0
        for rec in self.records:
            r_slot = rec.get_raw_slot(self.schema.range_index)
            if rec.is_valid_positive_float(r_slot):
                orig_r = rec.get_float(self.schema.range_index)
                rec.set_float(self.schema.range_index, orig_r * range_mult)
                if range_mult != 1.0:
                    ranges_updated += 1
            d_slot = rec.get_raw_slot(self.schema.delay_index)
            if rec.is_valid_positive_float(d_slot):
                orig_d = rec.get_float(self.schema.delay_index)
                rec.set_float(self.schema.delay_index, orig_d * delay_scale)
                if delay_scale != 1.0:
                    delays_updated += 1
        return ranges_updated, delays_updated

    def apply_super_preset(self) -> tuple[int, int, int, int]:
        ranges_updated = 0
        angles_updated = 0
        delays_zeroed = 0
        windows_adjusted = 0
        for rec in self.records:
            r_slot = rec.get_raw_slot(self.schema.range_index)
            if rec.is_valid_positive_float(r_slot):
                orig_r = rec.get_float(self.schema.range_index)
                rec.set_float(self.schema.range_index, orig_r * SUPER_RANGE_MULT)
                ranges_updated += 1

            orig_ang = rec.get_float(self.schema.angle_index)
            rec.set_float(self.schema.angle_index, SUPER_ANGLE_DEG)
            if orig_ang != SUPER_ANGLE_DEG:
                angles_updated += 1

            d_slot = rec.get_raw_slot(self.schema.delay_index)
            if rec.is_valid_positive_float(d_slot):
                rec.set_float(self.schema.delay_index, 0.0)
                delays_zeroed += 1

            if (
                self.schema.window_start_index is not None
                and self.schema.window_end_index is not None
            ):
                ws = rec.get_float(self.schema.window_start_index)
                if ws > SUPER_WINDOW_START_THRESHOLD:
                    rec.set_float(
                        self.schema.window_start_index,
                        max(SUPER_WINDOW_START_MIN, ws - SUPER_WINDOW_START_DELTA),
                    )
                we = rec.get_float(self.schema.window_end_index)
                rec.set_float(self.schema.window_end_index, we + SUPER_WINDOW_END_DELTA)
                windows_adjusted += 1

        return ranges_updated, angles_updated, delays_zeroed, windows_adjusted


@dataclass
class StyleTable:
    """Flat array of 16-byte float32[4] RGBA UI/ESP theme color vectors in Style.bin."""

    colors: list[tuple[float, float, float, float]]

    @classmethod
    def parse(cls, data: bytes) -> StyleTable:
        if len(data) == 0 or len(data) % 16 != 0:
            raise ValueError(
                f"Style.bin: expected non-empty multiple of 16 bytes, got {len(data)}"
            )
        count = len(data) // 16
        colors: list[tuple[float, float, float, float]] = []
        for i in range(count):
            rgba = struct.unpack_from("<4f", data, i * 16)
            if not all(math.isfinite(c) for c in rgba):
                raise ValueError(f"Style.bin: non-finite float in entry {i}: {rgba}")
            colors.append((rgba[0], rgba[1], rgba[2], rgba[3]))
        return cls(colors=colors)

    def serialize(self) -> bytes:
        return b"".join(struct.pack("<4f", *rgba) for rgba in self.colors)


@dataclass
class ConfigEntry:
    section: str
    raw_line: str
    key: str | None = None
    value: str | None = None


class ConfigDocument:
    def __init__(self, entries: list[ConfigEntry], trailing_newline: bool) -> None:
        self.entries = entries
        self.trailing_newline = trailing_newline

    @classmethod
    def parse(cls, raw_bytes: bytes) -> ConfigDocument:
        decoded_bytes = base64.b64decode(raw_bytes, validate=True)
        text = decoded_bytes.decode("gb18030")
        trailing_newline = text.endswith("\n")
        lines = text.splitlines()

        entries: list[ConfigEntry] = []
        current_section = ""
        for line in lines:
            if line.startswith("[") and line.endswith("]"):
                current_section = line[1:-1]
                entries.append(ConfigEntry(section=current_section, raw_line=line))
            elif "=" in line:
                key, value = line.split("=", 1)
                entries.append(
                    ConfigEntry(
                        section=current_section,
                        raw_line=line,
                        key=key,
                        value=value,
                    )
                )
            else:
                entries.append(ConfigEntry(section=current_section, raw_line=line))
        return cls(entries=entries, trailing_newline=trailing_newline)

    def serialize(self) -> bytes:
        rendered_lines: list[str] = []
        for entry in self.entries:
            if entry.key is not None and entry.value is not None:
                rendered_lines.append(f"{entry.key}={entry.value}")
            else:
                rendered_lines.append(entry.raw_line)
        text = "\n".join(rendered_lines)
        if self.trailing_newline:
            text += "\n"
        encoded_gb = text.encode("gb18030")
        return base64.b64encode(encoded_gb)

    @staticmethod
    def is_delay_key(section: str, key: str) -> bool:
        return (section, key) in DELAY_SECTION_KEYS or key in DELAY_ANY_SECTION_KEYS

    @staticmethod
    def is_range_key(section: str, key: str) -> bool:
        if (section, key) in RANGE_SECTION_KEYS:
            return True
        return section.isdigit() and key == "aim_distance"

    @staticmethod
    def is_parry_angle_key(section: str, key: str) -> bool:
        return section == "振刀" and key == "角度限制"

    @staticmethod
    def is_probability_key(key: str) -> bool:
        return key.endswith("概率")

    def tune(self, delay_scale: float, range_mult: float) -> tuple[int, int]:
        ranges_updated = 0
        delays_updated = 0
        for entry in self.entries:
            if entry.key is None or entry.value is None:
                continue
            if self.is_range_key(entry.section, entry.key):
                val = float(entry.value)
                new_val = val * range_mult
                if range_mult != 1.0:
                    entry.value = f"{new_val:.6f}"
                    if val != 0.0:
                        ranges_updated += 1
            elif self.is_delay_key(entry.section, entry.key):
                val = float(entry.value)
                new_val = val * delay_scale
                if delay_scale != 1.0:
                    entry.value = f"{new_val:.6f}"
                    if val != 0.0:
                        delays_updated += 1
        return ranges_updated, delays_updated

    def apply_super_preset(self) -> tuple[int, int, int, int]:
        delays_zeroed = 0
        angles_updated = 0
        probs_updated = 0
        ranges_updated = 0
        for entry in self.entries:
            if entry.key is None or entry.value is None:
                continue
            if self.is_delay_key(entry.section, entry.key):
                entry.value = "0.000000"
                delays_zeroed += 1
            elif self.is_parry_angle_key(entry.section, entry.key):
                entry.value = "360.000000"
                angles_updated += 1
            elif self.is_probability_key(entry.key):
                entry.value = "1.000000"
                probs_updated += 1
            elif self.is_range_key(entry.section, entry.key):
                val = float(entry.value)
                entry.value = f"{val * SUPER_RANGE_MULT:.6f}"
                if val != 0.0:
                    ranges_updated += 1
        return delays_zeroed, angles_updated, probs_updated, ranges_updated


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def float32_roundtrip(value: float) -> float:
    return struct.unpack("<f", struct.pack("<f", value))[0]


def verify_roundtrip(input_dir: Path) -> None:
    cfg_raw = (input_dir / "config.cfg").read_bytes()
    cfg_roundtrip = ConfigDocument.parse(cfg_raw).serialize()
    if cfg_roundtrip != cfg_raw:
        raise AssertionError(
            f"config.cfg lossless round-trip mismatch: {len(cfg_roundtrip)} vs {len(cfg_raw)} bytes"
        )
    print(
        f"[PASS] round-trip identity config.cfg: {len(cfg_raw)} bytes, "
        f"sha256={sha256_bytes(cfg_raw)}"
    )

    for schema in BINARY_SCHEMAS:
        raw = (input_dir / schema.filename).read_bytes()
        tbl = BinaryTable.parse(raw, schema)
        rt = tbl.serialize()
        if rt != raw:
            raise AssertionError(f"{schema.filename} lossless round-trip mismatch")
        print(
            f"[PASS] round-trip identity {schema.filename}: {len(raw)} bytes, "
            f"records={tbl.count}, sha256={sha256_bytes(raw)}"
        )

    style_raw = (input_dir / "Style.bin").read_bytes()
    style_tbl = StyleTable.parse(style_raw)
    style_rt = style_tbl.serialize()
    if style_rt != style_raw:
        raise AssertionError("Style.bin lossless round-trip mismatch")
    print(
        f"[PASS] round-trip identity Style.bin: {len(style_raw)} bytes, "
        f"rgba_vectors={len(style_tbl.colors)}, sha256={sha256_bytes(style_raw)}"
    )


def verify_style_preserved(input_dir: Path, output_dir: Path) -> None:
    in_style_path = input_dir / "Style.bin"
    out_style_path = output_dir / "Style.bin"
    if not out_style_path.is_file():
        raise FileNotFoundError(f"Missing tuned file: {out_style_path}")
    in_style_raw = in_style_path.read_bytes()
    out_style_raw = out_style_path.read_bytes()
    out_style_tbl = StyleTable.parse(out_style_raw)
    if in_style_raw != out_style_raw:
        raise AssertionError(
            f"Style.bin mismatch: {sha256_bytes(in_style_raw)} != {sha256_bytes(out_style_raw)}"
        )
    print(
        f"[PASS] tuned Style.bin: {len(out_style_raw)} bytes, "
        f"rgba_vectors={len(out_style_tbl.colors)}, exact_preserved=True"
    )


def verify_tuned_outputs(
    input_dir: Path,
    output_dir: Path,
    delay_scale: float,
    range_mult: float,
) -> None:
    # 1. Verify config.cfg
    in_cfg_path = input_dir / "config.cfg"
    out_cfg_path = output_dir / "config.cfg"
    if not out_cfg_path.is_file():
        raise FileNotFoundError(f"Missing tuned file: {out_cfg_path}")

    in_cfg_raw = in_cfg_path.read_bytes()
    out_cfg_raw = out_cfg_path.read_bytes()
    in_cfg = ConfigDocument.parse(in_cfg_raw)
    out_cfg = ConfigDocument.parse(out_cfg_raw)

    expected_cfg = ConfigDocument.parse(in_cfg_raw)
    expected_cfg.tune(delay_scale=delay_scale, range_mult=range_mult)
    expected_cfg_raw = expected_cfg.serialize()
    if out_cfg_raw != expected_cfg_raw:
        raise AssertionError(
            f"config.cfg output mismatch: {len(out_cfg_raw)} bytes != expected {len(expected_cfg_raw)} bytes"
        )
    if len(in_cfg.entries) != len(out_cfg.entries):
        raise AssertionError(
            f"config.cfg line count changed: {len(in_cfg.entries)} -> {len(out_cfg.entries)}"
        )

    cfg_range_checked = 0
    cfg_delay_checked = 0
    for idx, (orig, tuned) in enumerate(zip(in_cfg.entries, out_cfg.entries), 1):
        if orig.section != tuned.section or orig.key != tuned.key:
            raise AssertionError(f"config.cfg line {idx} key/section mismatch")
        if orig.key is None:
            if orig.raw_line != tuned.raw_line:
                raise AssertionError(f"config.cfg line {idx} header mismatch")
            continue
        assert orig.value is not None and tuned.value is not None
        if ConfigDocument.is_range_key(orig.section, orig.key):
            expected = f"{float(orig.value) * range_mult:.6f}"
            if tuned.value != expected:
                raise AssertionError(
                    f"config.cfg [{orig.section}] {orig.key}: got {tuned.value}, expected {expected}"
                )
            cfg_range_checked += 1
        elif ConfigDocument.is_delay_key(orig.section, orig.key):
            expected = f"{float(orig.value) * delay_scale:.6f}"
            if tuned.value != expected:
                raise AssertionError(
                    f"config.cfg [{orig.section}] {orig.key}: got {tuned.value}, expected {expected}"
                )
            cfg_delay_checked += 1
        elif orig.value != tuned.value:
            raise AssertionError(
                f"config.cfg unexpected change at [{orig.section}] {orig.key}: "
                f"{orig.value} -> {tuned.value}"
            )

    print(
        f"[PASS] tuned config.cfg: {len(out_cfg_raw)} bytes (delta={len(out_cfg_raw) - len(in_cfg_raw)}), "
        f"verified {cfg_range_checked} range keys and {cfg_delay_checked} delay keys"
    )

    # 2. Verify all record-based .bin files
    for schema in BINARY_SCHEMAS:
        in_path = input_dir / schema.filename
        out_path = output_dir / schema.filename
        if not out_path.is_file():
            raise FileNotFoundError(f"Missing tuned file: {out_path}")

        in_raw = in_path.read_bytes()
        out_raw = out_path.read_bytes()
        if len(in_raw) != len(out_raw):
            raise AssertionError(
                f"{schema.filename}: byte length mismatch {len(in_raw)} -> {len(out_raw)}"
            )
        if (len(out_raw) - 4) % schema.record_stride != 0:
            raise AssertionError(f"{schema.filename}: alignment/stride check failed")

        in_tbl = BinaryTable.parse(in_raw, schema)
        out_tbl = BinaryTable.parse(out_raw, schema)
        if in_tbl.count != out_tbl.count:
            raise AssertionError(f"{schema.filename}: count mismatch {in_tbl.count} -> {out_tbl.count}")

        num_slots = (schema.record_stride - schema.str_bytes) // 4
        range_checked = 0
        delay_checked = 0
        artifacts_preserved = 0

        for idx, (orig_rec, tuned_rec) in enumerate(zip(in_tbl.records, out_tbl.records)):
            if orig_rec.raw_name_buf != tuned_rec.raw_name_buf:
                raise AssertionError(
                    f"{schema.filename}[{idx}] UTF-16LE name buffer altered"
                )
            for slot in range(num_slots):
                in_slot = orig_rec.get_raw_slot(slot)
                out_slot = tuned_rec.get_raw_slot(slot)
                if slot == schema.range_index:
                    if BinaryRecord.is_valid_positive_float(in_slot):
                        expected = float32_roundtrip(orig_rec.get_float(slot) * range_mult)
                        actual = tuned_rec.get_float(slot)
                        if not math.isclose(actual, expected, rel_tol=1e-6, abs_tol=1e-6):
                            raise AssertionError(
                                f"{schema.filename}[{idx}] range mismatch: {actual} != {expected}"
                            )
                        range_checked += 1
                    elif in_slot != out_slot:
                        raise AssertionError(
                            f"{schema.filename}[{idx}] zero/sentinel range slot changed"
                        )
                elif slot == schema.delay_index:
                    if BinaryRecord.is_valid_positive_float(in_slot):
                        expected = float32_roundtrip(orig_rec.get_float(slot) * delay_scale)
                        actual = tuned_rec.get_float(slot)
                        if not math.isclose(actual, expected, rel_tol=1e-6, abs_tol=1e-6):
                            raise AssertionError(
                                f"{schema.filename}[{idx}] delayMs mismatch: {actual} != {expected}"
                            )
                        delay_checked += 1
                    else:
                        if in_slot != out_slot:
                            raise AssertionError(
                                f"{schema.filename}[{idx}] zero/artifact delay slot altered"
                            )
                        if orig_rec.get_uint32(slot) != 0:
                            artifacts_preserved += 1
                else:
                    if in_slot != out_slot:
                        raise AssertionError(
                            f"{schema.filename}[{idx}] preserved slot {slot} modified"
                        )

        print(
            f"[PASS] tuned {schema.filename}: {len(out_raw)} bytes, records={out_tbl.count}, "
            f"range_scaled={range_checked}, delay_scaled={delay_checked}, "
            f"artifacts_preserved={artifacts_preserved}"
        )

    # 3. Verify Style.bin
    verify_style_preserved(input_dir, output_dir)


def verify_super_preset_outputs(input_dir: Path, output_dir: Path) -> None:
    in_cfg_path = input_dir / "config.cfg"
    out_cfg_path = output_dir / "config.cfg"
    if not out_cfg_path.is_file():
        raise FileNotFoundError(f"Missing tuned file: {out_cfg_path}")

    in_cfg_raw = in_cfg_path.read_bytes()
    out_cfg_raw = out_cfg_path.read_bytes()
    in_cfg = ConfigDocument.parse(in_cfg_raw)
    out_cfg = ConfigDocument.parse(out_cfg_raw)

    expected_cfg = ConfigDocument.parse(in_cfg_raw)
    expected_cfg.apply_super_preset()
    expected_cfg_raw = expected_cfg.serialize()
    if out_cfg_raw != expected_cfg_raw:
        raise AssertionError(
            f"config.cfg super-preset mismatch: {len(out_cfg_raw)} bytes != expected {len(expected_cfg_raw)} bytes"
        )
    if len(in_cfg.entries) != len(out_cfg.entries):
        raise AssertionError(
            f"config.cfg line count changed: {len(in_cfg.entries)} -> {len(out_cfg.entries)}"
        )

    delays_checked = 0
    angles_checked = 0
    probs_checked = 0
    ranges_checked = 0
    for idx, (orig, tuned) in enumerate(zip(in_cfg.entries, out_cfg.entries), 1):
        if orig.section != tuned.section or orig.key != tuned.key:
            raise AssertionError(f"config.cfg line {idx} key/section mismatch")
        if orig.key is None:
            if orig.raw_line != tuned.raw_line:
                raise AssertionError(f"config.cfg line {idx} header mismatch")
            continue
        assert orig.value is not None and tuned.value is not None
        if ConfigDocument.is_delay_key(orig.section, orig.key):
            if tuned.value != "0.000000":
                raise AssertionError(
                    f"config.cfg [{orig.section}] {orig.key}: got {tuned.value}, expected 0.000000"
                )
            delays_checked += 1
        elif ConfigDocument.is_parry_angle_key(orig.section, orig.key):
            if tuned.value != "360.000000":
                raise AssertionError(
                    f"config.cfg [{orig.section}] {orig.key}: got {tuned.value}, expected 360.000000"
                )
            angles_checked += 1
        elif ConfigDocument.is_probability_key(orig.key):
            if tuned.value != "1.000000":
                raise AssertionError(
                    f"config.cfg [{orig.section}] {orig.key}: got {tuned.value}, expected 1.000000"
                )
            probs_checked += 1
        elif ConfigDocument.is_range_key(orig.section, orig.key):
            expected = f"{float(orig.value) * SUPER_RANGE_MULT:.6f}"
            if tuned.value != expected:
                raise AssertionError(
                    f"config.cfg [{orig.section}] {orig.key}: got {tuned.value}, expected {expected}"
                )
            ranges_checked += 1
        elif orig.value != tuned.value:
            raise AssertionError(
                f"config.cfg unexpected change at [{orig.section}] {orig.key}: "
                f"{orig.value} -> {tuned.value}"
            )

    print(
        f"[PASS] super-preset config.cfg: {len(out_cfg_raw)} bytes (delta={len(out_cfg_raw) - len(in_cfg_raw)}), "
        f"delays={delays_checked}, parry_angles={angles_checked}, probs={probs_checked}, ranges={ranges_checked}"
    )

    for schema in BINARY_SCHEMAS:
        in_path = input_dir / schema.filename
        out_path = output_dir / schema.filename
        if not out_path.is_file():
            raise FileNotFoundError(f"Missing tuned file: {out_path}")

        in_raw = in_path.read_bytes()
        out_raw = out_path.read_bytes()
        if len(in_raw) != len(out_raw):
            raise AssertionError(
                f"{schema.filename}: byte length mismatch {len(in_raw)} -> {len(out_raw)}"
            )
        if (len(out_raw) - 4) % schema.record_stride != 0:
            raise AssertionError(f"{schema.filename}: alignment/stride check failed")

        in_tbl = BinaryTable.parse(in_raw, schema)
        out_tbl = BinaryTable.parse(out_raw, schema)
        if in_tbl.count != out_tbl.count:
            raise AssertionError(f"{schema.filename}: count mismatch {in_tbl.count} -> {out_tbl.count}")

        num_slots = (schema.record_stride - schema.str_bytes) // 4
        range_checked = 0
        angle_checked = 0
        delay_checked = 0
        windows_checked = 0
        artifacts_preserved = 0

        for idx, (orig_rec, tuned_rec) in enumerate(zip(in_tbl.records, out_tbl.records)):
            if orig_rec.raw_name_buf != tuned_rec.raw_name_buf:
                raise AssertionError(
                    f"{schema.filename}[{idx}] UTF-16LE name buffer altered"
                )
            for slot in range(num_slots):
                in_slot = orig_rec.get_raw_slot(slot)
                out_slot = tuned_rec.get_raw_slot(slot)
                if slot == schema.range_index:
                    if BinaryRecord.is_valid_positive_float(in_slot):
                        expected = float32_roundtrip(orig_rec.get_float(slot) * SUPER_RANGE_MULT)
                        actual = tuned_rec.get_float(slot)
                        if not math.isclose(actual, expected, rel_tol=1e-6, abs_tol=1e-6):
                            raise AssertionError(
                                f"{schema.filename}[{idx}] range mismatch: {actual} != {expected}"
                            )
                        range_checked += 1
                    elif in_slot != out_slot:
                        raise AssertionError(
                            f"{schema.filename}[{idx}] zero/sentinel range slot changed"
                        )
                elif slot == schema.angle_index:
                    actual = tuned_rec.get_float(slot)
                    if actual != SUPER_ANGLE_DEG:
                        raise AssertionError(
                            f"{schema.filename}[{idx}] angle mismatch: {actual} != {SUPER_ANGLE_DEG}"
                        )
                    angle_checked += 1
                elif slot == schema.delay_index:
                    if BinaryRecord.is_valid_positive_float(in_slot):
                        actual = tuned_rec.get_float(slot)
                        if actual != 0.0:
                            raise AssertionError(
                                f"{schema.filename}[{idx}] delayMs not zeroed: {actual}"
                            )
                        delay_checked += 1
                    else:
                        if in_slot != out_slot:
                            raise AssertionError(
                                f"{schema.filename}[{idx}] zero/artifact delay slot altered"
                            )
                        if orig_rec.get_uint32(slot) != 0:
                            artifacts_preserved += 1
                elif slot == schema.window_start_index:
                    orig_ws = orig_rec.get_float(slot)
                    expected_ws = (
                        float32_roundtrip(
                            max(SUPER_WINDOW_START_MIN, orig_ws - SUPER_WINDOW_START_DELTA)
                        )
                        if orig_ws > SUPER_WINDOW_START_THRESHOLD
                        else orig_ws
                    )
                    actual_ws = tuned_rec.get_float(slot)
                    if not math.isclose(actual_ws, expected_ws, rel_tol=1e-6, abs_tol=1e-6):
                        raise AssertionError(
                            f"{schema.filename}[{idx}] windowStart mismatch: {actual_ws} != {expected_ws}"
                        )
                    windows_checked += 1
                elif slot == schema.window_end_index:
                    orig_we = orig_rec.get_float(slot)
                    expected_we = float32_roundtrip(orig_we + SUPER_WINDOW_END_DELTA)
                    actual_we = tuned_rec.get_float(slot)
                    if not math.isclose(actual_we, expected_we, rel_tol=1e-6, abs_tol=1e-6):
                        raise AssertionError(
                            f"{schema.filename}[{idx}] windowEnd mismatch: {actual_we} != {expected_we}"
                        )
                else:
                    if in_slot != out_slot:
                        raise AssertionError(
                            f"{schema.filename}[{idx}] preserved slot {slot} modified"
                        )

        print(
            f"[PASS] super-preset {schema.filename}: {len(out_raw)} bytes, records={out_tbl.count}, "
            f"ranges={range_checked}, angles={angle_checked}, delays_zeroed={delay_checked}, "
            f"windows={windows_checked}, artifacts_preserved={artifacts_preserved}"
        )

    verify_style_preserved(input_dir, output_dir)


def generate_tuned_output(
    input_dir: Path,
    output_dir: Path,
    delay_scale: float,
    range_mult: float,
) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)

    cfg_raw = (input_dir / "config.cfg").read_bytes()
    cfg_doc = ConfigDocument.parse(cfg_raw)
    cfg_ranges, cfg_delays = cfg_doc.tune(delay_scale=delay_scale, range_mult=range_mult)
    cfg_out = cfg_doc.serialize()
    (output_dir / "config.cfg").write_bytes(cfg_out)
    print(
        f"[WRITE] {output_dir / 'config.cfg'}: {len(cfg_out)} bytes "
        f"(ranges_updated={cfg_ranges}, delays_updated={cfg_delays})"
    )

    for schema in BINARY_SCHEMAS:
        raw = (input_dir / schema.filename).read_bytes()
        table = BinaryTable.parse(raw, schema)
        r_cnt, d_cnt = table.tune(delay_scale=delay_scale, range_mult=range_mult)
        out_bytes = table.serialize()
        (output_dir / schema.filename).write_bytes(out_bytes)
        print(
            f"[WRITE] {output_dir / schema.filename}: {len(out_bytes)} bytes "
            f"(records={table.count}, ranges_updated={r_cnt}, delays_updated={d_cnt})"
        )

    style_raw = (input_dir / "Style.bin").read_bytes()
    style_tbl = StyleTable.parse(style_raw)
    style_out = style_tbl.serialize()
    (output_dir / "Style.bin").write_bytes(style_out)
    print(
        f"[WRITE] {output_dir / 'Style.bin'}: {len(style_out)} bytes "
        f"(rgba_vectors={len(style_tbl.colors)}, preserved=True)"
    )


def generate_super_preset_output(input_dir: Path, output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)

    cfg_raw = (input_dir / "config.cfg").read_bytes()
    cfg_doc = ConfigDocument.parse(cfg_raw)
    d_cnt, a_cnt, p_cnt, r_cnt = cfg_doc.apply_super_preset()
    cfg_out = cfg_doc.serialize()
    (output_dir / "config.cfg").write_bytes(cfg_out)
    print(
        f"[WRITE] {output_dir / 'config.cfg'} (super-preset): {len(cfg_out)} bytes "
        f"(delays_zeroed={d_cnt}, angles={a_cnt}, probs={p_cnt}, ranges={r_cnt})"
    )

    for schema in BINARY_SCHEMAS:
        raw = (input_dir / schema.filename).read_bytes()
        table = BinaryTable.parse(raw, schema)
        br_cnt, ba_cnt, bd_cnt, bw_cnt = table.apply_super_preset()
        out_bytes = table.serialize()
        (output_dir / schema.filename).write_bytes(out_bytes)
        print(
            f"[WRITE] {output_dir / schema.filename} (super-preset): {len(out_bytes)} bytes "
            f"(records={table.count}, ranges={br_cnt}, angles={ba_cnt}, "
            f"delays_zeroed={bd_cnt}, windows={bw_cnt})"
        )

    style_raw = (input_dir / "Style.bin").read_bytes()
    style_tbl = StyleTable.parse(style_raw)
    style_out = style_tbl.serialize()
    (output_dir / "Style.bin").write_bytes(style_out)
    print(
        f"[WRITE] {output_dir / 'Style.bin'} (super-preset): {len(style_out)} bytes "
        f"(rgba_vectors={len(style_tbl.colors)}, preserved=True)"
    )


def detect_super_preset(input_dir: Path, output_dir: Path) -> bool:
    in_cfg_path = input_dir / "config.cfg"
    out_cfg_path = output_dir / "config.cfg"
    if not in_cfg_path.is_file() or not out_cfg_path.is_file():
        return False
    expected_super = ConfigDocument.parse(in_cfg_path.read_bytes())
    expected_super.apply_super_preset()
    return out_cfg_path.read_bytes() == expected_super.serialize()


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Parse, tune, and verify config.cfg, SkillInfos.bin, ComboInfos.bin, "
            "learned.bin, and Style.bin."
        )
    )
    parser.add_argument(
        "--input-dir",
        type=Path,
        default=Path("."),
        help="Directory containing source config.cfg and .bin files (default: .)",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("tuned_output"),
        help="Directory to write/verify tuned preset files (default: tuned_output)",
    )
    parser.add_argument(
        "--delay-scale",
        type=float,
        default=None,
        help="Multiplier for trigger delay thresholds (default: 0.25)",
    )
    parser.add_argument(
        "--range-mult",
        type=float,
        default=None,
        help="Multiplier for detection radii/ranges (default: 1.25)",
    )
    parser.add_argument(
        "--super-preset",
        action="store_true",
        help=(
            "Apply aggressive preset: zero timing offsets/delays, 360.0 degree bounds, "
            "1.0 probabilities, 1.40x ranges, and widened learned.bin timing windows"
        ),
    )
    parser.add_argument(
        "--verify",
        action="store_true",
        help="Verify lossless round-trip serialization and validate tuned_output/ structural integrity",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv)

    explicit_scales = args.delay_scale is not None or args.range_mult is not None
    if args.super_preset and explicit_scales:
        parser.error("--super-preset cannot be combined with --delay-scale or --range-mult")

    delay_scale = 0.25 if args.delay_scale is None else args.delay_scale
    range_mult = 1.25 if args.range_mult is None else args.range_mult

    if delay_scale <= 0 or not math.isfinite(delay_scale):
        parser.error("--delay-scale must be a positive finite float")
    if range_mult <= 0 or not math.isfinite(range_mult):
        parser.error("--range-mult must be a positive finite float")

    if args.verify:
        verify_roundtrip(args.input_dir)
        use_super = args.super_preset or (
            not explicit_scales and detect_super_preset(args.input_dir, args.output_dir)
        )
        if use_super:
            verify_super_preset_outputs(input_dir=args.input_dir, output_dir=args.output_dir)
        else:
            verify_tuned_outputs(
                input_dir=args.input_dir,
                output_dir=args.output_dir,
                delay_scale=delay_scale,
                range_mult=range_mult,
            )
        print("[OK] All schema integrity checks passed.")
        return 0

    if args.super_preset:
        generate_super_preset_output(input_dir=args.input_dir, output_dir=args.output_dir)
        return 0

    generate_tuned_output(
        input_dir=args.input_dir,
        output_dir=args.output_dir,
        delay_scale=delay_scale,
        range_mult=range_mult,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
