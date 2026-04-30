# bili-merge

一个基于 Python + FFmpeg 的命令行小工具，用于把 **B站客户端缓存** 下的 `video.m4s` 与 `audio.m4s` 批量合并为可直接播放的 `mp4` 文件，并按 UP 主自动归档整理。

带有彩色终端界面（基于 [rich](https://github.com/Textualize/rich)）、进度条以及文件冲突的交互式处理（覆盖 / 跳过 / 重命名 / 全部覆盖 / 全部跳过）。

---

## ✨ 功能特性

- **递归扫描**：自动从指定目录下递归查找所有 `entry.json` 缓存条目，无需手动定位文件。
- **元信息识别**：从 `entry.json` 中读取视频 `title` 与 UP 主 `owner_name`，作为输出文件名与目录名。
- **按 UP 主归档**：输出目录结构为 `输出根目录/UP主名/视频标题.mp4`。
- **文件名清洗**：自动替换 `\ / : * ? " < > |` 等非法字符，避免写入失败。
- **零重编码合并**：使用 `ffmpeg -codec copy`，纯封装合并，速度快、画质零损失。
- **冲突处理**：当目标文件已存在时，可单次或全局选择 **覆盖 / 跳过 / 重命名**。
- **美观进度条**：使用 rich 渲染任务进度与状态信息。

---

## 📦 环境要求

- Python `>= 3.12`
- [FFmpeg](https://ffmpeg.org/)（必须可在命令行通过 `ffmpeg` 直接调用）
- 依赖：[`rich >= 15.0.0`](https://pypi.org/project/rich/)

> 推荐使用 [uv](https://github.com/astral-sh/uv) 管理依赖，仓库已附带 `uv.lock`。

---

## 🚀 安装

### 方式一：使用 uv（推荐）

```bash
git clone <this-repo> bili-merge
cd bili-merge
uv sync
```

### 方式二：使用 pip

```bash
git clone <this-repo> bili-merge
cd bili-merge
python -m venv .venv
source .venv/bin/activate    # Windows: .venv\Scripts\activate
pip install "rich>=15.0.0"
```

确保 `ffmpeg` 已安装并加入 `PATH`：

```bash
ffmpeg -version
```

---

## 🔧 使用方法

```bash
# 使用 uv
uv run main.py <B站下载根目录> [-o <输出目录>]

# 或激活虚拟环境后
python main.py <B站下载根目录> [-o <输出目录>]
```

### 参数说明

| 参数             | 必填 | 说明                                                                |
| ---------------- | ---- | ------------------------------------------------------------------- |
| `input`          | 是   | B 站客户端缓存的根目录（例如 Android 端导出的 `download` 文件夹）。 |
| `-o`, `--output` | 否   | 合并后视频的输出根目录，默认为 `<input>/outputs`。                  |

### 示例

```bash
# 默认输出到 ./bili_cache/outputs
uv run main.py ./bili_cache

# 指定输出目录
uv run main.py ./bili_cache -o ~/Videos/Bilibili
```

输出目录结构示例：

```
outputs/
├── 某UP主A/
│   ├── 视频标题1.mp4
│   └── 视频标题2.mp4
└── 某UP主B/
    └── 另一个视频.mp4
```

---

## ⚙️ 工作流程

1. 从 `input` 根目录递归查找所有 `entry.json`，解析出 `title` 与 `owner_name`。
2. 在每个 `entry.json` 同级或子目录中查找配套的 `video.m4s` 与 `audio.m4s`。
3. 列出全部待处理任务并展示总数。
4. 逐一调用：

   ```
   ffmpeg -y -i video.m4s -i audio.m4s -codec copy <UP主>/<标题>.mp4
   ```

5. 若目标文件已存在，进入交互式处理流程。

---

## 🖱️ 冲突处理选项

当输出文件已存在时，会出现交互提示，可输入以下字母：

| 输入 | 含义                         |
| ---- | ---------------------------- |
| `o`  | 覆盖当前文件（overwrite）    |
| `s`  | 跳过当前文件（skip，默认）   |
| `r`  | 重命名为 `<标题>_副本.mp4`   |
| `oa` | 全部覆盖（overwrite all）    |
| `sa` | 全部跳过（skip all）         |

---

## 📁 输入目录约定

适配 B 站客户端常见的缓存结构，每个视频会有形如下方的目录：

```
<某BV号或缓存ID>/
├── entry.json          # 包含 title / owner_name 等元信息
└── <清晰度子目录>/
    ├── video.m4s
    └── audio.m4s
```

只要在 `input` 目录下能递归找到 `entry.json` 并在其后代目录中找到 `video.m4s` + `audio.m4s`，就会被识别为一个有效任务。

---

## ⚠️ 注意事项

- 工具**不会**修改或删除原始 `m4s` 文件，仅做读取与封装。
- 重命名（`r`）目前为简单策略：固定追加 `_副本` 后缀，多次重命名同一文件会再次冲突。
- 解析失败的条目（损坏的 `entry.json` 等）会以黄色警告输出并跳过，不会中断整个批处理。
- FFmpeg 的标准输出与错误输出被丢弃（`DEVNULL`）以保持终端整洁；如需排查合并失败，可临时去掉 `subprocess.run` 中的 `stdout` / `stderr` 参数查看详细日志。

---

## 📝 许可证

本项目用于个人学习与本地缓存整理，使用前请确认遵循 B 站用户协议及相关法律法规。
