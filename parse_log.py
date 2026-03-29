#!/usr/bin/env python3
"""
日志解析脚本
用于解析 cc-switch 代理日志，提取请求/响应报文并整合 thinking 数据
"""

import re
import json
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Any
from datetime import datetime
from collections import defaultdict


@dataclass
class RequestLog:
    """请求日志数据结构"""
    timestamp: str
    url: str
    model: str
    body: Dict[str, Any]
    raw_body: str


@dataclass
class ThinkingBlock:
    """Thinking 数据块"""
    signature: Optional[str] = None
    content: str = ""


@dataclass
class ContentBlock:
    """内容块"""
    index: int
    block_type: str  # "text" or "thinking"
    text_content: str = ""
    thinking: ThinkingBlock = field(default_factory=ThinkingBlock)


@dataclass
class ResponseLog:
    """响应日志数据结构"""
    message_id: str
    role: str
    model: str
    content_blocks: List[ContentBlock] = field(default_factory=list)
    stop_reason: Optional[str] = None
    usage: Dict[str, int] = field(default_factory=dict)
    raw_events: List[Dict[str, Any]] = field(default_factory=list)

    def get_full_text(self) -> str:
        """获取完整的文本内容"""
        return "".join(
            block.text_content
            for block in self.content_blocks
            if block.block_type == "text"
        )

    def get_full_thinking(self) -> str:
        """获取完整的 thinking 内容"""
        thinking_contents = []
        for block in self.content_blocks:
            if block.block_type == "thinking" and block.thinking:
                thinking_contents.append(block.thinking.content)
        return "\n\n".join(thinking_contents)


@dataclass
class ParsedLog:
    """解析后的日志数据"""
    timestamp: str
    session_id: str
    provider: str
    request: RequestLog
    response: Optional[ResponseLog] = None


class LogParser:
    """日志解析器"""

    # 日志行正则表达式
    LOG_PATTERN = re.compile(
        r'\[(\d{4}-\d{2}-\d{2})\]\[(\d{2}:\d{2}:\d{2})\]\[(\w+)\]\[(.*?)\] (.*)'
    )

    def __init__(self, log_file: str):
        self.log_file = log_file
        self.sessions: Dict[str, ParsedLog] = {}

    def parse_log_line(self, line: str) -> Optional[tuple]:
        """解析单行日志"""
        match = self.LOG_PATTERN.match(line)
        if not match:
            return None
        date, time, level, module, message = match.groups()
        timestamp = f"{date} {time}"
        return timestamp, level, module, message

    def extract_json(self, text: str) -> Optional[Dict[str, Any]]:
        """从文本中提取 JSON"""
        try:
            # 尝试直接解析
            return json.loads(text)
        except json.JSONDecodeError:
            # 尝试找到 JSON 部分
            json_start = text.find('{')
            json_end = text.rfind('}') + 1
            if json_start >= 0 and json_end > json_start:
                try:
                    return json.loads(text[json_start:json_end])
                except json.JSONDecodeError:
                    pass
        return None

    def parse_request_body(self, message: str) -> Optional[Dict[str, Any]]:
        """解析请求体"""
        if "请求体内容" in message:
            # 提取字节大小后面的 JSON
            parts = message.split(":", 1)
            if len(parts) > 1:
                json_str = parts[1].strip()
                return self.extract_json(json_str)
        return None

    def parse_sse_event(self, message: str) -> Optional[Dict[str, Any]]:
        """解析 SSE 事件"""
        if "<<< SSE 事件:" in message:
            json_str = message.split("<<< SSE 事件:", 1)[1].strip()
            return self.extract_json(json_str)
        return None

    def parse_file(self) -> List[ParsedLog]:
        """解析日志文件"""
        with open(self.log_file, 'r', encoding='utf-8') as f:
            lines = f.readlines()

        current_session = None
        current_request = None
        current_response = None
        current_content_blocks: Dict[int, ContentBlock] = {}

        for line in lines:
            parsed = self.parse_log_line(line.strip())
            if not parsed:
                continue

            timestamp, level, module, message = parsed

            # 解析 Session ID
            if "Session ID:" in message:
                session_match = re.search(r'Session ID: ([a-f0-9-]+)', message)
                if session_match:
                    session_id = session_match.group(1)

            # 解析请求 URL
            if ">>> 请求 URL:" in message:
                url_match = re.search(r'https://.*?model=(\w+)', message)
                if url_match and current_session:
                    model = url_match.group(1)

            # 解析请求体
            if ">>> 请求体内容" in message:
                body = self.parse_request_body(message)
                if body and current_session:
                    current_request = RequestLog(
                        timestamp=timestamp,
                        url="",
                        model="",
                        body=body,
                        raw_body=message
                    )

            # 解析 SSE 事件
            if "<<< SSE 事件:" in message:
                event = self.parse_sse_event(message)
                if not event:
                    continue

                # 初始化响应对象
                if not current_response:
                    if event.get("type") == "message_start":
                        msg_data = event.get("message", {})
                        current_response = ResponseLog(
                            message_id=msg_data.get("id", ""),
                            role=msg_data.get("role", ""),
                            model=msg_data.get("model", ""),
                            raw_events=[event]
                        )
                    else:
                        continue
                else:
                    current_response.raw_events.append(event)

                # 处理不同类型的事件
                event_type = event.get("type")

                if event_type == "content_block_start":
                    index = event.get("index", 0)
                    content_block = event.get("content_block", {})
                    block_type = content_block.get("type", "text")

                    current_content_blocks[index] = ContentBlock(
                        index=index,
                        block_type=block_type
                    )

                    # 如果是 thinking 块，保存签名
                    if block_type == "thinking":
                        current_content_blocks[index].thinking = ThinkingBlock(
                            signature=content_block.get("signature")
                        )

                elif event_type == "content_block_delta":
                    index = event.get("index", 0)
                    delta = event.get("delta", {})

                    if index not in current_content_blocks:
                        current_content_blocks[index] = ContentBlock(
                            index=index,
                            block_type="unknown"
                        )

                    block = current_content_blocks[index]

                    # 处理文本增量
                    if "text_delta" in delta:
                        block.text_content += delta.get("text_delta", "")

                    # 处理 thinking 增量
                    elif "thinking_delta" in delta:
                        if not block.thinking:
                            block.thinking = ThinkingBlock()
                        block.thinking.content += delta.get("thinking_delta", "")

                elif event_type == "message_delta":
                    # 处理使用情况
                    if "usage" in event:
                        current_response.usage = event["usage"]
                    if "delta" in event and "stop_reason" in event["delta"]:
                        current_response.stop_reason = event["delta"]["stop_reason"]

            # 保存完整的响应
            if current_response and current_content_blocks:
                current_response.content_blocks = list(current_content_blocks.values())

        return list(self.sessions.values())

    def parse_simple(self) -> List[Dict[str, Any]]:
        """简化的解析方法，直接提取关键信息"""
        results = []

        with open(self.log_file, 'r', encoding='utf-8') as f:
            lines = f.readlines()

        current_request = None
        current_response_events = []
        in_response = False

        for line in lines:
            parsed = self.parse_log_line(line.strip())
            if not parsed:
                continue

            timestamp, level, module, message = parsed

            # 检测请求开始
            if ">>> 请求 URL:" in message:
                if current_response_events:
                    # 保存之前的响应
                    results.append({
                        "type": "response",
                        "timestamp": timestamp,
                        "events": current_response_events,
                        "parsed": self.parse_response_events(current_response_events)
                    })
                    current_response_events = []

                url_match = re.search(r'(https://[^ ]+)', message)
                model_match = re.search(r'model=(\w+)', message)

                results.append({
                    "type": "request",
                    "timestamp": timestamp,
                    "url": url_match.group(1) if url_match else "",
                    "model": model_match.group(1) if model_match else ""
                })

            # 解析请求体
            if ">>> 请求体内容" in message:
                body = self.parse_request_body(message)
                if body:
                    results.append({
                        "type": "request_body",
                        "timestamp": timestamp,
                        "body": body
                    })

            # 解析 SSE 事件
            if "<<< SSE 事件:" in message:
                event = self.parse_sse_event(message)
                if event:
                    current_response_events.append(event)

        # 保存最后一个响应
        if current_response_events:
            results.append({
                "type": "response",
                "timestamp": timestamp,
                "events": current_response_events,
                "parsed": self.parse_response_events(current_response_events)
            })

        return results

    def parse_response_events(self, events: List[Dict[str, Any]]) -> Dict[str, Any]:
        """解析响应事件序列"""
        result = {
            "message_id": "",
            "model": "",
            "text_content": "",
            "thinking_content": "",
            "usage": {},
            "stop_reason": None
        }

        current_thinking = ""
        current_text = ""
        content_blocks = {}  # index -> list of blocks (since same index can have multiple types)

        for event in events:
            event_type = event.get("type")

            if event_type == "message_start":
                msg = event.get("message", {})
                result["message_id"] = msg.get("id", "")
                result["model"] = msg.get("model", "")

            elif event_type == "content_block_start":
                index = event.get("index", 0)
                content_block = event.get("content_block", {})
                block_type = content_block.get("type", "text")

                # 一个 index 可能有多个块（text 和 thinking）
                if index not in content_blocks:
                    content_blocks[index] = []

                content_blocks[index].append({
                    "type": block_type,
                    "content": ""
                })

            elif event_type == "content_block_delta":
                index = event.get("index", 0)
                delta = event.get("delta", {})

                # 找到对应 index 的最后一个块
                if index in content_blocks and content_blocks[index]:
                    current_block = content_blocks[index][-1]

                    # delta['type'] 可能是 'thinking_delta' 或 'text_delta'
                    delta_type = delta.get("type", "")

                    if delta_type == "thinking_delta":
                        thinking_content = delta.get("thinking", "")
                        current_block["type"] = "thinking"
                        current_block["content"] += thinking_content

                    elif delta_type == "text_delta":
                        text_content = delta.get("text", "")
                        # 如果当前块是 thinking，创建一个新的 text 块
                        if current_block.get("type") == "thinking":
                            content_blocks[index].append({
                                "type": "text",
                                "content": text_content
                            })
                        else:
                            current_block["type"] = "text"
                            current_block["content"] += text_content

            elif event_type == "message_delta":
                if "usage" in event:
                    result["usage"] = event["usage"]
                if "delta" in event:
                    result["stop_reason"] = event["delta"].get("stop_reason")

        # 合并所有块的内容
        for index in sorted(content_blocks.keys()):
            for block in content_blocks[index]:
                if block["type"] == "thinking":
                    current_thinking += block["content"]
                elif block["type"] == "text":
                    current_text += block["content"]

        result["thinking_content"] = current_thinking
        result["text_content"] = current_text

        return result


def main():
    """主函数"""
    import sys

    if len(sys.argv) < 2:
        print("Usage: python parse_log.py <log_file> [output_file]")
        sys.exit(1)

    log_file = sys.argv[1]
    output_file = sys.argv[2] if len(sys.argv) > 2 else "parsed_output.json"

    print(f"正在解析日志文件: {log_file}")

    parser = LogParser(log_file)
    results = parser.parse_simple()

    # 保存结果
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    print(f"解析完成！结果已保存到: {output_file}")

    # 打印摘要
    print("\n=== 解析摘要 ===")
    request_count = sum(1 for r in results if r["type"] == "request")
    response_count = sum(1 for r in results if r["type"] == "response")

    print(f"请求数量: {request_count}")
    print(f"响应数量: {response_count}")

    # 打印 thinking 内容摘要
    print("\n=== Thinking 数据摘要 ===")
    for i, result in enumerate(results):
        if result["type"] == "response" and result.get("parsed"):
            parsed = result["parsed"]
            if parsed.get("thinking_content"):
                print(f"\n响应 #{i+1}:")
                print(f"  模型: {parsed.get('model', 'N/A')}")
                print(f"  Thinking 长度: {len(parsed['thinking_content'])} 字符")
                print(f"  Thinking 预览: {parsed['thinking_content'][:100]}...")
                print(f"  文本内容长度: {len(parsed.get('text_content', ''))} 字符")


if __name__ == "__main__":
    main()
