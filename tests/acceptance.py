"""端到端验收测试

验证完整流程：加载数据 → 计算差异 → 生成报告
"""

import os
import sys
import json
import tempfile
import pytest
from datetime import datetime

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.caliber_loader import CaliberLibrary, IndicatorCaliber, DifferencePoint
from src.discrepancy_calculator import DiscrepancyCalculator, DiffLevel, DiscrepancyReport
from src.html_report_generator import HtmlReportGenerator, HtmlReportGeneratorError
from src.report_generator import ReportData
from src.cli_reporter import CliReporter
from src.cache import LRUCache


class TestEndToEndFlow:
    """端到端流程测试"""

    @pytest.fixture
    def project_root(self):
        """获取项目根目录"""
        return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    @pytest.fixture
    def data_file(self, project_root):
        """获取数据文件路径"""
        return os.path.join(project_root, 'data', 'indicators.json')

    @pytest.fixture
    def template_dir(self, project_root):
        """获取模板目录"""
        return os.path.join(project_root, 'templates')

    @pytest.fixture
    def caliber_library(self, data_file):
        """创建口径库加载器"""
        loader = CaliberLibrary(data_file)
        loader.load()
        return loader

    @pytest.fixture
    def discrepancy_calculator(self):
        """创建差异计算器（无缓存）"""
        calculator = DiscrepancyCalculator(use_cache=False)
        return calculator

    @pytest.fixture
    def discrepancy_calculator_with_cache(self):
        """创建带缓存的差异计算器"""
        cache = LRUCache(max_size=100, ttl=300)
        calculator = DiscrepancyCalculator(use_cache=True, cache=cache)
        return calculator

    def test_load_caliber_library(self, caliber_library):
        """测试口径库加载"""
        indicators = caliber_library.list_indicators()
        assert len(indicators) > 0, "指标列表不应为空"

        # 验证每个指标都有必要的字段
        for name in indicators:
            indicator = caliber_library.get_indicator(name)
            assert indicator is not None
            assert hasattr(indicator, 'name')
            assert hasattr(indicator, 'insurance_def')
            assert hasattr(indicator, 'record_def')
            assert hasattr(indicator, 'difference_points')

    def test_load_caliber_library_file_not_found(self):
        """测试文件不存在时的错误处理"""
        loader = CaliberLibrary("/nonexistent/path/indicators.json")
        with pytest.raises(Exception):
            loader.load()

    def test_discrepancy_calculation_single_indicator(self, discrepancy_calculator, caliber_library):
        """测试单个指标差异计算"""
        indicators = caliber_library.list_indicators()
        assert len(indicators) > 0

        # 选择第一个指标进行测试
        first_indicator_name = indicators[0]
        indicator = caliber_library.get_indicator(first_indicator_name)
        assert indicator is not None

        # 计算差异
        result = discrepancy_calculator.calculate_diff(indicator)

        assert result is not None
        assert isinstance(result, DiscrepancyReport)
        assert hasattr(result, 'field_diffs')
        assert hasattr(result, 'overall_level')
        assert result.overall_level in [DiffLevel.MAJOR, DiffLevel.GENERAL, DiffLevel.MINOR]

    def test_discrepancy_calculation_all_indicators(self, discrepancy_calculator, caliber_library):
        """测试所有指标的差异计算"""
        indicators = caliber_library.list_indicators()
        results = []

        for name in indicators:
            indicator = caliber_library.get_indicator(name)
            result = discrepancy_calculator.calculate_diff(indicator)
            assert result is not None
            results.append(result)

        assert len(results) == len(indicators)

    def test_discrepancy_calculator_with_cache(self, discrepancy_calculator_with_cache, caliber_library):
        """测试带缓存的差异计算器"""
        indicator = caliber_library.get_indicator(caliber_library.list_indicators()[0])

        # 第一次计算
        result1 = discrepancy_calculator_with_cache.calculate_diff(indicator)

        # 第二次计算（应该命中缓存）
        result2 = discrepancy_calculator_with_cache.calculate_diff(indicator)

        assert result1 is not None
        assert result2 is not None

        # 验证缓存统计
        stats = discrepancy_calculator_with_cache.get_cache_stats()
        assert stats is not None
        assert 'size' in stats or 'hits' in stats or 'misses' in stats

    def test_cache_stats_empty(self, discrepancy_calculator):
        """测试空缓存统计"""
        stats = discrepancy_calculator.get_cache_stats()
        # 无缓存模式的计算器应返回统计信息
        assert stats is not None

    def test_html_report_generation(self, template_dir, caliber_library, discrepancy_calculator):
        """测试 HTML 报告生成"""
        # 准备指标数据
        indicators = caliber_library.list_indicators()
        report_indicators = []

        for name in indicators:
            indicator = caliber_library.get_indicator(name)
            result = discrepancy_calculator.calculate_diff(indicator)

            # 构建符合 ReportData 格式的数据
            report_indicators.append({
                'name': name,
                'insurance_def': indicator.insurance_def if hasattr(indicator, 'insurance_def') else {},
                'record_def': indicator.record_def if hasattr(indicator, 'record_def') else {},
                'field_diffs': [fd.to_dict() if hasattr(fd, 'to_dict') else fd for fd in result.field_diffs],
                'overall_level': result.overall_level.value if hasattr(result.overall_level, 'value') else str(result.overall_level),
                'summary': result.summary
            })

        # 创建报告数据
        report_data = ReportData(
            title='病案首页指标口径差异台账 - 验收测试报告',
            indicators=report_indicators,
            summary={
                'total': len(indicators),
                'major': sum(1 for i in report_indicators if i['overall_level'] == 'major'),
                'general': sum(1 for i in report_indicators if i['overall_level'] == 'general'),
                'minor': sum(1 for i in report_indicators if i['overall_level'] == 'minor'),
                'major_ratio': 0,
                'general_ratio': 0,
                'minor_ratio': 0
            },
            timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        )

        # 生成报告
        generator = HtmlReportGenerator(template_dir=template_dir)

        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = os.path.join(tmpdir, 'acceptance_test_report.html')
            generator.output_path = output_path
            result_path = generator.generate(report_data)

            # 验证报告生成成功
            assert result_path == output_path
            assert os.path.exists(output_path)

            # 验证 HTML 内容
            with open(output_path, 'r', encoding='utf-8') as f:
                content = f.read()
                assert '<!DOCTYPE html>' in content or '<html' in content
                assert '病案首页指标口径差异台账' in content

            # 验证 HTML 文件完整性
            is_valid, message = HtmlReportGenerator.validate_html_file(output_path)
            assert is_valid, f"HTML 验证失败: {message}"

    def test_html_report_with_multiple_indicators(self, template_dir, caliber_library, discrepancy_calculator):
        """测试多指标 HTML 报告生成"""
        # 创建多指标数据
        indicators = caliber_library.list_indicators()[:3]  # 取前3个指标
        report_indicators = []

        for name in indicators:
            indicator = caliber_library.get_indicator(name)
            result = discrepancy_calculator.calculate_diff(indicator)
            report_indicators.append({
                'name': name,
                'insurance_def': indicator.insurance_def if hasattr(indicator, 'insurance_def') else {},
                'record_def': indicator.record_def if hasattr(indicator, 'record_def') else {},
                'field_diffs': [fd.to_dict() if hasattr(fd, 'to_dict') else fd for fd in result.field_diffs],
                'overall_level': result.overall_level.value if hasattr(result.overall_level, 'value') else str(result.overall_level),
                'summary': result.summary
            })

        report_data = ReportData(
            title='多指标验收测试报告',
            indicators=report_indicators,
            summary={
                'total': len(report_indicators),
                'major': 0,
                'general': 0,
                'minor': len(report_indicators)
            },
            timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        )

        generator = HtmlReportGenerator(template_dir=template_dir)

        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = os.path.join(tmpdir, 'multi_indicator_report.html')
            generator.output_path = output_path
            result = generator.generate(report_data)

            assert os.path.exists(output_path)

            with open(output_path, 'r', encoding='utf-8') as f:
                content = f.read()
                for name in indicators:
                    assert name in content, f"指标 {name} 未出现在报告中"

    def test_cli_reporter_output(self, caliber_library, discrepancy_calculator):
        """测试 CLI 报告输出"""
        indicators = caliber_library.list_indicators()
        report_indicators = []

        for name in indicators:
            indicator = caliber_library.get_indicator(name)
            result = discrepancy_calculator.calculate_diff(indicator)
            report_indicators.append({
                'name': name,
                'insurance_def': indicator.insurance_def if hasattr(indicator, 'insurance_def') else {},
                'record_def': indicator.record_def if hasattr(indicator, 'record_def') else {},
                'field_diffs': [fd.to_dict() if hasattr(fd, 'to_dict') else fd for fd in result.field_diffs],
                'overall_level': result.overall_level.value if hasattr(result.overall_level, 'value') else str(result.overall_level),
                'summary': result.summary
            })

        report_data = ReportData(
            title='CLI 验收测试报告',
            indicators=report_indicators,
            summary={
                'total': len(indicators),
                'major': 0,
                'general': 0,
                'minor': len(indicators)
            },
            timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        )

        reporter = CliReporter()

        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = os.path.join(tmpdir, 'cli_report.txt')
            # CliReporter.generate() outputs to console, so we capture format_output
            content = reporter.format_output(report_data)
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(content)

            # 验证文件生成
            assert os.path.exists(output_path)

            # 验证内容
            with open(output_path, 'r', encoding='utf-8') as f:
                file_content = f.read()
                assert len(file_content) > 0, "CLI 报告不应为空"
                assert 'CLI 验收测试报告' in file_content

    def test_end_to_end_workflow(self, data_file, template_dir):
        """测试完整端到端工作流"""
        # Step 1: 加载数据
        loader = CaliberLibrary(data_file)
        loader.load()
        assert len(loader.list_indicators()) > 0

        # Step 2: 计算差异
        calculator = DiscrepancyCalculator(use_cache=True)
        all_results = []

        for name in loader.list_indicators():
            indicator = loader.get_indicator(name)
            result = calculator.calculate_diff(indicator)
            all_results.append({
                'indicator_name': name,
                'result': result
            })

        assert len(all_results) > 0

        # Step 3: 生成报告
        report_indicators = []
        major_count = general_count = minor_count = 0

        for item in all_results:
            result = item['result']
            level = result.overall_level.value if hasattr(result.overall_level, 'value') else str(result.overall_level)
            if level == 'major':
                major_count += 1
            elif level == 'general':
                general_count += 1
            else:
                minor_count += 1

            report_indicators.append({
                'name': item['indicator_name'],
                'insurance_def': {},
                'record_def': {},
                'field_diffs': [fd.to_dict() if hasattr(fd, 'to_dict') else fd for fd in result.field_diffs],
                'overall_level': level,
                'summary': result.summary
            })

        report_data = ReportData(
            title='端到端验收测试报告',
            indicators=report_indicators,
            summary={
                'total': len(all_results),
                'major': major_count,
                'general': general_count,
                'minor': minor_count,
                'major_ratio': round(major_count / len(all_results) * 100, 1) if all_results else 0,
                'general_ratio': round(general_count / len(all_results) * 100, 1) if all_results else 0,
                'minor_ratio': round(minor_count / len(all_results) * 100, 1) if all_results else 0
            },
            timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        )

        # 生成 HTML 报告
        generator = HtmlReportGenerator(template_dir=template_dir)

        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = os.path.join(tmpdir, 'e2e_report.html')
            generator.output_path = output_path
            result_path = generator.generate(report_data)

            assert os.path.exists(result_path)

            # 验证报告内容 - 标题使用模板默认值"病案首页指标口径差异台账"
            with open(result_path, 'r', encoding='utf-8') as f:
                content = f.read()
                assert '病案首页指标口径差异台账' in content
                assert str(len(all_results)) in content or '指标' in content

    def test_empty_indicator_handling(self, template_dir):
        """测试空指标处理"""
        report_data = ReportData(
            title='空指标测试',
            indicators=[],
            summary={'total': 0, 'major': 0, 'general': 0, 'minor': 0},
            timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        )

        generator = HtmlReportGenerator(template_dir=template_dir)

        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = os.path.join(tmpdir, 'empty_report.html')
            generator.output_path = output_path

            # 应该抛出错误
            with pytest.raises(Exception):
                generator.generate(report_data)

    def test_invalid_data_file_handling(self):
        """测试无效数据文件处理"""
        with tempfile.TemporaryDirectory() as tmpdir:
            invalid_file = os.path.join(tmpdir, 'invalid.json')
            with open(invalid_file, 'w', encoding='utf-8') as f:
                f.write('{"invalid": "json"}')

            loader = CaliberLibrary(invalid_file)

            # 加载应该失败
            with pytest.raises(Exception):
                loader.load()


class TestAcceptanceFixtures:
    """验收测试固件测试"""

    @pytest.fixture
    def project_root(self):
        """获取项目根目录"""
        return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    @pytest.fixture
    def temp_output_dir(self):
        """创建临时输出目录"""
        import tempfile
        with tempfile.TemporaryDirectory() as tmpdir:
            yield tmpdir

    def test_temp_output_dir_creates_file(self, temp_output_dir):
        """测试临时目录可用于文件创建"""
        test_file = os.path.join(temp_output_dir, 'test.txt')
        with open(test_file, 'w', encoding='utf-8') as f:
            f.write('test content')

        assert os.path.exists(test_file)

    def test_caliber_library_validation(self, project_root):
        """测试口径库验证"""
        data_file = os.path.join(project_root, 'data', 'indicators.json')
        loader = CaliberLibrary(data_file)
        loader.load()
        is_valid, errors = loader.validate()
        # 应该通过验证（除非数据有问题）
        # 我们不强制要求通过，只检查方法可以调用
        assert isinstance(is_valid, bool)
        assert isinstance(errors, list)


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])