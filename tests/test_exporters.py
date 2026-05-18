"""导出器测试"""

import pytest
import json
import csv
import io
from src.exporters import JSONExporter, CSVExporter, MarkdownExporter
from src.discrepancy_calculator import DiscrepancyReport, FieldDiff, DiffLevel


def create_sample_report():
    """创建示例报告用于测试"""
    field_diffs = [
        FieldDiff(
            field="计算起点",
            insurance_value="入院当日",
            record_value="入院次日",
            description="计算起点不同",
            diff_level=DiffLevel.MAJOR
        ),
        FieldDiff(
            field="统计周期",
            insurance_value="自然月",
            record_value="会计月",
            description="统计周期略有不同",
            diff_level=DiffLevel.GENERAL
        )
    ]
    return DiscrepancyReport(
        indicator_name="平均住院日",
        field_diffs=field_diffs,
        overall_level=DiffLevel.MAJOR,
        summary="平均住院日：重大差异(1项)、一般差异(1项)，共2个差异点"
    )


class TestJSONExporter:
    """JSON导出器测试"""

    def test_export_dict(self):
        """测试导出字典"""
        exporter = JSONExporter()
        data = {"name": "test", "value": 123}
        result = exporter.export(data)
        assert json.loads(result) == data

    def test_export_with_indent(self):
        """测试缩进输出"""
        exporter = JSONExporter(indent=4)
        data = {"name": "test"}
        result = exporter.export(data)
        assert "\n" in result

    def test_export_to_file(self, tmp_path):
        """测试导出到文件"""
        exporter = JSONExporter()
        data = {"name": "test"}
        output_path = tmp_path / "output.json"
        exporter.export(data, str(output_path))
        assert output_path.exists()
        with open(output_path) as f:
            assert json.load(f) == data

    def test_export_report(self):
        """测试导出报告对象"""
        exporter = JSONExporter()
        report = create_sample_report()
        result = exporter.export_report(report)
        data = json.loads(result)
        assert data["indicator_name"] == "平均住院日"

    def test_export_batch(self):
        """测试批量导出"""
        exporter = JSONExporter()
        reports = [create_sample_report(), create_sample_report()]
        result = exporter.export_batch(reports)
        data = json.loads(result)
        assert len(data) == 2


class TestCSVExporter:
    """CSV导出器测试"""

    def test_export_simple(self):
        """测试简单导出"""
        exporter = CSVExporter()
        data = [{"name": "test", "value": 123}]
        result = exporter.export(data)
        assert "name,value" in result
        assert "test,123" in result

    def test_export_nested_dict(self):
        """测试嵌套字典展平"""
        exporter = CSVExporter()
        data = [{"outer": {"inner": "value"}}]
        result = exporter.export(data)
        assert "outer_inner" in result

    def test_export_to_file(self, tmp_path):
        """测试导出到文件"""
        exporter = CSVExporter()
        data = [{"name": "test"}]
        output_path = tmp_path / "output.csv"
        exporter.export(data, str(output_path))
        assert output_path.exists()

    def test_export_reports(self):
        """测试导出报告列表"""
        exporter = CSVExporter()
        reports = [create_sample_report()]
        result = exporter.export_reports(reports)
        assert "平均住院日" in result
        assert "计算起点" in result

    def test_custom_delimiter(self):
        """测试自定义分隔符"""
        exporter = CSVExporter(delimiter=';')
        data = [{"name": "test", "value": 123}]
        result = exporter.export(data)
        assert "name;value" in result


class TestMarkdownExporter:
    """Markdown导出器测试"""

    def test_export_single_report(self):
        """测试导出单个报告"""
        exporter = MarkdownExporter(include_toc=False)
        report = create_sample_report()
        result = exporter.export([report])
        assert "# 病案首页指标口径差异台账" in result
        assert "平均住院日" in result
        assert "重大差异" in result

    def test_export_with_toc(self):
        """测试带目录导出"""
        exporter = MarkdownExporter(include_toc=True)
        report = create_sample_report()
        result = exporter.export([report])
        assert "## 目录" in result
        assert "平均住院日" in result

    def test_export_to_file(self, tmp_path):
        """测试导出到文件"""
        exporter = MarkdownExporter()
        reports = [create_sample_report()]
        output_path = tmp_path / "output.md"
        exporter.export(reports, str(output_path))
        assert output_path.exists()

    def test_export_single(self):
        """测试导出单个报告（便捷方法）"""
        exporter = MarkdownExporter(include_toc=False)
        report = create_sample_report()
        result = exporter.export_single(report)
        assert "# 病案首页指标口径差异台账" in result
        assert "平均住院日" in result

    def test_escape_special_chars(self):
        """测试特殊字符转义"""
        exporter = MarkdownExporter()
        text = r"测试 *粗体* 和 `代码`"
        result = exporter._escape_markdown(text)
        assert r"\*" in result
        assert r"\`" in result
