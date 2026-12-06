"""Finger shape features shared by the notebook and landmark diagnostics."""

import torch


FINGER_NAMES = ("โป้ง", "ชี้", "กลาง", "นาง", "ก้อย")
FINGER_CHAINS = tuple(tuple(range(start, start + 4)) for start in (1, 5, 9, 13, 17))
FINGER_FEATURES_PER_HAND = 5 * 6 + 2 * 4


def finger_geometry(hands, mask, chains):
    """Return per-finger shape, and four thumb-to-tip distances with validity masks."""
    wrist, middle = hands[..., 0, :], hands[..., 9, :]
    forward = middle - wrist
    size = torch.linalg.vector_norm(forward, dim=-1, keepdim=True)
    forward = forward / size.clamp_min(1e-6)
    across = hands[..., 5, :] - hands[..., 17, :]
    across = across - (across * forward).sum(dim=-1, keepdim=True) * forward
    width = torch.linalg.vector_norm(across, dim=-1, keepdim=True)
    across = across / width.clamp_min(1e-6)
    normal = torch.linalg.cross(across, forward, dim=-1)
    palm_valid = (mask[..., 0] & mask[..., 5] & mask[..., 9] & mask[..., 17]
                  & (size[..., 0] > 1e-4) & (width[..., 0] > 1e-4))

    digits = hands.index_select(-2, chains.flatten()).unflatten(-2, (5, 4))
    seen = mask.index_select(-1, chains.flatten()).unflatten(-1, (5, 4))
    bones = digits[..., 1:, :] - digits[..., :-1, :]
    lengths = torch.linalg.vector_norm(bones, dim=-1)
    base, tip = digits[..., 0, :], digits[..., -1, :]
    reach = tip - base
    straightness = torch.linalg.vector_norm(reach, dim=-1) / lengths.sum(dim=-1).clamp_min(1e-6)
    axes = torch.stack((across, forward, normal), dim=-1)
    local_reach = (reach @ axes) / size.clamp_min(1e-6)[..., None]
    base_direction = base - wrist[..., None, :]
    base_norm = torch.linalg.vector_norm(base_direction, dim=-1)
    base_angle = (base_direction * bones[..., 0, :]).sum(dim=-1)
    base_angle = base_angle / (base_norm * lengths[..., 0]).clamp_min(1e-8)
    valid = palm_valid[..., None] & seen.all(dim=-1) & (lengths > 1e-4).all(dim=-1) & (base_norm > 1e-4)
    per_finger = torch.cat((straightness.clamp(0, 1)[..., None], local_reach.clamp(-4, 4),
                            base_angle.clamp(-1, 1)[..., None]), dim=-1)
    per_finger = torch.cat((torch.where(valid[..., None], per_finger, 0.0),
                            valid.to(hands.dtype)[..., None]), dim=-1)

    tip_valid = seen[..., -1]
    pinch_valid = palm_valid[..., None] & tip_valid[..., :1] & tip_valid[..., 1:]
    distance = torch.linalg.vector_norm(tip[..., 1:, :] - tip[..., :1, :], dim=-1)
    distance = (distance / size.clamp_min(1e-6)).clamp(0, 4)
    pinch = torch.cat((torch.where(pinch_valid, distance, 0.0), pinch_valid.to(hands.dtype)), dim=-1)
    return per_finger, pinch


def main():
    import argparse
    import sys
    from pathlib import Path

    if not __package__:
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from tsl_core.preprocess import read_landmark_csv

    parser = argparse.ArgumentParser(description="Inspect estimated finger pose for saved clips")
    parser.add_argument("clips", type=Path, nargs="+")
    parser.add_argument("--frames", type=int, default=30)
    args = parser.parse_args()
    for clip in args.clips:
        with clip.open(encoding="utf-8-sig", newline="") as stream:
            frame_data = torch.from_numpy(read_landmark_csv(stream, args.frames))
        points = frame_data[:, :126].unflatten(-1, (2, 21, 3))
        mask = frame_data[:, 162:204].unflatten(-1, (2, 21)) > 0.5
        fingers, _ = finger_geometry(points, mask, torch.tensor(FINGER_CHAINS))
        print(clip)
        for side, hand in zip(("ซ้าย", "ขวา"), fingers.unbind(dim=1)):
            for name, frames in zip(FINGER_NAMES, hand.unbind(dim=1)):
                observed = frames[:, -1] > 0.5
                label = f"มือ{side} นิ้ว{name} เห็นจุดใช้คำนวณ {int(observed.sum())}/{len(frames)} เฟรม"
                if observed.any():
                    straightness, _, reach, _, _, _ = frames[observed].median(dim=0).values.tolist()
                    label += f" · ความตรง {straightness:.2f} · ระยะยื่นตามแกนฝ่ามือ {reach:.2f}"
                print(label)


if __name__ == "__main__":
    main()
