#!/usr/bin/env python3
"""
坦克游戏入口文件
该文件已被拆分为多个模块，此文件仅作为入口使用
"""

# 将当前目录添加到sys.path
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# 导入主游戏模块并执行
from main import main
# 测试新分支提交
if __name__ == "__main__":
    main()
    