"""Keep README model-status tables in sync with the catalog."""

import argparse
from pathlib import Path

from release import ROOT, catalog

START, END = "<!-- model-tables:start -->", "<!-- model-tables:end -->"


def tables(data):
    lines = [START, "", "### 已适配", "", "| 型号 | 使用说明 | 固件配置 | 验证状态 |", "| --- | --- | --- | --- |"]
    for model in data["models"]:
        if model["status"] == "adapted":
            configs = " / ".join(f'[{"旧接线 " if p.get("legacy_wiring") else ""}{p["baud_rate"]} baud]({p["config"]})' for p in model["profiles"])
            hardware = "实机通过" if model["hardware_verified"] else "实机待验证"
            lines.append(f'| {model["name"]} | [接线与功能]({model["guide"]}) | {configs} | 编译与发布链路测试；{hardware} |')
    lines += ["", "### 计划适配（官方组件优先）", "", "| 型号 | 官方文档 | 计划 |", "| --- | --- | --- |"]
    for model in data["models"]:
        if model["status"] == "planned":
            lines.append(f'| {model["name"]} | [组件说明]({model["documentation"]}) | {model["reason"]} |')
    if not any(m["status"] == "planned" for m in data["models"]):
        lines.append("| 暂无待适配型号 | — | 本批次计划型号已完成软件适配，后续优先扩展官方组件支持的型号 |")
    lines += ["", "### 无法适配", "", "| 型号 | 原因与证据 |", "| --- | --- |"]
    unsupported = [m for m in data["models"] if m["status"] == "unsupported"]
    if not unsupported:
        lines.append("| 暂无已确认无法适配的型号 | 未测试不等于无法适配；仅有明确协议、硬件或资源限制证据时才归入此表 |")
    for model in unsupported:
        lines.append(f'| {model["name"]} | {model["reason"]}（[依据]({model["documentation"]})） |')
    return "\n".join([*lines, "", END])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    path = ROOT / "README.md"
    before = path.read_text(encoding="utf-8")
    prefix, remaining = before.split(START, 1)
    _, suffix = remaining.split(END, 1)
    after = prefix + tables(catalog()) + suffix
    if args.check:
        if before != after:
            raise SystemExit("README tables are stale; run python scripts/readme_tables.py")
    else:
        path.write_text(after, encoding="utf-8")


if __name__ == "__main__":
    main()
