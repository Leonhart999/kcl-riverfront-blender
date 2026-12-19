# 伦敦河岸 | 迭代记录

## 已确认的方向
- Quad 与街面约 9 米高差；不把历史水门或校园南拱口误作直下马路的通道。
- 从 King's Building 西立面开始，继续穿拱门、走露台，再通过已有的无台阶通道上 Waterloo Bridge。
- 精模集中在 King's Building、Quadrangle、南拱口、西翼和索默塞特府河面。Surrey Street、Strand Lane 和对岸使用实地足迹/路网与分级近似，不等同完整外业测绘。
- 土建几何是地理对齐的简化模型，材料程序化，不把地图或街景影像嵌入场景。
- 地图标注：© OpenStreetMap contributors，ODbL 1.0。https://www.openstreetmap.org/copyright

## 校验入口
- `versions` 保留版本，不覆盖既有成功 .blend。最新不等于最稳，先检查 `logs/build_<版本>.json` 究竟纳入了哪些模块。
- 以 `verify_scene.py` 重开 .blend 并采样漫游动线。它分别检查 `CAM_06_Walk` 和 `CAM_07_ToWaterloo`，还检查外置图像。
- V02 在云端参考机通过两段线路主采样（约 356 m），另以逐帧方式交叉检查；以各自版本独立报告为准。
- Blender 中先通过右上相机图标或数字小键盘 0 看机位；主漫游相机与 Waterloo 延伸是分开的时间线片段。自由探索可打开任意 3D 视图并用 Walk Navigation。
- Windows 渲染构建采用本地 Blender 4.3.2 与可用的 Cycles 设备。PC 媒介连接超时不代表命令必然未执行，先看输出或状态再重试。

## 16:00 UTC | Strand Lane
- 核对街景后，给西侧挡墙补做了受参考启发的砖、窗、排水与修补细节；确切的窗位和修补范围仍为推断。给巷口加了柔和的摄影补光。
- 此轮用 build_lane_finish.py，旧版工程不覆盖。winv03 的 CAM_06 漫游片段为 12 秒、144 帧、768×432。

## 17:00 UTC | Waterloo Bridge
- 补做桥面的人行/车道分层、石缘、排水、两侧灯杆和新衔接视角；尺寸为近似。保持桥与露台的无台阶连通，未虚构下到堤岸的路线。
- 风格化补件影响两处回望视线，winv05b 处理了这两处；未清除早期版本。迭代入口：build_river_link_v2.py（air lane_fill）。
