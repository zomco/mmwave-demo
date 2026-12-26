# 海凌科串口协议与测试

[开发流程](development.md) · [本地组件](../firmware/components/hlk_radar/) · [测试向量](../tests/protocol_test.cpp)

[ESPHome 组件规范](https://developers.esphome.io/architecture/components/) · [UARTDevice](https://developers.esphome.io/architecture/components/uart/) · [原厂文档归档](https://github.com/zomco/mmwave-component/tree/main/docs)。各型号文档链接厂商下载页或协议归档。LD2451 和 LD6002B 直接使用官方组件；其余新增型号在 hlk_radar 中按型号选择协议，只实现下表列出的检测能力。

| 模块 | 数据来源与实现边界 |
| --- | --- |
| LD2410DB | D-B 手册 §5；正常模式 OFF / distance 文本行，工程模式 F4…F1、131 字节载荷和 F8…F5 尾。 |
| LD2411S | 协议表 5、6，AA AA，状态与小端厘米，55 55。 |
| LD2417 | 归档协议及[厂商 V1.0.4](https://h.hlktech.com/Mobile/download/fdetail/384.html) §1。原 8 字节和新 10 字节轨迹，取首目标，按数量与尾标判别。 |
| LD2452/3/4 | LD2452 手册 §5、LD2453/4 协议表 8、9。30 字节固定帧，最高位为 1 表示正，逐槽解码。不同供电和配置指令，不能直接冒用 LD2450。 |
| LD6001 | V1.1 §3.3，0x62 每秒主动查询，8E1，校验长度、目标数、累加和及尾字节。 |
| LD6001A/B/C | 各自说明书的协议章节。55 AA、总长、类型、异或校验；04 人数、01 监测、03 进出，分别处理。B 的坐标以示例给出的减 127 再除 10 为准。 |
| LD6002 | 协议 V1.3 §4 及解析参考，TinyFrame。距离包按参考示例的 4 字节标志 + 4 字节浮点数处理。 |
| LD6002H/K | H V7.0 与 [K 串口协议](https://h.hlktech.com/Mobile/download/fdetail/377.html) §2。AA55 完整 15 字节或十六进制文本；距离是 15 cm 分档。 |
| LD6003 / C | 分别使用体征协议 V1.02 §4.2 和[跌倒协议 V1.02](https://h.hlktech.com/Mobile/download/fdetail/399.html) §4.2，55 AA + 30/A0 + 32 字节载荷及 16 位大端累加和。 |
| LD6003B/D/F | 20260616 [2D/3D](https://h.hlktech.com/Mobile/download/fdetail/393.html) 与 [F 3D](https://h.hlktech.com/Mobile/download/fdetail/394.html) 协议：无报告时每 5 秒发 0201 指令 8 开目标显示。仅解析 0A04 目标，不以 0A08 点云计算人数。 |
| LD6003G | [手势协议 V1.0](https://h.hlktech.com/Mobile/download/fdetail/391.html) §6.1。1000 报文按示例长度 1 解码，兼容表中列出的 2/4 字节零扩展值。 |

TinyFrame 头和载荷分别异或取反，头部长度与类型大端，位置和体征数据小端。按协议计算校验，不照抄部分表格不匹配的示例校验字节。测试混用手册样例与按协议构造的边界帧。

主循环每次最多接收 4096 字节，帧缓存 256 字节，只处理所需小报文。间隔超过 250 ms 清除半帧。各字段单独过期：LD6001A/B/C、LD6003、LD6003C 为 125 秒，其他为 15 秒。超时置未知，事件型模块长时间无事件属正常情况。默认不写传感器持久化参数。

在仓库根目录用 C++17 编译 tests/protocol_test.cpp 和 firmware/components/hlk_radar/protocol.cpp，头文件搜索路径为 firmware/components/hlk_radar。CI 在固件矩阵前运行该程序。
