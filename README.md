# Kinu · 只狼角色工坊

Kinu 可以将带人形骨骼的 FBX 或 Unity 中换装、改模后的角色转换为《只狼》的狼外观替换 MOD。

## 功能

- **模型预览**　旋转、平移、缩放模型，切换正面、侧面、背面和手部特写。
- **材质与调色**　自动匹配贴图，支持逐个材质替换贴图，调整亮度、对比度和饱和度。
- **光影对比**　在不同模拟环境下查看角色，用双视图比较受光效果。环境光影仅供预览，游戏内光照由场景决定。
- **比例与手型**　调整身高、头部大小、肩宽、躯干宽度、臂长和腿长。双手按原模型指节自然弯曲，手指长度可在 40% 到 130% 之间调整。工具会尝试校正 Unity 快照中指骨与网格的缩放偏差。

## 从 Unity 到《只狼》：四步替换角色

下面以 Kipfel 为例。开始前，请确认《只狼》已安装并配置好 Mod Engine。教程使用默认的 `mods` 目录。

### 1. 解压 Kinu，安装 Unity 插件

从 [Releases](https://github.com/Itukas/Kinu/releases/latest) 下载 Windows x64 便携包，完整解压。请将 `_internal` 文件夹和 `Kinu.exe` 放在同一目录。

![解压后的文件夹，包含 Kinu.exe 和 Unity 插件](docs/guide/01-unpack.png)

用 Unity 打开角色所在的工程，双击下图中的 `Kinu-Unity-1.3.unitypackage`，在弹出的窗口中点击 **Import**。等 Unity 编译完成后，顶部的 **Tools** 菜单里就会出现 **Kinu**。

![需要导入 Unity 的 Kinu-Unity-1.3.unitypackage](docs/guide/02-package.png)

### 2. 在 Unity 中导出当前穿搭

打开角色所在的场景，确认衣服和配饰已经穿好。在左侧 **Hierarchy（层级）** 中选中角色的**根对象**，例如下图的 `Kipfel`。选中这一层才能一起导出骨架、身体和服装。

![在 Hierarchy 中选中 Kipfel 根对象](docs/guide/03-avatar.png)

点击顶部菜单 **Tools → Kinu → 导出当前角色 (.kinu)**。

![Unity 的 Tools 菜单中展开 Kinu 并选择导出当前角色](docs/guide/04-tools.png)

在列表中保留身体、头发、服装和需要的配饰，取消勾选不需要的道具。点击底部的 **导出当前穿搭 · .kinu**，选择保存位置。这里保存为 `Kipfel.kinu`。

![在导出窗口勾选要保留的部件，点击底部红框中的导出按钮](docs/guide/05-outfit.png)

### 3. 在 Kinu 中导入并调整角色

双击解压目录中的 `Kinu.exe`，点击右上角 **导入 FBX / KINU**，选择上一步保存的 `Kipfel.kinu`，点击 **打开**。

![点击导入 FBX / KINU 并选择刚导出的 Kipfel.kinu](docs/guide/06-import.png)

导入后，按住鼠标左键旋转模型，滚轮缩放，右键拖动平移，双击复位。用右侧的 **调色** 和 **比例** 调整外观，勾选 **双视图** 可以对比工作室和游戏模拟光影下的效果。

### 4. 导出 MOD，放进游戏目录

调整完成后，点击右上角 **导出 MOD**，选择输出目录。导出完成后，打开新生成的角色文件夹，找到里面的 `parts` 文件夹。

![确认角色预览效果后，点击右上角红框中的导出 MOD](docs/guide/07-export.png)

退出游戏，先备份已有的 `mods/parts`。打开 `sekiro.exe` 所在的游戏目录，把导出的 **整个 `parts` 文件夹复制到 `mods` 里面**。如果提示同名文件，确认备份后再覆盖。

```text
Sekiro/
├── sekiro.exe
└── mods/
    └── parts/
        └── *.partsbnd.dcx
```

确认部件文件直接位于 `mods/parts/` 下，避免多套一层 `mods/parts/parts/`。如果你在 Mod Engine 中自定义了 MOD 目录，请用配置的目录替换 `mods`。现在启动《只狼》就能查看角色了。
