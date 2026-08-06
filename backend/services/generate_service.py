"""文章与题目生成服务"""
import asyncio
import json

from services.llm_service import chat_completion


ARTICLE_SYSTEM_PROMPT = """你是一位英语教学专家，擅长编写英语阅读理解文章。
请根据用户提供的单词列表，生成一篇英文短文。

要求：
1. 文章长度 400-500 词
2. 全文必须使用英文
3. 自然融入所有给定单词，使用 **加粗** 标注这些单词
4. 文章难度匹配目标考试水平
5. 主题贴近考试常见话题（社会、科技、教育、环境、经济等）
6. 文章结构完整，有引入、展开、总结
7. 在文章末尾列出所有加粗单词的中文释义

请只输出文章内容，不要输出其他解释。"""

QUESTIONS_SYSTEM_PROMPT = """你是一位英语考试出题专家。
请根据给定的英文文章，生成英语阅读理解题目。

要求：
1. 生成 3 道选择题（每题 4 个选项 A/B/C/D）和 1 道简答题
2. 题目考察对文章主旨、细节、词汇含义的理解
3. 题目、选项、解析、参考答案一律使用英文，禁止出现中文
4. 选择题需标注正确答案
5. 简答题需提供参考答案
6. 每道题附带简短解析

请严格按以下 JSON 格式输出（不要输出其他内容）：
```json
[
  {
    "type": "choice",
    "question": "According to the passage, ...",
    "options": {"A": "...", "B": "...", "C": "...", "D": "..."},
    "answer": "A",
    "explanation": "..."
  },
  {
    "type": "short_answer",
    "question": "...",
    "answer": "...",
    "explanation": "..."
  }
]
```"""

MAX_RETRIES = 3  # LLM 偶发空响应，最多重试次数
RETRY_DELAYS = (1, 2)  # 每次重试前的等待秒数


async def generate_article(words: list[dict], target: str) -> str:
    """
    生成包含指定单词的英文文章

    Args:
        words: 单词列表 [{"word": "abandon", "meaning": "v. 放弃"}]
        target: 目标考试 (考研/四六级)

    Returns:
        生成的文章文本
    """
    word_list_str = "\n".join(
        f"- {w['word']}: {w['meaning']}" for w in words
    )

    user_message = f"""目标考试: {target}

请融入以下单词生成文章：
{word_list_str}"""

    messages = [
        {"role": "system", "content": ARTICLE_SYSTEM_PROMPT},
        {"role": "user", "content": user_message},
    ]

    # LLM 偶发返回空内容，自动重试
    for attempt in range(MAX_RETRIES):
        article = await chat_completion(messages, temperature=0.8)
        if article and article.strip():
            return article.strip()
        if attempt < MAX_RETRIES - 1:
            await asyncio.sleep(RETRY_DELAYS[min(attempt, len(RETRY_DELAYS) - 1)])

    raise RuntimeError("AI 连续多次返回空内容，请稍后重试")


async def generate_questions(article: str, target: str) -> list[dict]:
    """
    基于文章生成阅读理解题目

    Args:
        article: 英文文章内容
        target: 目标考试

    Returns:
        题目列表
    """
    user_message = f"""目标考试: {target}

文章内容：
{article}

请根据以上文章生成题目。"""

    messages = [
        {"role": "system", "content": QUESTIONS_SYSTEM_PROMPT},
        {"role": "user", "content": user_message},
    ]

    # LLM 偶发返回空内容或非 JSON，自动重试
    for attempt in range(MAX_RETRIES):
        response = await chat_completion(messages, temperature=0.5)
        questions = _parse_questions(response or "")
        if questions:
            return questions
        if attempt < MAX_RETRIES - 1:
            await asyncio.sleep(RETRY_DELAYS[min(attempt, len(RETRY_DELAYS) - 1)])

    raise RuntimeError("AI 多次返回无效内容，请稍后重试")


def _parse_questions(response: str) -> list[dict]:
    """从 LLM 响应中解析 JSON 题目列表，解析失败返回空列表"""
    # 尝试提取 JSON 块
    if "```json" in response:
        json_str = response.split("```json")[1].split("```")[0].strip()
    elif "```" in response:
        json_str = response.split("```")[1].split("```")[0].strip()
    else:
        json_str = response.strip()

    try:
        questions = json.loads(json_str)
        if isinstance(questions, list) and questions:
            return questions
    except (json.JSONDecodeError, IndexError):
        pass
    return []
