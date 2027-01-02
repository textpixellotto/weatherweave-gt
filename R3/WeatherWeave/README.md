# WEATHER / WEAVE | 雨雪观测站
**一件可编辑、可出题、可复验的困难级 Blender 原生参考工程。** 打开 `WeatherWeave.blend`，拖动时间轴到 1、61、91、151 帧：细长雨滴会与六臂雪晶交替，前方三块集水面分别收雪、融雪、排水。选择 `Forecast Dial`，在“对象属性 → 自定义属性”修改 `Wind Drift` 和 `Density`，可以让同一场雨反向漂移或完全停下。此场景为教学可视化，不是实地天气资料、流体工程设计或天气预报。

|先看什么|用途|
|---|---|
|`WeatherWeave.blend`|实际可开工程，Blender **4.5.3 LTS**；不需要插件、下载、自动执行脚本或外部缓存。|
|`keyframes/`、`preview.mp4`|原生工程的4张真实关键帧，以及1–180帧连续渲染的6秒静音H.264预览；工程还含第181帧天气终点。|
|`GT_TASK.md`|学习者任务：创建逆风半密度版本，保存并重开，按实际几何而不是图像相似度验收。|
|`GROUND_MODEL.md`|三个集水区的逐帧预算、输入定义、守恒公式与限制。|
|`ACCEPTANCE_MATRIX.md`、`SOURCES.md`|需求逐条对照、具体反例、来源和训练/评测/改编使用范围。|
|`checks/`、`evidence/`|不导入生成代码的 Blender 验证器、已执行结果、故错样品的实际失败原因。|
|`source/`|供审阅和从零重建的原始程序；日常打开 .blend 不会执行，也无需运行。|

## 四张图为什么选这四帧
|帧|中间天气|可对比的现象|
|---:|---|---|
|001|纯雨|细长蓝色雨滴；地表刚开始收集。|
|061|上升到半雪|雨滴和六臂雪晶各96，仪表指针在中位。|
|091|纯雪|192枚雪晶；三个集水床已出现不同储量。|
|151|从雪回落至一半|虽然和61帧的降雪占比一样，前面积雪使地表存量不同。|

在 Blender 按小键盘 **0** 进入活动摄影机视角。按空格预览；机器实时播放速度不足时，请看严格30fps的静音MP4。想只看粒子种子与原生属性，可在测试副本中临时关闭第二级晶体/雨滴修改器的视口显示；不要把关闭后的版本当成答案。

## 原生结构
- **Precipitation Field** 保留192个空间种子、唯一ID、法向可检查的雨滴/雪晶源节点。第一级GN计算不同周期的运动、横风和雪的摆动；第二级GN按实际相态创建可独立修改的雨滴与六辐晶体。末端 Realize 用于可测量几何，两个上游修改器都未 Apply，不是不可编辑的单体网格。
- **Forecast Dial** 的 Snow Mix 曲线用5个线性原生关键点，从雨→混合→雪→雨；Wind Drift 和 Density 是控制输入，不冒充实时物理观测。可见雨雪仪表的指针读取同一个 Snow Mix。
- **WX Catchment State / WX Runoff Ribbons** 分为地面储量系统和出流水道。原生 Repeat Zone 每次从零重放到请求帧，三盆捕集与排水系数不同；输出的五项可检查属性直接驱动积雪高程和排水显隐。倒着拖动时间轴也不用先烘焙。先前的雪相用记录的预置曲线，最后一步读当前 Snow Mix；不是对任意改写历史关键帧的全场景重算。想改完整历史，需要一起调整节点里的历史曲线。
- 整体由分层站台、屋檐落水管、采集杯、仪器、材质及灯光等原生块组成。没有骨架人物或绑定 Rig；有原生关键帧、表达式驱动、Geometry Nodes 和离散地面积雪/出流模拟。没有隐藏粒子碰撞、CFD、大气求解或预烘焙缓存。比例为展示用场景单位。

## 复验（所有日志或另存文件写到包外）
在解压根目录打开终端。以下 `blender` 表示本机 Blender 4.5.3 可执行程序，若未加入 PATH 请使用它的实际位置。普通 Python 工具使用 Python 3.11+；Blender 内检查使用自己的 Python。先运行清单校验，再创建同级输出目录。示例 PowerShell：
```powershell
python verify_package.py .
New-Item -ItemType Directory -Force ../weather-proof | Out-Null
blender --disable-autoexec -b WeatherWeave.blend --python-exit-code 1 -P checks/validate_weather.py -- --json ../weather-proof/weather.json
blender --disable-autoexec -b WeatherWeave.blend --python-exit-code 1 -P checks/ground_verify.py -- --json ../weather-proof/ground.json
blender --disable-autoexec -b WeatherWeave.blend --python-exit-code 1 -P checks/validate_ground.py -- --json ../weather-proof/ground-all-points.json
python source/bid_mini_fixture.py
```
正常天气/地表模块预检分别为9/9、6/6检查组。另一原生地表校验应为8/8，实读351点和水带几何。保存后的学习者答案另按 GT_TASK.md 的只读评分命令复验。一个有意损坏的地表示例：在上一条地表指令末尾添加 `--fault no-drain`，并把 JSON 输出改成 `../weather-proof/no-drain.json`，这次应为非零退出。八种天气故错可用 `python checks/run_negative.py <Blender可执行文件路径> WeatherWeave.blend ../weather-proof/weather-faults` 执行，输出文件夹须不存在。双方的故错只在测试进程内进行，不写入原工程。`verify_package.py` 也会拒绝清单之外的多余文件，不要把测试输出放进交付目录。

## 可选：从源码重新构建 R3 并渲染自己的版本（已实际复建原生验证）
```powershell
New-Item -ItemType Directory -Force ../weather-rebuild | Out-Null
blender --disable-autoexec -b --factory-startup --python-exit-code 1 -P source/build_weather.py -- ../weather-rebuild
blender --disable-autoexec -b ../weather-rebuild/WeatherWeave.blend --python-exit-code 1 -P source/compose_scene.py -- source ../weather-rebuild/WeatherWeave-C1.blend
blender --disable-autoexec -b ../weather-rebuild/WeatherWeave-C1.blend --python-exit-code 1 -P source/polish_station.py -- ../weather-rebuild/WeatherWeave-R2.blend
blender --disable-autoexec -b ../weather-rebuild/WeatherWeave-R2.blend --python-exit-code 1 -P source/polish_snow_r3.py -- ../weather-rebuild/WeatherWeave-R3.blend
blender --disable-autoexec -b ../weather-rebuild/WeatherWeave-R3.blend --python-exit-code 1 -P source/render_selected.py -- ../weather-rebuild/frames --from-frame 1 --to-frame 180 --samples 16
blender --disable-autoexec -b --factory-startup --python-exit-code 1 -P source/encode_silent.py -- ../weather-rebuild/frames ../weather-rebuild/preview.mp4
```
源码用于重建可测行为，并不保证不同机器/驱动的 .blend 文件或渲染图逐字节相同。最终R3文件的真实字节指纹以 `MANIFEST_SHA256.json` 为准。渲染虽不需要网络，CPU 渲染180帧也需要时间。机器复验记录只证明这个原生参考和这些边界，不代表客户或平台已经选中、验收、付款。

### 连续预览的可复制媒体检查
安装 FFmpeg/ffprobe（这两个独立命令放同一目录）后可用 Python 运行完整版。将路径替换为本机的 FFmpeg 可执行文件，输出目录放在交付包以外；它真正解码每帧并与四张同帧PNG比较，而不仅是读取视频头信息。
```powershell
python checks/verify_weather_media.py --mp4 preview.mp4 --ffmpeg "D:/tools/ffmpeg/bin/ffmpeg.exe" --out ../weather-proof/decoded-media --images keyframes/frame-0001.png keyframes/frame-0061.png keyframes/frame-0091.png keyframes/frame-0151.png
```
输出目录 `decoded-media` 应尚不存在；检查只读取原生媒体，不改视频或四张PNG。

### 持久化结构复查
实际重新打开磁盘上的参考 .blend：324个本地可编辑对象、36种持久化材质（都有使用者）、4个原生核心Geometry Nodes组+1独立展示组、0图片与0链接库。检查命令：
```powershell
blender --disable-autoexec -b WeatherWeave.blend --python-exit-code 1 -P checks/count_persisted_scene.py -- ../weather-proof/persisted.json
```
构建过程中临时的 datablock 数不用于交付计数。最终R3实测324对象、36材质、5节点组（4核心+1表现组），历史V1/R2复建及证据各自归档于 prior-r1-evidence/、prior-r2-evidence/，不可作当前R3验证证据。


## R3 雪层成品精修（原生Blender 4.5.3 LTS）
R2冻结版本里，演示性雪量高程导致地面看起来像悬空的硬雪板。R3不修改原有 WX Catchment State 351点/288面、两个降水GN、地表GN、流水GN、天气公式、真实高度或原材质；保留并新增独立 08 · DISPLAY-ONLY SNOW FINISH / R3 可编辑集合。该集合实时读取现有求值几何与wx_snowpack/wx_runoff，6层圆角边缘与120个底部接触点连续接到原盆底（z=.244），独立微细分表皮与固定种子雪粉簇只作非物理展示。雨期雪粉簇面积为0；随实际雪量连续变形。关闭该集合可直接看到未经修改的原始测量表面。显示簇、圆角、微起伏不代表额外积雪体积或真正落雪碰撞。
R3实际四时相和新完整6秒媒体、前后对比及独立局部近景详见 evidence/；原生主工程由4.5.3写出并新进程无版本告警重开，媒体由4.5.17读取同一冻结文件使用OPTIX实际渲染。源码从空白完整重建R3并验收，见 evidence/R3_SOURCE_REBUILD.json。
