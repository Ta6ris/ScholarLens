# CitationScope 影响力图谱实现说明

工作台的「影响力图谱」以当前运行中的一篇目标作品为中心，把归档中的引用论文、关联资源和身份已核验的引用者画成一层外围节点。每条线连接中心作品和一个外围记录。点击外围节点可查看对应的引用证据或打开资源来源。

## 页面入口与数据来源

左侧导航的「影响力图谱」对应 `view=graph`。页面初始化时从 `GET /api/runs` 获取可用运行，按 URL 中有效的 `run` 选择归档，否则使用运行列表的首项。前端请求 `GET /api/result/{run}`，将结果存入页面共享的 `data`，再由 `show('graph')` 调用 `graph()`。请求失败时页面会显示错误和重新加载按钮。图谱画布和下方列表均由浏览器根据已载入的数据生成，切换作品或图层只会重绘。[工作台入口](src/citationscope/static/index.html) · [前端加载与导航](src/citationscope/static/console.js#L30)

普通运行由 FastAPI 从 `outputs/<run>/` 读取存在于白名单中的 JSON 文件，文件名去掉扩展名后成为响应字段。冻结运行 `v87-main-01` 在存在 `freeze.json` 时走兼容分支，将冻结选集、关系文件、案例与人物资料转换为共享字段，返回空的 `ecosystem` 和 `important_teams`。两种运行共用同一个图谱渲染函数。[结果接口](src/citationscope/console.py#L52) · [冻结档案转换](src/citationscope/console_archive.py#L7)

| 响应字段 | 图谱用途 |
| --- | --- |
| `coverage.per_work` | 按归档顺序生成作品下拉框。选项值为完整 `title`，可见文本和中心圆标签取标题第一个半角冒号前的内容，再截取前 38 个字符。 |
| `evidence` | 以 `target.title` 与所选完整标题精确匹配。每条匹配记录提供一个论文节点和一个 `evidence_id`。 |
| `high_value_evidence` | 以 `evidence_id` 匹配论文节点。有至少一条匹配记录即改变节点颜色，颜色规则不再细分证据类型或等级。 |
| `ecosystem` | 从 `ecosystem.json` 读取资源，以 `target` 和所选完整标题精确匹配。使用资源的 `name`、`platform`、`url`，节点保留原始资源属性。归档缺少该字段时按空数组处理。 |
| `important_people`、`important_teams` | 合并人物和团队条目，仅取 `status === 'VERIFIED'` 且 `evidence_id` 能关联到所选作品证据的记录。名称优先取 `name`，其次取 `team_id`。 |

作品范围取自覆盖率归档。即使某篇目标作品没有证据行，它也可以出现在作品下拉框中。资源层直接读取 `ecosystem`，所以「开源与产业」读取的 `ecosystem_impact.json` 中的代表性案例和产业应用发现，不会自动成为图谱节点。[图谱取数](src/citationscope/static/console.js#L216) · [开源与产业面板取数](src/citationscope/static/console.js#L260) · [资源归档导出](src/citationscope/reporting.py#L466)

## 节点筛选与绘制规则

作品和图层各有一个下拉框。打开页面时默认显示归档顺序中的第一篇作品和「综合」图层。「论文」「资源」「引用者」分别显示对应的一类外围节点，「综合」依次加入论文、资源、引用者。每类都保留原始数据顺序。代码不截取前若干条，也不按论文标题、人物或团队去重，同一篇引用论文在归档里出现多条匹配关系时会对应多个节点。[节点组装](src/citationscope/static/console.js#L216)

| 节点 | 颜色 | 第二行标签 |
| --- | --- | --- |
| 目标作品 | 深蓝 `#142f3e` | 中心圆只显示作品简称 |
| 论文 | 有高价值证据时为青绿 `#087767`，其余为蓝灰 `#617c94` | 原始 `evidence.kind`，如「方法采用」「背景引用」「无法判断」 |
| 资源 | 橙棕 `#aa631e` | 原始 `platform` |
| 引用者 | 紫色 `#7152b1` | 「身份已核验」 |

前端使用原生 Canvas 2D。设画布宽度 `W` 为 `canvas.clientWidth`，外围节点数为 `N`，CSS 高度 `H = max(410, 24 × N)`。位图宽高设为 CSS 宽高的两倍，再调用 `ctx.scale(2, 2)`，使后续布局仍按 CSS 像素计算。Canvas 以卡片的可用宽度铺开，`ResizeObserver` 在画布尺寸变化时触发重绘，离开视图时由 `show()` 解除观察。[绘制逻辑](src/citationscope/static/console.js#L228) · [画布样式](src/citationscope/static/style.css#L61) · [视图切换](src/citationscope/static/console.js#L82)

中心坐标为 `(W / 2, H / 2)`，半径为 `min(0.12 × W, 60)`。外围节点以零起始序号 `i` 排列，偶数在左列 `x = 0.32 × W`，奇数在右列 `x = 0.68 × W`，纵坐标为 `(floor(i / 2) + 0.5) × H / ceil(N / 2)`。代码从中心向每个外围节点画一条直线，线色在节点颜色后追加透明度十六进制值 `66`，再绘制半径为 6 像素的色点。中心圆最后覆盖线条起点。所有连线使用同样的画法，因此颜色属于节点类型或标记，位置与线长只反映布局顺序和画布尺寸。[坐标与颜色](src/citationscope/static/console.js#L228)

左右列分别向外侧绘制两行文字，文字距色点 11 像素。第一行显示名称，最多保留 `max(6, floor(W × 0.033))` 个字符，超出时追加省略号。第二行使用原始分类、平台或身份标签。两行都将 Canvas 文字最大宽度设为 `0.28 × W`。中心标签另有限宽 `min(0.21 × W, 104)`。[文字绘制](src/citationscope/static/console.js#L236)

## 证据回查与空状态

悬停或点击时，画布使用事件的 CSS 像素坐标，在鼠标所在的左右半区中按节点顺序寻找首条满足 `abs(node.y - offsetY) < 19` 的记录。命中范围是同侧的纵向带，包含色点和文字所在区域。悬停使用画布的原生 `title` 显示命中节点的全名，无命中时显示当前作品全名。点击命中后优先用节点 ID 调用 `detail(id)`，无 ID 的资源节点则在 URL 通过 HTTP(S) 检查时打开新标签页。[命中与点击逻辑](src/citationscope/static/console.js#L248)

画布下方的 `#legend` 同时承担节点列表的作用，每条记录显示标签和全名。论文和引用者使用 `data-id` 按钮，通过页面的点击委托进入相同的证据弹窗。资源使用外链。当前层无外围节点时，画布仍保留目标作品圆，下方显示「该层暂无匹配记录。」[节点列表](src/citationscope/static/console.js#L248)

证据弹窗按 `evidence_id` 找到引用关系，展示核查理由、引用位置、原文短引及上下文，并按归档内容补充作者或团队资料、正向证据、影响力主张和调查轨迹。弹窗先用 `HEAD /api/pdf/{sha256}` 检查本地 PDF 缓存，命中后用 iframe 跳到对应页，仍保留公开全文链接。缓存缺失时可在弹窗中阅读归档短引，并在来源链接可用时访问公开全文。[证据弹窗](src/citationscope/static/console.js#L178) · [PDF 接口](src/citationscope/console.py#L86)

## 前五篇代表作的归档数据

以下节点数以 `kaiyu-v5-top5-all-20261217` 归档为例，按当前前端匹配条件复算，浏览器路径为 `/?run=kaiyu-v5-top5-all-20261217&view=graph`。表格只统计外围节点。「其中有高价值标记」已经包含在论文节点中，综合图层的外围节点数为论文、资源、引用者三列之和。

| 目标作品 | 论文 | 其中有高价值标记 | 资源 | 引用者 | 综合 |
| --- | ---: | ---: | ---: | ---: | ---: |
| F5-TTS | 100 | 3 | 0 | 0 | 100 |
| The Hidden Information State model | 100 | 0 | 0 | 0 | 100 |
| Developing ChemDFM as a large language foundation model for chemistry | 100 | 1 | 0 | 0 | 100 |
| Towards Multi-modal Conversational Agents on Mobile GUI | 0 | 0 | 0 | 0 | 0 |
| LGESQL | 100 | 1 | 0 | 0 | 100 |
| 按五篇作品合计 | 400 | 5 | 0 | 0 | 400 |

该归档保存了 400 条引用关系和 6 条高价值证据记录，后者按 `evidence_id` 匹配后点亮 5 个论文节点。每次只绘制所选的一篇作品，含 100 个外围节点的画布为 2,400 CSS 像素高。此运行的 `important_people.json` 和 `important_teams.json` 均为空数组，且归档中没有 `ecosystem.json`，因此资源层和引用者层均为空。Mobile GUI 作品保留在 `coverage.per_work` 中，但没有匹配的引用证据记录，所以四个图层均只显示中心作品。[示例运行归档](outputs/kaiyu-v5-top5-all-20261217/)
