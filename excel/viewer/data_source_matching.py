import pandas as pd
from PyQt5.QtCore import QThread, pyqtSignal
import logging
import re

class DataSourceMatcher:
    def __init__(self, logger):
        self.logger = logger
        
    def create_sita_matcher_thread(self, main_df, sita_df, main_fexd_col, main_flno_col):
        """
        创建SITA数据源匹配线程
        
        Args:
            main_df (pandas.DataFrame): 主数据
            sita_df (pandas.DataFrame): SITA数据源
            main_fexd_col (str): 主数据中FEXD列的名称
            main_flno_col (str): 主数据中FLNO列的名称
            
        Returns:
            SitaDataSourceMatcherThread: SITA数据源匹配线程
        """
        return SitaDataSourceMatcherThread(main_df, sita_df, main_fexd_col, main_flno_col, self.logger)
    
    def create_zhx1_matcher_thread(self, main_df, zhx1_df, main_fexd_col, main_flno_col):
        """
        创建ZHX1数据源匹配线程
        
        Args:
            main_df (pandas.DataFrame): 主数据
            zhx1_df (pandas.DataFrame): ZHX1数据源
            main_fexd_col (str): 主数据中FEXD列的名称
            main_flno_col (str): 主数据中FLNO列的名称
            
        Returns:
            Zhx1DataSourceMatcherThread: ZHX1数据源匹配线程
        """
        return Zhx1DataSourceMatcherThread(main_df, zhx1_df, main_fexd_col, main_flno_col, self.logger)
    
    def create_zhx2_matcher_thread(self, main_df, zhx2_df, main_fexd_col, main_flno_col):
        """
        创建ZHX2数据源匹配线程
        
        Args:
            main_df (pandas.DataFrame): 主数据
            zhx2_df (pandas.DataFrame): ZHX2数据源
            main_fexd_col (str): 主数据中FEXD列的名称
            main_flno_col (str): 主数据中FLNO列的名称
            
        Returns:
            Zhx2DataSourceMatcherThread: ZHX2数据源匹配线程
        """
        return Zhx2DataSourceMatcherThread(main_df, zhx2_df, main_fexd_col, main_flno_col, self.logger)

class SitaDataSourceMatcherThread(QThread):
    progress_updated = pyqtSignal(int)
    matching_finished = pyqtSignal()
    matching_failed = pyqtSignal(str)
    
    def __init__(self, main_df, sita_df, main_fexd_col, main_flno_col, logger):
        super().__init__()
        self.main_df = main_df
        self.sita_df = sita_df
        self.main_fexd_col = main_fexd_col
        self.main_flno_col = main_flno_col
        self.logger = logger
        
    def run(self):
        try:
            # 确保数据源有必要的列
            if 'FEXD' not in self.sita_df.columns or 'FLNO' not in self.sita_df.columns:
                error_msg = "SITA数据源缺少必要的列(FEXD或FLNO)"
                self.matching_failed.emit(error_msg)
                self.logger.error(error_msg)
                return
                
            # 添加或重置sita数据源明细列
            if "sita数据源明细" not in self.main_df.columns:
                self.main_df["sita数据源明细"] = ""
                
            total_rows = len(self.main_df)
            
            for i, (index, row) in enumerate(self.main_df.iterrows()):
                # 更新进度
                progress = int((i + 1) / total_rows * 100)
                self.progress_updated.emit(progress)
                
                # 获取主数据中的FEXD和FLNO
                main_fexd = str(row[self.main_fexd_col])
                main_flno = str(row[self.main_flno_col])
                
                # 在SITA数据源中查找匹配的记录
                matching_records = self.sita_df[
                    (self.sita_df['FEXD'].astype(str) == main_fexd) & 
                    (self.sita_df['FLNO'].astype(str) == main_flno)
                ]
                
                # 构建匹配结果
                if not matching_records.empty:
                    details = []
                    for _, match in matching_records.iterrows():
                        # 提取相关列的值
                        match_details = {col: str(match[col]) for col in match.index}
                        details.append(match_details)
                    
                    # 将匹配结果添加到主数据
                    self.main_df.at[index, "sita数据源明细"] = str(details)
                else:
                    self.main_df.at[index, "sita数据源明细"] = "无匹配记录"
                    
            self.logger.info("SITA数据源匹配完成")
            self.matching_finished.emit()
            
        except Exception as e:
            error_msg = f"SITA数据源匹配出错: {str(e)}"
            self.matching_failed.emit(error_msg)
            self.logger.error(error_msg)

class Zhx1DataSourceMatcherThread(QThread):
    progress_updated = pyqtSignal(int)
    matching_finished = pyqtSignal()
    matching_failed = pyqtSignal(str)
    
    def __init__(self, main_df, zhx1_df, main_fexd_col, main_flno_col, logger):
        super().__init__()
        self.main_df = main_df
        self.zhx1_df = zhx1_df
        self.main_fexd_col = main_fexd_col
        self.main_flno_col = main_flno_col
        self.logger = logger
        
    def run(self):
        try:
            # 确保数据源有必要的列
            if 'FEXD' not in self.zhx1_df.columns or 'FLNO' not in self.zhx1_df.columns:
                error_msg = "ZHX1数据源缺少必要的列(FEXD或FLNO)"
                self.matching_failed.emit(error_msg)
                self.logger.error(error_msg)
                return
                
            # 添加或重置zhx1数据源明细列
            if "zhx1数据源明细" not in self.main_df.columns:
                self.main_df["zhx1数据源明细"] = ""
                
            total_rows = len(self.main_df)
            
            for i, (index, row) in enumerate(self.main_df.iterrows()):
                # 更新进度
                progress = int((i + 1) / total_rows * 100)
                self.progress_updated.emit(progress)
                
                # 获取主数据中的FEXD和FLNO
                main_fexd = str(row[self.main_fexd_col])
                main_flno = str(row[self.main_flno_col])
                
                # 在ZHX1数据源中查找匹配的记录
                matching_records = self.zhx1_df[
                    (self.zhx1_df['FEXD'].astype(str) == main_fexd) & 
                    (self.zhx1_df['FLNO'].astype(str) == main_flno)
                ]
                
                # 构建匹配结果
                if not matching_records.empty:
                    details = []
                    for _, match in matching_records.iterrows():
                        # 提取相关列的值
                        match_details = {col: str(match[col]) for col in match.index}
                        details.append(match_details)
                    
                    # 将匹配结果添加到主数据
                    self.main_df.at[index, "zhx1数据源明细"] = str(details)
                else:
                    self.main_df.at[index, "zhx1数据源明细"] = "无匹配记录"
                    
            self.logger.info("ZHX1数据源匹配完成")
            self.matching_finished.emit()
            
        except Exception as e:
            # 修复：正确发出错误信号并记录日志
            error_msg = f"ZHX1数据源匹配出错: {str(e)}"
            self.matching_failed.emit(error_msg)
            self.logger.error(error_msg)

class Zhx2DataSourceMatcherThread(QThread):
    progress_updated = pyqtSignal(int)
    matching_finished = pyqtSignal()
    matching_failed = pyqtSignal(str)
    
    def __init__(self, main_df, zhx2_df, main_fexd_col, main_flno_col, logger):
        super().__init__()
        self.main_df = main_df
        self.zhx2_df = zhx2_df
        self.main_fexd_col = main_fexd_col
        self.main_flno_col = main_flno_col
        self.logger = logger
        
    def run(self):
        try:
            # 确保数据源有必要的列
            if 'FEXD' not in self.zhx2_df.columns or 'FLNO' not in self.zhx2_df.columns:
                error_msg = "ZHX2数据源缺少必要的列(FEXD或FLNO)"
                self.matching_failed.emit(error_msg)
                self.logger.error(error_msg)
                return
                
            # 添加或重置zhx2数据源明细列
            if "zhx2数据源明细" not in self.main_df.columns:
                self.main_df["zhx2数据源明细"] = ""
                
            total_rows = len(self.main_df)
            
            for i, (index, row) in enumerate(self.main_df.iterrows()):
                # 更新进度
                progress = int((i + 1) / total_rows * 100)
                self.progress_updated.emit(progress)
                
                # 获取主数据中的FEXD和FLNO
                main_fexd = str(row[self.main_fexd_col])
                main_flno = str(row[self.main_flno_col])
                
                # 在ZHX2数据源中查找匹配的记录
                matching_records = self.zhx2_df[
                    (self.zhx2_df['FEXD'].astype(str) == main_fexd) & 
                    (self.zhx2_df['FLNO'].astype(str) == main_flno)
                ]
                
                # 构建匹配结果
                if not matching_records.empty:
                    details = []
                    for _, match in matching_records.iterrows():
                        # 提取相关列的值
                        match_details = {col: str(match[col]) for col in match.index}
                        details.append(match_details)
                    
                    # 将匹配结果添加到主数据
                    self.main_df.at[index, "zhx2数据源明细"] = str(details)
                else:
                    self.main_df.at[index, "zhx2数据源明细"] = "无匹配记录"
                    
            self.logger.info("ZHX2数据源匹配完成")
            self.matching_finished.emit()
            
        except Exception as e:
            error_msg = f"ZHX2数据源匹配出错: {str(e)}"
            self.matching_failed.emit(error_msg)
            self.logger.error(error_msg)    