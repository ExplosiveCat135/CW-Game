import mido
import numpy as np
import sounddevice as sd
import time
from decoder import Decoder

WPM = 12
DIT_LENGTH = (1.2/WPM)*1000


class TonePlayer:
    def __init__(self, frequency=440, volume=0.5, sample_rate=44100):
        self.frequency = frequency
        self.volume = volume  # Volume: 0.0 (mute) to 1.0 (max)
        self.sample_rate = sample_rate
        self.t0 = 0
        self.playing = False
        self.stream = sd.OutputStream(
            channels=1,
            callback=self._callback,
            samplerate=self.sample_rate,
            blocksize=256,
            latency='low'
        )
        self.stream.start()

    def _callback(self, outdata, frames, time, status):
        t = (self.t0 + np.arange(frames)) / self.sample_rate
        if self.playing:
            outdata[:] = self.volume * np.sin(2 * np.pi * self.frequency * t).reshape(-1, 1).astype(np.float32)
        else:
            outdata[:] = np.zeros((frames, 1), dtype='float32')
        self.t0 += frames

    def start(self):
        self.playing = True

    def stop(self):
        self.playing = False

    def set_volume(self, volume):
        """Set volume between 0.0 and 1.0"""
        self.volume = max(0.0, min(1.0, volume))


player = TonePlayer(frequency=600,volume=1)

if "Seeed XIAO M0" in mido.get_output_names():
    outport = mido.open_output("Seeed XIAO M0")

if "Seeed XIAO M0" in mido.get_input_names():
    inport = mido.open_input("Seeed XIAO M0")

outport.send(mido.Message('control_change', channel=0, control=0, value=0, time=0))
outport.send(mido.Message('control_change', channel=0, control=1, value=int(DIT_LENGTH/2), time=0))

def letter_decoded(letter):
    print(letter, end="", flush=True)

decoder = Decoder(on_letter_decoded=letter_decoded)

while True:
    for msg in inport.iter_pending():
        if msg.type == 'note_on':
            player.start()
            decoder.key_on()
        elif msg.type == 'note_off':
            player.stop()
            decoder.key_off()
    time.sleep(0.01)  # Allow time for timer threads to run
