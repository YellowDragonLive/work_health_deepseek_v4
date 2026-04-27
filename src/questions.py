"""Question bank for deep introspection, organized by time period."""

import random
from datetime import datetime, time

QUESTIONS = {
    "morning": [
        {
            "id": "m1",
            "category": "目标聚焦",
            "question": "今天最重要的3件事是什么？如果只能完成1件，会是哪件？"
        },
        {
            "id": "m2",
            "category": "心态校准",
            "question": "我今天想带着什么样的心态去面对工作？"
        },
        {
            "id": "m3",
            "category": "能量管理",
            "question": "我现在的身体状态如何？需要做什么来调节到最佳状态？"
        },
        {
            "id": "m4",
            "category": "反愿景对照",
            "question": "今天有哪些行为可能会让我滑向反愿景的生活模式？我该如何避免？"
        },
        {
            "id": "m5",
            "category": "长期视角",
            "question": "站在1年后的今天回看此刻，这个早晨的选择会让我骄傲吗？"
        },
    ],
    "midday": [
        {
            "id": "d1",
            "category": "进度检查",
            "question": "上午的进度与早晨的计划对比如何？有什么需要调整的？"
        },
        {
            "id": "d2",
            "category": "深度反思",
            "question": "今天到目前为止，我是在「做事」还是在「创造价值」？"
        },
        {
            "id": "d3",
            "category": "能量检查",
            "question": "现在身体和精神的状态打分（1-10分），为什么是这个分数？"
        },
        {
            "id": "d4",
            "category": "价值观对齐",
            "question": "今天的行为有没有违背我的核心价值观？如果有，是哪一条？"
        },
        {
            "id": "d5",
            "category": "关系觉察",
            "question": "今天和谁有过互动？这些互动是滋养了我，还是消耗了我？"
        },
    ],
    "evening": [
        {
            "id": "e1",
            "category": "成就回顾",
            "question": "今天让我最有成就感的一件事是什么？"
        },
        {
            "id": "e2",
            "category": "学习复盘",
            "question": "今天我学到了什么新东西？无论是技术、人生还是关于自己。"
        },
        {
            "id": "e3",
            "category": "改进空间",
            "question": "如果今天可以重来，我会在哪个时刻做出不同的选择？"
        },
        {
            "id": "e4",
            "category": "感恩记录",
            "question": "今天有哪3件事让我感到感激？大小都可以。"
        },
        {
            "id": "e5",
            "category": "明日预演",
            "question": "明天最重要的一件事是什么？今晚做什么能让明天的自己感谢现在的我？"
        },
    ],
}


def get_current_period() -> str:
    """Determine the time period based on current time."""
    now = datetime.now().time()
    if time(5, 0) <= now < time(12, 0):
        return "morning"
    elif time(12, 0) <= now < time(18, 0):
        return "midday"
    else:
        return "evening"


def get_questions(count: int = 3, period: str = None) -> list:
    """Get a random selection of questions for the given period."""
    if period is None:
        period = get_current_period()
    pool = QUESTIONS.get(period, QUESTIONS["midday"])
    selected = random.sample(pool, min(count, len(pool)))
    return selected


def get_question_by_id(qid: str) -> dict:
    """Retrieve a specific question by its ID."""
    for period_questions in QUESTIONS.values():
        for q in period_questions:
            if q["id"] == qid:
                return q
    return {"id": "", "category": "", "question": ""}


def get_all_categories() -> set:
    """Get all unique question categories."""
    cats = set()
    for period_questions in QUESTIONS.values():
        for q in period_questions:
            cats.add(q["category"])
    return cats
