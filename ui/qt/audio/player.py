"""
Audio system for Poker GTO Trainer.

This module provides:
- Sound effect playback
- Volume control
- Mute mode
- Audio resource management
"""
from PyQt6.QtMultimedia import QSoundEffect, QAudioOutput
from PyQt6.QtCore import QObject, pyqtSignal, QUrl, QIODevice, QBuffer, QByteArray
from typing import Dict, Optional
import os


class AudioPlayer(QObject):
    """Main audio player for the poker trainer."""

    volume_changed = pyqtSignal(float)
    mute_changed = pyqtSignal(bool)

    def __init__(self, parent: Optional[QObject] = None):
        super().__init__(parent)

        self._volume = 0.5  # 0.0 to 1.0
        self._muted = False
        self._sound_effects: Dict[str, QSoundEffect] = {}

        # Audio base directory
        self._audio_dir = None

    def set_audio_directory(self, directory: str):
        """Set the directory containing audio files.

        Args:
            directory: Path to audio directory
        """
        self._audio_dir = directory

    def load_sounds(self):
        """Load all sound effects."""
        if not self._audio_dir:
            return

        sound_files = {
            "deal": "deal.wav",
            "card_flip": "card_flip.wav",
            "chip_move": "chip_move.wav",
            "chip_place": "chip_place.wav",
            "fold": "fold.wav",
            "check": "check.wav",
            "call": "call.wav",
            "raise": "raise.wav",
            "all_in": "all_in.wav",
            "win": "win.wav",
            "lose": "lose.wav",
            "showdown": "showdown.wav",
            "new_hand": "new_hand.wav",
            "button": "button.wav",
        }

        for name, filename in sound_files.items():
            self.load_sound(name, filename)

    def load_sound(self, name: str, filename: str):
        """Load a sound effect.

        Args:
            name: Name for the sound
            filename: Audio file name
        """
        if self._audio_dir:
            filepath = os.path.join(self._audio_dir, filename)
            if os.path.exists(filepath):
                sound = QSoundEffect(self)
                sound.setSource(QUrl.fromLocalFile(filepath))
                sound.setVolume(self._volume)
                self._sound_effects[name] = sound

    def play(self, name: str, volume_override: Optional[float] = None):
        """Play a sound effect.

        Args:
            name: Name of the sound
            volume_override: Override volume for this play
        """
        if self._muted:
            return

        sound = self._sound_effects.get(name)
        if sound and sound.isLoaded():
            if volume_override is not None:
                old_volume = sound.volume()
                sound.setVolume(volume_override * self._volume)
                sound.play()
                sound.setVolume(old_volume)
            else:
                sound.setVolume(self._volume)
                sound.play()

    def set_volume(self, volume: float):
        """Set master volume.

        Args:
            volume: Volume level (0.0 to 1.0)
        """
        self._volume = max(0.0, min(1.0, volume))

        # Update all sounds
        for sound in self._sound_effects.values():
            sound.setVolume(self._volume)

        self.volume_changed.emit(self._volume)

    def get_volume(self) -> float:
        """Get current volume.

        Returns:
            Volume level
        """
        return self._volume

    def set_muted(self, muted: bool):
        """Set mute state.

        Args:
            muted: True to mute
        """
        self._muted = muted
        self.mute_changed.emit(self._muted)

    def is_muted(self) -> bool:
        """Check if muted.

        Returns:
            True if muted
        """
        return self._muted

    def toggle_mute(self):
        """Toggle mute state."""
        self.set_muted(not self._muted)

    def is_loaded(self, name: str) -> bool:
        """Check if a sound is loaded.

        Args:
            name: Sound name

        Returns:
            True if loaded
        """
        sound = self._sound_effects.get(name)
        return sound is not None and sound.isLoaded()


# Game-specific audio helpers
class GameAudioPlayer(AudioPlayer):
    """Audio player with game-specific methods."""

    def play_deal(self):
        """Play card deal sound."""
        self.play("deal")

    def play_card_flip(self):
        """Play card flip sound."""
        self.play("card_flip")

    def play_chip_move(self):
        """Play chip movement sound."""
        self.play("chip_move")

    def play_chip_place(self):
        """Play chip placement sound."""
        self.play("chip_place")

    def play_fold(self):
        """Play fold sound."""
        self.play("fold")

    def play_check(self):
        """Play check sound."""
        self.play("check")

    def play_call(self):
        """Play call sound."""
        self.play("call")

    def play_raise(self):
        """Play raise sound."""
        self.play("raise")

    def play_all_in(self):
        """Play all-in sound."""
        self.play("all_in")

    def play_win(self):
        """Play win sound."""
        self.play("win")

    def play_lose(self):
        """Play lose sound."""
        self.play("lose")

    def play_showdown(self):
        """Play showdown sound."""
        self.play("showdown")

    def play_new_hand(self):
        """Play new hand sound."""
        self.play("new_hand")

    def play_button(self):
        """Play button click sound."""
        self.play("button", volume_override=0.3)


# Global audio player instance
audio_player = GameAudioPlayer()