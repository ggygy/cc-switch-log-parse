#!/usr/bin/env python3
"""
验证解析结果的简单脚本
"""

import json
import sys

def validate_json(json_file: str):
    """验证 JSON 文件内容"""
    with open(json_file, 'r', encoding='utf-8') as f:
        data = json.load(f)

    print(f"[OK] JSON file format is correct")
    print(f"[Total] {len(data)} records")

    # 统计类型
    types = {}
    for item in data:
        t = item.get('type', 'unknown')
        types[t] = types.get(t, 0) + 1

    print(f"\n[Record Types]:")
    for t, count in types.items():
        print(f"  - {t}: {count}")

    # 查找响应记录
    responses = [item for item in data if item.get('type') == 'response']
    print(f"\n[Responses]: {len(responses)}")

    for i, resp in enumerate(responses):
        parsed = resp.get('parsed', {})
        print(f"\n--- Response #{i+1} ---")
        print(f"模型: {parsed.get('model', 'N/A')}")
        print(f"消息ID: {parsed.get('message_id', 'N/A')}")

        thinking = parsed.get('thinking_content', '')
        text = parsed.get('text_content', '')

        print(f"Thinking 长度: {len(thinking)} 字符")
        print(f"文本长度: {len(text)} 字符")

        if thinking:
            print(f"Thinking 预览: {thinking[:100]}...")
        if text:
            print(f"文本预览: {text[:100]}...")

        usage = parsed.get('usage', {})
        if usage:
            print(f"Token 使用: 输入={usage.get('input_tokens', 0)}, 输出={usage.get('output_tokens', 0)}")

if __name__ == "__main__":
    json_file = sys.argv[1] if len(sys.argv) > 1 else "output.json"
    validate_json(json_file)
