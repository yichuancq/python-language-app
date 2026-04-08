import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import pymysql
import configparser
import datetime
import os

class MySQLQueryInterface:
    def __init__(self, root):
        self.root = root
        self.root.title("航班消息数据查询系统")
        self.root.geometry("1400x800")  # 加宽窗口以容纳更多字段
        self.root.minsize(1200, 600)
        
        # 设置中文字体支持
        self.style = ttk.Style()
        self.style.configure("Treeview.Heading", font=("SimHei", 10, "bold"))
        self.style.configure("Treeview", font=("SimHei", 10))
        
        # 数据库连接
        self.db_conn = None
        
        # 分页相关变量
        self.current_page = 1  # 当前页码
        self.page_size = 500   # 每页显示记录数
        self.total_records = 0 # 总记录数
        self.total_pages = 0   # 总页数
        self.last_query_sql = ""  # 保存最后一次查询的SQL
        self.last_query_params = []  # 保存最后一次查询的参数
        
        # 创建UI组件
        self.create_widgets()
        
        # 尝试连接数据库
        self.connect_db()
    
    def create_widgets(self):
        # 创建主框架
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 查询条件区域
        criteria_frame = ttk.LabelFrame(main_frame, text="查询条件", padding="10")
        criteria_frame.pack(fill=tk.X, pady=(0, 10))
        
        # 第一行查询条件
        row1 = ttk.Frame(criteria_frame)
        row1.pack(fill=tk.X, pady=(0, 5))
        
        ttk.Label(row1, text="航司:").pack(side=tk.LEFT, padx=(0, 5))
        self.awcd_entry = ttk.Entry(row1, width=10)
        self.awcd_entry.pack(side=tk.LEFT, padx=(0, 15))
        
        ttk.Label(row1, text="航班号:").pack(side=tk.LEFT, padx=(0, 5))
        self.flno_entry = ttk.Entry(row1, width=10)
        self.flno_entry.pack(side=tk.LEFT, padx=(0, 15))
        
        ttk.Label(row1, text="机号:").pack(side=tk.LEFT, padx=(0, 5))
        self.cfno_entry = ttk.Entry(row1, width=10)
        self.cfno_entry.pack(side=tk.LEFT, padx=(0, 15))
        
        ttk.Label(row1, text="报文类型:").pack(side=tk.LEFT, padx=(0, 5))
        self.msg_type_entry = ttk.Entry(row1, width=10)
        self.msg_type_entry.pack(side=tk.LEFT, padx=(0, 15))
        
        # 第二行查询条件
        row2 = ttk.Frame(criteria_frame)
        row2.pack(fill=tk.X, pady=(0, 5))
        
        ttk.Label(row2, text="出发地:").pack(side=tk.LEFT, padx=(0, 5))
        self.apsd_entry = ttk.Entry(row2, width=10)
        self.apsd_entry.pack(side=tk.LEFT, padx=(0, 15))
        
        ttk.Label(row2, text="目的地:").pack(side=tk.LEFT, padx=(0, 5))
        self.aped_entry = ttk.Entry(row2, width=10)
        self.aped_entry.pack(side=tk.LEFT, padx=(0, 15))
        
        ttk.Label(row2, text="飞行日期:").pack(side=tk.LEFT, padx=(0, 5))
        self.fly_day_entry = ttk.Entry(row2, width=15)
        self.fly_day_entry.pack(side=tk.LEFT, padx=(0, 15))
        ttk.Label(row2, text="(格式: YYYY-MM-DD)").pack(side=tk.LEFT, padx=(0, 15))
        
        # 第三行查询条件
        row3 = ttk.Frame(criteria_frame)
        row3.pack(fill=tk.X, pady=(0, 5))
        
        ttk.Label(row3, text="接报时间从:").pack(side=tk.LEFT, padx=(0, 5))
        self.receive_time_from = ttk.Entry(row3, width=15)
        self.receive_time_from.pack(side=tk.LEFT, padx=(0, 15))
        
        ttk.Label(row3, text="到:").pack(side=tk.LEFT, padx=(0, 5))
        self.receive_time_to = ttk.Entry(row3, width=15)
        self.receive_time_to.pack(side=tk.LEFT, padx=(0, 15))
        ttk.Label(row3, text="(格式: YYYY-MM-DD HH:MM:SS)").pack(side=tk.LEFT)
        
        # 按钮区域
        btn_frame = ttk.Frame(criteria_frame)
        btn_frame.pack(fill=tk.X, pady=10)
        
        self.query_btn = ttk.Button(btn_frame, text="查询", command=self.execute_query)
        self.query_btn.pack(side=tk.LEFT, padx=(0, 10))
        
        self.clear_btn = ttk.Button(btn_frame, text="清空条件", command=self.clear_criteria)
        self.clear_btn.pack(side=tk.LEFT, padx=(0, 10))
        
        self.count_btn = ttk.Button(btn_frame, text="统计总数", command=self.count_total)
        self.count_btn.pack(side=tk.LEFT)
        
        # 结果展示区域
        result_frame = ttk.LabelFrame(main_frame, text="查询结果", padding="10")
        result_frame.pack(fill=tk.BOTH, expand=True)
        
        # 滚动条容器
        tree_container = ttk.Frame(result_frame)
        tree_container.pack(fill=tk.BOTH, expand=True)
        
        # 垂直滚动条
        scrollbar_y = ttk.Scrollbar(tree_container, orient=tk.VERTICAL)
        scrollbar_y.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 水平滚动条
        scrollbar_x = ttk.Scrollbar(tree_container, orient=tk.HORIZONTAL)
        scrollbar_x.pack(side=tk.BOTTOM, fill=tk.X)
        
        # 结果表格 - 包含表中所有字段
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
            tree_container, 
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
            # 根据字段类型设置合适的宽度
            if col in ["file_path"]:
                width = 250  # 路径列加宽
            elif col in ["receive_time_plus8", "receive_time", "create_time", "update_time"]:
                width = 160  # 时间列适当加宽
            elif col in ["id"]:
                width = 80  # ID列较窄
            else:
                width = 100
            self.result_tree.column(col, width=width, anchor=tk.CENTER)
        
        self.result_tree.pack(fill=tk.BOTH, expand=True)
        
        # 为报文路径列添加点击事件
        self.result_tree.bind('<ButtonRelease-1>', self.on_tree_click)
        
        # 分页控件区域
        pagination_frame = ttk.Frame(result_frame)
        pagination_frame.pack(fill=tk.X, pady=5)
        
        self.first_page_btn = ttk.Button(pagination_frame, text="首页", command=self.first_page)
        self.first_page_btn.pack(side=tk.LEFT, padx=2)
        
        self.prev_page_btn = ttk.Button(pagination_frame, text="上一页", command=self.prev_page)
        self.prev_page_btn.pack(side=tk.LEFT, padx=2)
        
        self.page_info_var = tk.StringVar()
        self.page_info_var.set("第 0 页 / 共 0 页")
        ttk.Label(pagination_frame, textvariable=self.page_info_var).pack(side=tk.LEFT, padx=10)
        
        self.next_page_btn = ttk.Button(pagination_frame, text="下一页", command=self.next_page)
        self.next_page_btn.pack(side=tk.RIGHT, padx=2)
        
        self.last_page_btn = ttk.Button(pagination_frame, text="末页", command=self.last_page)
        self.last_page_btn.pack(side=tk.RIGHT, padx=2)
        
        # 控制分页按钮状态
        self.update_pagination_buttons()
        
        # 状态栏
        status_frame = ttk.Frame(main_frame)
        status_frame.pack(fill=tk.X, pady=5)
        
        self.status_var = tk.StringVar()
        self.status_var.set("就绪")
        ttk.Label(status_frame, textvariable=self.status_var).pack(side=tk.LEFT)
        
        self.count_var = tk.StringVar()
        self.count_var.set("记录数: 0 / 总: 0")
        ttk.Label(status_frame, textvariable=self.count_var).pack(side=tk.RIGHT)
    
    def connect_db(self):
        """从配置文件读取数据库信息并连接"""
        try:
            dbCfgpath='D:\IdeaProjects\python-language-app\db\dbconfig.ini'
            # 读取配置文件
            config = configparser.ConfigParser()
            if not os.path.exists(dbCfgpath):
                messagebox.showerror("错误", "配置文件dbconfig.ini不存在！")
                return
            
            config.read(dbCfgpath, encoding='utf-8')
            
            # 获取数据库配置
            host = config.get('MYSQL', 'host')
            port = int(config.get('MYSQL', 'port'))
            db = config.get('MYSQL', 'db')
            user = config.get('MYSQL', 'user')
            password = config.get('MYSQL', 'password')
            
            # 连接数据库
            self.db_conn = pymysql.connect(
                host=host,
                port=port,
                user=user,
                password=password,
                db=db,
                charset='utf8mb4',
                cursorclass=pymysql.cursors.DictCursor
            )
            
            self.status_var.set(f"已连接到数据库: {host}:{port}/{db}")
            return True
            
        except Exception as e:
            messagebox.showerror("数据库连接错误", f"连接失败: {str(e)}")
            self.status_var.set("数据库连接失败")
            return False
    
    def clear_criteria(self):
        """清空查询条件"""
        self.awcd_entry.delete(0, tk.END)
        self.apsd_entry.delete(0, tk.END)
        self.aped_entry.delete(0, tk.END)
        self.flno_entry.delete(0, tk.END)
        self.cfno_entry.delete(0, tk.END)
        self.msg_type_entry.delete(0, tk.END)
        self.fly_day_entry.delete(0, tk.END)
        self.receive_time_from.delete(0, tk.END)
        self.receive_time_to.delete(0, tk.END)
        
        # 重置分页信息
        self.current_page = 1
        self.total_records = 0
        self.total_pages = 0
        self.update_pagination_info()
        self.update_pagination_buttons()
        # 清空结果
        self.clear_results()
    
    def clear_results(self):
        """清空结果表格"""
        for item in self.result_tree.get_children():
            self.result_tree.delete(item)
    
    def build_query_sql(self, with_limit=True):
        """构建查询SQL语句，包含所有字段"""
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
        receive_from = self.receive_time_from.get().strip()
        if receive_from:
            sql += " AND receive_time >= %s"
            params.append(receive_from)
        
        # 接报时间范围 - 到
        receive_to = self.receive_time_to.get().strip()
        if receive_to:
            sql += " AND receive_time <= %s"
            params.append(receive_to)
        
        # 按接报时间降序排列
        sql += " ORDER BY receive_time DESC"
        
        # 添加分页限制
        if with_limit:
            offset = (self.current_page - 1) * self.page_size
            sql += f" LIMIT {offset}, {self.page_size}"
        
        return sql, params
    
    def execute_query(self, reset_page=True):
        """执行查询并显示结果"""
        # 检查数据库连接
        if not self.db_conn or not self.db_conn.open:
            if not self.connect_db():
                return
        
        try:
            # 如果是新查询，重置页码为1
            if reset_page:
                self.current_page = 1
            
            # 清空现有结果
            self.clear_results()
            
            # 构建查询SQL
            sql, params = self.build_query_sql()
            
            # 保存当前查询条件，用于分页
            self.last_query_sql, self.last_query_params = self.build_query_sql(with_limit=False)
            
            # 先获取总记录数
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
                    
                    # 将字典值转换为列表并插入表格
                    values = [str(row[col]) if row[col] is not None else "" for col in row]
                    self.result_tree.insert("", tk.END, values=values)
                    count += 1
                
                # 更新分页信息
                self.update_pagination_info()
                self.update_pagination_buttons()
                
                # 更新状态和计数信息
                self.count_var.set(f"记录数: {count} / 总: {self.total_records}")
                self.status_var.set(f"查询完成，第 {self.current_page}/{self.total_pages} 页，共 {self.total_records} 条记录")
                
        except Exception as e:
            messagebox.showerror("查询错误", f"查询执行失败: {str(e)}")
            self.status_var.set("查询失败")
    
    def get_total_records(self):
        """获取符合条件的总记录数"""
        try:
            # 构建统计总数的SQL
            count_sql = self.last_query_sql.replace("""id, awcd, apsd, aped, flno, cfno, 
               adno, chno, bano, frew, posw, bagw,
               msg_type, fly_day, receive_time_plus8, receive_time, 
               file_path, create_time, update_time""", "COUNT(*) as total")
            
            with self.db_conn.cursor() as cursor:
                cursor.execute(count_sql, self.last_query_params)
                result = cursor.fetchone()
                self.total_records = result['total'] if result else 0
                
                # 计算总页数
                self.total_pages = (self.total_records + self.page_size - 1) // self.page_size
                
                # 确保当前页码在有效范围内
                if self.current_page > self.total_pages and self.total_pages > 0:
                    self.current_page = self.total_pages
                
        except Exception as e:
            messagebox.showerror("统计错误", f"获取总记录数失败: {str(e)}")
            self.total_records = 0
            self.total_pages = 0
    
    def count_total(self):
        """统计符合条件的总记录数并显示"""
        # 检查数据库连接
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
    
    def update_pagination_info(self):
        """更新分页信息显示"""
        self.page_info_var.set(f"第 {self.current_page} 页 / 共 {self.total_pages} 页")
        current_count = min(self.current_page * self.page_size, self.total_records) - (self.current_page - 1) * self.page_size
        self.count_var.set(f"记录数: {current_count} / 总: {self.total_records}")
    
    def update_pagination_buttons(self):
        """更新分页按钮状态"""
        # 没有记录或只有一页时禁用相关按钮
        if self.total_pages <= 1:
            self.first_page_btn.config(state=tk.DISABLED)
            self.prev_page_btn.config(state=tk.DISABLED)
            self.next_page_btn.config(state=tk.DISABLED)
            self.last_page_btn.config(state=tk.DISABLED)
        else:
            # 首页和上一页按钮状态
            if self.current_page == 1:
                self.first_page_btn.config(state=tk.DISABLED)
                self.prev_page_btn.config(state=tk.DISABLED)
            else:
                self.first_page_btn.config(state=tk.NORMAL)
                self.prev_page_btn.config(state=tk.NORMAL)
            
            # 下一页和末页按钮状态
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
        """处理表格点击事件，判断是否点击了文件路径列"""
        # 获取点击位置的信息
        region = self.result_tree.identify_region(event.x, event.y)
        if region == "cell":
            # 获取点击的行和列
            row_id = self.result_tree.identify_row(event.y)
            column = self.result_tree.identify_column(event.x)
            
            # 检查是否点击了"file_path"列（第17列）
            if column == "#17":
                # 获取文件路径
                file_path = self.result_tree.item(row_id, "values")[16]
                if file_path and file_path != "无路径信息":
                    self.show_file_content(file_path)
    
    def center_window(self, window, width=800, height=600):
        """使窗口居中显示"""
        # 获取屏幕宽度和高度
        screen_width = window.winfo_screenwidth()
        screen_height = window.winfo_screenheight()
        
        # 计算窗口左上角坐标
        x = (screen_width - width) // 2
        y = (screen_height - height) // 2
        
        # 设置窗口位置
        window.geometry(f"{width}x{height}+{x}+{y}")
    
    def show_file_content(self, file_path):
        """弹窗显示文件内容，默认居中屏幕"""
        try:
            # 检查文件是否存在
            if not os.path.exists(file_path):
                messagebox.showerror("文件错误", f"文件不存在: {file_path}")
                return
                
            # 检查文件是否可读
            if not os.access(file_path, os.R_OK):
                messagebox.showerror("权限错误", f"无法读取文件: {file_path}")
                return
                
            # 创建弹窗
            file_window = tk.Toplevel(self.root)
            file_window.title(f"文件内容: {os.path.basename(file_path)}")
            
            # 设置窗口大小并居中显示
            self.center_window(file_window, 800, 600)
            file_window.minsize(600, 400)
            
            # 创建带滚动条的文本框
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
            
            # 文本框只读
            text_widget.config(state=tk.DISABLED)
            
            # 添加关闭按钮
            btn_frame = ttk.Frame(file_window)
            btn_frame.pack(fill=tk.X, padx=10, pady=10)
            
            close_btn = ttk.Button(btn_frame, text="关闭", command=file_window.destroy)
            close_btn.pack(side=tk.RIGHT)
            
        except Exception as e:
            messagebox.showerror("文件读取错误", f"读取文件失败: {str(e)}")
    
    def on_close(self):
        """关闭窗口时断开数据库连接"""
        if self.db_conn and self.db_conn.open:
            self.db_conn.close()
        self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = MySQLQueryInterface(root)
    root.protocol("WM_DELETE_WINDOW", app.on_close)
    root.mainloop()
