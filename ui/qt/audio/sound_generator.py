"""Sound effect generator for Poker GTO Trainer."""
import wave
import struct
import math
import os


class SoundGenerator:
    """Generate poker game sound effects."""
    
    SAMPLE_RATE = 44100
    BITS_PER_SAMPLE = 16
    NUM_CHANNELS = 1
    
    def __init__(self, output_dir=None):
        self.output_dir = output_dir or "ui/qt/audio/sounds"
        os.makedirs(self.output_dir, exist_ok=True)
    
    def _generate_sine_wave(self, frequency, duration, amplitude=0.5):
        num_samples = int(self.SAMPLE_RATE * duration)
        data = bytearray()
        for i in range(num_samples):
            t = i / self.SAMPLE_RATE
            value = math.sin(2 * math.pi * frequency * t) * amplitude
            value_int = int(value * 32767)
            data.extend(struct.pack('<h', value_int))
        return bytes(data)
    
    def _generate_sweep(self, start_freq, end_freq, duration, amplitude=0.5):
        num_samples = int(self.SAMPLE_RATE * duration)
        data = bytearray()
        for i in range(num_samples):
            t = i / self.SAMPLE_RATE
            freq = start_freq + (end_freq - start_freq) * (t / duration)
            value = math.sin(2 * math.pi * freq * t) * amplitude
            value_int = int(value * 32767)
            data.extend(struct.pack('<h', value_int))
        return bytes(data)
    
    def _apply_envelope(self, data, attack=0.01, decay=0.01, sustain=0.5, release=0.05):
        num_samples = len(data) // 2
        attack_samples = int(self.SAMPLE_RATE * attack)
        decay_samples = int(self.SAMPLE_RATE * decay)
        release_samples = int(self.SAMPLE_RATE * release)
        result = bytearray()
        for i in range(num_samples):
            offset = i * 2
            value = struct.unpack('<h', data[offset:offset+2])[0]
            if i < attack_samples:
                envelope = i / attack_samples
            elif i < attack_samples + decay_samples:
                envelope = 1.0 - (1.0 - sustain) * ((i - attack_samples) / decay_samples)
            elif i < num_samples - release_samples:
                envelope = sustain
            else:
                envelope = sustain * (1.0 - (i - num_samples + release_samples) / release_samples)
            value_int = int(value * envelope)
            result.extend(struct.pack('<h', value_int))
        return bytes(result)
    
    def _write_wav(self, filename, data):
        filepath = os.path.join(self.output_dir, filename)
        with wave.open(filepath, 'wb') as wav_file:
            wav_file.setnchannels(self.NUM_CHANNELS)
            wav_file.setsampwidth(self.BITS_PER_SAMPLE // 8)
            wav_file.setframerate(self.SAMPLE_RATE)
            wav_file.writeframes(data)
    
    def generate_card_deal(self):
        sound = self._generate_sweep(2000, 400, 0.08, 0.4)
        sound = self._apply_envelope(sound, 0.005, 0.01, 0.3, 0.02)
        self._write_wav("deal.wav", sound)
    
    def generate_card_flip(self):
        sound = self._generate_sweep(300, 100, 0.05, 0.3)
        sound = self._apply_envelope(sound, 0.005, 0.01, 0.2, 0.02)
        self._write_wav("card_flip.wav", sound)
    
    def generate_chip_move(self):
        sound = self._generate_sine_wave(800, 0.05, 0.3)
        sound = self._apply_envelope(sound, 0.002, 0.01, 0.2, 0.01)
        self._write_wav("chip_move.wav", sound)
    
    def generate_chip_place(self):
        sound = self._generate_sine_wave(150, 0.03, 0.4)
        sound = self._apply_envelope(sound, 0.001, 0.02, 0.0, 0.01)
        self._write_wav("chip_place.wav", sound)
    
    def generate_fold(self):
        sound = self._generate_sweep(400, 200, 0.15, 0.3)
        sound = self._apply_envelope(sound, 0.01, 0.05, 0.2, 0.05)
        self._write_wav("fold.wav", sound)
    
    def generate_check(self):
        sound = self._generate_sine_wave(600, 0.03, 0.2)
        sound = self._apply_envelope(sound, 0.001, 0.01, 0.0, 0.01)
        self._write_wav("check.wav", sound)
    
    def generate_call(self):
        sound = self._generate_sweep(300, 600, 0.1, 0.3)
        sound = self._apply_envelope(sound, 0.01, 0.03, 0.3, 0.03)
        self._write_wav("call.wav", sound)
    
    def generate_raise(self):
        sound = self._generate_sweep(400, 800, 0.15, 0.4)
        sound = self._apply_envelope(sound, 0.01, 0.05, 0.4, 0.05)
        self._write_wav("raise.wav", sound)
    
    def generate_all_in(self):
        sound = self._generate_sweep(300, 1000, 0.2, 0.4)
        sound = self._apply_envelope(sound, 0.02, 0.08, 0.5, 0.1)
        self._write_wav("all_in.wav", sound)
    
    def generate_win(self):
        sound = self._generate_sine_wave(523, 0.3, 0.3)
        sound = self._apply_envelope(sound, 0.05, 0.1, 0.6, 0.15)
        self._write_wav("win.wav", sound)
    
    def generate_lose(self):
        sound = self._generate_sine_wave(392, 0.3, 0.25)
        sound = self._apply_envelope(sound, 0.05, 0.1, 0.4, 0.15)
        self._write_wav("lose.wav", sound)
    
    def generate_showdown(self):
        sound = self._generate_sweep(600, 300, 0.2, 0.35)
        sound = self._apply_envelope(sound, 0.01, 0.05, 0.4, 0.1)
        self._write_wav("showdown.wav", sound)
    
    def generate_new_hand(self):
        sound = self._generate_sine_wave(440, 0.1, 0.3)
        sound = self._apply_envelope(sound, 0.01, 0.03, 0.3, 0.04)
        self._write_wav("new_hand.wav", sound)
    
    def generate_button(self):
        sound = self._generate_sine_wave(1200, 0.01, 0.15)
        sound = self._apply_envelope(sound, 0.001, 0.005, 0.0, 0.001)
        self._write_wav("button.wav", sound)
    
    def generate_all(self):
        print("Generating poker sound effects...")
        self.generate_card_deal()
        self.generate_card_flip()
        self.generate_chip_move()
        self.generate_chip_place()
        self.generate_fold()
        self.generate_check()
        self.generate_call()
        self.generate_raise()
        self.generate_all_in()
        self.generate_win()
        self.generate_lose()
        self.generate_showdown()
        self.generate_new_hand()
        self.generate_button()
        print("All sounds generated successfully!")


def generate_sounds(output_dir=None):
    generator = SoundGenerator(output_dir)
    generator.generate_all()


if __name__ == "__main__":
    generate_sounds()
