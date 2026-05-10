import re
from typing import Optional

from loguru import logger
from openai import AsyncOpenAI
from pipecat.frames.frames import CancelFrame, EndFrame, Frame, InterimTranscriptionFrame, StartFrame, TTSSpeakFrame, TranscriptionFrame
from pipecat.processors.frame_processor import FrameDirection, FrameProcessor


class IncrementalTranslationProcessor(FrameProcessor):
    def __init__(self, *, api_key: str, model: str, system_prompt: str, tts):
        super().__init__()
        self._client = AsyncOpenAI(api_key=api_key)
        self._model = model
        self._system_prompt = system_prompt
        self._tts = tts
        self._current_hypothesis = ""
        self._committed_source = ""
        self._pending_prefix = ""
        self._translation_queue = None
        self._translation_task = None

    async def process_frame(self, frame: Frame, direction: FrameDirection):
        await super().process_frame(frame, direction)

        if isinstance(frame, StartFrame):
            await self.push_frame(frame, direction)
            await self._start_worker()
            return

        if isinstance(frame, CancelFrame):
            await self._cancel_worker()
            await self.push_frame(frame, direction)
            return

        if isinstance(frame, InterimTranscriptionFrame):
            await self._handle_interim(frame.text)
            return

        if isinstance(frame, TranscriptionFrame):
            await self._handle_final(frame.text)
            return

        if isinstance(frame, EndFrame):
            await self._flush_remaining(final_only=True)
            await self._stop_worker()

        await self.push_frame(frame, direction)

    async def _handle_interim(self, text: str):
        text = self._normalize(text)
        if not text:
            return

        stable_prefix = self._common_prefix(self._current_hypothesis, text)
        self._current_hypothesis = text

        if stable_prefix and stable_prefix.startswith(self._committed_source):
            stable_unsent = stable_prefix[len(self._committed_source) :]
            commit_text = self._select_commit_text(stable_unsent)
            if commit_text:
                await self._commit_text(commit_text, reason="stable-prefix")

    async def _handle_final(self, text: str):
        text = self._normalize(text)
        if not text:
            self._reset_segment()
            return

        self._current_hypothesis = text
        if text.startswith(self._committed_source):
            remainder = text[len(self._committed_source) :].strip()
        else:
            remainder = text

        await self._emit_buffered_text(remainder, reason="final-flush")

        self._reset_segment()

    async def _flush_remaining(self, *, final_only: bool):
        if not self._current_hypothesis:
            return

        if self._current_hypothesis.startswith(self._committed_source):
            remainder = self._current_hypothesis[len(self._committed_source) :].strip()
        else:
            remainder = self._current_hypothesis

        if final_only:
            await self._emit_buffered_text(remainder, reason="end-frame-flush")

        self._reset_segment()

    async def _commit_text(self, text: str, *, reason: str):
        text = self._normalize(text)
        if not text:
            return

        if self._committed_source:
            self._committed_source = f"{self._committed_source} {text}".strip()
        else:
            self._committed_source = text

        if self._should_defer_fragment(text):
            self._pending_prefix = f"{self._pending_prefix} {text}".strip()
            logger.info("Buffering fragment [{}]: {}", reason, self._pending_prefix)
            return

        await self._emit_buffered_text(text, reason=reason)

    async def _emit_buffered_text(self, text: str, *, reason: str):
        text = self._normalize(text)
        if self._pending_prefix:
            text = self._normalize(f"{self._pending_prefix} {text}")
            self._pending_prefix = ""

        if not text:
            return

        await self._queue_translation(text, reason=reason)

    async def _queue_translation(self, text: str, *, reason: str):
        if not self._translation_queue:
            return
        logger.info("Queueing fragment [{}]: {}", reason, text)
        await self._translation_queue.put((text, reason))

    async def _start_worker(self):
        if self._translation_queue is None:
            import asyncio

            self._translation_queue = asyncio.Queue()
        if self._translation_task is None:
            self._translation_task = self.create_task(self._translation_worker(), name="translation_worker")

    async def _stop_worker(self):
        if self._translation_queue:
            await self._translation_queue.put((None, "shutdown"))
        if self._translation_task:
            await self._translation_task
            self._translation_task = None

    async def _cancel_worker(self):
        if self._translation_task:
            await self.cancel_task(self._translation_task)
            self._translation_task = None

    async def _translation_worker(self):
        while True:
            text, reason = await self._translation_queue.get()
            if text is None:
                return

            translated = await self._translate(text)
            if not translated:
                continue

            logger.info("Translated fragment [{}]: {} -> {}", reason, text, translated)
            await self.push_frame(TTSSpeakFrame(translated))
            await self._tts.wait_until_idle()

    async def _translate(self, text: str) -> Optional[str]:
        response = await self._client.chat.completions.create(
            model=self._model,
            messages=[
                {"role": "system", "content": self._system_prompt},
                {"role": "user", "content": text},
            ],
        )
        content = response.choices[0].message.content if response.choices else ""
        return self._normalize(content or "")

    def _select_commit_text(self, text: str) -> str:
        text = text.strip()
        if not text:
            return ""

        strong_breaks = [m.end() for m in re.finditer(r"[.!?;:]", text)]
        if strong_breaks:
            return text[: strong_breaks[-1]].strip()

        soft_breaks = [m.end() for m in re.finditer(r",", text)]
        if soft_breaks and self._word_count(text[: soft_breaks[-1]]) >= 4:
            return text[: soft_breaks[-1]].strip()

        return ""

    @staticmethod
    def _should_defer_fragment(text: str) -> bool:
        return IncrementalTranslationProcessor._word_count(text) < 3 and not re.search(r"[.!?;:]$", text)

    @staticmethod
    def _word_count(text: str) -> int:
        return len([part for part in text.split(" ") if part])

    def _reset_segment(self):
        self._current_hypothesis = ""
        self._committed_source = ""
        self._pending_prefix = ""

    @staticmethod
    def _normalize(text: str) -> str:
        return " ".join(text.split())

    @staticmethod
    def _common_prefix(left: str, right: str) -> str:
        index = 0
        max_index = min(len(left), len(right))
        while index < max_index and left[index] == right[index]:
            index += 1

        prefix = left[:index]
        if index < len(left) and index < len(right):
            prefix = prefix.rsplit(" ", 1)[0] if " " in prefix else ""

        return prefix.strip()
