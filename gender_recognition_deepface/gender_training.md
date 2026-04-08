# 模型训练

```text
PS D:\IdeaProjects\python-language-app> & C:/Users/yichuan/AppData/Local/Programs/Python/Python310/python.exe d:/IdeaProjects/python-language-app/gender_training.py
C:\Users\yichuan\AppData\Local\Programs\Python\Python310\lib\site-packages\torchvision\models\_utils.py:208: UserWarning: The parameter 'pretrained' is deprecated since 0.13 and may be removed in the future, please use 'weights' instead.
  warnings.warn(
C:\Users\yichuan\AppData\Local\Programs\Python\Python310\lib\site-packages\torchvision\models\_utils.py:223: UserWarning: Arguments other than a weight enum or `None` for 'weights' are deprecated since 0.13 and may be removed in the future. The current behavior is equivalent to passing `weights=ResNet18_Weights.IMAGENET1K_V1`. You can also use `weights=ResNet18_Weights.DEFAULT` to get the most up-to-date weights.
  warnings.warn(msg)
Downloading: "https://download.pytorch.org/models/resnet18-f37072fd.pth" to C:\Users\yichuan/.cache\torch\hub\checkpoints\resnet18-f37072fd.pth
100.0%
Epoch 1/10, Loss: 1.1159343719482422
Validation Accuracy: 50.0%
Epoch 2/10, Loss: 0.995171308517456
Validation Accuracy: 50.0%
Epoch 3/10, Loss: 0.8202443718910217
Validation Accuracy: 50.0%
Epoch 4/10, Loss: 0.7032927870750427
Validation Accuracy: 50.0%
Epoch 5/10, Loss: 0.7227017879486084
Validation Accuracy: 50.0%
Epoch 6/10, Loss: 0.8227056264877319
Validation Accuracy: 50.0%
Epoch 7/10, Loss: 0.8976154923439026
Validation Accuracy: 50.0%
Epoch 8/10, Loss: 0.8961766958236694
Validation Accuracy: 50.0%
Epoch 9/10, Loss: 0.8270987868309021
Validation Accuracy: 50.0%
Epoch 10/10, Loss: 0.7405469417572021
Validation Accuracy: 50.0%
模型已保存为 gender_model.pth
PS D:\IdeaProjects\python-language-app> 
```
