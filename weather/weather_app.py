# https://home.openweathermap.org/api_keys  # api key website

import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import requests
import json
import datetime
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import numpy as np
import os

# 设置中文字体支持
plt.rcParams["font.family"] = ["SimHei", "WenQuanYi Micro Hei", "Heiti TC"]

class WeatherApp:
    def __init__(self, root):
        self.root = root
        self.root.title("天气预报应用")
        self.root.geometry("700x900")
        self.root.configure(bg="#f0f0f0")
        # http://api.openweathermap.org/data/2.5/weather?q=Chengdu&units=metric&appid=bc804231691a5ae2678f4637af64ea1e  # 测试接口
        # API 配置
        self.api_key = "bc804231691a5ae2678f4637af64ea1e"  # 替换为你自己的OpenWeatherMap API密钥
        #   self.api_key = "你的API密钥"  # 替换为你自己的OpenWeatherMap API密钥
        self.base_url = "http://api.openweathermap.org/data/2.5/"

        # 创建界面
        self.create_widgets()
        
    def create_widgets(self):
        # 顶部框架 - 搜索区域
        top_frame = tk.Frame(self.root, bg="#f0f0f0", padx=10, pady=10)
        top_frame.pack(fill=tk.X)
        
        # 城市输入框
        tk.Label(top_frame, text="城市:", bg="#f0f0f0", font=("Arial", 12)).pack(side=tk.LEFT, padx=5)
        self.city_entry = tk.Entry(top_frame, font=("Arial", 12), width=20)
        self.city_entry.pack(side=tk.LEFT, padx=5)
        self.city_entry.insert(0, "guangzhou")  #这里为英文 #chongqing 
        
        # 国家代码输入框
        tk.Label(top_frame, text="国家代码:", bg="#f0f0f0", font=("Arial", 12)).pack(side=tk.LEFT, padx=5)
        self.country_entry = tk.Entry(top_frame, font=("Arial", 12), width=5)
        self.country_entry.pack(side=tk.LEFT, padx=5)
        self.country_entry.insert(0, "CN")
        
        # 搜索按钮
        search_btn = tk.Button(top_frame, text="查询天气", font=("Arial", 12), 
                              bg="#4CAF50", fg="white", command=self.get_weather)
        search_btn.pack(side=tk.LEFT, padx=10)
        
        # 主框架 - 天气信息显示
        main_frame = tk.Frame(self.root, bg="#f0f0f0", padx=10, pady=10)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 当前天气信息框架
        current_frame = tk.LabelFrame(main_frame, text="当前天气", font=("Arial", 12), 
                                     bg="#f0f0f0", padx=10, pady=10)
        current_frame.pack(fill=tk.X, pady=10)
        
        # 当前天气图标
        self.current_icon = tk.Label(current_frame, text="🌤️", font=("Arial", 48), bg="#f0f0f0")
        self.current_icon.pack(side=tk.LEFT, padx=20)
        
        # 当前天气详情
        self.current_info = tk.Label(current_frame, text="", font=("Arial", 14), bg="#f0f0f0", justify=tk.LEFT)
        self.current_info.pack(side=tk.LEFT, padx=20)
        
        # 天气预报框架
        forecast_frame = tk.LabelFrame(main_frame, text="5天天气预报", font=("Arial", 12), 
                                      bg="#f0f0f0", padx=10, pady=10)
        forecast_frame.pack(fill=tk.BOTH, expand=True, pady=10)
        
        # 创建天气预报标签
        self.forecast_labels = []
        for i in range(5):
            day_frame = tk.Frame(forecast_frame, bg="#e0e0e0", relief=tk.RAISED, bd=1)
            day_frame.pack(fill=tk.X, pady=5, ipady=5)
            
            day_label = tk.Label(day_frame, text="", font=("Arial", 12), bg="#e0e0e0", width=10)
            day_label.pack(side=tk.LEFT, padx=10)
            
            icon_label = tk.Label(day_frame, text="", font=("Arial", 24), bg="#e0e0e0", width=5)
            icon_label.pack(side=tk.LEFT, padx=10)
            
            temp_label = tk.Label(day_frame, text="", font=("Arial", 12), bg="#e0e0e0", width=15)
            temp_label.pack(side=tk.LEFT, padx=10)
            
            desc_label = tk.Label(day_frame, text="", font=("Arial", 12), bg="#e0e0e0")
            desc_label.pack(side=tk.LEFT, padx=10)
            
            self.forecast_labels.append((day_label, icon_label, temp_label, desc_label))
        
        # 温度趋势图框架
        chart_frame = tk.LabelFrame(main_frame, text="温度趋势图", font=("Arial", 12), 
                                   bg="#f0f0f0", padx=10, pady=10)
        chart_frame.pack(fill=tk.BOTH, expand=True, pady=10)
        
        # 创建图表
        self.fig = Figure(figsize=(8, 3), dpi=100)
        self.ax = self.fig.add_subplot(111)
        self.canvas = FigureCanvasTkAgg(self.fig, master=chart_frame)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        
    def get_weather(self):
        city = self.city_entry.get().strip()
        country = self.country_entry.get().strip()
        
        if not city:
            messagebox.showerror("错误", "请输入城市名称")
            return
        
        try:
            # 获取当前天气
            current_url = f"{self.base_url}weather?q={city},{country}&appid={self.api_key}&units=metric&lang=zh_cn"
            current_response = requests.get(current_url)
            current_data = current_response.json()
            
            if current_data["cod"] != 200:
                messagebox.showerror("错误", f"无法获取天气数据: {current_data['message']}")
                return
            
            # 获取5天/3小时天气预报
            forecast_url = f"{self.base_url}forecast?q={city},{country}&appid={self.api_key}&units=metric&lang=zh_cn"
            forecast_response = requests.get(forecast_url)
            forecast_data = forecast_response.json()
            
            if forecast_data["cod"] != "200":
                messagebox.showerror("错误", f"无法获取预报数据: {forecast_data['message']}")
                return
            
            # 更新UI
            self.update_current_weather(current_data)
            self.update_forecast(forecast_data)
            self.update_temperature_chart(forecast_data)
            
        except Exception as e:
            messagebox.showerror("错误", f"发生错误: {str(e)}")
    
    def update_current_weather(self, data):
        city = data["name"]
        country = data["sys"]["country"]
        temp = data["main"]["temp"]
        feels_like = data["main"]["feels_like"]
        humidity = data["main"]["humidity"]
        pressure = data["main"]["pressure"]
        weather_desc = data["weather"][0]["description"].title()
        weather_icon = self.get_weather_icon(data["weather"][0]["icon"])
        
        # 更新当前天气图标
        self.current_icon.config(text=weather_icon)
        
        # 更新当前天气信息
        info_text = f"{city}, {country}\n"
        info_text += f"温度: {temp}°C\n"
        info_text += f"体感温度: {feels_like}°C\n"
        info_text += f"天气: {weather_desc}\n"
        info_text += f"湿度: {humidity}%\n"
        info_text += f"气压: {pressure} hPa"
        
        self.current_info.config(text=info_text)
    
    def update_forecast(self, data):
        # 提取每天的天气预报（每天取中午12点左右的数据点）
        daily_forecasts = []
        for item in data["list"]:
            dt = datetime.datetime.fromtimestamp(item["dt"])
            if dt.hour == 12:  # 中午12点左右的数据
                daily_forecasts.append(item)
        
        # 如果没有中午12点的数据，选择最接近的时间点
        if len(daily_forecasts) < 5:
            daily_forecasts = []
            days = set()
            for item in data["list"]:
                dt = datetime.datetime.fromtimestamp(item["dt"])
                day = dt.date()
                if day not in days and len(daily_forecasts) < 5:
                    days.add(day)
                    daily_forecasts.append(item)
        
        # 更新天气预报标签
        for i, forecast in enumerate(daily_forecasts[:5]):
            dt = datetime.datetime.fromtimestamp(forecast["dt"])
            day_name = dt.strftime("%A")
            temp_min = forecast["main"]["temp_min"]
            temp_max = forecast["main"]["temp_max"]
            weather_desc = forecast["weather"][0]["description"].title()
            weather_icon = self.get_weather_icon(forecast["weather"][0]["icon"])
            
            self.forecast_labels[i][0].config(text=day_name)
            self.forecast_labels[i][1].config(text=weather_icon)
            self.forecast_labels[i][2].config(text=f"{temp_min}°C - {temp_max}°C")
            self.forecast_labels[i][3].config(text=weather_desc)
    
    def update_temperature_chart(self, data):
        # 清空图表
        self.ax.clear()
        
        # 提取未来40个时间点（5天）的温度数据
        dates = []
        temps = []
        
        for item in data["list"]:
            dt = datetime.datetime.fromtimestamp(item["dt"])
            dates.append(dt.strftime("%m-%d %H:%M"))
            temps.append(item["main"]["temp"])
        
        # 绘制温度折线图
        x = np.arange(len(dates))
        self.ax.plot(x, temps, 'b-', linewidth=2)
        self.ax.set_xticks(x[::8])  # 每8个数据点显示一个标签
        self.ax.set_xticklabels(dates[::8], rotation=45)
        self.ax.set_ylabel('温度 (°C)')
        self.ax.set_title('未来5天温度趋势')
        self.ax.grid(True)
        
        # 高亮显示最高和最低温度
        max_temp_idx = np.argmax(temps)
        min_temp_idx = np.argmin(temps)
        self.ax.scatter(max_temp_idx, temps[max_temp_idx], color='red', s=50, label=f'最高: {temps[max_temp_idx]:.1f}°C')
        self.ax.scatter(min_temp_idx, temps[min_temp_idx], color='green', s=50, label=f'最低: {temps[min_temp_idx]:.1f}°C')
        self.ax.legend()
        
        # 调整布局并刷新画布
        self.fig.tight_layout()
        self.canvas.draw()
    
    def get_weather_icon(self, icon_code):
        # 根据OpenWeatherMap的图标代码返回对应的表情符号
        icons = {
            '01d': '☀️',  # 晴天（白天）
            '01n': '🌙',  # 晴天（夜晚）
            '02d': '🌤️',  # 少云（白天）
            '02n': '☁️',  # 少云（夜晚）
            '03d': '☁️',  # 多云（白天）
            '03n': '☁️',  # 多云（夜晚）
            '04d': '☁️',  # 阴天（白天）
            '04n': '☁️',  # 阴天（夜晚）
            '05d': '🌫️',  # 薄雾（白天）
            '05n': '🌫️',  # 薄雾（夜晚）
            '09d': '🌧️',  # 小雨（白天）
            '09n': '🌧️',  # 小雨（夜晚）
            '10d': '🌦️',  # 中雨（白天）
            '10n': '🌦️',  # 中雨（夜晚）
            '11d': '⛈️',  # 雷阵雨（白天）
            '11n': '⛈️',  # 雷阵雨（夜晚）
            '13d': '❄️',  # 雪（白天）
            '13n': '❄️',  # 雪（夜晚）
            '50d': '🌫️',  # 雾（白天）
            '50n': '🌫️',  # 雾（夜晚）
        }
        return icons.get(icon_code, '❓')

if __name__ == "__main__":
    root = tk.Tk()
    app = WeatherApp(root)
    root.mainloop()    