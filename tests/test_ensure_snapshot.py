#!/usr/bin/env python3
"""ensure_snapshot.py 的测试：用本机临时仓库模拟 GitHub，不访问网络。"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))

import common  # noqa: E402
import ensure_snapshot  # noqa: E402

KEY = "2026-W49"
SNAP = f"data/snapshots/{KEY}/trending.json"
GIT_ENV = {
    "GIT_AUTHOR_NAME": "tester", "GIT_AUTHOR_EMAIL": "tester@example.invalid",
    "GIT_COMMITTER_NAME": "tester", "GIT_COMMITTER_EMAIL": "tester@example.invalid",
}


def git(cwd, *args):
    return subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True, check=True)


class EnsureSnapshotTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="gts-ensure-"))
        self._env = {k: os.environ.get(k) for k in list(GIT_ENV) + ["GTS_ROOT", "GTS_NOW"]}
        os.environ.update(GIT_ENV)
        self.origin = self.tmp / "origin.git"
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(self.origin)], check=True)
        self.work = self.clone("work")
        (self.work / "README.md").write_text("x\n", encoding="utf-8")
        (self.work / "data").mkdir()
        (self.work / "data" / "run-log.json").write_text("[]\n", encoding="utf-8")
        git(self.work, "add", "-A")
        git(self.work, "commit", "-q", "-m", "init")
        git(self.work, "push", "-q", "origin", "HEAD:main")
        os.environ["GTS_ROOT"] = str(self.work)
        os.environ["GTS_NOW"] = "2026-11-30T10:10:00+08:00"   # 周一上午，属于 2026-W49

    def tearDown(self):
        for k, v in self._env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        shutil.rmtree(self.tmp, ignore_errors=True)

    def clone(self, name):
        path = self.tmp / name
        subprocess.run(["git", "clone", "-q", str(self.origin), str(path)], check=True,
                       capture_output=True)
        try:
            git(path, "checkout", "-q", "-B", "main")
        except subprocess.CalledProcessError:
            pass
        return path

    def origin_log(self):
        return git(self.origin, "log", "--format=%s", "main").stdout.splitlines()

    def actions_pushes(self, files: dict):
        """模拟 GitHub Actions：在另一份克隆里提交文件并推送。"""
        robot = self.tmp / "robot"
        if robot.exists():
            shutil.rmtree(robot)
        robot = self.clone("robot")
        for rel, text in files.items():
            target = robot / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding="utf-8")
        git(robot, "add", "-A")
        git(robot, "commit", "-q", "-m", "actions result")
        git(robot, "push", "-q", "origin", "HEAD:main")

    def test_existing_snapshot_needs_no_request(self):
        self.actions_pushes({SNAP: "{}\n"})
        before = self.origin_log()
        self.assertEqual(ensure_snapshot.main(timeout=2, interval=1, sleep=lambda s: None), 0)
        self.assertEqual(self.origin_log(), before)            # 没有多推任何东西
        self.assertTrue((self.work / SNAP).exists())

    def test_missing_snapshot_is_requested_and_picked_up(self):
        calls = []

        def fake_sleep(_):
            if not calls:                                      # 第一次等待期间，Actions 完成了抓取
                self.assertTrue(any("请求抓取 2026-W49" in line for line in self.origin_log()))
                self.actions_pushes({SNAP: "{}\n"})
            calls.append(1)

        self.assertEqual(ensure_snapshot.main(timeout=30, interval=1, sleep=fake_sleep), 0)
        self.assertTrue((self.work / SNAP).exists())
        request = (self.work / ensure_snapshot.REQUEST_FILE).read_text(encoding="utf-8")
        self.assertIn(KEY, request)

    def test_reports_failure_recorded_by_actions(self):
        def fake_sleep(_):
            log = [{"time_beijing": "2026-11-30 10:11", "issue": KEY, "result": "fetch_failed",
                    "detail": "榜单抓取失败，已重试 4 次。"}]
            self.actions_pushes({"data/run-log.json": json.dumps(log, ensure_ascii=False)})

        self.assertEqual(ensure_snapshot.main(timeout=30, interval=1, sleep=fake_sleep), 2)
        self.assertFalse((self.work / SNAP).exists())

    def test_times_out_without_inventing_anything(self):
        self.assertEqual(ensure_snapshot.main(timeout=2, interval=1, sleep=lambda s: None), 3)
        self.assertFalse((self.work / SNAP).exists())
        self.assertFalse((self.work / "weekly").exists())


if __name__ == "__main__":
    unittest.main()
