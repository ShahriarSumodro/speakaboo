"""v6 Phase 7: the physical device is just another microphone/speaker over a WebSocket."""

import json
import uuid

import pytest
from starlette.websockets import WebSocketDisconnect

from backend.routes.device import pcm16_to_wav

PCM_1S = b"\x01\x02" * 16000  # one second of fake 16 kHz PCM16


def _login(client):
    r = client.post("/api/auth/device", json={"device_id": f"dev-{uuid.uuid4().hex[:10]}"})
    return r.json()["user_id"], r.json()["token"]


def _conversation(client, uid, token, character="rafi_roommate"):
    r = client.post(
        "/api/conversation/start",
        headers={"Authorization": f"Bearer {token}"},
        json={"user_id": uid, "character_id": character},
    )
    assert r.status_code == 200, r.text
    return r.json()["conversation_id"]


def _drain_until(ws, kind):
    seen = []
    while True:
        frame = ws.receive()
        if frame.get("bytes") is not None:
            seen.append(("bytes", frame["bytes"]))
            continue
        msg = json.loads(frame["text"])
        seen.append(("json", msg))
        if msg.get("type") == kind:
            return seen


def test_pcm_is_wrapped_as_a_valid_wav():
    import io
    import wave

    wav = pcm16_to_wav(PCM_1S)
    with wave.open(io.BytesIO(wav)) as w:
        assert (w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()) == (1, 2, 16000, 16000)


def test_push_to_talk_turn_returns_states_transcript_reply_and_audio(client):
    uid, token = _login(client)
    cid = _conversation(client, uid, token)
    with client.websocket_connect(f"/api/device/stream?token={token}&conversation_id={cid}") as ws:
        assert ws.receive_json() == {"type": "state", "state": "idle"}
        ws.send_text(json.dumps({"type": "start"}))
        assert ws.receive_json() == {"type": "state", "state": "listening"}
        ws.send_bytes(PCM_1S)
        ws.send_text(json.dumps({"type": "end"}))
        frames = _drain_until(ws, "done")
        kinds = [m["type"] if k == "json" else "audio" for k, m in frames]
        assert kinds[0] == "state" and frames[0][1]["state"] == "thinking"
        assert "transcript" in kinds and "reply" in kinds and "audio" in kinds
        assert kinds.index("reply") < kinds.index("audio")
        # a second turn works on the same socket
        assert ws.receive_json() == {"type": "state", "state": "idle"}
        ws.send_text(json.dumps({"type": "start"}))
        assert ws.receive_json()["state"] == "listening"


def test_empty_press_is_reported_not_crashed(client):
    uid, token = _login(client)
    cid = _conversation(client, uid, token)
    with client.websocket_connect(f"/api/device/stream?token={token}&conversation_id={cid}") as ws:
        ws.receive_json()
        ws.send_text(json.dumps({"type": "start"}))
        ws.receive_json()
        ws.send_text(json.dumps({"type": "end"}))
        assert ws.receive_json()["type"] == "error"
        assert ws.receive_json() == {"type": "state", "state": "idle"}


def test_bad_token_or_someone_elses_conversation_is_refused(client):
    uid, token = _login(client)
    cid = _conversation(client, uid, token)
    with pytest.raises(WebSocketDisconnect) as bad:
        with client.websocket_connect(f"/api/device/stream?token=nope&conversation_id={cid}"):
            pass
    assert bad.value.code == 4401
    _, other_token = _login(client)
    with pytest.raises(WebSocketDisconnect) as foreign:
        with client.websocket_connect(f"/api/device/stream?token={other_token}&conversation_id={cid}"):
            pass
    assert foreign.value.code == 4404
