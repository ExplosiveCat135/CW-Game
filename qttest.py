import sys
import mido
import numpy as np
import sounddevice as sd
from decoder import Decoder
from mainwindow import Ui_MainWindow
from PySide6.QtWidgets import QMainWindow, QApplication
from PySide6.QtCore import QThread
from midiworker import MidiWorker
from messageanalysisworker import MessageAnalysisWorker

class TonePlayer:
    def __init__(self, frequency=440, volume=0.5, sample_rate=44100):
        self.frequency = frequency
        self.target_volume = volume
        self.current_volume = 0.0
        self.sample_rate = sample_rate
        self.t0 = 0
        self.playing = False
        self.fade_samples = int(0.01 * self.sample_rate)  # 10ms fade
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
        samples = np.zeros(frames, dtype=np.float32)
        if self.playing:
            # Fade in
            for i in range(frames):
                # Ramp up volume if it's less than target
                if self.current_volume < self.target_volume:
                    # Increase volume smoothly
                    self.current_volume += self.target_volume / self.fade_samples
                    if self.current_volume > self.target_volume:
                        self.current_volume = self.target_volume
                samples[i] = self.current_volume * np.sin(2 * np.pi * self.frequency * t[i])
        else:
            # Fade out
            for i in range(frames):
                if self.current_volume > 0.0:
                    # Decrease volume smoothly
                    self.current_volume -= self.target_volume / self.fade_samples
                    if self.current_volume < 0.0:
                        self.current_volume = 0.0
                samples[i] = self.current_volume * np.sin(2 * np.pi * self.frequency * t[i])
        outdata[:] = samples.reshape(-1, 1)
        self.t0 += frames

    def start(self):
        self.playing = True

    def stop(self):
        self.playing = False

    def set_volume(self, volume):
        self.target_volume = max(0.0, min(1.0, volume))

class MainWindow(QMainWindow, Ui_MainWindow):
    def __init__(self):
        super().__init__()
        self.setupUi(self)
        # Setup MIDI and decoder
        self.player = TonePlayer(frequency=600, volume=1)
        self.decoder = Decoder(unit=((1.2/self.spinBox.value())*1000))

        self.message_analysis_thread = QThread()
        self.message_analysis_worker = MessageAnalysisWorker(self.label_17)
        self.message_analysis_worker.moveToThread(self.message_analysis_thread)
        self.message_analysis_thread.started.connect(self.message_analysis_worker.run)
        self.message_analysis_worker.clearLabel.connect(self.clearLabel)
        self.message_analysis_thread.start()

        self.connected = False

        self.spinBox.valueChanged.connect(self.update_wpm)
        self.spinBox_2.valueChanged.connect(self.update_tx_tone)

        self.pushButton_2.clicked.connect(self.refresh_device_list)
        self.pushButton_3.clicked.connect(self.connect_to_device)
        self.pushButton_4.clicked.connect(self.toggle_decode)
        self.pushButton_5.clicked.connect(self.clear_decode)

    def clearLabel(self):
        self.label_17.setText("")

    def update_tx_tone(self):
        self.player.frequency = self.spinBox_2.value()

    def update_wpm(self):
        self.decoder.unit = (1.2/self.spinBox.value())*1000
        self.outport.send(mido.Message('control_change', channel=0, control=1, value=int(1.2/self.spinBox.value()*1000/2), time=0))

    def refresh_device_list(self):
        self.comboBox.clear()
        for name in mido.get_output_names():
            self.comboBox.addItem(name)

    def connect_to_device(self):
        if not self.connected:
            self.inport = mido.open_input(self.comboBox.currentText())
            self.outport = mido.open_output(self.comboBox.currentText())
            self.outport.send(mido.Message('control_change', channel=0, control=0, value=0, time=0))
            self.outport.send(mido.Message('control_change', channel=0, control=1, value=int(1.2/self.spinBox.value()*1000/2), time=0))
            self.midi_thread = QThread()
            self.midi_worker = MidiWorker(self.decoder, self.player, self.inport, self.outport)
            self.midi_worker.moveToThread(self.midi_thread)
            self.midi_thread.started.connect(self.midi_worker.run)
            self.midi_worker.letterDecoded.connect(self.on_letter_decoded)
            self.midi_thread.start()
            self.connected = True

    def toggle_decode(self):
        self.frame_6.setVisible(not self.frame_6.isVisible())

    def clear_decode(self):
        self.label_17.setText("")

    def on_letter_decoded(self, letter):
        self.label_17.setText(self.label_17.text() + letter)

    def closeEvent(self, event):
        # Ensure background thread is stopped cleanly
        if hasattr(self, 'midi_worker'):
            self.midi_worker.stop()
            self.midi_thread.quit()
            self.midi_thread.wait()
        if hasattr(self, 'message_analysis_worker'):
            self.message_analysis_worker.stop()
            self.message_analysis_thread.quit()
            self.message_analysis_thread.wait()
        super().closeEvent(event)


app = QApplication(sys.argv)
window = MainWindow()
window.show()
app.exec()
