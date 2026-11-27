#!/usr/bin/env python3
"""确认本周的榜单快照已经保存；如果还没有，就请求 GitHub Actions 立刻抓取，并等它完成。

为什么需要它：GitHub 的定时任务不保证准点，实际出现过晚 7 个多小时才运行的情况。
写作任务不能干等，所以改成“发现本周榜单缺失 → 主动请求抓取”。

做法：往 main 分支推送一次 data/snapshot-request.txt 的改动。工作流 weekly.yml 监听这个文件，
一有改动就立刻运行（由推送触发的运行不受定时任务延迟的影响）。榜单仍然只由 GitHub Actions 抓取，
这个脚本自己不抓榜单、不猜榜单。

用法：
    python3 scripts/ensure_snapshot.py

退出码：0 = 本周榜单已就绪；2 = Actions 抓取失败（原因见输出）；3 = 等待超时；4 = 无法推送请求。
"""
from __future__ import annotations

import subprocess
import sys
import time

import common

REQUEST_FILE = "data/snapshot-request.txt"


def _git(*args: str, check: bool = False) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", "-C", str(common.root()), *args],
        capture_output=True, text=True, timeout=180, check=check,
    )


def _remote_has(path: str) -> bool:
    return _git("cat-file", "-e", f"origin/main:{path}").returncode == 0


def _remote_failure(key: str, since: str) -> str | None:
    """请求发出之后，远程运行记录里是否出现了本期的失败记录。"""
    shown = _git("show", "origin/main:data/run-log.json")
    if shown.returncode != 0:
        return None
    try:
        import json

        entries = json.loads(shown.stdout)
    except ValueError:
        return None
    for entry in reversed(entries):
        if entry.get("issue") != key or entry.get("time_beijing", "") < since:
            continue
        if entry.get("result") in ("fetch_failed", "error"):
            return entry.get("detail") or entry.get("result")
    return None


def main(timeout: int = 480, interval: int = 15, sleep=time.sleep) -> int:
    now = common.now_beijing()
    key = common.issue_key(now)
    snap_rel = f"data/snapshots/{key}/trending.json"

    _git("fetch", "origin", "main")
    _git("merge", "--ff-only", "origin/main")
    if common.snapshot_path(key).exists():
        print(f"✓ {common.week_label(key)}（{key}）的榜单快照已经保存，无需请求。")
        return 0
    if _remote_has(snap_rel):
        print(f"✓ {key} 的榜单快照已在远程仓库，但本地无法快进合并，请先处理本地改动后再 git pull。")
        return 0

    stamp = common.fmt_bj(now)
    common.write_text(
        common.root() / REQUEST_FILE,
        f"{key} 的榜单快照缺失，于 {stamp}（北京时间）请求 GitHub Actions 立刻抓取。\n",
    )
    _git("add", REQUEST_FILE)
    commit = _git("commit", "-m", f"请求抓取 {key} 周榜（定时抓取尚未运行）")
    if commit.returncode != 0:
        print("✗ 无法提交抓取请求：", (commit.stderr or commit.stdout).strip())
        return 4
    pushed = _git("push", "origin", "HEAD:main")
    if pushed.returncode != 0:
        _git("pull", "--rebase", "origin", "main")
        if common.snapshot_path(key).exists():
            print(f"✓ 推送请求时发现 {key} 的榜单刚刚已经保存，无需再请求。")
            return 0
        pushed = _git("push", "origin", "HEAD:main")
    if pushed.returncode != 0:
        print("✗ 无法把抓取请求推送到 main：", (pushed.stderr or pushed.stdout).strip())
        return 4
    print(f"… 已请求 GitHub Actions 抓取 {key} 周榜，最多等待 {timeout} 秒。")

    waited = 0
    while waited < timeout:
        sleep(interval)
        waited += interval
        _git("fetch", "origin", "main")
        if _remote_has(snap_rel):
            _git("pull", "--rebase", "origin", "main")
            print(f"✓ {key} 的榜单快照已保存（等待约 {waited} 秒）。")
            return 0
        reason = _remote_failure(key, stamp)
        if reason:
            _git("pull", "--rebase", "origin", "main")
            print(f"✗ GitHub Actions 这次没有抓到榜单：{reason}")
            print("  不要自己猜榜单或改用别的排名；保持仓库原样，说明原因后结束。")
            return 2
    print(f"✗ 已请求抓取，但 {timeout} 秒内没有等到结果。稍后的定时任务会再试，本次先结束。")
    return 3


if __name__ == "__main__":
    sys.exit(main())
