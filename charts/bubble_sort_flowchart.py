import sys
import tempfile
import os
import subprocess
import logging
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                            QHBoxLayout, QPushButton, QTextEdit, QLabel, 
                            QMessageBox, QFileDialog)
from PyQt5.QtCore import Qt
from graphviz import Digraph

# 配置日志
def setup_logger():
    logger = logging.getLogger('flowchart_demo')
    logger.setLevel(logging.DEBUG)
    
    # 创建文件处理器
    file_handler = logging.FileHandler('flowchart_demo.log', encoding='utf-8')
    file_handler.setLevel(logging.DEBUG)
    
    # 创建控制台处理器
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    
    # 创建格式化器并添加到处理器
    formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    file_handler.setFormatter(formatter)
    console_handler.setFormatter(formatter)
    
    # 添加处理器到logger
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    
    return logger

class FlowchartDemoUI(QMainWindow):
    def __init__(self):
        super().__init__()
        self.logger = setup_logger()
        self.logger.info("应用程序启动")
        self.program_dir = os.path.dirname(os.path.abspath(__file__))  # 获取程序所在目录
        self.initUI()
        
    def initUI(self):
        try:
            self.logger.debug("初始化UI界面")
            # 设置窗口标题和大小
            self.setWindowTitle('Graphviz流程图演示')
            self.setGeometry(300, 300, 800, 600)
            
            # 创建中央部件和布局
            central_widget = QWidget()
            self.setCentralWidget(central_widget)
            main_layout = QVBoxLayout(central_widget)
            
            # 标题标签
            title_label = QLabel('软件开发流程示例')
            title_label.setAlignment(Qt.AlignCenter)
            title_label.setStyleSheet('font-size: 16pt; font-weight: bold;')
            
            # 流程图代码显示区域
            code_label = QLabel('流程图代码:')
            self.code_display = QTextEdit()
            self.code_display.setReadOnly(True)
            
            # 按钮区域
            button_layout = QHBoxLayout()
            generate_button = QPushButton('生成流程图')
            generate_button.clicked.connect(self.generate_flowchart)
            
            save_button = QPushButton('保存流程图')
            save_button.clicked.connect(self.save_flowchart)
            
            view_button = QPushButton('查看流程图')
            view_button.clicked.connect(self.view_flowchart)
            
            button_layout.addWidget(generate_button)
            button_layout.addWidget(save_button)
            button_layout.addWidget(view_button)
            
            # 添加所有部件到主布局
            main_layout.addWidget(title_label)
            main_layout.addWidget(code_label)
            main_layout.addWidget(self.code_display)
            main_layout.addLayout(button_layout)
            
            # 初始化生成流程图
            self.generate_flowchart()
            
            self.logger.debug("UI界面初始化完成")
        except Exception as e:
            self.logger.exception("初始化UI时发生错误")
            QMessageBox.critical(self, '错误', f'初始化界面时出错: {str(e)}')
    
    def generate_flowchart(self):
        try:
            self.logger.info("开始生成流程图")
            # 创建一个有向图对象
            dot = Digraph(comment='软件开发流程', format='png')
            dot.attr(rankdir='TB', size='8,8', dpi='300')
            
            # 设置中文字体支持
            font_name = self.get_supported_font()
            self.logger.info(f"使用字体: {font_name}")
            dot.attr('graph', fontname=font_name)
            dot.attr('node', shape='box', style='filled', color='lightblue', fontname=font_name)
            dot.attr('edge', fontname=font_name)
            
            # 添加节点
            dot.node('A', '需求分析')
            dot.node('B', '设计阶段')
            dot.node('C', '编码实现')
            dot.node('D', '单元测试')
            dot.node('E', '集成测试')
            dot.node('F', '系统测试')
            dot.node('G', '部署上线')
            dot.node('H', '维护优化')
            
            # 添加边
            dot.edge('A', 'B', label='完成')
            dot.edge('B', 'C', label='完成')
            dot.edge('C', 'D', label='完成')
            dot.edge('D', 'E', label='通过')
            dot.edge('E', 'F', label='通过')
            dot.edge('F', 'G', label='通过')
            dot.edge('G', 'H', label='部署完成')
            dot.edge('D', 'C', label='失败')
            dot.edge('E', 'C', label='失败')
            dot.edge('F', 'C', label='失败')
            dot.edge('H', 'A', label='新需求')
            
            # 保存流程图代码
            self.flowchart = dot
            self.code_display.setText(dot.source)
            
            # 保存到临时文件
            self.temp_file = tempfile.NamedTemporaryFile(suffix='.gv', delete=False)
            self.temp_file.close()
            dot.save(self.temp_file.name)
            
            self.logger.info(f"流程图生成成功，保存到临时文件: {self.temp_file.name}")
            QMessageBox.information(self, '成功', '流程图生成成功！')
            
        except Exception as e:
            self.logger.exception("生成流程图时发生错误")
            QMessageBox.critical(self, '错误', f'生成流程图时出错: {str(e)}')
    
    def get_supported_font(self):
        """根据操作系统选择支持中文的字体"""
        if sys.platform.startswith('win'):
            # Windows系统
            return 'SimHei'  # 黑体
        elif sys.platform.startswith('darwin'):
            # macOS系统
            return 'Heiti TC'  # 冬青黑体
        elif sys.platform.startswith('linux'):
            # Linux系统
            # 尝试常见的中文字体
            possible_fonts = ['WenQuanYi Micro Hei', 'SimHei', 'WenQuanYi Micro Hei', 'Heiti TC']
            for font in possible_fonts:
                if self.check_font_availability(font):
                    return font
            return 'sans-serif'  # 默认回退字体
        else:
            return 'sans-serif'  # 默认回退字体
    
    def check_font_availability(self, font_name):
        """检查字体是否可用（在Linux上尝试）"""
        try:
            # 简单的检查方法，尝试创建一个临时的DOT文件并查看是否包含字体设置
            dot = Digraph()
            dot.attr('node', fontname=font_name)
            dot.node('test', '测试')
            dot_code = dot.source
            return font_name in dot_code
        except Exception:
            return False
    
    def view_flowchart(self):
        if not hasattr(self, 'flowchart'):
            self.logger.warning("尝试查看未生成的流程图")
            QMessageBox.warning(self, '警告', '请先生成流程图！')
            return
            
        try:
            self.logger.info("开始渲染并查看流程图")
            
            # 尝试查找Graphviz的dot命令
            dot_path = self.find_graphviz_dot()
            if dot_path:
                self.logger.info(f"找到Graphviz dot命令: {dot_path}")
                # 设置graphviz的执行路径
                os.environ["PATH"] += os.pathsep + os.path.dirname(dot_path)
            else:
                self.logger.warning("未找到Graphviz dot命令，使用系统默认路径")
            
            # 创建临时输出文件
            temp_output = tempfile.NamedTemporaryFile(suffix='.png', delete=False, dir=self.program_dir)
            temp_output.close()
            
            # 渲染流程图
            self.flowchart.render(temp_output.name, format='png', cleanup=True, view=False)
            
            self.logger.debug(f"流程图渲染成功，保存到: {temp_output.name}")
            
            # 打开生成的图像
            if sys.platform.startswith('darwin'):  # macOS
                subprocess.run(['open', temp_output.name])
            elif sys.platform.startswith('win'):  # Windows
                os.startfile(temp_output.name)
            elif sys.platform.startswith('linux'):  # Linux
                subprocess.run(['xdg-open', temp_output.name])
            else:
                self.logger.warning(f"不支持的操作系统: {sys.platform}")
                QMessageBox.warning(self, '不支持', f'无法在当前操作系统上打开图像: {sys.platform}')
                
            self.logger.info("成功打开流程图查看器")
                
        except Exception as e:
            self.logger.exception("查看流程图时发生错误")
            QMessageBox.critical(self, '错误', f'查看流程图时出错: {str(e)}')
    
    def save_flowchart(self):
        if not hasattr(self, 'flowchart'):
            self.logger.warning("尝试保存未生成的流程图")
            QMessageBox.warning(self, '警告', '请先生成流程图！')
            return
            
        try:
            self.logger.info("开始保存流程图")
            # 设置默认目录为程序所在目录
            default_dir = self.program_dir
            default_file = os.path.join(default_dir, "software_flowchart")
            
            file_path, _ = QFileDialog.getSaveFileName(
                self, '保存流程图', default_file,
                '图像文件 (*.png);;SVG文件 (*.svg);;DOT文件 (*.gv)'
            )
            
            if file_path:
                self.logger.debug(f"用户选择保存路径: {file_path}")
                # 获取文件扩展名
                ext = os.path.splitext(file_path)[1].lower()
                
                if ext == '.gv':
                    # 保存DOT源代码
                    with open(file_path, 'w') as f:
                        f.write(self.flowchart.source)
                    self.logger.info(f"已保存DOT源代码到: {file_path}")
                else:
                    # 渲染并保存为图像
                    format = ext[1:]  # 去掉点号
                    self.flowchart.render(file_path, format=format, cleanup=True, view=False)
                    self.logger.info(f"已保存{format.upper()}图像到: {file_path}")
                
                QMessageBox.information(self, '成功', f'流程图已保存到: {file_path}')
                
        except Exception as e:
            self.logger.exception("保存流程图时发生错误")
            QMessageBox.critical(self, '错误', f'保存流程图时出错: {str(e)}')
    
    def find_graphviz_dot(self):
        """尝试在常见位置查找Graphviz的dot命令"""
        import shutil
        
        # 首先检查系统PATH
        dot_cmd = shutil.which('dot')
        if dot_cmd:
            return dot_cmd
            
        # 检查常见的Windows安装位置
        if sys.platform.startswith('win'):
            possible_locations = [
                r'C:\Program Files\Graphviz\bin\dot.exe',
                r'C:\Program Files (x86)\Graphviz\bin\dot.exe',
                r'D:\Program Files\Graphviz\bin\dot.exe',
                r'D:\Program Files (x86)\Graphviz\bin\dot.exe',
            ]
            for location in possible_locations:
                if os.path.exists(location):
                    return location
                    
        # 检查常见的macOS安装位置
        elif sys.platform.startswith('darwin'):
            possible_locations = [
                '/usr/local/bin/dot',
                '/opt/local/bin/dot',
            ]
            for location in possible_locations:
                if os.path.exists(location):
                    return location
                    
        # 检查常见的Linux安装位置
        elif sys.platform.startswith('linux'):
            possible_locations = [
                '/usr/bin/dot',
                '/usr/local/bin/dot',
            ]
            for location in possible_locations:
                if os.path.exists(location):
                    return location
                    
        # 如果都找不到，返回None
        return None

if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = FlowchartDemoUI()
    window.show()
    sys.exit(app.exec_())    