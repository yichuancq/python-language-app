import sys
import tempfile
import os
import subprocess
import logging
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                            QHBoxLayout, QPushButton, QTextEdit, QLabel, 
                            QMessageBox, QFileDialog, QScrollArea, QSplitter)
from PyQt5.QtCore import Qt, QUrl
from PyQt5.QtGui import QPixmap, QImage
from graphviz import Digraph
import os
# 替换为你的Graphviz安装路径
os.environ["PATH"] += os.pathsep + 'C:/Program Files/Graphviz/bin'  # Windows
# 配置日志
def setup_logger():
    logger = logging.getLogger('bubble_sort_visualizer')
    logger.setLevel(logging.DEBUG)
    
    # 创建文件处理器
    file_handler = logging.FileHandler('bubble_sort_visualizer.log', encoding='utf-8')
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

class BubbleSortVisualizer(QMainWindow):
    def __init__(self):
        super().__init__()
        self.logger = setup_logger()
        self.logger.info("应用程序启动")
        self.program_dir = os.path.dirname(os.path.abspath(__file__))
        self.initUI()
        
    def initUI(self):
        try:
            self.logger.debug("初始化UI界面")
            self.setWindowTitle('冒泡排序流程图可视化工具')
            self.setGeometry(300, 300, 1000, 700)
            
            # 创建中央部件和主布局
            central_widget = QWidget()
            self.setCentralWidget(central_widget)
            main_layout = QVBoxLayout(central_widget)
            
            # 标题标签
            title_label = QLabel('冒泡排序算法流程图')
            title_label.setAlignment(Qt.AlignCenter)
            title_label.setStyleSheet('font-size: 16pt; font-weight: bold;')
            
            # 控制面板
            control_layout = QHBoxLayout()
            
            # 生成按钮
            generate_button = QPushButton('生成冒泡排序流程图')
            generate_button.setMinimumHeight(40)
            generate_button.clicked.connect(self.generate_flowchart)
            control_layout.addWidget(generate_button)
            
            # 保存按钮
            save_button = QPushButton('保存流程图')
            save_button.setMinimumHeight(40)
            save_button.clicked.connect(self.save_flowchart)
            save_button.setEnabled(False)  # 初始禁用，直到生成流程图
            control_layout.addWidget(save_button)
            self.save_button = save_button
            
            # 添加控制面板到主布局
            main_layout.addWidget(title_label)
            main_layout.addLayout(control_layout)
            
            # 创建分割器，分隔代码显示和图像显示
            splitter = QSplitter(Qt.Vertical)
            
            # 代码显示区域
            code_label = QLabel('流程图代码:')
            self.code_display = QTextEdit()
            self.code_display.setReadOnly(True)
            self.code_display.setMinimumHeight(150)
            
            code_widget = QWidget()
            code_layout = QVBoxLayout(code_widget)
            code_layout.addWidget(code_label)
            code_layout.addWidget(self.code_display)
            
            # 图像显示区域
            image_label = QLabel('流程图预览:')
            self.image_display = QLabel()
            self.image_display.setAlignment(Qt.AlignCenter)
            self.image_display.setText("请点击上方按钮生成冒泡排序流程图")
            self.image_display.setMinimumHeight(300)
            
            # 将图像显示放在滚动区域中
            scroll_area = QScrollArea()
            scroll_area.setWidgetResizable(True)
            scroll_area.setWidget(self.image_display)
            
            image_widget = QWidget()
            image_layout = QVBoxLayout(image_widget)
            image_layout.addWidget(image_label)
            image_layout.addWidget(scroll_area)
            
            # 添加到分割器
            splitter.addWidget(code_widget)
            splitter.addWidget(image_widget)
            splitter.setSizes([200, 500])  # 初始大小比例
            
            # 添加分割器到主布局
            main_layout.addWidget(splitter)
            
            # 状态栏
            self.statusBar().showMessage('就绪')
            
            self.logger.debug("UI界面初始化完成")
        except Exception as e:
            self.logger.exception("初始化UI时发生错误")
            QMessageBox.critical(self, '错误', f'初始化界面时出错: {str(e)}')
    
    def generate_flowchart(self):
        try:
            self.logger.info("开始生成冒泡排序流程图")
            self.statusBar().showMessage('正在生成流程图...')
            
            # 创建一个有向图对象
            dot = Digraph(comment='冒泡排序算法', format='png')
            dot.attr(rankdir='TB', size='12,12', dpi='300')
            
            # 设置中文字体支持
            font_name = self.get_supported_font()
            self.logger.info(f"使用字体: {font_name}")
            dot.attr('graph', fontname=font_name)
            dot.attr('node', shape='box', style='filled', color='lightblue', fontname=font_name)
            dot.attr('edge', fontname=font_name)
            
            # 定义冒泡排序的步骤
            steps = [
                "开始",
                "设置外循环变量 i = 0",
                "判断 i < n-1",
                "设置内循环变量 j = 0",
                "判断 j < n-i-1",
                "比较 arr[j] 和 arr[j+1]",
                "如果 arr[j] > arr[j+1]，交换它们",
                "j = j + 1",
                "i = i + 1",
                "排序完成",
                "结束"
            ]
            
            # 添加节点
            for i, step in enumerate(steps):
                dot.node(f'step{i}', step)
            
            # 添加边（控制流）
            dot.edge('step0', 'step1', label='初始化')
            dot.edge('step1', 'step2', label='开始外循环')
            dot.edge('step2', 'step3', label='是')
            dot.edge('step2', 'step9', label='否')
            dot.edge('step3', 'step4', label='开始内循环')
            dot.edge('step4', 'step5', label='是')
            dot.edge('step4', 'step8', label='否')
            dot.edge('step5', 'step6', label='比较元素')
            dot.edge('step6', 'step7', label='需要交换')
            dot.edge('step6', 'step7', label='不需要交换', style='dashed')
            dot.edge('step7', 'step4', label='内循环继续')
            dot.edge('step8', 'step2', label='外循环继续')
            dot.edge('step9', 'step10', label='完成排序')
            dot.edge('step10', 'step11', label='结束')
            
            # 保存流程图代码
            self.flowchart = dot
            self.code_display.setText(dot.source)
            
            # 创建临时输出文件 - 修复重复添加.png后缀的问题
            with tempfile.NamedTemporaryFile(delete=False, dir=self.program_dir) as temp_file:
                # 获取不带扩展名的临时文件名
                temp_file_path = temp_file.name
                # 直接使用此路径作为渲染目标，graphviz会自动添加.png扩展名
                self.temp_image_file = temp_file_path
                self.logger.info(f"临时图像文件路径 (不带扩展名): {self.temp_image_file}")
            
            # 保存DOT文件用于调试
            with tempfile.NamedTemporaryFile(delete=False, suffix='.gv', dir=self.program_dir) as temp_dot_file:
                temp_dot_file.write(dot.source.encode('utf-8'))
                self.logger.info(f"临时DOT文件已保存到: {temp_dot_file.name}")
            
            try:
                # 尝试渲染流程图 - 让graphviz处理扩展名，不手动添加
                self.logger.info("开始渲染流程图...")
                # 指定format='png'，但不手动添加.png后缀到文件名
                dot.render(self.temp_image_file, format='png', cleanup=True, view=False)
                # graphviz会生成 self.temp_image_file + '.png'
                self.temp_image_file = f"{self.temp_image_file}.png"
                self.logger.info(f"渲染后的图像文件路径: {self.temp_image_file}")
                
                # 验证文件是否存在且非空
                if not os.path.exists(self.temp_image_file):
                    raise Exception(f"渲染后的文件不存在: {self.temp_image_file}")
                    
                file_size = os.path.getsize(self.temp_image_file)
                if file_size == 0:
                    raise Exception(f"渲染后的文件为空: {self.temp_image_file}")
                    
                self.logger.info(f"渲染后的图像文件大小: {file_size} 字节")
                
            except Exception as render_error:
                self.logger.exception("渲染流程图时发生错误")
                error_msg = (f"渲染流程图失败: {str(render_error)}\n\n"
                            f"1. 请确保Graphviz已正确安装并配置\n"
                            f"2. 临时DOT文件已保存到: {temp_dot_file.name}\n"
                            f"   你可以尝试手动使用dot命令渲染此文件:\n"
                            f"   dot -Tpng {temp_dot_file.name} -o output.png")
                QMessageBox.critical(self, '渲染错误', error_msg)
                self.statusBar().showMessage('渲染流程图失败')
                return
                
            # 加载并显示图像
            self.logger.info(f"尝试加载图像: {self.temp_image_file}")
            pixmap = QPixmap(self.temp_image_file)
            
            if pixmap.isNull():
                # 尝试使用QImage进一步诊断问题
                image = QImage(self.temp_image_file)
                if image.isNull():
                    self.logger.error(f"QImage无法加载图像，可能是文件损坏")
                    # 提供更详细的错误信息
                    file_info = f"文件路径: {self.temp_image_file}\n"
                    file_info += f"文件大小: {file_size} 字节\n"
                    file_info += f"文件存在: {os.path.exists(self.temp_image_file)}\n"
                    file_info += f"文件权限: {os.access(self.temp_image_file, os.R_OK)}"
                    self.logger.error(f"文件信息:\n{file_info}")
                else:
                    self.logger.error(f"QPixmap无法加载图像，但QImage可以")
                
                raise Exception("无法加载生成的图像，请检查临时文件")
                
            self.image_display.setPixmap(pixmap.scaled(
                self.image_display.width(), 
                self.image_display.height(), 
                Qt.KeepAspectRatio, 
                Qt.SmoothTransformation
            ))
            
            # 启用保存按钮
            self.save_button.setEnabled(True)
            
            self.logger.info(f"流程图生成成功")
            self.statusBar().showMessage('流程图生成成功')
            QMessageBox.information(self, '成功', '冒泡排序流程图生成成功！')
            
        except Exception as e:
            self.logger.exception("生成流程图时发生错误")
            self.statusBar().showMessage('生成流程图失败')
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
            possible_fonts = ['WenQuanYi Micro Hei', 'SimHei', 'Heiti TC']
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
    
    def save_flowchart(self):
        if not hasattr(self, 'flowchart'):
            self.logger.warning("尝试保存未生成的流程图")
            QMessageBox.warning(self, '警告', '请先生成流程图！')
            return
            
        try:
            self.logger.info("开始保存流程图")
            self.statusBar().showMessage('正在保存流程图...')
            
            # 设置默认目录为程序所在目录
            default_dir = self.program_dir
            default_file = os.path.join(default_dir, "bubble_sort_flowchart")
            
            # 获取用户选择的文件路径和格式描述
            file_path, selected_filter = QFileDialog.getSaveFileName(
                self, '保存流程图', default_file,
                '图像文件 (*.png);;SVG文件 (*.svg);;DOT文件 (*.gv)'
            )
            
            if file_path:
                # 获取用户选择的格式（从过滤器中提取）
                format_mapping = {
                    '*.png': 'png',
                    '*.svg': 'svg',
                    '*.gv': 'gv'
                }
                
                # 从过滤器中提取实际格式
                selected_format = None
                for filter_text, format_ext in format_mapping.items():
                    if filter_text in selected_filter:
                        selected_format = format_ext
                        break
                
                if not selected_format:
                    # 如果无法识别格式，默认使用png
                    selected_format = 'png'
                
                # 构建正确的文件路径（移除可能的重复扩展名）
                base_name, _ = os.path.splitext(file_path)
                correct_file_path = f"{base_name}.{selected_format}"
                
                self.logger.debug(f"用户选择保存路径: {file_path}")
                self.logger.info(f"使用正确路径: {correct_file_path}")
                
                if selected_format == 'gv':
                    # 保存DOT源代码
                    with open(correct_file_path, 'w') as f:
                        f.write(self.flowchart.source)
                    self.logger.info(f"已保存DOT源代码到: {correct_file_path}")
                else:
                    # 渲染并保存为图像
                    self.flowchart.render(correct_file_path, format=selected_format, cleanup=True, view=False)
                    self.logger.info(f"已保存{selected_format.upper()}图像到: {correct_file_path}")
                
                self.statusBar().showMessage(f'流程图已保存到: {correct_file_path}')
                QMessageBox.information(self, '成功', f'流程图已保存到: {correct_file_path}')
                
        except Exception as e:
            self.logger.exception("保存流程图时发生错误")
            self.statusBar().showMessage('保存流程图失败')
            QMessageBox.critical(self, '错误', f'保存流程图时出错: {str(e)}')

if __name__ == '__main__':
    app = QApplication(sys.argv)
    # 确保中文字体在UI中正常显示
    font = app.font()
    font.setFamily("SimHei")  # 尝试设置中文字体
    app.setFont(font)
    
    window = BubbleSortVisualizer()
    window.show()
    sys.exit(app.exec_())    