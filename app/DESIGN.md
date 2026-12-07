# 应用设计与学习说明

## 目标和模块

CLI 在同一进程内管理模拟校园图，支持查询、修改通行状态以及对比修改前后的出行成本。路线查询、多目的地规划和对比共用一套最短路算法。

| 函数 | 职责 |
|---|---|
| `make_road`、`build_adjacency` | 创建初始全开放道路，建立端点到出边的索引 |
| `read_integer`、`read_place`、`endpoints` | 检查文本和编号，读取地点或起终点对 |
| `shortest_path`、`restore_path` | 确定最短距离，回溯路径，返回路径结果或 `null` |
| `path_text`、`walking_minutes`、`show_shortest` | 格式化路线、步行时间和单次查询详情 |
| `plan_itinerary`、`compare_routes` | 汇总按序路线，对照全开放和当前道路状态 |
| `set_road_status`、`show_statistics` | 修改共享道路记录，读取当前统计 |
| `show_map`、`show_places`、`search_places` | 展示拓扑、道路状态及地点查询 |
| 顶层菜单循环 | 读取选项、调用功能、返回菜单或退出 |

## 图与记录

`places[id]` 存放 `record {id, name, category}` 对应的三个字段。道路 `roads[id]` 的字段为 `id`、`from_id`、`to_id`、`distance` 和 `enabled`。连续编号允许直接按下标读取。图的核心九点构成三行，行政楼接校门、教学楼、宿舍，咖啡厅接食堂、实验楼、体育馆，东门接图书馆和校医院。跨行道路及距离见源码内的道路表，也可运行菜单 1 查阅。

`build_adjacency` 为每个地点创建独立邻接数组，每条道路写入两条邻接项。邻接项各有 `neighbor` 和 `road`，两项引用同一个道路 Record。按语言规范 §4.1、§7–8，通过 `let road := roads[id]` 得到共享引用，`road.enabled := enabled` 更新原记录。路径计算、地图状态和统计随即读取同一个布尔值。

## Dijkstra 如何工作

`distances` 保存当前最短候选距离，`visited` 标记已确定距离的节点，`previous` 保存当前最短候选路线的前驱。三个数组按地点数初始化，起点距离为 0，其余距离为 `null`。每轮顺序扫描，选距离最小的未确定节点。因为道路权重均为正，若存在更短路径，它必须先经过距离更小的节点，该节点本轮之前就会被选中并执行松弛。因此选中终点时可直接回溯。找不到候选节点时，目标不可达。按编号升序扫描和严格小于更新，使等距结果可复现。

下面是源码中的松弛步骤。假设宿舍已到食堂花了 90 米，正在检查食堂到教学楼的 100 米边，则教学楼的候选距离为 190 米。若此前距离为空或大于 190，更新距离和前驱。

```wyj
when not visited[next_id] and (all_open or edge.road.enabled) do
    let candidate := distances[nearest] + edge.road.distance
    when distances[next_id] == null or candidate < distances[next_id] do
        distances[next_id] := candidate
        previous[next_id] := nearest
    end
end
```

规范 §6 的短路让 `distances[next_id] == null` 为真时跳过有序比较。最小节点选择同样先检查 `nearest == null`，避免用空值做数组下标。

到达终点后，`restore_path` 从终点沿前驱向起点回走。正权使前驱的累计距离严格递减。前驱和当前点的距离差恰为它们的道路长度：

```wyj
while node != source do
    let parent := previous[node]
    append(reverse_path, record {id: node, meters: distances[node] - distances[parent]})
    node := parent
end
```

先将起点写入正序数组，再从临时数组尾部向前追加，得到 `record {path: path, distance: distances[target]}`。每个路径项有地点编号及入边距离，起点入边长度为 0。起终点相同则回溯循环执行零次，结果只含起点。

## 封路、对比和多站行程

- 动态封路只修改道路的 `enabled` 字段。编号范围检查保护数组访问，重复操作给出当前状态。
- 全开放对比通过 `all_open` 参数让每条已配置道路都参与松弛，当前查询则按 `enabled` 筛选。题设初始图连通，因此有效端点总有原始路线；封路后当前路线可能失效。当前不可达时省略差值，原距离为零时只省略比例。其余情况计算 `额外距离 × 100 / 原始距离`。
- 多站规划先完成地点输入，再逐段从前一站查询下一站，保存并累计路径。各段都成功才输出整程，任一段失败只报告该段。时间按总米数计算一次，避免逐段舍入累积误差。行程允许穿过后续指定地点，仍按输入顺序完成各段。

## 输入与 WYJ 特性

长度检查与 `is_int` 组合后才调用 `int`。编号、目的地数量检查各自范围。地点名用字符串等值匹配，搜索用 `contains` 检查名称或类别，空字符串提前返回，避免空串匹配全部地点。非法输入完成提示后由菜单循环处理下一次操作。

| 语言能力 | 实际用法 |
|---|---|
| Integer、Float | 边长度用整数累计，`round(meters / walking_speed, 2)` 中的 `/` 返回 Float |
| Boolean、Null | `road.enabled`、`visited[i]` 为布尔值，未发现候选距离使用 `null` |
| String、内置函数 | `places[path[i].id].name` 取名称，单参数 `print` 依赖 `+` 和 `str` 完成格式化 |
| Array、Record | 距离用 `append(distances, null)` 初始化，路径项用固定字段的 Record |
| 声明和赋值 | `let distances := []` 创建绑定，`distances[source] := 0` 修改已存在的元素 |
| 控制流 | 菜单用 `when`、`otherwise when`、`otherwise`；扫描用 `while`；初始化按地点数 `repeat` |
| `fn`、`return` | 顶层函数通过显式参数接收端点和道路策略，`return null` 表示不可达 |

## 实际复杂度

设地点数为 V、无向道路数为 E、目的地数为 K。邻接表构建时间和空间均为 O(V+E)。Dijkstra 至多选 V 次节点，每次线性扫描 V 个地点，并沿所有已确定节点的邻接表检查至多 2E 条邻接项，最坏时间 O(V²+E)，额外空间 O(V)（含状态数组、回溯临时数组及结果）。这些界限指图算法，输出按路径逐项访问，`path_text` 的不可变字符串逐次拼接还会复制累积字符串。

两次路线对比仍是 O(V²+E) 时间、O(V) 额外空间。多目的地 K 段最坏时间 O(K(V²+E))，保留所有段直至确认成功需要 O(KV) 额外空间。道路状态修改本身是 O(1)，修改前显示道路列表为 O(E)，统计为 O(E)。地点列表与名称查找按 V 逐项扫描。

## 现场验收问答

| 问题 | 参考回答 |
|---|---|
| 1. 为什么用 Dijkstra？ | 每条边是正整数距离，Dijkstra 可以逐个确定最短距离，线性选择适合 12 个节点。 |
| 2. 邻接表中为什么有两条记录？ | 每条道路有两个通行方向，每端各存一条邻接项，共享同一条道路 Record。 |
| 3. 道路 3 封闭后会发生什么？ | 教学楼到食堂与反方向均失效，宿舍到图书馆改经实验楼，共 390 米。 |
| 4. 等长最短路选择哪个？ | 同距离时先确定编号较小的候选点，严格更短才更新前驱，等长候选保留原前驱。 |
| 5. 为什么用 `null`？ | 它表示还未找到路径，与合法的零距离分开，短路可避免参与有序比较。 |
| 6. 路径是怎样恢复的？ | 从终点沿前驱回到起点，然后反向枚举回溯数组，入边长由累计距离相减得到。 |
| 7. 对比为什么不影响封路？ | 原始查询仅使用全开放布尔参数，算法对道路数据只读。 |
| 8. 目的地顺序如何处理？ | 按输入顺序逐段求短路；先保存结果，任何一段不可达就停止。 |
| 9. 为什么步行时间有小数？ | WYJ 的普通除法返回 Float，用 75 作除数，再调用 `round(..., 2)`。 |
| 10. 路径算法和测试如何区分？ | WYJ 计算路径。Python 启动 CLI，用独立手算距离和题设边表核对结果。 |
