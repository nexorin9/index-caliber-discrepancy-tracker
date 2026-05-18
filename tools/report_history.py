"""报告历史记录管理工具

用于查看和管理报告生成历史记录
"""

import argparse
import json
import os
import sys
import uuid
from datetime import datetime
from typing import Optional

# 添加项目路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

DEFAULT_HISTORY_PATH = os.path.join(os.path.dirname(__file__), '..', 'data', 'report_history.json')


class ReportHistoryError(Exception):
    """报告历史异常"""
    pass


def load_history(history_path: str = None) -> dict:
    """
    加载历史记录

    Args:
        history_path: 历史记录文件路径

    Returns:
        历史记录字典
    """
    if history_path is None:
        history_path = DEFAULT_HISTORY_PATH

    if not os.path.exists(history_path):
        return {"version": "1.0", "description": "报告历史记录", "records": []}

    try:
        with open(history_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError) as e:
        raise ReportHistoryError(f"加载历史记录失败: {e}")


def save_history(history: dict, history_path: str = None) -> None:
    """
    保存历史记录

    Args:
        history: 历史记录字典
        history_path: 历史记录文件路径
    """
    if history_path is None:
        history_path = DEFAULT_HISTORY_PATH

    # 确保目录存在
    os.makedirs(os.path.dirname(history_path), exist_ok=True)

    try:
        with open(history_path, 'w', encoding='utf-8') as f:
            json.dump(history, f, ensure_ascii=False, indent=2)
    except IOError as e:
        raise ReportHistoryError(f"保存历史记录失败: {e}")


def add_record(
    report_type: str,
    indicator_count: int,
    output_path: str,
    format: str,
    parameters: dict,
    summary: dict,
    history_path: str = None
) -> str:
    """
    添加一条历史记录

    Args:
        report_type: 报告类型（html/cli/export）
        indicator_count: 处理的指标数量
        output_path: 输出文件路径
        format: 输出格式
        parameters: 参数字典
        summary: 摘要信息
        history_path: 历史记录文件路径

    Returns:
        新记录的ID
    """
    history = load_history(history_path)

    record_id = str(uuid.uuid4())[:8]
    record = {
        "id": record_id,
        "timestamp": datetime.now().isoformat(),
        "report_type": report_type,
        "indicator_count": indicator_count,
        "output_path": output_path,
        "format": format,
        "parameters": parameters,
        "summary": summary
    }

    history.setdefault("records", []).insert(0, record)  # 新记录插入到开头

    # 保留最近100条记录
    if len(history["records"]) > 100:
        history["records"] = history["records"][:100]

    save_history(history, history_path)
    return record_id


def list_records(limit: int = 20, history_path: str = None) -> list:
    """
    列出历史记录

    Args:
        limit: 返回记录数量限制
        history_path: 历史记录文件路径

    Returns:
        记录列表
    """
    history = load_history(history_path)
    records = history.get("records", [])
    return records[:limit]


def get_record(record_id: str, history_path: str = None) -> Optional[dict]:
    """
    获取指定记录

    Args:
        record_id: 记录ID
        history_path: 历史记录文件路径

    Returns:
        记录字典，未找到返回None
    """
    history = load_history(history_path)
    for record in history.get("records", []):
        if record.get("id") == record_id:
            return record
    return None


def clear_history(confirm: bool = False, history_path: str = None) -> bool:
    """
    清空历史记录

    Args:
        confirm: 是否确认（安全措施）
        history_path: 历史记录文件路径

    Returns:
        是否成功清空
    """
    if not confirm:
        raise ReportHistoryError("需要确认才能清空历史记录（传入 confirm=True）")

    history = load_history(history_path)
    history["records"] = []
    save_history(history, history_path)
    return True


def delete_record(record_id: str, history_path: str = None) -> bool:
    """
    删除指定记录

    Args:
        record_id: 记录ID
        history_path: 历史记录文件路径

    Returns:
        是否成功删除
    """
    history = load_history(history_path)
    records = history.get("records", [])
    original_count = len(records)

    history["records"] = [r for r in records if r.get("id") != record_id]

    if len(history["records"]) < original_count:
        save_history(history, history_path)
        return True
    return False


def format_record(record: dict) -> str:
    """
    格式化记录为可读字符串

    Args:
        record: 记录字典

    Returns:
        格式化的字符串
    """
    lines = []
    lines.append(f"ID: {record.get('id', 'N/A')}")
    lines.append(f"时间: {record.get('timestamp', 'N/A')}")
    lines.append(f"类型: {record.get('report_type', 'N/A')}")
    lines.append(f"指标数: {record.get('indicator_count', 0)}")
    lines.append(f"输出: {record.get('output_path', 'N/A')}")
    lines.append(f"格式: {record.get('format', 'N/A')}")

    summary = record.get("summary", {})
    if summary:
        lines.append(f"统计: 总计{summary.get('total', 0)} | "
                   f"重大{summary.get('major', 0)} | "
                   f"一般{summary.get('general', 0)} | "
                   f"轻微{summary.get('minor', 0)}")

    return "\n".join(lines)


def cmd_list(args):
    """列出历史记录"""
    records = list_records(limit=args.limit, history_path=args.history)

    if not records:
        print("暂无历史记录")
        return 0

    print(f"共 {len(records)} 条记录:\n")
    for i, record in enumerate(records, 1):
        print(f"--- 记录 {i} ---")
        print(format_record(record))
        print()

    return 0


def cmd_get(args):
    """获取指定记录"""
    record = get_record(args.id, history_path=args.history)

    if record:
        print(format_record(record))
        return 0
    else:
        print(f"未找到记录: {args.id}")
        return 1


def cmd_clear(args):
    """清空历史记录"""
    if not args.force:
        print("警告: 此操作将删除所有历史记录")
        print("使用 --force 参数确认操作")
        return 1

    try:
        clear_history(confirm=True, history_path=args.history)
        print("历史记录已清空")
        return 0
    except ReportHistoryError as e:
        print(f"操作失败: {e}")
        return 1


def cmd_delete(args):
    """删除指定记录"""
    if delete_record(args.id, history_path=args.history):
        print(f"已删除记录: {args.id}")
        return 0
    else:
        print(f"未找到记录: {args.id}")
        return 1


def main():
    """主入口"""
    parser = argparse.ArgumentParser(
        prog="report-history",
        description="报告历史记录管理工具"
    )

    parser.add_argument(
        "--history",
        default=DEFAULT_HISTORY_PATH,
        help="历史记录文件路径"
    )

    subparsers = parser.add_subparsers(dest="command", help="子命令")

    # list 命令
    list_parser = subparsers.add_parser("list", help="列出历史记录")
    list_parser.add_argument("--limit", type=int, default=20, help="返回记录数量")
    list_parser.set_defaults(func=cmd_list)

    # get 命令
    get_parser = subparsers.add_parser("get", help="获取指定记录")
    get_parser.add_argument("id", help="记录ID")
    get_parser.set_defaults(func=cmd_get)

    # clear 命令
    clear_parser = subparsers.add_parser("clear", help="清空历史记录")
    clear_parser.add_argument("--force", action="store_true", help="强制清空（无需确认）")
    clear_parser.set_defaults(func=cmd_clear)

    # delete 命令
    delete_parser = subparsers.add_parser("delete", help="删除指定记录")
    delete_parser.add_argument("id", help="记录ID")
    delete_parser.set_defaults(func=cmd_delete)

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return 0

    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())