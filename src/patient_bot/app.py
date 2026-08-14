from __future__ import annotations

import asyncio
import json
import logging
import ssl
from contextlib import suppress
from urllib.parse import urlencode

import certifi
import websockets
from fastapi import FastAPI, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import Response
from twilio.rest import Client
from twilio.twiml.voice_response import Connect, Stream, VoiceResponse

from .prompts import patient_instructions
from .scenarios import SCENARIOS, get_scenario
from .settings import Settings, get_settings
from .transcripts import TranscriptWriter

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)
app = FastAPI(title="Patient Voice Simulator")


def twilio_client(settings: Settings) -> Client:
    return Client(settings.twilio_account_sid, settings.twilio_auth_token)


def stream_url(settings: Settings) -> str:
    base_url = str(settings.public_base_url).rstrip("/")
    return base_url.replace("https://", "wss://").replace("http://", "ws://") + "/media-stream"


@app.get("/healthz")
async def healthz() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/scenarios")
async def list_scenarios() -> list[dict[str, str]]:
    return [{"id": item.id, "title": item.title, "goal": item.goal} for item in SCENARIOS.values()]


@app.post("/calls/{scenario_id}")
async def start_call(scenario_id: str) -> dict[str, str]:
    settings = get_settings()
    try:
        get_scenario(scenario_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    # No request parameter controls the destination: this is an intentional guardrail.
    twiml_url = f"{str(settings.public_base_url).rstrip('/')}/twiml?{urlencode({'scenario_id': scenario_id})}"
    call = twilio_client(settings).calls.create(
        to=settings.assessment_number,
        from_=settings.twilio_phone_number,
        url=twiml_url,
        method="POST",
        record=True,
        recording_channels="dual",
    )
    logger.info("Started %s for scenario %s", call.sid, scenario_id)
    return {"call_sid": call.sid, "scenario_id": scenario_id, "status": call.status}


@app.post("/twiml")
async def twiml(request: Request) -> Response:
    scenario_id = request.query_params.get("scenario_id", "")
    get_scenario(scenario_id)  # Fail closed for unknown scenarios.
    settings = get_settings()
    response = VoiceResponse()
    connect = Connect()
    stream = Stream(url=stream_url(settings))
    stream.parameter(name="scenario_id", value=scenario_id)
    connect.append(stream)
    response.append(connect)
    return Response(content=str(response), media_type="application/xml")


@app.websocket("/media-stream")
async def media_stream(twilio_ws: WebSocket) -> None:
    await twilio_ws.accept()
    settings = get_settings()
    stream_sid: str | None = None
    transcript: TranscriptWriter | None = None
    openai_ws = None
    max_call_task: asyncio.Task[None] | None = None

    async def hang_up_after_limit(call_sid: str) -> None:
        await asyncio.sleep(settings.max_call_seconds)
        logger.warning("Maximum duration reached for %s; ending call", call_sid)
        await asyncio.to_thread(twilio_client(settings).calls(call_sid).update, status="completed")

    try:
        while True:
            raw_message = await twilio_ws.receive_text()
            message = json.loads(raw_message)
            event = message.get("event")

            if event == "start":
                start = message["start"]
                stream_sid = start["streamSid"]
                call_sid = start["callSid"]
                scenario_id = start.get("customParameters", {}).get("scenario_id", "")
                scenario = get_scenario(scenario_id)
                transcript = TranscriptWriter(call_sid, scenario_id)
                max_call_task = asyncio.create_task(hang_up_after_limit(call_sid))
                openai_ws = await websockets.connect(
                    f"wss://api.openai.com/v1/realtime?model={settings.openai_realtime_model}",
                    additional_headers={"Authorization": f"Bearer {settings.openai_api_key}"},
                    ssl=ssl.create_default_context(cafile=certifi.where()),
                )
                await openai_ws.send(
                    json.dumps(
                        {
                            "type": "session.update",
                            "session": {
                                "type": "realtime",
                                "instructions": patient_instructions(scenario),
                                "audio": {
                                    "input": {
                                        "format": {"type": "audio/pcmu"},
                                        "transcription": {"model": "gpt-4o-mini-transcribe"},
                                        "turn_detection": {"type": "server_vad", "create_response": True},
                                    },
                                    "output": {"format": {"type": "audio/pcmu"}, "voice": "marin"},
                                },
                            },
                        }
                    )
                )
                asyncio.create_task(relay_openai_to_twilio(openai_ws, twilio_ws, stream_sid, transcript))
                logger.info("Connected stream %s to OpenAI for %s", stream_sid, scenario_id)
            elif event == "media" and openai_ws is not None:
                await openai_ws.send(json.dumps({"type": "input_audio_buffer.append", "audio": message["media"]["payload"]}))
            elif event == "stop":
                return
    except (WebSocketDisconnect, RuntimeError):
        return
    finally:
        if max_call_task:
            max_call_task.cancel()
            with suppress(asyncio.CancelledError):
                await max_call_task
        if transcript:
            path = transcript.save()
            logger.info("Saved transcript to %s", path)
        if openai_ws:
            await openai_ws.close()


async def relay_openai_to_twilio(openai_ws, twilio_ws: WebSocket, stream_sid: str, transcript: TranscriptWriter) -> None:
    """Forward audio plus preserve both speakers' asynchronous transcripts."""
    try:
        async for raw_message in openai_ws:
            event = json.loads(raw_message)
            event_type = event.get("type")
            if event_type in {"response.output_audio.delta", "response.audio.delta"}:
                await twilio_ws.send_json({"event": "media", "streamSid": stream_sid, "media": {"payload": event["delta"]}})
            elif event_type == "input_audio_buffer.speech_started":
                await twilio_ws.send_json({"event": "clear", "streamSid": stream_sid})
            elif event_type == "conversation.item.input_audio_transcription.completed":
                transcript.add("practice_agent", event.get("transcript", ""))
            elif event_type in {"response.output_audio_transcript.done", "response.audio_transcript.done"}:
                transcript.add("patient_bot", event.get("transcript", ""))
            elif event_type == "error":
                logger.error("OpenAI Realtime error: %s", event)
    except Exception:  # The Twilio socket normally closes first at call end.
        logger.exception("Realtime relay stopped")
