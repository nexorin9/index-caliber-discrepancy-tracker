"""差异计算器 - 根据口径定义计算两套指标的差异"""

import json
import logging
import os
from dataclasses import dataclass
from enum import Enum
from typing import Any

logger = logging.getLogger(__name__)

try:
    from .cache import LRUCache, generate_cache_key, get_global_cache
except ImportError:
    from cache import LRUCache, generate_cache_key, get_global_cache


class DiffLevel(Enum):
    """差异等级枚举"""
    MAJOR = "重大差异"    # 差异显著，影响决策
    GENERAL = "一般差异"  # 存在差异，需关注
    MINOR = "轻微差异"    # 略有差异，可忽略


@dataclass
class FieldDiff:
    """字段级差异"""
    field: str
    insurance_value: str
    record_value: str
    description: str
    diff_level: DiffLevel

    def to_dict(self) -> dict:
        return {
            "field": self.field,
            "insurance_value": self.insurance_value,
            "record_value": self.record_value,
            "description": self.description,
            "diff_level": self.diff_level.value
        }


@dataclass
class DiscrepancyReport:
    """差异报告"""
    indicator_name: str
    field_diffs: list[FieldDiff]
    overall_level: DiffLevel
    summary: str

    def to_dict(self) -> dict:
        return {
            "indicator_name": self.indicator_name,
            "field_diffs": [fd.to_dict() for fd in self.field_diffs],
            "overall_level": self.overall_level.value,
            "summary": self.summary
        }


class DiscrepancyCalculatorError(Exception):
    """差异计算器异常"""
    pass


class ThresholdConfigError(Exception):
    """阈值配置异常"""
    pass


class DiscrepancyCalculator:
    """差异计算器 - 根据口径定义计算两套指标的差异"""

    # 默认阈值配置
    DEFAULT_THRESHOLDS = {
        "major": 0.3,   # >=30% 差异为重大
        "general": 0.15,  # >=15% 差异为一般
        # 小于15% 为轻微
    }

    # 默认关键词配置
    DEFAULT_KEYWORDS = {
        "contradiction": ["不含", "仅", "完全", "不同", "相反", "矛盾", "冲突"],
        "severe": ["翻倍", "减半", "一倍", "两倍", "扩大", "缩小", "显著", "重大"]
    }

    def __init__(self, thresholds: dict = None, config_path: str = None,
                 use_cache: bool = True, cache: LRUCache = None):
        """
        初始化差异计算器

        Args:
            thresholds: 阈值配置，格式 {"major": float, "general": float}
            config_path: 阈值配置文件路径（JSON格式），会覆盖 thresholds 参数
            use_cache: 是否启用缓存，默认 True
            cache: 缓存实例，默认使用全局缓存
        """
        self.thresholds = self.DEFAULT_THRESHOLDS.copy()
        self.keywords = self.DEFAULT_KEYWORDS.copy()

        # 加载配置文件
        if config_path:
            self._load_config(config_path)

        # 合并传入的阈值配置
        if thresholds:
            self.thresholds.update(thresholds)

        self._validate_thresholds()

        # 缓存配置
        self._use_cache = use_cache
        self._cache = cache if cache is not None else get_global_cache()

    def _load_config(self, config_path: str):
        """从配置文件加载阈值和关键词"""
        if not os.path.exists(config_path):
            raise ThresholdConfigError(f"配置文件不存在: {config_path}")

        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                config = json.load(f)

            if 'thresholds' in config:
                self.thresholds.update(config['thresholds'])

            if 'keywords' in config:
                self.keywords.update(config['keywords'])

        except json.JSONDecodeError as e:
            raise ThresholdConfigError(f"配置文件 JSON 解析失败: {e}")
        except Exception as e:
            raise ThresholdConfigError(f"配置文件读取失败: {e}")

    def _validate_thresholds(self):
        """验证阈值配置的有效性"""
        major = self.thresholds.get('major', 0)
        general = self.thresholds.get('general', 0)

        if major <= 0 or major > 1:
            raise ThresholdConfigError(f"major 阈值必须在 (0, 1] 范围内，当前值: {major}")
        if general <= 0 or general > 1:
            raise ThresholdConfigError(f"general 阈值必须在 (0, 1] 范围内，当前值: {general}")
        if major < general:
            raise ThresholdConfigError(f"major 阈值({major})必须 >= general 阈值({general})")

    @staticmethod
    def create_from_config(config_path: str) -> 'DiscrepancyCalculator':
        """
        工厂方法：从配置文件创建计算器

        Args:
            config_path: 阈值配置文件路径

        Returns:
            配置好的 DiscrepancyCalculator 实例
        """
        return DiscrepancyCalculator(config_path=config_path)

    def get_thresholds(self) -> dict:
        """获取当前阈值配置"""
        return self.thresholds.copy()

    def get_keywords(self) -> dict:
        """获取当前关键词配置"""
        return self.keywords.copy()

    def calculate_diff(self, indicator) -> DiscrepancyReport:
        """
        计算单个指标的口径差异

        Args:
            indicator: IndicatorCaliber 对象

        Returns:
            DiscrepancyReport: 结构化的差异报告

        Raises:
            DiscrepancyCalculatorError: 当指标数据无效时
        """
        if not indicator:
            logger.error("指标数据为空")
            raise DiscrepancyCalculatorError("指标数据为空")

        logger.debug(f"开始计算指标差异: {indicator.name}")

        # 尝试从缓存获取
        if self._use_cache:
            cache_key = generate_cache_key(indicator.name, {'thresholds': self.thresholds})
            cached_result, found = self._cache.get(cache_key)
            if found:
                logger.debug(f"缓存命中: {indicator.name}")
                return cached_result
            logger.debug(f"缓存未命中: {indicator.name}")

        field_diffs = []
        major_count = 0
        general_count = 0

        for dp in indicator.difference_points:
            # 计算字段差异等级
            diff_level = self._calculate_field_diff_level(dp)

            field_diff = FieldDiff(
                field=dp.field,
                insurance_value=dp.insurance_value,
                record_value=dp.record_value,
                description=dp.description,
                diff_level=diff_level
            )
            field_diffs.append(field_diff)

            # 统计各级别差异数量
            if diff_level == DiffLevel.MAJOR:
                major_count += 1
            elif diff_level == DiffLevel.GENERAL:
                general_count += 1

        # 计算整体差异等级
        overall_level = self._calculate_overall_level(major_count, general_count, len(field_diffs))

        # 生成摘要
        summary = self._generate_summary(indicator.name, major_count, general_count, len(field_diffs))

        report = DiscrepancyReport(
            indicator_name=indicator.name,
            field_diffs=field_diffs,
            overall_level=overall_level,
            summary=summary
        )

        # 存入缓存
        if self._use_cache:
            self._cache.set(cache_key, report)

        return report

    def _calculate_field_diff_level(self, diff_point) -> DiffLevel:
        """
        计算字段差异等级

        基于差异描述中的关键词判断差异严重程度
        """
        desc = diff_point.description.lower()
        insurance_val = diff_point.insurance_value.lower()
        record_val = diff_point.record_value.lower()

        # 直接矛盾（完全相反的定义）
        contradictions = [
            "不含", "仅", "完全", "不同",
            "相反", "矛盾", "冲突"
        ]

        # 严重差异（可能导致数据翻倍/减半）
        severe_keywords = [
            "翻倍", "减半", "一倍", "两倍",
            "扩大", "缩小", "显著", "重大"
        ]

        # 检查是否存在直接矛盾
        has_contradiction = any(kw in desc for kw in contradictions)
        has_severe = any(kw in desc for kw in severe_keywords)

        # 检查数值是否有明显差异
        value_similar = self._values_similar(insurance_val, record_val)

        if has_contradiction and not value_similar:
            return DiffLevel.MAJOR
        elif has_severe:
            return DiffLevel.MAJOR
        elif not value_similar:
            return DiffLevel.GENERAL
        else:
            return DiffLevel.MINOR

    def _values_similar(self, val1: str, val2: str) -> bool:
        """
        判断两个值是否相似（可能是同义或包含关系）
        """
        if not val1 or not val2:
            return False

        # 完全相同
        if val1 == val2:
            return True

        # 一个包含另一个
        if val1 in val2 or val2 in val1:
            return True

        # 共同关键词
        common_words = set(val1.split()) & set(val2.split())
        if len(common_words) >= 2:
            return True

        return False

    def _calculate_overall_level(self, major_count: int, general_count: int, total: int) -> DiffLevel:
        """
        计算整体差异等级

        规则：
        - 有重大差异且占比超过50% -> 重大差异
        - 有一般差异且占比超过70% -> 一般差异
        - 否则 -> 轻微差异
        """
        if total == 0:
            return DiffLevel.MINOR

        major_ratio = major_count / total
        general_ratio = general_count / total

        if major_ratio >= 0.5:
            return DiffLevel.MAJOR
        elif major_ratio + general_ratio >= 0.7:
            return DiffLevel.GENERAL
        else:
            return DiffLevel.MINOR

    def _generate_summary(self, name: str, major_count: int, general_count: int, total: int) -> str:
        """生成差异摘要文本"""
        if total == 0:
            return f"{name}: 无差异点"

        diff_text = []
        if major_count > 0:
            diff_text.append(f"重大差异({major_count}项)")
        if general_count > 0:
            diff_text.append(f"一般差异({general_count}项)")

        diff_str = "、".join(diff_text) if diff_text else "轻微差异"

        return f"{name}: {diff_str}，共{total}个差异点"

    def get_diff_level(self, indicator) -> DiffLevel:
        """获取指标差异等级（便捷方法）"""
        report = self.calculate_diff(indicator)
        return report.overall_level

    def summarize(self, indicators: list) -> list[DiscrepancyReport]:
        """
        批量计算指标差异

        Args:
            indicators: IndicatorCaliber 对象列表

        Returns:
            DiscrepancyReport 列表
        """
        return [self.calculate_diff(ind) for ind in indicators if ind]

    def get_summary_stats(self, reports: list[DiscrepancyReport]) -> dict:
        """
        获取差异统计摘要

        Args:
            reports: DiscrepancyReport 列表

        Returns:
            统计字典
        """
        total = len(reports)
        if total == 0:
            return {"total": 0, "major": 0, "general": 0, "minor": 0}

        major = sum(1 for r in reports if r.overall_level == DiffLevel.MAJOR)
        general = sum(1 for r in reports if r.overall_level == DiffLevel.GENERAL)
        minor = sum(1 for r in reports if r.overall_level == DiffLevel.MINOR)

        return {
            "total": total,
            "major": major,
            "general": general,
            "minor": minor,
            "major_ratio": round(major / total, 2),
            "general_ratio": round(general / total, 2),
            "minor_ratio": round(minor / total, 2)
        }

    def get_cache_stats(self) -> dict:
        """获取缓存统计信息"""
        return self._cache.get_stats()

    def clear_cache(self) -> dict:
        """清空缓存并返回统计"""
        return self._cache.clear()