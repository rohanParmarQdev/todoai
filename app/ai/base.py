from abc import ABC, abstractmethod
from typing import List

from app.schemas.task import AIExtractedTask


class BaseTaskExtractor(ABC):
    """
    Interface contract between engineering pipeline and AI team.

    Engineering builds the pipeline around this interface.
    AI team implements TaskExtractor in extractor.py.
    No other file changes when the AI team delivers their implementation.
    """

    @abstractmethod
    async def extract_tasks(self, text: str) -> List[AIExtractedTask]:
        """
        Given raw conversation text, extract actionable tasks.

        Args:
            text: Normalized text from any channel (Slack, Gmail, verbal)

        Returns:
            List of AIExtractedTask. Empty list if no tasks found.
            Must never raise — catch internal errors and return [].
        """
        ...
