"""Generate tiny default SFX files for UI buttons.

Creates `assets/sfx/button_hover.wav` and `assets/sfx/button_click.wav`.
Run this script from the project root:
  python tools\generate_sfx.py
"""
import os
import wave
import struct
import math


def make_sine_wav(path, freq=440.0, duration=0.1, volume=0.5, sample_rate=44100):
    n_samples = int(sample_rate * duration)
    amplitude = int(volume * 32767)

    with wave.open(path, 'w') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)  # 16-bit
        wf.setframerate(sample_rate)
        for i in range(n_samples):
            t = float(i) / sample_rate
            # simple sine
            sample = amplitude * math.sin(2 * math.pi * freq * t)
            packed = struct.pack('<h', int(sample))
            wf.writeframes(packed)


def make_click(path, freq=880.0, duration=0.14, sample_rate=44100):
    n_samples = int(sample_rate * duration)
    with wave.open(path, 'w') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        for i in range(n_samples):
            t = float(i) / sample_rate
            # decaying higher-frequency click
            env = math.exp(-8.0 * t)
            sample = int((env * 0.8) * 32767 * math.sin(2 * math.pi * freq * t))
            wf.writeframes(struct.pack('<h', sample))


def ensure_dir(path):
    if not os.path.exists(path):
        os.makedirs(path, exist_ok=True)


def main():
    sfx_dir = os.path.join('assets', 'sfx')
    ensure_dir(sfx_dir)

    hover_path = os.path.join(sfx_dir, 'button_hover.wav')
    click_path = os.path.join(sfx_dir, 'button_click.wav')

    print('Generating SFX:')
    print(' -', hover_path)
    make_sine_wav(hover_path, freq=990.0, duration=0.08, volume=0.28)
    print(' -', click_path)
    make_click(click_path, freq=700.0, duration=0.12)

    print('Done.')


if __name__ == '__main__':
    main()
