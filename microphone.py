"""Run the shared microphone stream and offline recognizer off the UI thread."""

import hashlib
import json
import queue
import sys
import threading
import zipfile
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen


MODEL_NAME = "vosk-model-small-en-us-0.15"
MODEL_DIRECTORY = Path(__file__).resolve().with_name("models")
MODEL_URL = f"https://alphacephei.com/vosk/models/{MODEL_NAME}.zip"
MODEL_MIRROR = f"https://huggingface.co/rhasspy/vosk-models/resolve/main/en/{MODEL_NAME}.zip"
MODEL_SHA256 = "30f26242c4eb449f948e42cb302dd7a686cb29a3423a8367f99ff41780942498"


def download_model(archive, stop):
    for url in (MODEL_URL, MODEL_MIRROR):
        digest = hashlib.sha256()
        try:
            with urlopen(url, timeout=20) as response, archive.open("wb") as output:
                while not stop.is_set():
                    data = response.read(128 * 1024)
                    if not data:
                        break
                    output.write(data)
                    digest.update(data)
            if stop.is_set() or digest.hexdigest() == MODEL_SHA256:
                return
        except OSError:
            if stop.is_set():
                return
    raise RuntimeError("Could not download the English model. Check your connection and try again, "
                       "or follow the manual download steps in README.md.")


def model_path(stop):
    destination = MODEL_DIRECTORY / MODEL_NAME
    if destination.is_dir():
        return destination
    MODEL_DIRECTORY.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=MODEL_DIRECTORY) as temporary:
        staging = Path(temporary)
        archive = staging / "model.zip"
        download_model(archive, stop)
        if stop.is_set():
            return None
        with zipfile.ZipFile(archive) as download:
            download.extractall(staging)
        if stop.is_set():
            return None
        try:
            (staging / MODEL_NAME).rename(destination)
        except OSError:
            if not destination.is_dir():
                raise
    return destination


def open_microphone(sounddevice, callback):
    device = None
    settings = None
    sample_rate = 16000
    if sys.platform == "win32":
        wasapi = next((api for api in sounddevice.query_hostapis()
                       if api["name"] == "Windows WASAPI"), None)
        if not wasapi or wasapi["default_input_device"] < 0:
            raise RuntimeError("Windows has no default microphone. Check Settings > Sound > Input.")
        device = wasapi["default_input_device"]
        settings = sounddevice.WasapiSettings(exclusive=False, auto_convert=True)
    else:
        sample_rate = int(sounddevice.query_devices(kind="input")["default_samplerate"])
    stream = sounddevice.RawInputStream(device=device, extra_settings=settings,
                                       samplerate=sample_rate, channels=1,
                                       dtype="int16", callback=callback)
    return stream, sample_rate


class Microphone:
    def __init__(self):
        self.events = queue.SimpleQueue()
        self.stop = threading.Event()
        self.thread = None
        self.model = None

    def start(self):
        self.stop.clear()
        self.thread = threading.Thread(target=self._listen, daemon=True)
        self.thread.start()

    def _listen(self):
        audio = queue.Queue(maxsize=24)

        def capture(data, frames, timing, status):
            try:
                audio.put_nowait(bytes(data))
            except queue.Full:
                pass

        try:
            import sounddevice
            from vosk import KaldiRecognizer, Model, SetLogLevel

            SetLogLevel(-1)
            if self.model is None:
                if not (MODEL_DIRECTORY / MODEL_NAME).is_dir():
                    self.events.put(("status", "Downloading the English speech model…"))
                path = model_path(self.stop)
                if path is None:
                    return
                self.events.put(("status", "Loading the speech model…"))
                self.model = Model(str(path))
            if self.stop.is_set():
                return
            self.events.put(("status", "Opening the microphone…"))
            stream = None
            try:
                stream, sample_rate = open_microphone(sounddevice, capture)
                stream.start()
                recognizer = KaldiRecognizer(self.model, sample_rate)
                self.events.put(("listening", "Listening · read the highlighted word"))
                last_partial = ""
                while not self.stop.is_set() and stream.active:
                    try:
                        data = audio.get(timeout=0.15)
                    except queue.Empty:
                        continue
                    if recognizer.AcceptWaveform(data):
                        self.events.put(("final", json.loads(recognizer.Result())["text"]))
                        last_partial = ""
                    else:
                        partial = json.loads(recognizer.PartialResult())["partial"]
                        if partial != last_partial:
                            self.events.put(("partial", partial))
                            last_partial = partial
                if not self.stop.is_set():
                    raise RuntimeError("The microphone disconnected. Reconnect it and press Resume.")
            except sounddevice.PortAudioError as error:
                raise RuntimeError(
                    f"{error}\n\nCheck the default microphone in Windows Sound settings "
                    "and enable desktop microphone access in Mic settings."
                ) from error
            finally:
                if stream is not None:
                    stream.close()
            self.events.put(("final", json.loads(recognizer.FinalResult())["text"]))
        except Exception as error:
            if not self.stop.is_set():
                self.events.put(("error", str(error)))
        finally:
            self.events.put(("stopped", None))
