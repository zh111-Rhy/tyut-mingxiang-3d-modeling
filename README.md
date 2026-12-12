# 太原理工大学（明向校区）3D 建模工程 | TYUT Mingxiang Campus 3D

![Blender](https://img.shields.io/badge/Blender-4.5%20LTS-E87D0D?logo=blender&logoColor=white)
![Renderer](https://img.shields.io/badge/Cycles-NVIDIA%20OptiX-76B900?logo=nvidia&logoColor=white)
![Workflow](https://img.shields.io/badge/Workflow-OSM%20%2B%20Python%20%2B%20MCP-0A66C2)
![Version](https://img.shields.io/badge/Release-v1.0-blue)
![License](https://img.shields.io/badge/License-MIT-green)

> **English Summary**: An open-source, modular 3D architectural modeling project of **Taiyuan University of Technology (Mingxiang Campus)** (~2,278 mu / 1.52 km², Jinzhong, Shanxi, China) built in **Blender 4.5 LTS**. Combining real-world **OpenStreetMap** vector footprints, Transverse Mercator georeferencing (`1 unit = 1 meter`), **Blender Python (`bpy`)** procedural generation, and **AI-assisted MCP** workflows, the project uses linked mesh archetypes to support progressive LOD upgrades from simplified realistic massing (`v1.x`) to detailed architectural visualization (`v2.x`–`v3.x`).

![太原理工大学明向校区 v1.0 阶段鸟瞰渲染图](renders/mingxiang_v1_stage1_preview.png)

---

## 一、项目定位与设计理念

本项目旨在使用 **Blender + 开源地理数据（OSM） + AI 辅助脚本（Blender MCP）**，按 `1:1` 真实世界米制比例构建**太原理工大学明向校区**的三维数字沙盘与校园建筑模型。

核心工程原则：
* **真实地理坐标打底**：以校区中心（`37.7462°N, 112.7144°E`）建立横轴墨卡托（Transverse Mercator）投影，`1 Blender 单位 = 1 米`，视口与相机设置 `15 km` 远裁切距离以完整容纳 2278 亩校区。
* **渐进式 LOD（细节层次）架构**：所有标准教学楼、学院组团与学生公寓均采用**共享母版网格（Linked Mesh Instances / `Alt + D`）**构建——前期以轻量化体块和程序化“明向红砖+四坡红顶”快速铺满全校、节省显存；后期升级高精度立面（内凹阳台、三维窗框）时，精修单个母版即可全校同步更新。
* **严格分层解耦**：全场景按功能划分为 **7 层标准集合（Collection）**，确保地形、水系、核心地标、教学区、宿舍区与植被配景互不干扰、可独立开关与迭代。

---

## 二、七层标准集合架构（Collection Hierarchy）

| 集合编号与名称 | 包含内容 | 当前状态 (`v1.0`) |
| :--- | :--- | :--- |
| `01_地形与路网_Terrain_Roads` | 沙盘底座、1:1 坐标对齐航拍参考底板、大学街/定阳路/魏榆路/文津街及校内 40 条沥青道路 | 已完成路网与定位底板 |
| `02_水系与运动场_Water_Sports` | 明向湖、南侧景观河、东西双 400m 标准田径场与主看台、西南综合体育馆（152.8m×95.8m 穹顶）与游泳馆 | 已完成全部水系与场馆体块 |
| `03_核心地标_Landmarks` | **进强门**、南河跨河大桥、**“求实 创新”校训石广场**、中央礼仪大广场、**图书馆**（含半圆北廊与四坡红顶主塔）、**明向会堂**、**校史馆** | 已完成黄金中轴空间落位 |
| `04_教学科研组团_Academic` | 中轴两翼对称教学楼、西区学院楼列、西北及北区实验科研组团（共 28 栋） | 已完成共享母版红砖坡顶化 |
| `05_生活宿舍组团_Dorms` | 东区学生公寓群、北区沿文津街公寓带、操场南侧学生公寓组团（共 23 栋） | 已完成共享母版红砖坡顶化 |
| `06_植被与配景_Vegetation_Props` | 校园园林绿地分区、行道树实例阵列、路灯与街道家具 | 基础绿地分区已导入，待 `v1.2` 植树 |
| `07_灯光与相机_Lighting_Cameras` | Nishita 物理天空斜阳环境光、`Cam_明向中轴鸟瞰` 主渲染机位 | 已配置 Cycles OptiX 光追降噪 |

---

## 三、仓库目录结构

```text
tyut-mingxiang-3d-modeling/
├── scenes/
│   └── tyut_mingxiang_v1.blend          # Blender 4.5 LTS 主工程文件（克隆即开）
├── scripts/
│   ├── build_v1_foundation.py           # 第一阶段脚本：OSM 分层整理、1:1 底图投影、中轴地标与双操场生成
│   └── enhance_v1_campus.py             # 第二阶段脚本：曝光校准、沙盘底座裁切、共享母版红砖坡顶组团与体育馆生成
├── gis_cache/
│   └── mingxiang.osm                    # 明向校区范围 OpenStreetMap 原始矢量数据（37.7425°N~37.7540°N）
├── textures/
│   └── mingxiang_satellite_2k.jpg       # 1:1 坐标对齐遥感定位参考底图（后续 v1.1 由三维绿地与广场铺装替代）
├── references/                          # 存放校园地标（进强门、图书馆、校训石等）实拍立面参考图
├── renders/
│   └── mingxiang_v1_stage1_preview.png  # v1.0 阶段 1080p Cycles 光追鸟瞰预览图
├── .gitignore
├── LICENSE
└── README.md
```

---

## 四、快速开始与复现指南

### 方式一：直接打开现成工程（最简单）
1. 安装 **[Blender 4.5 LTS](https://www.blender.org/download/lts/)**（或更高版本）。
2. 克隆本仓库并双击打开 `scenes/tyut_mingxiang_v1.blend`：
   ```bash
   git clone https://github.com/zh111-Rhy/tyut-mingxiang-3d-modeling.git
   ```
3. 若使用 NVIDIA RTX 显卡，建议在 `编辑 -> 偏好设置 -> 系统` 中选择 **OptiX** 并勾选独立显卡以获得秒级光追预览。

### 方式二：推荐插件与脚本复现环境
本项目配套使用以下免费开源插件构建：
* **[Blosm](https://github.com/vvoovv/blosm)**：解析与导入 `gis_cache/mingxiang.osm` 矢量建筑、水系与路网（边界：`Lat 37.7420 ~ 37.7545`, `Lon 112.7070 ~ 112.7215`）。
* **[BlenderGIS](https://github.com/domlysz/BlenderGIS)**：地理空间投影与底图辅助对齐。
* **[BlenderKit](https://www.blenderkit.com/)** / **Poly Haven**：CC0 免费 PBR 建筑材质与植被资产库。
* **[MCP for Blender (`mcp-for-blender`)](https://github.com/ahujasid/blender-mcp)**：通过 Model Context Protocol 实现 AI 对话驱动的实时 `bpy` 场景构建与校验。

### Blender 常用视角与验收快捷键

| 操作说明 | 快捷键 |
| :--- | :--- |
| **360° 旋转视角** | 按住 **鼠标中键（滚轮）** 拖动 |
| **平移视角** | 按住 **`Shift` + 鼠标中键** 拖动 |
| **缩放远近** | 滚动 **鼠标滚轮** |
| **切入/退出中轴鸟瞰主相机视角** | 数字小键盘 **`0`** |
| **移动 / 旋转 / 缩放选中物体** | **`G`** / **`R`** / **`S`**（随后按 `X`/`Y`/`Z` 可锁定坐标轴） |
| **关联复制（共享网格省显存）** | **`Alt + D`** |
| **展开/收起右侧插件面板** | 鼠标置于 3D 视口内按 **`N`** |

---

## 五、版本演进路线图（Roadmap）

- [x] **`v1.0` — 地理底盘与全校体块落位**
  - 完成明向校区 OSM 矢量路网、南河与明向湖水系、东西双操场导入与 1:1 坐标校准。
  - 完成“进强门 → 跨河大桥 → 校训石广场 → 中央礼仪大广场 → 图书馆”中轴线核心空间与明向会堂、校史馆、2026 新竣工综合体育馆/游泳馆穹顶落位。
  - 建立“明向红砖+四坡红顶”共享母版网格，补齐东西教学组团与北区学生公寓群（共 142 个场景对象），输出首张 1080p 鸟瞰渲染图。
- [ ] **`v1.1` — 全校园林绿地与硬质广场铺装（进行中）**
  - 分步铺设全校基础园林绿地层、西南体育馆区石材集散广场与教学/宿舍组团院落硬化垫层，覆盖冬日枯黄参考底图与施工痕迹（保留底图图层随时可开关核对）。
- [ ] **`v1.2` — 校园绿化与景观配景**
  - 使用实例化（Instancing）沿中央大道、明向湖畔与校园环路布置行道树、草坪灌木及路灯，控制 8GB 显存内流畅光追渲染。
- [ ] **`v2.0` — 核心地标建筑精细化**
  - 对照校园实景照片深化**进强门**、**图书馆**立面柱廊与玻璃幕墙、**“求实 创新”校训石**造型及 `1K/2K` PBR 材质细节。
- [ ] **`v3.0` — 高精度建筑可视化（ArchViz）升级**
  - 基于 `v1/v2` 共享母版网格原位升级三维内凹阳台、窗框线脚、道路路缘石（马路牙子）、斑马线贴花等近景细节。

---

## 六、许可证与数据声明（License & Attribution）

* **代码与原创三维模型**：采用 [MIT License](LICENSE) 开源。
* **地理矢量数据**：`gis_cache/mingxiang.osm` 来源于 [OpenStreetMap](https://www.openstreetmap.org/copyright)，遵循 ODbL 协议署名 `© OpenStreetMap contributors`。
* **定位底图说明**：`textures/mingxiang_satellite_2k.jpg`（拍摄于 2025-01-30）仅作为 `v1.0` 建筑轮廓与道路坐标对齐的临时比例尺参考，将在后续版本中由纯三维矢量绿地与铺装材质替代。
