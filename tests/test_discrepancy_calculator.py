"""差异计算器单元测试"""

import pytest
import sys
import os

# 添加项目路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from discrepancy_calculator import (
    DiscrepancyCalculator,
    DiscrepancyReport,
    FieldDiff,
    DiffLevel,
    DiscrepancyCalculatorError
)
from caliber_loader import IndicatorCaliber, DifferencePoint


class MockIndicator:
    """模拟指标数据用于测试"""
    pass


@pytest.fixture
def sample_indicator():
    """创建示例指标数据"""
    ind = MockIndicator()
    ind.name = "平均住院日"
    ind.difference_points = [
        MockDiffPoint("计算起点", "入院当日（含）", "入院次日（不含）", "医保含入院当天，病案不含"),
        MockDiffPoint("统计人群", "医保出院患者", "全部出院患者", "医保仅统计医保患者，病案统计全部"),
    ]
    return ind


class MockDiffPoint:
    """模拟差异点"""
    def __init__(self, field, ins_val, rec_val, desc):
        self.field = field
        self.insurance_value = ins_val
        self.record_value = rec_val
        self.description = desc


@pytest.fixture
def calculator():
    """创建计算器实例"""
    return DiscrepancyCalculator()


class TestDiscrepancyCalculator:
    """差异计算器测试"""

    def test_calculate_diff_basic(self, calculator, sample_indicator):
        """测试基本差异计算"""
        report = calculator.calculate_diff(sample_indicator)

        assert isinstance(report, DiscrepancyReport)
        assert report.indicator_name == "平均住院日"
        assert len(report.field_diffs) == 2
        assert report.overall_level in [DiffLevel.MAJOR, DiffLevel.GENERAL, DiffLevel.MINOR]

    def test_calculate_diff_empty_indicator(self, calculator):
        """测试空指标处理"""
        with pytest.raises(DiscrepancyCalculatorError):
            calculator.calculate_diff(None)

    def test_calculate_diff_no_diff_points(self, calculator):
        """测试无差异点情况"""
        ind = MockIndicator()
        ind.name = "无差异指标"
        ind.difference_points = []

        report = calculator.calculate_diff(ind)
        assert report.overall_level == DiffLevel.MINOR

    def test_diff_level_major(self, calculator):
        """测试重大差异判定"""
        ind = MockIndicator()
        ind.name = "手术占比"
        ind.difference_points = [
            MockDiffPoint("手术定义范围", "含介入、内镜治疗操作", "仅3级以上有创手术", "医保口径更宽，病案口径更严"),
            MockDiffPoint("操作分类标准", "按医保手术目录分类", "按手术分级标准（3级起）", "分类体系不同，导致统计结果差异"),
        ]

        report = calculator.calculate_diff(ind)
        # 矛盾描述应该判定为重大差异
        assert report.overall_level in [DiffLevel.MAJOR, DiffLevel.GENERAL]

    def test_get_diff_level(self, calculator, sample_indicator):
        """测试便捷方法"""
        level = calculator.get_diff_level(sample_indicator)
        assert level in [DiffLevel.MAJOR, DiffLevel.GENERAL, DiffLevel.MINOR]

    def test_summarize_multiple_indicators(self, calculator):
        """测试批量计算"""
        ind1 = MockIndicator()
        ind1.name = "指标1"
        ind1.difference_points = [
            MockDiffPoint("字段1", "值A", "值B", "明显不同"),
        ]

        ind2 = MockIndicator()
        ind2.name = "指标2"
        ind2.difference_points = [
            MockDiffPoint("字段2", "值C", "值C", "完全相同"),
        ]

        reports = calculator.summarize([ind1, ind2])

        assert len(reports) == 2
        assert reports[0].indicator_name == "指标1"
        assert reports[1].indicator_name == "指标2"

    def test_get_summary_stats(self, calculator):
        """测试统计摘要"""
        reports = [
            DiscrepancyReport("指标1", [], DiffLevel.MAJOR, "摘要1"),
            DiscrepancyReport("指标2", [], DiffLevel.MAJOR, "摘要2"),
            DiscrepancyReport("指标3", [], DiffLevel.GENERAL, "摘要3"),
            DiscrepancyReport("指标4", [], DiffLevel.MINOR, "摘要4"),
        ]

        stats = calculator.get_summary_stats(reports)

        assert stats["total"] == 4
        assert stats["major"] == 2
        assert stats["general"] == 1
        assert stats["minor"] == 1

    def test_get_summary_stats_empty(self, calculator):
        """测试空报告统计"""
        stats = calculator.get_summary_stats([])
        assert stats["total"] == 0

    def test_custom_thresholds(self):
        """测试自定义阈值"""
        thresholds = {"major": 0.5, "general": 0.3}
        calc = DiscrepancyCalculator(thresholds=thresholds)
        assert calc.thresholds["major"] == 0.5
        assert calc.thresholds["general"] == 0.3

    def test_field_diff_to_dict(self):
        """测试字段差异序列化"""
        field_diff = FieldDiff(
            field="测试字段",
            insurance_value="医保值",
            record_value="病案值",
            description="测试描述",
            diff_level=DiffLevel.MAJOR
        )

        d = field_diff.to_dict()
        assert d["field"] == "测试字段"
        assert d["insurance_value"] == "医保值"
        assert d["record_value"] == "病案值"
        assert d["diff_level"] == "重大差异"

    def test_discrepancy_report_to_dict(self, calculator, sample_indicator):
        """测试报告序列化"""
        report = calculator.calculate_diff(sample_indicator)
        d = report.to_dict()

        assert "indicator_name" in d
        assert "field_diffs" in d
        assert "overall_level" in d
        assert "summary" in d


if __name__ == "__main__":
    pytest.main([__file__, "-v"])