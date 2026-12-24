# KCL · Temple → 皇家法院 · R260

[五帧对比](R260_compare.html)　[正式图](final/)　[场景文件](../../versions/KCL_Riverfront_dotR260_Courts.blend)

在浏览器内打开对比页，左右键切换时间，1、2、3 分别查看旧版、滑动对比和新版。页面直接读取本目录的正式图和相邻 temple_r259 目录里的原始帧。镜头后段修改了机位，对比按时间对应。

| 时间 | 场景帧 | 画面 |
|---|---:|---|
| [5.0 s](final/R260_5.0s.png) | 451 | Temple 画廊、天窗和近景烟囱 |
| [6.0 s](final/R260_6.0s.png) | 481 | 板岩屋面、砖房和天窗基座 |
| [7.0 s](final/R260_7.0s.png) | 511 | 内庭与后排山墙 |
| [7.8 s](final/R260_7.8s.png) | 535 | 正门、机房、Strand 烟囱 |
| [8.7 s](final/R260_8.7s.png) | 562 | 主尖塔和两翼 |

## 版本说明

R260 从 R259c 的副本构建。只更新后段镜头，渲染范围为 451–562 帧，30 fps，当前只输出这五张关键帧。保留原场景光照、体积云、合成、镜头焦距与移轴动画。后段机位平滑升高，片尾比旧机位高 6.3 米，向西偏移 1.9 米，并调整俯仰和朝向。机房顶降低约 0.56 米。

按屋面和墙面区分石材、板岩、砖材与泛水。补充小塔石材分层、内院尖拱窗、山墙压顶、屋脊、烟道、天窗分格和远景楼体。材质使用工程内嵌的[原始贴图与来源](../temple_r259/sources.md)，调整局部映射、颜色和风化效果。附加构件、窗位与远景依据画面设计，未按实测数据核对。新增对象在 R260 | Courts | roofs and returns 集合中。部分原网格已直接变更材质，关闭集合无法完整复原旧版。

## 复现与验收

Blender 4.3.2，RTX 4090 Laptop，Cycles OptiX，固定 32 采样，1920 × 1080，RGB 16 位 PNG，8 次反弹，体积反弹 2 次，OIDN 降噪，快门 0.34。final 为交付图，preview 是调整构图前的第一轮试片。最后一帧初次降噪内存不足，已补渲并替换。第 511 帧同批补渲。最终图校验结果在 [checked.json](checked.json)，补渲日志在 retry.log。

从本目录运行。build.py 仅用于从 R259c 重新生成 R260，会覆盖同名工程。直接使用已有场景时只需运行渲染步骤。以下命令会覆盖同名图片。

```powershell
$env:OIDN_NUM_THREADS = '5'
$env:OIDN_MAX_MEMORY_MB = '1024'
blender -b --disable-autoexec "../../versions/KCL_Riverfront_dotR260_Courts.blend" -t 6 --python-exit-code 1 -P render.py -- final 150 180 210 234 261
python verify.py
```

verify.py 依赖 Pillow，检查原图可解码、尺寸、位深、明暗范围与重复文件。对比网页的旧版帧位于 ../temple_r259/mac_farm/frames/。
