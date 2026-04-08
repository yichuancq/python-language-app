import requests
from PIL import Image
from io import BytesIO

#图片名称
imgName='9990.jpg'

url = "http://10.10.10.test:14000/webhdfs/v1/mnt/photo/"+imgName
params = {"op": "OPEN", "user.name": "hadoop"}

resp = requests.get(url, params=params)
if resp.status_code == 200:
    img = Image.open(BytesIO(resp.content))
    img.save("downloaded22.jpg")
    print("成功！")
else:
    print("失败:", resp.text)