import pandas as pd
import re
from PyQt5.QtCore import QThread, pyqtSignal
import logging

class DataProcessor:
    def __init__(self, logger):
        self.logger = logger
        
    def load_excel(self, file_path, progress_bar=None):
        """
        加载Excel文件并返回DataFrame
        
        Args:
            file_path (str): Excel文件路径
            progress_bar (QProgressBar, optional): 进度条控件，用于显示加载进度
            
        Returns:
            pandas.DataFrame: 加载的数据
        """
        try:
            # 读取Excel文件
            xls = pd.ExcelFile(file_path)
            
            # 获取所有表名
            sheet_names = xls.sheet_names
            
            # 如果有多个表，合并所有表的数据
            if len(sheet_names) > 1:
                dfs = []
                total = len(sheet_names)
                
                for i, sheet_name in enumerate(sheet_names):
                    df = xls.parse(sheet_name)
                    dfs.append(df)
                    
                    # 更新进度条
                    if progress_bar:
                        progress = int((i + 1) / total * 100)
                        progress_bar.setValue(progress)
                
                # 合并所有DataFrame
                combined_df = pd.concat(dfs, ignore_index=True)
                self.logger.info(f"成功加载并合并{len(sheet_names)}个表的数据，共{len(combined_df)}行")
                return combined_df
            else:
                # 只有一个表，直接读取
                df = xls.parse(sheet_names[0])
                
                # 更新进度条
                if progress_bar:
                    progress_bar.setValue(100)
                    
                self.logger.info(f"成功加载{sheet_names[0]}表的数据，共{len(df)}行")
                return df
                
        except Exception as e:
            self.logger.error(f"加载Excel文件失败: {str(e)}")
            raise e
    
    def combine_flno_cfno(self, df):
        """
        组合FLNO和CFNO列生成正则表达式列
        
        Args:
            df (pandas.DataFrame): 包含FLNO和CFNO列的数据
            
        Returns:
            pandas.DataFrame: 添加了正则表达式列的数据
        """
        try:
            # 组合FLNO和CFNO列
            df['正则表达式'] = df['FLNO'].astype(str) + '.*' + df['CFNO'].astype(str)
            
            # 移除前导零
            df['正则表达式'] = df['正则表达式'].apply(self._remove_leading_zeros)
            
            self.logger.info("成功组合FLNO和CFNO列为正则表达式列")
            return df
        except Exception as e:
            self.logger.error(f"组合FLNO和CFNO列失败: {str(e)}")
            raise e
    
    def _remove_leading_zeros(self, text):
        """
        移除字符串中的前导零
        
        Args:
            text (str): 输入字符串
            
        Returns:
            str: 处理后的字符串
        """
        # 分割FLNO和CFNO部分
        parts = text.split('.*', 1)
        if len(parts) != 2:
            return text  # 如果格式不对，返回原文本
        
        flno, cfno = parts
        
        # 移除FLNO部分的前导零
        flno = flno.lstrip('0')
        if not flno:  # 如果移除后为空字符串，说明原字符串全是0
            flno = '0'
            
        return f"{flno}.*{cfno}"    