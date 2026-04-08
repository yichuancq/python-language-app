import os
import sys
from pathlib import Path
from colorama import Fore, Back, Style, init

# 初始化colorama，支持Windows系统
init(autoreset=True)

class DiskScanner:
    def __init__(self):
        # 定义不同文件类型对应的颜色和图标
        self.file_type_colors = {
            # 文本文件
            'txt': Fore.CYAN,
            'md': Fore.CYAN,
            'doc': Fore.CYAN,
            'docx': Fore.CYAN,
            'pdf': Fore.CYAN,
            # 图像文件
            'jpg': Fore.GREEN,
            'jpeg': Fore.GREEN,
            'png': Fore.GREEN,
            'gif': Fore.GREEN,
            'bmp': Fore.GREEN,
            # 音频文件
            'mp3': Fore.MAGENTA,
            'wav': Fore.MAGENTA,
            'flac': Fore.MAGENTA,
            # 视频文件
            'mp4': Fore.YELLOW,
            'avi': Fore.YELLOW,
            'mkv': Fore.YELLOW,
            # 压缩文件
            'zip': Fore.RED,
            'rar': Fore.RED,
            'tar': Fore.RED,
            'gz': Fore.RED,
            # 脚本文件
            'py': Fore.GREEN,
            'js': Fore.YELLOW,
            'html': Fore.CYAN,
            'css': Fore.BLUE,
            # 可执行文件
            'exe': Fore.RED,
            'sh': Fore.RED,
        }
        
        # 统计信息
        self.stats = {
            'total_files': 0,
            'total_dirs': 0,
            'file_types': {}
        }

    def get_file_extension(self, filename):
        """获取文件扩展名（小写）"""
        return filename.split('.')[-1].lower() if '.' in filename else ''

    def get_file_color(self, extension):
        """根据文件扩展名获取对应的颜色"""
        return self.file_type_colors.get(extension, Fore.WHITE)

    def scan_directory(self, path, depth=0, max_depth=None):
        """扫描目录并显示文件结构"""
        # 检查路径是否存在
        if not os.path.exists(path):
            print(f"{Fore.RED}错误：路径不存在 - {path}")
            return

        # 检查是否是目录
        if not os.path.isdir(path):
            print(f"{Fore.RED}错误：{path} 不是一个目录")
            return

        # 限制递归深度
        if max_depth is not None and depth > max_depth:
            return

        try:
            # 获取目录中的所有项目
            items = os.listdir(path)
            
            for item in items:
                item_path = os.path.join(path, item)
                
                # 构建缩进字符串
                indent = "  " * depth
                
                try:
                    if os.path.isdir(item_path):
                        # 处理目录
                        self.stats['total_dirs'] += 1
                        print(f"{indent}{Fore.BLUE}📁 {item}/")
                        # 递归扫描子目录
                        self.scan_directory(item_path, depth + 1, max_depth)
                    else:
                        # 处理文件
                        self.stats['total_files'] += 1
                        ext = self.get_file_extension(item)
                        
                        # 更新文件类型统计
                        if ext in self.stats['file_types']:
                            self.stats['file_types'][ext] += 1
                        else:
                            self.stats['file_types'][ext] = 1
                        
                        # 获取文件颜色并打印
                        color = self.get_file_color(ext)
                        print(f"{indent}{color}📄 {item}")
                        
                except PermissionError:
                    print(f"{indent}{Fore.RED}❌ 权限不足：{item}")
                except Exception as e:
                    print(f"{indent}{Fore.RED}⚠️ 错误处理 {item}：{str(e)}")
                    
        except PermissionError:
            print(f"{Fore.RED}❌ 没有权限访问目录：{path}")
        except Exception as e:
            print(f"{Fore.RED}⚠️ 扫描目录时出错 {path}：{str(e)}")

    def display_stats(self):
        """显示扫描统计信息"""
        print("\n" + "="*50)
        print(f"{Fore.YELLOW}扫描统计信息:")
        print(f"  总目录数: {self.stats['total_dirs']}")
        print(f"  总文件数: {self.stats['total_files']}")
        
        print("\n" + "文件类型分布:")
        for ext, count in sorted(self.stats['file_types'].items(), key=lambda x: x[1], reverse=True):
            color = self.get_file_color(ext)
            print(f"  {color}{ext}: {count} 个文件")
        
        print("\n" + "="*50)
        print(Style.RESET_ALL)

def main():
    print(f"{Fore.CYAN}===== 磁盘扫描工具 ====={Style.RESET_ALL}\n")
    
    # 获取要扫描的路径，默认为当前目录
    if len(sys.argv) > 1:
        scan_path = sys.argv[1]
    else:
        scan_path = os.getcwd()
    
    # 获取最大扫描深度，默认为无限制
    max_depth = None
    if len(sys.argv) > 2:
        try:
            max_depth = int(sys.argv[2])
        except ValueError:
            print(f"{Fore.RED}警告：最大深度必须是整数，将使用默认值（无限制）")
    
    print(f"扫描路径: {scan_path}")
    if max_depth is not None:
        print(f"最大扫描深度: {max_depth}")
    print()
    
    scanner = DiskScanner()
    scanner.scan_directory(scan_path, max_depth=max_depth)
    scanner.display_stats()

if __name__ == "__main__":
    main()