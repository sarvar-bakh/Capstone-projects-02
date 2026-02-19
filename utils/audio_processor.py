import sounddevice as sd
import soundfile as sf
import numpy as np
import tempfile
import os
from datetime import datetime


class AudioRecorder:
    def __init__(self, sample_rate=44100, channels=1):
        self.sample_rate = sample_rate
        self.channels = channels
        self.is_recording = False
        self.frames = []

    def start_recording(self):
        """Start recording audio"""
        self.is_recording = True
        self.frames = []
        print("🎤 Recording started...")

        def callback(indata, frames, time, status):
            if status:
                print(f"Audio status: {status}")
            if self.is_recording:
                self.frames.append(indata.copy())

        self.stream = sd.InputStream(
            samplerate=self.sample_rate,
            channels=self.channels,
            callback=callback
        )
        self.stream.start()

    def stop_recording(self, duration=None):
        """Stop recording and save to file"""
        if hasattr(self, 'stream'):
            self.stream.stop()
            self.stream.close()

        self.is_recording = False

        if self.frames:
            audio_data = np.concatenate(self.frames, axis=0)

            # Create temporary file
            temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.wav')
            sf.write(temp_file.name, audio_data, self.sample_rate)

            print(f"✅ Recording saved to {temp_file.name}")
            return temp_file.name, len(audio_data) / self.sample_rate
        return None, 0


def save_audio_file(audio_bytes, filename=None):
    """Save audio bytes to file"""
    if filename is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"recording_{timestamp}.wav"

    with open(filename, 'wb') as f:
        f.write(audio_bytes)

    return filename