"""30 FPS & 60 FPS spring physics solver, continuous loop helpers, and seq+rate motion timelines."""

from __future__ import annotations

from dataclasses import dataclass
import math

import numpy as np

BASE_FPS: int = 30
SUPPORTED_FPS: tuple[int, ...] = (30, 60)
JIFFIES_PER_FRAME: int = 2  # 60 Hz Windows cursor tick / 30 FPS = 2 jiffies per frame


def jiffies_for_fps(fps: int) -> int:
    """Return Windows ANI jiffies per active frame (2 for 30 FPS, 1 for 60 FPS)."""
    if fps not in SUPPORTED_FPS:
        raise ValueError(f"Unsupported fps={fps!r}; expected one of {SUPPORTED_FPS}")
    return 60 // int(fps)


def _scale_curve_samples(n_30: int, fps: int) -> int:
    """Scale spring sample count from 30 FPS to `fps` while keeping exact duration in jiffies."""
    if fps == 30:
        return int(n_30)
    mult = int(fps) // 30
    return max(2, (int(n_30) - 1) * mult + 1)


@dataclass(frozen=True, slots=True)
class SpringConfig:
    """Critically damped / near-critically damped spring parameters (bounce = 0 default)."""

    duration: float = 0.30
    bounce: float = 0.0
    zeta: float | None = None

    @property
    def effective_zeta(self) -> float:
        if self.zeta is not None:
            return max(0.35, float(self.zeta))
        return max(0.45, 1.0 - float(self.bounce))


def spring_curve(
    n_frames: int,
    *,
    duration: float = 0.30,
    bounce: float = 0.0,
    zeta: float | None = None,
    fps: int = BASE_FPS,
    start: float = 0.0,
    end: float = 1.0,
) -> np.ndarray:
    """Simulate a spring step response sampled at `fps`, returning `n_frames` values."""
    if n_frames <= 0:
        raise ValueError(f"n_frames must be positive, got {n_frames}")
    if n_frames == 1:
        return np.array([float(end)], dtype=np.float64)

    cfg = SpringConfig(duration=duration, bounce=bounce, zeta=zeta)
    damping_ratio = cfg.effective_zeta
    omega_n = 5.8 / max(1e-4, cfg.duration * damping_ratio)

    dt_frame = 1.0 / float(fps)
    substeps = 16
    dt = dt_frame / float(substeps)

    x = 0.0
    v = 0.0
    out = np.empty(n_frames, dtype=np.float64)
    out[0] = 0.0

    for frame_idx in range(1, n_frames):
        for _ in range(substeps):
            accel = (omega_n * omega_n) * (1.0 - x) - 2.0 * damping_ratio * omega_n * v
            v += accel * dt
            x += v * dt
        out[frame_idx] = x

    out[-1] = 1.0
    return float(start) + (float(end) - float(start)) * out


@dataclass(frozen=True, slots=True)
class CompanionPose:
    """Immutable procedural state for a single animation frame."""

    head_dx: float = 0.0
    head_dy: float = 0.0
    tilt: float = 0.0
    ear_twitch: float = 0.0
    ear_flatten: float = 0.0
    scale_breathe: float = 1.0
    blink: float = 0.0
    squint: float = 0.0
    grumpy: float = 0.0
    gaze_dx: float = 0.0
    gaze_dy: float = 0.0
    sparkle_angle: float = 0.0
    sparkle_pulse: float = 0.0
    hiss_pulse: float = 0.0
    vortex_morph: float = 0.0


@dataclass(frozen=True, slots=True)
class MotionTimeline:
    """Lightweight animation timeline storing unique poses + seq/rate reuse tables."""

    frames: tuple[CompanionPose, ...]
    seq: tuple[int, ...]
    rates: tuple[int, ...]
    default_rate: int = JIFFIES_PER_FRAME

    def validate(self) -> None:
        if not self.frames:
            raise ValueError("MotionTimeline.frames cannot be empty")
        if not self.seq or len(self.seq) != len(self.rates):
            raise ValueError("MotionTimeline.seq and rates must be non-empty and equal length")
        n = len(self.frames)
        for idx in self.seq:
            if not (0 <= idx < n):
                raise ValueError(f"Frame index {idx} out of range [0, {n})")
        for r in self.rates:
            if r <= 0:
                raise ValueError(f"Rate must be positive jiffies, got {r}")

    @property
    def unique_frame_count(self) -> int:
        return len(self.frames)

    @property
    def step_count(self) -> int:
        return len(self.seq)

    @property
    def total_jiffies(self) -> int:
        return int(sum(self.rates))

    @property
    def duration_seconds(self) -> float:
        return float(self.total_jiffies) / 60.0


def build_idle_blink_timeline(
    *,
    rest_jiffies: int = 84,
    squint: float = 0.0,
    gaze_dx: float = 0.0,
    gaze_dy: float = 0.0,
    breathe_amp: float = 0.025,
    fps: int = BASE_FPS,
) -> MotionTimeline:
    """Calm rest (reused via rate) -> natural soft blink + gentle spring breathe & tiny sway."""
    step_rate = jiffies_for_fps(fps)
    rest = CompanionPose(squint=squint, gaze_dx=gaze_dx, gaze_dy=gaze_dy)
    frames: list[CompanionPose] = [rest]
    seq: list[int] = [0]
    rates: list[int] = [int(rest_jiffies)]

    # Soft blink frame + gentle breathe-up
    blink_pose = CompanionPose(
        head_dy=0.005,
        tilt=-0.025,
        scale_breathe=1.0 - breathe_amp * 0.45,
        blink=1.0,
        squint=squint,
        gaze_dx=gaze_dx,
        gaze_dy=gaze_dy,
        sparkle_pulse=0.15,
    )
    frames.append(blink_pose)
    seq.append(1)
    rates.append(7)  # ~117ms crisp natural eye blink

    # Gentle spring settle back with subtle breathe/sway
    n_settle = _scale_curve_samples(7, fps)
    settle = spring_curve(n_settle, duration=0.24, zeta=0.92, fps=fps, start=1.0, end=0.0)
    for t_idx, v in enumerate(settle[1:-1]):
        phase = (t_idx + 1) / float(len(settle))
        breathe = breathe_amp * math.sin(math.pi * phase)
        frames.append(
            CompanionPose(
                head_dy=-0.005 * (breathe / max(breathe_amp, 1e-6)),
                tilt=0.032 * math.sin(math.pi * phase),
                scale_breathe=1.0 + breathe,
                blink=0.0,
                squint=squint,
                gaze_dx=gaze_dx,
                gaze_dy=gaze_dy,
                sparkle_pulse=0.35 * math.sin(math.pi * phase),
            )
        )
        seq.append(len(frames) - 1)
        rates.append(step_rate)

    # Secondary gentle breathing wave while eyes stay warmly open (reusing frame 0 as rest end)
    seq.append(0)
    rates.append(48)

    tl = MotionTimeline(frames=tuple(frames), seq=tuple(seq), rates=tuple(rates), default_rate=step_rate)
    tl.validate()
    return tl


def build_curious_tilt_timeline(
    *,
    rest_jiffies: int = 58,
    hold_jiffies: int = 22,
    tilt_rad: float = 0.125,
    gaze_dx: float = 0.0,
    gaze_dy: float = 0.0,
    fps: int = BASE_FPS,
) -> MotionTimeline:
    """Curious spring head-tilt + subtle gold sparkle twinkle (Help)."""
    step_rate = jiffies_for_fps(fps)
    rest = CompanionPose(gaze_dx=gaze_dx, gaze_dy=gaze_dy)
    frames: list[CompanionPose] = [rest]

    enter = spring_curve(_scale_curve_samples(7, fps), duration=0.24, zeta=0.88, fps=fps, start=0.0, end=1.0)
    for val in enter[1:]:
        f = float(val)
        frames.append(
            CompanionPose(
                head_dx=0.005 * f,
                head_dy=-0.008 * f,
                tilt=tilt_rad * f,
                scale_breathe=1.0 + 0.025 * f,
                gaze_dx=gaze_dx,
                gaze_dy=gaze_dy,
                sparkle_pulse=f,
                sparkle_angle=0.12 * f,
            )
        )

    peak_idx = len(frames) - 1
    seq: list[int] = [0] + list(range(1, peak_idx + 1))
    rates: list[int] = [int(rest_jiffies)] + [step_rate] * (peak_idx - 1) + [int(hold_jiffies)]

    exit_curve = spring_curve(_scale_curve_samples(6, fps), duration=0.20, zeta=0.94, fps=fps, start=1.0, end=0.0)
    for val in exit_curve[1:-1]:
        f = float(val)
        frames.append(
            CompanionPose(
                head_dx=0.005 * f,
                head_dy=-0.008 * f,
                tilt=tilt_rad * f,
                scale_breathe=1.0 + 0.025 * f,
                gaze_dx=gaze_dx,
                gaze_dy=gaze_dy,
                sparkle_pulse=f,
                sparkle_angle=0.12 * f,
            )
        )
        seq.append(len(frames) - 1)
        rates.append(step_rate)

    tl = MotionTimeline(frames=tuple(frames), seq=tuple(seq), rates=tuple(rates), default_rate=step_rate)
    tl.validate()
    return tl


def build_excited_bounce_timeline(
    *,
    rest_jiffies: int = 48,
    bounce_dy: float = -0.024,
    gaze_dx: float = 0.0,
    gaze_dy: float = 0.0,
    fps: int = BASE_FPS,
) -> MotionTimeline:
    """Friendly spring mini-hop + tilt + sparkle twinkle (Hand)."""
    step_rate = jiffies_for_fps(fps)
    rest = CompanionPose(gaze_dx=gaze_dx, gaze_dy=gaze_dy)
    frames: list[CompanionPose] = [rest]
    seq: list[int] = [0]
    rates: list[int] = [int(rest_jiffies)]

    up = spring_curve(_scale_curve_samples(5, fps), duration=0.16, zeta=0.88, fps=fps, start=0.0, end=1.0)
    for val in up[1:]:
        f = float(val)
        frames.append(
            CompanionPose(
                head_dy=bounce_dy * f,
                tilt=-0.065 * f,
                scale_breathe=1.0 + 0.045 * f,
                gaze_dx=gaze_dx,
                gaze_dy=gaze_dy,
                sparkle_pulse=f,
                sparkle_angle=0.15 * f,
            )
        )
        seq.append(len(frames) - 1)
        rates.append(step_rate)

    down = spring_curve(_scale_curve_samples(7, fps), duration=0.24, zeta=0.88, fps=fps, start=1.0, end=0.0)
    for val in down[1:-1]:
        f = float(val)
        frames.append(
            CompanionPose(
                head_dy=bounce_dy * f,
                tilt=-0.065 * f,
                scale_breathe=1.0 + 0.045 * f,
                gaze_dx=gaze_dx,
                gaze_dy=gaze_dy,
                sparkle_pulse=f,
                sparkle_angle=0.15 * f,
            )
        )
        seq.append(len(frames) - 1)
        rates.append(step_rate)

    tl = MotionTimeline(frames=tuple(frames), seq=tuple(seq), rates=tuple(rates), default_rate=step_rate)
    tl.validate()
    return tl


def build_swirl_timeline(
    *,
    n_frames: int = 30,
    rate: int | None = None,
    companion_sway: bool = True,
    fps: int = BASE_FPS,
) -> MotionTimeline:
    """Continuous linear 360-degree curved Gemini sparkle swirl loop (AppStarting)."""
    step_rate = jiffies_for_fps(fps) if rate is None else int(rate)
    total_frames = int(n_frames) * (int(fps) // 30) if rate is None else int(n_frames)
    frames: list[CompanionPose] = []
    for i in range(total_frames):
        theta = 2.0 * math.pi * (float(i) / float(total_frames))
        sway = math.sin(theta) if companion_sway else 0.0
        bob = math.cos(theta) if companion_sway else 0.0
        frames.append(
            CompanionPose(
                head_dy=0.008 * bob,
                tilt=0.055 * sway,
                scale_breathe=1.0 + 0.025 * bob,
                sparkle_angle=theta,
                sparkle_pulse=0.5 + 0.5 * math.sin(2.0 * theta),
            )
        )

    seq = tuple(range(total_frames))
    rates = tuple([step_rate] * total_frames)
    tl = MotionTimeline(frames=tuple(frames), seq=seq, rates=rates, default_rate=step_rate)
    tl.validate()
    return tl


def build_vortex_timeline(
    *,
    n_frames: int = 32,
    rate: int | None = None,
    vortex_morph: float = 1.0,
    fps: int = BASE_FPS,
) -> MotionTimeline:
    """Continuous linear 360-degree centered Gemini stardust vortex loop (Wait)."""
    step_rate = jiffies_for_fps(fps) if rate is None else int(rate)
    total_frames = int(n_frames) * (int(fps) // 30) if rate is None else int(n_frames)
    frames: list[CompanionPose] = []
    for i in range(total_frames):
        theta = 2.0 * math.pi * (float(i) / float(total_frames))
        pulse = 0.5 + 0.5 * math.sin(2.0 * theta)
        frames.append(
            CompanionPose(
                tilt=0.045 * math.sin(theta),
                scale_breathe=1.0 + 0.03 * math.sin(2.0 * theta),
                sparkle_angle=theta,
                sparkle_pulse=pulse,
                vortex_morph=float(vortex_morph),
            )
        )

    seq = tuple(range(total_frames))
    rates = tuple([step_rate] * total_frames)
    tl = MotionTimeline(frames=tuple(frames), seq=seq, rates=rates, default_rate=step_rate)
    tl.validate()
    return tl


def build_hiss_timeline(
    *,
    rest_jiffies: int = 44,
    peak_jiffies: int = 16,
    fps: int = BASE_FPS,
) -> MotionTimeline:
    """Cute grumpy/hiss reaction with subtle spring shiver and crimson spark pulse (No)."""
    step_rate = jiffies_for_fps(fps)
    rest = CompanionPose(
        ear_flatten=0.55,
        grumpy=1.0,
        hiss_pulse=0.50,
    )
    frames: list[CompanionPose] = [rest]

    curve = spring_curve(_scale_curve_samples(6, fps), duration=0.20, zeta=0.86, fps=fps, start=0.0, end=1.0)
    shiver_div = float(int(fps) // 30)
    for idx, val in enumerate(curve[1:]):
        v = float(val)
        shiver = 0.008 * math.sin(((idx + 1) / shiver_div) * math.pi)
        frames.append(
            CompanionPose(
                head_dx=-0.004 * v + shiver,
                head_dy=0.006 * v,
                tilt=-0.08 * v,
                ear_flatten=0.55 + 0.35 * v,
                scale_breathe=1.0 + 0.025 * v,
                grumpy=1.0,
                hiss_pulse=0.50 + 0.50 * v,
            )
        )

    peak_idx = len(frames) - 1
    forward = list(range(1, peak_idx + 1))
    backward = list(range(peak_idx - 1, 0, -1))
    seq = [0] + forward + backward
    rates = (
        [int(rest_jiffies)]
        + [step_rate] * (len(forward) - 1)
        + [int(peak_jiffies)]
        + [step_rate] * len(backward)
    )

    tl = MotionTimeline(frames=tuple(frames), seq=tuple(seq), rates=tuple(rates), default_rate=step_rate)
    tl.validate()
    return tl


def build_sparkle_idle_timeline(
    *,
    rest_jiffies: int = 96,
    fps: int = BASE_FPS,
) -> MotionTimeline:
    """Calm starlight breathe + subtle mini-star shimmer twist (Pure-Sparkle Arrow)."""
    step_rate = jiffies_for_fps(fps)
    rest = CompanionPose(scale_breathe=1.0, sparkle_angle=0.0, sparkle_pulse=0.0)
    frames: list[CompanionPose] = [rest]
    seq: list[int] = [0]
    rates: list[int] = [int(rest_jiffies)]

    up = spring_curve(_scale_curve_samples(9, fps), duration=0.30, zeta=0.95, fps=fps, start=0.0, end=1.0)
    for v in up[1:]:
        f = float(v)
        frames.append(
            CompanionPose(
                scale_breathe=1.0 + 0.065 * f,
                sparkle_angle=0.105 * f,
                sparkle_pulse=f,
            )
        )
        seq.append(len(frames) - 1)
        rates.append(step_rate)

    peak_idx = len(frames) - 1
    seq.append(peak_idx)
    rates.append(4)

    down = spring_curve(_scale_curve_samples(11, fps), duration=0.36, zeta=0.96, fps=fps, start=1.0, end=0.0)
    for v in down[1:-1]:
        f = float(v)
        frames.append(
            CompanionPose(
                scale_breathe=1.0 + 0.065 * f,
                sparkle_angle=0.105 * f,
                sparkle_pulse=f,
            )
        )
        seq.append(len(frames) - 1)
        rates.append(step_rate)

    tl = MotionTimeline(frames=tuple(frames), seq=tuple(seq), rates=tuple(rates), default_rate=step_rate)
    tl.validate()
    return tl


def build_sparkle_hand_timeline(
    *,
    rest_jiffies: int = 58,
    fps: int = BASE_FPS,
) -> MotionTimeline:
    """Steady pointing hand + soft curved Gemini sparkle twinkle bloom (Pure-Sparkle Hand)."""
    step_rate = jiffies_for_fps(fps)
    rest = CompanionPose(scale_breathe=1.0, sparkle_angle=0.0, sparkle_pulse=0.0)
    frames: list[CompanionPose] = [rest]
    seq: list[int] = [0]
    rates: list[int] = [int(rest_jiffies)]

    up = spring_curve(_scale_curve_samples(6, fps), duration=0.20, zeta=0.92, fps=fps, start=0.0, end=1.0)
    for v in up[1:]:
        f = float(v)
        frames.append(
            CompanionPose(
                scale_breathe=1.0 + 0.14 * f,
                sparkle_angle=0.18 * f,
                sparkle_pulse=f,
            )
        )
        seq.append(len(frames) - 1)
        rates.append(step_rate)

    down = spring_curve(_scale_curve_samples(8, fps), duration=0.26, zeta=0.94, fps=fps, start=1.0, end=0.0)
    for v in down[1:-1]:
        f = float(v)
        frames.append(
            CompanionPose(
                scale_breathe=1.0 + 0.14 * f,
                sparkle_angle=0.18 * f,
                sparkle_pulse=f,
            )
        )
        seq.append(len(frames) - 1)
        rates.append(step_rate)

    tl = MotionTimeline(frames=tuple(frames), seq=tuple(seq), rates=tuple(rates), default_rate=step_rate)
    tl.validate()
    return tl
