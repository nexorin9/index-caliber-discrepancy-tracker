#!/usr/bin/env python3
"""示例数据生成器 - 生成模拟的医保和病案数据样例

用于演示和测试，包含：
- 模拟医院基础数据
- 模拟指标原始值
- 预期差异结果

使用方法:
    python generate_sample_data.py           # 生成所有示例数据
    python generate_sample_data.py --csv     # 同时生成 CSV 格式
    python generate_sample_data.py --indicator 平均住院日  # 只生成特定指标
"""

import json
import csv
import os
import argparse
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional

# 默认输出目录
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SAMPLE_DIR = os.path.join(SCRIPT_DIR, 'sample')
OUTPUT_DIR = SAMPLE_DIR


def generate_hospital_info() -> Dict[str, Any]:
    """生成模拟医院基础信息"""
    return {
        "hospital_name": "某市人民医院",
        "hospital_level": "三级甲等",
        "bed_count": 1200,
        "location": "某省某市",
        "data_period": "2026年第一季度",
        "report_date": datetime.now().strftime("%Y-%m-%d")
    }


def generate_indicator_values(indicator_name: str) -> Dict[str, Any]:
    """生成指定指标的模拟原始值

    Args:
        indicator_name: 指标名称

    Returns:
        包含医保和病案两套数据的字典
    """
    generators = {
        "平均住院日": _generate_avg_stay_values,
        "手术占比": _generate_surgery_ratio_values,
        "抗菌药物使用率": _generate_antibiotic_values,
        "DRG入组率": _generate_drg_rate_values,
        "次均费用": _generate_avg_cost_values,
        "床位使用率": _generate_bed_occupancy_values,
    }

    generator = generators.get(indicator_name)
    if generator:
        return generator()
    return {}


def _generate_avg_stay_values() -> Dict[str, Any]:
    """生成平均住院日模拟数据"""
    return {
        "indicator": "平均住院日",
        "medical_insurance": {
            "total_patient_days": 48600,
            "discharged_patients": 1800,
            "calculated_value": 27.0,
            "unit": "天",
            "data_source": "医保结算系统",
            "calculation_note": "含入院当天，从入院当日起算"
        },
        "medical_record": {
            "total_patient_days": 45900,
            "discharged_patients": 1800,
            "calculated_value": 25.5,
            "unit": "天",
            "data_source": "病案首页",
            "calculation_note": "不含入院当天，从入院次日起算"
        },
        "expected_diff": {
            "difference": 1.5,
            "difference_rate": 5.9,
            "reason": "医保含入院当天1天，病案不含"
        }
    }


def _generate_surgery_ratio_values() -> Dict[str, Any]:
    """生成手术占比模拟数据"""
    return {
        "indicator": "手术占比",
        "medical_insurance": {
            "surgery_patients": 648,
            "total_patients": 1800,
            "calculated_value": 36.0,
            "unit": "%",
            "data_source": "医保结算清单",
            "calculation_note": "含介入手术、内镜治疗操作"
        },
        "medical_record": {
            "surgery_patients": 432,
            "total_patients": 1800,
            "calculated_value": 24.0,
            "unit": "%",
            "data_source": "病案首页手术操作表",
            "calculation_note": "仅3级以上有创手术"
        },
        "expected_diff": {
            "difference": 12.0,
            "difference_rate": 50.0,
            "reason": "医保含介入和内镜治疗，病案仅含有创手术"
        }
    }


def _generate_antibiotic_values() -> Dict[str, Any]:
    """生成抗菌药物使用率模拟数据"""
    return {
        "indicator": "抗菌药物使用率",
        "medical_insurance": {
            "antibiotic_prescriptions": 2700,
            "total_prescriptions": 6000,
            "calculated_value": 45.0,
            "unit": "%",
            "data_source": "医保处方明细",
            "calculation_note": "按处方数计算，含门诊处方"
        },
        "medical_record": {
            "patients_using_antibiotics": 720,
            "total_inpatients": 1800,
            "calculated_value": 40.0,
            "unit": "%",
            "data_source": "病案首页/医嘱系统",
            "calculation_note": "按患者ID计算，仅住院患者"
        },
        "expected_diff": {
            "difference": 5.0,
            "difference_rate": 12.5,
            "reason": "医保按处方数（含重复），病案按患者ID去重"
        }
    }


def _generate_drg_rate_values() -> Dict[str, Any]:
    """生成DRG入组率模拟数据"""
    return {
        "indicator": "DRG入组率",
        "medical_insurance": {
            "grouped_cases": 1584,
            "total_cases": 1800,
            "calculated_value": 88.0,
            "unit": "%",
            "data_source": "本地DRG结算系统",
            "calculation_note": "使用本地化DRG分组器"
        },
        "medical_record": {
            "grouped_cases": 1476,
            "total_cases": 1800,
            "calculated_value": 82.0,
            "unit": "%",
            "data_source": "国家DRG平台",
            "calculation_note": "使用国家版CN-DRG分组器"
        },
        "expected_diff": {
            "difference": 6.0,
            "difference_rate": 7.3,
            "reason": "本地分组器较宽松，国家平台有质控校验"
        }
    }


def _generate_avg_cost_values() -> Dict[str, Any]:
    """生成次均费用模拟数据"""
    return {
        "indicator": "次均费用",
        "medical_insurance": {
            "total_cost": 32400000,
            "cases": 1800,
            "calculated_value": 18000,
            "unit": "元",
            "data_source": "医保结算数据",
            "calculation_note": "含自费项目，患者自付部分计入"
        },
        "medical_record": {
            "total_cost": 28800000,
            "self_pay": 3600000,
            "cases": 1800,
            "calculated_value": 16000,
            "unit": "元",
            "data_source": "病案首页费用明细",
            "calculation_note": "仅医保范围内，自费单列"
        },
        "expected_diff": {
            "difference": 2000,
            "difference_rate": 12.5,
            "reason": "医保含自费项目，病案仅统计医保范围内"
        }
    }


def _generate_bed_occupancy_values() -> Dict[str, Any]:
    """生成床位使用率模拟数据"""
    return {
        "indicator": "床位使用率",
        "medical_insurance": {
            "actual_patient_days": 90000,
            "available_bed_days": 108000,
            "calculated_value": 83.3,
            "unit": "%",
            "data_source": "医保定点机构数据",
            "calculation_note": "按实际占用床日，含挂床"
        },
        "medical_record": {
            "discharged_patients": 1800,
            "avg_stay_days": 25.5,
            "available_bed_days": 108000,
            "calculated_value": 78.8,
            "unit": "%",
            "data_source": "病案首页",
            "calculation_note": "按出院人数和平均住院日折算"
        },
        "expected_diff": {
            "difference": 4.5,
            "difference_rate": 5.7,
            "reason": "医保含挂床床日，病案按实际出院周转计算"
        }
    }


def generate_all_indicator_values() -> List[Dict[str, Any]]:
    """生成所有指标的模拟数据"""
    indicators = [
        "平均住院日", "手术占比", "抗菌药物使用率",
        "DRG入组率", "次均费用", "床位使用率"
    ]
    return [generate_indicator_values(name) for name in indicators]


def export_to_json(data: Dict[str, Any], output_path: str) -> bool:
    """导出数据到 JSON 文件

    Args:
        data: 要导出的数据
        output_path: 输出文件路径

    Returns:
        是否成功
    """
    try:
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        print(f"✓ 已导出 JSON: {output_path}")
        return True
    except IOError as e:
        print(f"✗ 导出 JSON 失败: {e}")
        return False


def export_to_csv(data: List[Dict[str, Any]], output_path: str) -> bool:
    """导出指标数据到 CSV 文件

    Args:
        data: 指标数据列表
        output_path: 输出文件路径

    Returns:
        是否成功
    """
    if not data:
        return False

    try:
        # 定义 CSV 字段
        fieldnames = [
            'indicator',
            'medical_insurance.value',
            'medical_insurance.unit',
            'medical_record.value',
            'medical_record.unit',
            'expected_diff.difference',
            'expected_diff.difference_rate',
            'expected_diff.reason'
        ]

        with open(output_path, 'w', encoding='utf-8-sig', newline='') as f:
            writer = csv.writer(f)
            # 写入表头
            writer.writerow([
                '指标名称',
                '医保数值',
                '医保单位',
                '病案数值',
                '病案单位',
                '预期差异值',
                '差异率(%)',
                '差异原因'
            ])
            # 写入数据
            for item in data:
                mi = item.get('medical_insurance', {})
                mr = item.get('medical_record', {})
                ed = item.get('expected_diff', {})
                writer.writerow([
                    item.get('indicator', ''),
                    mi.get('calculated_value', ''),
                    mi.get('unit', ''),
                    mr.get('calculated_value', ''),
                    mr.get('unit', ''),
                    ed.get('difference', ''),
                    ed.get('difference_rate', ''),
                    ed.get('reason', '')
                ])
        print(f"✓ 已导出 CSV: {output_path}")
        return True
    except IOError as e:
        print(f"✗ 导出 CSV 失败: {e}")
        return False


def generate_sample_report() -> Dict[str, Any]:
    """生成示例差异报告

    Returns:
        包含统计摘要的字典
    """
    indicators = generate_all_indicator_values()

    # 计算汇总统计
    major_count = 0
    general_count = 0
    minor_count = 0

    # 根据差异率判断等级
    for item in indicators:
        rate = item.get('expected_diff', {}).get('difference_rate', 0)
        if rate > 15:
            major_count += 1
        elif rate > 5:
            general_count += 1
        else:
            minor_count += 1

    return {
        "report_type": "示例数据差异报告",
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "hospital_info": generate_hospital_info(),
        "summary": {
            "total_indicators": len(indicators),
            "major_discrepancies": major_count,
            "general_discrepancies": general_count,
            "minor_discrepancies": minor_count
        },
        "indicators": indicators
    }


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description="生成模拟医保和病案数据样例",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python generate_sample_data.py              # 生成所有示例数据
  python generate_sample_data.py --csv       # 同时生成 CSV 格式
  python generate_sample_data.py --indicator 平均住院日  # 只生成特定指标
  python generate_sample_data.py --output ./custom_output  # 指定输出目录
        """
    )
    parser.add_argument(
        '--csv', action='store_true',
        help='同时生成 CSV 格式文件'
    )
    parser.add_argument(
        '--indicator', '-i', dest='indicator',
        choices=['平均住院日', '手术占比', '抗菌药物使用率', 'DRG入组率', '次均费用', '床位使用率'],
        help='只生成指定指标的示例数据'
    )
    parser.add_argument(
        '--output', '-o', dest='output_dir',
        default=OUTPUT_DIR,
        help=f'输出目录 (默认: {OUTPUT_DIR})'
    )
    parser.add_argument(
        '--verbose', '-v', action='store_true',
        help='显示详细信息'
    )

    args = parser.parse_args()

    # 确保输出目录存在
    os.makedirs(args.output_dir, exist_ok=True)

    if args.verbose:
        print(f"输出目录: {args.output_dir}")

    # 生成医院信息
    hospital_info = generate_hospital_info()

    if args.indicator:
        # 生成单个指标数据
        if args.verbose:
            print(f"生成指标: {args.indicator}")

        indicator_data = generate_indicator_values(args.indicator)

        # 导出 JSON
        json_path = os.path.join(args.output_dir, f"sample_{args.indicator}.json")
        export_to_json(indicator_data, json_path)

        # 导出 CSV（如果指定）
        if args.csv:
            csv_path = os.path.join(args.output_dir, f"sample_{args.indicator}.csv")
            export_to_csv([indicator_data], csv_path)
    else:
        # 生成完整报告
        if args.verbose:
            print("生成所有指标数据...")

        full_report = generate_sample_report()

        # 导出完整报告
        report_path = os.path.join(args.output_dir, "sample_full_report.json")
        export_to_json(full_report, report_path)

        # 导出 CSV
        if args.csv:
            csv_path = os.path.join(args.output_dir, "sample_indicators.csv")
            export_to_csv(full_report.get('indicators', []), csv_path)

    print("\n✓ 示例数据生成完成！")
    print(f"  输出目录: {args.output_dir}")


if __name__ == "__main__":
    main()