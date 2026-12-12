#!/usr/bin/env python3
"""
Synthesizes the 18.0-second 98 BPM Modern Luxury Minimalist Groove audio track
for Mohandes Memari Studio architectural reels.
100% pure Python + NumPy (Linux / macOS / Windows compatible).
"""
import argparse
import os
import time
import wave
import numpy as np

SR = 48000
TOTAL_DUR = 18.0  # Strictly 18.0 seconds
N_SAMPLES = int(SR * TOTAL_DUR)
BPM = 98.0
BEAT_DUR = 60.0 / BPM          # ~0.612245 s
BAR_DUR = BEAT_DUR * 4.0       # ~2.448980 s


def lowpass_fft(x, cutoff_hz, order=4, sr=SR):
    freqs = np.fft.rfftfreq(len(x), 1.0 / sr)
    X = np.fft.rfft(x)
    H = 1.0 / (1.0 + (freqs / (cutoff_hz + 1e-6)) ** order)
    return np.fft.irfft(X * H, n=len(x))


def bandpass_fft(x, low_hz, high_hz, sr=SR):
    freqs = np.fft.rfftfreq(len(x), 1.0 / sr)
    X = np.fft.rfft(x)
    H = (1.0 / (1.0 + (low_hz / (freqs + 1e-6)) ** 4)) * (1.0 / (1.0 + (freqs / high_hz) ** 4))
    return np.fft.irfft(X * H, n=len(x))


def highpass_fft(x, cutoff_hz, sr=SR):
    freqs = np.fft.rfftfreq(len(x), 1.0 / sr)
    X = np.fft.rfft(x)
    H = 1.0 / (1.0 + (cutoff_hz / (freqs + 1e-6)) ** 4)
    return np.fft.irfft(X * H, n=len(x))


def place(buf_l, buf_r, sig, time_s, pan=0.0):
    i0 = int(round(time_s * SR))
    i1 = min(len(buf_l), i0 + len(sig))
    if i0 < 0 or i1 <= i0:
        return
    s = sig[: i1 - i0]
    gl = np.sqrt(0.5 * (1.0 - pan))
    gr = np.sqrt(0.5 * (1.0 + pan))
    buf_l[i0:i1] += s * gl
    buf_r[i0:i1] += s * gr


def place_stereo(buf_l, buf_r, sig_l, sig_r, time_s):
    i0 = int(round(time_s * SR))
    i1 = min(len(buf_l), i0 + len(sig_l))
    if i0 < 0 or i1 <= i0:
        return
    n = i1 - i0
    buf_l[i0:i1] += sig_l[:n]
    buf_r[i0:i1] += sig_r[:n]


def synth_felt_piano_note(freq, dur=2.2, velocity=0.75):
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    w = (
        np.sin(2 * np.pi * freq * t) * 0.72 * np.exp(-t * 1.45)
        + np.sin(2 * np.pi * freq * 2.0008 * t) * 0.22 * np.exp(-t * 2.9)
        + np.sin(2 * np.pi * freq * 3.0015 * t) * 0.06 * np.exp(-t * 5.2)
    )
    rng = np.random.default_rng(int(freq * 17))
    felt = bandpass_fft(rng.standard_normal(n), 180.0, 900.0) * np.exp(-t * 65.0) * 0.06
    att = np.clip(t / 0.014, 0.0, 1.0)
    rel = np.clip((dur - t) / 0.14, 0.0, 1.0)
    out = (w + felt) * att * rel * velocity
    return lowpass_fft(out, 2100.0, order=4)


def synth_felt_chord(freqs, dur=2.2, vel=0.22):
    n = int((dur + 0.08) * SR)
    sig_l = np.zeros(n, dtype=np.float64)
    sig_r = np.zeros(n, dtype=np.float64)
    for k, f in enumerate(freqs):
        strum_s = k * 0.012
        note = synth_felt_piano_note(f, dur=dur, velocity=vel * (0.92 if k == 0 else 0.78))
        pan = -0.26 + 0.52 * (k / max(1, len(freqs) - 1))
        place(sig_l, sig_r, note, strum_s, pan=pan)
    return sig_l, sig_r


def synth_soft_pluck(freq, dur=0.72, vel=0.32):
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    f_inst = freq * (1.0 + 0.010 * np.exp(-t * 48.0))
    ph = 2 * np.pi * np.cumsum(f_inst) / SR
    w = (
        np.sin(ph) * 0.74 * np.exp(-t * 4.2)
        + np.sin(2.0 * ph) * 0.24 * np.exp(-t * 7.8)
        + np.sin(3.0 * ph) * 0.08 * np.exp(-t * 14.0)
    )
    att = np.clip(t / 0.008, 0.0, 1.0)
    rel = np.clip((dur - t) / 0.05, 0.0, 1.0)
    out = w * att * rel * vel
    return lowpass_fft(out, 1600.0, order=4)


def synth_minimal_kick(dur=0.32):
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    freq = 94.0 * np.exp(-t * 26.0) + 42.0
    ph = 2 * np.pi * np.cumsum(freq) / SR
    body = np.sin(ph) * np.exp(-t * 9.5)
    att = np.clip(t / 0.006, 0.0, 1.0)
    return lowpass_fft(body * att, 230.0, order=4) * 0.54


def synth_finger_snap(dur=0.14):
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(9810)
    snap_env = (
        np.exp(-np.maximum(0, t) * 140.0) * 0.35
        + np.exp(-np.maximum(0, t - 0.012) * 58.0) * (t >= 0.012) * 1.0
    )
    noise_l = bandpass_fft(rng.standard_normal(n), 1350.0, 4400.0) * snap_env
    noise_r = bandpass_fft(rng.standard_normal(n), 1450.0, 4600.0) * snap_env
    cavity = (
        np.sin(2 * np.pi * 1820.0 * np.maximum(0, t - 0.012))
        * (t >= 0.012)
        * np.exp(-np.maximum(0, t - 0.012) * 85.0)
        * 0.16
    )
    return (noise_l * 0.24 + cavity * 0.55), (noise_r * 0.24 + cavity * 0.55)


def sfx_delicate_wood_glass_tap(pitch_mult=1.0, dur=0.09):
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    wood = np.sin(2 * np.pi * (560.0 * pitch_mult) * t) * np.exp(-t * 68.0) * 0.50
    glass = np.sin(2 * np.pi * (1680.0 * pitch_mult) * t) * np.exp(-t * 48.0) * 0.30
    att = np.clip(t / 0.002, 0.0, 1.0)
    return (wood + glass) * att * 0.17


def sfx_airy_soft_whoosh(dur=0.52):
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(9819)
    air_l = bandpass_fft(rng.standard_normal(n), 240.0, 1850.0)
    air_r = bandpass_fft(rng.standard_normal(n), 260.0, 1950.0)
    env = (np.sin(np.pi * t / dur) ** 2.2) * 0.16
    return air_l * env, air_r * env


def build_track(out_wav: str):
    os.makedirs(os.path.dirname(os.path.abspath(out_wav)), exist_ok=True)
    left = np.zeros(N_SAMPLES, dtype=np.float64)
    right = np.zeros(N_SAMPLES, dtype=np.float64)

    bars_harmony = [
        (73.42,  [146.83, 220.00, 261.63, 329.63, 349.23], [349.23, 329.63, 440.00]),  # Dm9
        (58.27,  [116.54, 174.61, 220.00, 261.63, 293.66], [293.66, 261.63, 349.23]),  # Bbmaj9
        (98.00,  [196.00, 233.08, 293.66, 349.23, 440.00], [392.00, 349.23, 440.00]),  # Gm9
        (65.41,  [130.81, 196.00, 233.08, 293.66, 329.63], [329.63, 293.66, 261.63]),  # C9sus4
    ]

    kick = synth_minimal_kick()
    snap_l, snap_r = synth_finger_snap()

    t_all = np.arange(N_SAMPLES, dtype=np.float64) / SR
    pad_l = np.zeros(N_SAMPLES, dtype=np.float64)
    pad_r = np.zeros(N_SAMPLES, dtype=np.float64)
    pad_segments = [
        (0.0,         BAR_DUR,       [146.83, 220.00, 261.63, 349.23]),
        (BAR_DUR,     2 * BAR_DUR,   [116.54, 174.61, 220.00, 293.66]),
        (2 * BAR_DUR, 3 * BAR_DUR,   [196.00, 233.08, 293.66, 349.23]),
        (3 * BAR_DUR, 4 * BAR_DUR,   [130.81, 196.00, 233.08, 329.63]),
        (4 * BAR_DUR, 5 * BAR_DUR,   [146.83, 220.00, 261.63, 349.23]),
        (5 * BAR_DUR, 15.0,          [116.54, 174.61, 220.00, 293.66]),
        (15.0,        18.0,          [174.61, 220.00, 261.63, 329.63, 349.23]),
    ]
    for s0, s1, freqs in pad_segments:
        i0 = int(round(s0 * SR))
        i1 = min(N_SAMPLES, int(round(s1 * SR)))
        if i1 <= i0:
            continue
        ts = np.arange(i1 - i0, dtype=np.float64) / SR
        dur_seg = (i1 - i0) / SR
        env = np.clip(ts / 0.35, 0.0, 1.0) * np.clip((dur_seg - ts) / 0.45, 0.0, 1.0)
        sl = np.zeros(i1 - i0, dtype=np.float64)
        sr_buf = np.zeros(i1 - i0, dtype=np.float64)
        for k, f in enumerate(freqs):
            det = 0.0018 * (k - 1.5)
            sl += np.sin(2 * np.pi * f * (1.0 + det) * ts) * 0.055
            sr_buf += np.sin(2 * np.pi * f * (1.0 - det) * ts) * 0.055
        pad_l[i0:i1] += sl * env
        pad_r[i0:i1] += sr_buf * env
    left += lowpass_fft(pad_l, 1050.0, order=4)
    right += lowpass_fft(pad_r, 1050.0, order=4)

    num_bars = int(np.ceil(15.0 / BAR_DUR))
    for bar_idx in range(num_bars):
        t_bar = bar_idx * BAR_DUR
        if t_bar >= 14.9:
            break
        bass_root, chord_freqs, motif = bars_harmony[bar_idx % 4]

        ch_l, ch_r = synth_felt_chord(chord_freqs, dur=min(2.15, 15.0 - t_bar), vel=0.25)
        place_stereo(left, right, ch_l, ch_r, t_bar)

        t_sync = t_bar + 2.5 * BEAT_DUR
        if t_sync < 14.6:
            ch2_l, ch2_r = synth_felt_chord(chord_freqs[1:], dur=1.05, vel=0.17)
            place_stereo(left, right, ch2_l, ch2_r, t_sync)

        place(left, right, synth_soft_pluck(bass_root * 2.0, dur=0.78, vel=0.27), t_bar, pan=-0.06)
        if t_bar + 2.5 * BEAT_DUR < 14.7:
            place(left, right, synth_soft_pluck(bass_root * 2.0, dur=0.62, vel=0.21), t_bar + 2.5 * BEAT_DUR, pan=-0.06)

        motif_offsets = [1.0 * BEAT_DUR, 1.5 * BEAT_DUR, 3.0 * BEAT_DUR]
        motif_pans = [0.22, -0.18, 0.20]
        for f_m, off, pan_m in zip(motif, motif_offsets, motif_pans):
            tm = t_bar + off
            if tm < 14.7:
                place(left, right, synth_soft_pluck(f_m, dur=0.52, vel=0.19), tm, pan=pan_m)

        for k_off in (0.0, 2.5 * BEAT_DUR):
            tk = t_bar + k_off
            if tk < 14.85:
                place(left, right, kick, tk, pan=0.0)
        for s_off in (1.0 * BEAT_DUR, 3.0 * BEAT_DUR):
            ts_snap = t_bar + s_off
            if ts_snap < 14.85:
                place_stereo(left, right, snap_l, snap_r, ts_snap)

    outro_chord = [146.83, 174.61, 220.00, 261.63, 329.63, 440.00]
    oc_l, oc_r = synth_felt_chord(outro_chord, dur=2.95, vel=0.28)
    place_stereo(left, right, oc_l, oc_r, 15.0)
    place(left, right, synth_soft_pluck(146.83, dur=1.6, vel=0.25), 15.0, pan=0.0)
    place(left, right, kick * 0.70, 15.0, pan=0.0)

    whoosh_l, whoosh_r = sfx_airy_soft_whoosh(dur=0.52)
    for cut_t in (5.0, 10.0, 15.0):
        place_stereo(left, right, whoosh_l, whoosh_r, cut_t - 0.26)

    tap1 = sfx_delicate_wood_glass_tap(1.00)
    tap2 = sfx_delicate_wood_glass_tap(1.12)
    tap3 = sfx_delicate_wood_glass_tap(1.26)
    for t0 in (0.0, 5.0, 10.0):
        place(left, right, tap1, t0 + 1.05, pan=-0.14)
        place(left, right, tap2, t0 + 1.90, pan=0.0)
        place(left, right, tap3, t0 + 2.75, pan=0.14)

    left = lowpass_fft(highpass_fft(left, 28.0), 8500.0, order=4)
    right = lowpass_fft(highpass_fft(right, 28.0), 8500.0, order=4)

    fade_in = np.clip(t_all / 0.04, 0.0, 1.0)
    fade_out = np.clip((TOTAL_DUR - t_all) / 0.80, 0.0, 1.0) ** 1.45
    env_master = fade_in * fade_out
    left *= env_master
    right *= env_master

    mix = np.stack([left, right], axis=1)
    mix = np.tanh(mix * 1.06)
    target_peak = 10.0 ** (-1.5 / 20.0)  # -1.50 dBTP
    peak = np.max(np.abs(mix)) + 1e-12
    mix = mix * (target_peak / peak)

    peak_db = 20.0 * np.log10(np.max(np.abs(mix)) + 1e-12)
    rms_db = 20.0 * np.log10(np.sqrt(np.mean(mix ** 2)) + 1e-12)

    pcm = np.clip(np.round(mix * 32767.0), -32768, 32767).astype(np.int16)
    with wave.open(out_wav, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())

    print(
        f"[AUDIO] Saved 98 BPM track: {out_wav} | "
        f"{TOTAL_DUR:.2f}s @ {SR}Hz | Peak: {peak_db:.2f} dBTP | RMS: {rms_db:.2f} dBFS"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Synthesize 18s 98 BPM architectural reel audio")
    parser.add_argument("--out", required=True, help="Output WAV file path")
    args = parser.parse_args()
    t0 = time.time()
    build_track(args.out)
    print(f"[TIMING] audio-synth-98bpm: {time.time() - t0:.2f}s")
