from threading import Timer
from time import time

# Morse code mapping: numbers as string (1=dit, 2=dah) to letters, numbers, punctuation
MORSE_TO_ALPHABET = {
    "12": "A",
    "2111": "B",
    "2121": "C",
    "211": "D",
    "1": "E",
    "1121": "F",
    "221": "G",
    "1111": "H",
    "11": "I",
    "1222": "J",
    "212": "K",
    "1211": "L",
    "22": "M",
    "21": "N",
    "222": "O",
    "1221": "P",
    "2212": "Q",
    "121": "R",
    "111": "S",
    "2": "T",
    "112": "U",
    "1112": "V",
    "122": "W",
    "2112": "X",
    "2122": "Y",
    "2211": "Z",
    "12222": "1",
    "11222": "2",
    "11122": "3",
    "11112": "4",
    "11111": "5",
    "21111": "6",
    "22111": "7",
    "22211": "8",
    "22221": "9",
    "22222": "0",
    "121212": ".",
    "221122": ",",
    "21121": "/",
    "112211": "?",
    "212122": "!",
    "211112": "-",
    "21221": "(",
    "212212": ")",
    "222111": ":",
    "2111212": "<BK>",
    "21112": "=",
    "12121": "<AR>",
}

class Decoder:
    TOLERANCE = 0.2  # 20% tolerance

    def __init__(self, unit, on_letter_decoded=None):
        self.on_letter_decoded = on_letter_decoded  # callback function
        self.last_letter = ''
        self.decode_array = ''
        self.unit = unit if unit else 100  # ms; short dit reduces, long dah lengthens
        self.key_start_time = None
        self.key_end_time = None
        self.space_timer = None
        self.word_timer = None
        self.word_timeout = self.unit * 7  # word gap is 7 units

    def key_on(self):
        if self.space_timer:
            self.space_timer.cancel()
            self.space_timer = None
        if self.word_timer:
            self.word_timer.cancel()
            self.word_timer = None
        self.key_start_time = int(time() * 1000)  # ms

    def key_off(self):
        self.key_end_time = int(time() * 1000)  # ms
        key_duration = (self.key_end_time - self.key_start_time) if self.key_start_time else 0

        # Update unit adaptively but keep it within reasonable bounds
        if key_duration < self.unit:
            self.unit = (key_duration + self.unit) / 2
            self.register_dit()
        elif key_duration > self.unit * 3:
            self.unit = ((key_duration / 3) + self.unit) / 2
            self.register_dah()
        else:
            # Add tolerance to dit/dah boundary
            dit_dah_mid = self.unit * 2
            tolerance = self.TOLERANCE * self.unit
            if key_duration >= (dit_dah_mid - tolerance):
                self.register_dah()
            else:
                self.register_dit()

        # Start letter (space) timer with tolerance
        letter_gap = self.unit * (3 - self.TOLERANCE)
        self.space_timer = Timer(letter_gap / 1000, self._on_letter_end)
        self.space_timer.start()

    def register_dit(self):
        self.decode_array += '1'

    def register_dah(self):
        self.decode_array += '2'

    def update_last_letter(self, letter):
        self.last_letter = letter
        if self.on_letter_decoded:
            self.on_letter_decoded(letter)

    def morse_to_letter(self, sequence):
        return MORSE_TO_ALPHABET.get(sequence, '*')

    def _on_letter_end(self):
        letter = self.morse_to_letter(self.decode_array)
        self.update_last_letter(letter)
        self.decode_array = ''
        self.start_word_timer()

    def start_word_timer(self):
        # Add a space after a word boundary, with tolerance
        word_gap = self.unit * (7 - self.TOLERANCE)
        self.word_timer = Timer(word_gap / 1000, self._on_word_end)
        self.word_timer.start()

    def _on_word_end(self):
        if self.on_letter_decoded:
            self.on_letter_decoded(' ')

    def calculate_wpm(self):
        return 60000 / (self.unit * 50)

    def set_unit(self, unit):
        self.unit = unit  # ms; short dit reduces, long dah lengthens
