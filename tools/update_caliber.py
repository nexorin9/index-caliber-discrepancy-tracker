"""数据更新工具 - 支持增量更新和版本管理"""

import json
import os
import shutil
from datetime import datetime
from pathlib import Path
from typing import Optional

import yaml


class CaliberUpdateError(Exception):
    """更新异常"""
    pass


class VersionManager:
    """版本管理器 - 管理口径定义的历史版本"""

    def __init__(self, data_dir: str):
        self.data_dir = Path(data_dir)
        self.history_dir = self.data_dir / 'history'
        self._ensure_history_dir()

    def _ensure_history_dir(self):
        """确保历史版本目录存在"""
        self.history_dir.mkdir(parents=True, exist_ok=True)

    def backup(self, source_file: str, indicator_name: Optional[str] = None) -> str:
        """
        备份当前数据

        Args:
            source_file: 源文件路径
            indicator_name: 如果指定，则只备份该指标；否则备份整个文件

        Returns:
            备份文件路径
        """
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        source_path = Path(source_file)

        if indicator_name:
            backup_name = f"{source_path.stem}_partial_{indicator_name}_{timestamp}.json"
        else:
            backup_name = f"{source_path.stem}_{timestamp}.json"

        backup_path = self.history_dir / backup_name
        shutil.copy2(source_file, backup_path)
        return str(backup_path)

    def list_backups(self) -> list[dict]:
        """列出所有备份"""
        backups = []
        if not self.history_dir.exists():
            return backups

        for f in sorted(self.history_dir.glob('*.json'), reverse=True):
            stat = f.stat()
            backups.append({
                'path': str(f),
                'name': f.name,
                'size': stat.st_size,
                'modified': datetime.fromtimestamp(stat.st_mtime).isoformat()
            })
        return backups

    def restore(self, backup_path: str, target_path: str) -> bool:
        """
        从备份恢复

        Args:
            backup_path: 备份文件路径
            target_path: 目标恢复路径

        Returns:
            是否恢复成功
        """
        if not os.path.exists(backup_path):
            raise CaliberUpdateError(f"备份文件不存在: {backup_path}")

        shutil.copy2(backup_path, target_path)
        return True

    def cleanup_old_backups(self, keep_count: int = 10):
        """清理旧备份，保留最近的 N 个"""
        backups = sorted(
            self.history_dir.glob('*.json'),
            key=lambda f: f.stat().st_mtime,
            reverse=True
        )

        for old_backup in backups[keep_count:]:
            old_backup.unlink()


class CaliberUpdater:
    """口径更新器 - 支持增量更新和版本管理"""

    def __init__(self, data_path: str = None):
        if data_path is None:
            base_dir = Path(__file__).parent.parent
            data_path = base_dir / 'data' / 'indicators.json'
        self.data_path = Path(data_path)
        self.version_manager = VersionManager(self.data_path.parent)

        # 备份文件
        self._backup_path: Optional[str] = None

    def _load_current_data(self) -> dict:
        """加载当前数据"""
        if not self.data_path.exists():
            raise CaliberUpdateError(f"数据文件不存在: {self.data_path}")

        with open(self.data_path, 'r', encoding='utf-8') as f:
            return json.load(f)

    def _save_data(self, data: dict):
        """保存数据"""
        # 先创建备份
        self._backup_path = self.version_manager.backup(str(self.data_path))

        with open(self.data_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def preview_update(
        self,
        indicator_name: str,
        new_data: dict,
        current_data: Optional[dict] = None
    ) -> dict:
        """
        预览更新效果（不实际修改）

        Args:
            indicator_name: 要更新的指标名称
            new_data: 新的指标数据
            current_data: 当前数据（如果为 None，则从文件加载）

        Returns:
            包含更新前后对比的字典
        """
        if current_data is None:
            current_data = self._load_current_data()

        # 查找当前指标
        current_indicator = None
        for ind in current_data.get('indicators', []):
            if ind.get('name') == indicator_name:
                current_indicator = ind
                break

        return {
            'indicator_name': indicator_name,
            'has_current': current_indicator is not None,
            'current': current_indicator,
            'new': new_data,
            'action': 'update' if current_indicator else 'add'
        }

    def update_indicator(
        self,
        indicator_name: str,
        new_data: dict,
        interactive: bool = True,
        auto_confirm: bool = False
    ) -> dict:
        """
        更新单个指标（增量更新）

        Args:
            indicator_name: 要更新的指标名称
            new_data: 新的指标数据（需包含 name, medical_insurance_definition,
                     medical_record_definition, difference_points, formulas, policy_reference）
            interactive: 是否交互式确认
            auto_confirm: 是否自动确认（用于脚本调用）

        Returns:
            更新结果字典
        """
        current_data = self._load_current_data()
        preview = self.preview_update(indicator_name, new_data, current_data)

        # 显示更新预览
        print(f"\n{'='*60}")
        print(f"指标更新预览: {indicator_name}")
        print(f"{'='*60}")
        print(f"操作类型: {'更新' if preview['has_current'] else '新增'}")
        print(f"当前版本: 有" if preview['has_current'] else "当前版本: 无")

        if preview['has_current']:
            print("\n--- 当前数据 ---")
            print(f"  医保口径: {preview['current'].get('medical_insurance_definition', {}).get('description', 'N/A')}")
            print(f"  病案口径: {preview['current'].get('medical_record_definition', {}).get('description', 'N/A')}")

        print("\n--- 新数据 ---")
        print(f"  医保口径: {new_data.get('medical_insurance_definition', {}).get('description', 'N/A')}")
        print(f"  病案口径: {new_data.get('medical_record_definition', {}).get('description', 'N/A')}")

        # 计算差异点变化
        if preview['has_current']:
            old_dps = len(preview['current'].get('difference_points', []))
            new_dps = len(new_data.get('difference_points', []))
            print(f"\n差异点数量: {old_dps} -> {new_dps}")

        print(f"{'='*60}")

        # 交互确认
        if interactive and not auto_confirm:
            response = input("\n确认更新? (y/N): ").strip().lower()
            if response != 'y':
                print("操作已取消")
                return {'success': False, 'action': 'cancelled'}

        # 执行更新
        indicators = current_data.get('indicators', [])
        found = False

        for i, ind in enumerate(indicators):
            if ind.get('name') == indicator_name:
                indicators[i] = new_data
                found = True
                break

        if not found:
            indicators.append(new_data)

        current_data['indicators'] = indicators
        current_data['metadata']['last_updated'] = datetime.now().isoformat()

        self._save_data(current_data)

        return {
            'success': True,
            'action': 'updated' if found else 'added',
            'backup_path': self._backup_path,
            'indicator_name': indicator_name
        }

    def rollback(self, backup_path: str) -> dict:
        """
        回滚到指定备份

        Args:
            backup_path: 备份文件路径

        Returns:
            回滚结果
        """
        try:
            # 恢复前先备份当前
            current_backup = self.version_manager.backup(str(self.data_path))
            print(f"回滚前已备份到: {current_backup}")

            self.version_manager.restore(backup_path, str(self.data_path))
            print(f"已从以下备份恢复: {backup_path}")

            return {
                'success': True,
                'backup_path': current_backup,
                'restored_from': backup_path
            }
        except Exception as e:
            raise CaliberUpdateError(f"回滚失败: {e}")

    def add_indicator(
        self,
        indicator_data: dict,
        interactive: bool = True,
        auto_confirm: bool = False
    ) -> dict:
        """
        添加新指标

        Args:
            indicator_data: 指标数据
            interactive: 是否交互确认
            auto_confirm: 是否自动确认

        Returns:
            添加结果
        """
        return self.update_indicator(
            indicator_data.get('name'),
            indicator_data,
            interactive=interactive,
            auto_confirm=auto_confirm
        )

    def delete_indicator(
        self,
        indicator_name: str,
        interactive: bool = True,
        auto_confirm: bool = False
    ) -> dict:
        """
        删除指标（仅标记，不真正删除数据）

        Args:
            indicator_name: 要删除的指标名称
            interactive: 是否交互确认
            auto_confirm: 是否自动确认

        Returns:
            删除结果
        """
        current_data = self._load_current_data()
        indicators = current_data.get('indicators', [])

        # 查找指标
        found_idx = None
        for i, ind in enumerate(indicators):
            if ind.get('name') == indicator_name:
                found_idx = i
                break

        if found_idx is None:
            raise CaliberUpdateError(f"指标不存在: {indicator_name}")

        print(f"\n{'='*60}")
        print(f"确认删除指标: {indicator_name}")
        print(f"{'='*60}")
        print(f"医保口径: {indicators[found_idx].get('medical_insurance_definition', {}).get('description', 'N/A')}")
        print(f"病案口径: {indicators[found_idx].get('medical_record_definition', {}).get('description', 'N/A')}")
        print(f"{'='*60}")

        if interactive and not auto_confirm:
            response = input("\n确认删除? 此操作可回滚 (y/N): ").strip().lower()
            if response != 'y':
                print("操作已取消")
                return {'success': False, 'action': 'cancelled'}

        # 记录删除的指标到历史
        deleted_indicator = indicators.pop(found_idx)
        current_data['indicators'] = indicators
        current_data['metadata']['last_updated'] = datetime.now().isoformat()

        # 保存被删除的指标到备份（这样可以回滚）
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        deleted_backup = self.version_manager.history_dir / f"deleted_{indicator_name}_{timestamp}.json"
        with open(deleted_backup, 'w', encoding='utf-8') as f:
            json.dump(deleted_indicator, f, ensure_ascii=False, indent=2)

        self._save_data(current_data)

        return {
            'success': True,
            'action': 'deleted',
            'backup_path': self._backup_path,
            'deleted_indicator_backup': str(deleted_backup),
            'indicator_name': indicator_name
        }


def main():
    """命令行入口"""
    import argparse

    parser = argparse.ArgumentParser(description='口径数据更新工具')
    parser.add_argument('--data', '-d', default=None, help='数据文件路径')
    parser.add_argument('--indicator', '-i', help='指标名称')
    parser.add_argument('--file', '-f', help='要从文件导入的指标数据 (JSON/YAML)')
    parser.add_argument('--list-backups', '-l', action='store_true', help='列出所有备份')
    parser.add_argument('--rollback', '-r', help='回滚到指定备份')
    parser.add_argument('--delete', help='删除指定指标')
    parser.add_argument('--yes', '-y', action='store_true', help='自动确认（无需交互）')
    parser.add_argument('--preview', '-p', action='store_true', help='仅预览，不实际更新')

    args = parser.parse_args()

    updater = CaliberUpdater(args.data)

    # 列出备份
    if args.list_backups:
        backups = updater.version_manager.list_backups()
        if not backups:
            print("暂无备份")
        else:
            print(f"\n{'='*60}")
            print(f"共 {len(backups)} 个备份")
            print(f"{'='*60}")
            for b in backups:
                print(f"  {b['modified']} - {b['name']} ({b['size']} bytes)")
        return

    # 回滚
    if args.rollback:
        result = updater.rollback(args.rollback)
        print(f"回滚成功: {result}")
        return

    # 删除指标
    if args.delete:
        result = updater.delete_indicator(args.delete, auto_confirm=args.yes)
        print(f"删除结果: {result}")
        return

    # 更新指标
    if args.indicator:
        if args.file:
            # 从文件加载指标数据
            file_path = Path(args.file)
            if file_path.suffix in ['.yaml', '.yml']:
                with open(file_path, 'r', encoding='utf-8') as f:
                    indicator_data = yaml.safe_load(f)
            else:
                with open(file_path, 'r', encoding='utf-8') as f:
                    indicator_data = json.load(f)
        else:
            # 从标准输入读取
            print("请输入新的指标数据 (JSON 格式，Ctrl+D 结束):")
            import sys
            try:
                input_data = sys.stdin.read()
                if input_data.strip():
                    indicator_data = json.loads(input_data)
                else:
                    print("未提供数据")
                    return
            except json.JSONDecodeError as e:
                print(f"JSON 解析失败: {e}")
                return

        # 如果是指定名称更新，使用新数据中的名称
        indicator_name = indicator_data.get('name', args.indicator)

        if args.preview:
            result = updater.preview_update(indicator_name, indicator_data)
            print(f"预览结果: {json.dumps(result, ensure_ascii=False, indent=2)}")
        else:
            result = updater.update_indicator(indicator_name, indicator_data, auto_confirm=args.yes)
            print(f"更新结果: {result}")
        return

    # 无操作时显示帮助
    parser.print_help()


if __name__ == '__main__':
    main()