import os
# 读取图片文件名称
def list_image_files(folder_path, log_file="imagename.log"):
    # 定义常见图片文件后缀
    image_extensions = ('.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff')
    image_files = []
    
    # 遍历文件夹
    for filename in os.listdir(folder_path):
        # 判断是否为图片文件
        if filename.lower().endswith(image_extensions):
            image_files.append(filename)
    
    # 将图片文件名写入日志文件
    with open(log_file, "w", encoding="utf-8") as f:
        for file in image_files:
            f.write(file + "\n")
    
    return image_files

# 使用示例（替换为你的文件夹路径）
target_folder = r"D:\guanhua\hdfs\舱单图片"
image_files = list_image_files(target_folder)

print("文件夹下的图片文件已写入imagename.log：")
for file in image_files:
    print(file)