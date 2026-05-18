#!/usr/bin/env python3
"""病案首页指标口径差异台账 - 主入口脚本

支持直接运行 python main.py --help 查看所有命令
"""

import sys
import os

# 添加项目路径以支持 imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.cli import main as cli_main

__version__ = "1.0.0"
__author__ = "Index Caliber Team"


if __name__ == "__main__":
    sys.exit(cli_main())