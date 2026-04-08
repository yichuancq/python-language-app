import cx_Oracle
import configparser
import os
from datetime import datetime
# 保存舱单图片到数据库
class OracleImageHandler:
    def __init__(self, config_path='config.ini'):
        """初始化数据库连接"""
        self.config = self.load_config(config_path)
        self.connection = self.get_connection()
        
    def load_config(self, config_path):
        """加载配置文件"""
        config = configparser.ConfigParser()
        config.read(config_path, encoding='utf-8')
        return config['SOURCE_DB']
    
    def get_connection(self):
        """建立数据库连接"""
        dsn = cx_Oracle.makedsn(
            self.config['host'], 
            self.config['port'], 
            sid=self.config['sid']
        )
        
        connection = cx_Oracle.connect(
            user=self.config['username'],
            password=self.config['password'],
            dsn=dsn
        )
        return connection
    
    def upload_image(self, file_path):
        """上传图片到数据库"""
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"文件不存在: {file_path}")
            
        file_name = os.path.basename(file_path)
        
        # 读取图片文件内容
        with open(file_path, 'rb') as f:
            image_data = f.read()
            
        # 插入数据库
        cursor = self.connection.cursor()
        try:
            sql = """
                INSERT INTO FLT_CD_I_MANIFEST_IMAGE (FILE_NAME, IMAGE_DATA)
                VALUES (:file_name, :image_data)
                RETURNING ID INTO :image_id
            """
            
            image_id = cursor.var(cx_Oracle.NUMBER)
            cursor.execute(sql, {
                'file_name': file_name,
                'image_data': image_data,
                'image_id': image_id
            })
            
            self.connection.commit()
            print(f"图片上传成功，ID: {image_id.getvalue()[0]}")
            return image_id.getvalue()[0]
            
        except Exception as e:
            self.connection.rollback()
            raise e
        finally:
            cursor.close()
    
    def download_image(self, file_name, save_path='./downloaded'):
        """从数据库下载图片"""
        if not os.path.exists(save_path):
            os.makedirs(save_path)
            
        cursor = self.connection.cursor()
        try:
            # 查询图片
            sql = """
                SELECT IMAGE_DATA FROM FLT_CD_I_MANIFEST_IMAGE
                WHERE FILE_NAME = :file_name
            """
            
            cursor.execute(sql, {'file_name': file_name})
            result = cursor.fetchone()
            
            if not result:
                raise ValueError(f"未找到文件: {file_name}")
                
            # 保存图片
            image_data = result[0].read()
            full_save_path = os.path.join(save_path, file_name)
            
            with open(full_save_path, 'wb') as f:
                f.write(image_data)
                
            print(f"图片已保存到: {full_save_path}")
            return full_save_path
            
        finally:
            cursor.close()
    
    def close(self):
        """关闭数据库连接"""
        if self.connection:
            self.connection.close()
            print("数据库连接已关闭")

# 使用示例
if __name__ == "__main__":
    # 初始化配置文件（config.ini）
    config_content = """[SOURCE_DB]
        username = test
        password = test
        host = test
        port = 1521
        sid = orcl
        """
            
    # 写入配置文件
    with open('config.ini', 'w', encoding='utf-8') as f:
        f.write(config_content)
    
    # 创建处理器实例
    image_handler = OracleImageHandler()
    
    try:
        # 上传图片
        image_path = "D:\\guanhua\\hdfs\\舱单图片\\20251101-6E1704-VTISX.jpg"  # 替换为你的图片路径
        if os.path.exists(image_path):
            image_id = image_handler.upload_image(image_path)
        
        # 下载查看图片
        saved_path = image_handler.download_image("20251101-6E1704-VTISX.jpg")
        
    except Exception as e:
        print(f"操作失败: {e}")
    finally:
        image_handler.close()