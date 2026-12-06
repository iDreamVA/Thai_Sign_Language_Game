"""Run a local webcam with the exported TSL-51 LSTM model."""

import argparse
import os
import sys
from contextlib import contextmanager, nullcontext
from pathlib import Path

import numpy as np

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tsl_core.camera import WebcamCapture, create_holistic, extract_coordinates
from tsl_core.config import DEFAULT_MODEL_DIR, WINDOW_SECONDS
from tsl_core.inference import SignPredictor, read_model_metadata
from tsl_core.preprocess import INPUT_FEATURES
from tsl_core.sign_catalog import CATEGORIES, MODEL_VARIANT_NOTES, SignCatalog
from webcam_demo.lesson_scoring import LessonScorer
from webcam_demo.recognition import LiveRecognitionSession, WordTestSession
from webcam_demo.word_test import WordTest


APP_DIR = Path(__file__).resolve().parent


def print_category(category, classes):
    title, _ = CATEGORIES[category]
    names = ', '.join(dict.fromkeys(item['thai'] for item in classes))
    print(f"{category} | {title} | {len(classes)} ท่า | {names or '—'}", flush=True)


@contextmanager
def quiet_webcam_stderr():
    # MediaPipe writes native diagnostics directly to stderr.
    fd = sys.stderr.fileno()
    with open(os.devnull, 'w') as quiet:
        original = os.dup(fd)
        try:
            os.dup2(quiet.fileno(), fd)
            yield
        finally:
            os.dup2(original, fd)
            os.close(original)


def create_window(parser, ui, capture, session):
    # CLI checks must also work when Windows blocks the optional Tk DLLs.
    if ui != 'opencv':
        try:
            from webcam_demo.tk_ui import TkWebcamApp
            return TkWebcamApp(capture, session)
        except Exception as exc:
            if ui == 'tk':
                parser.exit(1, f'Tk window unavailable: {exc}\nUse --ui opencv for the webcam window.\n')
            if not session.score_only:
                print(f'Tk window unavailable: {exc}\nUsing the OpenCV webcam window.', flush=True)
    from webcam_demo.opencv_ui import OpenCVWebcamApp
    return OpenCVWebcamApp(capture, session)


def build_parser():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--model-dir', type=Path, default=DEFAULT_MODEL_DIR)
    parser.add_argument('--camera', type=int, default=0)
    parser.add_argument('--ui', choices=('auto', 'tk', 'opencv'), default='auto',
                        help='Window backend; auto uses OpenCV if Tk cannot load')
    parser.add_argument('--window-seconds', type=float, default=WINDOW_SECONDS)
    parser.add_argument('--self-check', action='store_true', help='Check model and landmark pipeline without opening the camera')
    parser.add_argument('--list-words', action='store_true',
                        help='List model sign IDs and usage notes for the selected category')
    parser.add_argument('--list-categories', action='store_true',
                        help='List category names, Thai words and supported sign counts')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--category', choices=CATEGORIES, help='Recognize only words from this category')
    mode.add_argument('--target', help='Thai target word or exact sign_id for one-word testing')
    parser.add_argument('--references', type=Path,
                        help='Use a lesson reference bank (.npz) to score the selected target')
    parser.add_argument('--score-only', action='store_true',
                        help='Print only the target score per valid webcam trial, without saving CSV')
    parser.add_argument('--trials', type=int, default=10, help='Number of separately recorded target trials')
    parser.add_argument('--results-dir', type=Path, default=APP_DIR / 'sessions')
    parser.add_argument('--save-landmarks', action='store_true',
                        help='Save landmark CSVs for target trials in the results directory')
    return parser


class DesktopApplication:
    """Assemble the camera, window, and selected recognition session."""

    def __init__(self, argv=None):
        self._parser = build_parser()
        self._args = self._parser.parse_args(argv)
        self._validate_options()

    def _validate_options(self):
        args, parser = self._args, self._parser
        target_mode = args.target and not (args.self_check or args.list_words or args.list_categories)
        if not 0.5 <= args.window_seconds <= 10:
            parser.error('--window-seconds must be between 0.5 and 10')
        if args.trials < 1:
            parser.error('--trials must be at least 1')
        if args.score_only and not target_mode:
            parser.error('--score-only requires --target in webcam mode')
        if args.references is not None and not target_mode:
            parser.error('--references requires --target in webcam mode')
        if args.save_landmarks and (not target_mode or args.score_only or args.references is not None):
            parser.error('--save-landmarks requires a standard --target trial')

    def run(self):
        args = self._args
        metadata = read_model_metadata(args.model_dir)
        catalog = SignCatalog(metadata)
        if args.list_categories:
            for category, items in catalog.grouped_classes().items():
                print_category(category, items)
            return
        classes = catalog.grouped_classes()[args.category] if args.category else catalog.classes
        if args.list_words:
            self._print_words(classes)
            return
        if args.category and not classes:
            self._parser.error(f'โมเดลนี้ไม่มีคำในหมวด {args.category} ใช้ --list-categories เพื่อดูหมวดที่มีคำ')
        target = self._resolve_target(catalog)
        if args.self_check:
            self._self_check(SignPredictor(args.model_dir))
            return

        if target is not None:
            session = self._target_session(target, metadata['confidence_threshold'])
        else:
            predictor = SignPredictor(args.model_dir)
            sign_ids = None
            if args.category:
                print_category(args.category, classes)
                sign_ids = {item['sign_id'] for item in classes}
            session = LiveRecognitionSession(predictor, args.window_seconds, sign_ids)

        window = create_window(self._parser, args.ui, WebcamCapture(args.camera), session)
        if target is not None and not args.score_only:
            print(f"ทดสอบคำ {target['thai']} ({target['sign_id']}) จำนวน {args.trials} รอบ กด Space เพื่อเริ่ม", flush=True)
        with quiet_webcam_stderr() if args.score_only else nullcontext():
            window.run()

    def _print_words(self, classes):
        for item in classes:
            sign_id = item['sign_id']
            note = MODEL_VARIANT_NOTES.get(sign_id) if self._args.category else None
            suffix = f'\t{note}' if note else ''
            print(f"{item['thai']}\t{sign_id}{suffix}")

    def _resolve_target(self, catalog):
        if not self._args.target:
            return None
        try:
            return catalog.resolve_target(self._args.target)
        except ValueError as exc:
            self._parser.error(str(exc))

    def _target_session(self, target, threshold):
        args = self._args
        predictor = None
        lesson_scorer = None
        if args.references is None:
            predictor = SignPredictor(args.model_dir)
        else:
            try:
                lesson_scorer = LessonScorer(args.references)
            except (OSError, TypeError, ValueError, KeyError) as exc:
                self._parser.error(f'เปิดไฟล์ท่าอ้างอิงไม่ได้: {exc}')
            if target['sign_id'] not in lesson_scorer.references:
                self._parser.error(f'ไฟล์นี้ไม่มีท่าอ้างอิงสำหรับ {target["sign_id"]}')
        output_dir = None if args.score_only else args.results_dir
        test = WordTest(target, args.trials, args.window_seconds, output_dir,
                        args.camera, threshold, save_landmarks=args.save_landmarks)
        return WordTestSession(predictor, test, score_only=args.score_only, lesson_scorer=lesson_scorer)

    @staticmethod
    def _self_check(predictor):
        with create_holistic() as detector:
            blank = detector.process(np.zeros((480, 640, 3), dtype=np.uint8))
            assert np.isnan(extract_coordinates(blank)).all()
        print(f"OK: MediaPipe, TorchScript, {len(predictor.metadata['classes'])} classes, "
              f"{predictor.metadata['sequence_frames']} frames, {INPUT_FEATURES} features")


def main():
    DesktopApplication().run()


if __name__ == '__main__':
    main()
