import time
from PySide6.QtCore import QObject, Signal
import mido

class MidiWorker(QObject):
    letterDecoded = Signal(str)

    def __init__(self, decoder, player, inport, outport, parent=None):
        super().__init__(parent)
        self.inport = inport
        self.outport = outport
        self.decoder = decoder
        self.player = player
        self._running = True
        self.decoder.on_letter_decoded = self.letterDecoded.emit

    def stop(self):
        self._running = False

    def run(self):
        while self._running:
            for msg in self.inport.iter_pending():
                if msg.type == 'note_on':
                    self.player.start()
                    self.decoder.key_on()
                elif msg.type == 'note_off':
                    self.player.stop()
                    self.decoder.key_off()
            time.sleep(0.01)
