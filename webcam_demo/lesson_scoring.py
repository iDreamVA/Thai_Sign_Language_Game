"""Compare a recorded attempt with reference clips for the lesson's sign."""

from dataclasses import dataclass

import numpy as np

from tsl_core.preprocess import INPUT_FEATURES, landmarks_to_tensor


class InsufficientTracking(ValueError):
    """The camera did not see enough of the signer to score the clip."""


def hand_features(sequence):
    xyz = sequence[:, :162].reshape(-1, 54, 3)
    found = sequence[:, 162:] > 0.5
    if found[:, 42:44].all(axis=1).mean() < 0.5:
        raise InsufficientTracking("ให้เห็นไหล่ทั้งสองข้างในภาพแล้วลองใหม่")

    hands = xyz[:, :42].reshape(-1, 2, 21, 3)
    valid = found[:, :42].reshape(-1, 2, 21)
    local = hands - hands[:, :, :1]
    palms = np.linalg.norm(local[:, :, 9, :2], axis=-1)
    visible = valid[:, :, 0] & valid[:, :, 9] & (valid.sum(axis=-1) >= 10) & (palms > 0.025)
    if visible.any(axis=1).mean() < 0.35:
        raise InsufficientTracking("ให้เห็นรูปมือชัดเจนระหว่างทำท่าแล้วลองใหม่")
    shape = np.clip(local / np.maximum(palms, 0.025)[..., None, None], -4, 4)
    return hands[:, :, 0, :2], shape, valid, visible


def alignment_cost(attempt, reference):
    wrists, shape, valid, visible = attempt
    ref_wrists, ref_shape, ref_valid, ref_visible = reference
    both = visible[:, None] & ref_visible[None]
    either = visible[:, None] | ref_visible[None]
    joint = valid[:, None] & ref_valid[None]
    shape_sq = np.square(shape[:, None] - ref_shape[None]).sum(axis=-1)
    matched_joints = joint.sum(axis=-1)
    shape_error = np.sqrt((shape_sq * joint).sum(axis=-1) / matched_joints.clip(1))
    position_error = np.linalg.norm(wrists[:, None] - ref_wrists[None], axis=-1)
    hand_count = either.sum(axis=-1).clip(1)
    # A hand missing on just one side of the comparison contributes the maximum cost.
    shape_cost = np.where(both & (matched_joints >= 8), shape_error.clip(0, 1), either).sum(axis=-1) / hand_count
    position_cost = np.where(both, position_error.clip(0, 1), either).sum(axis=-1) / hand_count
    local_cost = (shape_cost + position_cost) / 2

    n = len(wrists)
    band = max(1, round(0.2 * n))
    cost = np.full((n + 1, n + 1), np.inf)
    path_length = np.zeros((n + 1, n + 1), dtype=int)
    shape_sum = np.zeros_like(cost)
    position_sum = np.zeros_like(cost)
    cost[0, 0] = 0
    for i in range(1, n + 1):
        for j in range(max(1, i - band), min(n, i + band) + 1):
            prev = min(((i - 1, j - 1), (i - 1, j), (i, j - 1)), key=cost.__getitem__)
            path_length[i, j] = path_length[prev] + 1
            cost[i, j] = cost[prev] + local_cost[i - 1, j - 1]
            shape_sum[i, j] = shape_sum[prev] + shape_cost[i - 1, j - 1]
            position_sum[i, j] = position_sum[prev] + position_cost[i - 1, j - 1]
    length = path_length[n, n]
    return cost[n, n] / length, shape_sum[n, n] / length, position_sum[n, n] / length


def nearest_reference(attempt, references):
    return min((alignment_cost(attempt, reference) for reference in references), key=lambda parts: parts[0])


def choose_cutoff(positive, negative):
    values = np.unique(np.concatenate([positive, negative]))
    candidates = np.r_[1e-6, (values[:-1] + values[1:]) / 2, values[-1]]
    scores = [(np.mean(positive <= d) + np.mean(negative > d)) / 2 for d in candidates]
    return float(max(candidates[int(np.argmax(scores))], 1e-6))


@dataclass(frozen=True)
class LessonScore:
    similarity: float
    distance: float
    handshape_error: float
    position_error: float
    within_cutoff: bool


class LessonScorer:
    def __init__(self, path):
        with np.load(path, allow_pickle=False) as bank:
            sign_ids, cutoffs = bank["sign_ids"].tolist(), bank["cutoffs"]
            templates, owners = bank["templates"], bank["owners"]
        if (not sign_ids or len(set(sign_ids)) != len(sign_ids)
                or templates.ndim != 3 or templates.shape[1] < 2 or templates.shape[2] != INPUT_FEATURES
                or not np.isfinite(templates).all() or owners.shape != (len(templates),)
                or set(owners) != set(range(len(sign_ids))) or cutoffs.shape != (len(sign_ids),)
                or not np.isfinite(cutoffs).all() or not ((cutoffs > 0) & (cutoffs <= 1)).all()):
            raise ValueError("ไฟล์ท่าอ้างอิงไม่ตรงกับรูปแบบที่ Notebook ส่งออก")
        self.frames = templates.shape[1]
        self.references = {
            sign_id: [hand_features(sequence) for sequence in templates[owners == i]]
            for i, sign_id in enumerate(sign_ids)
        }
        self.cutoffs = dict(zip(sign_ids, cutoffs))

    def score(self, sign_id, coordinates, timestamps_ms=None):
        sequence = landmarks_to_tensor(coordinates, self.frames, timestamps_ms)
        distance, shape_error, position_error = nearest_reference(
            hand_features(sequence), self.references[sign_id],
        )
        cutoff = self.cutoffs[sign_id]
        # The display scale maps an exact match to 100 and the calibrated cutoff to 60.
        similarity = 100 * 0.60 ** (distance / cutoff)
        return LessonScore(float(similarity), float(distance), float(shape_error),
                           float(position_error), bool(distance <= cutoff))
