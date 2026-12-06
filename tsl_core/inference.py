import json
from pathlib import Path

import torch

from .config import DEFAULT_MODEL_DIR
from .preprocess import COORDINATE_COLUMNS, INPUT_FEATURES, landmarks_to_tensor, read_landmark_csv


def read_model_metadata(model_dir):
    return json.loads((Path(model_dir) / 'metadata.json').read_text(encoding='utf-8'))


class SignPredictor:
    def __init__(self, model_dir=DEFAULT_MODEL_DIR):
        model_dir = Path(model_dir)
        self.metadata = read_model_metadata(model_dir)
        torch.set_num_threads(min(torch.get_num_threads(), 4))
        self.model = torch.jit.load(str(model_dir / "model.torchscript.pt"), map_location="cpu").eval()
        self.validate_webcam_model()

    @torch.inference_mode()
    def validate_webcam_model(self):
        metadata = self.metadata
        if metadata['coordinate_columns'] != COORDINATE_COLUMNS or metadata['input_features'] != INPUT_FEATURES:
            raise ValueError('Model landmark layout differs from this webcam extractor')
        if metadata['sequence_frames'] < 2 or not metadata['classes']:
            raise ValueError('Invalid model metadata')
        if [item['index'] for item in metadata['classes']] != list(range(len(metadata['classes']))):
            raise ValueError('Class indexes are not in model-output order')
        logits = self.model(torch.zeros(1, metadata['sequence_frames'], INPUT_FEATURES))
        if logits.shape != (1, len(metadata['classes'])) or not torch.isfinite(logits).all():
            raise ValueError('Model output does not match metadata')

    @torch.inference_mode()
    def _predict(self, sequence):
        probabilities = self.model(torch.from_numpy(sequence).unsqueeze(0)).softmax(dim=1)[0]
        confidence, index = probabilities.max(dim=0)
        index, confidence = index.item(), confidence.item()
        labels = self.metadata["classes"]
        accepted = confidence >= self.metadata["confidence_threshold"]
        chosen = labels[index] if accepted else labels[self.metadata["null_index"]]
        return {
            "sign_id": chosen["sign_id"], "thai": chosen["thai"],
            "raw_sign_id": labels[index]["sign_id"], "raw_confidence": confidence,
            "rejected_low_confidence": not accepted,
            "probabilities": probabilities.tolist(),
        }

    def predict_csv(self, path):
        with Path(path).open(encoding="utf-8-sig", newline="") as stream:
            return self._predict(read_landmark_csv(stream, self.metadata["sequence_frames"]))

    def predict_landmarks(self, coordinates, time_ms=None):
        return self._predict(landmarks_to_tensor(coordinates, self.metadata["sequence_frames"], time_ms))
