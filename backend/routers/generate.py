"""AI 小段生成/翻译评估 API"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from services.generate_service import generate_passage, evaluate_translation

router = APIRouter(prefix="/api/generate", tags=["generate"])


class WordItem(BaseModel):
    """单词信息"""
    word: str
    meaning: str = ""


class GeneratePassageRequest(BaseModel):
    """生成小段请求"""
    words: list[WordItem]
    target: str = ""


class EvaluateRequest(BaseModel):
    """翻译评估请求"""
    passage: str
    user_translation: str
    words: list[WordItem]


@router.post("/passage")
async def api_generate_passage(req: GeneratePassageRequest):
    """基于一组单词（约5个）生成约30词英文小段"""
    if not req.words:
        raise HTTPException(status_code=400, detail="单词列表为空")

    words_data = [{"word": w.word, "meaning": w.meaning} for w in req.words]
    try:
        passage = await generate_passage(words_data, req.target)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"小段生成失败: {str(e)}")

    return {"passage": passage}


@router.post("/evaluate")
async def api_evaluate_translation(req: EvaluateRequest):
    """评估用户对小段的翻译，返回反馈与单词掌握判定"""
    if not req.user_translation or not req.user_translation.strip():
        raise HTTPException(status_code=400, detail="请先输入你的翻译")

    words_data = [{"word": w.word, "meaning": w.meaning} for w in req.words]
    try:
        result = await evaluate_translation(
            req.passage, req.user_translation.strip(), words_data
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"翻译评估失败: {str(e)}")

    return result
