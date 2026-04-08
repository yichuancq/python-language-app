import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import pymysql
import configparser
import datetime
import os
import logging
from typing import Optional

# 配置日志输出到控制台，增加调试级别日志
logging.basicConfig(
    level=logging.DEBUG,  # 改为DEBUG级别以显示更多调试信息
    format='%(asctime)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)

class MySQLQueryInterface:
    def __init__(self, root):
        self.root = root
        self.root.title("航班消息数据查询系统")
        self.root.geometry("1200x800")
        self.root.minsize(1000, 600)
        
        # 设置中文字体支持
        self.style = ttk.Style()
        self.style.configure("Treeview.Heading", font=("SimHei", 10, "bold"))
        self.style.configure("Treeview", font=("SimHei", 10))
        self.style.configure("Date.TEntry", font=("SimHei", 10), padding=5)
        self.style.configure("TLabel", font=("SimHei", 10))
        self.style.configure("TButton", font=("SimHei", 10))
        
        # 数据库连接
        self.db_conn = None
        
        # 分页相关变量
        self.current_page = 1
        self.page_size = 500
        self.total_records = 0
        self.total_pages = 0
        self.last_query_sql = ""
        self.last_query_params = []
        
        # 存储日期控件（key:标识, value:Entry对象）
        self.date_entries: dict[str, ttk.Entry] = {}
        
        # 创建主布局（上下布局）
        self.create_main_layout()
        
        # 初始化时间控件
        self.init_date_fields()
        
        # 连接数据库
        self.connect_db()
    
    def create_main_layout(self):
        """创建上下布局：上方查询条件，下方结果展示"""
        # 主容器
        main_container = ttk.Frame(self.root, padding="10")
        main_container.pack(fill=tk.BOTH, expand=True)
        
        # 上方查询条件面板（固定高度，可滚动）
        criteria_frame = ttk.LabelFrame(main_container, text="查询条件", padding="10")
        criteria_frame.pack(fill=tk.X, pady=(0, 10))
        
        # 添加滚动条支持，防止条件过多时溢出
        criteria_canvas = tk.Canvas(criteria_frame)
        criteria_scrollbar = ttk.Scrollbar(criteria_frame, orient="vertical", command=criteria_canvas.yview)
        criteria_scrollable_frame = ttk.Frame(criteria_canvas)
        
        criteria_scrollable_frame.bind(
            "<Configure>",
            lambda e: criteria_canvas.configure(scrollregion=criteria_canvas.bbox("all"))
        )
        
        criteria_canvas.create_window((0, 0), window=criteria_scrollable_frame, anchor="nw")
        criteria_canvas.configure(yscrollcommand=criteria_scrollbar.set)
        
        criteria_canvas.pack(side="left", fill=tk.X, expand=True)
        criteria_scrollbar.pack(side="right", fill=tk.Y)
        
        # 构建查询条件
        self.build_criteria_panel(criteria_scrollable_frame)
        
        # 下方结果展示面板（填充剩余空间）
        result_frame = ttk.LabelFrame(main_container, text="查询结果", padding="10")
        result_frame.pack(fill=tk.BOTH, expand=True)
        
        # 构建结果展示区
        self.build_result_panel(result_frame)
    
    def build_criteria_panel(self, parent):
        """构建查询条件面板（上下布局优化版）"""
        # 使用网格布局管理查询条件，更紧凑高效
        criteria_grid = ttk.Frame(parent)
        criteria_grid.pack(fill=tk.X, padx=5, pady=5)
        
        # 第一行：航司、航班号、出发地、目的地
        ttk.Label(criteria_grid, text="航司:").grid(row=0, column=0, padx=(0, 5), pady=5, sticky="e")
        self.awcd_entry = ttk.Entry(criteria_grid, width=10)
        self.awcd_entry.grid(row=0, column=1, padx=(0, 15), pady=5, sticky="w")
        
        ttk.Label(criteria_grid, text="航班号:").grid(row=0, column=2, padx=(0, 5), pady=5, sticky="e")
        self.flno_entry = ttk.Entry(criteria_grid, width=10)
        self.flno_entry.grid(row=0, column=3, padx=(0, 15), pady=5, sticky="w")
        
        ttk.Label(criteria_grid, text="出发地:").grid(row=0, column=4, padx=(0, 5), pady=5, sticky="e")
        self.apsd_entry = ttk.Entry(criteria_grid, width=10)
        self.apsd_entry.grid(row=0, column=5, padx=(0, 15), pady=5, sticky="w")
        
        ttk.Label(criteria_grid, text="目的地:").grid(row=0, column=6, padx=(0, 5), pady=5, sticky="e")
        self.aped_entry = ttk.Entry(criteria_grid, width=10)
        self.aped_entry.grid(row=0, column=7, padx=(0, 15), pady=5, sticky="w")
        
        # 第二行：机号、报文类型、飞行日期
        ttk.Label(criteria_grid, text="机号:").grid(row=1, column=0, padx=(0, 5), pady=5, sticky="e")
        self.cfno_entry = ttk.Entry(criteria_grid, width=10)
        self.cfno_entry.grid(row=1, column=1, padx=(0, 15), pady=5, sticky="w")
        
        ttk.Label(criteria_grid, text="报文类型:").grid(row=1, column=2, padx=(0, 5), pady=5, sticky="e")
        self.msg_type_entry = ttk.Entry(criteria_grid, width=10)
        self.msg_type_entry.grid(row=1, column=3, padx=(0, 15), pady=5, sticky="w")
        
        ttk.Label(criteria_grid, text="飞行日期:").grid(row=1, column=4, padx=(0, 5), pady=5, sticky="e")
        self.fly_day_entry = ttk.Entry(criteria_grid, width=12, style="Date.TEntry", state="readonly")
        self.fly_day_entry.grid(row=1, column=5, padx=(0, 5), pady=5, sticky="w")
        self.fly_day_entry.bind("<Button-1>", lambda e: self.show_custom_date_picker("fly_day"))
        ttk.Button(criteria_grid, text="清除", command=lambda: self.clear_date_field("fly_day")).grid(row=1, column=6, padx=(0, 15), pady=5, sticky="w")
        
        # 第三行：接报日期范围
        ttk.Label(criteria_grid, text="接报日期从:").grid(row=2, column=0, padx=(0, 5), pady=5, sticky="e")
        self.receive_from_entry = ttk.Entry(criteria_grid, width=12, style="Date.TEntry", state="readonly")
        self.receive_from_entry.grid(row=2, column=1, padx=(0, 5), pady=5, sticky="w")
        self.receive_from_entry.bind("<Button-1>", lambda e: self.show_custom_date_picker("receive_from"))
        ttk.Button(criteria_grid, text="清除", command=lambda: self.clear_date_field("receive_from")).grid(row=2, column=2, padx=(0, 15), pady=5, sticky="w")
        
        ttk.Label(criteria_grid, text="接报日期到:").grid(row=2, column=3, padx=(0, 5), pady=5, sticky="e")
        self.receive_to_entry = ttk.Entry(criteria_grid, width=12, style="Date.TEntry", state="readonly")
        self.receive_to_entry.grid(row=2, column=4, padx=(0, 5), pady=5, sticky="w")
        self.receive_to_entry.bind("<Button-1>", lambda e: self.show_custom_date_picker("receive_to"))
        ttk.Button(criteria_grid, text="清除", command=lambda: self.clear_date_field("receive_to")).grid(row=2, column=5, padx=(0, 15), pady=5, sticky="w")
        
        # 操作按钮区域（查询、清空、统计）
        btn_frame = ttk.Frame(parent)
        btn_frame.pack(fill=tk.X, padx=5, pady=10)
        
        self.query_btn = ttk.Button(btn_frame, text="查询", command=self.execute_query)
        self.query_btn.pack(side=tk.LEFT, padx=(0, 10), fill=tk.X, expand=True)
        
        self.clear_btn = ttk.Button(btn_frame, text="清空所有条件", command=self.clear_criteria)
        self.clear_btn.pack(side=tk.LEFT, padx=(0, 10), fill=tk.X, expand=True)
        
        self.count_btn = ttk.Button(btn_frame, text="统计总数", command=self.count_total)
        self.count_btn.pack(side=tk.LEFT, padx=(0, 10), fill=tk.X, expand=True)
        
        ttk.Button(btn_frame, text="清除所有日期筛选", command=self.clear_all_date_fields).pack(side=tk.LEFT, fill=tk.X, expand=True)
    
    def build_result_panel(self, parent):
        """构建结果展示面板（上下布局优化版）"""
        # 结果区域使用填充布局
        result_container = ttk.Frame(parent)
        result_container.pack(fill=tk.BOTH, expand=True)
        
        # 表格和滚动条
        tree_frame = ttk.Frame(result_container)
        tree_frame.pack(fill=tk.BOTH, expand=True)
        
        # 垂直滚动条
        scrollbar_y = ttk.Scrollbar(tree_frame, orient=tk.VERTICAL)
        scrollbar_y.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 水平滚动条
        scrollbar_x = ttk.Scrollbar(tree_frame, orient=tk.HORIZONTAL)
        scrollbar_x.pack(side=tk.BOTTOM, fill=tk.X)
        
        # 结果表格
        columns = [
            "id", "awcd", "apsd", "aped", "flno", "cfno", 
            "adno", "chno", "bano", "frew", "posw", "bagw",
            "msg_type", "fly_day", "receive_time_plus8", "receive_time", 
            "file_path", "create_time", "update_time"
        ]
        column_names = [
            "ID", "航司", "出发地", "目的地", "航班号", "机号",
            "成人数量", "儿童数量", "婴儿数量", "货量", "邮重", "行重",
            "报文类型", "飞行时间", "加8小时时间", "接报时间", 
            "报文路径", "创建时间", "更新时间"
        ]
        
        self.result_tree = ttk.Treeview(
            tree_frame, 
            columns=columns, 
            show="headings",
            yscrollcommand=scrollbar_y.set,
            xscrollcommand=scrollbar_x.set
        )
        
        # 绑定滚动条
        scrollbar_y.config(command=self.result_tree.yview)
        scrollbar_x.config(command=self.result_tree.xview)
        
        # 设置列名和宽度
        for col, name in zip(columns, column_names):
            self.result_tree.heading(col, text=name)
            # 根据内容调整列宽
            if col == "id":
                width = 60
            elif col == "file_path":
                width = 200
            elif "time" in col:
                width = 140
            else:
                width = 90
            self.result_tree.column(col, width=width, anchor=tk.CENTER)
        
        self.result_tree.pack(fill=tk.BOTH, expand=True)
        
        # 报文路径列点击事件
        self.result_tree.bind('<ButtonRelease-1>', self.on_tree_click)
        
        # 状态栏和分页控件区域
        status_pagination_frame = ttk.Frame(result_container)
        status_pagination_frame.pack(fill=tk.X, pady=5)
        
        # 左侧状态栏
        status_frame = ttk.Frame(status_pagination_frame)
        status_frame.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        self.status_var = tk.StringVar(value="就绪")
        ttk.Label(status_frame, textvariable=self.status_var).pack(side=tk.LEFT)
        
        self.count_var = tk.StringVar(value="记录数: 0 / 总: 0")
        ttk.Label(status_frame, textvariable=self.count_var).pack(side=tk.LEFT, padx=20)
        
        # 右侧分页控件
        pagination_frame = ttk.Frame(status_pagination_frame)
        pagination_frame.pack(side=tk.RIGHT)
        
        self.first_page_btn = ttk.Button(pagination_frame, text="首页", command=self.first_page)
        self.first_page_btn.pack(side=tk.LEFT, padx=2)
        
        self.prev_page_btn = ttk.Button(pagination_frame, text="上一页", command=self.prev_page)
        self.prev_page_btn.pack(side=tk.LEFT, padx=2)
        
        self.page_info_var = tk.StringVar(value="第 0 页 / 共 0 页")
        ttk.Label(pagination_frame, textvariable=self.page_info_var).pack(side=tk.LEFT, padx=5)
        
        self.next_page_btn = ttk.Button(pagination_frame, text="下一页", command=self.next_page)
        self.next_page_btn.pack(side=tk.LEFT, padx=2)
        
        self.last_page_btn = ttk.Button(pagination_frame, text="末页", command=self.last_page)
        self.last_page_btn.pack(side=tk.LEFT, padx=2)
        
        # 更新分页按钮状态
        self.update_pagination_buttons()
    
    def init_date_fields(self):
        """初始化日期控件：注册所有Entry并清空"""
        self.date_entries = {
            "fly_day": self.fly_day_entry,
            "receive_from": self.receive_from_entry,
            "receive_to": self.receive_to_entry
        }
        self.clear_all_date_fields()
        logging.info("日期控件初始化完成")
    
    # 自定义日期选择器实现
    def show_custom_date_picker(self, field_key: str) -> None:
        """显示自定义日期选择弹窗"""
        # 创建弹窗窗口
        date_window = tk.Toplevel(self.root)
        date_window.title(f"选择{self._get_field_name(field_key)}")
        date_window.geometry("300x220")
        date_window.resizable(False, False)
        date_window.transient(self.root)  # 设为主窗口的子窗口
        date_window.grab_set()  # 锁定焦点
        
        # 获取当前日期作为默认值
        today = datetime.date.today()
        current_year = today.year
        current_month = today.month
        current_day = today.day
        
        # 存储选择的日期
        self.selected_year = tk.IntVar(value=current_year)
        self.selected_month = tk.IntVar(value=current_month)
        self.selected_day = tk.IntVar(value=current_day)
        
        # 年份选择
        year_frame = ttk.Frame(date_window, padding=(10, 10, 10, 0))
        year_frame.pack(fill=tk.X)
        ttk.Label(year_frame, text="年:").pack(side=tk.LEFT, padx=(0, 5))
        year_combo = ttk.Combobox(
            year_frame, 
            textvariable=self.selected_year,
            values=list(range(current_year - 5, current_year + 6)),  # ±5年范围
            state="readonly",
            width=6
        )
        year_combo.pack(side=tk.LEFT, padx=(0, 15))
        
        # 月份选择
        month_frame = ttk.Frame(date_window, padding=(10, 0, 10, 0))
        month_frame.pack(fill=tk.X)
        ttk.Label(month_frame, text="月:").pack(side=tk.LEFT, padx=(0, 5))
        month_combo = ttk.Combobox(
            month_frame, 
            textvariable=self.selected_month,
            values=list(range(1, 13)),
            state="readonly",
            width=4
        )
        month_combo.pack(side=tk.LEFT, padx=(0, 15))
        
        # 日期选择
        day_frame = ttk.Frame(date_window, padding=(10, 0, 10, 10))
        day_frame.pack(fill=tk.X)
        ttk.Label(day_frame, text="日:").pack(side=tk.LEFT, padx=(0, 5))
        self.day_combo = ttk.Combobox(
            day_frame, 
            textvariable=self.selected_day,
            state="readonly",
            width=4
        )
        self.day_combo.pack(side=tk.LEFT, padx=(0, 15))
        self.update_day_options(current_year, current_month)  # 初始加载天数
        
        # 绑定年月变化事件（动态更新天数）
        year_combo.bind("<<ComboboxSelected>>", self.on_year_month_change)
        month_combo.bind("<<ComboboxSelected>>", self.on_year_month_change)
        
        # 确认/取消按钮
        btn_frame = ttk.Frame(date_window, padding=(10, 0, 10, 10))
        btn_frame.pack(fill=tk.X)
        confirm_btn = ttk.Button(
            btn_frame, 
            text="确认", 
            command=lambda: self.confirm_date_selection(field_key, date_window)
        )
        confirm_btn.pack(side=tk.LEFT, padx=(0, 10))
        cancel_btn = ttk.Button(
            btn_frame, 
            text="取消", 
            command=date_window.destroy
        )
        cancel_btn.pack(side=tk.LEFT)
        
        # 居中显示弹窗
        date_window.update_idletasks()
        width = date_window.winfo_width()
        height = date_window.winfo_height()
        x = (self.root.winfo_width() // 2) - (width // 2) + self.root.winfo_x()
        y = (self.root.winfo_height() // 2) - (height // 2) + self.root.winfo_y()
        date_window.geometry(f"+{x}+{y}")
    
    def on_year_month_change(self, event=None):
        """当年月变化时，更新日期下拉框的可选值"""
        try:
            year = self.selected_year.get()
            month = self.selected_month.get()
            self.update_day_options(year, month)
        except Exception as e:
            logging.error(f"更新日期选项失败: {str(e)}")
    
    def update_day_options(self, year: int, month: int):
        """根据年月计算当月天数并更新下拉框"""
        try:
            # 计算当月天数（处理2月闰年情况）
            if month in [4, 6, 9, 11]:
                max_day = 30
            elif month == 2:
                # 判断闰年
                if (year % 4 == 0 and year % 100 != 0) or (year % 400 == 0):
                    max_day = 29
                else:
                    max_day = 28
            else:
                max_day = 31
            
            # 更新日期下拉框选项
            self.day_combo['values'] = list(range(1, max_day + 1))
            
            # 调整当前选择的日期
            current_day = self.selected_day.get()
            if current_day > max_day:
                self.selected_day.set(max_day)
                
        except Exception as e:
            logging.error(f"计算天数失败: {str(e)}")
            self.day_combo['values'] = list(range(1, 32))  # 异常时默认显示31天
    
    def confirm_date_selection(self, field_key: str, window: tk.Toplevel):
        """确认日期选择并更新输入框"""
        try:
            # 获取选择的日期
            year = self.selected_year.get()
            month = self.selected_month.get()
            day = self.selected_day.get()
            
            # 格式化为YYYY-MM-DD
            date_str = f"{year:04d}-{month:02d}-{day:02d}"
            
            # 更新对应的Entry控件
            target_entry = self.date_entries.get(field_key)
            if target_entry:
                target_entry.config(state="normal")
                target_entry.delete(0, tk.END)
                target_entry.insert(0, date_str)
                target_entry.config(state="readonly")
                logging.debug(f"{self._get_field_name(field_key)}已设置为: {date_str}")
            
            # 关闭弹窗
            window.destroy()
            
        except Exception as e:
            logging.error(f"确认日期选择失败: {str(e)}")
            messagebox.showerror("错误", f"日期格式错误: {str(e)}")
    
    def _get_field_name(self, field_key: str) -> str:
        """获取日期字段的中文名称"""
        name_map = {
            "fly_day": "飞行日期",
            "receive_from": "接报起始日期",
            "receive_to": "接报结束日期"
        }
        return name_map.get(field_key, field_key)
    
    def clear_date_field(self, field_key: str) -> bool:
        """清除指定日期输入框的内容"""
        try:
            target_entry = self.date_entries.get(field_key)
            if not target_entry:
                logging.error(f"未找到日期控件: {field_key}")
                return False
            
            target_entry.config(state="normal")
            target_entry.delete(0, tk.END)
            target_entry.config(state="readonly")
            target_entry.update_idletasks()  # 强制刷新
            logging.debug(f"{self._get_field_name(field_key)}已清除")
            return True
        
        except Exception as e:
            logging.error(f"清除日期失败: {str(e)}")
            return False
    
    def clear_all_date_fields(self) -> None:
        """清除所有日期输入框"""
        for field_key in self.date_entries.keys():
            self.clear_date_field(field_key)
    
    def connect_db(self):
        """数据库连接"""
        try:
            dbCfgpath='D:\IdeaProjects\python-language-app\db\dbconfig.ini'
            if not os.path.exists(dbCfgpath):
                messagebox.showerror("错误", "配置文件dbconfig.ini不存在！")
                return
            
            config = configparser.ConfigParser()
            config.read(dbCfgpath, encoding='utf-8')
            
            host = config.get('MYSQL', 'host')
            port = int(config.get('MYSQL', 'port'))
            db = config.get('MYSQL', 'db')
            user = config.get('MYSQL', 'user')
            password = config.get('MYSQL', 'password')
            
            self.db_conn = pymysql.connect(
                host=host, port=port, user=user, password=password,
                db=db, charset='utf8mb4', cursorclass=pymysql.cursors.DictCursor
            )
            
            self.status_var.set(f"已连接到数据库: {host}:{port}/{db}")
            logging.info(f"已连接到数据库: {host}:{port}/{db}")
            return True
            
        except Exception as e:
            messagebox.showerror("数据库连接错误", f"连接失败: {str(e)}")
            self.status_var.set("数据库连接失败")
            logging.error(f"数据库连接失败: {str(e)}")
            return False
    
    def clear_criteria(self):
        """清空所有查询条件"""
        # 清空文本输入框
        self.awcd_entry.delete(0, tk.END)
        self.apsd_entry.delete(0, tk.END)
        self.aped_entry.delete(0, tk.END)
        self.flno_entry.delete(0, tk.END)
        self.cfno_entry.delete(0, tk.END)
        self.msg_type_entry.delete(0, tk.END)
        
        # 清空所有日期筛选
        self.clear_all_date_fields()
        
        # 重置分页信息
        self.current_page = 1
        self.total_records = 0
        self.total_pages = 0
        self.update_pagination_info()
        self.update_pagination_buttons()
        self.clear_results()
        
        logging.info("已清空所有查询条件")
    
    def clear_results(self):
        """清空结果表格"""
        for item in self.result_tree.get_children():
            self.result_tree.delete(item)
    
    def get_receive_time_from(self):
        """获取接报起始时间"""
        text_value = self.receive_from_entry.get().strip()
        if not text_value:
            return None
            
        try:
            return f"{text_value} 00:00:00"
        except Exception as e:
            logging.error(f"解析接报起始时间失败: {str(e)}")
            return None
    
    def get_receive_time_to(self):
        """获取接报结束时间"""
        text_value = self.receive_to_entry.get().strip()
        if not text_value:
            return None
            
        try:
            return f"{text_value} 23:59:59"
        except Exception as e:
            logging.error(f"解析接报结束时间失败: {str(e)}")
            return None
    
    def build_query_sql(self, with_limit=True):
        """构建查询SQL语句"""
        sql = """
        SELECT id, awcd, apsd, aped, flno, cfno, 
               adno, chno, bano, frew, posw, bagw,
               msg_type, fly_day, receive_time_plus8, receive_time, 
               file_path, create_time, update_time
        FROM tb_msg
        WHERE 1=1
        """
        
        params = []
        
        # 航司
        awcd = self.awcd_entry.get().strip()
        if awcd:
            sql += " AND awcd LIKE %s"
            params.append(f"%{awcd}%")
        
        # 出发地
        apsd = self.apsd_entry.get().strip()
        if apsd:
            sql += " AND apsd LIKE %s"
            params.append(f"%{apsd}%")
        
        # 目的地
        aped = self.aped_entry.get().strip()
        if aped:
            sql += " AND aped LIKE %s"
            params.append(f"%{aped}%")
        
        # 航班号
        flno = self.flno_entry.get().strip()
        if flno:
            sql += " AND flno LIKE %s"
            params.append(f"%{flno}%")
        
        # 机号
        cfno = self.cfno_entry.get().strip()
        if cfno:
            sql += " AND cfno LIKE %s"
            params.append(f"%{cfno}%")
        
        # 报文类型
        msg_type = self.msg_type_entry.get().strip()
        if msg_type:
            sql += " AND msg_type LIKE %s"
            params.append(f"%{msg_type}%")
        
        # 飞行日期
        fly_day = self.fly_day_entry.get().strip()
        if fly_day:
            sql += " AND fly_day LIKE %s"
            params.append(f"%{fly_day}%")
        
        # 接报时间范围 - 从
        receive_from = self.get_receive_time_from()
        if receive_from:
            sql += " AND receive_time >= %s"
            params.append(receive_from)
        
        # 接报时间范围 - 到
        receive_to = self.get_receive_time_to()
        if receive_to:
            sql += " AND receive_time <= %s"
            params.append(receive_to)
        
        # 按接报时间降序排列
        sql += " ORDER BY receive_time ASC"
        # sql += " ORDER BY receive_time DESC"
        
        # 添加分页限制
        if with_limit:
            offset = (self.current_page - 1) * self.page_size
            sql += f" LIMIT {offset}, {self.page_size}"
        
        # 输出构建的SQL语句和参数（调试用）
        logging.debug(f"构建的SQL语句: {sql}")
        logging.debug(f"SQL参数: {params}")
        
        return sql, params
    
    def execute_query(self, reset_page=True):
        """执行查询并显示结果"""
        # 检查数据库连接
        if not self.db_conn or not self.db_conn.open:
            if not self.connect_db():
                return
        
        try:
            # 重置页码
            if reset_page:
                self.current_page = 1
            
            # 清空现有结果
            self.clear_results()
            
            # 构建查询SQL
            sql, params = self.build_query_sql()
            
            # 打印执行的SQL语句和参数（调试重点）
            print("\n===== 执行查询SQL =====")
            print(f"SQL语句: {sql.strip()}")
            print(f"参数值: {params}")
            print("=======================\n")
            logging.info("执行查询SQL已输出到控制台")
            
            # 保存当前查询条件
            self.last_query_sql, self.last_query_params = self.build_query_sql(with_limit=False)
            
            # 获取总记录数
            self.get_total_records()
            
            # 执行查询
            self.status_var.set(f"正在查询第 {self.current_page} 页数据...")
            self.root.update()
            
            with self.db_conn.cursor() as cursor:
                cursor.execute(sql, params)
                results = cursor.fetchall()
                
                # 显示结果
                count = 0
                for row in results:
                    # 处理日期时间格式
                    for time_col in ['receive_time', 'create_time', 'update_time']:
                        if row[time_col]:
                            row[time_col] = row[time_col].strftime('%Y-%m-%d %H:%M:%S')
                    
                    # 处理空路径
                    if row['file_path'] is None:
                        row['file_path'] = "无路径信息"
                    
                    # 插入表格
                    values = [str(row[col]) if row[col] is not None else "" for col in row]
                    self.result_tree.insert("", tk.END, values=values)
                    count += 1
                
                # 更新分页信息
                self.update_pagination_info()
                self.update_pagination_buttons()
                
                # 更新状态
                self.count_var.set(f"记录数: {count} / 总: {self.total_records}")
                self.status_var.set(f"查询完成，第 {self.current_page}/{self.total_pages} 页，共 {self.total_records} 条记录")
                logging.info(f"查询完成，返回 {count} 条记录")
                
        except Exception as e:
            messagebox.showerror("查询错误", f"查询执行失败: {str(e)}")
            self.status_var.set("查询失败")
            logging.error(f"查询执行失败: {str(e)}")
    
    def get_total_records(self):
        """获取符合条件的总记录数"""
        try:
            if not self.last_query_sql:
                return
                
            # 构建统计总数的SQL
            count_sql = self.last_query_sql.replace("""id, awcd, apsd, aped, flno, cfno, 
               adno, chno, bano, frew, posw, bagw,
               msg_type, fly_day, receive_time_plus8, receive_time, 
               file_path, create_time, update_time""", "COUNT(*) as total")
            
            # 打印统计总数的SQL（调试用）
            logging.debug(f"统计总数SQL: {count_sql}")
            logging.debug(f"统计参数: {self.last_query_params}")
            
            with self.db_conn.cursor() as cursor:
                cursor.execute(count_sql, self.last_query_params)
                result = cursor.fetchone()
                self.total_records = result['total'] if result else 0
                
                # 计算总页数
                self.total_pages = (self.total_records + self.page_size - 1) // self.page_size
                
                # 调整当前页码
                if self.current_page > self.total_pages and self.total_pages > 0:
                    self.current_page = self.total_pages
                
        except Exception as e:
            messagebox.showerror("统计错误", f"获取总记录数失败: {str(e)}")
            self.total_records = 0
            self.total_pages = 0
            logging.error(f"获取总记录数失败: {str(e)}")
    
    def count_total(self):
        """统计符合条件的总记录数并显示"""
        if not self.db_conn or not self.db_conn.open:
            if not self.connect_db():
                return
        
        try:
            # 构建查询SQL
            sql, params = self.build_query_sql(with_limit=False)
            count_sql = sql.replace("""id, awcd, apsd, aped, flno, cfno, 
               adno, chno, bano, frew, posw, bagw,
               msg_type, fly_day, receive_time_plus8, receive_time, 
               file_path, create_time, update_time""", "COUNT(*) as total")
            
            # 打印统计总数的SQL（调试用）
            print("\n===== 执行统计SQL =====")
            print(f"SQL语句: {count_sql.strip()}")
            print(f"参数值: {params}")
            print("=======================\n")
            logging.info("执行统计SQL已输出到控制台")
            
            # 执行查询
            self.status_var.set("正在统计记录数...")
            self.root.update()
            
            with self.db_conn.cursor() as cursor:
                cursor.execute(count_sql, params)
                result = cursor.fetchone()
                total = result['total'] if result else 0
                
                # 更新总记录数和总页数
                self.total_records = total
                self.total_pages = (self.total_records + self.page_size - 1) // self.page_size
                self.update_pagination_info()
                
                messagebox.showinfo("统计结果", f"符合条件的记录总数为: {total} 条")
                self.status_var.set(f"统计完成，共 {total} 条记录")
                
        except Exception as e:
            messagebox.showerror("统计错误", f"统计执行失败: {str(e)}")
            self.status_var.set("统计失败")
            logging.error(f"统计执行失败: {str(e)}")
    
    def update_pagination_info(self):
        """更新分页信息显示"""
        self.page_info_var.set(f"第 {self.current_page} 页 / 共 {self.total_pages} 页")
        current_count = min(self.current_page * self.page_size, self.total_records) - (self.current_page - 1) * self.page_size
        self.count_var.set(f"记录数: {current_count} / 总: {self.total_records}")
    
    def update_pagination_buttons(self):
        """更新分页按钮状态"""
        if self.total_pages <= 1:
            self.first_page_btn.config(state=tk.DISABLED)
            self.prev_page_btn.config(state=tk.DISABLED)
            self.next_page_btn.config(state=tk.DISABLED)
            self.last_page_btn.config(state=tk.DISABLED)
        else:
            # 首页和上一页
            if self.current_page == 1:
                self.first_page_btn.config(state=tk.DISABLED)
                self.prev_page_btn.config(state=tk.DISABLED)
            else:
                self.first_page_btn.config(state=tk.NORMAL)
                self.prev_page_btn.config(state=tk.NORMAL)
            
            # 下一页和末页
            if self.current_page == self.total_pages:
                self.next_page_btn.config(state=tk.DISABLED)
                self.last_page_btn.config(state=tk.DISABLED)
            else:
                self.next_page_btn.config(state=tk.NORMAL)
                self.last_page_btn.config(state=tk.NORMAL)
    
    def first_page(self):
        """跳转到首页"""
        if self.current_page != 1:
            self.current_page = 1
            self.execute_query(reset_page=False)
    
    def prev_page(self):
        """跳转到上一页"""
        if self.current_page > 1:
            self.current_page -= 1
            self.execute_query(reset_page=False)
    
    def next_page(self):
        """跳转到下一页"""
        if self.current_page < self.total_pages:
            self.current_page += 1
            self.execute_query(reset_page=False)
    
    def last_page(self):
        """跳转到末页"""
        if self.current_page != self.total_pages and self.total_pages > 0:
            self.current_page = self.total_pages
            self.execute_query(reset_page=False)
    
    def on_tree_click(self, event):
        """处理表格点击事件，查看文件内容"""
        region = self.result_tree.identify_region(event.x, event.y)
        if region == "cell":
            row_id = self.result_tree.identify_row(event.y)
            column = self.result_tree.identify_column(event.x)
            
            # 检查是否点击了"file_path"列（第17列）
            if column == "#17":
                file_path = self.result_tree.item(row_id, "values")[16]
                if file_path and file_path != "无路径信息":
                    self.show_file_content(file_path)
    
    def center_window(self, window, width=800, height=600):
        """使窗口居中显示"""
        screen_width = window.winfo_screenwidth()
        screen_height = window.winfo_screenheight()
        x = (screen_width - width) // 2
        y = (screen_height - height) // 2
        window.geometry(f"{width}x{height}+{x}+{y}")
    
    def show_file_content(self, file_path):
        """弹窗显示文件内容"""
        try:
            if not os.path.exists(file_path):
                messagebox.showerror("文件错误", f"文件不存在: {file_path}")
                return
                
            if not os.access(file_path, os.R_OK):
                messagebox.showerror("权限错误", f"无法读取文件: {file_path}")
                return
                
            # 创建弹窗
            file_window = tk.Toplevel(self.root)
            file_window.title(f"文件内容: {os.path.basename(file_path)}")
            self.center_window(file_window, 800, 600)
            file_window.minsize(600, 400)
            
            # 带滚动条的文本框
            text_frame = ttk.Frame(file_window)
            text_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
            
            scrollbar_y = ttk.Scrollbar(text_frame)
            scrollbar_y.pack(side=tk.RIGHT, fill=tk.Y)
            
            scrollbar_x = ttk.Scrollbar(text_frame, orient=tk.HORIZONTAL)
            scrollbar_x.pack(side=tk.BOTTOM, fill=tk.X)
            
            text_widget = scrolledtext.ScrolledText(
                text_frame,
                wrap=tk.NONE,
                yscrollcommand=scrollbar_y.set,
                xscrollcommand=scrollbar_x.set,
                font=("SimHei", 10)
            )
            text_widget.pack(fill=tk.BOTH, expand=True)
            
            scrollbar_y.config(command=text_widget.yview)
            scrollbar_x.config(command=text_widget.xview)
            
            # 读取并显示文件内容
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as file:
                content = file.read()
                text_widget.insert(tk.END, content)
            
            text_widget.config(state=tk.DISABLED)  # 只读
            
            # 关闭按钮
            btn_frame = ttk.Frame(file_window)
            btn_frame.pack(fill=tk.X, padx=10, pady=10)
            close_btn = ttk.Button(btn_frame, text="关闭", command=file_window.destroy)
            close_btn.pack(side=tk.RIGHT)
            
        except Exception as e:
            messagebox.showerror("文件读取错误", f"读取文件失败: {str(e)}")
            logging.error(f"读取文件失败: {str(e)}")
    
    def on_close(self):
        """关闭窗口时断开数据库连接"""
        if self.db_conn and self.db_conn.open:
            self.db_conn.close()
            logging.info("数据库连接已关闭")
        self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = MySQLQueryInterface(root)
    root.protocol("WM_DELETE_WINDOW", app.on_close)
    root.mainloop()
    