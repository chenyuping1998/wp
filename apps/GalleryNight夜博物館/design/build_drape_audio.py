import subprocess, sys, json, hashlib, numpy as np, wave, os
from scipy.signal import butter, sosfilt, resample
sys.path.insert(0, r'E:/stake/tools/pyshim'); import imageio_ffmpeg
FF = imageio_ffmpeg.get_ffmpeg_exe()
SR = 44100
K = r'E:/stake/wp/library/sounds/kenney/rpg-audio/Audio/'
def load(name):
    raw = subprocess.run([FF, '-v', 'quiet', '-i', K + name, '-f', 's16le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768
def pitch(x, semis):  # resample = pitch + time together (tape style)
    r = 2 ** (semis / 12); return resample(x, int(len(x) / r))
def place(dst, x, at, gain):
    i = int(at * SR); n = min(len(x), len(dst) - i); dst[i:i + n] += x[:n] * gain
def peaking(x, f0, gain_db, q=1.0):
    from scipy.signal import iirpeak, lfilter
    A = 10 ** (gain_db / 40); w0 = 2 * np.pi * f0 / SR; al = np.sin(w0) / (2 * q)
    b = [1 + al * A, -2 * np.cos(w0), 1 - al * A]; a = [1 + al / A, -2 * np.cos(w0), 1 - al / A]
    return lfilter(np.array(b) / a[0], np.array(a) / a[0], x)
def finish(x, name):
    x = sosfilt(butter(2, 160, 'hp', fs=SR, output='sos'), x)
    x = peaking(x, 2800, 6, 0.9)
    fade = int(0.08 * SR); x[-fade:] *= np.linspace(1, 0, fade)
    x = x / (np.max(np.abs(x)) + 1e-9) * 10 ** (-2.5 / 20)
    with wave.open(name, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); y=(x * 32767).astype(np.int16); w.writeframes(np.stack([y,y],1).tobytes())
    print(name, round(len(x) / SR, 3), 's')
cloth2, cloth4, cloth1 = load('cloth2.ogg'), load('cloth4.ogg'), load('cloth1.ogg')
belt = load('beltHandle1.ogg'); leather = load('dropLeather.ogg')
# 布幕闔上：吊環在橫桿上滑過（皮帶扣的金屬聲升 5 半音、拉細），兩片絨布從兩側掃進來（兩支 cloth 錯開、降 2 半音更厚），
# 最後中間合攏的悶響（皮革落下降 3 半音、很輕）
close = np.zeros(int(0.75 * SR), np.float32)
place(close, pitch(belt, 5), 0.0, 0.32)
place(close, pitch(cloth2, -2), 0.02, 1.0)
place(close, pitch(cloth4, -1), 0.09, 0.8)
place(close, pitch(leather, -3), 0.36, 0.45)
finish(close, 'theme_drape_close.wav')
# 布幕拉開：較快較亮的一掃＋吊環
opn = np.zeros(int(0.55 * SR), np.float32)
place(opn, pitch(cloth1, 1), 0.0, 1.0)
place(opn, pitch(belt, 7), 0.03, 0.28)
finish(opn, 'theme_drape_open.wav')
print(json.dumps({n: hashlib.sha256(open(n, 'rb').read()).hexdigest() for n in ['theme_drape_close.wav', 'theme_drape_open.wav']}))
