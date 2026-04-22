import os
import json
import subprocess
import re
import argparse
from pathlib import Path
from rich.console import Console
from rich.progress import (
    Progress,
    SpinnerColumn,
    TextColumn,
    BarColumn,
    TaskProgressColumn,
)
from rich.prompt import Prompt
from rich.panel import Panel

console = Console()


def sanitize(name):
    """清理文件名非法字符"""
    return re.sub(r'[\\/:*?"<>|]', "_", str(name)).strip()


def get_m4s(entry_dir):
    """递归寻找当前 entry 目录下的 m4s 文件"""
    for root, dirs, files in os.walk(entry_dir):
        if "video.m4s" in files and "audio.m4s" in files:
            return Path(root) / "video.m4s", Path(root) / "audio.m4s"
    return None, None


def main():
    parser = argparse.ArgumentParser(description="Bilibili 视频合并工具 (直接标题版)")
    parser.add_argument("input", help="B站原始下载目录")
    parser.add_argument("-o", "--output", help="输出根目录")
    args = parser.parse_args()

    input_root = Path(args.input).resolve()
    output_root = Path(args.output).resolve() if args.output else input_root / "outputs"
    output_root.mkdir(parents=True, exist_ok=True)

    if not input_root.exists():
        console.print(f"[bold red]错误:[/bold red] 输入路径 {input_root} 不存在！")
        return

    # 1. 扫描所有任务
    tasks = []
    with console.status("[bold cyan]正在扫描文件..."):
        for entry_path in input_root.rglob("entry.json"):
            try:
                with open(entry_path, "r", encoding="utf-8") as f:
                    data = json.load(f)

                # 直接使用标题和UP主
                owner = sanitize(data.get("owner_name", "未知UP主"))
                title = sanitize(data.get("title", "未命名视频"))

                v_m4s, a_m4s = get_m4s(entry_path.parent)
                if v_m4s and a_m4s:
                    tasks.append(
                        {"owner": owner, "title": title, "v": v_m4s, "a": a_m4s}
                    )
            except Exception as e:
                console.print(
                    f"[yellow]解析失败 {entry_path.parent.name}: {e}[/yellow]"
                )

    if not tasks:
        console.print("[bold yellow]未找到可处理的视频。[/bold yellow]")
        return

    console.print(Panel(f"共发现 [bold green]{len(tasks)}[/bold green] 个视频任务"))

    # 2. 执行合并逻辑
    global_action = None  # 用于存储“应用到全部”的选择

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
        console=console,
    ) as progress:
        main_task = progress.add_task("[cyan]正在合并...", total=len(tasks))

        for task in tasks:
            target_dir = output_root / task["owner"]
            target_dir.mkdir(parents=True, exist_ok=True)

            file_name = f"{task['title']}.mp4"
            target_path = target_dir / file_name

            # 冲突检测
            if target_path.exists() and global_action not in [
                "overwrite_all",
                "skip_all",
            ]:
                # 暂停进度条显示，进行交互
                progress.stop()
                console.print(f"\n[bold yellow]文件已存在:[/bold yellow] {target_path}")
                choice = Prompt.ask(
                    "请选择操作", choices=["o", "s", "r", "oa", "sa"], default="s"
                )
                # o: overwrite, s: skip, r: rename, oa: overwrite all, sa: skip all

                if choice == "s":
                    console.print("[grey]已跳过。[/grey]")
                    progress.start()
                    progress.advance(main_task)
                    continue
                elif choice == "sa":
                    global_action = "skip_all"
                    progress.start()
                    progress.advance(main_task)
                    continue
                elif choice == "oa":
                    global_action = "overwrite_all"
                elif choice == "r":
                    # 简单重命名逻辑：加个时间戳或后缀
                    target_path = target_dir / f"{task['title']}_副本.mp4"

                progress.start()

            # 全局跳过逻辑
            if global_action == "skip_all" and target_path.exists():
                progress.advance(main_task)
                continue

            # 开始 FFmpeg 合并
            progress.update(main_task, description=f"处理: {task['title'][:20]}...")

            cmd = [
                "ffmpeg",
                "-y",
                "-i",
                str(task["v"]),
                "-i",
                str(task["audio_m4s" if "audio_m4s" in task else "a"]),
                "-codec",
                "copy",
                str(target_path),
            ]

            subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            progress.advance(main_task)

    console.print(f"\n[bold green]✨ 处理完成！[/bold green] 请查看目录: {output_root}")


if __name__ == "__main__":
    main()
