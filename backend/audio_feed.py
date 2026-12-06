"""
Camera microphone feed.

Serves the IP camera's audio to the dashboard on demand: raw G.711 A-law,
8000 Hz mono, 800-byte (100 ms) binary WebSocket frames on /ws/audio.

One ffmpeg process serves every listener: the first client starts it, the
last one leaving kills it. Nothing runs while nobody listens.

Security: the RTSP URL carries the camera password. It is never logged, and
no exception that could embed it is allowed to reach a log or the client.
"""
import asyncio
import json
import shutil
import subprocess
import threading
from typing import List, Optional

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from log_colors import log

router = APIRouter()

AUDIO_PATH = "/ws/audio"
FRAME_BYTES = 800                      # 100 ms of 8 kHz G.711 A-law
QUEUE_FRAMES = 10                      # about 1 s per client
RESTART_DELAY_S = 2.0
RTSP_TIMEOUT_US = 5000000              # 5 s socket I/O timeout
READ_CHUNK = 4096

_TIMEOUT_ARGS: Optional[List[str]] = None
_timeout_args_lock = threading.Lock()


class AudioFeedError(Exception):
    """Fatal, client-facing error with a safe English message."""


def _rtsp_timeout_args() -> List[str]:
    """
    Return the RTSP socket timeout option if this ffmpeg supports it.

    Older builds used -stimeout; some may have neither, and an unknown option
    would make ffmpeg exit at once. Probed once, without ever holding the URL.
    """
    global _TIMEOUT_ARGS
    with _timeout_args_lock:
        if _TIMEOUT_ARGS is None:
            args: List[str] = []
            try:
                result = subprocess.run(
                    ["ffmpeg", "-hide_banner", "-h", "demuxer=rtsp"],
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.DEVNULL,
                    timeout=5,
                    check=False,
                )
                text = (result.stdout or b"").decode("ascii", "replace")
                if "-timeout " in text or "-timeout  " in text:
                    args = ["-timeout", str(RTSP_TIMEOUT_US)]
            except Exception:
                args = []
            _TIMEOUT_ARGS = args
        return list(_TIMEOUT_ARGS)


def _build_command(url: str) -> List[str]:
    """ffmpeg command for the audio-only A-law stream."""
    return [
        "ffmpeg", "-v", "quiet", "-rtsp_transport", "tcp",
        *_rtsp_timeout_args(),
        "-i", url,
        "-vn", "-c:a", "copy", "-f", "alaw", "-flush_packets", "1",
        "pipe:1",
    ]


def _deliver_all(queues: List[asyncio.Queue], data: bytes) -> None:
    """Runs on the event loop: bounded queues, the oldest frame is dropped."""
    for queue in queues:
        try:
            queue.put_nowait(data)
            continue
        except asyncio.QueueFull:
            pass
        try:
            queue.get_nowait()
        except asyncio.QueueEmpty:
            pass
        try:
            queue.put_nowait(data)
        except asyncio.QueueFull:
            pass


class _AudioFeed:
    """Owns the single ffmpeg process and the listener queues."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._proc: Optional[subprocess.Popen] = None
        self._listeners: List[asyncio.Queue] = []
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self._closed = False
        self._last_warn: Optional[str] = None

    # -- public API -------------------------------------------------------

    def subscribe(self, loop: asyncio.AbstractEventLoop) -> asyncio.Queue:
        """Add a listener, starting ffmpeg when it is the first. Blocking: call in a thread."""
        queue: asyncio.Queue = asyncio.Queue(maxsize=QUEUE_FRAMES)
        with self._lock:
            if self._closed:
                raise AudioFeedError("audio feed is shutting down")
            self._loop = loop
            self._listeners.append(queue)
            if self._proc is None:
                try:
                    self._spawn_locked()
                except AudioFeedError:
                    self._listeners.remove(queue)
                    raise
        return queue

    def unsubscribe(self, queue: asyncio.Queue) -> None:
        """Remove a listener; closing ffmpeg happens off the event loop."""
        proc = None
        with self._lock:
            if queue in self._listeners:
                self._listeners.remove(queue)
            if not self._listeners and self._proc is not None:
                proc = self._proc
                self._proc = None
        if proc is not None:
            threading.Thread(target=self._close_proc, args=(proc,), daemon=True).start()

    def shutdown(self) -> None:
        """Stop ffmpeg for good; no restart afterwards."""
        proc = None
        with self._lock:
            self._closed = True
            if self._proc is not None:
                proc = self._proc
                self._proc = None
        if proc is not None:
            self._close_proc(proc)

    # -- internals --------------------------------------------------------

    def _warn_once(self, reason: str, message: str) -> None:
        """One [WARN] per failure reason, however often a client retries."""
        if self._last_warn != reason:
            self._last_warn = reason
            log("[WARN]", message)

    def _spawn_locked(self) -> None:
        """Start ffmpeg and its reader thread. Caller holds the lock."""
        if shutil.which("ffmpeg") is None:
            self._warn_once("ffmpeg", "Audio feed unavailable: ffmpeg not found in PATH")
            raise AudioFeedError("ffmpeg not found on the server")

        # Imported lazily: keeps this module free of import-time work.
        from video_feed import load_camera_config

        try:
            url = load_camera_config()
        except Exception:
            url = None
        if not url:
            # load_camera_config already logs the missing-credentials warning.
            self._last_warn = "credentials"
            raise AudioFeedError("camera credentials not configured")

        # Tracking and video feed already use both slots of the configured stream,
        # so audio takes the other one (docs/REMOTE_VIDEO.md).
        base, _, stream = url.rpartition("/")
        url = f"{base}/{'stream2' if stream == 'stream1' else 'stream1'}"

        try:
            proc = subprocess.Popen(
                _build_command(url),
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                bufsize=0,
            )
        except Exception:
            # The original exception may quote the command, hence the URL.
            self._warn_once("spawn", "Audio feed unavailable: ffmpeg failed to start")
            raise AudioFeedError("ffmpeg failed to start") from None

        self._proc = proc
        threading.Thread(target=self._reader_loop, args=(proc,), daemon=True).start()

    def _reader_loop(self, proc: subprocess.Popen) -> None:
        """Split ffmpeg output into exact 100 ms frames and fan them out."""
        buffer = b""
        received = False
        try:
            while True:
                try:
                    data = proc.stdout.read(READ_CHUNK) if proc.stdout else b""
                except (OSError, ValueError):
                    break
                if not data:
                    break
                if not received:
                    received = True
                    self._last_warn = None
                buffer += data
                while len(buffer) >= FRAME_BYTES:
                    frame, buffer = buffer[:FRAME_BYTES], buffer[FRAME_BYTES:]
                    self._fanout(frame)
        finally:
            self._on_exit(proc, received)

    def _fanout(self, frame: bytes) -> None:
        with self._lock:
            listeners = list(self._listeners)
            loop = self._loop
        if not listeners or loop is None:
            return
        try:
            loop.call_soon_threadsafe(_deliver_all, listeners, frame)
        except RuntimeError:
            pass  # Loop closed during shutdown.

    def _on_exit(self, proc: subprocess.Popen, received: bool) -> None:
        """ffmpeg ended on its own: restart while listeners remain."""
        with self._lock:
            if self._proc is not proc:
                return
            self._proc = None
            restart = bool(self._listeners) and not self._closed
        if not received:
            # ffmpeg runs quiet (its messages carry the URL), so say it here.
            self._warn_once("stream", "Audio feed: no audio from the camera (connection refused or timed out)")
        self._close_proc(proc)
        if restart:
            timer = threading.Timer(RESTART_DELAY_S, self._restart_if_needed)
            timer.daemon = True
            timer.start()

    def _restart_if_needed(self) -> None:
        with self._lock:
            if self._closed or self._proc is not None or not self._listeners:
                return
            try:
                self._spawn_locked()
            except AudioFeedError:
                return

    @staticmethod
    def _close_proc(proc: subprocess.Popen) -> None:
        """Kill and reap a process. No wait(timeout=): it prints the command."""
        # Kill first: on Windows, closing a pipe another thread is reading can
        # block until that read returns.
        try:
            proc.kill()
        except Exception:
            pass
        try:
            proc.wait()
        except Exception:
            pass
        try:
            if proc.stdout is not None:
                proc.stdout.close()
        except Exception:
            pass


_feed = _AudioFeed()


async def _send_error(websocket: WebSocket, message: str) -> None:
    """Send the fixed error frame, then close."""
    try:
        await websocket.send_text(json.dumps({"type": "error", "message": message}))
    except Exception:
        pass
    finally:
        try:
            await websocket.close()
        except Exception:
            pass


@router.websocket(AUDIO_PATH)
async def ws_audio(websocket: WebSocket) -> None:
    """Stream the shared audio feed to one browser client."""
    await websocket.accept()
    try:
        queue = await asyncio.to_thread(_feed.subscribe, asyncio.get_running_loop())
    except AudioFeedError as exc:
        await _send_error(websocket, str(exc))
        return
    except Exception:
        await _send_error(websocket, "camera audio unavailable")
        return

    # One receive task for the whole session: it completes only on a client
    # message or a disconnect, so a silent camera still ends the session.
    recv_task = asyncio.create_task(websocket.receive())
    get_task: Optional[asyncio.Task] = None
    try:
        while True:
            get_task = asyncio.create_task(queue.get())
            done, _ = await asyncio.wait(
                {get_task, recv_task}, return_when=asyncio.FIRST_COMPLETED
            )
            if recv_task in done:
                return
            await websocket.send_bytes(get_task.result())
    except WebSocketDisconnect:
        pass
    except Exception:
        pass  # Socket already gone; nothing to report.
    finally:
        for task in (get_task, recv_task):
            if task is not None and not task.done():
                task.cancel()
        try:
            recv_task.result()
        except BaseException:
            pass
        _feed.unsubscribe(queue)


def shutdown() -> None:
    """Stop the shared ffmpeg process (called from the app lifespan)."""
    _feed.shutdown()
