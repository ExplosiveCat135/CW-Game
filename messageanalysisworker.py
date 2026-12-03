from PySide6.QtCore import QObject, Signal
import time
import re

class MessageAnalysisWorker(QObject):
    clearLabel = Signal()

    def __init__(self, messagelabel, parent=None):
        super().__init__(parent)
        self.messagelabel = messagelabel
        self._running = True

    def stop(self):
        self._running = False

    def run(self):
        while self._running:
            if self.messagelabel.text().endswith("<AR> "):
                if not self.messagelabel.text().contains("ㅤ"):
                    message = self.messagelabel.text()
                    #if message.contains("CQ"):
                        # de_index = message.find("DE")
                        # after_de = message[de_index + 2:]
                        # first_non_whitespace = re.search(r'\S', after_de).span()
                    time.sleep(1)
                    self.clearLabel.emit()
