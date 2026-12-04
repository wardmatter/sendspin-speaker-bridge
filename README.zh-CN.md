# IKEA Speaker Sendspin Bridge

[English](README.md)

这是一个主要为 **宜家蓝牙音响**设计的 Home Assistant 加载项。Sendspin 服务器可以通过经典蓝牙在这些音响上播放音频。其他支持 A2DP 的蓝牙音响也可以连接，界面会显示通用音响卡片。

![音响界面演示，展示 KULGLASS、VAPPEBY 20 Gen 3 和 NATTBAD 三张卡片](docs/images/speaker-bridge-demo.webp)

## 安装与配对

需要运行在 AMD64 或 ARM64 上的 Home Assistant OS、一个 Home Assistant 可用的蓝牙适配器，以及一台 Sendspin 服务器。

1. 在 Home Assistant 加载项商店添加仓库 `https://github.com/wardmatter/sendspin-speaker-bridge`。
2. 安装并启动 **IKEA Speaker Sendspin Bridge**，然后打开网页界面。
3. 点击 **Add a speaker（添加音响）**，让音响进入配对模式，选中设备并保存名称。蓝牙音频输出可用后，卡片会显示 **Ready（就绪）**。

加载项默认自动发现 Sendspin 服务器，也可在 **Bridge settings（桥接设置）**里手动指定。每台音响使用一个桥接实例。音响空闲时，加载项会尽量保持蓝牙连接。

## 音响设置

- **图片和名称。** 可以重命名音响，也可以更换同一宜家系列内其他颜色或尺寸的产品图。已提供 KULGLASS、VAPPEBY、KALLSUP、NATTBAD、BLOMPRAKT、GREJSIMOJS、BADKRUKA 和 SOLSKYDD 的图片。
- **延迟。** KULGLASS 的预设是 403 ms，VAPPEBY 20 Gen 3 是 200 ms。如果蓝牙名称只显示 “VAPPEBY”，可以在音响设置里选择对应的 Gen 3 款式。也可以手动输入偏移，或用连接到桥接主机的麦克风测量。手动和实测值优先。
- **外观。** 在 **Bridge settings（桥接设置）**里可选择自动、浅色或深色。自动模式跟随浏览器。

## 贡献延迟预设

欢迎把实测偏移提交到 [speaker-delay-presets.json](src/sendspin_bridge/config/speaker-delay-presets.json)，附上型号、毫秒值和测量方法。如果同系列有多款音响，请补充代际或尺寸。

本项目派生自 [Sendspin Bluetooth Bridge](https://github.com/trudenboy/sendspin-bt-bridge/tree/v3.2.0-beta.27)。产品图以[宜家官方产品资料](https://www.ikea.com/us/en/cat/bluetooth-speakers-46193/)为参考。项目采用 [MIT 许可证](LICENSE)。
