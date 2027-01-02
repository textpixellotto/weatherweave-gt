# Ground ledger / 地表水量账本

WX Catchment State 的第一个 Geometry Nodes 修改器以 3×13×9 个可编辑网格采样点代表三个小型集水床。三个床分别为不同集水和排出参数的教学对照，并不进行场景碰撞或真实遮蔽分析。WX Runoff Ribbons 的另一个节点组直接采样各床中心的实际瞬时出流；零输入时水道消失。函数 `ground_response.install(scene=None)` 只向已经包含 Forecast Dial 的原生场景添加地表模块，不保存工程，不修改主天气引擎。整个播放过程只使用 Blender 原生 Geometry Nodes 与三个简单原生驱动，无联网、磁盘缓存、Python运行时回调或外部资产。

## 可复现定义

演示长度 F=1…181；每次都由原生 **Repeat Zone** 由零状态重放 F 个离散时间步，因此随意跳帧不依赖“先播放再缓存”。盆索引 b=0,1,2；捕集系数 a=[0.74,1,0.86]，出流比例 k=[0.11,0.19,0.26]。风 w 与降水密度 d 作为整次回放的情景输入。条裸地表网格储存原生可编辑的 `wx_capture`、`wx_side`、`wx_release` 属性。

每步投入 P=0.018·d·a[b]·(1+0.22·w·(b−1))。之前每步的雨雪比例 h(t) 为 clamp(min((t−31)/60,(181−t)/60),0,1)；当前最后一步改取 Forecast Dial 的 Snow Mix。之前曲线对应默认五个动画关键点，不会自动读取用户改写过的历史F曲线。若要永久改成另一段天气历史，必须同时编辑节点组中的先前时间曲线。这是可复现、无量纲教学近似，不是预测、工程排水设计、CFD或逐粒沉积。

设 S=固态雪储量、W=地表滞水、E=累计排出，初始均0：
- 融化 m=min(S+Ph, [0.002+0.006·(1−h)]·[1−0.18·(b−1)])。
- 更新 S'=S+Ph−m。
- 排出前总液量 V=W+P(1−h)+m，瞬时出流 Q=kV。
- 更新 W'=V−Q，E'=E+Q。可检验 S'+W'+E'≈tP。

最终网格POINT属性：`wx_snowpack`→S，`wx_runoff`→W（滞留液量，不是出流率），`wx_discharge`→累计E，`wx_outflow`→当帧Q，`wx_precip`→总投入。3个床中心索引58、175、292。材质基于S改变外观，地表法向Z位移=0.155 S+0.085 W；出流带宽读取Q，细小水纹是艺术化展示，不承诺真实水动力学。

## 复验

将以下指令中的 `blender`替换为 Blender 4.5.3 可执行程序名或绝对路径，进入交付相关目录后运行（`ground_verify.py`和结果路径以发布文件布局为准）：

```
blender --disable-autoexec -b WeatherWeave.blend --python-exit-code 1 -P checks/ground_verify.py -- --json ../weather-proof/ground-results.json
```

成功应为6/6，正常进程返回0。更改 `--fault lost-storage`、`--fault no-drain`、`--fault wrong-basin` 或 `--fault frozen-wind` 只在当前内存工作副本注入一次错误，应返回非0；原.blend不被改写。每次运行可连续验证原始结构、181帧、3盆、5个量、守恒、零/边界、即时降水相态对照、逆向跳帧一致性。验收阈值≤3e−5（严格实现用 <3e−5）。

## R3 展示层
上述数学模型和351点实际高程不变。额外独立显示集合根据现有wx_snowpack/wx_runoff与求值点位绘制雪的接地圆角、表皮微起伏和固定雪粉簇，不增加任何物理体积或碰撞项。隐藏该集合可以只观察实际模型。
