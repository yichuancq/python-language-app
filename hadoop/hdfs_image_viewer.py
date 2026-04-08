import os
import io
import base64
import requests
from PIL import Image
from urllib.parse import urljoin
import json

class HDFSImageViewer:
    def __init__(self, hdp_url, hdp_user, license_key=None):
        """
        初始化 HDFS 图片查看器
        
        :param hdp_url: HDFS WebHDFS 地址 (e.g., http://10.10.10.test:50070)
        :param hdp_user: HDFS 用户名
        :param license_key: 可选的授权密钥
        """
        self.hdp_url = hdp_url
        self.hdp_user = hdp_user
        self.license_key = license_key
        self.webhdfs_base = urljoin(hdp_url, 'webhdfs/v1/')
    
    def get_file_status(self, hdfs_path):
        """获取文件状态信息"""
        params = {
            'op': 'GETFILESTATUS',
            'user.name': self.hdp_user
        }
        url = urljoin(self.webhdfs_base, hdfs_path.lstrip('/'))
        response = requests.get(url, params=params)
        
        if response.status_code != 200:
            raise Exception(f"获取文件状态失败: {response.text}")
        
        return response.json()
    
    def read_image(self, hdfs_path):
        """从 HDFS 读取图片"""
        # 首先获取文件状态，确认文件存在
        file_status = self.get_file_status(hdfs_path)
        print(f"文件信息: {json.dumps(file_status, indent=2)}")
        
        # 读取文件内容
        params = {
            'op': 'OPEN',
            'user.name': self.hdp_user
        }
        url = urljoin(self.webhdfs_base, hdfs_path.lstrip('/'))
        
        response = requests.get(url, params=params, stream=True)
        
        if response.status_code != 200:
            raise Exception(f"读取文件失败: {response.text}")
        
        # 将二进制内容转换为 PIL Image 对象
        image_data = io.BytesIO(response.content)
        image = Image.open(image_data)
        
        return image
    
    def show_image(self, hdfs_path):
        """显示 HDFS 上的图片"""
        try:
            print(f"正在读取 HDFS 文件: {hdfs_path}")
            image = self.read_image(hdfs_path)
            
            # 显示图片信息
            print(f"图片格式: {image.format}")
            print(f"图片尺寸: {image.size}")
            print(f"图片模式: {image.mode}")
            
            # 显示图片
            image.show()
            
            return image
            
        except Exception as e:
            print(f"错误: {str(e)}")
            return None
    
    def save_image(self, hdfs_path, local_path):
        """将 HDFS 上的图片保存到本地"""
        try:
            image = self.read_image(hdfs_path)
            image.save(local_path)
            print(f"图片已保存到: {local_path}")
            return True
            
        except Exception as e:
            print(f"保存图片失败: {str(e)}")
            return False
    
    def list_images(self, hdfs_dir):
        """列出指定目录下的所有图片文件"""
        params = {
            'op': 'LISTSTATUS',
            'user.name': self.hdp_user
        }
        url = urljoin(self.webhdfs_base, hdfs_dir.lstrip('/'))
        
        response = requests.get(url, params=params)
        
        if response.status_code != 200:
            raise Exception(f"列出目录失败: {response.text}")
        
        data = response.json()
        image_extensions = ('.jpg', '.jpeg', '.png', '.gif', '.bmp')
        image_files = []
        
        for item in data.get('FileStatuses', {}).get('FileStatus', []):
            if item['type'] == 'FILE':
                file_name = item['pathSuffix']
                if file_name.lower().endswith(image_extensions):
                    image_files.append(os.path.join(hdfs_dir, file_name))
        
        return image_files

# 使用示例
if __name__ == "__main__":
    # 配置参数
    config = {
        'hdp_url': 'http://10.10.10.test:50070',
        'hdp_user': 'hadoop',
        'license': 'iTKlXuZ/HtJmnPcAsOlww5WxLaQK8NS65OtzYaT6oOH+8GlwlivCa488x7c4rWishGri6T/D5UQFxM5sBgZdXtrpuYKVrTO5kJllYshn7tOKaN94bgacpyI28mQPxMFEnwL6myEHMm+cOtNpgL1xcTPVmLggvwTqTTLW4zklgZiflkJBQjOw4oFGsGlry65UFSScUICnA7BrV5ONp9YgR7TcZSaeeFk5jsuoT/NZKkWuZaZ6+3D+cJuNTyAEX5cOnFJxYRfEOx9HeYvPxhRQuUq9KHuL0dlrg0SaBlfNn0QVTijLpLnjF4I3oywW4BLSFV2PM8AuXhHGQykMBUe13nSih7PHPlWi6exyCTdXiCSFtVCkVnv1Z6O7LgQgBkfI3lfe0WZAZMSD9bCBsBoom9GsM/jKoDqULKF8MQu0sWLDOHcRQZw2RGEPzZVtlDNnO7gmMaVSukDq3yCaYK8PRBxHtP+Tff/ft5L8ZLSGk4fEUImE20bYwz+s4jhxbzqXAA=='
    }
    
    # 创建 HDFS 图片查看器实例
    viewer = HDFSImageViewer(config['hdp_url'], config['hdp_user'])
    
    # 查看指定图片
    image_path = '/mnt/photo/20251126-MU5232-9921.jpg'
    image = viewer.show_image(image_path)
    
    # 如果需要保存图片到本地
    # viewer.save_image(image_path, './local_image.jpg')
    
    # 如果需要列出目录下的所有图片
    # image_files = viewer.list_images('/mnt/photo/')
    # print("目录中的图片文件:")
    # for img_file in image_files:
    #     print(f"- {img_file}")