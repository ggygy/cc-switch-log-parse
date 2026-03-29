# 日志解析脚本使用说明

## 功能说明

这个 Python 脚本用于解析 cc-switch 代理日志，主要功能包括：

1. **解析请求报文**：提取完整的请求 URL 和请求体 JSON
2. **解析响应报文**：解析 SSE 流式响应事件
3. **整合 Thinking 数据**：自动收集和拼接所有 thinking_delta 内容
4. **提取文本内容**：整合所有 text_delta 内容
5. **统计使用情况**：提取 token 使用量信息

## 安装要求

- Python 3.6 或更高版本
- 无需额外依赖（仅使用标准库）

## 使用方法

### 基本用法

```bash
python parse_log.py Untitled-1.txt
```

这将解析日志文件并输出到 `parsed_output.json`

### 指定输出文件

```bash
python parse_log.py Untitled-1.txt my_output.json
```

### 运行后查看结果

脚本会生成一个 JSON 文件，包含以下结构：

```json
[
  {
    "type": "request",
    "timestamp": "2026-03-29 14:57:58",
    "url": "https://open.bigmodel.cn/api/anthropic/v1/messages",
    "model": "glm-4.7"
  },
  {
    "type": "request_body",
    "timestamp": "2026-03-29 14:57:58",
    "body": {
      "max_tokens": 32000,
      "messages": [...],
      ...
    }
  },
  {
    "type": "response",
    "timestamp": "2026-03-29 14:57:58",
    "events": [...],
    "parsed": {
      "message_id": "msg_xxx",
      "model": "glm-4.7",
      "text_content": "完整的文本内容",
      "thinking_content": "完整的 thinking 内容",
      "usage": {
        "input_tokens": 100,
        "output_tokens": 200
      },
      "stop_reason": "end_turn"
    }
  }
]
```

## 输出说明

### parsed 对象字段

- `message_id`: 消息 ID
- `model`: 使用的模型
- `text_content`: 完整的文本响应内容（已整合）
- `thinking_content`: 完整的 thinking 内容（已整合）
- `usage`: Token 使用统计
  - `input_tokens`: 输入 token 数
  - `output_tokens`: 输出 token 数
- `stop_reason`: 停止原因

### events 数组

包含所有原始 SSE 事件，可用于详细分析。

## 示例代码

如果你想在 Python 中使用解析结果：

```python
import json

# 读取解析结果
with open('parsed_output.json', 'r', encoding='utf-8') as f:
    results = json.load(f)

# 提取所有 thinking 内容
for item in results:
    if item['type'] == 'response':
        parsed = item.get('parsed', {})
        thinking = parsed.get('thinking_content', '')
        text = parsed.get('text_content', '')

        print(f"模型: {parsed.get('model')}")
        print(f"Thinking: {thinking[:100]}...")
        print(f"文本: {text[:100]}...")
        print("-" * 80)
```

## 故障排除

### 如果遇到 Python 未找到错误

1. 确认已安装 Python：
   ```bash
   python --version
   ```

2. 如果未安装，从 [python.org](https://www.python.org/downloads/) 下载安装

3. Windows 用户也可以尝试：
   ```bash
   python3 parse_log.py Untitled-1.txt
   ```

### 如果遇到编码错误

脚本已设置为使用 UTF-8 编码，但如果仍然遇到编码问题，可以尝试：

```bash
chcp 65001  # Windows 切换到 UTF-8
python parse_log.py Untitled-1.txt
```

## 高级用法

### 直接在代码中使用

```python
from parse_log import LogParser

# 创建解析器
parser = LogParser("Untitled-1.txt")

# 解析日志
results = parser.parse_simple()

# 处理结果
for result in results:
    if result['type'] == 'response':
        print(result['parsed']['thinking_content'])
```

### 自定义处理

你可以修改 `parse_log.py` 中的 `main()` 函数来实现自定义的输出格式或处理逻辑。

## 联系方式

如有问题或建议，请提交 issue。
