"""
STUB IMPLEMENTATION — AI team replaces the body of extract_tasks().

The pipeline will still run correctly with this stub:
  - Messages are stored
  - Pipeline executes
  - Tasks table remains empty until real extractor is plugged in
  - All historical messages can be reprocessed once real model is ready

AI team contract:
  Input:  str  — normalized conversation text
  Output: List[AIExtractedTask] — see app/schemas/task.py for the schema
"""

from typing import List

from app.ai.base import BaseTaskExtractor
from app.schemas.task import AIExtractedTask
from app.utils.logger import setup_logging

logger = setup_logging("ai.extractor")


class TaskExtractor(BaseTaskExtractor):
    async def extract_tasks(self, text: str) -> List[AIExtractedTask]:
        # ── AI TEAM: replace this body ──────────────────────────────────────
        logger.warning(
            "Stub TaskExtractor active — returning [] until AI team delivers model"
        )
        logger.debug("Input text preview: %.100s", text)
        return []
        # ────────────────────────────────────────────────────────────────────
