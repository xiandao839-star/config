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

BEAST_MIN_CHASE_RANGE_LO = 10.0
BEAST_MIN_CHASE_RANGE_HI = 15.0
BEAST_MIN_CHARGE_SEC = "0.550000"
BEAST_MAX_CHARGE_SEC = "1.550000"
BEAST_RESERVE_STAMINA = "0.280000"
BEAST_HEAD_POS = "1"
BEAST_SMOOTH_VALUE = "3.500000"
BEAST_SPEED_VALUE = "25.000000"

BALANCED_TIMING_KEYS: frozenset[str] = frozenset(
    {
        "蓝顶时机修正",
        "嫖刀时机修正",
        "敌人延迟",
        "额外时间",
        "额外时间_闪避",
    }
)
BALANCED_MELEE_RANGE_KEYS: frozenset[tuple[str, str]] = frozenset(
    {
        ("多人模式", "检测范围"),
        ("盲区指针", "检测距离"),
        ("预警提示", "警告距离"),
        ("追击", "最大追击距离"),
    }
)
BALANCED_PRESERVED_SECTIONS: frozenset[str] = frozenset({"自瞄", "Activator"})
BALANCED_MIN_CHARGE_SEC = "0.720000"
BALANCED_MAX_CHARGE_SEC = "1.320000"
BALANCED_CCA_DELAY_SEC = "0.020000"
BALANCED_DELAY_SCALE = 0.65
BALANCED_PARRY_ANGLE = "165.000000"
BALANCED_ANGLE_MIN = 165.0
BALANCED_ANGLE_CAP = 180.0
BALANCED_RESERVE_STAMINA = "0.250000"
BALANCED_RANGE_MULT = 1.10

CLUTCH_ENABLE_BOOL_KEYWORDS: tuple[str, ...] = (
    "跳振",
    "空振",
    "闪振",
    "闪避振",
    "多人",
    "群振",
    "多目标",
    "处决",
    "追击",
    "反振",
    "蓝顶",
    "自动振刀",
)
CLUTCH_TIMING_KEYS: frozenset[str] = frozenset(
    {
        "蓝顶时机修正",
        "嫖刀时机修正",
        "敌人延迟",
        "额外时间",
    }
)
CLUTCH_RANGE_KEYS: frozenset[str] = frozenset(
    {
        "检测范围",
        "检测距离",
        "警告距离",
        "最大追击距离",
    }
)
CLUTCH_PRESERVED_SECTIONS: frozenset[str] = frozenset({"自瞄", "Activator"})
CLUTCH_MIN_CHARGE_SEC = "0.700000"
CLUTCH_MAX_CHARGE_SEC = "1.320000"
CLUTCH_ZERO_SEC = "0.000000"
CLUTCH_RESERVE_STAMINA = "0.150000"
CLUTCH_PARRY_ANGLE = "180.000000"
CLUTCH_MULTI_RANGE = "15.000000"
CLUTCH_DELAY_SCALE = 0.60
CLUTCH_RANGE_MULT = 1.15
CLUTCH_ANGLE_TARGET = 180.0

MASTER_ENABLE_SECTIONS: frozenset[str] = frozenset(
    {
        "反振",
        "多人模式",
        "护甲",
        "技能振刀",
        "盲区指针",
        "预警提示",
        "Activator",
    }
)
MASTER_ENABLE_SECTION_KEYS: frozenset[tuple[str, str]] = frozenset(
    {
        ("基础绘制", "盲区预警"),
        ("基础绘制", "盲区指针"),
        ("振刀", "开关"),
        ("振刀", "极限距离闪振"),
        ("振刀", "自动视角"),
        ("追击", "开关"),
        ("追击", "追击攻击"),
        ("追击状态", "开关"),
        ("追击状态", "近距离跟闪"),
    }
)
MASTER_PRESERVED_UTILITY_SECTIONS: frozenset[str] = frozenset(
    {"装备", "道具", "自动技能"}
)
MASTER_MIN_CHARGE_SEC = "0.700000"
MASTER_MAX_CHARGE_SEC = "1.320000"
MASTER_ZERO_SEC = "0.000000"
MASTER_RESERVE_STAMINA = "0.100000"
MASTER_PARRY_ANGLE = "180.000000"
MASTER_MULTI_RANGE = "15.000000"
MASTER_BLIND_DISTANCE = "115.000000"
MASTER_BLIND_DRAW_RANGE = "550.000000"
MASTER_DELAY_SCALE = 0.60
MASTER_RANGE_MULT = 1.15
MASTER_ANGLE_TARGET = 180.0
MASTER_SKILL_ZERO_RANGE_DEFAULT = 10.0
MASTER_AIM_HEAD_POS = "1"
MASTER_AIM_SMOOTH_VALUE = "3.500000"
MASTER_AIM_SPEED_VALUE = "25.000000"
MASTER_AIM_MAX_DISTANCE = 35.0

CLEAN_PARRY_V2_TIMING_KEYS: frozenset[str] = frozenset(
    {
        "蓝顶时机修正",
        "嫖刀时机修正",
        "敌人延迟",
        "额外时间",
        "额外时间_闪避",
    }
)
CLEAN_PARRY_V2_MELEE_RANGE_KEYS: frozenset[tuple[str, str]] = frozenset(
    {
        ("盲区指针", "检测距离"),
        ("预警提示", "警告距离"),
        ("追击", "最大追击距离"),
    }
)
CLEAN_PARRY_V2_PRESERVED_SECTIONS: frozenset[str] = frozenset({"自瞄", "Activator"})
CLEAN_PARRY_V2_MIN_CHARGE_SEC = "0.720000"
CLEAN_PARRY_V2_MAX_CHARGE_SEC = "1.320000"
CLEAN_PARRY_V2_CCA_DELAY_SEC = "0.015000"
CLEAN_PARRY_V2_DELAY_SCALE = 0.65
CLEAN_PARRY_V2_PARRY_ANGLE = "180.000000"
CLEAN_PARRY_V2_ANGLE_TARGET = 180.0
CLEAN_PARRY_V2_RESERVE_STAMINA = "0.250000"
CLEAN_PARRY_V2_MULTI_RANGE = "6.500000"
CLEAN_PARRY_V2_RANGE_MULT = 1.08

PROMAX_VIP_TIMING_KEYS: frozenset[str] = frozenset(
    {
        "蓝顶时机修正",
        "嫖刀时机修正",
        "敌人延迟",
        "额外时间",
    }
)
PROMAX_VIP_MELEE_RANGE_KEYS: frozenset[tuple[str, str]] = frozenset(
    {
        ("盲区指针", "检测距离"),
        ("预警提示", "警告距离"),
        ("追击", "最大追击距离"),
    }
)
PROMAX_VIP_PRESERVED_SECTIONS: frozenset[str] = frozenset({"自瞄", "Activator"})
PROMAX_VIP_MIN_CHARGE_SEC = "0.680000"
PROMAX_VIP_MAX_CHARGE_SEC = "1.320000"
PROMAX_VIP_CCA_DELAY_SEC = "0.010000"
PROMAX_VIP_DODGE_EXTRA_SEC = "0.005000"
PROMAX_VIP_TIMING_SCALE = 0.50
PROMAX_VIP_TIMING_FLOOR_SEC = 0.012
PROMAX_VIP_PARRY_ANGLE = "180.000000"
PROMAX_VIP_ANGLE_TARGET = 180.0
PROMAX_VIP_RESERVE_STAMINA = "0.220000"
PROMAX_VIP_MULTI_RANGE = "6.500000"
PROMAX_VIP_RANGE_MULT = 1.12
PROMAX_VIP_DELAY_SCALE = 0.50
PROMAX_VIP_DELAY_FLOOR_MS = 12.0
PROMAX_VIP_WS_THRESHOLD = 0.15
PROMAX_VIP_WS_DELTA = 0.025
PROMAX_VIP_WS_MIN = 0.05
PROMAX_VIP_WE_DELTA = 0.045

SAFE_PROMAX_TIMING_KEYS: frozenset[str] = frozenset(
    {
        "蓝顶时机修正",
        "嫖刀时机修正",
        "敌人延迟",
        "额外时间",
        "额外时间_闪避",
    }
)
SAFE_PROMAX_MELEE_RANGE_KEYS: frozenset[tuple[str, str]] = frozenset(
    {
        ("盲区指针", "检测距离"),
        ("预警提示", "警告距离"),
        ("追击", "最大追击距离"),
    }
)
SAFE_PROMAX_PRESERVED_SECTIONS: frozenset[str] = frozenset({"自瞄", "Activator"})
SAFE_PROMAX_MIN_CHARGE_SEC = "0.700000"
SAFE_PROMAX_MAX_CHARGE_SEC = "1.320000"
SAFE_PROMAX_CCA_DELAY_SEC = "0.015000"
SAFE_PROMAX_TIMING_SCALE = 0.55
SAFE_PROMAX_TIMING_FLOOR_SEC = 0.020
SAFE_PROMAX_PARRY_ANGLE = "180.000000"
SAFE_PROMAX_ANGLE_TARGET = 180.0
SAFE_PROMAX_RESERVE_STAMINA = "0.240000"
SAFE_PROMAX_MULTI_RANGE = "6.500000"
SAFE_PROMAX_RANGE_MULT = 1.10
SAFE_PROMAX_DELAY_SCALE = 0.55
SAFE_PROMAX_DELAY_FLOOR_MS = 20.0

ULTRA_STABLE_TIMING_KEYS = frozenset(
    {"蓝顶时机修正", "嫖刀时机修正", "敌人延迟", "额外时间", "额外时间_闪避"}
)
ULTRA_STABLE_MELEE_RANGE_KEYS = frozenset(
    {("盲区指针", "检测距离"), ("预警提示", "警告距离"), ("追击", "最大追击距离")}
)
ULTRA_STABLE_PRESERVED_SECTIONS = frozenset({"自瞄", "Activator"})
ULTRA_STABLE_MIN_CHARGE_SEC = "0.720000"
ULTRA_STABLE_MAX_CHARGE_SEC = "1.320000"
ULTRA_STABLE_CCA_DELAY_SEC = "0.025000"
ULTRA_STABLE_TIMING_SCALE = 0.65
ULTRA_STABLE_TIMING_FLOOR_SEC = 0.032
ULTRA_STABLE_PARRY_ANGLE = "135.000000"
ULTRA_STABLE_ANGLE_MIN = 135.0
ULTRA_STABLE_ANGLE_CAP = 180.0
ULTRA_STABLE_RESERVE_STAMINA = "0.250000"
ULTRA_STABLE_PROB_VALUE = "0.950000"
ULTRA_STABLE_MULTI_RANGE = "6.200000"
ULTRA_STABLE_RANGE_MULT = 1.06
ULTRA_STABLE_DELAY_SCALE = 0.65
ULTRA_STABLE_DELAY_FLOOR_MS = 32.0

IRON_PARRY_1V3_TIMING_KEYS = frozenset(
    {"蓝顶时机修正", "嫖刀时机修正", "敌人延迟", "额外时间", "额外时间_闪避"}
)
IRON_PARRY_1V3_MELEE_RANGE_KEYS = frozenset(
    {("盲区指针", "检测距离"), ("预警提示", "警告距离"), ("追击", "最大追击距离")}
)
IRON_PARRY_1V3_PRESERVED_SECTIONS = frozenset({"自瞄", "Activator"})
IRON_PARRY_1V3_DODGE_PARRY_SECTIONS = frozenset({"振刀", "多人模式"})
IRON_PARRY_1V3_DODGE_PARRY_PATTERNS = ("先闪", "闪振")
IRON_PARRY_1V3_MIN_CHARGE_SEC = "0.680000"
IRON_PARRY_1V3_MAX_CHARGE_SEC = "1.320000"
IRON_PARRY_1V3_CCA_DELAY_SEC = "0.015000"
IRON_PARRY_1V3_TIMING_SCALE = 0.58
IRON_PARRY_1V3_TIMING_FLOOR_SEC = 0.024
IRON_PARRY_1V3_PARRY_ANGLE = "180.000000"
IRON_PARRY_1V3_ANGLE_TARGET = 180.0
IRON_PARRY_1V3_RESERVE_STAMINA = "0.350000"
IRON_PARRY_1V3_PROB_VALUE = "0.980000"
IRON_PARRY_1V3_MULTI_RANGE = "7.200000"
IRON_PARRY_1V3_RANGE_MULT = 1.10
IRON_PARRY_1V3_DELAY_SCALE = 0.58
IRON_PARRY_1V3_DELAY_FLOOR_MS = 24.0

IDRIS_V4_RANGED_SECTIONS = frozenset(
    {"0", "104", "108", "109", "110", "111", "112", "113", "自瞄"}
)
IDRIS_V4_WEAPON_HIGH = frozenset({"106", "116", "121"})
IDRIS_V4_WEAPON_LOW = frozenset({"103", "105", "122"})
IDRIS_V4_WEAPON_MID = frozenset({"101", "102", "107", "118", "119", "120"})
IDRIS_V4_GRAPPLE_ENABLE_PATTERNS = (
    "钩锁自瞄",
    "钩锁锁定",
    "自动钩锁",
    "钩锁预测",
    "钩锁追击",
)
IDRIS_V4_SWAP_ENABLE_PATTERNS = ("切枪", "换枪", "钩锁切枪", "远程连招", "爆头追击")
IDRIS_V4_SWAP_DELAY_KEYS = frozenset({"切枪延迟", "换枪延迟", "射击延迟"})
IDRIS_V4_PARRY_ENABLE_PATTERNS = (
    "二段跳",
    "空振",
    "跳振",
    "侧闪",
    "左右闪",
    "短闪",
    "短避",
    "闪转振",
    "闪后振",
    "蓝顶",
    "嫖刀",
    "金霸体",
    "避金",
    "躲金",
    "防金",
    "紫霸体",
    "避紫",
    "躲紫",
    "防紫",
    "连闪",
    "二段闪",
    "无需按住",
    "自动博弈",
    "自动触发",
)
IDRIS_V4_DISABLE_PATTERNS = (
    "后闪",
    "长闪",
    "蓄力出白",
    "顶蓝白刀",
    "强行白刀",
    "振金",
    "硬抗金",
    "追紫",
    "打紫",
    "白打紫",
    "顶紫",
)
IDRIS_V4_ANTI_BAIT_TRIGGERS = ("防骗", "骗振", "假振")
IDRIS_V4_ANTI_BAIT_SUFFIXES = ("概率", "比例", "几率")
IDRIS_V4_SOULJADE_PATTERNS = ("魂玉", "jade", "wave", "swordqi", "jianqi")
IDRIS_V4_SKILL_COMBO_SOULJADE_MULT = 1.22
IDRIS_V4_SKILL_COMBO_SOULJADE_CAP = 14.5
IDRIS_V4_SKILL_COMBO_BASE_MULT = 1.12
IDRIS_V4_LEARNED_RANGE_MULT = 1.15
IDRIS_V4_ANGLE_TARGET = 180.0
IDRIS_V4_DELAY_SCALE = 0.58
IDRIS_V4_DELAY_FLOOR_MS = 20.0


@dataclass(frozen=True)
class BinaryPresetParams:
    label: str
    range_mult: float
    angle_deg: float
    ws_threshold: float
    ws_delta: float
    ws_min: float
    we_delta: float


SUPER_BINARY_PRESET = BinaryPresetParams(
    label="super-preset",
    range_mult=1.40,
    angle_deg=360.0,
    ws_threshold=0.12,
    ws_delta=0.05,
    ws_min=0.05,
    we_delta=0.08,
)

BEAST_RANGED_BINARY_PRESET = BinaryPresetParams(
    label="beast-ranged",
    range_mult=1.35,
    angle_deg=360.0,
    ws_threshold=0.12,
    ws_delta=0.04,
    ws_min=0.05,
    we_delta=0.07,
)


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

    def apply_preset(self, params: BinaryPresetParams) -> tuple[int, int, int, int]:
        ranges_updated = 0
        angles_updated = 0
        delays_zeroed = 0
        windows_adjusted = 0
        for rec in self.records:
            r_slot = rec.get_raw_slot(self.schema.range_index)
            if rec.is_valid_positive_float(r_slot):
                orig_r = rec.get_float(self.schema.range_index)
                rec.set_float(self.schema.range_index, orig_r * params.range_mult)
                ranges_updated += 1

            orig_ang = rec.get_float(self.schema.angle_index)
            rec.set_float(self.schema.angle_index, params.angle_deg)
            if orig_ang != params.angle_deg:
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
                if ws > params.ws_threshold:
                    rec.set_float(
                        self.schema.window_start_index,
                        max(params.ws_min, ws - params.ws_delta),
                    )
                we = rec.get_float(self.schema.window_end_index)
                rec.set_float(self.schema.window_end_index, we + params.we_delta)
                windows_adjusted += 1

        return ranges_updated, angles_updated, delays_zeroed, windows_adjusted

    def apply_balanced_combat(self) -> tuple[int, int, int]:
        ranges_updated = 0
        angles_clamped = 0
        delays_scaled = 0
        for rec in self.records:
            r_slot = rec.get_raw_slot(self.schema.range_index)
            if rec.is_valid_positive_float(r_slot):
                orig_r = rec.get_float(self.schema.range_index)
                rec.set_float(self.schema.range_index, orig_r * BALANCED_RANGE_MULT)
                ranges_updated += 1

            orig_ang = rec.get_float(self.schema.angle_index)
            if orig_ang <= BALANCED_ANGLE_CAP:
                clamped_ang = max(orig_ang, BALANCED_ANGLE_MIN)
                rec.set_float(self.schema.angle_index, clamped_ang)
                if clamped_ang != orig_ang:
                    angles_clamped += 1

            d_slot = rec.get_raw_slot(self.schema.delay_index)
            if rec.is_valid_positive_float(d_slot):
                orig_d = rec.get_float(self.schema.delay_index)
                rec.set_float(self.schema.delay_index, orig_d * BALANCED_DELAY_SCALE)
                delays_scaled += 1

        return ranges_updated, angles_clamped, delays_scaled

    def apply_clutch_1v3(self) -> tuple[int, int, int]:
        ranges_updated = 0
        angles_updated = 0
        delays_scaled = 0
        for rec in self.records:
            r_slot = rec.get_raw_slot(self.schema.range_index)
            if rec.is_valid_positive_float(r_slot):
                orig_r = rec.get_float(self.schema.range_index)
                rec.set_float(self.schema.range_index, orig_r * CLUTCH_RANGE_MULT)
                ranges_updated += 1

            orig_ang = rec.get_float(self.schema.angle_index)
            if orig_ang <= CLUTCH_ANGLE_TARGET:
                rec.set_float(self.schema.angle_index, CLUTCH_ANGLE_TARGET)
                if orig_ang != CLUTCH_ANGLE_TARGET:
                    angles_updated += 1

            d_slot = rec.get_raw_slot(self.schema.delay_index)
            if rec.is_valid_positive_float(d_slot):
                orig_d = rec.get_float(self.schema.delay_index)
                rec.set_float(self.schema.delay_index, orig_d * CLUTCH_DELAY_SCALE)
                delays_scaled += 1

        return ranges_updated, angles_updated, delays_scaled

    def apply_full_1v3_master(self) -> tuple[int, int, int, int]:
        zero_activated = 0
        ranges_scaled = 0
        angles_updated = 0
        delays_scaled = 0
        for rec in self.records:
            d_slot = rec.get_raw_slot(self.schema.delay_index)
            orig_d_valid = rec.is_valid_positive_float(d_slot)
            orig_d = rec.get_float(self.schema.delay_index) if orig_d_valid else 0.0

            r_slot = rec.get_raw_slot(self.schema.range_index)
            if rec.is_valid_positive_float(r_slot):
                orig_r = rec.get_float(self.schema.range_index)
                rec.set_float(self.schema.range_index, orig_r * MASTER_RANGE_MULT)
                ranges_scaled += 1
            elif (
                self.schema.filename == "SkillInfos.bin"
                and rec.get_uint32(self.schema.range_index) == 0
            ):
                name_lower = rec.name.lower()
                if (
                    orig_d > 0.0
                    or "uniqueskill" in name_lower
                    or "skill" in name_lower
                ):
                    rec.set_float(
                        self.schema.range_index, MASTER_SKILL_ZERO_RANGE_DEFAULT
                    )
                    zero_activated += 1

            orig_ang = rec.get_float(self.schema.angle_index)
            if orig_ang <= MASTER_ANGLE_TARGET:
                rec.set_float(self.schema.angle_index, MASTER_ANGLE_TARGET)
                if orig_ang != MASTER_ANGLE_TARGET:
                    angles_updated += 1

            if orig_d_valid:
                rec.set_float(self.schema.delay_index, orig_d * MASTER_DELAY_SCALE)
                delays_scaled += 1

        return zero_activated, ranges_scaled, angles_updated, delays_scaled

    def apply_clean_parry_v2(self) -> tuple[int, int, int]:
        ranges_updated = 0
        angles_updated = 0
        delays_scaled = 0
        for rec in self.records:
            r_slot = rec.get_raw_slot(self.schema.range_index)
            if rec.is_valid_positive_float(r_slot):
                orig_r = rec.get_float(self.schema.range_index)
                rec.set_float(
                    self.schema.range_index, orig_r * CLEAN_PARRY_V2_RANGE_MULT
                )
                ranges_updated += 1

            orig_ang = rec.get_float(self.schema.angle_index)
            if orig_ang <= CLEAN_PARRY_V2_ANGLE_TARGET:
                rec.set_float(self.schema.angle_index, CLEAN_PARRY_V2_ANGLE_TARGET)
                if orig_ang != CLEAN_PARRY_V2_ANGLE_TARGET:
                    angles_updated += 1

            d_slot = rec.get_raw_slot(self.schema.delay_index)
            if rec.is_valid_positive_float(d_slot):
                orig_d = rec.get_float(self.schema.delay_index)
                rec.set_float(
                    self.schema.delay_index, orig_d * CLEAN_PARRY_V2_DELAY_SCALE
                )
                delays_scaled += 1

        return ranges_updated, angles_updated, delays_scaled

    def apply_parry_promax_vip(self) -> tuple[int, int, int, int]:
        ranges_updated = 0
        angles_updated = 0
        delays_scaled = 0
        windows_adjusted = 0
        for rec in self.records:
            r_slot = rec.get_raw_slot(self.schema.range_index)
            if rec.is_valid_positive_float(r_slot):
                orig_r = rec.get_float(self.schema.range_index)
                rec.set_float(
                    self.schema.range_index, orig_r * PROMAX_VIP_RANGE_MULT
                )
                ranges_updated += 1

            orig_ang = rec.get_float(self.schema.angle_index)
            if orig_ang <= PROMAX_VIP_ANGLE_TARGET:
                rec.set_float(self.schema.angle_index, PROMAX_VIP_ANGLE_TARGET)
                if orig_ang != PROMAX_VIP_ANGLE_TARGET:
                    angles_updated += 1

            d_slot = rec.get_raw_slot(self.schema.delay_index)
            if rec.is_valid_positive_float(d_slot):
                orig_d = rec.get_float(self.schema.delay_index)
                new_d = max(PROMAX_VIP_DELAY_FLOOR_MS, orig_d * PROMAX_VIP_DELAY_SCALE)
                rec.set_float(self.schema.delay_index, new_d)
                delays_scaled += 1

            if (
                self.schema.window_start_index is not None
                and self.schema.window_end_index is not None
            ):
                ws = rec.get_float(self.schema.window_start_index)
                if ws > PROMAX_VIP_WS_THRESHOLD:
                    rec.set_float(
                        self.schema.window_start_index,
                        max(PROMAX_VIP_WS_MIN, ws - PROMAX_VIP_WS_DELTA),
                    )
                we = rec.get_float(self.schema.window_end_index)
                rec.set_float(self.schema.window_end_index, we + PROMAX_VIP_WE_DELTA)
                windows_adjusted += 1

        return ranges_updated, angles_updated, delays_scaled, windows_adjusted

    def apply_safe_promax(self) -> tuple[int, int, int]:
        ranges_updated = 0
        angles_updated = 0
        delays_scaled = 0
        for rec in self.records:
            r_slot = rec.get_raw_slot(self.schema.range_index)
            if rec.is_valid_positive_float(r_slot):
                orig_r = rec.get_float(self.schema.range_index)
                rec.set_float(self.schema.range_index, orig_r * SAFE_PROMAX_RANGE_MULT)
                ranges_updated += 1

            orig_ang = rec.get_float(self.schema.angle_index)
            if orig_ang <= SAFE_PROMAX_ANGLE_TARGET:
                rec.set_float(self.schema.angle_index, SAFE_PROMAX_ANGLE_TARGET)
                if orig_ang != SAFE_PROMAX_ANGLE_TARGET:
                    angles_updated += 1

            d_slot = rec.get_raw_slot(self.schema.delay_index)
            if rec.is_valid_positive_float(d_slot):
                orig_d = rec.get_float(self.schema.delay_index)
                new_d = max(SAFE_PROMAX_DELAY_FLOOR_MS, orig_d * SAFE_PROMAX_DELAY_SCALE)
                rec.set_float(self.schema.delay_index, new_d)
                delays_scaled += 1

        return ranges_updated, angles_updated, delays_scaled

    def apply_ultra_stable(self) -> tuple[int, int, int]:
        ranges_updated = 0
        angles_updated = 0
        delays_scaled = 0
        for rec in self.records:
            r_slot = rec.get_raw_slot(self.schema.range_index)
            if rec.is_valid_positive_float(r_slot):
                orig_r = rec.get_float(self.schema.range_index)
                rec.set_float(self.schema.range_index, orig_r * ULTRA_STABLE_RANGE_MULT)
                ranges_updated += 1

            orig_ang = rec.get_float(self.schema.angle_index)
            if orig_ang <= ULTRA_STABLE_ANGLE_CAP:
                new_ang = max(orig_ang, ULTRA_STABLE_ANGLE_MIN)
                if new_ang != orig_ang:
                    rec.set_float(self.schema.angle_index, new_ang)
                    angles_updated += 1

            d_slot = rec.get_raw_slot(self.schema.delay_index)
            if rec.is_valid_positive_float(d_slot):
                orig_d = rec.get_float(self.schema.delay_index)
                new_d = max(ULTRA_STABLE_DELAY_FLOOR_MS, orig_d * ULTRA_STABLE_DELAY_SCALE)
                rec.set_float(self.schema.delay_index, new_d)
                delays_scaled += 1

        return ranges_updated, angles_updated, delays_scaled

    def apply_iron_parry_1v3(self) -> tuple[int, int, int]:
        ranges_updated = 0
        angles_updated = 0
        delays_scaled = 0
        for rec in self.records:
            r_slot = rec.get_raw_slot(self.schema.range_index)
            if rec.is_valid_positive_float(r_slot):
                orig_r = rec.get_float(self.schema.range_index)
                rec.set_float(self.schema.range_index, orig_r * IRON_PARRY_1V3_RANGE_MULT)
                ranges_updated += 1

            orig_ang = rec.get_float(self.schema.angle_index)
            if orig_ang <= IRON_PARRY_1V3_ANGLE_TARGET:
                rec.set_float(self.schema.angle_index, IRON_PARRY_1V3_ANGLE_TARGET)
                if orig_ang != IRON_PARRY_1V3_ANGLE_TARGET:
                    angles_updated += 1

            d_slot = rec.get_raw_slot(self.schema.delay_index)
            if rec.is_valid_positive_float(d_slot):
                orig_d = rec.get_float(self.schema.delay_index)
                new_d = max(
                    IRON_PARRY_1V3_DELAY_FLOOR_MS, orig_d * IRON_PARRY_1V3_DELAY_SCALE
                )
                rec.set_float(self.schema.delay_index, new_d)
                delays_scaled += 1

        return ranges_updated, angles_updated, delays_scaled

    def apply_idris_full_loop_v4(self) -> tuple[int, int, int]:
        ranges_updated = 0
        angles_updated = 0
        delays_scaled = 0
        is_learned = self.schema.filename == "learned.bin"
        for rec in self.records:
            r_slot = rec.get_raw_slot(self.schema.range_index)
            if rec.is_valid_positive_float(r_slot):
                orig_r = rec.get_float(self.schema.range_index)
                if is_learned:
                    new_r = orig_r * IDRIS_V4_LEARNED_RANGE_MULT
                elif (
                    any(p in rec.name.lower() for p in IDRIS_V4_SOULJADE_PATTERNS)
                    or orig_r >= 7.5
                ):
                    new_r = min(
                        IDRIS_V4_SKILL_COMBO_SOULJADE_CAP,
                        orig_r * IDRIS_V4_SKILL_COMBO_SOULJADE_MULT,
                    )
                else:
                    new_r = orig_r * IDRIS_V4_SKILL_COMBO_BASE_MULT
                rec.set_float(self.schema.range_index, new_r)
                ranges_updated += 1

            orig_ang = rec.get_float(self.schema.angle_index)
            if orig_ang <= IDRIS_V4_ANGLE_TARGET:
                rec.set_float(self.schema.angle_index, IDRIS_V4_ANGLE_TARGET)
                if orig_ang != IDRIS_V4_ANGLE_TARGET:
                    angles_updated += 1

            d_slot = rec.get_raw_slot(self.schema.delay_index)
            if rec.is_valid_positive_float(d_slot):
                orig_d = rec.get_float(self.schema.delay_index)
                new_d = max(IDRIS_V4_DELAY_FLOOR_MS, orig_d * IDRIS_V4_DELAY_SCALE)
                rec.set_float(self.schema.delay_index, new_d)
                delays_scaled += 1

        return ranges_updated, angles_updated, delays_scaled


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
    def __init__(
        self,
        entries: list[ConfigEntry],
        trailing_newlines: int,
        decoded_len: int,
    ) -> None:
        self.entries = entries
        self.trailing_newlines = trailing_newlines
        self.decoded_len = decoded_len

    @classmethod
    def parse(cls, raw_bytes: bytes) -> ConfigDocument:
        decoded_bytes = base64.b64decode(raw_bytes, validate=True)
        text = decoded_bytes.decode("gb18030")
        stripped = text.rstrip("\n")
        trailing_newlines = len(text) - len(stripped)
        lines = stripped.split("\n") if stripped else []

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
        return cls(
            entries=entries,
            trailing_newlines=trailing_newlines,
            decoded_len=len(decoded_bytes),
        )

    def to_gb_bytes(self) -> bytes:
        rendered_lines: list[str] = []
        for entry in self.entries:
            if entry.key is not None and entry.value is not None:
                rendered_lines.append(f"{entry.key}={entry.value}")
            else:
                rendered_lines.append(entry.raw_line)
        text = "\n".join(rendered_lines) + ("\n" * self.trailing_newlines)
        return text.encode("gb18030")

    def serialize(self) -> bytes:
        return base64.b64encode(self.to_gb_bytes())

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
                entry.value = f"{val * SUPER_BINARY_PRESET.range_mult:.6f}"
                if val != 0.0:
                    ranges_updated += 1
        return delays_zeroed, angles_updated, probs_updated, ranges_updated

    def apply_beast_ranged(self, preserve_byte_length: bool = True) -> dict[str, int]:
        stats = {
            "delays_zeroed": 0,
            "angles": 0,
            "probs": 0,
            "ranges": 0,
            "charge_bounds": 0,
            "stamina": 0,
            "aim_toggles": 0,
            "aim_pos": 0,
            "smooth": 0,
            "speed": 0,
            "ranged_toggles": 0,
            "min_chase": 0,
        }
        for entry in self.entries:
            if entry.key is None or entry.value is None:
                continue
            sec = entry.section
            key = entry.key

            if sec == "博弈" and key == "最小蓄力时间":
                entry.value = BEAST_MIN_CHARGE_SEC
                stats["charge_bounds"] += 1
            elif sec == "博弈" and key == "最大蓄力时间":
                entry.value = BEAST_MAX_CHARGE_SEC
                stats["charge_bounds"] += 1
            elif sec == "追击状态" and key == "保留精力":
                entry.value = BEAST_RESERVE_STAMINA
                stats["stamina"] += 1
            elif self.is_delay_key(sec, key):
                entry.value = "0.000000"
                stats["delays_zeroed"] += 1
            elif self.is_parry_angle_key(sec, key):
                entry.value = "360.000000"
                stats["angles"] += 1
            elif self.is_probability_key(key):
                entry.value = "1.000000"
                stats["probs"] += 1
            elif self.is_range_key(sec, key):
                val = float(entry.value)
                entry.value = f"{val * BEAST_RANGED_BINARY_PRESET.range_mult:.6f}"
                if val != 0.0:
                    stats["ranges"] += 1
            elif sec.isdigit():
                if key in ("aim", "predict"):
                    entry.value = "true"
                    stats["aim_toggles"] += 1
                elif key == "aim_pos":
                    entry.value = BEAST_HEAD_POS
                    stats["aim_pos"] += 1
                elif key in ("smooth_x", "smooth_y"):
                    entry.value = BEAST_SMOOTH_VALUE
                    stats["smooth"] += 1
                elif key in ("speed_x", "speed_y"):
                    entry.value = BEAST_SPEED_VALUE
                    stats["speed"] += 1
            elif sec == "自瞄" and key in ("判断技能", "判断远程", "总开关"):
                entry.value = "true"
                stats["ranged_toggles"] += 1
            elif sec == "追击" and key in ("开关", "追击攻击"):
                entry.value = "true"
                stats["ranged_toggles"] += 1
            elif sec == "追击" and key == "最小追击距离":
                clamped = min(
                    BEAST_MIN_CHASE_RANGE_HI,
                    max(BEAST_MIN_CHASE_RANGE_LO, float(entry.value)),
                )
                entry.value = f"{clamped:.6f}"
                stats["min_chase"] += 1
            elif sec == "连招" and key == "枪斗术":
                entry.value = "true"
                stats["ranged_toggles"] += 1

        if preserve_byte_length:
            cur_len = len(self.to_gb_bytes())
            if cur_len < self.decoded_len:
                self.trailing_newlines += self.decoded_len - cur_len
        return stats

    def apply_balanced_combat(self) -> dict[str, int]:
        stats = {
            "charge_bounds": 0,
            "cca_delay": 0,
            "delays_scaled": 0,
            "angles": 0,
            "stamina": 0,
            "probs": 0,
            "ranges": 0,
            "preserved_aim": 0,
        }
        for entry in self.entries:
            if entry.key is None or entry.value is None:
                continue
            sec = entry.section
            key = entry.key

            if sec.isdigit() or sec in BALANCED_PRESERVED_SECTIONS:
                stats["preserved_aim"] += 1
                continue

            if sec == "博弈" and key == "最小蓄力时间":
                entry.value = BALANCED_MIN_CHARGE_SEC
                stats["charge_bounds"] += 1
            elif sec == "博弈" and key == "最大蓄力时间":
                entry.value = BALANCED_MAX_CHARGE_SEC
                stats["charge_bounds"] += 1
            elif sec == "博弈" and key == "CCA延迟":
                entry.value = BALANCED_CCA_DELAY_SEC
                stats["cca_delay"] += 1
            elif key in BALANCED_TIMING_KEYS:
                val = float(entry.value)
                entry.value = f"{val * BALANCED_DELAY_SCALE:.6f}"
                stats["delays_scaled"] += 1
            elif self.is_parry_angle_key(sec, key):
                entry.value = BALANCED_PARRY_ANGLE
                stats["angles"] += 1
            elif sec == "追击状态" and key == "保留精力":
                entry.value = BALANCED_RESERVE_STAMINA
                stats["stamina"] += 1
            elif self.is_probability_key(key):
                entry.value = "1.000000"
                stats["probs"] += 1
            elif (sec, key) in BALANCED_MELEE_RANGE_KEYS:
                val = float(entry.value)
                entry.value = f"{val * BALANCED_RANGE_MULT:.6f}"
                if val != 0.0:
                    stats["ranges"] += 1

        return stats

    def apply_clutch_1v3(self) -> dict[str, int]:
        stats: dict[str, int] = {
            "preserved_sections": 0,
            "bools_matched": 0,
            "bools_enabled": 0,
            "charge": 0,
            "zero_delays": 0,
            "timing_scaled": 0,
            "parry_angle": 0,
            "reserve_stamina": 0,
            "probabilities": 0,
            "multi_range": 0,
            "ranges_scaled": 0,
        }
        seen_preserved: set[str] = set()
        for entry in self.entries:
            if entry.key is None or entry.value is None:
                continue
            sec = entry.section
            key = entry.key
            if sec.isdigit() or sec in CLUTCH_PRESERVED_SECTIONS:
                if sec not in seen_preserved:
                    seen_preserved.add(sec)
                    stats["preserved_sections"] += 1
                continue

            if entry.value in ("true", "false") and any(
                kw in key for kw in CLUTCH_ENABLE_BOOL_KEYWORDS
            ):
                stats["bools_matched"] += 1
                if entry.value != "true":
                    stats["bools_enabled"] += 1
                entry.value = "true"
            elif sec == "博弈" and key == "最小蓄力时间":
                entry.value = CLUTCH_MIN_CHARGE_SEC
                stats["charge"] += 1
            elif sec == "博弈" and key == "最大蓄力时间":
                entry.value = CLUTCH_MAX_CHARGE_SEC
                stats["charge"] += 1
            elif (sec, key) in (
                ("博弈", "CCA延迟"),
                ("振刀", "额外时间_闪避"),
                ("连招", "钩锁时机修正"),
            ):
                entry.value = CLUTCH_ZERO_SEC
                stats["zero_delays"] += 1
            elif sec == "追击状态" and key == "保留精力":
                entry.value = CLUTCH_RESERVE_STAMINA
                stats["reserve_stamina"] += 1
            elif sec == "振刀" and key == "角度限制":
                entry.value = CLUTCH_PARRY_ANGLE
                stats["parry_angle"] += 1
            elif sec == "多人模式" and key == "检测范围":
                entry.value = CLUTCH_MULTI_RANGE
                stats["multi_range"] += 1
            elif self.is_probability_key(key):
                entry.value = "1.000000"
                stats["probabilities"] += 1
            elif key in CLUTCH_TIMING_KEYS:
                val = float(entry.value)
                entry.value = f"{val * CLUTCH_DELAY_SCALE:.6f}"
                if val != 0.0:
                    stats["timing_scaled"] += 1
            elif key in CLUTCH_RANGE_KEYS:
                val = float(entry.value)
                entry.value = f"{val * CLUTCH_RANGE_MULT:.6f}"
                if val != 0.0:
                    stats["ranges_scaled"] += 1

        return stats

    def apply_full_1v3_master(
        self, preserve_byte_length: bool = True
    ) -> dict[str, int]:
        stats: dict[str, int] = {
            "aim_toggles": 0,
            "aim_pos": 0,
            "aim_distance": 0,
            "smooth": 0,
            "speed": 0,
            "ranged_toggles": 0,
            "anti_parry_bools": 0,
            "section_bools": 0,
            "clutch_bools": 0,
            "charge": 0,
            "zero_delays": 0,
            "timing_scaled": 0,
            "parry_angle": 0,
            "reserve_stamina": 0,
            "probabilities": 0,
            "multi_range": 0,
            "blind_ranges": 0,
            "ranges_scaled": 0,
            "preserved_utility": 0,
        }
        for entry in self.entries:
            if entry.key is None or entry.value is None:
                continue
            sec = entry.section
            key = entry.key

            if sec.isdigit():
                if key in ("aim", "predict"):
                    entry.value = "true"
                    stats["aim_toggles"] += 1
                elif key == "aim_pos":
                    entry.value = MASTER_AIM_HEAD_POS
                    stats["aim_pos"] += 1
                elif key == "aim_distance":
                    gated = min(float(entry.value), MASTER_AIM_MAX_DISTANCE)
                    entry.value = f"{gated:.6f}"
                    stats["aim_distance"] += 1
                elif key in ("smooth_x", "smooth_y"):
                    entry.value = MASTER_AIM_SMOOTH_VALUE
                    stats["smooth"] += 1
                elif key in ("speed_x", "speed_y"):
                    entry.value = MASTER_AIM_SPEED_VALUE
                    stats["speed"] += 1
                continue

            if sec == "自瞄":
                if key in ("总开关", "判断技能", "判断远程", "显示范围"):
                    entry.value = "true"
                    stats["ranged_toggles"] += 1
                continue

            if sec in MASTER_PRESERVED_UTILITY_SECTIONS:
                stats["preserved_utility"] += 1
                continue

            if sec in MASTER_ENABLE_SECTIONS and entry.value in ("true", "false"):
                entry.value = "true"
                if sec == "反振":
                    stats["anti_parry_bools"] += 1
                else:
                    stats["section_bools"] += 1
                continue

            if (sec, key) in MASTER_ENABLE_SECTION_KEYS and entry.value in (
                "true",
                "false",
            ):
                entry.value = "true"
                stats["section_bools"] += 1
                continue

            if sec == "反振" and ("延迟" in key or "时间" in key or "修正" in key):
                entry.value = MASTER_ZERO_SEC
                stats["zero_delays"] += 1
            elif entry.value in ("true", "false") and any(
                kw in key for kw in CLUTCH_ENABLE_BOOL_KEYWORDS
            ):
                entry.value = "true"
                stats["clutch_bools"] += 1
            elif sec == "博弈" and key == "最小蓄力时间":
                entry.value = MASTER_MIN_CHARGE_SEC
                stats["charge"] += 1
            elif sec == "博弈" and key == "最大蓄力时间":
                entry.value = MASTER_MAX_CHARGE_SEC
                stats["charge"] += 1
            elif (sec, key) in (
                ("博弈", "CCA延迟"),
                ("振刀", "额外时间_闪避"),
                ("连招", "钩锁时机修正"),
            ):
                entry.value = MASTER_ZERO_SEC
                stats["zero_delays"] += 1
            elif sec == "追击状态" and key == "保留精力":
                entry.value = MASTER_RESERVE_STAMINA
                stats["reserve_stamina"] += 1
            elif sec == "振刀" and key == "角度限制":
                entry.value = MASTER_PARRY_ANGLE
                stats["parry_angle"] += 1
            elif sec == "多人模式" and key == "检测范围":
                entry.value = MASTER_MULTI_RANGE
                stats["multi_range"] += 1
            elif sec == "盲区指针" and key == "检测距离":
                entry.value = MASTER_BLIND_DISTANCE
                stats["blind_ranges"] += 1
            elif sec == "盲区指针" and key == "绘制范围":
                entry.value = MASTER_BLIND_DRAW_RANGE
                stats["blind_ranges"] += 1
            elif self.is_probability_key(key):
                entry.value = "1.000000"
                stats["probabilities"] += 1
            elif key in CLUTCH_TIMING_KEYS:
                val = float(entry.value)
                entry.value = f"{val * MASTER_DELAY_SCALE:.6f}"
                if val != 0.0:
                    stats["timing_scaled"] += 1
            elif key in CLUTCH_RANGE_KEYS:
                val = float(entry.value)
                entry.value = f"{val * MASTER_RANGE_MULT:.6f}"
                if val != 0.0:
                    stats["ranges_scaled"] += 1

        if preserve_byte_length:
            cur_len = len(self.to_gb_bytes())
            if cur_len < self.decoded_len:
                self.trailing_newlines += self.decoded_len - cur_len
        return stats

    def apply_clean_parry_v2(
        self, preserve_byte_length: bool = True
    ) -> dict[str, int]:
        stats: dict[str, int] = {
            "preserved_aim": 0,
            "charge_bounds": 0,
            "cca_delay": 0,
            "delays_scaled": 0,
            "angles": 0,
            "stamina": 0,
            "probs": 0,
            "multi_range": 0,
            "ranges": 0,
        }
        for entry in self.entries:
            if entry.key is None or entry.value is None:
                continue
            sec = entry.section
            key = entry.key

            if sec.isdigit() or sec in CLEAN_PARRY_V2_PRESERVED_SECTIONS:
                stats["preserved_aim"] += 1
                continue

            if sec == "博弈" and key == "最小蓄力时间":
                entry.value = CLEAN_PARRY_V2_MIN_CHARGE_SEC
                stats["charge_bounds"] += 1
            elif sec == "博弈" and key == "最大蓄力时间":
                entry.value = CLEAN_PARRY_V2_MAX_CHARGE_SEC
                stats["charge_bounds"] += 1
            elif sec == "博弈" and key == "CCA延迟":
                entry.value = CLEAN_PARRY_V2_CCA_DELAY_SEC
                stats["cca_delay"] += 1
            elif key in CLEAN_PARRY_V2_TIMING_KEYS:
                val = float(entry.value)
                entry.value = f"{val * CLEAN_PARRY_V2_DELAY_SCALE:.6f}"
                stats["delays_scaled"] += 1
            elif sec == "振刀" and key == "角度限制":
                entry.value = CLEAN_PARRY_V2_PARRY_ANGLE
                stats["angles"] += 1
            elif sec == "追击状态" and key == "保留精力":
                entry.value = CLEAN_PARRY_V2_RESERVE_STAMINA
                stats["stamina"] += 1
            elif self.is_probability_key(key):
                entry.value = "1.000000"
                stats["probs"] += 1
            elif sec == "多人模式" and key == "检测范围":
                entry.value = CLEAN_PARRY_V2_MULTI_RANGE
                stats["multi_range"] += 1
            elif (sec, key) in CLEAN_PARRY_V2_MELEE_RANGE_KEYS:
                val = float(entry.value)
                entry.value = f"{val * CLEAN_PARRY_V2_RANGE_MULT:.6f}"
                if val != 0.0:
                    stats["ranges"] += 1

        if preserve_byte_length:
            cur_len = len(self.to_gb_bytes())
            if cur_len < self.decoded_len:
                self.trailing_newlines += self.decoded_len - cur_len
        return stats

    def apply_parry_promax_vip(
        self, preserve_byte_length: bool = True
    ) -> dict[str, int]:
        stats: dict[str, int] = {
            "preserved_aim": 0,
            "auto_view": 0,
            "charge_bounds": 0,
            "cca_delay": 0,
            "dodge_extra": 0,
            "timing_scaled": 0,
            "angles": 0,
            "stamina": 0,
            "probs": 0,
            "multi_range": 0,
            "ranges": 0,
        }
        for entry in self.entries:
            if entry.key is None or entry.value is None:
                continue
            sec = entry.section
            key = entry.key

            if sec.isdigit() or sec in PROMAX_VIP_PRESERVED_SECTIONS:
                stats["preserved_aim"] += 1
                continue

            if sec == "振刀" and key == "自动视角":
                entry.value = "true"
                stats["auto_view"] += 1
            elif sec == "博弈" and key == "最小蓄力时间":
                entry.value = PROMAX_VIP_MIN_CHARGE_SEC
                stats["charge_bounds"] += 1
            elif sec == "博弈" and key == "最大蓄力时间":
                entry.value = PROMAX_VIP_MAX_CHARGE_SEC
                stats["charge_bounds"] += 1
            elif sec == "博弈" and key == "CCA延迟":
                entry.value = PROMAX_VIP_CCA_DELAY_SEC
                stats["cca_delay"] += 1
            elif key == "额外时间_闪避":
                entry.value = PROMAX_VIP_DODGE_EXTRA_SEC
                stats["dodge_extra"] += 1
            elif key in PROMAX_VIP_TIMING_KEYS:
                val = float(entry.value)
                if val != 0.0:
                    scaled = max(
                        PROMAX_VIP_TIMING_FLOOR_SEC, val * PROMAX_VIP_TIMING_SCALE
                    )
                    entry.value = f"{scaled:.6f}"
                    stats["timing_scaled"] += 1
                else:
                    entry.value = "0.000000"
            elif sec == "振刀" and key == "角度限制":
                entry.value = PROMAX_VIP_PARRY_ANGLE
                stats["angles"] += 1
            elif sec == "追击状态" and key == "保留精力":
                entry.value = PROMAX_VIP_RESERVE_STAMINA
                stats["stamina"] += 1
            elif self.is_probability_key(key):
                entry.value = "1.000000"
                stats["probs"] += 1
            elif sec == "多人模式" and key == "检测范围":
                entry.value = PROMAX_VIP_MULTI_RANGE
                stats["multi_range"] += 1
            elif (sec, key) in PROMAX_VIP_MELEE_RANGE_KEYS:
                val = float(entry.value)
                entry.value = f"{val * PROMAX_VIP_RANGE_MULT:.6f}"
                if val != 0.0:
                    stats["ranges"] += 1

        if preserve_byte_length:
            cur_len = len(self.to_gb_bytes())
            if cur_len < self.decoded_len:
                self.trailing_newlines += self.decoded_len - cur_len
        return stats

    def apply_safe_promax(
        self, preserve_byte_length: bool = True
    ) -> dict[str, int]:
        stats: dict[str, int] = {
            "preserved_aim": 0,
            "charge_bounds": 0,
            "cca_delay": 0,
            "timing_scaled": 0,
            "angles": 0,
            "stamina": 0,
            "probs": 0,
            "multi_range": 0,
            "ranges": 0,
        }
        for entry in self.entries:
            if entry.key is None or entry.value is None:
                continue
            sec = entry.section
            key = entry.key

            if sec.isdigit() or sec in SAFE_PROMAX_PRESERVED_SECTIONS:
                stats["preserved_aim"] += 1
                continue

            if sec == "博弈" and key == "最小蓄力时间":
                entry.value = SAFE_PROMAX_MIN_CHARGE_SEC
                stats["charge_bounds"] += 1
            elif sec == "博弈" and key == "最大蓄力时间":
                entry.value = SAFE_PROMAX_MAX_CHARGE_SEC
                stats["charge_bounds"] += 1
            elif sec == "博弈" and key == "CCA延迟":
                entry.value = SAFE_PROMAX_CCA_DELAY_SEC
                stats["cca_delay"] += 1
            elif key in SAFE_PROMAX_TIMING_KEYS:
                val = float(entry.value)
                if val != 0.0:
                    scaled = max(
                        SAFE_PROMAX_TIMING_FLOOR_SEC, val * SAFE_PROMAX_TIMING_SCALE
                    )
                    entry.value = f"{scaled:.6f}"
                    stats["timing_scaled"] += 1
                else:
                    entry.value = "0.000000"
            elif sec == "振刀" and key == "角度限制":
                entry.value = SAFE_PROMAX_PARRY_ANGLE
                stats["angles"] += 1
            elif sec == "追击状态" and key == "保留精力":
                entry.value = SAFE_PROMAX_RESERVE_STAMINA
                stats["stamina"] += 1
            elif self.is_probability_key(key):
                entry.value = "1.000000"
                stats["probs"] += 1
            elif sec == "多人模式" and key == "检测范围":
                entry.value = SAFE_PROMAX_MULTI_RANGE
                stats["multi_range"] += 1
            elif (sec, key) in SAFE_PROMAX_MELEE_RANGE_KEYS:
                val = float(entry.value)
                entry.value = f"{val * SAFE_PROMAX_RANGE_MULT:.6f}"
                if val != 0.0:
                    stats["ranges"] += 1

        if preserve_byte_length:
            cur_len = len(self.to_gb_bytes())
            if cur_len < self.decoded_len:
                self.trailing_newlines += self.decoded_len - cur_len
        return stats

    def apply_ultra_stable(
        self, preserve_byte_length: bool = True
    ) -> dict[str, int]:
        stats: dict[str, int] = {
            "preserved_aim": 0,
            "charge_bounds": 0,
            "cca_delay": 0,
            "timing_scaled": 0,
            "angles": 0,
            "stamina": 0,
            "probs": 0,
            "multi_range": 0,
            "ranges": 0,
        }
        for entry in self.entries:
            if entry.key is None or entry.value is None:
                continue
            sec = entry.section
            key = entry.key

            if sec.isdigit() or sec in ULTRA_STABLE_PRESERVED_SECTIONS:
                stats["preserved_aim"] += 1
                continue

            if sec == "博弈" and key == "最小蓄力时间":
                entry.value = ULTRA_STABLE_MIN_CHARGE_SEC
                stats["charge_bounds"] += 1
            elif sec == "博弈" and key == "最大蓄力时间":
                entry.value = ULTRA_STABLE_MAX_CHARGE_SEC
                stats["charge_bounds"] += 1
            elif sec == "博弈" and key == "CCA延迟":
                entry.value = ULTRA_STABLE_CCA_DELAY_SEC
                stats["cca_delay"] += 1
            elif key in ULTRA_STABLE_TIMING_KEYS:
                val = float(entry.value)
                if val != 0.0:
                    scaled = max(
                        ULTRA_STABLE_TIMING_FLOOR_SEC, val * ULTRA_STABLE_TIMING_SCALE
                    )
                    entry.value = f"{scaled:.6f}"
                    stats["timing_scaled"] += 1
                else:
                    entry.value = "0.000000"
            elif sec == "振刀" and key == "角度限制":
                entry.value = ULTRA_STABLE_PARRY_ANGLE
                stats["angles"] += 1
            elif sec == "追击状态" and key == "保留精力":
                entry.value = ULTRA_STABLE_RESERVE_STAMINA
                stats["stamina"] += 1
            elif self.is_probability_key(key):
                entry.value = ULTRA_STABLE_PROB_VALUE
                stats["probs"] += 1
            elif sec == "多人模式" and key == "检测范围":
                entry.value = ULTRA_STABLE_MULTI_RANGE
                stats["multi_range"] += 1
            elif (sec, key) in ULTRA_STABLE_MELEE_RANGE_KEYS:
                val = float(entry.value)
                entry.value = f"{val * ULTRA_STABLE_RANGE_MULT:.6f}"
                if val != 0.0:
                    stats["ranges"] += 1

        if preserve_byte_length:
            cur_len = len(self.to_gb_bytes())
            if cur_len < self.decoded_len:
                self.trailing_newlines += self.decoded_len - cur_len
        return stats

    def apply_iron_parry_1v3(
        self, preserve_byte_length: bool = True
    ) -> dict[str, int]:
        stats: dict[str, int] = {
            "preserved_aim": 0,
            "dodge_parry_disabled": 0,
            "charge_bounds": 0,
            "cca_delay": 0,
            "timing_scaled": 0,
            "angles": 0,
            "stamina": 0,
            "probs": 0,
            "multi_range": 0,
            "ranges": 0,
        }
        for entry in self.entries:
            if entry.key is None or entry.value is None:
                continue
            sec = entry.section
            key = entry.key

            if sec.isdigit() or sec in IRON_PARRY_1V3_PRESERVED_SECTIONS:
                stats["preserved_aim"] += 1
                continue

            if (
                sec in IRON_PARRY_1V3_DODGE_PARRY_SECTIONS
                and entry.value in ("true", "false")
                and any(p in key for p in IRON_PARRY_1V3_DODGE_PARRY_PATTERNS)
            ):
                entry.value = "false"
                stats["dodge_parry_disabled"] += 1
            elif sec == "博弈" and key == "最小蓄力时间":
                entry.value = IRON_PARRY_1V3_MIN_CHARGE_SEC
                stats["charge_bounds"] += 1
            elif sec == "博弈" and key == "最大蓄力时间":
                entry.value = IRON_PARRY_1V3_MAX_CHARGE_SEC
                stats["charge_bounds"] += 1
            elif sec == "博弈" and key == "CCA延迟":
                entry.value = IRON_PARRY_1V3_CCA_DELAY_SEC
                stats["cca_delay"] += 1
            elif key in IRON_PARRY_1V3_TIMING_KEYS:
                val = float(entry.value)
                if val != 0.0:
                    scaled = max(
                        IRON_PARRY_1V3_TIMING_FLOOR_SEC,
                        val * IRON_PARRY_1V3_TIMING_SCALE,
                    )
                    entry.value = f"{scaled:.6f}"
                    stats["timing_scaled"] += 1
                else:
                    entry.value = "0.000000"
            elif sec == "振刀" and key == "角度限制":
                entry.value = IRON_PARRY_1V3_PARRY_ANGLE
                stats["angles"] += 1
            elif sec == "追击状态" and key == "保留精力":
                entry.value = IRON_PARRY_1V3_RESERVE_STAMINA
                stats["stamina"] += 1
            elif self.is_probability_key(key):
                entry.value = IRON_PARRY_1V3_PROB_VALUE
                stats["probs"] += 1
            elif sec == "多人模式" and key == "检测范围":
                entry.value = IRON_PARRY_1V3_MULTI_RANGE
                stats["multi_range"] += 1
            elif (sec, key) in IRON_PARRY_1V3_MELEE_RANGE_KEYS:
                val = float(entry.value)
                entry.value = f"{val * IRON_PARRY_1V3_RANGE_MULT:.6f}"
                if val != 0.0:
                    stats["ranges"] += 1

        if preserve_byte_length:
            cur_len = len(self.to_gb_bytes())
            if cur_len < self.decoded_len:
                self.trailing_newlines += self.decoded_len - cur_len
        return stats

    def apply_idris_full_loop_v4(
        self, preserve_byte_length: bool = True
    ) -> dict[str, int]:
        stats: dict[str, int] = {
            "ranged_tuned": 0,
            "bools_enabled": 0,
            "bools_disabled": 0,
            "charge_bounds": 0,
            "timing_scaled": 0,
            "angles": 0,
            "stamina": 0,
            "probs": 0,
            "anti_bait": 0,
            "weapon_ranges": 0,
        }
        for entry in self.entries:
            if entry.key is None or entry.value is None:
                continue
            sec = entry.section
            key = entry.key

            if sec in IDRIS_V4_RANGED_SECTIONS:
                if key in ("aim", "predict"):
                    entry.value = "true"
                    stats["ranged_tuned"] += 1
                elif key == "aim_pos":
                    entry.value = "1"
                    stats["ranged_tuned"] += 1
                elif key in ("smooth_x", "smooth_y"):
                    entry.value = "2.200000"
                    stats["ranged_tuned"] += 1
                elif key in ("speed_x", "speed_y"):
                    entry.value = "32.000000"
                    stats["ranged_tuned"] += 1
                elif key in ("aim_distance", "自瞄范围"):
                    val = float(entry.value)
                    entry.value = f"{val * 1.45:.6f}" if val >= 15.0 else "25.000000"
                    stats["ranged_tuned"] += 1
                elif key in ("min_dist", "最小距离"):
                    entry.value = "7.500000"
                    stats["ranged_tuned"] += 1
                continue

            if entry.value in ("true", "false"):
                if any(p in key for p in IDRIS_V4_DISABLE_PATTERNS):
                    entry.value = "false"
                    stats["bools_disabled"] += 1
                elif (
                    (sec == "振刀" and key == "自动视角")
                    or any(p in key for p in IDRIS_V4_GRAPPLE_ENABLE_PATTERNS)
                    or (
                        sec in ("连招", "Activator", "自瞄")
                        and any(p in key for p in IDRIS_V4_SWAP_ENABLE_PATTERNS)
                    )
                    or any(p in key for p in IDRIS_V4_PARRY_ENABLE_PATTERNS)
                ):
                    entry.value = "true"
                    stats["bools_enabled"] += 1
                continue

            if sec == "连招" and key == "钩锁时机修正":
                entry.value = "0.000000"
                stats["timing_scaled"] += 1
            elif sec == "追击状态" and key == "最大追击距离":
                entry.value = "22.000000"
                stats["weapon_ranges"] += 1
            elif key in IDRIS_V4_SWAP_DELAY_KEYS:
                entry.value = "0.015000"
                stats["timing_scaled"] += 1
            elif sec == "振刀" and key == "角度限制":
                entry.value = "180.000000"
                stats["angles"] += 1
            elif sec == "振刀" and key == "额外时间_闪避":
                entry.value = "0.045000"
                stats["timing_scaled"] += 1
            elif sec == "多人模式" and key == "检测范围":
                entry.value = "14.000000"
                stats["weapon_ranges"] += 1
            elif sec == "博弈" and key == "最小蓄力时间":
                entry.value = "0.680000"
                stats["charge_bounds"] += 1
            elif sec == "博弈" and key == "最大蓄力时间":
                entry.value = "1.320000"
                stats["charge_bounds"] += 1
            elif sec == "博弈" and key == "CCA延迟":
                entry.value = "0.012000"
                stats["timing_scaled"] += 1
            elif sec == "追击状态" and key == "保留精力":
                entry.value = "0.280000"
                stats["stamina"] += 1
            elif any(t in key for t in IDRIS_V4_ANTI_BAIT_TRIGGERS) and any(
                s in key for s in IDRIS_V4_ANTI_BAIT_SUFFIXES
            ):
                entry.value = "0.600000"
                stats["anti_bait"] += 1
            elif self.is_probability_key(key):
                entry.value = "0.980000"
                stats["probs"] += 1
            elif key in ("蓝顶时机修正", "嫖刀时机修正"):
                val = float(entry.value)
                entry.value = (
                    f"{max(0.018, val * 0.55):.6f}" if val != 0.0 else "0.000000"
                )
                if val != 0.0:
                    stats["timing_scaled"] += 1
            elif key in ("敌人延迟", "额外时间"):
                val = float(entry.value)
                entry.value = (
                    f"{max(0.020, val * 0.58):.6f}" if val != 0.0 else "0.000000"
                )
                if val != 0.0:
                    stats["timing_scaled"] += 1
            elif sec in (
                IDRIS_V4_WEAPON_HIGH | IDRIS_V4_WEAPON_LOW | IDRIS_V4_WEAPON_MID
            ):
                if "范围" in key or "距离" in key or "range" in key.lower():
                    val = float(entry.value)
                    mult = (
                        1.16
                        if sec in IDRIS_V4_WEAPON_HIGH
                        else (1.08 if sec in IDRIS_V4_WEAPON_LOW else 1.12)
                    )
                    entry.value = f"{val * mult:.6f}"
                    if val != 0.0:
                        stats["weapon_ranges"] += 1
                elif "延迟" in key or "delay" in key.lower() or "时间" in key:
                    val = float(entry.value)
                    entry.value = (
                        f"{max(0.020, val * 0.58):.6f}" if val != 0.0 else "0.000000"
                    )
                    if val != 0.0:
                        stats["timing_scaled"] += 1

        if preserve_byte_length:
            cur_len = len(self.to_gb_bytes())
            if cur_len < self.decoded_len:
                self.trailing_newlines += self.decoded_len - cur_len
        return stats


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


def verify_binary_preset_outputs(
    input_dir: Path,
    output_dir: Path,
    params: BinaryPresetParams,
) -> None:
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
                        expected = float32_roundtrip(orig_rec.get_float(slot) * params.range_mult)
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
                    if actual != params.angle_deg:
                        raise AssertionError(
                            f"{schema.filename}[{idx}] angle mismatch: {actual} != {params.angle_deg}"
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
                        float32_roundtrip(max(params.ws_min, orig_ws - params.ws_delta))
                        if orig_ws > params.ws_threshold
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
                    expected_we = float32_roundtrip(orig_we + params.we_delta)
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
            f"[PASS] {params.label} {schema.filename}: {len(out_raw)} bytes, records={out_tbl.count}, "
            f"ranges={range_checked}, angles={angle_checked}, delays_zeroed={delay_checked}, "
            f"windows={windows_checked}, artifacts_preserved={artifacts_preserved}"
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
            expected = f"{float(orig.value) * SUPER_BINARY_PRESET.range_mult:.6f}"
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

    verify_binary_preset_outputs(input_dir, output_dir, SUPER_BINARY_PRESET)
    verify_style_preserved(input_dir, output_dir)


def verify_beast_ranged_outputs(input_dir: Path, output_dir: Path) -> None:
    in_cfg_path = input_dir / "config.cfg"
    out_cfg_path = output_dir / "config.cfg"
    if not out_cfg_path.is_file():
        raise FileNotFoundError(f"Missing tuned file: {out_cfg_path}")

    in_cfg_raw = in_cfg_path.read_bytes()
    out_cfg_raw = out_cfg_path.read_bytes()
    in_cfg = ConfigDocument.parse(in_cfg_raw)
    out_cfg = ConfigDocument.parse(out_cfg_raw)

    expected_cfg = ConfigDocument.parse(in_cfg_raw)
    expected_cfg.apply_beast_ranged(preserve_byte_length=True)
    expected_cfg_raw = expected_cfg.serialize()
    if out_cfg_raw != expected_cfg_raw:
        raise AssertionError(
            f"config.cfg beast-ranged mismatch: {len(out_cfg_raw)} bytes != expected {len(expected_cfg_raw)} bytes"
        )
    if len(out_cfg_raw) != len(in_cfg_raw):
        raise AssertionError(
            f"config.cfg byte length mismatch: {len(out_cfg_raw)} != {len(in_cfg_raw)}"
        )
    if len(in_cfg.entries) != len(out_cfg.entries):
        raise AssertionError(
            f"config.cfg line count changed: {len(in_cfg.entries)} -> {len(out_cfg.entries)}"
        )

    checked = {"delays": 0, "angles": 0, "probs": 0, "ranges": 0, "tracking": 0}
    for idx, (orig, tuned) in enumerate(zip(in_cfg.entries, out_cfg.entries), 1):
        if orig.section != tuned.section or orig.key != tuned.key:
            raise AssertionError(f"config.cfg line {idx} key/section mismatch")
        if orig.key is None:
            if orig.raw_line != tuned.raw_line:
                raise AssertionError(f"config.cfg line {idx} header mismatch")
            continue
        assert orig.value is not None and tuned.value is not None
        sec = orig.section
        key = orig.key

        if sec == "博弈" and key == "最小蓄力时间":
            assert tuned.value == BEAST_MIN_CHARGE_SEC
        elif sec == "博弈" and key == "最大蓄力时间":
            assert tuned.value == BEAST_MAX_CHARGE_SEC
        elif sec == "追击状态" and key == "保留精力":
            assert tuned.value == BEAST_RESERVE_STAMINA
        elif ConfigDocument.is_delay_key(sec, key):
            assert tuned.value == "0.000000"
            checked["delays"] += 1
        elif ConfigDocument.is_parry_angle_key(sec, key):
            assert tuned.value == "360.000000"
            checked["angles"] += 1
        elif ConfigDocument.is_probability_key(key):
            assert tuned.value == "1.000000"
            checked["probs"] += 1
        elif ConfigDocument.is_range_key(sec, key):
            expected = f"{float(orig.value) * BEAST_RANGED_BINARY_PRESET.range_mult:.6f}"
            assert tuned.value == expected
            checked["ranges"] += 1
        elif sec.isdigit() and key in ("aim", "predict"):
            assert tuned.value == "true"
            checked["tracking"] += 1
        elif sec.isdigit() and key == "aim_pos":
            assert tuned.value == BEAST_HEAD_POS
            checked["tracking"] += 1
        elif sec.isdigit() and key in ("smooth_x", "smooth_y"):
            assert tuned.value == BEAST_SMOOTH_VALUE
            checked["tracking"] += 1
        elif sec.isdigit() and key in ("speed_x", "speed_y"):
            assert tuned.value == BEAST_SPEED_VALUE
            checked["tracking"] += 1
        elif sec == "自瞄" and key in ("判断技能", "判断远程", "总开关"):
            assert tuned.value == "true"
            checked["tracking"] += 1
        elif sec == "追击" and key in ("开关", "追击攻击"):
            assert tuned.value == "true"
            checked["tracking"] += 1
        elif sec == "追击" and key == "最小追击距离":
            val = float(tuned.value)
            assert BEAST_MIN_CHASE_RANGE_LO <= val <= BEAST_MIN_CHASE_RANGE_HI
            checked["tracking"] += 1
        elif sec == "连招" and key == "枪斗术":
            assert tuned.value == "true"
            checked["tracking"] += 1
        elif orig.value != tuned.value:
            raise AssertionError(
                f"config.cfg unexpected change at [{sec}] {key}: {orig.value} -> {tuned.value}"
            )

    print(
        f"[PASS] beast-ranged config.cfg: {len(out_cfg_raw)} bytes (delta=0, "
        f"trailing_nl={out_cfg.trailing_newlines}), delays={checked['delays']}, "
        f"angles={checked['angles']}, probs={checked['probs']}, ranges={checked['ranges']}, "
        f"tracking={checked['tracking']}"
    )

    verify_binary_preset_outputs(input_dir, output_dir, BEAST_RANGED_BINARY_PRESET)
    verify_style_preserved(input_dir, output_dir)


def verify_balanced_combat_outputs(input_dir: Path, output_dir: Path) -> None:
    in_cfg_path = input_dir / "config.cfg"
    out_cfg_path = output_dir / "config.cfg"
    if not out_cfg_path.is_file():
        raise FileNotFoundError(f"Missing tuned file: {out_cfg_path}")

    in_cfg_raw = in_cfg_path.read_bytes()
    out_cfg_raw = out_cfg_path.read_bytes()
    in_cfg = ConfigDocument.parse(in_cfg_raw)
    out_cfg = ConfigDocument.parse(out_cfg_raw)

    expected_cfg = ConfigDocument.parse(in_cfg_raw)
    expected_cfg.apply_balanced_combat()
    expected_cfg_raw = expected_cfg.serialize()
    if out_cfg_raw != expected_cfg_raw:
        raise AssertionError(
            f"config.cfg balanced-combat mismatch: {len(out_cfg_raw)} bytes != expected {len(expected_cfg_raw)} bytes"
        )
    if len(out_cfg_raw) != len(in_cfg_raw):
        raise AssertionError(
            f"config.cfg byte length mismatch: {len(out_cfg_raw)} != {len(in_cfg_raw)}"
        )
    if len(in_cfg.entries) != len(out_cfg.entries):
        raise AssertionError(
            f"config.cfg line count changed: {len(in_cfg.entries)} -> {len(out_cfg.entries)}"
        )

    checked = {"preserved_aim": 0, "delays": 0, "angles": 0, "probs": 0, "ranges": 0}
    for idx, (orig, tuned) in enumerate(zip(in_cfg.entries, out_cfg.entries), 1):
        if orig.section != tuned.section or orig.key != tuned.key:
            raise AssertionError(f"config.cfg line {idx} key/section mismatch")
        if orig.key is None:
            if orig.raw_line != tuned.raw_line:
                raise AssertionError(f"config.cfg line {idx} header mismatch")
            continue
        assert orig.value is not None and tuned.value is not None
        sec = orig.section
        key = orig.key

        if sec.isdigit() or sec in BALANCED_PRESERVED_SECTIONS:
            if orig.value != tuned.value:
                raise AssertionError(
                    f"config.cfg preserved section modified at [{sec}] {key}: {orig.value} -> {tuned.value}"
                )
            checked["preserved_aim"] += 1
        elif sec == "博弈" and key == "最小蓄力时间":
            assert tuned.value == BALANCED_MIN_CHARGE_SEC
        elif sec == "博弈" and key == "最大蓄力时间":
            assert tuned.value == BALANCED_MAX_CHARGE_SEC
        elif sec == "博弈" and key == "CCA延迟":
            assert tuned.value == BALANCED_CCA_DELAY_SEC
            checked["delays"] += 1
        elif key in BALANCED_TIMING_KEYS:
            expected = f"{float(orig.value) * BALANCED_DELAY_SCALE:.6f}"
            assert tuned.value == expected
            checked["delays"] += 1
        elif ConfigDocument.is_parry_angle_key(sec, key):
            assert tuned.value == BALANCED_PARRY_ANGLE
            checked["angles"] += 1
        elif sec == "追击状态" and key == "保留精力":
            assert tuned.value == BALANCED_RESERVE_STAMINA
        elif ConfigDocument.is_probability_key(key):
            assert tuned.value == "1.000000"
            checked["probs"] += 1
        elif (sec, key) in BALANCED_MELEE_RANGE_KEYS:
            expected = f"{float(orig.value) * BALANCED_RANGE_MULT:.6f}"
            assert tuned.value == expected
            checked["ranges"] += 1
        elif orig.value != tuned.value:
            raise AssertionError(
                f"config.cfg unexpected change at [{sec}] {key}: {orig.value} -> {tuned.value}"
            )

    print(
        f"[PASS] balanced-combat config.cfg: {len(out_cfg_raw)} bytes (delta=0), "
        f"preserved_aim={checked['preserved_aim']}, delays={checked['delays']}, "
        f"angles={checked['angles']}, probs={checked['probs']}, ranges={checked['ranges']}"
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
        angle_clamped = 0
        delay_scaled = 0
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
                        expected = float32_roundtrip(orig_rec.get_float(slot) * BALANCED_RANGE_MULT)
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
                    orig_ang = orig_rec.get_float(slot)
                    expected_ang = (
                        float32_roundtrip(max(orig_ang, BALANCED_ANGLE_MIN))
                        if orig_ang <= BALANCED_ANGLE_CAP
                        else orig_ang
                    )
                    actual_ang = tuned_rec.get_float(slot)
                    if not math.isclose(actual_ang, expected_ang, rel_tol=1e-6, abs_tol=1e-6):
                        raise AssertionError(
                            f"{schema.filename}[{idx}] angle mismatch: {actual_ang} != {expected_ang}"
                        )
                    if expected_ang != orig_ang:
                        angle_clamped += 1
                elif slot == schema.delay_index:
                    if BinaryRecord.is_valid_positive_float(in_slot):
                        expected_d = float32_roundtrip(
                            orig_rec.get_float(slot) * BALANCED_DELAY_SCALE
                        )
                        actual_d = tuned_rec.get_float(slot)
                        if not math.isclose(actual_d, expected_d, rel_tol=1e-6, abs_tol=1e-6):
                            raise AssertionError(
                                f"{schema.filename}[{idx}] delayMs mismatch: {actual_d} != {expected_d}"
                            )
                        delay_scaled += 1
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
            f"[PASS] balanced-combat {schema.filename}: {len(out_raw)} bytes, records={out_tbl.count}, "
            f"ranges={range_checked}, angles_clamped={angle_clamped}, delays_scaled={delay_scaled}, "
            f"artifacts_preserved={artifacts_preserved}"
        )

    verify_style_preserved(input_dir, output_dir)


def verify_clutch_1v3_outputs(input_dir: Path, output_dir: Path) -> None:
    in_cfg_path = input_dir / "config.cfg"
    out_cfg_path = output_dir / "config.cfg"
    if not out_cfg_path.is_file():
        raise FileNotFoundError(f"Missing tuned file: {out_cfg_path}")

    in_cfg_raw = in_cfg_path.read_bytes()
    out_cfg_raw = out_cfg_path.read_bytes()
    in_cfg = ConfigDocument.parse(in_cfg_raw)
    out_cfg = ConfigDocument.parse(out_cfg_raw)

    expected_cfg = ConfigDocument.parse(in_cfg_raw)
    expected_cfg.apply_clutch_1v3()
    expected_cfg_raw = expected_cfg.serialize()
    if out_cfg_raw != expected_cfg_raw:
        raise AssertionError(
            f"config.cfg clutch-1v3 mismatch: {len(out_cfg_raw)} bytes != expected {len(expected_cfg_raw)} bytes"
        )
    if len(out_cfg_raw) != len(in_cfg_raw):
        raise AssertionError(
            f"config.cfg byte length mismatch: {len(out_cfg_raw)} != {len(in_cfg_raw)}"
        )
    if len(in_cfg.entries) != len(out_cfg.entries):
        raise AssertionError(
            f"config.cfg line count changed: {len(in_cfg.entries)} -> {len(out_cfg.entries)}"
        )

    checked = {
        "preserved_aim": 0,
        "bools": 0,
        "zero_delays": 0,
        "timing_scaled": 0,
        "angles": 0,
        "probs": 0,
        "ranges": 0,
    }
    for idx, (orig, tuned) in enumerate(zip(in_cfg.entries, out_cfg.entries), 1):
        if orig.section != tuned.section or orig.key != tuned.key:
            raise AssertionError(f"config.cfg line {idx} key/section mismatch")
        if orig.key is None:
            if orig.raw_line != tuned.raw_line:
                raise AssertionError(f"config.cfg line {idx} header mismatch")
            continue
        assert orig.value is not None and tuned.value is not None
        sec = orig.section
        key = orig.key

        if sec.isdigit() or sec in CLUTCH_PRESERVED_SECTIONS:
            if orig.value != tuned.value:
                raise AssertionError(
                    f"config.cfg preserved section modified at [{sec}] {key}: {orig.value} -> {tuned.value}"
                )
            checked["preserved_aim"] += 1
        elif orig.value in ("true", "false") and any(
            kw in key for kw in CLUTCH_ENABLE_BOOL_KEYWORDS
        ):
            assert tuned.value == "true"
            checked["bools"] += 1
        elif sec == "博弈" and key == "最小蓄力时间":
            assert tuned.value == CLUTCH_MIN_CHARGE_SEC
        elif sec == "博弈" and key == "最大蓄力时间":
            assert tuned.value == CLUTCH_MAX_CHARGE_SEC
        elif (sec, key) in (
            ("博弈", "CCA延迟"),
            ("振刀", "额外时间_闪避"),
            ("连招", "钩锁时机修正"),
        ):
            assert tuned.value == CLUTCH_ZERO_SEC
            checked["zero_delays"] += 1
        elif sec == "追击状态" and key == "保留精力":
            assert tuned.value == CLUTCH_RESERVE_STAMINA
        elif sec == "振刀" and key == "角度限制":
            assert tuned.value == CLUTCH_PARRY_ANGLE
            checked["angles"] += 1
        elif sec == "多人模式" and key == "检测范围":
            assert tuned.value == CLUTCH_MULTI_RANGE
            checked["ranges"] += 1
        elif ConfigDocument.is_probability_key(key):
            assert tuned.value == "1.000000"
            checked["probs"] += 1
        elif key in CLUTCH_TIMING_KEYS:
            expected = f"{float(orig.value) * CLUTCH_DELAY_SCALE:.6f}"
            assert tuned.value == expected
            checked["timing_scaled"] += 1
        elif key in CLUTCH_RANGE_KEYS:
            expected = f"{float(orig.value) * CLUTCH_RANGE_MULT:.6f}"
            assert tuned.value == expected
            checked["ranges"] += 1
        elif orig.value != tuned.value:
            raise AssertionError(
                f"config.cfg unexpected change at [{sec}] {key}: {orig.value} -> {tuned.value}"
            )

    print(
        f"[PASS] clutch-1v3 config.cfg: {len(out_cfg_raw)} bytes (delta=0), "
        f"preserved_aim={checked['preserved_aim']}, bools={checked['bools']}, "
        f"zero_delays={checked['zero_delays']}, timing_scaled={checked['timing_scaled']}, "
        f"angles={checked['angles']}, probs={checked['probs']}, ranges={checked['ranges']}"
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
        angle_updated = 0
        delay_scaled = 0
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
                        expected = float32_roundtrip(orig_rec.get_float(slot) * CLUTCH_RANGE_MULT)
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
                    orig_ang = orig_rec.get_float(slot)
                    expected_ang = (
                        float32_roundtrip(CLUTCH_ANGLE_TARGET)
                        if orig_ang <= CLUTCH_ANGLE_TARGET
                        else orig_ang
                    )
                    actual_ang = tuned_rec.get_float(slot)
                    if not math.isclose(actual_ang, expected_ang, rel_tol=1e-6, abs_tol=1e-6):
                        raise AssertionError(
                            f"{schema.filename}[{idx}] angle mismatch: {actual_ang} != {expected_ang}"
                        )
                    if expected_ang != orig_ang:
                        angle_updated += 1
                elif slot == schema.delay_index:
                    if BinaryRecord.is_valid_positive_float(in_slot):
                        expected_d = float32_roundtrip(
                            orig_rec.get_float(slot) * CLUTCH_DELAY_SCALE
                        )
                        actual_d = tuned_rec.get_float(slot)
                        if not math.isclose(actual_d, expected_d, rel_tol=1e-6, abs_tol=1e-6):
                            raise AssertionError(
                                f"{schema.filename}[{idx}] delayMs mismatch: {actual_d} != {expected_d}"
                            )
                        delay_scaled += 1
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
            f"[PASS] clutch-1v3 {schema.filename}: {len(out_raw)} bytes, records={out_tbl.count}, "
            f"ranges={range_checked}, angles_updated={angle_updated}, delays_scaled={delay_scaled}, "
            f"artifacts_preserved={artifacts_preserved}"
        )

    verify_style_preserved(input_dir, output_dir)


def verify_full_1v3_master_outputs(input_dir: Path, output_dir: Path) -> None:
    in_cfg_path = input_dir / "config.cfg"
    out_cfg_path = output_dir / "config.cfg"
    if not out_cfg_path.is_file():
        raise FileNotFoundError(f"Missing tuned file: {out_cfg_path}")

    in_cfg_raw = in_cfg_path.read_bytes()
    out_cfg_raw = out_cfg_path.read_bytes()
    in_cfg = ConfigDocument.parse(in_cfg_raw)
    out_cfg = ConfigDocument.parse(out_cfg_raw)

    expected_cfg = ConfigDocument.parse(in_cfg_raw)
    expected_cfg.apply_full_1v3_master(preserve_byte_length=True)
    expected_cfg_raw = expected_cfg.serialize()
    if out_cfg_raw != expected_cfg_raw:
        raise AssertionError(
            f"config.cfg full-1v3-master mismatch: {len(out_cfg_raw)} bytes != expected {len(expected_cfg_raw)} bytes"
        )
    if len(out_cfg_raw) != len(in_cfg_raw):
        raise AssertionError(
            f"config.cfg byte length mismatch: {len(out_cfg_raw)} != {len(in_cfg_raw)}"
        )
    if len(in_cfg.entries) != len(out_cfg.entries):
        raise AssertionError(
            f"config.cfg line count changed: {len(in_cfg.entries)} -> {len(out_cfg.entries)}"
        )

    checked = {
        "ranged": 0,
        "anti_parry": 0,
        "bools": 0,
        "zero_delays": 0,
        "timing_scaled": 0,
        "angles": 0,
        "probs": 0,
        "ranges": 0,
        "preserved_utility": 0,
    }
    for idx, (orig, tuned) in enumerate(zip(in_cfg.entries, out_cfg.entries), 1):
        if orig.section != tuned.section or orig.key != tuned.key:
            raise AssertionError(f"config.cfg line {idx} key/section mismatch")
        if orig.key is None:
            if orig.raw_line != tuned.raw_line:
                raise AssertionError(f"config.cfg line {idx} header mismatch")
            continue
        assert orig.value is not None and tuned.value is not None
        sec = orig.section
        key = orig.key

        if sec.isdigit():
            if key in ("aim", "predict"):
                assert tuned.value == "true"
                checked["ranged"] += 1
            elif key == "aim_pos":
                assert tuned.value == MASTER_AIM_HEAD_POS
                checked["ranged"] += 1
            elif key == "aim_distance":
                expected = f"{min(float(orig.value), MASTER_AIM_MAX_DISTANCE):.6f}"
                assert tuned.value == expected
                checked["ranged"] += 1
            elif key in ("smooth_x", "smooth_y"):
                assert tuned.value == MASTER_AIM_SMOOTH_VALUE
                checked["ranged"] += 1
            elif key in ("speed_x", "speed_y"):
                assert tuned.value == MASTER_AIM_SPEED_VALUE
                checked["ranged"] += 1
            elif orig.value != tuned.value:
                raise AssertionError(
                    f"config.cfg unexpected numeric section change at [{sec}] {key}: {orig.value} -> {tuned.value}"
                )
        elif sec == "自瞄":
            if key in ("总开关", "判断技能", "判断远程", "显示范围"):
                assert tuned.value == "true"
                checked["ranged"] += 1
            elif orig.value != tuned.value:
                raise AssertionError(
                    f"config.cfg unexpected [自瞄] change at {key}: {orig.value} -> {tuned.value}"
                )
        elif sec in MASTER_PRESERVED_UTILITY_SECTIONS:
            if orig.value != tuned.value:
                raise AssertionError(
                    f"config.cfg preserved utility section modified at [{sec}] {key}: {orig.value} -> {tuned.value}"
                )
            checked["preserved_utility"] += 1
        elif sec in MASTER_ENABLE_SECTIONS and orig.value in ("true", "false"):
            assert tuned.value == "true"
            if sec == "反振":
                checked["anti_parry"] += 1
            else:
                checked["bools"] += 1
        elif (sec, key) in MASTER_ENABLE_SECTION_KEYS and orig.value in (
            "true",
            "false",
        ):
            assert tuned.value == "true"
            checked["bools"] += 1
        elif sec == "反振" and ("延迟" in key or "时间" in key or "修正" in key):
            assert tuned.value == MASTER_ZERO_SEC
            checked["zero_delays"] += 1
        elif orig.value in ("true", "false") and any(
            kw in key for kw in CLUTCH_ENABLE_BOOL_KEYWORDS
        ):
            assert tuned.value == "true"
            checked["bools"] += 1
        elif sec == "博弈" and key == "最小蓄力时间":
            assert tuned.value == MASTER_MIN_CHARGE_SEC
        elif sec == "博弈" and key == "最大蓄力时间":
            assert tuned.value == MASTER_MAX_CHARGE_SEC
        elif (sec, key) in (
            ("博弈", "CCA延迟"),
            ("振刀", "额外时间_闪避"),
            ("连招", "钩锁时机修正"),
        ):
            assert tuned.value == MASTER_ZERO_SEC
            checked["zero_delays"] += 1
        elif sec == "追击状态" and key == "保留精力":
            assert tuned.value == MASTER_RESERVE_STAMINA
        elif sec == "振刀" and key == "角度限制":
            assert tuned.value == MASTER_PARRY_ANGLE
            checked["angles"] += 1
        elif sec == "多人模式" and key == "检测范围":
            assert tuned.value == MASTER_MULTI_RANGE
            checked["ranges"] += 1
        elif sec == "盲区指针" and key == "检测距离":
            assert tuned.value == MASTER_BLIND_DISTANCE
            checked["ranges"] += 1
        elif sec == "盲区指针" and key == "绘制范围":
            assert tuned.value == MASTER_BLIND_DRAW_RANGE
            checked["ranges"] += 1
        elif ConfigDocument.is_probability_key(key):
            assert tuned.value == "1.000000"
            checked["probs"] += 1
        elif key in CLUTCH_TIMING_KEYS:
            expected = f"{float(orig.value) * MASTER_DELAY_SCALE:.6f}"
            assert tuned.value == expected
            checked["timing_scaled"] += 1
        elif key in CLUTCH_RANGE_KEYS:
            expected = f"{float(orig.value) * MASTER_RANGE_MULT:.6f}"
            assert tuned.value == expected
            checked["ranges"] += 1
        elif orig.value != tuned.value:
            raise AssertionError(
                f"config.cfg unexpected change at [{sec}] {key}: {orig.value} -> {tuned.value}"
            )

    print(
        f"[PASS] full-1v3-master config.cfg: {len(out_cfg_raw)} bytes (delta=0, "
        f"trailing_nl={out_cfg.trailing_newlines}), ranged={checked['ranged']}, "
        f"anti_parry={checked['anti_parry']}, bools={checked['bools']}, "
        f"zero_delays={checked['zero_delays']}, timing_scaled={checked['timing_scaled']}, "
        f"angles={checked['angles']}, probs={checked['probs']}, ranges={checked['ranges']}, "
        f"preserved_utility={checked['preserved_utility']}"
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
        zero_activated = 0
        range_scaled = 0
        angle_updated = 0
        delay_scaled = 0
        artifacts_preserved = 0

        for idx, (orig_rec, tuned_rec) in enumerate(zip(in_tbl.records, out_tbl.records)):
            if orig_rec.raw_name_buf != tuned_rec.raw_name_buf:
                raise AssertionError(
                    f"{schema.filename}[{idx}] UTF-16LE name buffer altered"
                )
            orig_d_slot = orig_rec.get_raw_slot(schema.delay_index)
            orig_d_valid = BinaryRecord.is_valid_positive_float(orig_d_slot)
            orig_d = orig_rec.get_float(schema.delay_index) if orig_d_valid else 0.0

            for slot in range(num_slots):
                in_slot = orig_rec.get_raw_slot(slot)
                out_slot = tuned_rec.get_raw_slot(slot)
                if slot == schema.range_index:
                    if BinaryRecord.is_valid_positive_float(in_slot):
                        expected = float32_roundtrip(orig_rec.get_float(slot) * MASTER_RANGE_MULT)
                        actual = tuned_rec.get_float(slot)
                        if not math.isclose(actual, expected, rel_tol=1e-6, abs_tol=1e-6):
                            raise AssertionError(
                                f"{schema.filename}[{idx}] range mismatch: {actual} != {expected}"
                            )
                        range_scaled += 1
                    elif (
                        schema.filename == "SkillInfos.bin"
                        and orig_rec.get_uint32(slot) == 0
                        and (
                            orig_d > 0.0
                            or "uniqueskill" in orig_rec.name.lower()
                            or "skill" in orig_rec.name.lower()
                        )
                    ):
                        actual = tuned_rec.get_float(slot)
                        if not math.isclose(
                            actual, MASTER_SKILL_ZERO_RANGE_DEFAULT, rel_tol=1e-6, abs_tol=1e-6
                        ):
                            raise AssertionError(
                                f"{schema.filename}[{idx}] zero-range activation mismatch: {actual} != {MASTER_SKILL_ZERO_RANGE_DEFAULT}"
                            )
                        zero_activated += 1
                    elif in_slot != out_slot:
                        raise AssertionError(
                            f"{schema.filename}[{idx}] zero/sentinel range slot changed"
                        )
                elif slot == schema.angle_index:
                    orig_ang = orig_rec.get_float(slot)
                    expected_ang = (
                        float32_roundtrip(MASTER_ANGLE_TARGET)
                        if orig_ang <= MASTER_ANGLE_TARGET
                        else orig_ang
                    )
                    actual_ang = tuned_rec.get_float(slot)
                    if not math.isclose(actual_ang, expected_ang, rel_tol=1e-6, abs_tol=1e-6):
                        raise AssertionError(
                            f"{schema.filename}[{idx}] angle mismatch: {actual_ang} != {expected_ang}"
                        )
                    if expected_ang != orig_ang:
                        angle_updated += 1
                elif slot == schema.delay_index:
                    if BinaryRecord.is_valid_positive_float(in_slot):
                        expected_d = float32_roundtrip(
                            orig_rec.get_float(slot) * MASTER_DELAY_SCALE
                        )
                        actual_d = tuned_rec.get_float(slot)
                        if not math.isclose(actual_d, expected_d, rel_tol=1e-6, abs_tol=1e-6):
                            raise AssertionError(
                                f"{schema.filename}[{idx}] delayMs mismatch: {actual_d} != {expected_d}"
                            )
                        delay_scaled += 1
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
            f"[PASS] full-1v3-master {schema.filename}: {len(out_raw)} bytes, records={out_tbl.count}, "
            f"zero_activated={zero_activated}, ranges_scaled={range_scaled}, "
            f"angles_updated={angle_updated}, delays_scaled={delay_scaled}, "
            f"artifacts_preserved={artifacts_preserved}"
        )

    verify_style_preserved(input_dir, output_dir)


def verify_clean_parry_v2_outputs(input_dir: Path, output_dir: Path) -> None:
    in_cfg_path = input_dir / "config.cfg"
    out_cfg_path = output_dir / "config.cfg"
    if not out_cfg_path.is_file():
        raise FileNotFoundError(f"Missing tuned file: {out_cfg_path}")

    in_cfg_raw = in_cfg_path.read_bytes()
    out_cfg_raw = out_cfg_path.read_bytes()
    in_cfg = ConfigDocument.parse(in_cfg_raw)
    out_cfg = ConfigDocument.parse(out_cfg_raw)

    expected_cfg = ConfigDocument.parse(in_cfg_raw)
    expected_cfg.apply_clean_parry_v2(preserve_byte_length=True)
    expected_cfg_raw = expected_cfg.serialize()
    if out_cfg_raw != expected_cfg_raw:
        raise AssertionError(
            f"config.cfg clean-parry-v2 mismatch: {len(out_cfg_raw)} bytes != expected {len(expected_cfg_raw)} bytes"
        )
    if len(out_cfg_raw) != len(in_cfg_raw):
        raise AssertionError(
            f"config.cfg byte length mismatch: {len(out_cfg_raw)} != {len(in_cfg_raw)}"
        )
    if len(in_cfg.entries) != len(out_cfg.entries):
        raise AssertionError(
            f"config.cfg line count changed: {len(in_cfg.entries)} -> {len(out_cfg.entries)}"
        )

    checked = {
        "preserved_aim": 0,
        "preserved_bools": 0,
        "delays": 0,
        "angles": 0,
        "probs": 0,
        "ranges": 0,
    }
    for idx, (orig, tuned) in enumerate(zip(in_cfg.entries, out_cfg.entries), 1):
        if orig.section != tuned.section or orig.key != tuned.key:
            raise AssertionError(f"config.cfg line {idx} key/section mismatch")
        if orig.key is None:
            if orig.raw_line != tuned.raw_line:
                raise AssertionError(f"config.cfg line {idx} header mismatch")
            continue
        assert orig.value is not None and tuned.value is not None
        sec = orig.section
        key = orig.key

        if sec.isdigit() or sec in CLEAN_PARRY_V2_PRESERVED_SECTIONS:
            if orig.value != tuned.value:
                raise AssertionError(
                    f"config.cfg preserved section modified at [{sec}] {key}: {orig.value} -> {tuned.value}"
                )
            checked["preserved_aim"] += 1
        elif orig.value in ("true", "false"):
            if orig.value != tuned.value:
                raise AssertionError(
                    f"config.cfg boolean modified in clean-parry-v2 at [{sec}] {key}: {orig.value} -> {tuned.value}"
                )
            checked["preserved_bools"] += 1
        elif sec == "博弈" and key == "最小蓄力时间":
            assert tuned.value == CLEAN_PARRY_V2_MIN_CHARGE_SEC
        elif sec == "博弈" and key == "最大蓄力时间":
            assert tuned.value == CLEAN_PARRY_V2_MAX_CHARGE_SEC
        elif sec == "博弈" and key == "CCA延迟":
            assert tuned.value == CLEAN_PARRY_V2_CCA_DELAY_SEC
            checked["delays"] += 1
        elif key in CLEAN_PARRY_V2_TIMING_KEYS:
            expected = f"{float(orig.value) * CLEAN_PARRY_V2_DELAY_SCALE:.6f}"
            assert tuned.value == expected
            checked["delays"] += 1
        elif sec == "振刀" and key == "角度限制":
            assert tuned.value == CLEAN_PARRY_V2_PARRY_ANGLE
            checked["angles"] += 1
        elif sec == "追击状态" and key == "保留精力":
            assert tuned.value == CLEAN_PARRY_V2_RESERVE_STAMINA
        elif ConfigDocument.is_probability_key(key):
            assert tuned.value == "1.000000"
            checked["probs"] += 1
        elif sec == "多人模式" and key == "检测范围":
            assert tuned.value == CLEAN_PARRY_V2_MULTI_RANGE
            checked["ranges"] += 1
        elif (sec, key) in CLEAN_PARRY_V2_MELEE_RANGE_KEYS:
            expected = f"{float(orig.value) * CLEAN_PARRY_V2_RANGE_MULT:.6f}"
            assert tuned.value == expected
            checked["ranges"] += 1
        elif orig.value != tuned.value:
            raise AssertionError(
                f"config.cfg unexpected change at [{sec}] {key}: {orig.value} -> {tuned.value}"
            )

    print(
        f"[PASS] clean-parry-v2 config.cfg: {len(out_cfg_raw)} bytes (delta=0, "
        f"trailing_nl={out_cfg.trailing_newlines}), preserved_aim={checked['preserved_aim']}, "
        f"preserved_bools={checked['preserved_bools']}, delays={checked['delays']}, "
        f"angles={checked['angles']}, probs={checked['probs']}, ranges={checked['ranges']}"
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
            raise AssertionError(
                f"{schema.filename}: count mismatch {in_tbl.count} -> {out_tbl.count}"
            )

        num_slots = (schema.record_stride - schema.str_bytes) // 4
        range_checked = 0
        angle_updated = 0
        delay_scaled = 0
        artifacts_preserved = 0

        for idx, (orig_rec, tuned_rec) in enumerate(
            zip(in_tbl.records, out_tbl.records)
        ):
            if orig_rec.raw_name_buf != tuned_rec.raw_name_buf:
                raise AssertionError(
                    f"{schema.filename}[{idx}] UTF-16LE name buffer altered"
                )
            for slot in range(num_slots):
                in_slot = orig_rec.get_raw_slot(slot)
                out_slot = tuned_rec.get_raw_slot(slot)
                if slot == schema.range_index:
                    if BinaryRecord.is_valid_positive_float(in_slot):
                        expected = float32_roundtrip(
                            orig_rec.get_float(slot) * CLEAN_PARRY_V2_RANGE_MULT
                        )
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
                    orig_ang = orig_rec.get_float(slot)
                    expected_ang = (
                        float32_roundtrip(CLEAN_PARRY_V2_ANGLE_TARGET)
                        if orig_ang <= CLEAN_PARRY_V2_ANGLE_TARGET
                        else orig_ang
                    )
                    actual_ang = tuned_rec.get_float(slot)
                    if not math.isclose(
                        actual_ang, expected_ang, rel_tol=1e-6, abs_tol=1e-6
                    ):
                        raise AssertionError(
                            f"{schema.filename}[{idx}] angle mismatch: {actual_ang} != {expected_ang}"
                        )
                    if expected_ang != orig_ang:
                        angle_updated += 1
                elif slot == schema.delay_index:
                    if BinaryRecord.is_valid_positive_float(in_slot):
                        expected_d = float32_roundtrip(
                            orig_rec.get_float(slot) * CLEAN_PARRY_V2_DELAY_SCALE
                        )
                        actual_d = tuned_rec.get_float(slot)
                        if not math.isclose(
                            actual_d, expected_d, rel_tol=1e-6, abs_tol=1e-6
                        ):
                            raise AssertionError(
                                f"{schema.filename}[{idx}] delayMs mismatch: {actual_d} != {expected_d}"
                            )
                        delay_scaled += 1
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
            f"[PASS] clean-parry-v2 {schema.filename}: {len(out_raw)} bytes, records={out_tbl.count}, "
            f"ranges={range_checked}, angles_updated={angle_updated}, delays_scaled={delay_scaled}, "
            f"artifacts_preserved={artifacts_preserved}"
        )

    verify_style_preserved(input_dir, output_dir)


def verify_parry_promax_vip_outputs(input_dir: Path, output_dir: Path) -> None:
    in_cfg_path = input_dir / "config.cfg"
    out_cfg_path = output_dir / "config.cfg"
    if not out_cfg_path.is_file():
        raise FileNotFoundError(f"Missing tuned file: {out_cfg_path}")

    in_cfg_raw = in_cfg_path.read_bytes()
    out_cfg_raw = out_cfg_path.read_bytes()
    in_cfg = ConfigDocument.parse(in_cfg_raw)
    out_cfg = ConfigDocument.parse(out_cfg_raw)

    expected_cfg = ConfigDocument.parse(in_cfg_raw)
    expected_cfg.apply_parry_promax_vip(preserve_byte_length=True)
    expected_cfg_raw = expected_cfg.serialize()
    if out_cfg_raw != expected_cfg_raw:
        raise AssertionError(
            f"config.cfg parry-promax-vip mismatch: {len(out_cfg_raw)} bytes != expected {len(expected_cfg_raw)} bytes"
        )
    if len(out_cfg_raw) != len(in_cfg_raw):
        raise AssertionError(
            f"config.cfg byte length mismatch: {len(out_cfg_raw)} != {len(in_cfg_raw)}"
        )
    if len(in_cfg.entries) != len(out_cfg.entries):
        raise AssertionError(
            f"config.cfg line count changed: {len(in_cfg.entries)} -> {len(out_cfg.entries)}"
        )

    checked = {
        "preserved_aim": 0,
        "preserved_bools": 0,
        "auto_view": 0,
        "delays": 0,
        "angles": 0,
        "probs": 0,
        "ranges": 0,
    }
    for idx, (orig, tuned) in enumerate(zip(in_cfg.entries, out_cfg.entries), 1):
        if orig.section != tuned.section or orig.key != tuned.key:
            raise AssertionError(f"config.cfg line {idx} key/section mismatch")
        if orig.key is None:
            if orig.raw_line != tuned.raw_line:
                raise AssertionError(f"config.cfg line {idx} header mismatch")
            continue
        assert orig.value is not None and tuned.value is not None
        sec = orig.section
        key = orig.key

        if sec.isdigit() or sec in PROMAX_VIP_PRESERVED_SECTIONS:
            if orig.value != tuned.value:
                raise AssertionError(
                    f"config.cfg preserved section modified at [{sec}] {key}: {orig.value} -> {tuned.value}"
                )
            checked["preserved_aim"] += 1
        elif sec == "振刀" and key == "自动视角":
            assert tuned.value == "true"
            checked["auto_view"] += 1
        elif orig.value in ("true", "false"):
            if orig.value != tuned.value:
                raise AssertionError(
                    f"config.cfg boolean modified in parry-promax-vip at [{sec}] {key}: {orig.value} -> {tuned.value}"
                )
            checked["preserved_bools"] += 1
        elif sec == "博弈" and key == "最小蓄力时间":
            assert tuned.value == PROMAX_VIP_MIN_CHARGE_SEC
        elif sec == "博弈" and key == "最大蓄力时间":
            assert tuned.value == PROMAX_VIP_MAX_CHARGE_SEC
        elif sec == "博弈" and key == "CCA延迟":
            assert tuned.value == PROMAX_VIP_CCA_DELAY_SEC
            checked["delays"] += 1
        elif key == "额外时间_闪避":
            assert tuned.value == PROMAX_VIP_DODGE_EXTRA_SEC
            checked["delays"] += 1
        elif key in PROMAX_VIP_TIMING_KEYS:
            val = float(orig.value)
            expected = (
                f"{max(PROMAX_VIP_TIMING_FLOOR_SEC, val * PROMAX_VIP_TIMING_SCALE):.6f}"
                if val != 0.0
                else "0.000000"
            )
            assert tuned.value == expected
            checked["delays"] += 1
        elif sec == "振刀" and key == "角度限制":
            assert tuned.value == PROMAX_VIP_PARRY_ANGLE
            checked["angles"] += 1
        elif sec == "追击状态" and key == "保留精力":
            assert tuned.value == PROMAX_VIP_RESERVE_STAMINA
        elif ConfigDocument.is_probability_key(key):
            assert tuned.value == "1.000000"
            checked["probs"] += 1
        elif sec == "多人模式" and key == "检测范围":
            assert tuned.value == PROMAX_VIP_MULTI_RANGE
            checked["ranges"] += 1
        elif (sec, key) in PROMAX_VIP_MELEE_RANGE_KEYS:
            expected = f"{float(orig.value) * PROMAX_VIP_RANGE_MULT:.6f}"
            assert tuned.value == expected
            checked["ranges"] += 1
        elif orig.value != tuned.value:
            raise AssertionError(
                f"config.cfg unexpected change at [{sec}] {key}: {orig.value} -> {tuned.value}"
            )

    print(
        f"[PASS] parry-promax-vip config.cfg: {len(out_cfg_raw)} bytes (delta=0, "
        f"trailing_nl={out_cfg.trailing_newlines}), preserved_aim={checked['preserved_aim']}, "
        f"auto_view={checked['auto_view']}, preserved_bools={checked['preserved_bools']}, "
        f"delays={checked['delays']}, angles={checked['angles']}, probs={checked['probs']}, "
        f"ranges={checked['ranges']}"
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
            raise AssertionError(
                f"{schema.filename}: count mismatch {in_tbl.count} -> {out_tbl.count}"
            )

        num_slots = (schema.record_stride - schema.str_bytes) // 4
        range_checked = 0
        angle_updated = 0
        delay_scaled = 0
        windows_checked = 0
        artifacts_preserved = 0

        for idx, (orig_rec, tuned_rec) in enumerate(
            zip(in_tbl.records, out_tbl.records)
        ):
            if orig_rec.raw_name_buf != tuned_rec.raw_name_buf:
                raise AssertionError(
                    f"{schema.filename}[{idx}] UTF-16LE name buffer altered"
                )
            for slot in range(num_slots):
                in_slot = orig_rec.get_raw_slot(slot)
                out_slot = tuned_rec.get_raw_slot(slot)
                if slot == schema.range_index:
                    if BinaryRecord.is_valid_positive_float(in_slot):
                        expected = float32_roundtrip(
                            orig_rec.get_float(slot) * PROMAX_VIP_RANGE_MULT
                        )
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
                    orig_ang = orig_rec.get_float(slot)
                    expected_ang = (
                        float32_roundtrip(PROMAX_VIP_ANGLE_TARGET)
                        if orig_ang <= PROMAX_VIP_ANGLE_TARGET
                        else orig_ang
                    )
                    actual_ang = tuned_rec.get_float(slot)
                    if not math.isclose(
                        actual_ang, expected_ang, rel_tol=1e-6, abs_tol=1e-6
                    ):
                        raise AssertionError(
                            f"{schema.filename}[{idx}] angle mismatch: {actual_ang} != {expected_ang}"
                        )
                    if expected_ang != orig_ang:
                        angle_updated += 1
                elif slot == schema.delay_index:
                    if BinaryRecord.is_valid_positive_float(in_slot):
                        expected_d = float32_roundtrip(
                            max(
                                PROMAX_VIP_DELAY_FLOOR_MS,
                                orig_rec.get_float(slot) * PROMAX_VIP_DELAY_SCALE,
                            )
                        )
                        actual_d = tuned_rec.get_float(slot)
                        if not math.isclose(
                            actual_d, expected_d, rel_tol=1e-6, abs_tol=1e-6
                        ):
                            raise AssertionError(
                                f"{schema.filename}[{idx}] delayMs mismatch: {actual_d} != {expected_d}"
                            )
                        delay_scaled += 1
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
                            max(PROMAX_VIP_WS_MIN, orig_ws - PROMAX_VIP_WS_DELTA)
                        )
                        if orig_ws > PROMAX_VIP_WS_THRESHOLD
                        else orig_ws
                    )
                    actual_ws = tuned_rec.get_float(slot)
                    if not math.isclose(
                        actual_ws, expected_ws, rel_tol=1e-6, abs_tol=1e-6
                    ):
                        raise AssertionError(
                            f"{schema.filename}[{idx}] windowStart mismatch: {actual_ws} != {expected_ws}"
                        )
                    windows_checked += 1
                elif slot == schema.window_end_index:
                    orig_we = orig_rec.get_float(slot)
                    expected_we = float32_roundtrip(orig_we + PROMAX_VIP_WE_DELTA)
                    actual_we = tuned_rec.get_float(slot)
                    if not math.isclose(
                        actual_we, expected_we, rel_tol=1e-6, abs_tol=1e-6
                    ):
                        raise AssertionError(
                            f"{schema.filename}[{idx}] windowEnd mismatch: {actual_we} != {expected_we}"
                        )
                else:
                    if in_slot != out_slot:
                        raise AssertionError(
                            f"{schema.filename}[{idx}] preserved slot {slot} modified"
                        )

        print(
            f"[PASS] parry-promax-vip {schema.filename}: {len(out_raw)} bytes, records={out_tbl.count}, "
            f"ranges={range_checked}, angles_updated={angle_updated}, delays_scaled={delay_scaled}, "
            f"windows={windows_checked}, artifacts_preserved={artifacts_preserved}"
        )

    verify_style_preserved(input_dir, output_dir)


def verify_safe_promax_outputs(input_dir: Path, output_dir: Path) -> None:
    in_cfg_path = input_dir / "config.cfg"
    out_cfg_path = output_dir / "config.cfg"
    if not out_cfg_path.is_file():
        raise FileNotFoundError(f"Missing tuned file: {out_cfg_path}")

    in_cfg_raw = in_cfg_path.read_bytes()
    out_cfg_raw = out_cfg_path.read_bytes()
    in_cfg = ConfigDocument.parse(in_cfg_raw)
    out_cfg = ConfigDocument.parse(out_cfg_raw)

    expected_cfg = ConfigDocument.parse(in_cfg_raw)
    expected_cfg.apply_safe_promax(preserve_byte_length=True)
    expected_cfg_raw = expected_cfg.serialize()
    if out_cfg_raw != expected_cfg_raw:
        raise AssertionError(
            f"config.cfg safe-promax mismatch: {len(out_cfg_raw)} bytes != expected {len(expected_cfg_raw)} bytes"
        )
    if len(out_cfg_raw) != len(in_cfg_raw):
        raise AssertionError(
            f"config.cfg byte length mismatch: {len(out_cfg_raw)} != {len(in_cfg_raw)}"
        )
    if len(in_cfg.entries) != len(out_cfg.entries):
        raise AssertionError(
            f"config.cfg line count changed: {len(in_cfg.entries)} -> {len(out_cfg.entries)}"
        )

    checked = {
        "preserved_aim": 0,
        "preserved_bools": 0,
        "delays": 0,
        "angles": 0,
        "probs": 0,
        "ranges": 0,
    }
    for idx, (orig, tuned) in enumerate(zip(in_cfg.entries, out_cfg.entries), 1):
        if orig.section != tuned.section or orig.key != tuned.key:
            raise AssertionError(f"config.cfg line {idx} key/section mismatch")
        if orig.key is None:
            if orig.raw_line != tuned.raw_line:
                raise AssertionError(f"config.cfg line {idx} header mismatch")
            continue
        assert orig.value is not None and tuned.value is not None
        sec = orig.section
        key = orig.key

        if sec.isdigit() or sec in SAFE_PROMAX_PRESERVED_SECTIONS:
            if orig.value != tuned.value:
                raise AssertionError(
                    f"config.cfg preserved section modified at [{sec}] {key}: {orig.value} -> {tuned.value}"
                )
            checked["preserved_aim"] += 1
        elif orig.value in ("true", "false"):
            if orig.value != tuned.value:
                raise AssertionError(
                    f"config.cfg boolean modified in safe-promax at [{sec}] {key}: {orig.value} -> {tuned.value}"
                )
            checked["preserved_bools"] += 1
        elif sec == "博弈" and key == "最小蓄力时间":
            assert tuned.value == SAFE_PROMAX_MIN_CHARGE_SEC
        elif sec == "博弈" and key == "最大蓄力时间":
            assert tuned.value == SAFE_PROMAX_MAX_CHARGE_SEC
        elif sec == "博弈" and key == "CCA延迟":
            assert tuned.value == SAFE_PROMAX_CCA_DELAY_SEC
            checked["delays"] += 1
        elif key in SAFE_PROMAX_TIMING_KEYS:
            val = float(orig.value)
            expected = (
                f"{max(SAFE_PROMAX_TIMING_FLOOR_SEC, val * SAFE_PROMAX_TIMING_SCALE):.6f}"
                if val != 0.0
                else "0.000000"
            )
            assert tuned.value == expected
            checked["delays"] += 1
        elif sec == "振刀" and key == "角度限制":
            assert tuned.value == SAFE_PROMAX_PARRY_ANGLE
            checked["angles"] += 1
        elif sec == "追击状态" and key == "保留精力":
            assert tuned.value == SAFE_PROMAX_RESERVE_STAMINA
        elif ConfigDocument.is_probability_key(key):
            assert tuned.value == "1.000000"
            checked["probs"] += 1
        elif sec == "多人模式" and key == "检测范围":
            assert tuned.value == SAFE_PROMAX_MULTI_RANGE
            checked["ranges"] += 1
        elif (sec, key) in SAFE_PROMAX_MELEE_RANGE_KEYS:
            expected = f"{float(orig.value) * SAFE_PROMAX_RANGE_MULT:.6f}"
            assert tuned.value == expected
            checked["ranges"] += 1
        elif orig.value != tuned.value:
            raise AssertionError(
                f"config.cfg unexpected change at [{sec}] {key}: {orig.value} -> {tuned.value}"
            )

    print(
        f"[PASS] safe-promax config.cfg: {len(out_cfg_raw)} bytes (delta=0, "
        f"trailing_nl={out_cfg.trailing_newlines}), preserved_aim={checked['preserved_aim']}, "
        f"preserved_bools={checked['preserved_bools']}, delays={checked['delays']}, "
        f"angles={checked['angles']}, probs={checked['probs']}, ranges={checked['ranges']}"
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
            raise AssertionError(
                f"{schema.filename}: count mismatch {in_tbl.count} -> {out_tbl.count}"
            )

        num_slots = (schema.record_stride - schema.str_bytes) // 4
        range_checked = 0
        angle_updated = 0
        delay_scaled = 0
        artifacts_preserved = 0

        for idx, (orig_rec, tuned_rec) in enumerate(
            zip(in_tbl.records, out_tbl.records)
        ):
            if orig_rec.raw_name_buf != tuned_rec.raw_name_buf:
                raise AssertionError(
                    f"{schema.filename}[{idx}] UTF-16LE name buffer altered"
                )
            for slot in range(num_slots):
                in_slot = orig_rec.get_raw_slot(slot)
                out_slot = tuned_rec.get_raw_slot(slot)
                if slot == schema.range_index:
                    if BinaryRecord.is_valid_positive_float(in_slot):
                        expected = float32_roundtrip(
                            orig_rec.get_float(slot) * SAFE_PROMAX_RANGE_MULT
                        )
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
                    orig_ang = orig_rec.get_float(slot)
                    expected_ang = (
                        float32_roundtrip(SAFE_PROMAX_ANGLE_TARGET)
                        if orig_ang <= SAFE_PROMAX_ANGLE_TARGET
                        else orig_ang
                    )
                    actual_ang = tuned_rec.get_float(slot)
                    if not math.isclose(
                        actual_ang, expected_ang, rel_tol=1e-6, abs_tol=1e-6
                    ):
                        raise AssertionError(
                            f"{schema.filename}[{idx}] angle mismatch: {actual_ang} != {expected_ang}"
                        )
                    if expected_ang != orig_ang:
                        angle_updated += 1
                elif slot == schema.delay_index:
                    if BinaryRecord.is_valid_positive_float(in_slot):
                        expected_d = float32_roundtrip(
                            max(
                                SAFE_PROMAX_DELAY_FLOOR_MS,
                                orig_rec.get_float(slot) * SAFE_PROMAX_DELAY_SCALE,
                            )
                        )
                        actual_d = tuned_rec.get_float(slot)
                        if not math.isclose(
                            actual_d, expected_d, rel_tol=1e-6, abs_tol=1e-6
                        ):
                            raise AssertionError(
                                f"{schema.filename}[{idx}] delayMs mismatch: {actual_d} != {expected_d}"
                            )
                        delay_scaled += 1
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
            f"[PASS] safe-promax {schema.filename}: {len(out_raw)} bytes, records={out_tbl.count}, "
            f"ranges={range_checked}, angles_updated={angle_updated}, delays_scaled={delay_scaled}, "
            f"artifacts_preserved={artifacts_preserved}"
        )

    verify_style_preserved(input_dir, output_dir)


def verify_ultra_stable_outputs(input_dir: Path, output_dir: Path) -> None:
    in_cfg_path = input_dir / "config.cfg"
    out_cfg_path = output_dir / "config.cfg"
    if not out_cfg_path.is_file():
        raise FileNotFoundError(f"Missing tuned file: {out_cfg_path}")

    in_cfg_raw = in_cfg_path.read_bytes()
    out_cfg_raw = out_cfg_path.read_bytes()
    in_cfg = ConfigDocument.parse(in_cfg_raw)
    out_cfg = ConfigDocument.parse(out_cfg_raw)

    expected_cfg = ConfigDocument.parse(in_cfg_raw)
    expected_cfg.apply_ultra_stable(preserve_byte_length=True)
    expected_cfg_raw = expected_cfg.serialize()
    if out_cfg_raw != expected_cfg_raw:
        raise AssertionError(
            f"config.cfg ultra-stable mismatch: {len(out_cfg_raw)} bytes != expected {len(expected_cfg_raw)} bytes"
        )
    if len(out_cfg_raw) != len(in_cfg_raw):
        raise AssertionError(
            f"config.cfg byte length mismatch: {len(out_cfg_raw)} != {len(in_cfg_raw)}"
        )
    if len(in_cfg.entries) != len(out_cfg.entries):
        raise AssertionError(
            f"config.cfg line count changed: {len(in_cfg.entries)} -> {len(out_cfg.entries)}"
        )

    checked = {
        "preserved_aim": 0,
        "preserved_bools": 0,
        "delays": 0,
        "angles": 0,
        "probs": 0,
        "ranges": 0,
    }
    for idx, (orig, tuned) in enumerate(zip(in_cfg.entries, out_cfg.entries), 1):
        if orig.section != tuned.section or orig.key != tuned.key:
            raise AssertionError(f"config.cfg line {idx} key/section mismatch")
        if orig.key is None:
            if orig.raw_line != tuned.raw_line:
                raise AssertionError(f"config.cfg line {idx} header mismatch")
            continue
        assert orig.value is not None and tuned.value is not None
        sec = orig.section
        key = orig.key

        if sec.isdigit() or sec in ULTRA_STABLE_PRESERVED_SECTIONS:
            if orig.value != tuned.value:
                raise AssertionError(
                    f"config.cfg preserved section modified at [{sec}] {key}: {orig.value} -> {tuned.value}"
                )
            checked["preserved_aim"] += 1
        elif orig.value in ("true", "false"):
            if orig.value != tuned.value:
                raise AssertionError(
                    f"config.cfg boolean modified in ultra-stable at [{sec}] {key}: {orig.value} -> {tuned.value}"
                )
            checked["preserved_bools"] += 1
        elif sec == "博弈" and key == "最小蓄力时间":
            if tuned.value != ULTRA_STABLE_MIN_CHARGE_SEC:
                raise AssertionError(
                    f"[{sec}] {key} mismatch: {tuned.value} != {ULTRA_STABLE_MIN_CHARGE_SEC}"
                )
        elif sec == "博弈" and key == "最大蓄力时间":
            if tuned.value != ULTRA_STABLE_MAX_CHARGE_SEC:
                raise AssertionError(
                    f"[{sec}] {key} mismatch: {tuned.value} != {ULTRA_STABLE_MAX_CHARGE_SEC}"
                )
        elif sec == "博弈" and key == "CCA延迟":
            if tuned.value != ULTRA_STABLE_CCA_DELAY_SEC:
                raise AssertionError(
                    f"[{sec}] {key} mismatch: {tuned.value} != {ULTRA_STABLE_CCA_DELAY_SEC}"
                )
            checked["delays"] += 1
        elif key in ULTRA_STABLE_TIMING_KEYS:
            val = float(orig.value)
            expected = (
                f"{max(ULTRA_STABLE_TIMING_FLOOR_SEC, val * ULTRA_STABLE_TIMING_SCALE):.6f}"
                if val != 0.0
                else "0.000000"
            )
            if tuned.value != expected:
                raise AssertionError(
                    f"[{sec}] {key} timing mismatch: {tuned.value} != {expected}"
                )
            checked["delays"] += 1
        elif sec == "振刀" and key == "角度限制":
            if tuned.value != ULTRA_STABLE_PARRY_ANGLE:
                raise AssertionError(
                    f"[{sec}] {key} mismatch: {tuned.value} != {ULTRA_STABLE_PARRY_ANGLE}"
                )
            checked["angles"] += 1
        elif sec == "追击状态" and key == "保留精力":
            if tuned.value != ULTRA_STABLE_RESERVE_STAMINA:
                raise AssertionError(
                    f"[{sec}] {key} mismatch: {tuned.value} != {ULTRA_STABLE_RESERVE_STAMINA}"
                )
        elif ConfigDocument.is_probability_key(key):
            if tuned.value != ULTRA_STABLE_PROB_VALUE:
                raise AssertionError(
                    f"[{sec}] {key} prob mismatch: {tuned.value} != {ULTRA_STABLE_PROB_VALUE}"
                )
            checked["probs"] += 1
        elif sec == "多人模式" and key == "检测范围":
            if tuned.value != ULTRA_STABLE_MULTI_RANGE:
                raise AssertionError(
                    f"[{sec}] {key} mismatch: {tuned.value} != {ULTRA_STABLE_MULTI_RANGE}"
                )
            checked["ranges"] += 1
        elif (sec, key) in ULTRA_STABLE_MELEE_RANGE_KEYS:
            expected = f"{float(orig.value) * ULTRA_STABLE_RANGE_MULT:.6f}"
            if tuned.value != expected:
                raise AssertionError(
                    f"[{sec}] {key} range mismatch: {tuned.value} != {expected}"
                )
            checked["ranges"] += 1
        elif orig.value != tuned.value:
            raise AssertionError(
                f"config.cfg unexpected change at [{sec}] {key}: {orig.value} -> {tuned.value}"
            )

    print(
        f"[PASS] ultra-stable config.cfg: {len(out_cfg_raw)} bytes (delta=0, "
        f"trailing_nl={out_cfg.trailing_newlines}), preserved_aim={checked['preserved_aim']}, "
        f"preserved_bools={checked['preserved_bools']}, delays={checked['delays']}, "
        f"angles={checked['angles']}, probs={checked['probs']}, ranges={checked['ranges']}"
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
            raise AssertionError(
                f"{schema.filename}: count mismatch {in_tbl.count} -> {out_tbl.count}"
            )

        num_slots = (schema.record_stride - schema.str_bytes) // 4
        range_checked = 0
        angle_updated = 0
        delay_scaled = 0
        artifacts_preserved = 0

        for idx, (orig_rec, tuned_rec) in enumerate(
            zip(in_tbl.records, out_tbl.records)
        ):
            if orig_rec.raw_name_buf != tuned_rec.raw_name_buf:
                raise AssertionError(
                    f"{schema.filename}[{idx}] UTF-16LE name buffer altered"
                )
            for slot in range(num_slots):
                in_slot = orig_rec.get_raw_slot(slot)
                out_slot = tuned_rec.get_raw_slot(slot)
                if slot == schema.range_index:
                    if BinaryRecord.is_valid_positive_float(in_slot):
                        expected = float32_roundtrip(
                            orig_rec.get_float(slot) * ULTRA_STABLE_RANGE_MULT
                        )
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
                    orig_ang = orig_rec.get_float(slot)
                    expected_ang = (
                        float32_roundtrip(max(orig_ang, ULTRA_STABLE_ANGLE_MIN))
                        if orig_ang <= ULTRA_STABLE_ANGLE_CAP
                        else orig_ang
                    )
                    actual_ang = tuned_rec.get_float(slot)
                    if not math.isclose(
                        actual_ang, expected_ang, rel_tol=1e-6, abs_tol=1e-6
                    ):
                        raise AssertionError(
                            f"{schema.filename}[{idx}] angle mismatch: {actual_ang} != {expected_ang}"
                        )
                    if expected_ang == orig_ang and in_slot != out_slot:
                        raise AssertionError(
                            f"{schema.filename}[{idx}] preserved angle slot modified"
                        )
                    if expected_ang != orig_ang:
                        angle_updated += 1
                elif slot == schema.delay_index:
                    if BinaryRecord.is_valid_positive_float(in_slot):
                        expected_d = float32_roundtrip(
                            max(
                                ULTRA_STABLE_DELAY_FLOOR_MS,
                                orig_rec.get_float(slot) * ULTRA_STABLE_DELAY_SCALE,
                            )
                        )
                        actual_d = tuned_rec.get_float(slot)
                        if not math.isclose(
                            actual_d, expected_d, rel_tol=1e-6, abs_tol=1e-6
                        ):
                            raise AssertionError(
                                f"{schema.filename}[{idx}] delayMs mismatch: {actual_d} != {expected_d}"
                            )
                        delay_scaled += 1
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
            f"[PASS] ultra-stable {schema.filename}: {len(out_raw)} bytes, records={out_tbl.count}, "
            f"ranges={range_checked}, angles_updated={angle_updated}, delays_scaled={delay_scaled}, "
            f"artifacts_preserved={artifacts_preserved}"
        )

    verify_style_preserved(input_dir, output_dir)


def verify_iron_parry_1v3_outputs(input_dir: Path, output_dir: Path) -> None:
    in_cfg_path = input_dir / "config.cfg"
    out_cfg_path = output_dir / "config.cfg"
    if not out_cfg_path.is_file():
        raise FileNotFoundError(f"Missing tuned file: {out_cfg_path}")

    in_cfg_raw = in_cfg_path.read_bytes()
    out_cfg_raw = out_cfg_path.read_bytes()
    in_cfg = ConfigDocument.parse(in_cfg_raw)
    out_cfg = ConfigDocument.parse(out_cfg_raw)

    expected_cfg = ConfigDocument.parse(in_cfg_raw)
    expected_cfg.apply_iron_parry_1v3(preserve_byte_length=True)
    expected_cfg_raw = expected_cfg.serialize()
    if out_cfg_raw != expected_cfg_raw:
        raise AssertionError(
            f"config.cfg iron-parry-1v3 mismatch: {len(out_cfg_raw)} bytes != expected {len(expected_cfg_raw)} bytes"
        )
    if len(out_cfg_raw) != len(in_cfg_raw):
        raise AssertionError(
            f"config.cfg byte length mismatch: {len(out_cfg_raw)} != {len(in_cfg_raw)}"
        )
    if len(in_cfg.entries) != len(out_cfg.entries):
        raise AssertionError(
            f"config.cfg line count changed: {len(in_cfg.entries)} -> {len(out_cfg.entries)}"
        )

    checked = {
        "preserved_aim": 0,
        "dodge_parry_disabled": 0,
        "preserved_bools": 0,
        "delays": 0,
        "angles": 0,
        "probs": 0,
        "ranges": 0,
    }
    for idx, (orig, tuned) in enumerate(zip(in_cfg.entries, out_cfg.entries), 1):
        if orig.section != tuned.section or orig.key != tuned.key:
            raise AssertionError(f"config.cfg line {idx} key/section mismatch")
        if orig.key is None:
            if orig.raw_line != tuned.raw_line:
                raise AssertionError(f"config.cfg line {idx} header mismatch")
            continue
        assert orig.value is not None and tuned.value is not None
        sec = orig.section
        key = orig.key

        if sec.isdigit() or sec in IRON_PARRY_1V3_PRESERVED_SECTIONS:
            if orig.value != tuned.value:
                raise AssertionError(
                    f"config.cfg preserved section modified at [{sec}] {key}: {orig.value} -> {tuned.value}"
                )
            checked["preserved_aim"] += 1
        elif (
            sec in IRON_PARRY_1V3_DODGE_PARRY_SECTIONS
            and orig.value in ("true", "false")
            and any(p in key for p in IRON_PARRY_1V3_DODGE_PARRY_PATTERNS)
        ):
            if tuned.value != "false":
                raise AssertionError(
                    f"[{sec}] {key} should be false in iron-parry-1v3, got {tuned.value}"
                )
            checked["dodge_parry_disabled"] += 1
        elif orig.value in ("true", "false"):
            if orig.value != tuned.value:
                raise AssertionError(
                    f"config.cfg boolean modified in iron-parry-1v3 at [{sec}] {key}: {orig.value} -> {tuned.value}"
                )
            checked["preserved_bools"] += 1
        elif sec == "博弈" and key == "最小蓄力时间":
            if tuned.value != IRON_PARRY_1V3_MIN_CHARGE_SEC:
                raise AssertionError(
                    f"[{sec}] {key} mismatch: {tuned.value} != {IRON_PARRY_1V3_MIN_CHARGE_SEC}"
                )
        elif sec == "博弈" and key == "最大蓄力时间":
            if tuned.value != IRON_PARRY_1V3_MAX_CHARGE_SEC:
                raise AssertionError(
                    f"[{sec}] {key} mismatch: {tuned.value} != {IRON_PARRY_1V3_MAX_CHARGE_SEC}"
                )
        elif sec == "博弈" and key == "CCA延迟":
            if tuned.value != IRON_PARRY_1V3_CCA_DELAY_SEC:
                raise AssertionError(
                    f"[{sec}] {key} mismatch: {tuned.value} != {IRON_PARRY_1V3_CCA_DELAY_SEC}"
                )
            checked["delays"] += 1
        elif key in IRON_PARRY_1V3_TIMING_KEYS:
            val = float(orig.value)
            expected = (
                f"{max(IRON_PARRY_1V3_TIMING_FLOOR_SEC, val * IRON_PARRY_1V3_TIMING_SCALE):.6f}"
                if val != 0.0
                else "0.000000"
            )
            if tuned.value != expected:
                raise AssertionError(
                    f"[{sec}] {key} timing mismatch: {tuned.value} != {expected}"
                )
            checked["delays"] += 1
        elif sec == "振刀" and key == "角度限制":
            if tuned.value != IRON_PARRY_1V3_PARRY_ANGLE:
                raise AssertionError(
                    f"[{sec}] {key} mismatch: {tuned.value} != {IRON_PARRY_1V3_PARRY_ANGLE}"
                )
            checked["angles"] += 1
        elif sec == "追击状态" and key == "保留精力":
            if tuned.value != IRON_PARRY_1V3_RESERVE_STAMINA:
                raise AssertionError(
                    f"[{sec}] {key} mismatch: {tuned.value} != {IRON_PARRY_1V3_RESERVE_STAMINA}"
                )
        elif ConfigDocument.is_probability_key(key):
            if tuned.value != IRON_PARRY_1V3_PROB_VALUE:
                raise AssertionError(
                    f"[{sec}] {key} prob mismatch: {tuned.value} != {IRON_PARRY_1V3_PROB_VALUE}"
                )
            checked["probs"] += 1
        elif sec == "多人模式" and key == "检测范围":
            if tuned.value != IRON_PARRY_1V3_MULTI_RANGE:
                raise AssertionError(
                    f"[{sec}] {key} mismatch: {tuned.value} != {IRON_PARRY_1V3_MULTI_RANGE}"
                )
            checked["ranges"] += 1
        elif (sec, key) in IRON_PARRY_1V3_MELEE_RANGE_KEYS:
            expected = f"{float(orig.value) * IRON_PARRY_1V3_RANGE_MULT:.6f}"
            if tuned.value != expected:
                raise AssertionError(
                    f"[{sec}] {key} range mismatch: {tuned.value} != {expected}"
                )
            checked["ranges"] += 1
        elif orig.value != tuned.value:
            raise AssertionError(
                f"config.cfg unexpected change at [{sec}] {key}: {orig.value} -> {tuned.value}"
            )

    print(
        f"[PASS] iron-parry-1v3 config.cfg: {len(out_cfg_raw)} bytes (delta=0, "
        f"trailing_nl={out_cfg.trailing_newlines}), preserved_aim={checked['preserved_aim']}, "
        f"dodge_parry_disabled={checked['dodge_parry_disabled']}, "
        f"preserved_bools={checked['preserved_bools']}, delays={checked['delays']}, "
        f"angles={checked['angles']}, probs={checked['probs']}, ranges={checked['ranges']}"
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
            raise AssertionError(
                f"{schema.filename}: count mismatch {in_tbl.count} -> {out_tbl.count}"
            )

        num_slots = (schema.record_stride - schema.str_bytes) // 4
        range_checked = 0
        angle_updated = 0
        delay_scaled = 0
        artifacts_preserved = 0

        for idx, (orig_rec, tuned_rec) in enumerate(
            zip(in_tbl.records, out_tbl.records)
        ):
            if orig_rec.raw_name_buf != tuned_rec.raw_name_buf:
                raise AssertionError(
                    f"{schema.filename}[{idx}] UTF-16LE name buffer altered"
                )
            for slot in range(num_slots):
                in_slot = orig_rec.get_raw_slot(slot)
                out_slot = tuned_rec.get_raw_slot(slot)
                if slot == schema.range_index:
                    if BinaryRecord.is_valid_positive_float(in_slot):
                        expected = float32_roundtrip(
                            orig_rec.get_float(slot) * IRON_PARRY_1V3_RANGE_MULT
                        )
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
                    orig_ang = orig_rec.get_float(slot)
                    expected_ang = (
                        float32_roundtrip(IRON_PARRY_1V3_ANGLE_TARGET)
                        if orig_ang <= IRON_PARRY_1V3_ANGLE_TARGET
                        else orig_ang
                    )
                    actual_ang = tuned_rec.get_float(slot)
                    if not math.isclose(
                        actual_ang, expected_ang, rel_tol=1e-6, abs_tol=1e-6
                    ):
                        raise AssertionError(
                            f"{schema.filename}[{idx}] angle mismatch: {actual_ang} != {expected_ang}"
                        )
                    if expected_ang == orig_ang and in_slot != out_slot:
                        raise AssertionError(
                            f"{schema.filename}[{idx}] preserved angle slot modified"
                        )
                    if expected_ang != orig_ang:
                        angle_updated += 1
                elif slot == schema.delay_index:
                    if BinaryRecord.is_valid_positive_float(in_slot):
                        expected_d = float32_roundtrip(
                            max(
                                IRON_PARRY_1V3_DELAY_FLOOR_MS,
                                orig_rec.get_float(slot) * IRON_PARRY_1V3_DELAY_SCALE,
                            )
                        )
                        actual_d = tuned_rec.get_float(slot)
                        if not math.isclose(
                            actual_d, expected_d, rel_tol=1e-6, abs_tol=1e-6
                        ):
                            raise AssertionError(
                                f"{schema.filename}[{idx}] delayMs mismatch: {actual_d} != {expected_d}"
                            )
                        delay_scaled += 1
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
            f"[PASS] iron-parry-1v3 {schema.filename}: {len(out_raw)} bytes, records={out_tbl.count}, "
            f"ranges={range_checked}, angles_updated={angle_updated}, delays_scaled={delay_scaled}, "
            f"artifacts_preserved={artifacts_preserved}"
        )

    verify_style_preserved(input_dir, output_dir)


def verify_idris_full_loop_v4_outputs(input_dir: Path, output_dir: Path) -> None:
    in_cfg_path = input_dir / "config.cfg"
    out_cfg_path = output_dir / "config.cfg"
    if not out_cfg_path.is_file():
        raise FileNotFoundError(f"Missing tuned file: {out_cfg_path}")

    in_cfg_raw = in_cfg_path.read_bytes()
    out_cfg_raw = out_cfg_path.read_bytes()
    in_cfg = ConfigDocument.parse(in_cfg_raw)
    out_cfg = ConfigDocument.parse(out_cfg_raw)

    expected_cfg = ConfigDocument.parse(in_cfg_raw)
    expected_cfg.apply_idris_full_loop_v4(preserve_byte_length=True)
    expected_cfg_raw = expected_cfg.serialize()
    if out_cfg_raw != expected_cfg_raw:
        raise AssertionError(
            f"config.cfg idris-full-loop-v4 mismatch: {len(out_cfg_raw)} bytes != expected {len(expected_cfg_raw)} bytes"
        )
    if len(out_cfg_raw) != len(in_cfg_raw):
        raise AssertionError(
            f"config.cfg byte length mismatch: {len(out_cfg_raw)} != {len(in_cfg_raw)}"
        )
    if len(in_cfg.entries) != len(out_cfg.entries):
        raise AssertionError(
            f"config.cfg line count changed: {len(in_cfg.entries)} -> {len(out_cfg.entries)}"
        )

    print(
        f"[PASS] idris-full-loop-v4 config.cfg: {len(out_cfg_raw)} bytes "
        f"(delta=0, trailing_nl={out_cfg.trailing_newlines})"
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
            raise AssertionError(
                f"{schema.filename}: count mismatch {in_tbl.count} -> {out_tbl.count}"
            )

        num_slots = (schema.record_stride - schema.str_bytes) // 4
        is_learned = schema.filename == "learned.bin"
        range_checked = 0
        angle_updated = 0
        delay_scaled = 0
        artifacts_preserved = 0

        for idx, (orig_rec, tuned_rec) in enumerate(
            zip(in_tbl.records, out_tbl.records)
        ):
            if orig_rec.raw_name_buf != tuned_rec.raw_name_buf:
                raise AssertionError(
                    f"{schema.filename}[{idx}] UTF-16LE name buffer altered"
                )
            for slot in range(num_slots):
                in_slot = orig_rec.get_raw_slot(slot)
                out_slot = tuned_rec.get_raw_slot(slot)
                if slot == schema.range_index:
                    if BinaryRecord.is_valid_positive_float(in_slot):
                        orig_r = orig_rec.get_float(slot)
                        if is_learned:
                            expected_r = orig_r * IDRIS_V4_LEARNED_RANGE_MULT
                        elif (
                            any(p in orig_rec.name.lower() for p in IDRIS_V4_SOULJADE_PATTERNS)
                            or orig_r >= 7.5
                        ):
                            expected_r = min(
                                IDRIS_V4_SKILL_COMBO_SOULJADE_CAP,
                                orig_r * IDRIS_V4_SKILL_COMBO_SOULJADE_MULT,
                            )
                        else:
                            expected_r = orig_r * IDRIS_V4_SKILL_COMBO_BASE_MULT
                        expected = float32_roundtrip(expected_r)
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
                    orig_ang = orig_rec.get_float(slot)
                    expected_ang = (
                        float32_roundtrip(IDRIS_V4_ANGLE_TARGET)
                        if orig_ang <= IDRIS_V4_ANGLE_TARGET
                        else orig_ang
                    )
                    actual_ang = tuned_rec.get_float(slot)
                    if not math.isclose(
                        actual_ang, expected_ang, rel_tol=1e-6, abs_tol=1e-6
                    ):
                        raise AssertionError(
                            f"{schema.filename}[{idx}] angle mismatch: {actual_ang} != {expected_ang}"
                        )
                    if expected_ang != orig_ang:
                        angle_updated += 1
                elif slot == schema.delay_index:
                    if BinaryRecord.is_valid_positive_float(in_slot):
                        expected_d = float32_roundtrip(
                            max(
                                IDRIS_V4_DELAY_FLOOR_MS,
                                orig_rec.get_float(slot) * IDRIS_V4_DELAY_SCALE,
                            )
                        )
                        actual_d = tuned_rec.get_float(slot)
                        if not math.isclose(
                            actual_d, expected_d, rel_tol=1e-6, abs_tol=1e-6
                        ):
                            raise AssertionError(
                                f"{schema.filename}[{idx}] delayMs mismatch: {actual_d} != {expected_d}"
                            )
                        delay_scaled += 1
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
            f"[PASS] idris-full-loop-v4 {schema.filename}: {len(out_raw)} bytes, records={out_tbl.count}, "
            f"ranges={range_checked}, angles_updated={angle_updated}, delays_scaled={delay_scaled}, "
            f"artifacts_preserved={artifacts_preserved}"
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
        br_cnt, ba_cnt, bd_cnt, bw_cnt = table.apply_preset(SUPER_BINARY_PRESET)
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


def generate_beast_ranged_output(input_dir: Path, output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)

    cfg_raw = (input_dir / "config.cfg").read_bytes()
    cfg_doc = ConfigDocument.parse(cfg_raw)
    stats = cfg_doc.apply_beast_ranged(preserve_byte_length=True)
    cfg_out = cfg_doc.serialize()
    (output_dir / "config.cfg").write_bytes(cfg_out)
    print(
        f"[WRITE] {output_dir / 'config.cfg'} (beast-ranged): {len(cfg_out)} bytes "
        f"(delays_zeroed={stats['delays_zeroed']}, angles={stats['angles']}, probs={stats['probs']}, "
        f"ranges={stats['ranges']}, aim_pos={stats['aim_pos']}, smooth={stats['smooth']}, speed={stats['speed']})"
    )

    for schema in BINARY_SCHEMAS:
        raw = (input_dir / schema.filename).read_bytes()
        table = BinaryTable.parse(raw, schema)
        br_cnt, ba_cnt, bd_cnt, bw_cnt = table.apply_preset(BEAST_RANGED_BINARY_PRESET)
        out_bytes = table.serialize()
        (output_dir / schema.filename).write_bytes(out_bytes)
        print(
            f"[WRITE] {output_dir / schema.filename} (beast-ranged): {len(out_bytes)} bytes "
            f"(records={table.count}, ranges={br_cnt}, angles={ba_cnt}, "
            f"delays_zeroed={bd_cnt}, windows={bw_cnt})"
        )

    style_raw = (input_dir / "Style.bin").read_bytes()
    style_tbl = StyleTable.parse(style_raw)
    style_out = style_tbl.serialize()
    (output_dir / "Style.bin").write_bytes(style_out)
    print(
        f"[WRITE] {output_dir / 'Style.bin'} (beast-ranged): {len(style_out)} bytes "
        f"(rgba_vectors={len(style_tbl.colors)}, preserved=True)"
    )


def generate_balanced_combat_output(input_dir: Path, output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)

    cfg_raw = (input_dir / "config.cfg").read_bytes()
    cfg_doc = ConfigDocument.parse(cfg_raw)
    stats = cfg_doc.apply_balanced_combat()
    cfg_out = cfg_doc.serialize()
    (output_dir / "config.cfg").write_bytes(cfg_out)
    print(
        f"[WRITE] {output_dir / 'config.cfg'} (balanced-combat): {len(cfg_out)} bytes "
        f"(preserved_aim={stats['preserved_aim']}, delays_scaled={stats['delays_scaled']}, "
        f"cca_delay={stats['cca_delay']}, angles={stats['angles']}, probs={stats['probs']}, "
        f"ranges={stats['ranges']})"
    )

    for schema in BINARY_SCHEMAS:
        raw = (input_dir / schema.filename).read_bytes()
        table = BinaryTable.parse(raw, schema)
        br_cnt, ba_cnt, bd_cnt = table.apply_balanced_combat()
        out_bytes = table.serialize()
        (output_dir / schema.filename).write_bytes(out_bytes)
        print(
            f"[WRITE] {output_dir / schema.filename} (balanced-combat): {len(out_bytes)} bytes "
            f"(records={table.count}, ranges={br_cnt}, angles_clamped={ba_cnt}, "
            f"delays_scaled={bd_cnt})"
        )

    style_raw = (input_dir / "Style.bin").read_bytes()
    style_tbl = StyleTable.parse(style_raw)
    style_out = style_tbl.serialize()
    (output_dir / "Style.bin").write_bytes(style_out)
    print(
        f"[WRITE] {output_dir / 'Style.bin'} (balanced-combat): {len(style_out)} bytes "
        f"(rgba_vectors={len(style_tbl.colors)}, preserved=True)"
    )


def generate_clutch_1v3_output(input_dir: Path, output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)

    cfg_raw = (input_dir / "config.cfg").read_bytes()
    cfg_doc = ConfigDocument.parse(cfg_raw)
    stats = cfg_doc.apply_clutch_1v3()
    cfg_out = cfg_doc.serialize()
    (output_dir / "config.cfg").write_bytes(cfg_out)
    print(
        f"[WRITE] {output_dir / 'config.cfg'} (clutch-1v3): {len(cfg_out)} bytes "
        f"(preserved_aim={stats['preserved_sections']}, bools_matched={stats['bools_matched']}, "
        f"bools_enabled={stats['bools_enabled']}, zero_delays={stats['zero_delays']}, "
        f"timing_scaled={stats['timing_scaled']}, parry_angle={stats['parry_angle']}, "
        f"probs={stats['probabilities']}, multi_range={stats['multi_range']}, "
        f"ranges_scaled={stats['ranges_scaled']})"
    )

    for schema in BINARY_SCHEMAS:
        raw = (input_dir / schema.filename).read_bytes()
        table = BinaryTable.parse(raw, schema)
        cr_cnt, ca_cnt, cd_cnt = table.apply_clutch_1v3()
        out_bytes = table.serialize()
        (output_dir / schema.filename).write_bytes(out_bytes)
        print(
            f"[WRITE] {output_dir / schema.filename} (clutch-1v3): {len(out_bytes)} bytes "
            f"(records={table.count}, ranges={cr_cnt}, angles_updated={ca_cnt}, "
            f"delays_scaled={cd_cnt})"
        )

    style_raw = (input_dir / "Style.bin").read_bytes()
    style_tbl = StyleTable.parse(style_raw)
    style_out = style_tbl.serialize()
    (output_dir / "Style.bin").write_bytes(style_out)
    print(
        f"[WRITE] {output_dir / 'Style.bin'} (clutch-1v3): {len(style_out)} bytes "
        f"(rgba_vectors={len(style_tbl.colors)}, preserved=True)"
    )


def generate_full_1v3_master_output(input_dir: Path, output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)

    cfg_raw = (input_dir / "config.cfg").read_bytes()
    cfg_doc = ConfigDocument.parse(cfg_raw)
    stats = cfg_doc.apply_full_1v3_master(preserve_byte_length=True)
    cfg_out = cfg_doc.serialize()
    (output_dir / "config.cfg").write_bytes(cfg_out)
    print(
        f"[WRITE] {output_dir / 'config.cfg'} (full-1v3-master): {len(cfg_out)} bytes "
        f"(anti_parry_bools={stats['anti_parry_bools']}, section_bools={stats['section_bools']}, "
        f"aim_pos={stats['aim_pos']}, aim_distance={stats['aim_distance']}, "
        f"zero_delays={stats['zero_delays']}, timing_scaled={stats['timing_scaled']}, "
        f"parry_angle={stats['parry_angle']}, probs={stats['probabilities']}, "
        f"multi_range={stats['multi_range']}, blind_ranges={stats['blind_ranges']}, "
        f"ranges_scaled={stats['ranges_scaled']})"
    )

    for schema in BINARY_SCHEMAS:
        raw = (input_dir / schema.filename).read_bytes()
        table = BinaryTable.parse(raw, schema)
        z_cnt, r_cnt, a_cnt, d_cnt = table.apply_full_1v3_master()
        out_bytes = table.serialize()
        (output_dir / schema.filename).write_bytes(out_bytes)
        print(
            f"[WRITE] {output_dir / schema.filename} (full-1v3-master): {len(out_bytes)} bytes "
            f"(records={table.count}, zero_activated={z_cnt}, ranges_scaled={r_cnt}, "
            f"angles_updated={a_cnt}, delays_scaled={d_cnt})"
        )

    style_raw = (input_dir / "Style.bin").read_bytes()
    style_tbl = StyleTable.parse(style_raw)
    style_out = style_tbl.serialize()
    (output_dir / "Style.bin").write_bytes(style_out)
    print(
        f"[WRITE] {output_dir / 'Style.bin'} (full-1v3-master): {len(style_out)} bytes "
        f"(rgba_vectors={len(style_tbl.colors)}, preserved=True)"
    )


def generate_clean_parry_v2_output(input_dir: Path, output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)

    cfg_raw = (input_dir / "config.cfg").read_bytes()
    cfg_doc = ConfigDocument.parse(cfg_raw)
    stats = cfg_doc.apply_clean_parry_v2(preserve_byte_length=True)
    cfg_out = cfg_doc.serialize()
    (output_dir / "config.cfg").write_bytes(cfg_out)
    print(
        f"[WRITE] {output_dir / 'config.cfg'} (clean-parry-v2): {len(cfg_out)} bytes "
        f"(preserved_aim={stats['preserved_aim']}, delays_scaled={stats['delays_scaled']}, "
        f"cca_delay={stats['cca_delay']}, angles={stats['angles']}, probs={stats['probs']}, "
        f"multi_range={stats['multi_range']}, ranges={stats['ranges']})"
    )

    for schema in BINARY_SCHEMAS:
        raw = (input_dir / schema.filename).read_bytes()
        table = BinaryTable.parse(raw, schema)
        r_cnt, a_cnt, d_cnt = table.apply_clean_parry_v2()
        out_bytes = table.serialize()
        (output_dir / schema.filename).write_bytes(out_bytes)
        print(
            f"[WRITE] {output_dir / schema.filename} (clean-parry-v2): {len(out_bytes)} bytes "
            f"(records={table.count}, ranges={r_cnt}, angles_updated={a_cnt}, "
            f"delays_scaled={d_cnt})"
        )

    style_raw = (input_dir / "Style.bin").read_bytes()
    style_tbl = StyleTable.parse(style_raw)
    style_out = style_tbl.serialize()
    (output_dir / "Style.bin").write_bytes(style_out)
    print(
        f"[WRITE] {output_dir / 'Style.bin'} (clean-parry-v2): {len(style_out)} bytes "
        f"(rgba_vectors={len(style_tbl.colors)}, preserved=True)"
    )


def generate_parry_promax_vip_output(input_dir: Path, output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)

    cfg_raw = (input_dir / "config.cfg").read_bytes()
    cfg_doc = ConfigDocument.parse(cfg_raw)
    stats = cfg_doc.apply_parry_promax_vip(preserve_byte_length=True)
    cfg_out = cfg_doc.serialize()
    (output_dir / "config.cfg").write_bytes(cfg_out)
    print(
        f"[WRITE] {output_dir / 'config.cfg'} (parry-promax-vip): {len(cfg_out)} bytes "
        f"(preserved_aim={stats['preserved_aim']}, auto_view={stats['auto_view']}, "
        f"timing_scaled={stats['timing_scaled']}, dodge_extra={stats['dodge_extra']}, "
        f"cca_delay={stats['cca_delay']}, angles={stats['angles']}, probs={stats['probs']}, "
        f"multi_range={stats['multi_range']}, ranges={stats['ranges']})"
    )

    for schema in BINARY_SCHEMAS:
        raw = (input_dir / schema.filename).read_bytes()
        table = BinaryTable.parse(raw, schema)
        r_cnt, a_cnt, d_cnt, w_cnt = table.apply_parry_promax_vip()
        out_bytes = table.serialize()
        (output_dir / schema.filename).write_bytes(out_bytes)
        print(
            f"[WRITE] {output_dir / schema.filename} (parry-promax-vip): {len(out_bytes)} bytes "
            f"(records={table.count}, ranges={r_cnt}, angles_updated={a_cnt}, "
            f"delays_scaled={d_cnt}, windows={w_cnt})"
        )

    style_raw = (input_dir / "Style.bin").read_bytes()
    style_tbl = StyleTable.parse(style_raw)
    style_out = style_tbl.serialize()
    (output_dir / "Style.bin").write_bytes(style_out)
    print(
        f"[WRITE] {output_dir / 'Style.bin'} (parry-promax-vip): {len(style_out)} bytes "
        f"(rgba_vectors={len(style_tbl.colors)}, preserved=True)"
    )


def generate_safe_promax_output(input_dir: Path, output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)

    cfg_raw = (input_dir / "config.cfg").read_bytes()
    cfg_doc = ConfigDocument.parse(cfg_raw)
    stats = cfg_doc.apply_safe_promax(preserve_byte_length=True)
    cfg_out = cfg_doc.serialize()
    (output_dir / "config.cfg").write_bytes(cfg_out)
    print(
        f"[WRITE] {output_dir / 'config.cfg'} (safe-promax): {len(cfg_out)} bytes "
        f"(preserved_aim={stats['preserved_aim']}, timing_scaled={stats['timing_scaled']}, "
        f"cca_delay={stats['cca_delay']}, angles={stats['angles']}, probs={stats['probs']}, "
        f"multi_range={stats['multi_range']}, ranges={stats['ranges']})"
    )

    for schema in BINARY_SCHEMAS:
        raw = (input_dir / schema.filename).read_bytes()
        table = BinaryTable.parse(raw, schema)
        r_cnt, a_cnt, d_cnt = table.apply_safe_promax()
        out_bytes = table.serialize()
        (output_dir / schema.filename).write_bytes(out_bytes)
        print(
            f"[WRITE] {output_dir / schema.filename} (safe-promax): {len(out_bytes)} bytes "
            f"(records={table.count}, ranges={r_cnt}, angles_updated={a_cnt}, "
            f"delays_scaled={d_cnt})"
        )

    style_raw = (input_dir / "Style.bin").read_bytes()
    style_tbl = StyleTable.parse(style_raw)
    style_out = style_tbl.serialize()
    (output_dir / "Style.bin").write_bytes(style_out)
    print(
        f"[WRITE] {output_dir / 'Style.bin'} (safe-promax): {len(style_out)} bytes "
        f"(rgba_vectors={len(style_tbl.colors)}, preserved=True)"
    )


def generate_ultra_stable_output(input_dir: Path, output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)

    cfg_raw = (input_dir / "config.cfg").read_bytes()
    cfg_doc = ConfigDocument.parse(cfg_raw)
    stats = cfg_doc.apply_ultra_stable(preserve_byte_length=True)
    cfg_out = cfg_doc.serialize()
    (output_dir / "config.cfg").write_bytes(cfg_out)
    print(
        f"[WRITE] {output_dir / 'config.cfg'} (ultra-stable): {len(cfg_out)} bytes "
        f"(preserved_aim={stats['preserved_aim']}, timing_scaled={stats['timing_scaled']}, "
        f"cca_delay={stats['cca_delay']}, angles={stats['angles']}, probs={stats['probs']}, "
        f"multi_range={stats['multi_range']}, ranges={stats['ranges']})"
    )

    for schema in BINARY_SCHEMAS:
        raw = (input_dir / schema.filename).read_bytes()
        table = BinaryTable.parse(raw, schema)
        r_cnt, a_cnt, d_cnt = table.apply_ultra_stable()
        out_bytes = table.serialize()
        (output_dir / schema.filename).write_bytes(out_bytes)
        print(
            f"[WRITE] {output_dir / schema.filename} (ultra-stable): {len(out_bytes)} bytes "
            f"(records={table.count}, ranges={r_cnt}, angles_updated={a_cnt}, "
            f"delays_scaled={d_cnt})"
        )

    style_raw = (input_dir / "Style.bin").read_bytes()
    style_tbl = StyleTable.parse(style_raw)
    style_out = style_tbl.serialize()
    (output_dir / "Style.bin").write_bytes(style_out)
    print(
        f"[WRITE] {output_dir / 'Style.bin'} (ultra-stable): {len(style_out)} bytes "
        f"(rgba_vectors={len(style_tbl.colors)}, preserved=True)"
    )


def generate_iron_parry_1v3_output(input_dir: Path, output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)

    cfg_raw = (input_dir / "config.cfg").read_bytes()
    cfg_doc = ConfigDocument.parse(cfg_raw)
    stats = cfg_doc.apply_iron_parry_1v3(preserve_byte_length=True)
    cfg_out = cfg_doc.serialize()
    (output_dir / "config.cfg").write_bytes(cfg_out)
    print(
        f"[WRITE] {output_dir / 'config.cfg'} (iron-parry-1v3): {len(cfg_out)} bytes "
        f"(preserved_aim={stats['preserved_aim']}, dodge_parry_disabled={stats['dodge_parry_disabled']}, "
        f"timing_scaled={stats['timing_scaled']}, cca_delay={stats['cca_delay']}, "
        f"angles={stats['angles']}, probs={stats['probs']}, multi_range={stats['multi_range']}, "
        f"ranges={stats['ranges']})"
    )

    for schema in BINARY_SCHEMAS:
        raw = (input_dir / schema.filename).read_bytes()
        table = BinaryTable.parse(raw, schema)
        r_cnt, a_cnt, d_cnt = table.apply_iron_parry_1v3()
        out_bytes = table.serialize()
        (output_dir / schema.filename).write_bytes(out_bytes)
        print(
            f"[WRITE] {output_dir / schema.filename} (iron-parry-1v3): {len(out_bytes)} bytes "
            f"(records={table.count}, ranges={r_cnt}, angles_updated={a_cnt}, "
            f"delays_scaled={d_cnt})"
        )

    style_raw = (input_dir / "Style.bin").read_bytes()
    style_tbl = StyleTable.parse(style_raw)
    style_out = style_tbl.serialize()
    (output_dir / "Style.bin").write_bytes(style_out)
    print(
        f"[WRITE] {output_dir / 'Style.bin'} (iron-parry-1v3): {len(style_out)} bytes "
        f"(rgba_vectors={len(style_tbl.colors)}, preserved=True)"
    )


def generate_idris_full_loop_v4_output(input_dir: Path, output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)

    cfg_raw = (input_dir / "config.cfg").read_bytes()
    cfg_doc = ConfigDocument.parse(cfg_raw)
    stats = cfg_doc.apply_idris_full_loop_v4(preserve_byte_length=True)
    cfg_out = cfg_doc.serialize()
    (output_dir / "config.cfg").write_bytes(cfg_out)
    print(
        f"[WRITE] {output_dir / 'config.cfg'} (idris-full-loop-v4): {len(cfg_out)} bytes "
        f"(ranged_tuned={stats['ranged_tuned']}, bools_enabled={stats['bools_enabled']}, "
        f"bools_disabled={stats['bools_disabled']}, timing_scaled={stats['timing_scaled']}, "
        f"anti_bait={stats['anti_bait']}, weapon_ranges={stats['weapon_ranges']})"
    )

    for schema in BINARY_SCHEMAS:
        raw = (input_dir / schema.filename).read_bytes()
        table = BinaryTable.parse(raw, schema)
        r_cnt, a_cnt, d_cnt = table.apply_idris_full_loop_v4()
        out_bytes = table.serialize()
        (output_dir / schema.filename).write_bytes(out_bytes)
        print(
            f"[WRITE] {output_dir / schema.filename} (idris-full-loop-v4): {len(out_bytes)} bytes "
            f"(records={table.count}, ranges={r_cnt}, angles_updated={a_cnt}, "
            f"delays_scaled={d_cnt})"
        )

    style_raw = (input_dir / "Style.bin").read_bytes()
    style_tbl = StyleTable.parse(style_raw)
    style_out = style_tbl.serialize()
    (output_dir / "Style.bin").write_bytes(style_out)
    print(
        f"[WRITE] {output_dir / 'Style.bin'} (idris-full-loop-v4): {len(style_out)} bytes "
        f"(rgba_vectors={len(style_tbl.colors)}, preserved=True)"
    )


def detect_preset_mode(input_dir: Path, output_dir: Path) -> str:
    in_cfg_path = input_dir / "config.cfg"
    out_cfg_path = output_dir / "config.cfg"
    if not in_cfg_path.is_file() or not out_cfg_path.is_file():
        return "standard"

    in_cfg_raw = in_cfg_path.read_bytes()
    out_cfg_raw = out_cfg_path.read_bytes()

    idris_v4_cfg = ConfigDocument.parse(in_cfg_raw)
    idris_v4_cfg.apply_idris_full_loop_v4(preserve_byte_length=True)
    if out_cfg_raw == idris_v4_cfg.serialize():
        return "idris-full-loop-v4"

    iron_parry_cfg = ConfigDocument.parse(in_cfg_raw)
    iron_parry_cfg.apply_iron_parry_1v3(preserve_byte_length=True)
    if out_cfg_raw == iron_parry_cfg.serialize():
        return "iron-parry-1v3"

    ultra_stable_cfg = ConfigDocument.parse(in_cfg_raw)
    ultra_stable_cfg.apply_ultra_stable(preserve_byte_length=True)
    if out_cfg_raw == ultra_stable_cfg.serialize():
        return "ultra-stable"

    safe_promax_cfg = ConfigDocument.parse(in_cfg_raw)
    safe_promax_cfg.apply_safe_promax(preserve_byte_length=True)
    if out_cfg_raw == safe_promax_cfg.serialize():
        return "safe-promax"

    promax_cfg = ConfigDocument.parse(in_cfg_raw)
    promax_cfg.apply_parry_promax_vip(preserve_byte_length=True)
    if out_cfg_raw == promax_cfg.serialize():
        return "parry-promax-vip"

    clean_v2_cfg = ConfigDocument.parse(in_cfg_raw)
    clean_v2_cfg.apply_clean_parry_v2(preserve_byte_length=True)
    if out_cfg_raw == clean_v2_cfg.serialize():
        return "clean-parry-v2"

    master_cfg = ConfigDocument.parse(in_cfg_raw)
    master_cfg.apply_full_1v3_master(preserve_byte_length=True)
    if out_cfg_raw == master_cfg.serialize():
        return "full-1v3-master"

    clutch_cfg = ConfigDocument.parse(in_cfg_raw)
    clutch_cfg.apply_clutch_1v3()
    if out_cfg_raw == clutch_cfg.serialize():
        return "clutch-1v3"

    balanced_cfg = ConfigDocument.parse(in_cfg_raw)
    balanced_cfg.apply_balanced_combat()
    if out_cfg_raw == balanced_cfg.serialize():
        return "balanced-combat"

    beast_cfg = ConfigDocument.parse(in_cfg_raw)
    beast_cfg.apply_beast_ranged(preserve_byte_length=True)
    if out_cfg_raw == beast_cfg.serialize():
        return "beast-ranged"

    super_cfg = ConfigDocument.parse(in_cfg_raw)
    super_cfg.apply_super_preset()
    if out_cfg_raw == super_cfg.serialize():
        return "super-preset"

    return "standard"


def run_boost_all(output_dir: Path) -> None:
    import ctypes
    import os
    import time

    print("=== Idris All-in-One Python Win32 Booster (--boost-all) ===")
    if sys.platform != "win32":
        print("[INFO] Non-Windows OS detected; Win32 cache/DNS/timer/priority APIs are Windows-only.")
        bundle_dir = output_dir if output_dir.is_dir() else Path.cwd()
        req = ("config.cfg", "SkillInfos.bin", "ComboInfos.bin", "learned.bin", "Style.bin")
        present = sum(1 for name in req if (bundle_dir / name).is_file())
        print(f"[INFO] Bundle {bundle_dir}: {present}/{len(req)} config files present.")
        return

    local_app = os.environ.get("LOCALAPPDATA", "")
    temp_dir = os.environ.get("TEMP", "")
    removed = 0
    freed = 0
    targets = []
    if local_app:
        base = Path(local_app)
        targets.extend(
            [
                base / "NVIDIA" / "DXCache",
                base / "NVIDIA" / "GLCache",
                base / "D3DSCache",
                base / "24Entertainment" / "Naraka" / "Crashes",
            ]
        )
    for d in targets:
        if d.is_dir():
            for p in d.rglob("*"):
                if p.is_file():
                    try:
                        sz = p.stat().st_size
                        p.unlink()
                        removed += 1
                        freed += sz
                    except OSError:
                        pass
    if temp_dir and Path(temp_dir).is_dir():
        cutoff = time.time() - 3600.0
        for p in Path(temp_dir).rglob("*"):
            if p.is_file():
                try:
                    st = p.stat()
                    if st.st_mtime < cutoff:
                        p.unlink()
                        removed += 1
                        freed += st.st_size
                except OSError:
                    pass
    print(f"[Module A] Removed {removed} files, freed {freed / (1024 * 1024):.2f} MB.")

    try:
        dnsapi = ctypes.WinDLL("dnsapi")
        ok = bool(dnsapi.DnsFlushResolverCache())
        print(f"[Module B] DnsFlushResolverCache: {ok}")
    except OSError:
        print("[Module B] dnsapi.dll unavailable.")

    try:
        winmm = ctypes.WinDLL("winmm")
        winmm.timeBeginPeriod(1)
        print("[Module D] 1.0 ms timer resolution requested via timeBeginPeriod(1).")
    except OSError:
        pass

    bundle_dir = output_dir if output_dir.is_dir() else Path.cwd()
    req = ("config.cfg", "SkillInfos.bin", "ComboInfos.bin", "learned.bin", "Style.bin")
    present = sum(1 for name in req if (bundle_dir / name).is_file())
    print(f"[Module E] Bundle {bundle_dir}: {present}/{len(req)} config files present.")


def run_potato_fps(base_dir: Path) -> None:
    import os
    import shutil
    import subprocess

    print("=== Naraka Potato Graphics Optimizer (--potato-fps) ===")
    if sys.platform != "win32":
        print("[INFO] Non-Windows OS detected; Registry/LocalLow potato graphics skipped.")
        return

    reg_key = r"HKCU\Software\24Entertainment\Naraka"
    backup_reg = base_dir / "gfx_backup.reg"
    if not backup_reg.is_file():
        res = subprocess.run(
            ["reg", "export", reg_key, str(backup_reg), "/y"],
            capture_output=True,
            text=True,
        )
        if res.returncode == 0:
            print(f"[BACKUP] Exported {reg_key} -> {backup_reg}")

    import winreg  # type: ignore

    try:
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, r"Software\24Entertainment\Naraka") as k:
            idx = 0
            updates: list[tuple[str, int, int]] = []
            while True:
                try:
                    name, val, vtype = winreg.EnumValue(k, idx)
                    idx += 1
                except OSError:
                    break
                low = name.lower()
                if any(
                    tok in low
                    for tok in (
                        "quality",
                        "shadow",
                        "antialiasing",
                        "postprocess",
                        "motionblur",
                        "bloom",
                        "ambientocclusion",
                        "volumetric",
                        "reflection",
                    )
                ):
                    updates.append((name, winreg.REG_DWORD, 0))
                elif "renderscale" in low or "render_scale" in low:
                    if vtype == winreg.REG_DWORD:
                        updates.append((name, winreg.REG_DWORD, 80))
            for name, vtype, new_val in updates:
                winreg.SetValueEx(k, name, 0, vtype, new_val)
        print(f"[POTATO] Updated {len(updates)} Unity PlayerPrefs graphics keys.")
    except OSError as exc:
        print(f"[WARN] Could not update HKCU Unity PlayerPrefs: {exc}")

    local_low = Path(os.environ.get("USERPROFILE", "")) / "AppData" / "LocalLow" / "24Entertainment" / "Naraka"
    if local_low.is_dir():
        for cfg_file in local_low.rglob("*.cfg"):
            bak = cfg_file.with_suffix(cfg_file.suffix + ".bak")
            if not bak.is_file():
                try:
                    shutil.copy2(cfg_file, bak)
                except OSError:
                    pass


def run_restore_gfx(base_dir: Path) -> None:
    import os
    import shutil
    import subprocess

    print("=== Naraka Graphics Restore (--restore-gfx) ===")
    if sys.platform != "win32":
        print("[INFO] Non-Windows OS detected; Registry/LocalLow restore skipped.")
        return

    backup_reg = base_dir / "gfx_backup.reg"
    if backup_reg.is_file():
        res = subprocess.run(["reg", "import", str(backup_reg)], capture_output=True, text=True)
        if res.returncode == 0:
            print(f"[RESTORE] Imported {backup_reg}")

    local_low = Path(os.environ.get("USERPROFILE", "")) / "AppData" / "LocalLow" / "24Entertainment" / "Naraka"
    if local_low.is_dir():
        for bak in local_low.rglob("*.bak"):
            orig = bak.with_suffix("")
            try:
                shutil.copy2(bak, orig)
                print(f"[RESTORE] Restored {orig}")
            except OSError:
                pass


def run_auto_setup(base_dir: Path, output_dir: Path) -> None:
    import json
    import os
    import re
    import shutil
    import subprocess
    import urllib.request
    import zipfile

    print("=== Idris Zero-Manual Auto-Setup (--auto-setup) ===")
    launch_opts = "-force-d3d11 -high -USEALLAVAILABLECORES"

    # 1. Steam localconfig.vdf AppID 1203220 LaunchOptions injection
    steam_candidates = [
        Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")) / "Steam" / "userdata",
        Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Steam" / "userdata",
    ]
    for userdata in steam_candidates:
        if not userdata.is_dir():
            continue
        for vdf in userdata.glob("*/config/localconfig.vdf"):
            bak = vdf.with_suffix(".vdf.bak")
            if not bak.is_file():
                try:
                    shutil.copy2(vdf, bak)
                except OSError:
                    continue
            try:
                text = vdf.read_text(encoding="utf-8", errors="ignore")
                pattern = re.compile(r'("1203220"\s*\{[^}]*?"LaunchOptions"\s*")([^"]*)(")', re.DOTALL)
                if pattern.search(text):
                    new_text = pattern.sub(rf'\g<1>{launch_opts}\g<3>', text, count=1)
                else:
                    app_pat = re.compile(r'("1203220"\s*\{)', re.DOTALL)
                    new_text = app_pat.sub(rf'\1\n\t\t\t\t\t\t"LaunchOptions"\t\t"{launch_opts}"', text, count=1)
                if new_text != text:
                    vdf.write_text(new_text, encoding="utf-8")
                    print(f"[STEAM] Injected launch options into {vdf}")
            except OSError:
                pass

    # 2. NVIDIA Profile Inspector silent import
    nip_path = base_dir / "naraka_potato.nip"
    if sys.platform == "win32" and nip_path.is_file():
        npi_exe: Path | None = None
        search_roots = [
            base_dir / "tools",
            base_dir,
            Path(os.environ.get("USERPROFILE", "")) / "Desktop",
            Path(os.environ.get("USERPROFILE", "")) / "Downloads",
        ]
        for root in search_roots:
            if root.is_dir():
                found = list(root.rglob("nvidiaProfileInspector.exe"))
                if found:
                    npi_exe = found[0]
                    break
        if npi_exe is None:
            npi_dir = base_dir / "tools" / "npi"
            npi_dir.mkdir(parents=True, exist_ok=True)
            zip_path = npi_dir / "npi.zip"
            try:
                req = urllib.request.Request(
                    "https://api.github.com/repos/Orbmu2k/nvidiaProfileInspector/releases/latest",
                    headers={"User-Agent": "idris-auto-setup"},
                )
                with urllib.request.urlopen(req, timeout=15) as resp:
                    rel = json.loads(resp.read().decode("utf-8"))
                dl_url = next(
                    (a["browser_download_url"] for a in rel.get("assets", []) if a["name"].lower().endswith(".zip")),
                    None,
                )
                if dl_url:
                    urllib.request.urlretrieve(dl_url, zip_path)
                    with zipfile.ZipFile(zip_path, "r") as zf:
                        zf.extractall(npi_dir)
                    found = list(npi_dir.rglob("nvidiaProfileInspector.exe"))
                    if found:
                        npi_exe = found[0]
            except Exception:
                print("[NPI] Offline or GitHub API unavailable; skipping NVIDIA profile import.")
        if npi_exe and npi_exe.is_file():
            subprocess.run([str(npi_exe), "-silentImport", str(nip_path)], capture_output=True)
            print(f"[NPI] Silently imported {nip_path.name} via {npi_exe}")

    # 3. Auto-deploy tuned_output/ into any detected EXTREME0.6 folder (depth <= 2)
    req_files = ("config.cfg", "SkillInfos.bin", "ComboInfos.bin", "learned.bin", "Style.bin")
    if output_dir.is_dir() and all((output_dir / f).is_file() for f in req_files):
        scan_roots = [
            base_dir.parent,
            Path(os.environ.get("USERPROFILE", "")) / "Desktop",
            Path(os.environ.get("USERPROFILE", "")) / "Downloads",
        ]
        out_resolved = output_dir.resolve()
        in_resolved = base_dir.resolve()
        for root in scan_roots:
            if not root.is_dir():
                continue
            for candidate in [root, *root.glob("*"), *root.glob("*/*")]:
                if not candidate.is_dir():
                    continue
                res = candidate.resolve()
                if res in (out_resolved, in_resolved):
                    continue
                if (candidate / "SkillInfos.bin").is_file() and (candidate / "learned.bin").is_file():
                    bak_dir = candidate / "backup_old_config"
                    bak_dir.mkdir(exist_ok=True)
                    for fname in req_files:
                        dst = candidate / fname
                        if dst.is_file() and not (bak_dir / fname).is_file():
                            shutil.copy2(dst, bak_dir / fname)
                        shutil.copy2(output_dir / fname, dst)
                    print(f"[DEPLOY] Deployed 5-file tuned_output/ -> {candidate} (backup in backup_old_config/)")

    _write_crlf_bat_files(base_dir)


def _write_crlf_bat_files(base_dir: Path) -> None:
    ps_netcafe_setup = (
        "$ErrorActionPreference='SilentlyContinue';"
        "$q=[char]34;"
        "$base=(Get-Location).Path;"
        "$regBak=Join-Path $base 'gfx_backup.reg';"
        "if(-not (Test-Path $regBak)){reg export 'HKCU\\Software\\24Entertainment\\Naraka' $regBak /y | Out-Null};"
        "$rp='HKCU:\\Software\\24Entertainment\\Naraka';"
        "if(Test-Path $rp){"
        "$props=Get-ItemProperty -Path $rp;"
        "foreach($p in $props.PSObject.Properties){"
        "$n=$p.Name.ToLower();"
        "if($n -match 'quality|shadow|antialiasing|postprocess|motionblur|bloom|ambientocclusion|volumetric|reflection'){Set-ItemProperty -Path $rp -Name $p.Name -Value 0}"
        "elseif($n -match 'renderscale|render_scale'){Set-ItemProperty -Path $rp -Name $p.Name -Value 80}"
        "}"
        "};"
        "$opts='-force-d3d11 -high -USEALLAVAILABLECORES';"
        "$sr=@((Join-Path ${env:ProgramFiles(x86)} 'Steam\\userdata'),(Join-Path $env:ProgramFiles 'Steam\\userdata'));"
        "foreach($r in $sr){"
        "if(Test-Path $r){"
        "Get-ChildItem -Path $r -Filter 'localconfig.vdf' -Recurse | ForEach-Object{"
        "$bk=$_.FullName+'.bak';if(-not (Test-Path $bk)){Copy-Item $_.FullName $bk};"
        "$t=Get-Content $_.FullName -Raw;"
        "$appKey=$q+'1203220'+$q;"
        "$optKey=$q+'LaunchOptions'+$q;"
        "if($t -match $appKey){"
        "$pat='('+$appKey+'\\s*\\{[^}]*?'+$optKey+'\\s*'+$q+')([^'+$q+']*)('+$q+')';"
        "if($t -match $pat){$t=[regex]::Replace($t,$pat,('${1}'+$opts+'${3}'),1)}"
        "else{$tc=[char]9;$insPat='('+$appKey+'\\s*\\{)';$t=[regex]::Replace($t,$insPat,('${1}'+[Environment]::NewLine+($tc*6)+$optKey+$tc+$tc+$q+$opts+$q),1)};"
        "Set-Content -Path $_.FullName -Value $t -Encoding UTF8"
        "}"
        "}"
        "}"
        "};"
        "$ws=New-Object -ComObject WScript.Shell;"
        "$lnk=$ws.CreateShortcut((Join-Path $base 'Choi_Naraka_FPS_Cao.lnk'));"
        "$lnk.TargetPath='steam://rungameid/1203220//'+$opts;$lnk.Save();"
        "$req=@('config.cfg','SkillInfos.bin','ComboInfos.bin','learned.bin','Style.bin');"
        "$outDir=Join-Path $base 'tuned_output';"
        "if(Test-Path $outDir){"
        "$roots=@((Split-Path $base -Parent),(Join-Path $env:USERPROFILE 'Desktop'),(Join-Path $env:USERPROFILE 'Downloads'));"
        "foreach($rt in $roots){"
        "if(Test-Path $rt){"
        "Get-ChildItem -Path $rt -Directory -Depth 2 | Where-Object{$_.FullName -ne $base -and $_.FullName -ne $outDir} | ForEach-Object{"
        "if((Test-Path (Join-Path $_.FullName 'SkillInfos.bin')) -and (Test-Path (Join-Path $_.FullName 'learned.bin'))){"
        "$bk=Join-Path $_.FullName 'backup_old_config';New-Item -ItemType Directory -Force -Path $bk | Out-Null;"
        "foreach($f in $req){$d=Join-Path $_.FullName $f;if((Test-Path $d) -and -not (Test-Path (Join-Path $bk $f))){Copy-Item $d (Join-Path $bk $f)};Copy-Item (Join-Path $outDir $f) $d -Force};"
        "Write-Host ('[DEPLOY] Da chep 5 file sang '+$_.FullName)"
        "}"
        "}"
        "}"
        "}"
        "}"
    )

    ps_netcafe_npi = (
        "$ErrorActionPreference='SilentlyContinue';"
        "$q=[char]34;"
        "$base=(Get-Location).Path;"
        "$nip=Join-Path $base 'naraka_potato.nip';"
        "$npi=$null;"
        "foreach($r in @((Join-Path $base 'tools'),$base,(Join-Path $env:USERPROFILE 'Desktop'),(Join-Path $env:USERPROFILE 'Downloads'))){"
        "if(Test-Path $r){$npi=Get-ChildItem -Path $r -Filter 'nvidiaProfileInspector.exe' -Recurse | Select-Object -First 1;if($npi){break}}"
        "};"
        "if(-not $npi){"
        "try{"
        "$rel=Invoke-RestMethod 'https://api.github.com/repos/Orbmu2k/nvidiaProfileInspector/releases/latest' -TimeoutSec 15;"
        "$zurl=($rel.assets | Where-Object{$_.name -like '*.zip'} | Select-Object -First 1).browser_download_url;"
        "if($zurl){$nd=Join-Path $base 'tools\\npi';New-Item -ItemType Directory -Force -Path $nd | Out-Null;$zp=Join-Path $nd 'npi.zip';Invoke-WebRequest $zurl -OutFile $zp -TimeoutSec 20;Expand-Archive -Path $zp -DestinationPath $nd -Force;$npi=Get-ChildItem -Path $nd -Filter 'nvidiaProfileInspector.exe' -Recurse | Select-Object -First 1}"
        "}catch{}"
        "};"
        "if($npi -and (Test-Path $nip)){Start-Process -FilePath $npi.FullName -ArgumentList ('-silentImport '+$q+$nip+$q) -Wait -WindowStyle Hidden;Write-Host ('[OK] Da nap naraka_potato.nip qua '+$npi.Name)}else{Write-Host '[CANH BAO] Khong tim thay nvidiaProfileInspector.exe - bo qua nap NVIDIA profile.'}"
    )

    ps_netcafe_boost = (
        "$ErrorActionPreference='SilentlyContinue';"
        "$q=[char]34;"
        "$cs=('using System;using System.Runtime.InteropServices;public static class Win32Boost{'+"
        "'[DllImport('+$q+'winmm.dll'+$q+')]public static extern uint timeBeginPeriod(uint u);'+"
        "'[DllImport('+$q+'winmm.dll'+$q+')]public static extern uint timeEndPeriod(uint u);'+"
        "'[DllImport('+$q+'dnsapi.dll'+$q+',EntryPoint='+$q+'DnsFlushResolverCache'+$q+')]public static extern bool DnsFlushResolverCache();'+"
        "'[DllImport('+$q+'psapi.dll'+$q+')]public static extern bool EmptyWorkingSet(IntPtr h);}');"
        "Add-Type -TypeDefinition $cs;"
        "$fr=0;[int64]$bf=0;"
        "foreach($d in @((Join-Path $env:LOCALAPPDATA 'NVIDIA\\DXCache'),(Join-Path $env:LOCALAPPDATA 'NVIDIA\\GLCache'),(Join-Path $env:LOCALAPPDATA 'D3DSCache'),(Join-Path $env:LOCALAPPDATA '24Entertainment\\Naraka\\Crashes'))){"
        "if(Test-Path $d){Get-ChildItem -Path $d -Recurse -Force -File | ForEach-Object{try{$s=$_.Length;Remove-Item $_.FullName -Force -ErrorAction Stop;$fr++;$bf+=$s}catch{}}}"
        "};"
        "if(Test-Path $env:TEMP){$cut=(Get-Date).AddHours(-1);Get-ChildItem -Path $env:TEMP -Recurse -Force -File | Where-Object{$_.LastWriteTime -lt $cut} | ForEach-Object{try{$s=$_.Length;Remove-Item $_.FullName -Force -ErrorAction Stop;$fr++;$bf+=$s}catch{}}};"
        "Write-Host ('[Module A] Da xoa {0} file rac, giai phong {1:N2} MB.' -f $fr,($bf/1MB));"
        "Write-Host ('[Module B] DnsFlushResolverCache: {0}' -f [Win32Boost]::DnsFlushResolverCache());"
        "$ob=Get-CimInstance Win32_OperatingSystem;$fb=$ob.FreePhysicalMemory*1KB;"
        "$rp='HKCU:\\Software\\Policies\\Google\\Chrome';if(-not (Test-Path $rp)){New-Item -Path $rp -Force | Out-Null};Set-ItemProperty -Path $rp -Name 'BackgroundModeEnabled' -Type DWord -Value 0;"
        "$bl=@('chrome','ChromeEnterpriseCompanion','GoogleUpdate','lghub','lghub_agent','lghub_system_tray','lghub_updater');"
        "$kp=@('Discord','steam','explorer','NarakaBladepoint','powershell','pwsh');"
        "Get-Process | ForEach-Object{if($bl -contains $_.ProcessName){try{$_.Kill()}catch{}}elseif(-not ($kp -contains $_.ProcessName) -and $_.Id -gt 4){try{[Win32Boost]::EmptyWorkingSet($_.Handle)|Out-Null}catch{}}};"
        "$oa=Get-CimInstance Win32_OperatingSystem;$tg=($oa.TotalVisibleMemorySize*1KB)/1GB;$fa=$oa.FreePhysicalMemory*1KB;"
        "Write-Host ('[Module C] Total RAM: {0:N2} GB | Free truoc: {1:N2} GB | Free sau: {2:N2} GB | Giai phong: {3:+0.00;-0.00;0.00} GB' -f $tg,($fb/1GB),($fa/1GB),(($fa-$fb)/1GB));"
        "[Win32Boost]::timeBeginPeriod(1)|Out-Null;"
        "Write-Host '[HOLD] Dang giu timer 1.0 ms va uu tien High cho NarakaBladepoint. Bam Ctrl+C de thoat.';"
        "try{while($true){Get-Process -Name 'NarakaBladepoint' -ErrorAction SilentlyContinue | ForEach-Object{try{$_.PriorityClass='High'}catch{}};Start-Sleep -Seconds 5}}finally{[Win32Boost]::timeEndPeriod(1)|Out-Null}"
    )

    ps_restore_locallow = (
        "$ErrorActionPreference='SilentlyContinue';"
        "$ll=Join-Path $env:USERPROFILE 'AppData\\LocalLow\\24Entertainment\\Naraka';"
        "if(Test-Path $ll){Get-ChildItem -Path $ll -Filter '*.bak' -Recurse | ForEach-Object{$o=$_.FullName.Substring(0,$_.FullName.Length-4);Copy-Item $_.FullName $o -Force;Write-Host ('[OK] Da khoi phuc '+$o)}}"
    )

    ps_restore_steam = (
        "$ErrorActionPreference='SilentlyContinue';"
        "$roots=@((Join-Path ${env:ProgramFiles(x86)} 'Steam\\userdata'),(Join-Path $env:ProgramFiles 'Steam\\userdata'));"
        "foreach($r in $roots){if(Test-Path $r){Get-ChildItem -Path $r -Filter 'localconfig.vdf.bak' -Recurse | ForEach-Object{$o=$_.FullName.Substring(0,$_.FullName.Length-4);Copy-Item $_.FullName $o -Force;Write-Host ('[OK] Da khoi phuc '+$o)}}}"
    )

    toi_uu_lines = [
        "@echo off",
        "chcp 65001 >nul",
        "setlocal EnableExtensions",
        "",
        "net session >nul 2>&1",
        "if not %ERRORLEVEL%==0 (",
        "    echo [INFO] Dang xin quyen Administrator...",
        "    powershell -NoProfile -ExecutionPolicy Bypass -Command \"Start-Process -FilePath '%~f0' -Verb RunAs\"",
        "    exit /b",
        ")",
        'cd /d "%~dp0"',
        "title Idris All-in-One 1-Click Optimizer - Net Cafe Ready",
        "",
        "set \"RUNNER_MODE=NONE\"",
        "set \"PY_CMD=\"",
        "",
        'if exist "%~dp0tuner.exe" (',
        "    set \"RUNNER_MODE=EXE\"",
        "    echo [INFO] Uu tien 1: Phat hien tuner.exe doc lap.",
        "    goto :runner_ready",
        ")",
        "",
        'if not exist "%~dp0tuner.py" goto :check_netcafe',
        "",
        'python -c "import sys" >nul 2>nul',
        "if not errorlevel 1 (",
        "    set \"RUNNER_MODE=PY\"",
        "    set \"PY_CMD=python\"",
        "    echo [INFO] Uu tien 2: Phat hien python he thong va tuner.py.",
        "    goto :runner_ready",
        ")",
        "",
        'py -3 -c "import sys" >nul 2>nul',
        "if not errorlevel 1 (",
        "    set \"RUNNER_MODE=PY\"",
        "    set \"PY_CMD=py -3\"",
        "    echo [INFO] Uu tien 2: Phat hien py -3 he thong va tuner.py.",
        "    goto :runner_ready",
        ")",
        "",
        ":check_netcafe",
        'if not exist "%~dp0tuned_output\\config.cfg" goto :missing_runner_and_bundle',
        'if not exist "%~dp0tuned_output\\SkillInfos.bin" goto :missing_runner_and_bundle',
        'if not exist "%~dp0tuned_output\\ComboInfos.bin" goto :missing_runner_and_bundle',
        'if not exist "%~dp0tuned_output\\learned.bin" goto :missing_runner_and_bundle',
        'if not exist "%~dp0tuned_output\\Style.bin" goto :missing_runner_and_bundle',
        "set \"RUNNER_MODE=NETCAFE\"",
        "echo [INFO] May khong co Python - Su dung bo 5 file cau hinh da xuat san trong tuned_output\\",
        "goto :runner_ready",
        "",
        ":missing_runner_and_bundle",
        "echo [LOI] Khong tim thay tuner.exe, Python va thieu du 5 tep trong tuned_output\\",
        "goto :fail",
        "",
        ":runner_ready",
        "echo.",
        "echo [1/5] Chuan bi bo 5 file cau hinh toi uu...",
        'if "%RUNNER_MODE%"=="EXE" goto :step1_exe',
        'if "%RUNNER_MODE%"=="PY" goto :step1_py',
        "echo [INFO] Che do Quan Net - Dung truc tiep bo 5 file da xuat san trong tuned_output\\",
        "goto :step2",
        "",
        ":step1_exe",
        'if not exist "%~dp0config.cfg" goto :step1_skip',
        'if not exist "%~dp0SkillInfos.bin" goto :step1_skip',
        '"%~dp0tuner.exe" --idris-full-loop-v4',
        "if errorlevel 1 (",
        "    echo [LOI] tuner.exe --idris-full-loop-v4 that bai.",
        "    goto :fail",
        ")",
        "goto :step2",
        "",
        ":step1_py",
        'if not exist "%~dp0config.cfg" goto :step1_skip',
        'if not exist "%~dp0SkillInfos.bin" goto :step1_skip',
        '%PY_CMD% "%~dp0tuner.py" --idris-full-loop-v4',
        "if errorlevel 1 (",
        "    echo [LOI] tuner.py --idris-full-loop-v4 that bai.",
        "    goto :fail",
        ")",
        "goto :step2",
        "",
        ":step1_skip",
        "echo [INFO] Bo qua tao lai preset vi su dung san tuned_output\\",
        "",
        ":step2",
        "echo.",
        "echo [2/5] Ap dung Potato Graphics, Steam Launch Options va chep bo 5 file...",
        'if "%RUNNER_MODE%"=="EXE" (',
        '    "%~dp0tuner.exe" --potato-fps --auto-setup',
        "    if errorlevel 1 (",
        "        echo [LOI] tuner.exe --potato-fps --auto-setup that bai.",
        "        goto :fail",
        "    )",
        "    goto :step3",
        ")",
        'if "%RUNNER_MODE%"=="PY" (',
        '    %PY_CMD% "%~dp0tuner.py" --potato-fps --auto-setup',
        "    if errorlevel 1 (",
        "        echo [LOI] tuner.py --potato-fps --auto-setup that bai.",
        "        goto :fail",
        "    )",
        "    goto :step3",
        ")",
        f'powershell -NoProfile -ExecutionPolicy Bypass -Command "{ps_netcafe_setup}"',
        "if errorlevel 1 (",
        "    echo [LOI] Loi khi chay buoc toi uu PowerShell cho may Quan Net.",
        "    goto :fail",
        ")",
        "",
        ":step3",
        "echo.",
        "echo [3/5] Kiem tra NVIDIA Profile Inspector va naraka_potato.nip...",
        'if not exist "%~dp0naraka_potato.nip" (',
        "    echo [CANH BAO] Khong tim thay naraka_potato.nip",
        "    goto :step4",
        ")",
        'if exist "%~dp0tools\\npi\\nvidiaProfileInspector.exe" (',
        '    "%~dp0tools\\npi\\nvidiaProfileInspector.exe" -silentImport "%~dp0naraka_potato.nip"',
        "    goto :step4",
        ")",
        'if exist "%~dp0nvidiaProfileInspector.exe" (',
        '    "%~dp0nvidiaProfileInspector.exe" -silentImport "%~dp0naraka_potato.nip"',
        "    goto :step4",
        ")",
        f'powershell -NoProfile -ExecutionPolicy Bypass -Command "{ps_netcafe_npi}"',
        "",
        ":step4",
        "echo.",
        "echo [4/5] Kiem tra day du 5 tep trong tuned_output\\...",
        'if not exist "%~dp0tuned_output\\config.cfg" (',
        "    echo [LOI] Thieu tuned_output\\config.cfg",
        "    goto :fail",
        ")",
        'if not exist "%~dp0tuned_output\\SkillInfos.bin" (',
        "    echo [LOI] Thieu tuned_output\\SkillInfos.bin",
        "    goto :fail",
        ")",
        'if not exist "%~dp0tuned_output\\ComboInfos.bin" (',
        "    echo [LOI] Thieu tuned_output\\ComboInfos.bin",
        "    goto :fail",
        ")",
        'if not exist "%~dp0tuned_output\\learned.bin" (',
        "    echo [LOI] Thieu tuned_output\\learned.bin",
        "    goto :fail",
        ")",
        'if not exist "%~dp0tuned_output\\Style.bin" (',
        "    echo [LOI] Thieu tuned_output\\Style.bin",
        "    goto :fail",
        ")",
        "echo [OK] Du 5/5 tep cau hinh trong tuned_output\\",
        "",
        ":step5",
        "echo.",
        "echo [5/5] Khoi chay Win32 Booster...",
        'if exist "%~dp0idris_booster.exe" (',
        '    "%~dp0idris_booster.exe" %*',
        "    if errorlevel 1 (",
        "        echo [LOI] idris_booster.exe ket thuc voi ma loi.",
        "        goto :fail",
        "    )",
        "    goto :done",
        ")",
        'if exist "%~dp0idris_booster.cpp" (',
        "    where g++ >nul 2>nul",
        "    if not errorlevel 1 (",
        '        g++ -O2 -static -std=c++17 "%~dp0idris_booster.cpp" -o "%~dp0idris_booster.exe" -lwinmm -lpsapi -ladvapi32',
        '        if exist "%~dp0idris_booster.exe" (',
        '            "%~dp0idris_booster.exe" %*',
        "            goto :done",
        "        )",
        "    )",
        ")",
        'if "%RUNNER_MODE%"=="EXE" (',
        '    "%~dp0tuner.exe" --boost-all',
        "    if errorlevel 1 goto :fail",
        "    goto :done",
        ")",
        'if "%RUNNER_MODE%"=="PY" (',
        '    %PY_CMD% "%~dp0tuner.py" --boost-all',
        "    if errorlevel 1 goto :fail",
        "    goto :done",
        ")",
        f'powershell -NoProfile -ExecutionPolicy Bypass -Command "{ps_netcafe_boost}"',
        "if errorlevel 1 goto :fail",
        "",
        ":done",
        "echo.",
        "echo [HOAN TAT] Da toi uu xong.",
        "echo.",
        "pause",
        "exit /b 0",
        "",
        ":fail",
        "echo.",
        "echo [THAT BAI] Vui long kiem tra thong bao loi o tren.",
        "echo.",
        "pause",
        "exit /b 1",
    ]

    khoi_phuc_lines = [
        "@echo off",
        "chcp 65001 >nul",
        "setlocal EnableExtensions",
        "",
        "net session >nul 2>&1",
        "if not %ERRORLEVEL%==0 (",
        "    echo [INFO] Dang xin quyen Administrator...",
        "    powershell -NoProfile -ExecutionPolicy Bypass -Command \"Start-Process -FilePath '%~f0' -Verb RunAs\"",
        "    exit /b",
        ")",
        'cd /d "%~dp0"',
        "title Khoi Phuc Mac Dinh",
        "",
        "echo [1/3] Kiem tra gfx_backup.reg...",
        'if exist "%~dp0gfx_backup.reg" (',
        '    reg import "%~dp0gfx_backup.reg"',
        "    if errorlevel 1 (",
        "        echo [LOI] Khong the import gfx_backup.reg",
        "        goto :fail",
        "    )",
        "    echo [OK] Da khoi phuc gfx_backup.reg",
        ") else (",
        "    echo [INFO] Khong tim thay gfx_backup.reg",
        ")",
        "",
        "echo [2/3] Khoi phuc cau hinh LocalLow 3 tang...",
        'if exist "%~dp0tuner.exe" (',
        '    "%~dp0tuner.exe" --restore-gfx',
        "    if errorlevel 1 (",
        "        echo [LOI] tuner.exe --restore-gfx that bai.",
        "        goto :fail",
        "    )",
        "    goto :step3_restore",
        ")",
        'if not exist "%~dp0tuner.py" goto :restore_netcafe',
        'python -c "import sys" >nul 2>nul',
        "if not errorlevel 1 (",
        '    python "%~dp0tuner.py" --restore-gfx',
        "    if errorlevel 1 (",
        "        echo [LOI] python tuner.py --restore-gfx that bai.",
        "        goto :fail",
        "    )",
        "    goto :step3_restore",
        ")",
        'py -3 -c "import sys" >nul 2>nul',
        "if not errorlevel 1 (",
        '    py -3 "%~dp0tuner.py" --restore-gfx',
        "    if errorlevel 1 (",
        "        echo [LOI] py -3 tuner.py --restore-gfx that bai.",
        "        goto :fail",
        "    )",
        "    goto :step3_restore",
        ")",
        "",
        ":restore_netcafe",
        "echo [INFO] May khong co Python - Khoi phuc LocalLow bang PowerShell...",
        f'powershell -NoProfile -ExecutionPolicy Bypass -Command "{ps_restore_locallow}"',
        "if errorlevel 1 (",
        "    echo [LOI] Khoi phuc LocalLow bang PowerShell that bai.",
        "    goto :fail",
        ")",
        "",
        ":step3_restore",
        "echo [3/3] Khoi phuc Steam localconfig.vdf.bak...",
        f'powershell -NoProfile -ExecutionPolicy Bypass -Command "{ps_restore_steam}"',
        "",
        "echo.",
        "echo [HOAN TAT] Da khoi phuc cai dat mac dinh.",
        "echo.",
        "pause",
        "exit /b 0",
        "",
        ":fail",
        "echo.",
        "echo [THAT BAI] Khoi phuc gap loi.",
        "echo.",
        "pause",
        "exit /b 1",
    ]

    for target_name, lines in (
        ("Toi_Uu_Toan_Dien_1_Cham.bat", toi_uu_lines),
        ("Khoi_Phuc_Mac_Dinh.bat", khoi_phuc_lines),
    ):
        target_path = base_dir / target_name
        content = "\n".join(lines) + "\n"
        expected_bytes = content.replace("\n", "\r\n").encode("utf-8")
        if target_path.is_file() and target_path.read_bytes() == expected_bytes:
            print(f"[BAT] Up-to-date CRLF UTF-8 (no BOM): {target_name}")
            continue
        with open(target_path, "w", encoding="utf-8", newline="\r\n") as f:
            f.write(content)
        print(f"[BAT] Generated CRLF UTF-8 (no BOM): {target_name}")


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
        "--beast-ranged",
        action="store_true",
        help=(
            "Apply hybrid beast-ranged preset: close-quarters charge/defense tuning, "
            "1.35x ranges, 360.0 degree bounds, head-bone aim_pos=1, rapid lock-on tracking"
        ),
    )
    parser.add_argument(
        "--balanced-combat",
        action="store_true",
        help=(
            "Apply balanced-combat preset: preserves aim sections untouched, tunes charge/CCA/timing "
            "offsets (0.65x), clamps angles >= 165.0 (<= 180.0), scales melee ranges by 1.10x"
        ),
    )
    parser.add_argument(
        "--clutch-1v3",
        action="store_true",
        help=(
            "Apply clutch-1v3 preset: preserves aim sections untouched, enables multi-target/parry "
            "flags, tunes charge (0.70-1.32s), zeroes CCA/dodge/grapple offsets, 180.0 parry angles, "
            "0.60x remaining timing offsets, 15.0m multi-target range, and 1.15x melee ranges"
        ),
    )
    parser.add_argument(
        "--full-1v3-master",
        action="store_true",
        help=(
            "Apply full-1v3-master preset: enables anti-parry/multi-target/radar/auto-view toggles, "
            "preserves [装备]/[道具]/[自动技能], keeps 0.70-1.32s charge, 保留精力=0.10, 180.0 parry "
            "angles, 0.60x timing offsets, 15.0m multi-target, 115.0/550.0 blind-spot radii, "
            "35.0m head-lock aim, and 10.0m SkillInfos.bin hero skill activation"
        ),
    )
    parser.add_argument(
        "--clean-parry-v2",
        action="store_true",
        help=(
            "Apply clean-parry-v2 preset: preserves all booleans and aim sections untouched, tunes "
            "charge (0.72-1.32s), CCA=0.015s, 0.65x timing offsets/delayMs, 180.0 parry angles, "
            "保留精力=0.25, 6.5m multi-target range, and 1.08x melee ranges"
        ),
    )
    parser.add_argument(
        "--parry-promax-vip",
        action="store_true",
        help=(
            "Apply parry-promax-vip preset: preserves aim sections and booleans except 自动视角=true, "
            "tunes charge (0.68-1.32s), CCA=0.01s, dodge_extra=0.005s, 0.50x timing offsets (>= 0.012s), "
            "180.0 parry angles, 保留精力=0.22, 6.5m multi-target, 1.12x melee ranges, max(12.0, delayMs*0.5), "
            "and widened learned.bin acceptance windows"
        ),
    )
    parser.add_argument(
        "--safe-promax",
        action="store_true",
        help=(
            "Apply safe-promax preset: preserves all booleans, aim sections, and learned.bin timestamps "
            "verbatim, tunes charge (0.70-1.32s), CCA=0.015s, 0.55x timing offsets (>= 0.020s), "
            "180.0 parry angles, 保留精力=0.24, 6.5m multi-target, 1.10x melee ranges, and max(20.0, delayMs*0.55)"
        ),
    )
    parser.add_argument(
        "--ultra-stable",
        action="store_true",
        help=(
            "Apply ultra-stable preset: preserves all booleans, aim sections, and learned.bin timestamps "
            "verbatim, tunes charge (0.72-1.32s), CCA=0.025s, 0.65x timing offsets (>= 0.032s), "
            "135.0 parry angles (<=180 clamped), 保留精力=0.25, 0.95 probs, 6.2m multi-target, "
            "1.06x melee ranges, and max(32.0, delayMs*0.65)"
        ),
    )
    parser.add_argument(
        "--iron-parry-1v3",
        action="store_true",
        help=(
            "Apply iron-parry-1v3 preset: disables 先闪/闪振 under [振刀]/[多人模式], preserves aim "
            "sections, other booleans, and learned.bin timestamps verbatim, tunes charge (0.68-1.32s), "
            "CCA=0.015s, 0.58x timing offsets (>= 0.024s), 180.0 parry angles, 保留精力=0.35, "
            "0.98 probs, 7.2m multi-target, 1.10x melee ranges, and max(24.0, delayMs*0.58)"
        ),
    )
    parser.add_argument(
        "--idris-full-loop-v4",
        action="store_true",
        help=(
            "Apply idris-full-loop-v4 preset: grapple auto-aim + 10-20m bow/gun headshot mini-stun loop, "
            "double-jump/air-parry (180.0 deg, 14m multi-target), 45ms lateral dodge, anti-bait 0.60, "
            "gold/purple focus dodge, per-weapon melee tuning, and Souljade/learned.bin binary scaling"
        ),
    )
    parser.add_argument(
        "--boost-all",
        action="store_true",
        help="Run Win32 cache/temp cleanup, DNS flush, 1.0ms timer resolution, and bundle check",
    )
    parser.add_argument(
        "--potato-fps",
        action="store_true",
        help="Back up HKCU\\Software\\24Entertainment\\Naraka to gfx_backup.reg and apply Unity Potato Graphics",
    )
    parser.add_argument(
        "--restore-gfx",
        action="store_true",
        help="Restore gfx_backup.reg and any LocalLow\\24Entertainment\\Naraka .bak files",
    )
    parser.add_argument(
        "--auto-setup",
        action="store_true",
        help="Inject Steam 1203220 launch options, silently import naraka_potato.nip, and deploy tuned_output/",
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

    if args.restore_gfx:
        run_restore_gfx(base_dir=args.input_dir)
        return 0
    if args.potato_fps or args.auto_setup or args.boost_all:
        if args.potato_fps:
            run_potato_fps(base_dir=args.input_dir)
        if args.auto_setup:
            run_auto_setup(base_dir=args.input_dir, output_dir=args.output_dir)
        if args.boost_all:
            run_boost_all(output_dir=args.output_dir)
        return 0

    explicit_scales = args.delay_scale is not None or args.range_mult is not None
    preset_flags = sum(
        [
            args.super_preset,
            args.beast_ranged,
            args.balanced_combat,
            args.clutch_1v3,
            args.full_1v3_master,
            args.clean_parry_v2,
            args.parry_promax_vip,
            args.safe_promax,
            args.ultra_stable,
            args.iron_parry_1v3,
            args.idris_full_loop_v4,
        ]
    )
    if preset_flags > 1:
        parser.error(
            "--super-preset, --beast-ranged, --balanced-combat, --clutch-1v3, "
            "--full-1v3-master, --clean-parry-v2, --parry-promax-vip, --safe-promax, "
            "--ultra-stable, --iron-parry-1v3, and --idris-full-loop-v4 are mutually exclusive"
        )
    if preset_flags and explicit_scales:
        parser.error("Preset flags cannot be combined with --delay-scale or --range-mult")

    delay_scale = 0.25 if args.delay_scale is None else args.delay_scale
    range_mult = 1.25 if args.range_mult is None else args.range_mult

    if delay_scale <= 0 or not math.isfinite(delay_scale):
        parser.error("--delay-scale must be a positive finite float")
    if range_mult <= 0 or not math.isfinite(range_mult):
        parser.error("--range-mult must be a positive finite float")

    if args.verify:
        verify_roundtrip(args.input_dir)
        if args.idris_full_loop_v4:
            mode = "idris-full-loop-v4"
        elif args.iron_parry_1v3:
            mode = "iron-parry-1v3"
        elif args.ultra_stable:
            mode = "ultra-stable"
        elif args.safe_promax:
            mode = "safe-promax"
        elif args.parry_promax_vip:
            mode = "parry-promax-vip"
        elif args.clean_parry_v2:
            mode = "clean-parry-v2"
        elif args.full_1v3_master:
            mode = "full-1v3-master"
        elif args.clutch_1v3:
            mode = "clutch-1v3"
        elif args.balanced_combat:
            mode = "balanced-combat"
        elif args.beast_ranged:
            mode = "beast-ranged"
        elif args.super_preset:
            mode = "super-preset"
        elif explicit_scales:
            mode = "standard"
        else:
            mode = detect_preset_mode(args.input_dir, args.output_dir)

        if mode == "idris-full-loop-v4":
            verify_idris_full_loop_v4_outputs(input_dir=args.input_dir, output_dir=args.output_dir)
        elif mode == "iron-parry-1v3":
            verify_iron_parry_1v3_outputs(input_dir=args.input_dir, output_dir=args.output_dir)
        elif mode == "ultra-stable":
            verify_ultra_stable_outputs(input_dir=args.input_dir, output_dir=args.output_dir)
        elif mode == "safe-promax":
            verify_safe_promax_outputs(input_dir=args.input_dir, output_dir=args.output_dir)
        elif mode == "parry-promax-vip":
            verify_parry_promax_vip_outputs(input_dir=args.input_dir, output_dir=args.output_dir)
        elif mode == "clean-parry-v2":
            verify_clean_parry_v2_outputs(input_dir=args.input_dir, output_dir=args.output_dir)
        elif mode == "full-1v3-master":
            verify_full_1v3_master_outputs(input_dir=args.input_dir, output_dir=args.output_dir)
        elif mode == "clutch-1v3":
            verify_clutch_1v3_outputs(input_dir=args.input_dir, output_dir=args.output_dir)
        elif mode == "balanced-combat":
            verify_balanced_combat_outputs(input_dir=args.input_dir, output_dir=args.output_dir)
        elif mode == "beast-ranged":
            verify_beast_ranged_outputs(input_dir=args.input_dir, output_dir=args.output_dir)
        elif mode == "super-preset":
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

    if args.idris_full_loop_v4:
        generate_idris_full_loop_v4_output(input_dir=args.input_dir, output_dir=args.output_dir)
        return 0

    if args.iron_parry_1v3:
        generate_iron_parry_1v3_output(input_dir=args.input_dir, output_dir=args.output_dir)
        return 0

    if args.ultra_stable:
        generate_ultra_stable_output(input_dir=args.input_dir, output_dir=args.output_dir)
        return 0

    if args.safe_promax:
        generate_safe_promax_output(input_dir=args.input_dir, output_dir=args.output_dir)
        return 0

    if args.parry_promax_vip:
        generate_parry_promax_vip_output(input_dir=args.input_dir, output_dir=args.output_dir)
        return 0

    if args.clean_parry_v2:
        generate_clean_parry_v2_output(input_dir=args.input_dir, output_dir=args.output_dir)
        return 0

    if args.full_1v3_master:
        generate_full_1v3_master_output(input_dir=args.input_dir, output_dir=args.output_dir)
        return 0

    if args.clutch_1v3:
        generate_clutch_1v3_output(input_dir=args.input_dir, output_dir=args.output_dir)
        return 0

    if args.balanced_combat:
        generate_balanced_combat_output(input_dir=args.input_dir, output_dir=args.output_dir)
        return 0

    if args.beast_ranged:
        generate_beast_ranged_output(input_dir=args.input_dir, output_dir=args.output_dir)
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
