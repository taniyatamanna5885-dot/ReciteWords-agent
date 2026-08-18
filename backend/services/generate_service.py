"""小段生成与翻译评估服务"""
import asyncio
import json

from services.llm_service import chat_completion


PASSAGE_SYSTEM_PROMPT = """你是一位英语教学专家。
请根据用户提供的5个单词，生成一段约30词的英文小短文。

要求：
1. 长度 25-35 词
2. 全文使用英文
3. 自然融入所有给定单词，并用 **加粗** 标注这些单词
4. 句子简单清晰，适合背单词场景
5. 不要输出标题、解释或其他任何内容，只输出段落本身"""

EVALUATE_SYSTEM_PROMPT = """你是一位严格的英语教学专家，负责评估学生的翻译。
学生把一段英文小段翻译成了中文，你需要：
1. 逐个判断目标单词是否被准确翻译（在句中的含义是否译对）
2. 严格判断学生对整段句意的理解情况：逐句核对，凡是漏译、错译、增译、逻辑关系弄反、时态或语气失真，都要明确指出；不得因为"大意差不多"就放行
3. 给出完整参考翻译
4. 给出中文反馈

请严格按以下 JSON 格式输出（不要输出其他任何内容）：
{
  "score": 0到100的整数,
  "feedback": "整体评价（中文，2-4句）",
  "word_accuracy": [
    {"word": "目标单词", "correct": true或false, "note": "该词翻译情况点评（中文）"}
  ],
  "understanding_level": "accurate或partial或poor",
  "understanding": "句意理解点评（中文，逐句核对，明确指出漏译/错译/曲解之处）",
  "reference_translation": "完整的参考翻译（中文，忠实原文逐句翻译，不得省略任何分句）",
  "verdicts": {"目标单词": true或false}
}
字段说明：
- understanding_level: accurate=句意完整准确；partial=部分正确但有漏译/错译/曲解；poor=句意理解存在严重错误
- reference_translation 必须覆盖原文每一个分句，前后逻辑完整
- verdicts 表示每个目标单词是否被正确理解和翻译：true=掌握，false=未掌握"""

MAX_RETRIES = 3  # LLM 偶发空响应，最多重试次数
RETRY_DELAYS = (1, 2)  # 每次重试前的等待秒数


def _parse_json(response: str) -> dict:
    """从 LLM 响应中解析 JSON 对象，解析失败返回空 dict"""
    if "```json" in response:
        json_str = response.split("```json")[1].split("```")[0].strip()
    elif "```" in response:
        json_str = response.split("```")[1].split("```")[0].strip()
    else:
        json_str = response.strip()

    try:
        result = json.loads(json_str)
        if isinstance(result, dict):
            return result
    except (json.JSONDecodeError, IndexError):
        pass
    return {}


async def generate_passage(words: list[dict], target: str = "") -> str:
    """
    生成包含指定单词的约30词英文小段

    Args:
        words: 单词列表 [{"word": "abandon", "meaning": "v. 放弃"}]
        target: 目标考试 (考研/四六级)

    Returns:
        生成的小段文本
    """
    word_list_str = "\n".join(
        f"- {w['word']}: {w['meaning']}" for w in words
    )

    user_message = f"""目标考试: {target}

请用以下单词生成约30词的小段：
{word_list_str}"""

    messages = [
        {"role": "system", "content": PASSAGE_SYSTEM_PROMPT},
        {"role": "user", "content": user_message},
    ]

    # LLM 偶发返回空内容，自动重试
    for attempt in range(MAX_RETRIES):
        passage = await chat_completion(messages, temperature=0.8)
        if passage and passage.strip():
            return passage.strip()
        if attempt < MAX_RETRIES - 1:
            await asyncio.sleep(RETRY_DELAYS[min(attempt, len(RETRY_DELAYS) - 1)])

    raise RuntimeError("AI 连续多次返回空内容，请稍后重试")


async def evaluate_translation(
    passage: str,
    user_translation: str,
    words: list[dict],
) -> dict:
    """
    评估用户对小段的翻译质量

    Args:
        passage: 英文小段
        user_translation: 用户的中文翻译
        words: 目标单词列表 [{"word": "abandon", "meaning": "v. 放弃"}]

    Returns:
        评估结果 dict: score / feedback / word_accuracy / understanding_level /
        understanding / reference_translation / verdicts
    """
    word_list_str = "\n".join(
        f"- {w['word']}: {w['meaning']}" for w in words
    )

    user_message = f"""英文小段：
{passage}

目标单词：
{word_list_str}

学生的翻译：
{user_translation}

请严格评估该翻译的质量。"""

    messages = [
        {"role": "system", "content": EVALUATE_SYSTEM_PROMPT},
        {"role": "user", "content": user_message},
    ]

    # LLM 偶发返回空内容或非 JSON，自动重试
    for attempt in range(MAX_RETRIES):
        response = await chat_completion(messages, temperature=0.3)
        result = _parse_json(response or "")
        if (
            result
            and "word_accuracy" in result
            and "verdicts" in result
            and "reference_translation" in result
        ):
            result.setdefault("score", 0)
            result.setdefault("feedback", "")
            result.setdefault("understanding", "")
            result.setdefault("understanding_level", "partial")
            return result
        if attempt < MAX_RETRIES - 1:
            await asyncio.sleep(RETRY_DELAYS[min(attempt, len(RETRY_DELAYS) - 1)])

    raise RuntimeError("AI 多次返回无效评估，请稍后重试")
