"""口径库加载器 - 从 data/indicators.json 加载和验证口径定义"""

import json
import logging
import os
from dataclasses import dataclass, field
from typing import Any

logger = logging.getLogger(__name__)


class CaliberLoadError(Exception):
    """口径库加载异常"""
    pass


class CaliberValidationError(Exception):
    """口径验证异常"""
    pass


class CaliberVersionConflictError(Exception):
    """口径版本冲突异常"""
    pass


@dataclass
class ValidationWarning:
    """验证警告"""
    indicator_name: str
    warning_type: str
    message: str

    def __str__(self):
        return f"[{self.warning_type}] {self.indicator_name}: {self.message}"


@dataclass
class DifferencePoint:
    """差异点"""
    field: str
    insurance_value: str
    record_value: str
    description: str

    @classmethod
    def from_dict(cls, data: dict) -> 'DifferencePoint':
        return cls(
            field=data.get('field', ''),
            insurance_value=data.get('insurance_value', ''),
            record_value=data.get('record_value', ''),
            description=data.get('description', '')
        )


@dataclass
class IndicatorCaliber:
    """指标口径定义"""
    name: str
    insurance_def: dict
    record_def: dict
    difference_points: list
    formulas: dict
    policy_reference: str

    @classmethod
    def from_dict(cls, data: dict) -> 'IndicatorCaliber':
        diff_points = [
            DifferencePoint.from_dict(dp) for dp in data.get('difference_points', [])
        ]
        return cls(
            name=data.get('name', ''),
            insurance_def=data.get('medical_insurance_definition', {}),
            record_def=data.get('medical_record_definition', {}),
            difference_points=diff_points,
            formulas=data.get('formulas', {}),
            policy_reference=data.get('policy_reference', '')
        )


class CaliberLibrary:
    """口径库加载器"""

    def __init__(self, data_path: str = None, strict_mode: bool = False):
        """
        初始化口径库加载器

        Args:
            data_path: 数据文件路径，默认使用项目 data/indicators.json
            strict_mode: 严格模式 True=遇到问题报错，False=发出警告继续
        """
        if data_path is None:
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            data_path = os.path.join(base_dir, 'data', 'indicators.json')
        self.data_path = data_path
        self._indicators: list[IndicatorCaliber] = []
        self._metadata: dict = {}
        self._strict_mode = strict_mode
        self._warnings: list[ValidationWarning] = []
        self._version: str = None

    def load(self) -> 'CaliberLibrary':
        """加载口径定义文件"""
        self._warnings = []
        logger.info(f"开始加载口径定义文件: {self.data_path}")

        if not os.path.exists(self.data_path):
            logger.error(f"数据文件不存在: {self.data_path}")
            raise CaliberLoadError(f"数据文件不存在: {self.data_path}")

        try:
            with open(self.data_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
        except json.JSONDecodeError as e:
            raise CaliberLoadError(f"JSON 解析失败: {e}")
        except Exception as e:
            raise CaliberLoadError(f"文件读取失败: {e}")

        if 'indicators' not in data:
            raise CaliberValidationError("缺少 'indicators' 字段")

        self._metadata = data.get('metadata', {})
        self._version = data.get('version') or self._metadata.get('version')

        # 检查版本冲突
        self._check_version_conflicts()

        self._indicators = []
        for ind_data in data.get('indicators', []):
            # 检查并处理每个指标的边界情况
            cleaned_data = self._clean_indicator_data(ind_data)
            if cleaned_data:
                self._indicators.append(IndicatorCaliber.from_dict(cleaned_data))

        return self

    def _clean_indicator_data(self, ind_data: dict) -> dict | None:
        """清理和验证指标数据，处理边界情况"""
        name = ind_data.get('name')

        if not name:
            self._add_warning("unknown", "指标缺少名称，已跳过")
            return None

        # 检查类型错误
        if not isinstance(ind_data, dict):
            self._add_warning(name, f"数据类型错误，已跳过")
            return None

        # 清理字段
        cleaned = ind_data.copy()

        # 确保 medical_insurance_definition 存在
        if 'medical_insurance_definition' not in cleaned or cleaned['medical_insurance_definition'] is None:
            cleaned['medical_insurance_definition'] = {"description": "未定义"}
            self._add_warning(name, "医保口径定义缺失，已使用默认值")

        # 确保 medical_record_definition 存在
        if 'medical_record_definition' not in cleaned or cleaned['medical_record_definition'] is None:
            cleaned['medical_record_definition'] = {"description": "未定义"}
            self._add_warning(name, "病案口径定义缺失，已使用默认值")

        # 处理 difference_points 缺失
        if 'difference_points' not in cleaned or cleaned['difference_points'] is None:
            cleaned['difference_points'] = []
            self._add_warning(name, "差异点定义缺失，已使用空列表")

        # 处理 formulas 缺失
        if 'formulas' not in cleaned or cleaned['formulas'] is None:
            cleaned['formulas'] = {}

        # 处理 policy_reference 缺失
        if 'policy_reference' not in cleaned:
            cleaned['policy_reference'] = ""

        # 清理差异点中的 null 值
        for dp in cleaned.get('difference_points', []):
            if dp.get('field') is None:
                dp['field'] = "未定义字段"
                self._add_warning(name, "差异点字段名缺失，已使用默认值")
            if dp.get('insurance_value') is None:
                dp['insurance_value'] = "未定义"
            if dp.get('record_value') is None:
                dp['record_value'] = "未定义"
            if dp.get('description') is None:
                dp['description'] = "无说明"

        return cleaned

    def _add_warning(self, indicator_name: str, message: str):
        """添加警告"""
        warning = ValidationWarning(
            indicator_name=indicator_name,
            warning_type="WARNING",
            message=message
        )
        self._warnings.append(warning)

        if self._strict_mode:
            raise CaliberValidationError(str(warning))

    def _check_version_conflicts(self):
        """检查版本冲突"""
        if not self._version:
            self._add_warning("metadata", "未指定口径库版本")
            return

        # 可以在这里添加版本兼容性检查逻辑
        # 例如：检查与已加载版本的兼容性
        pass

    def get_indicator(self, name: str) -> IndicatorCaliber | None:
        """根据名称查找指标"""
        for ind in self._indicators:
            if ind.name == name:
                return ind
        return None

    def list_indicators(self) -> list[str]:
        """列出所有指标名称"""
        return [ind.name for ind in self._indicators]

    def get_all_indicators(self) -> list[IndicatorCaliber]:
        """获取所有指标对象"""
        return self._indicators

    def validate(self) -> tuple[bool, list[str]]:
        """验证数据完整性"""
        errors = []
        warnings = self._warnings.copy()

        if not self._indicators:
            errors.append("指标列表为空")
            return False, errors

        for ind in self._indicators:
            if not ind.name:
                errors.append("指标名称为空")
            if not ind.insurance_def:
                errors.append(f"指标 {ind.name} 缺少医保口径定义")
            if not ind.record_def:
                errors.append(f"指标 {ind.name} 缺少病案口径定义")
            if not ind.difference_points:
                errors.append(f"指标 {ind.name} 缺少差异点定义")

        if warnings and self._strict_mode:
            for w in warnings:
                errors.append(str(w))

        return len(errors) == 0, errors

    def get_warnings(self) -> list[ValidationWarning]:
        """获取所有警告"""
        return self._warnings.copy()

    def get_version(self) -> str | None:
        """获取口径库版本"""
        return self._version

    def get_metadata(self) -> dict:
        """获取元数据"""
        return self._metadata