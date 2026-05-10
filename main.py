import asyncio
from contextlib import asynccontextmanager
from pathlib import Path

import uvicorn
from fastapi import BackgroundTasks, FastAPI, HTTPException
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from loguru import logger
from pydantic import BaseModel

from pipecat.transports.network.webrtc_connection import SmallWebRTCConnection
from src.bot import ice_servers, run_bot
from src.config import get_translation_config, list_translation_configs
from src.settings import settings


class OfferRequest(BaseModel):
    sdp: str
    type: str
    config_id: str = "en-fr"
    pc_id: str | None = None
    restart_pc: bool = False


connections: dict[str, SmallWebRTCConnection] = {}
static_dir = Path(__file__).parent / "static"


@asynccontextmanager
async def lifespan(_: FastAPI):
    yield
    coroutines = [connection.disconnect() for connection in connections.values()]
    if coroutines:
        await asyncio.gather(*coroutines, return_exceptions=True)
    connections.clear()


app = FastAPI(title=settings.app_title, lifespan=lifespan)
app.mount("/client", StaticFiles(directory=static_dir, html=True), name="client")


@app.get("/", include_in_schema=False)
async def root_redirect():
    return RedirectResponse(url="/client/")


@app.get("/api/translation-configs")
async def get_translation_configs():
    return {"configs": list_translation_configs()}


@app.post("/api/offer")
async def handle_offer(request: OfferRequest, background_tasks: BackgroundTasks):
    try:
        if request.pc_id and request.pc_id in connections:
            webrtc_connection = connections[request.pc_id]
            logger.info("Reusing WebRTC connection for pc_id={}.", request.pc_id)
            await webrtc_connection.renegotiate(
                sdp=request.sdp,
                type=request.type,
                restart_pc=request.restart_pc,
            )
        else:
            config = get_translation_config(request.config_id)
            webrtc_connection = SmallWebRTCConnection(ice_servers=ice_servers)
            await webrtc_connection.initialize(sdp=request.sdp, type=request.type)

            @webrtc_connection.event_handler("closed")
            async def on_closed(connection: SmallWebRTCConnection):
                logger.info("Discarding WebRTC connection for pc_id={}", connection.pc_id)
                connections.pop(connection.pc_id, None)

            background_tasks.add_task(run_bot, webrtc_connection, config)

        answer = webrtc_connection.get_answer()
        if not answer:
            raise RuntimeError("WebRTC answer was not created")

        connections[answer["pc_id"]] = webrtc_connection
        return answer
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Failed to handle WebRTC offer")
        return {"error": str(exc), "message": "Failed to handle WebRTC offer"}


if __name__ == "__main__":
    uvicorn.run("main:app", host=settings.host, port=settings.port, reload=True)
