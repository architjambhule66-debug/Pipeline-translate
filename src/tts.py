import asyncio
import json

from pipecat.services.elevenlabs.tts import ElevenLabsTTSService


class ManagedElevenLabsTTSService(ElevenLabsTTSService):
    async def flush_audio(self):
        if not self._context_id or not self._websocket:
            return

        context_id = self._context_id
        await self._websocket.send(json.dumps({"context_id": context_id, "flush": True}))
        await self._websocket.send(json.dumps({"context_id": context_id, "close_context": True}))

    def is_busy(self) -> bool:
        contexts = getattr(self, "_contexts", {})
        return bool(getattr(self, "_started", False) or getattr(self, "_context_id", None) or contexts)

    async def wait_until_idle(self, *, poll_interval: float = 0.05, startup_timeout: float = 1.0):
        waited = 0.0
        while waited < startup_timeout and not self.is_busy():
            await asyncio.sleep(poll_interval)
            waited += poll_interval

        while self.is_busy():
            await asyncio.sleep(poll_interval)
