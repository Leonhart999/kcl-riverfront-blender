# KCL · After Rain · R258

在浏览器打开 [五机位看样页](index.html)。街景和滨河立面可与 R257 的同光照、同采样原图对比。移动看样页时请保留同目录的 5 张 PNG，以及上一级的 colab_t4_r257 文件夹。

## 两份 Blender 工程

- [AfterRain](../../versions/KCL_Riverfront_dotR258_AfterRain.blend) 用于继续编辑。R258 对象集中在 Strand and river streets 集合，调整后的车辆继续使用原有 CityLife 名称。
- [GoldenKeys](../../versions/KCL_Riverfront_dotR258_GoldenKeys.blend) 包含黄金时刻、云层和 5 台相机。请按下表定位关键帧。每个机位在前后各留一帧供运动模糊采样。该时间轴用于看样，直接播放时会快速切镜。

| 看样帧 | 原机位 | 路径位置 | 重点 |
|---|---|---|---|
| 2 | #05 | 50% | Surrey Street 转弯、步行区边界、湿路反光 |
| 5 | #01 | 80% | Strand 公交回环、Aldwych 弯道、Arundel Street |
| 8 | #13 | 50% | 滨河步道、车辆和安全岛 |
| 11 | #05 | 83% | 教堂岛、路面接缝和车道细节 |
| 14 | #04 | 32% | Waterloo Bridge 的双向车流与标线 |

## 检查依据

以工程内的道路参考线和既有地形为准，路幅、弯道、标线和街道设施为可视化设计，未经现场测绘。原 R257 与原剪辑保持不变。这里的检查范围是 5 张关键帧及模型采样，运动中的反光、闪烁和相邻剪接需要后续动态小样验证。

- [路面采样](../../logs/roads258.csv) 包括原断点的四条沿路测线以及六段参考线及其左右偏移。共 5,235 点。
- [车辆检查](../../logs/vehicles258.csv) 记录每辆车的中心、四角和四边中点。[重新载入检查](../../logs/verify258.log) 使用保存后的包围盒坐标复测车辆和两名行人。
- Colab 的 Linux 环境缺少本机 Times New Roman，铭文在滨河远景里投影约占 4 × 2 像素。拍摄铭文特写前应把该文字对象在工作副本中转换为网格。

## 复现

直接打开已有工程无需安装额外库。若重新从 R257 构建，使用 Blender 4.3.2 的 Python 3.11 和 Shapely 2.1。可通过环境变量 KCL_SHAPELY 指定依赖目录。以下脚本会重写同名 R258 输出，修改工程后应先另存。

```powershell
blender -b --disable-autoexec versions/KCL_Riverfront_dotR257_Cinematic.blend --python-exit-code 1 -P build_r258.py
blender -b --disable-autoexec versions/KCL_Riverfront_dotR258_AfterRain.blend --python-exit-code 1 -P make_r258_keys.py
blender -b --disable-autoexec versions/KCL_Riverfront_dotR258_GoldenKeys.blend --python-exit-code 1 -P verify_r258.py
```

build_r258.py 调用 finish_r258.py 处理 Aldwych 的内弯。Colab 用的 keys.py 从 AfterRain 基础场景设置光照。若从 GoldenKeys 工程渲染，请直接渲染时间轴上标明的帧，以免重复添加灯光。

本轮首次上传后通过 Colab 脚本同步了两名行人的位置。复查俯拍后又在本地与云端同步了弯道修正，重新渲染 #01 和两个 #05。第 8、14 帧沿用首轮结果。渲染日志中的同名输出以最后一次为准。

