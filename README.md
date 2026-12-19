# KCL 河岸 | The Strand and Thames after rain

在 Blender 中打开 `versions` 内最新的、经过验证的 `KCL_Riverfront_v*.blend`。`renders` 放不同视角的验证图；`logs` 放构建及漫游质检记录。Blender 4.3.2。模型与材质程序化生成，不包含下载的街景纹理。所有改动留在本项目目录。

目标路线是从 King's Building 西面所在的 KCL Quadrangle 沿着院落南行，穿过拱门，走到高处的观景平台与沿河空间。Victoria Embankment 是更低的另一段视点，不虚构为穿过拱门就能直达马路的路线。准备了高处和马路侧不同摄影视角。现代院落改造与历史主立面在同一当代场景中并存。

**证据强度：** King's Building 的立面朝向、院落、南端拱洞、索默塞特府的大体关系来自现状图和历史资料；本地坐标、体量和台阶局部仍有概化，路段远端、对岸和街道小物是补全。现场没有用户原始机位图，临时用有资料的院落方向。不能把这些工件理解为测绘数据或逐像素实景。

## 参考
- KCL 校园图：https://www.kcl.ac.uk/assets/pdf24/strand-campus-map-2025.pdf
- KCL King's Building 地面平面：https://www.kcl.ac.uk/core-assets/maps/Floor-plans/Strand-campus/Kings-Building/Kings-Building-GF-D.pdf
- Historic England 一级登录说明：https://historicengland.org.uk/listing/the-list/list-entry/1237041
- Quadrangle 项目的摄影、平面与细节（Hall McKnight）：https://eu-architecturalheritage.org/uploads/award/sheets/a/1679048512KBJT_AHI_Award_Quad_HallMcKnight_BuiltHeritage_01.pdf
- RIBA 改造项目图片：https://www.riba.org/explore/awards/uk-awards/regional-awards/2025/london-awards/quadrangle-building-kings-college-london/
- 工程结构及约 9 m 高差：https://www.elliottwood.co.uk/featured/kcl-quadrangle-building
- King's Building 河侧参考照片：https://commons.wikimedia.org/wiki/File:KCL_embankment_facade.jpg
- Google Maps 地点入口（不作精确测量依据）：https://www.google.com/maps/search/?api=1&query=King%27s+Building%2C+King%27s+College+London+Strand

## 重建
在项目目录使用 Blender headless 执行 `build_scene.py`；用新的版本参数保护旧成果：
`blender --background --python-exit-code 1 --python build_scene.py -- version=vNN quick`
仅构建可省略 quick；stills 渲染更多视角。先查构建日志是否成功，必要时可回到前一版本。
