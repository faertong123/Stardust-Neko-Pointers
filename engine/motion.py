"""30 FPS & 60 FPS calm, razor-sharp, zero-jelly continuous motion engine (uniform step rates)."""

from __future__ import annotations

from dataclasses import dataclass
import math

BASE_FPS: int = 30
SUPPORTED_FPS: tuple[int, ...] = (30, 60)
JIFFIES_PER_FRAME: int = 2  # 60 Hz Windows cursor tick / 30 FPS = 2 jiffies per frame


def jiffies_for_fps(fps: int) -> int:
    """Return Windows ANI jiffies per active frame (2 for 30 FPS, 1 for 60 FPS)."""
    if fps not in SUPPORTED_FPS:
        raise ValueError(f"Unsupported fps={fps!r}; expected one of {SUPPORTED_FPS}")
    return 60 // int(fps)


def _scale_half_steps(n_30: int, fps: int) -> int:
    """Scale half-cycle unique sample count from 30 FPS to `fps`."""
    if fps == 30:
        return max(3, int(n_30))
    return max(3, (int(n_30) - 1) * (int(fps) // 30) + 1)


def _smooth01(u: float) -> float:
    """C2-continuous cosine ease from 0 -> 1 with zero velocity at both endpoints."""
    c = max(0.0, min(1.0, float(u)))
    return 0.5 - 0.5 * math.cos(math.pi * c)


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
    motion_offset: float = 0.0


@dataclass(frozen=True, slots=True)
class MotionTimeline:
    """Animation timeline storing unique poses + uniform-rate seq/rate reuse tables."""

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


def build_pingpong_timeline(half_frames: list[CompanionPose], *, fps: int = BASE_FPS) -> MotionTimeline:
    """Build a seamless C2-continuous ping-pong loop with uniform per-step jiffy rate."""
    step_rate = jiffies_for_fps(fps)
    k = len(half_frames)
    if k < 2:
        raise ValueError("half_frames must have at least 2 frames")
    seq = tuple(list(range(k)) + list(range(k - 2, 0, -1)))
    rates = tuple([step_rate] * len(seq))
    tl = MotionTimeline(frames=tuple(half_frames), seq=seq, rates=rates, default_rate=step_rate)
    tl.validate()
    return tl


def build_idle_blink_timeline(*, fps: int = BASE_FPS) -> MotionTimeline:
    """Calm 3.0s cycle: razor-steady avatar (zero tilt/scale jelly!) + soft SDF sparkle twinkle + 1 gentle blink."""
    step_rate = jiffies_for_fps(fps)
    k = 23 if fps == 30 else 46  # 44 steps @ 30fps / 90 steps @ 60fps = 1.5s per twinkle wave -> 2 waves = 3.0s

    open_frames: list[CompanionPose] = []
    for i in range(k):
        e = _smooth01(i / float(k - 1))
        open_frames.append(
            CompanionPose(
                # Zero head_dx/dy/tilt/scale_breathe -> razor-sharp borderless avatar!
                blink=0.0,
                sparkle_angle=0.36 * e,
                sparkle_pulse=e,
            )
        )

    # ONE gentle 100ms blink tucked cleanly once per 3.0s cycle (peak 6 steps @ 60fps / 3 @ 30fps)
    frames: list[CompanionPose] = list(open_frames)
    blink_map: dict[int, int] = {}
    blink_start = k - (3 if fps == 30 else 4)
    for bi in range(blink_start, k):
        p = open_frames[bi]
        blink_map[bi] = len(frames)
        frames.append(
            CompanionPose(
                blink=1.0,
                sparkle_angle=p.sparkle_angle,
                sparkle_pulse=p.sparkle_pulse,
            )
        )

    half_up = list(range(k))
    half_down = list(range(k - 2, 0, -1))
    wave_open = half_up + half_down
    wave_blink = [blink_map.get(idx, idx) for idx in half_up] + [blink_map.get(idx, idx) for idx in half_down]
    seq = tuple(wave_open + wave_blink)
    rates = tuple([step_rate] * len(seq))
    tl = MotionTimeline(frames=tuple(frames), seq=seq, rates=rates, default_rate=step_rate)
    tl.validate()
    return tl


def build_curious_tilt_timeline(*, fps: int = BASE_FPS) -> MotionTimeline:
    """Calm steady Help cursor + gentle 1.2s gold starlight twinkle (zero wobble!)."""
    return build_gentle_breathe_timeline(n_half_30=19, fps=fps)


def build_excited_bounce_timeline(*, fps: int = BASE_FPS) -> MotionTimeline:
    """Calm steady Hand / Grab cursor + gentle 1.2s sparkle twinkle (zero wobble!)."""
    return build_gentle_breathe_timeline(n_half_30=19, fps=fps)


def build_squeeze_timeline(*, fps: int = BASE_FPS) -> MotionTimeline:
    """Calm steady Grabbing fist + gentle 1.2s sparkle twinkle (zero wobble!)."""
    return build_gentle_breathe_timeline(n_half_30=19, fps=fps)


def build_swirl_timeline(
    *,
    n_frames: int = 30,
    rate: int | None = None,
    companion_sway: bool = False,
    fps: int = BASE_FPS,
) -> MotionTimeline:
    """Continuous linear 360-degree curved Gemini sparkle swirl loop (AppStarting) with steady avatar core."""
    step_rate = jiffies_for_fps(fps) if rate is None else int(rate)
    total_frames = int(n_frames) * (int(fps) // 30) if rate is None else int(n_frames)
    frames: list[CompanionPose] = []
    for i in range(total_frames):
        theta = 2.0 * math.pi * (float(i) / float(total_frames))
        pulse = 0.5 + 0.5 * math.sin(2.0 * theta)
        frames.append(
            CompanionPose(
                # Keep avatar razor-sharp & steady; let the orbiting sparkles provide silky 60fps life!
                sparkle_angle=theta,
                sparkle_pulse=pulse,
                motion_offset=pulse,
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
    """Continuous linear 360-degree centered Gemini stardust vortex loop (Wait) with steady avatar core."""
    step_rate = jiffies_for_fps(fps) if rate is None else int(rate)
    total_frames = int(n_frames) * (int(fps) // 30) if rate is None else int(n_frames)
    frames: list[CompanionPose] = []
    for i in range(total_frames):
        theta = 2.0 * math.pi * (float(i) / float(total_frames))
        pulse = 0.5 + 0.5 * math.sin(2.0 * theta)
        frames.append(
            CompanionPose(
                sparkle_angle=theta,
                sparkle_pulse=pulse,
                vortex_morph=float(vortex_morph),
                motion_offset=pulse,
            )
        )
    seq = tuple(range(total_frames))
    rates = tuple([step_rate] * total_frames)
    tl = MotionTimeline(frames=tuple(frames), seq=seq, rates=rates, default_rate=step_rate)
    tl.validate()
    return tl


def build_hiss_timeline(*, fps: int = BASE_FPS) -> MotionTimeline:
    """Calm 1.3s crimson aura glow breathing for No (zero shaking / zero jelly)."""
    k = _scale_half_steps(20, fps)  # 39 @ 60fps -> 76 steps = 1.27s
    half: list[CompanionPose] = []
    for i in range(k):
        e = _smooth01(i / float(k - 1))
        half.append(
            CompanionPose(
                grumpy=1.0,
                hiss_pulse=0.15 + 0.85 * e,
                sparkle_angle=0.28 * e,
                sparkle_pulse=e,
            )
        )
    return build_pingpong_timeline(half, fps=fps)


def build_gentle_breathe_timeline(
    *,
    n_half_30: int = 19,
    fps: int = BASE_FPS,
    **_unused,
) -> MotionTimeline:
    """Rock-steady tool/avatar core + silky calm 1.2s–1.4s SDF starlight pulse."""
    k = _scale_half_steps(n_half_30, fps)
    half: list[CompanionPose] = []
    for i in range(k):
        e = _smooth01(i / float(k - 1))
        half.append(
            CompanionPose(
                sparkle_angle=0.35 * e,
                sparkle_pulse=e,
                motion_offset=e,
            )
        )
    return build_pingpong_timeline(half, fps=fps)


def build_resize_pulse_timeline(*, fps: int = BASE_FPS) -> MotionTimeline:
    """Rock-steady resize arrows (hotspot never drifts!) + gentle SDF sparkle twinkle."""
    return build_gentle_breathe_timeline(n_half_30=19, fps=fps)


def build_forward_loop_timeline(*, total_30: int = 36, fps: int = BASE_FPS) -> MotionTimeline:
    """Continuous 0 -> 1 forward loop (no ping-pong reversal) with smooth C2 sparkle pulse."""
    step_rate = jiffies_for_fps(fps)
    total_frames = int(total_30) * (int(fps) // 30)
    frames: list[CompanionPose] = []
    for i in range(total_frames):
        phase = float(i) / float(total_frames)
        pulse = 0.5 - 0.5 * math.cos(2.0 * math.pi * phase)
        frames.append(
            CompanionPose(
                sparkle_angle=0.35 * pulse,
                sparkle_pulse=pulse,
                motion_offset=phase,
            )
        )
    seq = tuple(range(total_frames))
    rates = tuple([step_rate] * total_frames)
    tl = MotionTimeline(frames=tuple(frames), seq=seq, rates=rates, default_rate=step_rate)
    tl.validate()
    return tl


def build_pan_orbit_timeline(*, fps: int = BASE_FPS) -> MotionTimeline:
    """Continuous 1.2s smooth 360-degree compass sparkle orbit (PanCenter) with steady core."""
    step_rate = jiffies_for_fps(fps)
    total_frames = 24 if fps == 30 else 48
    frames: list[CompanionPose] = []
    for i in range(total_frames):
        theta = 2.0 * math.pi * (float(i) / float(total_frames))
        pulse = 0.5 + 0.5 * math.sin(2.0 * theta)
        frames.append(
            CompanionPose(
                sparkle_angle=theta,
                sparkle_pulse=pulse,
                motion_offset=pulse,
            )
        )
    seq = tuple(range(total_frames))
    rates = tuple([step_rate] * total_frames)
    tl = MotionTimeline(frames=tuple(frames), seq=seq, rates=rates, default_rate=step_rate)
    tl.validate()
    return tl


def build_pan_glide_timeline(*, fps: int = BASE_FPS) -> MotionTimeline:
    """Smooth continuous 0->1 forward shimmer wave for directional autoscroll (PanUp/Down/Left/Right)."""
    step_rate = jiffies_for_fps(fps)
    total_frames = 18 if fps == 30 else 36
    frames: list[CompanionPose] = []
    for i in range(total_frames):
        phase = float(i) / float(total_frames)
        pulse = 0.5 + 0.5 * math.sin(2.0 * math.pi * phase)
        frames.append(
            CompanionPose(
                sparkle_angle=0.35 * pulse,
                sparkle_pulse=pulse,
                motion_offset=phase,
            )
        )
    seq = tuple(range(total_frames))
    rates = tuple([step_rate] * total_frames)
    tl = MotionTimeline(frames=tuple(frames), seq=seq, rates=rates, default_rate=step_rate)
    tl.validate()
    return tl


def build_sparkle_idle_timeline(*, fps: int = BASE_FPS) -> MotionTimeline:
    """Calm 1.6s slow starlight breath for Pure-Sparkle Arrow."""
    k = _scale_half_steps(25, fps)  # 49 @ 60fps -> 96 steps = 1.6s
    half: list[CompanionPose] = []
    for i in range(k):
        e = _smooth01(i / float(k - 1))
        half.append(
            CompanionPose(
                sparkle_angle=0.32 * e,
                sparkle_pulse=e,
                motion_offset=e,
            )
        )
    return build_pingpong_timeline(half, fps=fps)


def build_sparkle_hand_timeline(*, fps: int = BASE_FPS) -> MotionTimeline:
    """Calm 1.3s curved Gemini sparkle shimmer for Pure-Sparkle Hand."""
    k = _scale_half_steps(20, fps)  # 39 @ 60fps -> 76 steps = 1.27s
    half: list[CompanionPose] = []
    for i in range(k):
        e = _smooth01(i / float(k - 1))
        half.append(
            CompanionPose(
                sparkle_angle=0.40 * e,
                sparkle_pulse=e,
                motion_offset=e,
            )
        )
    return build_pingpong_timeline(half, fps=fps)
