# Kinu · 只狼角色工坊

**作者 [Itukas](https://github.com/Itukas)** · Windows x64 · 中文界面 · v1.0.0 测试版

把带骨骼的人形 FBX 转换为《只狼》的角色替换 MOD。可以旋转查看模型、修正贴图、调整分区亮度，再导出完整的 `parts` 目录。

[下载 Windows 免安装版](https://github.com/Itukas/Kinu/releases/download/v1.0.0/Kinu-Windows-x64.zip) · [版本说明](https://github.com/Itukas/Kinu/releases/tag/v1.0.0) · [反馈问题](https://github.com/Itukas/Kinu/issues)

## 快速开始

1. 下载 Release 里的 **Kinu-Windows-x64.zip**，完整解压并保留 `_internal` 文件夹。双击 `Kinu.exe`，无需另装 Blender、Python 或 .NET。
2. 选择「导入 FBX」，也可以把 FBX 拖到程序图标上。建议使用带 UV 和蒙皮权重的 T Pose 或 A Pose 模型。
3. 检查左侧材质列表。缺图时选择贴图目录，或双击材质手动指定基础色图。
4. 左键旋转，右键平移，滚轮缩放，双击复位。可以分别调整头发、脸、皮肤和服装的亮度。
5. 点击「导出 MOD」，选择保存位置。程序会新建带时间戳的文件夹，内含 22 个部件文件和安装说明。

## 安装到游戏

先退出游戏并备份现有 MOD。把导出的 `parts` 文件夹放进已配置的 Mod Engine 加载目录，默认结构如下。

```text
Sekiro/
├── sekiro.exe
└── mods/
    └── parts/
        ├── lg_m_9000.partsbnd.dcx
        └── ...
```

同名文件会冲突。建议用独立目录测试，恢复时换回原备份。Kinu 不会自动修改游戏或存档。

## 兼容范围

- Windows x64，需要支持 OpenGL 3.3 的显卡与驱动。当前发布包未签名。
- 使用静态头发和服装绑定，不包含 VRChat 物理、表情和原 Shader。预览不模拟游戏内最终光照。
- 已用 Lime FBX 测试导入、预览、调色、导出与文件回读。新版精简模板尚未在游戏内验证。非标准骨骼、多骨架或复杂材质可能需要预处理。
- 不附带示例角色、服装或私人贴图。请使用有权转换的模型，分享 MOD 前确认素材许可。

## 开发与致谢

[构建步骤](BUILD.txt) · [使用说明](使用说明.txt) · [许可证](LICENSE)

Kinu 由 **Itukas** 开发。打包器使用 [SoulsFormats](https://github.com/JKAnderson/SoulsFormats) 和 [ZstdSharp](https://github.com/oleg-st/ZstdSharp)，FBX 读取使用 [ufbx](https://github.com/ufbx/ufbx)。第三方组件保留各自的作者署名与许可，详见发布包 Notices。
