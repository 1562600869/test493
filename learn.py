#!/usr/bin/env python3
import argparse
import hashlib
import json
import os
import random
import sys
from datetime import datetime

DATA_FILE = os.path.expanduser("~/.learn_resources.json")
TMP_FILE = DATA_FILE + ".tmp"

VALID_TYPES = ["article", "video", "course", "book"]
VALID_PRIORITIES = ["high", "medium", "low"]
VALID_STATUSES = ["未开始", "进行中", "完成"]
MARKDOWN_ESCAPE_CHARS = ['[', ']', '(', ')', '*', '_', '`']


def load_data():
    if not os.path.exists(DATA_FILE):
        return {"resources": []}
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_data(data):
    with open(TMP_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.flush()
        os.fsync(f.fileno())
    os.replace(TMP_FILE, DATA_FILE)


def generate_id():
    timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
    random_part = hashlib.md5(str(random.random()).encode()).hexdigest()[:4]
    return timestamp + random_part


def escape_markdown_title(title):
    result = title
    for char in MARKDOWN_ESCAPE_CHARS:
        result = result.replace(char, '\\' + char)
    return result


def add_resource(args):
    data = load_data()
    resource = {
        "id": generate_id(),
        "title": args.title,
        "url": args.url,
        "type": args.type,
        "tags": [t.strip() for t in args.tags.split(",")] if args.tags else [],
        "priority": args.priority,
        "status": "未开始",
        "score": None,
        "note": None,
        "created_at": datetime.now().isoformat(),
        "updated_at": datetime.now().isoformat(),
    }
    data["resources"].append(resource)
    save_data(data)
    print(f"已添加资源 #{resource['id']}: {resource['title']}")


def list_resources(args):
    data = load_data()
    resources = data["resources"]

    if args.type:
        resources = [r for r in resources if r["type"] == args.type]
    if args.tag:
        resources = [r for r in resources if args.tag in r["tags"]]
    if args.priority:
        resources = [r for r in resources if r["priority"] == args.priority]
    if args.status:
        resources = [r for r in resources if r["status"] == args.status]

    if not resources:
        print("没有找到匹配的资源")
        return

    print(f"共找到 {len(resources)} 个资源:\n")
    for r in resources:
        tags = ", ".join(r["tags"]) if r["tags"] else "无"
        score = f"{r['score']}/10" if r["score"] is not None else "未评分"
        print(f"#{r['id']} [{r['status']}] [{r['priority']}] {r['title']}")
        print(f"  类型: {r['type']} | 标签: {tags} | 评分: {score}")
        print(f"  URL: {r['url']}")
        if r["note"]:
            print(f"  笔记: {r['note']}")
        print()


def find_resource(data, resource_id):
    return next((r for r in data["resources"] if str(r["id"]) == str(resource_id)), None)


def update_status(args):
    data = load_data()
    resource = find_resource(data, args.id)
    if not resource:
        print(f"未找到资源 #{args.id}")
        sys.exit(1)
    resource["status"] = args.status
    resource["updated_at"] = datetime.now().isoformat()
    save_data(data)
    print(f"资源 #{args.id} 状态已更新为: {args.status}")


def review_resource(args):
    data = load_data()
    resource = find_resource(data, args.id)
    if not resource:
        print(f"未找到资源 #{args.id}")
        sys.exit(1)
    if args.score is not None:
        if not (0 <= args.score <= 10):
            print("评分必须在 0-10 之间")
            sys.exit(1)
        resource["score"] = args.score
    if args.note:
        resource["note"] = args.note
    resource["updated_at"] = datetime.now().isoformat()
    save_data(data)
    print(f"资源 #{args.id} 已更新评价")


def show_stats(args):
    data = load_data()
    resources = data["resources"]

    if not resources:
        print("暂无资源数据")
        return

    print("=== 学习资源统计 ===\n")

    type_counts = {}
    for r in resources:
        type_counts[r["type"]] = type_counts.get(r["type"], 0) + 1
    print("按类型统计:")
    for t, count in sorted(type_counts.items()):
        print(f"  {t}: {count} 个")

    print()
    status_counts = {}
    for r in resources:
        status_counts[r["status"]] = status_counts.get(r["status"], 0) + 1
    print("按状态统计:")
    for s in VALID_STATUSES:
        count = status_counts.get(s, 0)
        print(f"  {s}: {count} 个")

    print()
    scored = [r["score"] for r in resources if r["score"] is not None]
    if scored:
        avg_score = sum(scored) / len(scored)
        print(f"平均评分: {avg_score:.1f}/10 (共 {len(scored)} 个已评分)")
    else:
        print("平均评分: 暂无评分")

    print(f"\n总计: {len(resources)} 个资源")


def delete_resource(args):
    data = load_data()
    resource = find_resource(data, args.id)
    if not resource:
        print(f"未找到资源 #{args.id}")
        sys.exit(1)
    data["resources"] = [r for r in data["resources"] if str(r["id"]) != str(args.id)]
    save_data(data)
    print(f"已删除资源 #{args.id}: {resource['title']}")


def export_markdown(args):
    data = load_data()
    resources = data["resources"]

    if not resources:
        print("暂无资源可导出")
        return

    output = "# 学习资源清单\n\n"
    output += f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"

    for status in VALID_STATUSES:
        status_resources = [r for r in resources if r["status"] == status]
        if not status_resources:
            continue
        output += f"## {status}\n\n"
        for r in status_resources:
            tags = ", ".join(r["tags"]) if r["tags"] else "无"
            score = f"{r['score']}/10" if r["score"] is not None else "未评分"
            escaped_title = escape_markdown_title(r["title"])
            output += f"### [{escaped_title}]({r['url']})\n\n"
            output += f"- **类型**: {r['type']}\n"
            output += f"- **优先级**: {r['priority']}\n"
            output += f"- **标签**: {tags}\n"
            output += f"- **评分**: {score}\n"
            if r["note"]:
                output += f"- **笔记**: {r['note']}\n"
            output += "\n"

    filename = args.output if args.output else "学习资源清单.md"
    with open(filename, "w", encoding="utf-8") as f:
        f.write(output)
    print(f"已导出到 {filename}")


def main():
    parser = argparse.ArgumentParser(description="学习资源管理工具")
    subparsers = parser.add_subparsers(dest="command", required=True)

    add_parser = subparsers.add_parser("add", help="添加资源")
    add_parser.add_argument("title", help="资源标题")
    add_parser.add_argument("--url", required=True, help="资源链接")
    add_parser.add_argument(
        "--type", required=True, choices=VALID_TYPES, help="资源类型"
    )
    add_parser.add_argument("--tags", help="标签，用逗号分隔")
    add_parser.add_argument(
        "--priority", default="medium", choices=VALID_PRIORITIES, help="优先级"
    )
    add_parser.set_defaults(func=add_resource)

    list_parser = subparsers.add_parser("list", help="列出资源")
    list_parser.add_argument("--type", choices=VALID_TYPES, help="按类型过滤")
    list_parser.add_argument("--tag", help="按标签过滤")
    list_parser.add_argument("--priority", choices=VALID_PRIORITIES, help="按优先级过滤")
    list_parser.add_argument("--status", choices=VALID_STATUSES, help="按状态过滤")
    list_parser.set_defaults(func=list_resources)

    status_parser = subparsers.add_parser("status", help="更新资源状态")
    status_parser.add_argument("id", help="资源ID")
    status_parser.add_argument("status", choices=VALID_STATUSES, help="新状态")
    status_parser.set_defaults(func=update_status)

    review_parser = subparsers.add_parser("review", help="评分和笔记")
    review_parser.add_argument("id", help="资源ID")
    review_parser.add_argument("--score", type=int, help="评分 0-10")
    review_parser.add_argument("--note", help="笔记")
    review_parser.set_defaults(func=review_resource)

    stats_parser = subparsers.add_parser("stats", help="统计信息")
    stats_parser.set_defaults(func=show_stats)

    delete_parser = subparsers.add_parser("delete", help="删除资源")
    delete_parser.add_argument("id", help="资源ID")
    delete_parser.set_defaults(func=delete_resource)

    export_parser = subparsers.add_parser("export", help="导出为Markdown")
    export_parser.add_argument("--output", help="输出文件名")
    export_parser.set_defaults(func=export_markdown)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
