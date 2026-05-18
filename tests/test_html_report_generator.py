"""HTML报告生成器测试"""

import os
import json
import tempfile
import pytest
from datetime import datetime

# 添加项目根目录到路径以便于导入
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.html_report_generator import HtmlReportGenerator, HtmlReportGeneratorError
from src.report_generator import ReportData


class TestHtmlReportGenerator:
    """HTML报告生成器测试类"""

    @pytest.fixture
    def template_dir(self):
        """获取模板目录"""
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        return os.path.join(base_dir, 'templates')

    @pytest.fixture
    def sample_indicator(self):
        """创建示例指标数据"""
        return {
            'name': '平均住院日',
            'insurance_def': {
                '计算起点': '入院当日',
                '统计周期': '自然日',
                '包含节假日': '是'
            },
            'record_def': {
                '计算起点': '入院次日',
                '统计周期': '工作日',
                '包含节假日': '否'
            },
            'field_diffs': [
                {
                    'field': '计算起点',
                    'insurance_value': '入院当日',
                    'record_value': '入院次日',
                    'description': '医保从入院当日起算，病案从入院次日起算',
                    'diff_level': 'major'
                },
                {
                    'field': '统计周期',
                    'insurance_value': '自然日',
                    'record_value': '工作日',
                    'description': '医保按自然日，病案按工作日',
                    'diff_level': 'general'
                }
            ],
            'overall_level': 'major',
            'summary': '平均住院日：重大差异（计算起点和统计周期均不同）'
        }

    @pytest.fixture
    def sample_report_data(self, sample_indicator):
        """创建示例报告数据"""
        return ReportData(
            title='病案首页指标口径差异台账',
            indicators=[sample_indicator],
            summary={
                'total': 1,
                'major': 1,
                'general': 0,
                'minor': 0,
                'major_ratio': 100,
                'general_ratio': 0,
                'minor_ratio': 0
            },
            timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        )

    def test_init_default(self, template_dir):
        """测试默认初始化"""
        generator = HtmlReportGenerator()
        assert generator.template_dir == template_dir
        assert generator.output_path is None

    def test_init_with_custom_paths(self, template_dir):
        """测试自定义路径初始化"""
        custom_template_dir = os.path.join(template_dir, '..', 'templates')
        custom_output = '/tmp/output.html'

        generator = HtmlReportGenerator(
            template_dir=template_dir,
            output_path=custom_output
        )

        assert generator.template_dir == template_dir
        assert generator.output_path == custom_output

    def test_generate_invalid_template_dir(self):
        """测试无效模板目录在生成时抛出错误"""
        with tempfile.TemporaryDirectory() as tmpdir:
            # 创建空目录
            empty_dir = os.path.join(tmpdir, 'empty_templates')
            os.makedirs(empty_dir, exist_ok=True)

            generator = HtmlReportGenerator(template_dir=empty_dir)
            data = ReportData(
                title='Test',
                indicators=[{'name': 'Test', 'insurance_def': {}, 'record_def': {}, 'field_diffs': [], 'overall_level': 'minor'}],
                summary={'total': 1, 'major': 0, 'general': 0, 'minor': 1}
            )

            # 应该在generate时抛出错误（而不是init时）
            with pytest.raises(HtmlReportGeneratorError):
                generator.generate(data)

    def test_validate_data_valid(self, sample_report_data, template_dir):
        """测试有效数据验证"""
        generator = HtmlReportGenerator(template_dir=template_dir)
        is_valid, errors = generator.validate_data(sample_report_data)
        assert is_valid
        assert len(errors) == 0

    def test_validate_data_empty_title(self, sample_indicator, template_dir):
        """测试空标题验证"""
        data = ReportData(
            title='',
            indicators=[sample_indicator],
            summary={'total': 1, 'major': 1, 'general': 0, 'minor': 0}
        )
        generator = HtmlReportGenerator(template_dir=template_dir)
        is_valid, errors = generator.validate_data(data)
        assert not is_valid
        assert any('标题' in e for e in errors)

    def test_validate_data_empty_indicators(self, template_dir):
        """测试空指标列表验证"""
        data = ReportData(
            title='Test',
            indicators=[],
            summary={'total': 0, 'major': 0, 'general': 0, 'minor': 0}
        )
        generator = HtmlReportGenerator(template_dir=template_dir)
        is_valid, errors = generator.validate_data(data)
        assert not is_valid
        assert any('指标' in e for e in errors)

    def test_generate_basic(self, sample_report_data, template_dir):
        """测试基本报告生成"""
        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = os.path.join(tmpdir, 'test_report.html')
            generator = HtmlReportGenerator(template_dir=template_dir, output_path=output_path)

            result = generator.generate(sample_report_data)

            assert result == output_path
            assert os.path.exists(output_path)

            # 验证HTML内容
            with open(output_path, 'r', encoding='utf-8') as f:
                content = f.read()
                assert '<!DOCTYPE html>' in content or '<html' in content
                assert '病案首页指标口径差异台账' in content

    def test_generate_creates_directory(self, sample_report_data, template_dir):
        """测试生成报告时自动创建目录"""
        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = os.path.join(tmpdir, 'subdir', 'nested', 'report.html')
            generator = HtmlReportGenerator(template_dir=template_dir, output_path=output_path)

            result = generator.generate(sample_report_data)

            assert result == output_path
            assert os.path.exists(output_path)

    def test_format_output_returns_html_string(self, sample_report_data, template_dir):
        """测试格式化输出返回HTML字符串"""
        generator = HtmlReportGenerator(template_dir=template_dir)
        html_string = generator.format_output(sample_report_data)

        assert isinstance(html_string, str)
        assert '<!DOCTYPE html>' in html_string or '<html' in html_string
        assert '病案首页指标口径差异台账' in html_string

    def test_preprocess_indicators_for_html(self, sample_indicator, template_dir):
        """测试指标数据预处理"""
        generator = HtmlReportGenerator(template_dir=template_dir)
        result = generator._preprocess_indicators_for_html([sample_indicator])

        assert len(result) == 1
        assert result[0]['name'] == '平均住院日'
        assert 'overall_level' in result[0]
        assert 'field_diffs' in result[0]
        assert 'insurance_score' in result[0]
        assert 'record_score' in result[0]

    def test_ensure_html_fields_adds_missing_fields(self, template_dir):
        """测试确保HTML字段存在"""
        generator = HtmlReportGenerator(template_dir=template_dir)
        ind_dict = {'name': 'test'}

        generator._ensure_html_fields(ind_dict)

        assert 'overall_level' in ind_dict
        assert ind_dict['overall_level'] == 'minor'
        assert 'field_diffs' in ind_dict
        assert 'insurance_score' in ind_dict
        assert 'record_score' in ind_dict

    def test_calculate_score_major(self, template_dir):
        """测试重大差异评分计算"""
        generator = HtmlReportGenerator(template_dir=template_dir)

        score_insurance = generator._calculate_score('major', 'insurance')
        score_record = generator._calculate_score('major', 'record')

        assert score_insurance <= 35
        assert score_record <= 40

    def test_calculate_score_general(self, template_dir):
        """测试一般差异评分计算"""
        generator = HtmlReportGenerator(template_dir=template_dir)

        score = generator._calculate_score('general', 'insurance')
        assert 40 <= score <= 60

    def test_calculate_score_minor(self, template_dir):
        """测试轻微差异评分计算"""
        generator = HtmlReportGenerator(template_dir=template_dir)

        score = generator._calculate_score('minor', 'insurance')
        assert score >= 70

    def test_validate_html_file_valid(self, sample_report_data, template_dir):
        """测试验证有效HTML文件"""
        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = os.path.join(tmpdir, 'report.html')
            generator = HtmlReportGenerator(template_dir=template_dir, output_path=output_path)
            generator.generate(sample_report_data)

            is_valid, message = HtmlReportGenerator.validate_html_file(output_path)
            assert is_valid
            assert '验证通过' in message

    def test_validate_html_file_not_exists(self):
        """测试验证不存在的HTML文件"""
        is_valid, message = HtmlReportGenerator.validate_html_file('/nonexistent/file.html')
        assert not is_valid
        assert '不存在' in message

    def test_generate_with_multiple_indicators(self, template_dir):
        """测试多指标报告生成"""
        indicators = [
            {
                'name': '平均住院日',
                'insurance_def': {'计算起点': '入院当日'},
                'record_def': {'计算起点': '入院次日'},
                'field_diffs': [],
                'overall_level': 'major',
                'summary': 'Test'
            },
            {
                'name': '手术占比',
                'insurance_def': {'手术分类': '含操作'},
                'record_def': {'手术分类': '仅手术'},
                'field_diffs': [],
                'overall_level': 'general',
                'summary': 'Test 2'
            }
        ]

        data = ReportData(
            title='测试报告',
            indicators=indicators,
            summary={'total': 2, 'major': 1, 'general': 1, 'minor': 0}
        )

        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = os.path.join(tmpdir, 'multi_report.html')
            generator = HtmlReportGenerator(template_dir=template_dir, output_path=output_path)

            result = generator.generate(data)

            with open(output_path, 'r', encoding='utf-8') as f:
                content = f.read()
                assert '平均住院日' in content
                assert '手术占比' in content

    def test_generate_invalid_data(self, template_dir):
        """测试无效数据生成"""
        data = ReportData(
            title='',
            indicators=[],
            summary={}
        )

        generator = HtmlReportGenerator(template_dir=template_dir)

        with pytest.raises(HtmlReportGeneratorError) as exc_info:
            generator.generate(data)

        assert '验证失败' in str(exc_info.value)


class TestHtmlReportGeneratorEdgeCases:
    """HTML报告生成器边界情况测试"""

    @pytest.fixture
    def template_dir(self):
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        return os.path.join(base_dir, 'templates')

    def test_missing_indicator_fields(self, template_dir):
        """测试缺少字段的指标"""
        incomplete_indicator = {'name': '测试指标'}

        generator = HtmlReportGenerator(template_dir=template_dir)
        result = generator._preprocess_indicators_for_html([incomplete_indicator])

        assert len(result) == 1
        assert result[0]['overall_level'] == 'minor'

    def test_none_indicator_values(self, template_dir):
        """测试None值处理"""
        indicator = {
            'name': '测试',
            'insurance_def': None,
            'record_def': None,
            'field_diffs': None,
            'overall_level': None
        }

        generator = HtmlReportGenerator(template_dir=template_dir)
        result = generator._preprocess_indicators_for_html([indicator])

        assert len(result) == 1
        assert result[0]['overall_level'] == 'minor'

    def test_generate_with_empty_template_dir(self):
        """测试空模板目录在生成时抛出错误"""
        with tempfile.TemporaryDirectory() as tmpdir:
            empty_dir = os.path.join(tmpdir, 'empty_templates')
            os.makedirs(empty_dir, exist_ok=True)

            generator = HtmlReportGenerator(template_dir=empty_dir)
            data = ReportData(
                title='Test',
                indicators=[{'name': 'Test', 'insurance_def': {}, 'record_def': {}, 'field_diffs': [], 'overall_level': 'minor'}],
                summary={'total': 1, 'major': 0, 'general': 0, 'minor': 1}
            )

            # 应该在generate时抛出错误
            with pytest.raises(HtmlReportGeneratorError):
                generator.generate(data)