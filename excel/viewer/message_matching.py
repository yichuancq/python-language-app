import re
from PyQt5.QtCore import QThread, pyqtSignal
import logging

class MessageMatcher:
    def __init__(self, logger):
        self.logger = logger
        
    def create_sita_matcher_thread(self, df, regex_col, sita_text):
        """
        创建SITA报文匹配线程
        
        Args:
            df (pandas.DataFrame): 要匹配的数据
            regex_col (str): 包含正则表达式的列名
            sita_text (str): SITA报文内容
            
        Returns:
            SitaMatcherThread: SITA报文匹配线程
        """
        return SitaMatcherThread(df, regex_col, sita_text, self.logger)
    
    def create_zhx1_matcher_thread(self, df, regex_col, zhx1_text):
        """
        创建ZHX1报文匹配线程
        
        Args:
            df (pandas.DataFrame): 要匹配的数据
            regex_col (str): 包含正则表达式的列名
            zhx1_text (str): ZHX1报文内容
            
        Returns:
            Zhx1MatcherThread: ZHX1报文匹配线程
        """
        return Zhx1MatcherThread(df, regex_col, zhx1_text, self.logger)
    
    def create_zhx2_matcher_thread(self, df, regex_col, zhx2_text):
        """
        创建ZHX2报文匹配线程
        
        Args:
            df (pandas.DataFrame): 要匹配的数据
            regex_col (str): 包含正则表达式的列名
            zhx2_text (str): ZHX2报文内容
            
        Returns:
            Zhx2MatcherThread: ZHX2报文匹配线程
        """
        return Zhx2MatcherThread(df, regex_col, zhx2_text, self.logger)

class SitaMatcherThread(QThread):
    progress_updated = pyqtSignal(int)
    row_matched = pyqtSignal(int, str, str)
    
    def __init__(self, df, regex_col, sita_text, logger):
        super().__init__()
        self.df = df
        self.regex_col = regex_col
        self.sita_text = sita_text
        self.logger = logger
        
    def run(self):
        try:
            total_rows = len(self.df)
            
            for i, (index, row) in enumerate(self.df.iterrows()):
                # 更新进度
                progress = int((i + 1) / total_rows * 100)
                self.progress_updated.emit(progress)
                
                # 获取正则表达式
                regex_pattern = row[self.regex_col]
                
                # 构建正则表达式
                try:
                    # 构建匹配航班号的正则表达式
                    flight_regex = re.compile(rf'(?i)(\b{regex_pattern}\b)', re.DOTALL)
                    
                    # 查找匹配的报文
                    matches = flight_regex.finditer(self.sita_text)
                    
                    # 提取匹配的报文内容
                    messages = []
                    for match in matches:
                        # 获取匹配位置
                        start_pos = max(0, match.start() - 50)
                        end_pos = min(len(self.sita_text), match.end() + 50)
                        
                        # 获取上下文
                        context = self.sita_text[start_pos:end_pos]
                        messages.append(context)
                    
                    # 根据匹配结果更新状态
                    if messages:
                        status = "有匹配报文"
                        content = "\n\n".join(messages)
                    else:
                        status = "无匹配报文"
                        content = ""
                    
                    # 发送匹配结果
                    self.row_matched.emit(index, status, content)
                    
                except Exception as e:
                    self.logger.error(f"处理行 {index} 时出错: {str(e)}")
                    status = "匹配出错"
                    content = str(e)
                    self.row_matched.emit(index, status, content)
                    
            self.logger.info("SITA报文匹配完成")
            
        except Exception as e:
            self.logger.error(f"SITA报文匹配线程运行出错: {str(e)}")

class Zhx1MatcherThread(QThread):
    progress_updated = pyqtSignal(int)
    row_matched = pyqtSignal(int, str, str)
    
    def __init__(self, df, regex_col, zhx1_text, logger):
        super().__init__()
        self.df = df
        self.regex_col = regex_col
        self.zhx1_text = zhx1_text
        self.logger = logger
        
    def run(self):
        try:
            total_rows = len(self.df)
            
            for i, (index, row) in enumerate(self.df.iterrows()):
                # 更新进度
                progress = int((i + 1) / total_rows * 100)
                self.progress_updated.emit(progress)
                
                # 获取正则表达式
                regex_pattern = row[self.regex_col]
                
                # 构建正则表达式
                try:
                    # 构建匹配航班号的正则表达式
                    flight_regex = re.compile(rf'(?i)(\b{regex_pattern}\b)', re.DOTALL)
                    
                    # 查找匹配的报文
                    matches = flight_regex.finditer(self.zhx1_text)
                    
                    # 提取匹配的报文内容
                    messages = []
                    for match in matches:
                        # 获取匹配位置
                        start_pos = max(0, match.start() - 50)
                        end_pos = min(len(self.zhx1_text), match.end() + 50)
                        
                        # 获取上下文
                        context = self.zhx1_text[start_pos:end_pos]
                        messages.append(context)
                    
                    # 根据匹配结果更新状态
                    if messages:
                        status = "有匹配ZHX1报文"
                        content = "\n\n".join(messages)
                    else:
                        status = "无匹配ZHX1报文"
                        content = ""
                    
                    # 发送匹配结果
                    self.row_matched.emit(index, status, content)
                    
                except Exception as e:
                    self.logger.error(f"处理行 {index} 时出错: {str(e)}")
                    status = "匹配出错"
                    content = str(e)
                    self.row_matched.emit(index, status, content)
                    
            self.logger.info("ZHX1报文匹配完成")
            
        except Exception as e:
            self.logger.error(f"ZHX1报文匹配线程运行出错: {str(e)}")

class Zhx2MatcherThread(QThread):
    progress_updated = pyqtSignal(int)
    row_matched = pyqtSignal(int, str, str)
    
    def __init__(self, df, regex_col, zhx2_text, logger):
        super().__init__()
        self.df = df
        self.regex_col = regex_col
        self.zhx2_text = zhx2_text
        self.logger = logger
        
    def run(self):
        try:
            total_rows = len(self.df)
            
            for i, (index, row) in enumerate(self.df.iterrows()):
                # 更新进度
                progress = int((i + 1) / total_rows * 100)
                self.progress_updated.emit(progress)
                
                # 获取正则表达式
                regex_pattern = row[self.regex_col]
                
                # 构建正则表达式
                try:
                    # 构建匹配航班号的正则表达式
                    flight_regex = re.compile(rf'(?i)(\b{regex_pattern}\b)', re.DOTALL)
                    
                    # 查找匹配的报文
                    matches = flight_regex.finditer(self.zhx2_text)
                    
                    # 提取匹配的报文内容
                    messages = []
                    for match in matches:
                        # 获取匹配位置
                        start_pos = max(0, match.start() - 50)
                        end_pos = min(len(self.zhx2_text), match.end() + 50)
                        
                        # 获取上下文
                        context = self.zhx2_text[start_pos:end_pos]
                        messages.append(context)
                    
                    # 根据匹配结果更新状态
                    if messages:
                        status = "有匹配ZHX2报文"
                        content = "\n\n".join(messages)
                    else:
                        status = "无匹配ZHX2报文"
                        content = ""
                    
                    # 发送匹配结果
                    self.row_matched.emit(index, status, content)
                    
                except Exception as e:
                    self.logger.error(f"处理行 {index} 时出错: {str(e)}")
                    status = "匹配出错"
                    content = str(e)
                    self.row_matched.emit(index, status, content)
                    
            self.logger.info("ZHX2报文匹配完成")
            
        except Exception as e:
            self.logger.error(f"ZHX2报文匹配线程运行出错: {str(e)}")    