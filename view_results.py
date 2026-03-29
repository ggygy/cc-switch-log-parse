#!/usr/bin/env python3
"""
简单的日志查看器 - 快速提取 thinking 和文本内容
"""

import json
import sys


def view_parsed_output(json_file: str):
    """查看解析结果"""
    with open(json_file, 'r', encoding='utf-8') as f:
        results = json.load(f)

    print("=" * 80)
    print("日志解析结果查看器")
    print("=" * 80)

    for i, item in enumerate(results):
        if item['type'] == 'response':
            parsed = item.get('parsed', {})

            print(f"\n【响应 #{i+1}】")
            print(f"时间: {item['timestamp']}")
            print(f"模型: {parsed.get('model', 'N/A')}")
            print(f"消息ID: {parsed.get('message_id', 'N/A')}")

            # Thinking 内容
            thinking = parsed.get('thinking_content', '')
            if thinking:
                print(f"\n--- Thinking 内容 ({len(thinking)} 字符) ---")
                print(thinking[:500])
                if len(thinking) > 500:
                    print(f"... (还有 {len(thinking) - 500} 字符)")

            # 文本内容
            text = parsed.get('text_content', '')
            if text:
                print(f"\n--- 文本内容 ({len(text)} 字符) ---")
                print(text[:500])
                if len(text) > 500:
                    print(f"... (还有 {len(text) - 500} 字符)")

            # 使用统计
            usage = parsed.get('usage', {})
            if usage:
                print(f"\n--- Token 使用 ---")
                print(f"输入: {usage.get('input_tokens', 0)} tokens")
                print(f"输出: {usage.get('output_tokens', 0)} tokens")

            print("-" * 80)


def extract_thinking_only(json_file: str, output_file: str = "thinking_only.txt"):
    """只提取 thinking 内容到文本文件"""
    with open(json_file, 'r', encoding='utf-8') as f:
        results = json.load(f)

    with open(output_file, 'w', encoding='utf-8') as f:
        for i, item in enumerate(results):
            if item['type'] == 'response':
                parsed = item.get('parsed', {})
                thinking = parsed.get('thinking_content', '')

                if thinking:
                    f.write(f"=== 响应 #{i+1} ===\n")
                    f.write(f"时间: {item['timestamp']}\n")
                    f.write(f"模型: {parsed.get('model', 'N/A')}\n")
                    f.write(f"\n{thinking}\n")
                    f.write("\n" + "=" * 80 + "\n\n")

    print(f"Thinking 内容已导出到: {output_file}")


def extract_text_only(json_file: str, output_file: str = "text_only.txt"):
    """只提取文本内容到文本文件"""
    with open(json_file, 'r', encoding='utf-8') as f:
        results = json.load(f)

    with open(output_file, 'w', encoding='utf-8') as f:
        for i, item in enumerate(results):
            if item['type'] == 'response':
                parsed = item.get('parsed', {})
                text = parsed.get('text_content', '')

                if text:
                    f.write(f"=== 响应 #{i+1} ===\n")
                    f.write(f"时间: {item['timestamp']}\n")
                    f.write(f"模型: {parsed.get('model', 'N/A')}\n")
                    f.write(f"\n{text}\n")
                    f.write("\n" + "=" * 80 + "\n\n")

    print(f"文本内容已导出到: {output_file}")


def main():
    """主函数"""
    if len(sys.argv) < 2:
        print("用法:")
        print("  查看解析结果: python view_results.py <parsed_output.json>")
        print("  只导出 thinking: python view_results.py <parsed_output.json> --thinking")
        print("  只导出文本: python view_results.py <parsed_output.json> --text")
        sys.exit(1)

    json_file = sys.argv[1]

    if len(sys.argv) > 2:
        option = sys.argv[2]
        if option == "--thinking":
            extract_thinking_only(json_file)
        elif option == "--text":
            extract_text_only(json_file)
        else:
            print(f"未知选项: {option}")
            sys.exit(1)
    else:
        view_parsed_output(json_file)


if __name__ == "__main__":
    main()
