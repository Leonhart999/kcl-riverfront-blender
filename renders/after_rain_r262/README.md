# KCL · 雨后斜阳 R262

[切换新旧版本](index.html)　·　[五张 PNG 原图](KCL_R262_1080p_5frames.zip)　·　[Blender 工程](../../versions/KCL_Riverfront_dotR262_After_Rain.blend)　·　[核验结果](verification.json)　·　[原方案](../r262_review/R262.md)

对比页默认显示第 40 秒。按 A 看 R261，B 看 R262，S 拖动分界线。左右方向键切换机位，双击或滚轮缩放，F 全屏。使用原 PNG 的本地相对路径，请将本目录与同级的 after_rain_r261 保持在原位置。

| 秒点 | 场景帧 | 画面检查 | 耗时 | R261 近黑像素 | R262 近黑像素 |
|---|---:|---|---:|---:|---:|
| [38 秒](final/38s.png) | 1141 | 两翼屋谷、烟囱、玻璃顶和下沉侧井 | 38.7 秒 | 0.927% | 0.020% |
| [40 秒](final/40s.png) | 1201 | 北三拱、半圆井、石材铺装与排水带 | 36.6 秒 | 1.370% | 0.046% |
| [41 秒](final/41s.png) | 1231 | 南穹顶、院落边界与 KCL 内院 | 42.8 秒 | 0.971% | 0.011% |
| [54 秒](final/54s.png) | 1621 | 浮桥、船舶、车站上方露台、树列 | 42.2 秒 | <0.001% | <0.001% |
| [57 秒](final/57s.png) | 1711 | 近景玻璃幕墙、中景街区、天际线 | 33.7 秒 | <0.001% | <0.001% |

耗时合计 194 秒，含每张图片写入，不含工程加载、模型开发或测试。工程从第 1 帧开始，秒点按 1 + 30 × 秒数定位。

## 画面与模型

- **萨默塞特宫**　按用户提供的俯视图、三张斜视图与[录屏](../r262_review/reference.mp4)核对中轴、转角和院落。拆分内外坡、铅皮屋谷和服务带。布置两翼小塔、成组烟囱、筒状陶管、玻璃天窗、泛水以及排水设施。沿用工程内的石材、板岩和砖材贴图，新增氧化铜、雨后石板、锌板和湿润区域的着色器。
- **庭院**　局部裁开 R106、R223 和地形，去掉重叠铺地。沿用旧试作的真实开孔、半圆井、护栏与分层石材基座，另建 9 座跨井短桥和 10 段服务楼梯。按常态雨后停喷设计 55 个齐平喷头，保留参考中可见的开敞庭院关系，未放临时活动棚。右侧 KCL 庭院有独立的长圆采光顶和圆形开口。半圆井仍有真实深阴影。
- **河面与露台**　核对站顶两块混凝土面约 7.60 m 和 8.20 m 的标高，补东端墙面、台阶、栏杆、种植槽及行人。六艘泊船分开做甲板、舱盖和系泊细节，岸墙改为随水线变化的石材，避免原先的白亮带。减少重复巴士，按第 43 秒圆顶视线控制树冠。
- **远景**　仅替换河岸视野内的旧重复背景片段。中景保留原有街区足迹，部分立面补窗、实体檐口和机房，按距离衰减对比。视野外的原始场景以及 R261 文件保留。远处新增的 1,428 个建筑体块用于城市轮廓，具体体量和色彩为镜头级近似，没有逐栋实测。
- **相机**　保存了 14 段 30 fps 相机与 1–1800 帧时间线，默认打开第 1201 帧。28–32 秒改为沿街缓推，42–44 秒略调高度和侧向位置。54 秒与 57 秒的机位、光学参数锁定到原版，之间平滑过渡，末段轻微变焦收尾。5 个主秒点在导出时复核位置、旋转、焦距、偏移、感光面和景深。其他镜头做过局部低采样抽查。尚未按最终规格连续渲染整段运镜，不能据此判定帧间闪烁或整片节奏。
- **还原边界**　庭院结构、屋顶设备、露台使用方式、人物及部分外墙细节含依据镜头比例的推定。参考图未直接贴到场景中。

## 影像与核验

Blender 4.3.2，Cycles，OptiX RTX 4090 Laptop GPU，禁用 CPU 作为渲染设备。进程 Idle 64，WDDM 调度等级 0。完整光照，固定 32 采样，8 次总反弹、2 次体积反弹，启用降噪和原合成。保留 Golden Glass 版 HDRI、金色夕阳、体积云、雾、玻璃反射、曝光 0.048 和运动模糊快门 0.34。PNG 为 1920 × 1080，RGB 每通道 16 位。画面无字。

近黑占比按 RGB 三通道折到 8 位后均小于 9 统计。第 40 秒北入口的两个采点以左上为坐标原点。点 (605, 287) 从 (0, 0, 3) 变为 (24, 29, 36)，点 (1030, 161) 从 (0, 0, 2) 变为 (54, 61, 66)。统计只用于排查大块异常暗区，不能代替对几何和真实阴影的目检。

[发布日志](publish.log)　·　[最终渲染日志](final.log)　·　[构建统计](build_stats.json)　·　[图片哈希、帧号与色值](verification.json)

## 参考标尺

本次模型以工程坐标和用户参考为主。伦敦 BT 塔的位置换算沿用 [extract_district.py](../../extract_district.py)，塔身和天线比例参考 [BT 历史资料](https://www.bt.com/bt-plc/assets/documents/about-bt/our-history/bt-archives/information-sheets-and-timelines/bt-tower.pdf#page=5) 和 [Historic England](https://historicengland.org.uk/listing/the-list/list-entry/1350342)。圣马田教堂的尖塔沿既有教堂西端轴线补建，高度参考[教区资料](https://www.londonparishclerks.com/Parishes-Churches/Individual-Parish-Info/St-Martin-in-the-Fields)。临河酒店窗列参考 [Savoy 河岸立面](https://www.countryandtownhouse.com/travel/sustainable-savoy/)，舞台上方体量参考[皇家歌剧院建筑记录](https://historicengland.org.uk/listing/the-list/list-entry/1066392?section=official-list-entry)。这些建筑只在远景中表达主要轮廓。

## 复现

在本目录使用 PowerShell。重渲示例写进独立的 final_check 文件夹，已存在的同名图片会跳过。脚本只选择 RTX 4090 的 OptiX 设备，退出后不会更改全局首选项。

```powershell
blender -b --disable-autoexec "../../versions/KCL_Riverfront_dotR262_After_Rain.blend" -t 4 --python-exit-code 1 -P native.py -- render final_check 1920 32 40 57 38 41 54 *> final_check.log
python verify.py
```

构建入口为 [build.py](build.py)，从 [R261 Golden Glass](../../versions/KCL_Riverfront_dotR261_Golden_Glass.blend) 开始，调用本目录建模脚本。相机依赖 [原剪辑表](../temple_r259/edit.csv)、[R261 机位](../after_rain_r261/plan.json) 和项目原有相机函数。已发布工程可直接打开，不需要重新构建或运行后台脚本。
