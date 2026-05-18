"""HTML报告生成器 - 基于jinja2模板生成可视化HTML报告"""

import json
import logging
import os
import uuid
from datetime import datetime
from typing import Any

from jinja2 import Environment, FileSystemLoader, select_autoescape, TemplateNotFound

from .report_generator import ReportGenerator, ReportData, ReportGenerationError

logger = logging.getLogger(__name__)

DEFAULT_HISTORY_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data', 'report_history.json')


class HtmlReportGeneratorError(ReportGenerationError):
    """HTML报告生成异常"""
    pass


class HtmlReportGenerator(ReportGenerator):
    """HTML报告生成器 - 将差异计算结果填充到HTML模板"""

    DEFAULT_TEMPLATE_NAME = "report_template.html"
    DEFAULT_OUTPUT_PATH = "output/report.html"

    def __init__(self, template_dir: str = None, output_path: str = None):
        """
        初始化HTML报告生成器

        Args:
            template_dir: 模板目录路径（可选，默认使用项目templates/目录）
            output_path: 输出文件路径（可选）
        """
        super().__init__(output_path)

        if template_dir is None:
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            template_dir = os.path.join(base_dir, 'templates')

        if not os.path.exists(template_dir):
            raise HtmlReportGeneratorError(f"模板目录不存在: {template_dir}")

        self.template_dir = template_dir

        # 初始化Jinja2环境
        self.env = Environment(
            loader=FileSystemLoader(template_dir),
            autoescape=select_autoescape(['html', 'xml']),
            trim_blocks=True,
            lstrip_blocks=True
        )

        # 注册自定义过滤器
        self.env.filters['to_json'] = lambda v: json.dumps(v, ensure_ascii=False)

    def _record_to_history(self, report_type: str, indicator_count: int, output_path: str,
                          format: str, parameters: dict, summary: dict) -> str:
        """
        记录报告生成历史

        Args:
            report_type: 报告类型
            indicator_count: 指标数量
            output_path: 输出路径
            format: 输出格式
            parameters: 参数
            summary: 摘要

        Returns:
            记录ID
        """
        try:
            from tools.report_history import add_record
            record_id = add_record(
                report_type=report_type,
                indicator_count=indicator_count,
                output_path=output_path,
                format=format,
                parameters=parameters,
                summary=summary,
                history_path=DEFAULT_HISTORY_PATH
            )
            logger.info(f"已记录到历史: {record_id}")
            return record_id
        except Exception as e:
            logger.warning(f"记录历史失败: {e}")
            return ""

    def generate(self, data: ReportData) -> str:
        """
        生成HTML报告

        Args:
            data: ReportData对象

        Returns:
            生成的HTML文件路径

        Raises:
            HtmlReportGeneratorError: 当报告生成失败时
        """
        logger.info(f"开始生成HTML报告: {data.title}")
        # 验证数据
        is_valid, errors = self.validate_data(data)
        if not is_valid:
            logger.error(f"数据验证失败: {errors}")
            raise HtmlReportGeneratorError(f"数据验证失败: {', '.join(errors)}")

        try:
            # 加载模板
            template = self.env.get_template(self.DEFAULT_TEMPLATE_NAME)

            # 预处理指标数据
            indicators_data = self._preprocess_indicators_for_html(data.indicators)

            # 构建渲染上下文
            context = {
                'title': data.title,
                'timestamp': self._format_timestamp(data.timestamp),
                'indicators': indicators_data,
                'indicators_json': json.dumps(indicators_data, ensure_ascii=False),
                'summary': data.summary,
                'metadata': data.metadata
            }

            # 渲染模板
            html_content = template.render(**context)

            # 确保输出目录存在
            output_path = self.output_path or self.DEFAULT_OUTPUT_PATH
            output_dir = os.path.dirname(output_path)
            if output_dir and not os.path.exists(output_dir):
                os.makedirs(output_dir, exist_ok=True)

            # 写入文件
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(html_content)

            # 记录到历史
            summary_dict = data.summary if isinstance(data.summary, dict) else {}
            self._record_to_history(
                report_type="html",
                indicator_count=len(indicators_data),
                output_path=output_path,
                format="html",
                parameters={"title": data.title},
                summary=summary_dict
            )

            return output_path

        except TemplateNotFound:
            raise HtmlReportGeneratorError(f"模板文件不存在: {self.DEFAULT_TEMPLATE_NAME}")
        except Exception as e:
            raise HtmlReportGeneratorError(f"报告生成失败: {e}")

    def format_output(self, data: ReportData) -> str:
        """
        格式化HTML输出（返回HTML字符串而非写入文件）

        Args:
            data: ReportData对象

        Returns:
            格式化后的HTML字符串
        """
        # 验证数据
        is_valid, errors = self.validate_data(data)
        if not is_valid:
            raise HtmlReportGeneratorError(f"数据验证失败: {', '.join(errors)}")

        try:
            template = self.env.get_template(self.DEFAULT_TEMPLATE_NAME)

            indicators_data = self._preprocess_indicators_for_html(data.indicators)

            context = {
                'title': data.title,
                'timestamp': self._format_timestamp(data.timestamp),
                'indicators': indicators_data,
                'indicators_json': json.dumps(indicators_data, ensure_ascii=False),
                'summary': data.summary,
                'metadata': data.metadata
            }

            return template.render(**context)

        except Exception as e:
            raise HtmlReportGeneratorError(f"格式化输出失败: {e}")

    def _preprocess_indicators_for_html(self, indicators: list[Any]) -> list[dict]:
        """
        预处理指标数据为HTML所需的格式

        Args:
            indicators: 指标列表

        Returns:
            字典列表
        """
        result = []
        for ind in indicators:
            if hasattr(ind, 'to_dict'):
                ind_dict = ind.to_dict()
            elif isinstance(ind, dict):
                ind_dict = ind.copy()
            else:
                continue

            # 兼容 DiscrepancyReport.to_dict() 的字段名（indicator_name -> name）
            if 'indicator_name' in ind_dict and 'name' not in ind_dict:
                ind_dict['name'] = ind_dict.pop('indicator_name')

            # 确保字段存在
            self._ensure_html_fields(ind_dict)
            result.append(ind_dict)

        return result

    def _ensure_html_fields(self, ind_dict: dict) -> None:
        """确保指标字典包含HTML渲染所需的字段"""
        # 确保overall_level存在
        if 'overall_level' not in ind_dict or ind_dict['overall_level'] is None:
            ind_dict['overall_level'] = 'minor'

        # 确保field_diffs存在
        if 'field_diffs' not in ind_dict or ind_dict['field_diffs'] is None:
            ind_dict['field_diffs'] = []

        # 处理insurance_def和record_def
        if 'insurance_def' not in ind_dict or ind_dict['insurance_def'] is None:
            ind_dict['insurance_def'] = {}
        if 'record_def' not in ind_dict or ind_dict['record_def'] is None:
            ind_dict['record_def'] = {}

        # 计算雷达图所需的口径评分（与 generate_radar_chart_data 保持一致）
        if 'insurance_score' not in ind_dict or 'record_score' not in ind_dict:
            level = self._normalize_level(ind_dict.get('overall_level', 'minor'))
            field_diffs = ind_dict.get('field_diffs', [])
            diff_count = len(field_diffs)

            if level == 'major':
                base_score = 35
            elif level == 'general':
                base_score = 55
            else:
                base_score = 80

            score_adjustment = min(diff_count * 3, 15)
            ins_score = min(base_score + score_adjustment, 95)
            rec_score = max(base_score - score_adjustment, 20)

            ind_dict['insurance_score'] = ins_score
            ind_dict['record_score'] = rec_score

    def _calculate_score(self, level: str, source: str) -> int:
        """
        计算口径评分（用于雷达图）

        Args:
            level: 差异等级
            source: 来源（insurance/record）

        Returns:
            评分（0-100）
        """
        if level == 'major':
            base = 30
        elif level == 'general':
            base = 50
        else:
            base = 80

        # 添加随机偏移使两个来源略有不同
        offset = 5 if source == 'record' else 0
        return max(10, min(95, base + offset))

    def generate_with_options(self, data: ReportData, inline_css: bool = True,
                             minify: bool = False) -> str:
        """
        使用选项生成HTML报告

        Args:
            data: ReportData对象
            inline_css: 是否内联CSS（方便离线查看）
            minify: 是否压缩HTML

        Returns:
            生成的HTML文件路径
        """
        # 目前先调用基本generate方法
        # 未来可扩展此方法以支持CSS内联和压缩
        return self.generate(data)

    @staticmethod
    def validate_html_file(file_path: str) -> tuple[bool, str]:
        """
        验证生成的HTML文件是否有效

        Args:
            file_path: HTML文件路径

        Returns:
            (是否有效, 错误信息)
        """
        if not os.path.exists(file_path):
            return False, f"文件不存在: {file_path}"

        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()

            # 基本验证
            if not content:
                return False, "文件内容为空"

            if '<!DOCTYPE html>' not in content and '<html' not in content:
                return False, "不是有效的HTML文件"

            if '</html>' not in content:
                return False, "HTML文件未正确关闭"

            return True, "验证通过"

        except Exception as e:
            return False, f"验证失败: {e}"

    def _normalize_level(self, level: str) -> str:
        """将中文差异等级转为英文"""
        if level in ('major', '重大差异'):
            return 'major'
        elif level in ('general', '一般差异'):
            return 'general'
        return 'minor'

    def generate_radar_chart_data(self, indicators: list[dict]) -> dict:
        """
        生成 ECharts 雷达图数据

        Args:
            indicators: 指标列表（字典格式）

        Returns:
            ECharts radar chart 配置数据（可直接用于 setOption）
        """
        if not indicators:
            return {}

        # 准备雷达图维度（指标名称）
        indicator_names = [ind.get('name', f'指标{i}') for i, ind in enumerate(indicators)]

        # 计算医保和病案口径评分
        # 评分逻辑：差异越大，两套口径评分差距越大
        insurance_data = []
        record_data = []

        for ind in indicators:
            level = self._normalize_level(ind.get('overall_level', 'minor'))
            field_diffs = ind.get('field_diffs', [])

            # 计算基础评分：差异越小，评分越高（口径越接近）
            if level == 'major':
                base_score = 35
            elif level == 'general':
                base_score = 55
            else:
                base_score = 80

            # 基于差异点数量微调
            diff_count = len(field_diffs)
            score_adjustment = min(diff_count * 3, 15)  # 最多调整15分

            # 医保和病案评分略有不同，增加对比度
            # 医保评分 = 基础分 + 调整
            ins_score = min(base_score + score_adjustment, 95)
            # 病案评分 = 基础分 - 调整（两套口径方向不同）
            rec_score = max(base_score - score_adjustment, 20)

            insurance_data.append(ins_score)
            record_data.append(rec_score)

        # 构建雷达图配置
        radar_config = {
            'tooltip': {
                'trigger': 'item',
                'formatter': lambda params: f"{params.name}: {params.value}"
            },
            'legend': {
                'data': ['医保口径', '病案口径'],
                'bottom': 10,
                'textStyle': {
                    'color': '#64748b'
                }
            },
            'radar': {
                'indicator': [
                    {'name': name, 'max': 100}
                    for name in indicator_names
                ],
                'shape': 'polygon',
                'splitNumber': 4,
                'axisName': {
                    'color': '#475569',
                    'fontSize': 12
                },
                'splitLine': {
                    'lineStyle': {
                        'color': '#e2e8f0'
                    }
                },
                'splitArea': {
                    'show': True,
                    'areaStyle': {
                        'color': ['#f8fafc', '#f1f5f9', '#e2e8f0', '#cbd5e1']
                    }
                },
                'axisLine': {
                    'lineStyle': {
                        'color': '#e2e8f0'
                    }
                }
            },
            'series': [
                {
                    'type': 'radar',
                    'data': [
                        {
                            'value': insurance_data,
                            'name': '医保口径',
                            'symbol': 'circle',
                            'symbolSize': 6,
                            'lineStyle': {
                                'color': '#0891b2',
                                'width': 2
                            },
                            'areaStyle': {
                                'color': 'rgba(8, 145, 178, 0.25)'
                            },
                            'itemStyle': {
                                'color': '#0891b2'
                            }
                        },
                        {
                            'value': record_data,
                            'name': '病案口径',
                            'symbol': 'circle',
                            'symbolSize': 6,
                            'lineStyle': {
                                'color': '#7c3aed',
                                'width': 2
                            },
                            'areaStyle': {
                                'color': 'rgba(124, 58, 237, 0.25)'
                            },
                            'itemStyle': {
                                'color': '#7c3aed'
                            }
                        }
                    ]
                }
            ]
        }

        return radar_config

    def generate_heatmap_data(self, indicators: list[dict]) -> dict:
        """
        生成差异热力图数据

        Args:
            indicators: 指标列表（字典格式）

        Returns:
            热力图配置数据
        """
        if not indicators:
            return {}

        # 热力图数据：指标名 x 差异等级
        heatmap_data = []
        for i, ind in enumerate(indicators):
            level = ind.get('overall_level', 'minor')
            level_score = {'major': 3, 'general': 2, 'minor': 1}.get(level, 1)
            heatmap_data.append([0, i, level_score])

        # 获取所有指标名称
        indicator_names = [ind.get('name', f'指标{i}') for i, ind in enumerate(indicators)]

        heatmap_config = {
            'tooltip': {
                'position': 'top',
                'formatter': lambda params: f"{indicator_names[params.value[1]]}: {params.value[2]}"
            },
            'grid': {
                'left': '3%',
                'right': '4%',
                'bottom': '3%',
                'containLabel': True
            },
            'xAxis': {
                'type': 'category',
                'data': ['差异等级'],
                'splitArea': {'show': False}
            },
            'yAxis': {
                'type': 'category',
                'data': indicator_names,
                'splitArea': {'show': False}
            },
            'visualMap': {
                'min': 1,
                'max': 3,
                'calculable': True,
                'inRange': {
                    'color': ['#22c55e', '#f59e0b', '#ef4444']
                },
                'text': ['高差异', '低差异'],
                'textStyle': {
                    'color': '#64748b'
                }
            },
            'series': [{
                'type': 'heatmap',
                'data': heatmap_data,
                'label': {
                    'show': True,
                    'formatter': lambda params: ['轻微', '一般', '重大'][params.value[2] - 1]
                },
                'emphasis': {
                    'itemStyle': {
                        'shadowBlur': 10,
                        'shadowColor': 'rgba(0, 0, 0, 0.5)'
                    }
                }
            }]
        }

        return heatmap_config