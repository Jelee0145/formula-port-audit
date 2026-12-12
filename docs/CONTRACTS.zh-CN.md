[English originals](../corpus/contracts/) · **简体中文**

# 项目规格中英对照

以下均为虚构教学规格。审计时按英文原文与行号核验，译文仅供阅读。

## Release bindings · 版本绑定 v1

**[release:2](../corpus/contracts/release.md#L2)** Cedar-R2 解码采用 RING-B 视图与 NEAR 策略。存储适配器只导出已填充槽位。

> Cedar-R2 decode uses the RING-B view and the NEAR policy. The storage adapter exports only populated slots.

**[release:3](../corpus/contracts/release.md#L3)** Cedar-R1 解码采用 PREFIX 视图与 ALL 策略。

> Cedar-R1 decode uses the PREFIX view and the ALL policy.

**[release:4](../corpus/contracts/release.md#L4)** Iris-4 蒸馏读取 AMBER 数据包并报告 MACRO 指标。

> Iris-4 distill consumes packets from the AMBER codec and reports the MACRO metric.

**[release:5](../corpus/contracts/release.md#L5)** Iris-3 蒸馏读取 JADE 数据包并报告 MICRO 指标。

> Iris-3 distill consumes packets from the JADE codec and reports the MICRO metric.


## Interface layouts · 接口布局 v1

**[layout:2](../corpus/contracts/layout.md#L2)** RING-B 按从旧到新导出 S 个键，绝对位置为 base+j。L 个查询是同一区间末尾的 L 项，1 ≤ L ≤ S。块宽 b=2。

> RING-B exports S keys oldest first with absolute positions base+j. Its L queries are the last L entries of the same interval, 1 ≤ L ≤ S. Block width b=2.

**[layout:3](../corpus/contracts/layout.md#L3)** PREFIX 按序导出 S 个键，前 L 项是查询。块宽 b=4。

> PREFIX exports S ordered keys. The first L entries are queries. Block width b=4.

**[layout:4](../corpus/contracts/layout.md#L4)** AMBER 逐序列将有效词元打包为 P 行。教师字段 t 每行包含和为 1 的正概率。偏移量划分出 B 条非空序列。

> AMBER packs only valid tokens, sequence by sequence, into P rows. Teacher field t contains positive probabilities summing to one per row. Offsets delimit B nonempty sequences.

**[layout:5](../corpus/contracts/layout.md#L5)** JADE 的打包和偏移量同 AMBER，但 t 存放自然对数概率。

> JADE has the same packing and offsets as AMBER but stores natural log probabilities in t.


## Operator policies · 算子约定 v1

**[policy:2](../corpus/contracts/policy.md#L2)** NEAR 仅关注键龄（查询位置减键位置）属于闭区间 [0,b] 的键。

> NEAR attends only to keys whose absolute age (query position minus key position) is in [0,b], including both endpoints.

**[policy:3](../corpus/contracts/policy.md#L3)** ALL 允许查询位置及之前的所有键。

> ALL permits every key at or before the query position.

**[policy:4](../corpus/contracts/policy.md#L4)** MACRO 先对每个偏移区间内的词元代价取均值，再对各区间取算术平均。词元代价是沿类别求和的 KL(教师 || 学生)。

> MACRO averages token costs inside each offsets interval and then takes the arithmetic mean over intervals. A token cost is KL(teacher || student), summed over classes.

**[policy:5](../corpus/contracts/policy.md#L5)** MICRO 对所有打包行的同一词元代价取平均，不区分区间长度。

> MICRO averages those same token costs over all packed rows, independent of interval lengths.


## Build ledger · 构建清单 v1

**[build:2](../corpus/contracts/build.md#L2)** Wave 3.0 将 coast 绑定到采样器 F。Wave 3.1 保留 coast，应用补丁 31，改用采样器 G。

> Wave 3.0 binds profile coast to sampler F. Wave 3.1 keeps coast, applies patch 31, and uses sampler G.

**[build:3](../corpus/contracts/build.md#L3)** Wave 3.2 用补丁 32 替代 31，仍使用 G。

> Wave 3.2 supersedes patch 31 with patch 32. Sampler G remains active.

**[build:4](../corpus/contracts/build.md#L4)** Gauge 5.0 将 bench 绑定到传感器 M。Gauge 5.1 保留 bench，应用补丁 51，改用传感器 N。

> Gauge 5.0 binds profile bench to sensor M. Gauge 5.1 keeps bench, applies patch 51, and uses sensor N.

**[build:5](../corpus/contracts/build.md#L5)** Gauge 5.2 用补丁 52 替代 51，仍使用 N。

> Gauge 5.2 supersedes patch 51 with patch 52. Sensor N remains active.


## Profile hierarchy · 配置继承 v1

**[profiles:2](../corpus/contracts/profiles.md#L2)** 先应用父配置，再应用子配置，最后仅应用构建绑定的补丁。省略字段保持不变。运行时例外优先。

> Apply parent fields first, then child fields, then only the patch bound by the build. Omitted fields persist. Runtime exceptions take precedence over these fields.

**[profiles:3](../corpus/contracts/profiles.md#L3)** shore 默认为 tail=drop、edge=zero。coast 继承 shore 并设置 tail=drain。

> shore defaults to tail=drop, edge=zero. coast extends shore and sets tail=drain.

**[profiles:4](../corpus/contracts/profiles.md#L4)** lab 默认为 knee=one、gain=unit。bench 继承 lab 并设置 knee=physical。

> lab defaults to knee=one, gain=unit. bench extends lab and sets knee=physical.

**[profiles:5](../corpus/contracts/profiles.md#L5)** edge=zero 将隐式填充计入窗口分母，edge=valid 排除它。输出长度在 tail=drop 时向下取整，在 tail=drain 时向上取整。

> edge=zero counts implicit padding in the window divisor. edge=valid excludes it. tail=drop uses floor, tail=drain uses ceil for the output length.

**[profiles:6](../corpus/contracts/profiles.md#L6)** knee=one 取 beta=1，knee=physical 将物理容差换算为张量单位。gain=unit 保留 Smooth L1，gain=area 将其乘以有效 beta。

> knee=one selects beta=1. knee=physical converts the physical tolerance to tensor units. gain=unit keeps Smooth L1 unchanged. gain=area multiplies it by the effective beta.


## Version overrides · 覆盖记录 v1

**[patches:2](../corpus/contracts/patches.md#L2)** 补丁 31 设置 edge=valid。补丁 32 设置 edge=zero 和 tail=drop。

> Patch 31 sets edge=valid. Patch 32 sets edge=zero and tail=drop.

**[patches:3](../corpus/contracts/patches.md#L3)** 补丁 51 设置 gain=area。补丁 52 设置 gain=unit 和 knee=one。

> Patch 51 sets gain=area. Patch 52 sets gain=unit and knee=one.

**[patches:4](../corpus/contracts/patches.md#L4)** 仅采样器 G 在缓冲区封口时强制 tail=drop，edge 不变。当且仅当 trailer 位置位时封口。

> For sampler G only, a sealed buffer forces tail=drop without changing edge. A buffer is sealed iff the trailer bit is set.

**[patches:5](../corpus/contracts/patches.md#L5)** 仅传感器 N 的参考通道在计算增益前强制 knee=one。槽 0 为参考通道。

> For sensor N only, the reference channel forces knee=one before computing gain. A reference channel is identified by slot 0.


## Device conventions · 设备说明 v1

**[units:2](../corpus/contracts/units.md#L2)** 采样器 F 的时钟为一个采样点，G 为两个。窗长为一个时钟加一个采样点，步长为一个时钟，两侧各隐式补一个零。

> Sampler F has a one-sample clock. Sampler G has a two-sample clock. Window length equals one clock plus one sample, stride equals one clock, implicit zero padding is one sample on each side.

**[units:3](../corpus/contracts/units.md#L3)** Wave 缓冲区只存实测样本，包括零读数。每窗输出算术平均值。最右侧窗口在填充后缓冲区末端截止。

> Wave buffers hold real samples only, including any zero readings. The emitted sequence contains one arithmetic mean per window. The rightmost window stops at the end of the padded buffer.

**[units:4](../corpus/contracts/units.md#L4)** 传感器 M 每张量单位为 4 毫米，N 为 2 毫米。两者的物理容差均为 4 毫米。

> Sensor M represents 4 millimetres per tensor unit. Sensor N represents 2 millimetres per tensor unit. Physical tolerance is 4 millimetres for both.

**[units:5](../corpus/contracts/units.md#L5)** Gauge 输入为张量单位下的残差。标量代价为与零比较的 Smooth L1，使用生效的分段点和增益。通道槽号为非负整数。

> Gauge inputs are residuals in tensor units. The scalar penalty is Smooth L1 against zero with the active knee and gain. Channel slots are nonnegative integers.
