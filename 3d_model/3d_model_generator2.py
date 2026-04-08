import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import numpy as np
import cv2
from PIL import Image, ImageTk
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import os
import shutil
import tempfile
from datetime import datetime
import torch
import torchvision.transforms as transforms
import threading

# 设置中文字体支持
plt.rcParams["font.family"] = ["SimHei", "WenQuanYi Micro Hei", "Heiti TC"]

class ImageTo3DModelApp:
    def __init__(self, root):
        self.root = root
        self.root.title("户外图片转三维模型工具")
        self.root.geometry("1200x800")
        self.root.configure(bg="#f0f0f0")
        
        # 创建临时目录用于存储中间文件
        self.temp_dir = tempfile.mkdtemp()
        
        # 初始化变量
        self.image_path = None
        self.depth_map = None
        self.point_cloud = None
        self.model_path = None
        self.midas_model = None
        self.midas_transform = None
        self.device = None
        self.processing_lock = threading.Lock()
        self.current_thread = None
        
        # 创建UI组件
        self.create_widgets()
        
    def create_widgets(self):
        # 顶部导航栏
        nav_frame = tk.Frame(self.root, bg="#333", height=50)
        nav_frame.pack(fill=tk.X)
        
        title_label = tk.Label(nav_frame, text="户外图片转三维模型工具", 
                              font=("Arial", 16, "bold"), bg="#333", fg="white")
        title_label.pack(pady=10)
        
        # 主内容区域
        main_frame = tk.Frame(self.root, bg="#f0f0f0")
        main_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        
        # 左侧面板 - 输入和控制
        left_panel = tk.Frame(main_frame, bg="#ffffff", relief=tk.RAISED, bd=2)
        left_panel.pack(side=tk.LEFT, fill=tk.BOTH, expand=False, padx=10, pady=10)
        
        # 图片选择部分
        image_select_frame = tk.Frame(left_panel, bg="#ffffff")
        image_select_frame.pack(fill=tk.X, padx=15, pady=15)
        
        tk.Label(image_select_frame, text="选择户外图片:", bg="#ffffff", font=("Arial", 12)).pack(anchor=tk.W)
        
        select_button = tk.Button(image_select_frame, text="浏览文件", 
                                 command=self.select_image, bg="#4CAF50", fg="white",
                                 font=("Arial", 10), padx=10, pady=5)
        select_button.pack(side=tk.LEFT, pady=10)
        
        self.image_path_var = tk.StringVar()
        self.image_path_var.set("未选择图片")
        tk.Label(image_select_frame, textvariable=self.image_path_var, bg="#ffffff", 
                wraplength=250).pack(side=tk.LEFT, padx=10)
        
        # 参数设置部分
        params_frame = tk.LabelFrame(left_panel, text="处理参数", bg="#ffffff", padx=10, pady=10)
        params_frame.pack(fill=tk.X, padx=15, pady=15)
        
        # 深度计算方法
        tk.Label(params_frame, text="深度计算方法:", bg="#ffffff").pack(anchor=tk.W)
        self.depth_method = tk.StringVar(value="MiDaS深度估计")
        depth_methods = ["MiDaS深度估计", "简单边缘检测"]
        method_combo = ttk.Combobox(params_frame, textvariable=self.depth_method, 
                                   values=depth_methods, state="readonly", width=25)
        method_combo.pack(fill=tk.X, pady=5)
        
        # 模型类型
        tk.Label(params_frame, text="模型类型:", bg="#ffffff").pack(anchor=tk.W)
        self.model_type = tk.StringVar(value="点云")
        model_types = ["点云", "网格模型"]
        model_combo = ttk.Combobox(params_frame, textvariable=self.model_type, 
                                  values=model_types, state="readonly", width=25)
        model_combo.pack(fill=tk.X, pady=5)
        
        # 细节级别
        tk.Label(params_frame, text="细节级别:", bg="#ffffff").pack(anchor=tk.W)
        self.detail_level = tk.Scale(params_frame, from_=1, to=5, orient=tk.HORIZONTAL,
                                    length=250, bg="#ffffff", resolution=1)
        self.detail_level.set(3)
        self.detail_level.pack(fill=tk.X, pady=5)
        
        # 处理按钮
        self.process_button = tk.Button(left_panel, text="生成3D模型", 
                                  command=self.generate_3d_model_threaded, bg="#2196F3", fg="white",
                                  font=("Arial", 12, "bold"), padx=20, pady=10)
        self.process_button.pack(pady=20)
        
        # 保存模型按钮
        self.save_button = tk.Button(left_panel, text="保存3D模型", 
                                    command=self.save_model, bg="#FF9800", fg="white",
                                    font=("Arial", 12, "bold"), padx=20, pady=10, state=tk.DISABLED)
        self.save_button.pack(pady=10)
        
        # 右侧面板 - 预览和结果
        right_panel = tk.Frame(main_frame, bg="#ffffff", relief=tk.RAISED, bd=2)
        right_panel.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 创建选项卡控件
        self.tab_control = ttk.Notebook(right_panel)
        
        # 原始图片选项卡
        self.original_tab = ttk.Frame(self.tab_control)
        self.tab_control.add(self.original_tab, text="原始图片")
        
        # 深度图选项卡
        self.depth_tab = ttk.Frame(self.tab_control)
        self.tab_control.add(self.depth_tab, text="深度图")
        
        # 点云预览选项卡
        self.point_cloud_tab = ttk.Frame(self.tab_control)
        self.tab_control.add(self.point_cloud_tab, text="点云预览")
        
        # 3D模型选项卡
        self.model_tab = ttk.Frame(self.tab_control)
        self.tab_control.add(self.model_tab, text="3D模型")
        
        self.tab_control.pack(expand=1, fill="both")
        
        # 状态栏
        status_frame = tk.Frame(self.root, bg="#e0e0e0", height=30)
        status_frame.pack(side=tk.BOTTOM, fill=tk.X)
        
        self.status_var = tk.StringVar()
        self.status_var.set("就绪")
        status_label = tk.Label(status_frame, textvariable=self.status_var, bg="#e0e0e0", anchor=tk.W)
        status_label.pack(side=tk.LEFT, padx=10, pady=5)
        
        self.progress_var = tk.DoubleVar()
        progress_bar = ttk.Progressbar(status_frame, variable=self.progress_var, length=200)
        progress_bar.pack(side=tk.RIGHT, padx=10, pady=5)
    
    def select_image(self):
        """选择图片文件"""
        file_path = filedialog.askopenfilename(
            title="选择图片",
            filetypes=[("图片文件", "*.jpg;*.jpeg;*.png;*.bmp")]
        )
        
        if file_path:
            self.image_path = file_path
            self.image_path_var.set(file_path)
            self.display_original_image()
            self.status_var.set(f"已选择图片: {os.path.basename(file_path)}")
    
    def display_original_image(self):
        """在原始图片选项卡中显示选择的图片"""
        # 清除当前内容
        for widget in self.original_tab.winfo_children():
            widget.destroy()
        
        # 加载并显示图片
        img = Image.open(self.image_path)
        img.thumbnail((800, 600))
        photo = ImageTk.PhotoImage(img)
        
        label = tk.Label(self.original_tab, image=photo)
        label.image = photo
        label.pack(padx=10, pady=10)
    
    def generate_3d_model_threaded(self):
        """在单独线程中生成3D模型，避免界面卡顿"""
        if not self.image_path:
            messagebox.showerror("错误", "请先选择一张图片")
            return
        
        if self.processing_lock.locked():
            messagebox.showinfo("提示", "正在处理中，请等待...")
            return
        
        # 禁用处理按钮
        self.process_button.config(state=tk.DISABLED)
        
        # 启动新线程处理3D模型生成
        self.current_thread = threading.Thread(target=self.generate_3d_model)
        self.current_thread.daemon = True
        self.current_thread.start()
    
    def generate_3d_model(self):
        """生成3D模型"""
        with self.processing_lock:
            self.status_var.set("正在生成3D模型...")
            self.progress_var.set(0)
            self.root.update()
            
            try:
                # 1. 加载图片
                self.progress_var.set(10)
                self.status_var.set("正在加载图片...")
                self.root.update()
                
                image = cv2.imread(self.image_path)
                image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
                
                # 2. 计算深度图
                self.progress_var.set(30)
                self.status_var.set("正在计算深度图...")
                self.root.update()
                
                self.depth_map = self.calculate_depth_map(image)
                
                # 3. 显示深度图
                self.progress_var.set(50)
                self.status_var.set("正在生成深度图预览...")
                self.root.update()
                
                self.root.after(0, self.display_depth_map)
                
                # 4. 生成点云
                self.progress_var.set(70)
                self.status_var.set("正在生成点云...")
                self.root.update()
                
                self.point_cloud = self.generate_point_cloud(image, self.depth_map)
                
                # 5. 显示点云预览
                self.progress_var.set(80)
                self.status_var.set("正在生成点云预览...")
                self.root.update()
                
                self.root.after(0, self.display_point_cloud)
                
                # 6. 生成3D模型
                self.progress_var.set(90)
                self.status_var.set("正在生成3D模型...")
                self.root.update()
                
                self.model_path = self.create_3d_model(self.point_cloud)
                
                # 7. 显示3D模型信息
                self.progress_var.set(100)
                self.status_var.set("3D模型生成完成!")
                self.root.update()
                
                self.root.after(0, self.display_model_info)
                
                # 启用保存按钮
                self.root.after(0, lambda: self.save_button.config(state=tk.NORMAL))
                
                self.root.after(0, lambda: messagebox.showinfo("成功", "3D模型生成成功!"))
                
            except Exception as e:
                self.status_var.set("生成3D模型失败")
                self.root.after(0, lambda: messagebox.showerror("错误", f"生成3D模型时出错: {str(e)}"))
            finally:
                self.progress_var.set(0)
                self.root.after(0, lambda: self.process_button.config(state=tk.NORMAL))
    
    def calculate_depth_map(self, image):
        """计算图片的深度图"""
        if self.depth_method.get() == "MiDaS深度估计":
            try:
                # 确保模型已加载
                if self.midas_model is None:
                    self.load_midas_model()
                    
                # 预处理图像
                input_batch = self.midas_transform(image).to(self.device).unsqueeze(0)
                
                # 预测深度
                with torch.no_grad():
                    prediction = self.midas_model(input_batch)
                    prediction = torch.nn.functional.interpolate(
                        prediction.unsqueeze(1),
                        size=image.shape[:2],
                        mode='bicubic',
                        align_corners=False
                    ).squeeze().cpu().numpy()
                
                # 归一化深度图
                depth_map = (prediction - prediction.min()) / (prediction.max() - prediction.min()) * 255
                depth_map = depth_map.astype(np.uint8)
                
                # 根据细节级别调整深度图
                detail = self.detail_level.get()
                if detail < 3:
                    depth_map = cv2.resize(depth_map, (depth_map.shape[1]//2, depth_map.shape[0]//2))
                    depth_map = cv2.resize(depth_map, (image.shape[1], image.shape[0]))
                elif detail > 3:
                    # 增加更多细节
                    gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
                    edges = cv2.Canny(gray, 50, 150)
                    depth_map = cv2.addWeighted(depth_map, 0.7, edges, 0.3, 0)
                
                return depth_map
                
            except Exception as e:
                messagebox.showerror("深度计算错误", f"使用MiDaS计算深度时出错: {str(e)}")
                # 回退到简单深度估计算法
                return self.calculate_depth_map_simple(image)
        else:
            # 使用简单的边缘检测方法
            return self.calculate_depth_map_simple(image)
    
    def load_midas_model(self):
        """加载MiDaS深度估计模型"""
        self.status_var.set("正在加载深度估计模型...")
        self.root.update()
        
        try:
            # 选择模型类型 (MiDaS_small 速度快，MiDaS_large 精度高)
            model_type = "MiDaS_small" if self.detail_level.get() < 4 else "MiDaS_large"
            
            # 加载模型
            self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
            self.midas_model = torch.hub.load("intel-isl/MiDaS", model_type)
            self.midas_model.to(self.device)
            self.midas_model.eval()
            
            # 加载转换
            self.midas_transform = torch.hub.load("intel-isl/MiDaS", "transforms").small_transform
            
            self.status_var.set("深度估计模型加载完成")
        except Exception as e:
            messagebox.showerror("模型加载错误", f"加载MiDaS模型时出错: {str(e)}")
            raise
    
    def calculate_depth_map_simple(self, image):
        """简单的深度估计算法，用于模型加载失败时的回退"""
        # 转换为灰度图
        gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
        
        # 使用拉普拉斯算子检测边缘，边缘区域通常表示深度变化
        laplacian = cv2.Laplacian(gray, cv2.CV_64F)
        laplacian = np.uint8(np.absolute(laplacian))
        
        # 反转图像，使边缘区域表示近景（较浅的深度）
        depth_map = 255 - laplacian
        
        # 应用高斯模糊以平滑深度图
        depth_map = cv2.GaussianBlur(depth_map, (5, 5), 0)
        
        # 根据细节级别调整深度图
        detail = self.detail_level.get()
        if detail < 3:
            depth_map = cv2.resize(depth_map, (depth_map.shape[1]//2, depth_map.shape[0]//2))
            depth_map = cv2.resize(depth_map, (image.shape[1], image.shape[0]))
        elif detail > 3:
            # 增加更多细节
            edges = cv2.Canny(gray, 50, 150)
            depth_map = cv2.addWeighted(depth_map, 0.7, edges, 0.3, 0)
        
        return depth_map
    
    def display_depth_map(self):
        """显示深度图"""
        # 清除当前内容
        for widget in self.depth_tab.winfo_children():
            widget.destroy()
        
        # 创建图表
        fig = plt.figure(figsize=(8, 6))
        plt.imshow(self.depth_map, cmap='viridis')
        plt.colorbar(label='深度值')
        plt.title('深度图')
        plt.axis('off')
        
        # 将图表添加到Tkinter窗口
        canvas = FigureCanvasTkAgg(fig, master=self.depth_tab)
        canvas.draw()
        canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
    
    def generate_point_cloud(self, image, depth_map):
        """从图像和深度图生成点云"""
        # 创建网格
        height, width = depth_map.shape
        x, y = np.meshgrid(np.arange(width), np.arange(height))
        
        # 归一化深度值
        depth_normalized = depth_map / 255.0
        
        # 增加细节级别对点云密度的影响
        detail = self.detail_level.get()
        step = max(1, 3 - (detail // 2))  # 细节级别越高，步长越小
        
        # 下采样以提高性能
        x = x[::step, ::step]
        y = y[::step, ::step]
        depth_normalized = depth_normalized[::step, ::step]
        image_downsampled = image[::step, ::step]
        
        # 创建点云
        points = np.zeros((x.size, 3))
        colors = np.zeros((x.size, 3))
        
        # 设置点的坐标，添加透视效果
        center_x, center_y = width / 2, height / 2
        focal_length = max(width, height) * 0.7  # 焦距，影响透视效果
        
        x_flat = x.flatten()
        y_flat = y.flatten()
        depth_flat = depth_normalized.flatten()
        
        # 计算3D坐标（简单透视投影）
        z = depth_flat * 100  # 缩放深度值
        x3d = (x_flat - center_x) * z / focal_length
        y3d = (y_flat - center_y) * z / focal_length
        
        points[:, 0] = x3d
        points[:, 1] = y3d
        points[:, 2] = z
        
        # 设置点的颜色
        colors = image_downsampled.reshape(-1, 3) / 255.0
        
        return points, colors
    
    def display_point_cloud(self):
        """显示点云预览"""
        # 清除当前内容
        for widget in self.point_cloud_tab.winfo_children():
            widget.destroy()
        
        points, colors = self.point_cloud
        
        # 优化点云显示，减少点的数量以提高性能
        max_points = 100000  # 限制显示的最大点数
        if len(points) > max_points:
            indices = np.random.choice(len(points), max_points, replace=False)
            points = points[indices]
            colors = colors[indices]
        
        # 创建3D图表
        fig = plt.figure(figsize=(8, 6))
        ax = fig.add_subplot(111, projection='3d')
        
        # 绘制点云
        ax.scatter(points[:, 0], points[:, 1], points[:, 2], 
                  c=colors, s=1, marker='.')
        
        # 设置图表属性
        ax.set_title('点云预览')
        ax.set_xlabel('X')
        ax.set_ylabel('Y')
        ax.set_zlabel('深度')
        
        # 将图表添加到Tkinter窗口
        canvas = FigureCanvasTkAgg(fig, master=self.point_cloud_tab)
        canvas.draw()
        canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
    
    def create_3d_model(self, point_cloud):
        """从点云创建3D模型"""
        points, colors = point_cloud
        
        if self.model_type.get() == "点云":
            return self.create_point_cloud_model(points, colors)
        else:
            try:
                # 尝试使用Open3D生成网格模型
                import open3d as o3d
                return self.create_mesh_model(points, colors)
            except ImportError:
                messagebox.showinfo("提示", "未安装Open3D库，将导出点云模型。安装Open3D可生成网格模型。")
                return self.create_point_cloud_model(points, colors)
            except Exception as e:
                messagebox.showerror("错误", f"生成网格模型失败: {str(e)}")
                return self.create_point_cloud_model(points, colors)
    
    def create_point_cloud_model(self, points, colors):
        """创建点云格式的3D模型"""
        model_path = os.path.join(self.temp_dir, "3d_model.ply")
        
        with open(model_path, 'w') as f:
            # 写入头部信息
            f.write("ply\n")
            f.write("format ascii 1.0\n")
            f.write(f"element vertex {len(points)}\n")
            f.write("property float x\n")
            f.write("property float y\n")
            f.write("property float z\n")
            f.write("property uchar red\n")
            f.write("property uchar green\n")
            f.write("property uchar blue\n")
            f.write("end_header\n")
            
            # 写入顶点数据
            for i in range(len(points)):
                x, y, z = points[i]
                r, g, b = colors[i]
                r = int(r * 255)
                g = int(g * 255)
                b = int(b * 255)
                f.write(f"{x} {y} {z} {r} {g} {b}\n")
        
        return model_path
    
    def create_mesh_model(self, points, colors):
        """使用Open3D创建网格模型"""
        import open3d as o3d
        
        # 创建Open3D点云对象
        pcd = o3d.geometry.PointCloud()
        pcd.points = o3d.utility.Vector3dVector(points)
        pcd.colors = o3d.utility.Vector3dVector(colors)
        
        # 点云降采样（根据细节级别）
        detail = self.detail_level.get()
        if detail < 3:
            pcd = pcd.voxel_down_sample(voxel_size=2.0)
        elif detail > 3:
            pcd = pcd.voxel_down_sample(voxel_size=0.5)
        
        # 计算法线
        pcd.estimate_normals(
            search_param=o3d.geometry.KDTreeSearchParamHybrid(radius=5.0, max_nn=30)
        )
        pcd.orient_normals_towards_camera_location()
        
        # 泊松曲面重建生成网格
        mesh, densities = o3d.geometry.TriangleMesh.create_from_point_cloud_poisson(
            pcd, depth=9
        )
        
        # 密度过滤
        densities = np.asarray(densities)
        density_threshold = np.percentile(densities, 10)
        mesh.remove_vertices_by_mask(densities < density_threshold)
        
        # 保存网格模型
        model_path = os.path.join(self.temp_dir, "3d_model.ply")
        o3d.io.write_triangle_mesh(model_path, mesh)
        
        return model_path
    
    def display_model_info(self):
        """显示3D模型信息"""
        # 清除当前内容
        for widget in self.model_tab.winfo_children():
            widget.destroy()
        
        # 显示模型信息
        model_type = "点云" if self.model_type.get() == "点云" else "网格"
        info_text = f"""
        3D模型生成成功！
        
        模型格式: PLY (Polygon File Format)
        模型类型: {model_type}
        顶点数量: {len(self.point_cloud[0])}
        模型文件大小: {os.path.getsize(self.model_path) / 1024:.2f} KB
        
        注意: 此预览显示的是模型信息，
        完整的3D模型可以保存后使用专业软件查看。
        """
        
        info_label = tk.Label(self.model_tab, text=info_text, font=("Arial", 12),
                             justify=tk.LEFT, bg="#ffffff")
        info_label.pack(padx=20, pady=20)
    
    def save_model(self):
        """保存3D模型"""
        if not self.model_path:
            messagebox.showerror("错误", "没有可用的3D模型")
            return
        
        # 获取保存路径
        save_path = filedialog.asksaveasfilename(
            title="保存3D模型",
            defaultextension=".ply",
            filetypes=[("PLY模型文件", "*.ply"), ("所有文件", "*.*")]
        )
        
        if save_path:
            try:
                # 复制临时文件到保存位置
                shutil.copyfile(self.model_path, save_path)
                messagebox.showinfo("成功", f"3D模型已成功保存到: {save_path}")
                self.status_var.set(f"3D模型已保存: {os.path.basename(save_path)}")
            except Exception as e:
                messagebox.showerror("错误", f"保存模型时出错: {str(e)}")
    
    def __del__(self):
        """清理临时文件"""
        if hasattr(self, 'temp_dir') and os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)

def main():
    root = tk.Tk()
    app = ImageTo3DModelApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()    