import numpy as np
import plotly.graph_objects as go
import plotly.subplots as sp
from scipy.integrate import tplquad
import tkinter as tk
from tkinter import ttk, messagebox
import webbrowser
import os

class TripleIntegralDemo:
    """三重积分交互式演示类 (VS Code版本)"""
    
    def __init__(self):
        # 定义几种常见的被积函数
        self.integrand_functions = {
            '1': self.constant_function,
            'x²+y²+z²': self.quadratic_function,
            'sin(x)+cos(y)+tan(z)': self.trig_function,
            'e^(-x²-y²-z²)': self.gaussian_function,
            'xyz': self.xyz_function
        }
        
        # 定义几种常见的积分区域
        self.region_types = {
            '长方体区域': self.cuboid_region,
            '圆柱体区域': self.cylinder_region,
            '球体区域': self.sphere_region,
            '圆锥体区域': self.cone_region
        }
        
        # 初始参数
        self.current_integrand = '1'
        self.current_region = '长方体区域'
        
        # 积分区域参数 - 按区域类型分组
        self.region_params = {
            '长方体区域': {
                'x_min': 0.0, 'x_max': 1.0,
                'y_min': 0.0, 'y_max': 1.0,
                'z_min': 0.0, 'z_max': 1.0
            },
            '圆柱体区域': {
                'radius': 1.0, 'height': 2.0
            },
            '球体区域': {
                'radius': 1.0
            },
            '圆锥体区域': {
                'radius': 1.0, 'height': 2.0
            }
        }
        
        # 创建Tkinter界面
        self.root = tk.Tk()
        self.root.title("三重积分交互式演示")
        self.root.geometry("1200x600")
        
        # 创建左侧控制面板
        self.control_frame = ttk.Frame(self.root, padding="10")
        self.control_frame.pack(side=tk.LEFT, fill=tk.Y)
        
        # 创建右侧显示区域
        self.display_frame = ttk.Frame(self.root, padding="10")
        self.display_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        
        # 创建被积函数选择
        ttk.Label(self.control_frame, text="被积函数:").pack(anchor=tk.W)
        self.integrand_var = tk.StringVar(value=self.current_integrand)
        for func in self.integrand_functions.keys():
            ttk.Radiobutton(
                self.control_frame,
                text=func,
                variable=self.integrand_var,
                value=func,
                command=self.update_integrand
            ).pack(anchor=tk.W)
        
        ttk.Separator(self.control_frame).pack(fill=tk.X, pady=10)
        
        # 创建区域类型选择
        ttk.Label(self.control_frame, text="积分区域:").pack(anchor=tk.W)
        self.region_var = tk.StringVar(value=self.current_region)
        for region in self.region_types.keys():
            ttk.Radiobutton(
                self.control_frame,
                text=region,
                variable=self.region_var,
                value=region,
                command=self.update_region
            ).pack(anchor=tk.W)
        
        ttk.Separator(self.control_frame).pack(fill=tk.X, pady=10)
        
        # 创建参数控制面板
        self.param_frame = ttk.LabelFrame(self.control_frame, text="参数设置")
        self.param_frame.pack(fill=tk.X, pady=10)
        
        # 创建计算按钮
        self.calculate_button = ttk.Button(
            self.control_frame,
            text="计算积分",
            command=self.calculate_integral
        )
        self.calculate_button.pack(fill=tk.X, pady=10)
        
        # 创建HTML显示区域
        self.html_path = "triple_integral_plot.html"
        
        # 更新参数面板
        self.update_param_panel()
        
        # 初始化绘图
        self.update_plot()
    
    def constant_function(self, x, y, z):
        """常函数: f(x,y,z) = 1"""
        return np.ones_like(x)
    
    def quadratic_function(self, x, y, z):
        """二次函数: f(x,y,z) = x² + y² + z²"""
        return x**2 + y**2 + z**2
    
    def trig_function(self, x, y, z):
        """三角函数: f(x,y,z) = sin(x) + cos(y) + tan(z)"""
        return np.sin(x) + np.cos(y) + np.tan(z)
    
    def gaussian_function(self, x, y, z):
        """高斯函数: f(x,y,z) = e^(-x²-y²-z²)"""
        return np.exp(-(x**2 + y**2 + z**2))
    
    def xyz_function(self, x, y, z):
        """乘积函数: f(x,y,z) = x*y*z"""
        return x * y * z
    
    def cuboid_region(self):
        """长方体区域"""
        params = self.region_params['长方体区域']
        x_min, x_max = params['x_min'], params['x_max']
        y_min, y_max = params['y_min'], params['y_max']
        z_min, z_max = params['z_min'], params['z_max']
        
        # 定义积分限函数
        def z_lower(x, y):
            return z_min
        
        def z_upper(x, y):
            return z_max
        
        def y_lower(x):
            return y_min
        
        def y_upper(x):
            return y_max
        
        return (x_min, x_max, y_lower, y_upper, z_lower, z_upper)
    
    def cylinder_region(self):
        """圆柱体区域"""
        params = self.region_params['圆柱体区域']
        radius = params['radius']
        height = params['height']
        
        # 定义积分限函数
        def z_lower(x, y):
            return 0
        
        def z_upper(x, y):
            return height
        
        def y_lower(x):
            return -np.sqrt(radius**2 - x**2)
        
        def y_upper(x):
            return np.sqrt(radius**2 - x**2)
        
        return (-radius, radius, y_lower, y_upper, z_lower, z_upper)
    
    def sphere_region(self):
        """球体区域"""
        params = self.region_params['球体区域']
        radius = params['radius']
        
        # 定义积分限函数
        def z_lower(x, y):
            return -np.sqrt(radius**2 - x**2 - y**2)
        
        def z_upper(x, y):
            return np.sqrt(radius**2 - x**2 - y**2)
        
        def y_lower(x):
            return -np.sqrt(radius**2 - x**2)
        
        def y_upper(x):
            return np.sqrt(radius**2 - x**2)
        
        return (-radius, radius, y_lower, y_upper, z_lower, z_upper)
    
    def cone_region(self):
        """圆锥体区域"""
        params = self.region_params['圆锥体区域']
        radius = params['radius']
        height = params['height']
        
        # 定义积分限函数
        def z_lower(x, y):
            r_xy = np.sqrt(x**2 + y**2)
            return (r_xy / radius) * height
        
        def z_upper(x, y):
            return height
        
        def y_lower(x):
            return -np.sqrt(radius**2 - x**2)
        
        def y_upper(x):
            return np.sqrt(radius**2 - x**2)
        
        return (-radius, radius, y_lower, y_upper, z_lower, z_upper)
    
    def update_integrand(self):
        """更新被积函数"""
        self.current_integrand = self.integrand_var.get()
        self.update_plot()
    
    def update_region(self):
        """更新积分区域类型"""
        self.current_region = self.region_var.get()
        self.update_param_panel()
        self.update_plot()
    
    def update_param_panel(self):
        """更新参数面板"""
        # 清除当前参数面板
        for widget in self.param_frame.winfo_children():
            widget.destroy()
        
        # 获取当前区域的参数
        params = self.region_params[self.current_region]
        
        # 创建参数滑块
        self.param_entries = {}
        for param_name, param_value in params.items():
            frame = ttk.Frame(self.param_frame)
            frame.pack(fill=tk.X, pady=5)
            
            ttk.Label(frame, text=f"{param_name}:").pack(side=tk.LEFT, padx=5)
            
            # 创建参数输入框
            var = tk.DoubleVar(value=param_value)
            entry = ttk.Entry(frame, textvariable=var, width=10)
            entry.pack(side=tk.LEFT, padx=5)
            
            # 创建参数滑块
            slider = ttk.Scale(
                frame,
                from_=-5.0 if 'min' in param_name else 0.0,
                to=5.0 if 'max' in param_name else 10.0,
                orient=tk.HORIZONTAL,
                length=200,
                variable=var,
                command=lambda s, p=param_name: self.update_param(p, float(s))
            )
            slider.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
            
            self.param_entries[param_name] = var
    
    def update_param(self, param_name, value):
        """更新参数值"""
        self.region_params[self.current_region][param_name] = value
        self.update_plot()
    
    def calculate_integral(self):
        """计算三重积分"""
        try:
            # 获取积分限
            x_min, x_max, y_lower, y_upper, z_lower, z_upper = self.region_types[self.current_region]()
            
            # 获取被积函数
            integrand = self.integrand_functions[self.current_integrand]
            
            # 计算三重积分
            result, error = tplquad(integrand, x_min, x_max, y_lower, y_upper, z_lower, z_upper)
            
            # 显示结果
            messagebox.showinfo(
                "积分结果",
                f"积分表达式: ∭{self.current_integrand} dV\n"
                f"积分结果: {result:.6f}\n"
                f"误差估计: {error:.2e}"
            )
            
            # 更新图表中的结果表格
            self.update_result_table(result, error)
            
        except Exception as e:
            messagebox.showerror("计算错误", f"计算积分时出错: {str(e)}")
    
    def update_plot(self):
        """更新图形"""
        # 创建图表
        self.fig = sp.make_subplots(
            rows=1, cols=2,
            specs=[[{'type': 'scatter3d'}, {'type': 'table'}]],
            subplot_titles=('积分区域', '参数设置')
        )
        
        # 根据当前区域类型绘制积分区域
        if self.current_region == '长方体区域':
            self.plot_cuboid()
        elif self.current_region == '圆柱体区域':
            self.plot_cylinder()
        elif self.current_region == '球体区域':
            self.plot_sphere()
        elif self.current_region == '圆锥体区域':
            self.plot_cone()
        
        # 设置图表布局
        self.fig.update_layout(
            title_text=f"三重积分交互式演示 - 被积函数: {self.current_integrand}, 积分区域: {self.current_region}",
            height=600,
            showlegend=False
        )
        
        # 设置3D坐标轴
        self.fig.update_layout(
            scene=dict(
                xaxis_title='X',
                yaxis_title='Y',
                zaxis_title='Z',
                aspectmode='cube'
            )
        )
        
        # 保存图表为HTML文件
        self.fig.write_html(self.html_path, auto_open=False)
        
        # 在浏览器中打开
        webbrowser.open('file://' + os.path.realpath(self.html_path))
    
    def plot_cuboid(self):
        """绘制长方体"""
        params = self.region_params['长方体区域']
        x_min, x_max = params['x_min'], params['x_max']
        y_min, y_max = params['y_min'], params['y_max']
        z_min, z_max = params['z_min'], params['z_max']
        
        # 定义长方体的顶点
        vertices = [
            [x_min, y_min, z_min],
            [x_max, y_min, z_min],
            [x_max, y_max, z_min],
            [x_min, y_max, z_min],
            [x_min, y_min, z_max],
            [x_max, y_min, z_max],
            [x_max, y_max, z_max],
            [x_min, y_max, z_max]
        ]
        
        # 定义长方体的面
        faces = [
            [0, 1, 2, 3],  # 底面
            [4, 5, 6, 7],  # 顶面
            [0, 1, 5, 4],  # 前面
            [2, 3, 7, 6],  # 后面
            [1, 2, 6, 5],  # 右面
            [0, 3, 7, 4]   # 左面
        ]
        
        # 创建3D网格
        for face in faces:
            x = [vertices[i][0] for i in face] + [vertices[face[0]][0]]
            y = [vertices[i][1] for i in face] + [vertices[face[0]][1]]
            z = [vertices[i][2] for i in face] + [vertices[face[0]][2]]
            
            self.fig.add_trace(
                go.Scatter3d(
                    x=x, y=y, z=z,
                    mode='lines',
                    line=dict(color='blue', width=2)
                )
            )
    
    def plot_cylinder(self):
        """绘制圆柱体"""
        params = self.region_params['圆柱体区域']
        radius = params['radius']
        height = params['height']
        
        # 绘制侧面
        theta = np.linspace(0, 2*np.pi, 50)
        z = np.linspace(0, height, 50)
        theta, z = np.meshgrid(theta, z)
        x = radius * np.cos(theta)
        y = radius * np.sin(theta)
        
        self.fig.add_trace(
            go.Surface(
                x=x, y=y, z=z,
                opacity=0.3,
                colorscale='Viridis'
            )
        )
        
        # 绘制底面和顶面
        r = np.linspace(0, radius, 50)
        t = np.linspace(0, 2*np.pi, 50)
        r, t = np.meshgrid(r, t)
        x = r * np.cos(t)
        y = r * np.sin(t)
        
        self.fig.add_trace(
            go.Surface(
                x=x, y=y, z=np.zeros_like(x),
                opacity=0.3,
                colorscale='Viridis'
            )
        )
        
        self.fig.add_trace(
            go.Surface(
                x=x, y=y, z=height*np.ones_like(x),
                opacity=0.3,
                colorscale='Viridis'
            )
        )
    
    def plot_sphere(self):
        """绘制球体"""
        params = self.region_params['球体区域']
        radius = params['radius']
        
        # 绘制球面
        u, v = np.mgrid[0:2*np.pi:50j, 0:np.pi:25j]
        x = radius * np.cos(u) * np.sin(v)
        y = radius * np.sin(u) * np.sin(v)
        z = radius * np.cos(v)
        
        self.fig.add_trace(
            go.Surface(
                x=x, y=y, z=z,
                opacity=0.3,
                colorscale='RdBu'
            )
        )
    
    def plot_cone(self):
        """绘制圆锥体"""
        params = self.region_params['圆锥体区域']
        radius = params['radius']
        height = params['height']
        
        # 绘制圆锥面
        u, v = np.mgrid[0:2*np.pi:50j, 0:radius:25j]
        x = v * np.cos(u)
        y = v * np.sin(u)
        z = (v / radius) * height
        
        self.fig.add_trace(
            go.Surface(
                x=x, y=y, z=z,
                opacity=0.3,
                colorscale='YlOrRd'
            )
        )
        
        # 绘制底面
        r, t = np.mgrid[0:radius:25j, 0:2*np.pi:50j]
        x = r * np.cos(t)
        y = r * np.sin(t)
        
        self.fig.add_trace(
            go.Surface(
                x=x, y=y, z=np.zeros_like(x),
                opacity=0.3,
                colorscale='YlOrRd'
            )
        )
    
    def update_result_table(self, result, error):
        """更新结果表格"""
        # 创建参数表格
        params = self.region_params[self.current_region]
        param_names = list(params.keys())
        param_values = [f"{v:.2f}" for v in params.values()]
        
        # 更新表格数据
        self.fig.update_traces(
            row=1, col=2,
            cells=dict(
                values=[
                    ['参数', '值'],
                    param_names,
                    param_values
                ]
            )
        )
        
        # 保存更新后的图表
        self.fig.write_html(self.html_path, auto_open=False)
        
        # 在浏览器中重新打开
        webbrowser.open('file://' + os.path.realpath(self.html_path))
    
    def run(self):
        """运行应用程序"""
        self.root.mainloop()

if __name__ == "__main__":
    # 创建并运行应用程序
    demo = TripleIntegralDemo()
    demo.run()    