"""口径库加载器单元测试"""

import os
import json
import pytest
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.caliber_loader import (
    CaliberLibrary,
    CaliberLoadError,
    CaliberValidationError,
    IndicatorCaliber,
    DifferencePoint
)


class TestCaliberLibrary:
    """口径库加载器测试"""

    @pytest.fixture
    def sample_data(self, tmp_path):
        """创建临时测试数据"""
        data = {
            "indicators": [
                {
                    "name": "测试指标",
                    "medical_insurance_definition": {
                        "description": "医保口径说明"
                    },
                    "medical_record_definition": {
                        "description": "病案口径说明"
                    },
                    "difference_points": [
                        {
                            "field": "计算起点",
                            "insurance_value": "入院当日",
                            "record_value": "入院次日",
                            "description": "差异说明"
                        }
                    ],
                    "formulas": {
                        "insurance_formula": "公式1",
                        "record_formula": "公式2"
                    },
                    "policy_reference": "政策依据"
                }
            ],
            "metadata": {
                "version": "1.0.0",
                "description": "测试数据"
            }
        }
        data_file = tmp_path / "test_indicators.json"
        data_file.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
        return str(data_file)

    def test_load_success(self, sample_data):
        """测试成功加载"""
        loader = CaliberLibrary(sample_data)
        result = loader.load()
        assert result is loader
        assert len(loader.list_indicators()) == 1
        assert loader.list_indicators()[0] == "测试指标"

    def test_load_file_not_found(self):
        """测试文件不存在"""
        loader = CaliberLibrary("/nonexistent/path/indicators.json")
        with pytest.raises(CaliberLoadError):
            loader.load()

    def test_get_indicator_found(self, sample_data):
        """测试查找存在的指标"""
        loader = CaliberLibrary(sample_data)
        loader.load()
        indicator = loader.get_indicator("测试指标")
        assert indicator is not None
        assert indicator.name == "测试指标"

    def test_get_indicator_not_found(self, sample_data):
        """测试查找不存在的指标"""
        loader = CaliberLibrary(sample_data)
        loader.load()
        indicator = loader.get_indicator("不存在")
        assert indicator is None

    def test_validate_success(self, sample_data):
        """测试验证通过"""
        loader = CaliberLibrary(sample_data)
        loader.load()
        is_valid, errors = loader.validate()
        assert is_valid is True
        assert len(errors) == 0

    def test_get_metadata(self, sample_data):
        """测试获取元数据"""
        loader = CaliberLibrary(sample_data)
        loader.load()
        metadata = loader.get_metadata()
        assert metadata["version"] == "1.0.0"


class TestDifferencePoint:
    """差异点测试"""

    def test_from_dict(self):
        """测试从字典创建"""
        data = {
            "field": "计算起点",
            "insurance_value": "入院当日",
            "record_value": "入院次日",
            "description": "差异说明"
        }
        dp = DifferencePoint.from_dict(data)
        assert dp.field == "计算起点"
        assert dp.insurance_value == "入院当日"
        assert dp.record_value == "入院次日"
        assert dp.description == "差异说明"


class TestIndicatorCaliber:
    """指标口径测试"""

    def test_from_dict(self):
        """测试从字典创建"""
        data = {
            "name": "平均住院日",
            "medical_insurance_definition": {"description": "医保口径"},
            "medical_record_definition": {"description": "病案口径"},
            "difference_points": [
                {
                    "field": "计算起点",
                    "insurance_value": "入院当日",
                    "record_value": "入院次日",
                    "description": "差异"
                }
            ],
            "formulas": {"insurance_formula": "公式1", "record_formula": "公式2"},
            "policy_reference": "政策依据"
        }
        ic = IndicatorCaliber.from_dict(data)
        assert ic.name == "平均住院日"
        assert len(ic.difference_points) == 1
        assert ic.difference_points[0].field == "计算起点"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])