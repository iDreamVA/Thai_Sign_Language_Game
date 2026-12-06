"""Verify the live-to-training feature contract without accessing a webcam."""

import csv
import sys
import tempfile
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from itertools import count
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

import cv2
import numpy as np

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend.curriculum import Category, SignWord
from backend.sessions import LessonSessions
from backend.tracker import ProgressTracker
from tsl_core.camera import CAMERA_TARGET_FPS, FACE_INDICES, MJPG, POSE_INDICES, CapturedFrame, LandmarkTracker, WebcamCapture
from tsl_core.inference import SignPredictor
from tsl_core.preprocess import COORDINATE_COLUMNS, landmarks_to_tensor, read_landmark_csv
from tsl_core.sign_catalog import SignCatalog
from webcam_demo import desktop
from webcam_demo.recognition import LiveRecognitionSession, WordTestSession
from webcam_demo.word_test import WordTest


def landmark_list(count):
    return SimpleNamespace(landmark=[
        SimpleNamespace(x=i / 500, y=i / 600, z=-i / 700) for i in range(count)
    ])


def check_camera():
    image = np.array([[[31, 32, 33], [34, 35, 36]]], dtype=np.uint8)
    landmarks = SimpleNamespace(left_hand_landmarks=None, right_hand_landmarks=None,
                                pose_landmarks=None, face_landmarks=None)
    unavailable = Mock()
    unavailable.isOpened.return_value = False
    device = Mock()
    device.isOpened.return_value = True
    device.get.return_value = 0
    device.read.return_value = (True, image)
    detector = Mock()
    detector.process.return_value = landmarks
    with patch('tsl_core.camera.cv2.VideoCapture', side_effect=[unavailable, device]), \
            patch('tsl_core.camera.mp.solutions.holistic.Holistic', return_value=detector):
        with WebcamCapture(0) as capture:
            frame = capture.read()
            rgb = detector.process.call_args.args[0]
            assert (rgb > image[:, :, ::-1]).all()
            assert not rgb.flags.writeable
            np.testing.assert_array_equal(np.asarray(frame.preview()), image[:, ::-1, ::-1])
            bright = np.full_like(image, 150)
            device.read.return_value = (True, bright)
            for _ in range(8):
                capture.read()
            np.testing.assert_array_equal(detector.process.call_args.args[0], bright)
    device.set.assert_any_call(cv2.CAP_PROP_FPS, CAMERA_TARGET_FPS)
    unavailable.release.assert_called_once()
    device.release.assert_called_once()
    detector.close.assert_called_once()
    device.reset_mock()
    with patch('tsl_core.camera.cv2.VideoCapture', return_value=device), \
            patch('tsl_core.camera.mp.solutions.holistic.Holistic', side_effect=RuntimeError('startup failed')):
        try:
            with WebcamCapture(0):
                raise AssertionError('Capture opened without a detector')
        except RuntimeError as exc:
            assert str(exc) == 'startup failed'
    device.release.assert_called_once()


def check_camera_fps():
    image = np.zeros((480, 640, 3), dtype=np.uint8)
    original_format = cv2.VideoWriter_fourcc(*'YUY2')
    right_hand = landmark_list(21)
    for point in right_hand.landmark:
        point.x += 0.3
    landmarks = SimpleNamespace(left_hand_landmarks=landmark_list(21), right_hand_landmarks=right_hand,
                                pose_landmarks=None, face_landmarks=None)
    holistic = Mock()
    holistic.process.return_value = landmarks
    for mjpg_fps in (30, 10):
        selected_format = original_format
        now = 0.0

        def set_property(prop, value):
            nonlocal selected_format
            if prop == cv2.CAP_PROP_FOURCC:
                selected_format = value
            return True

        def camera_time():
            nonlocal now
            now += 1 / (mjpg_fps if selected_format == MJPG else 15)
            return now

        device = Mock()
        device.read.return_value = (True, image)
        device.set.side_effect = set_property
        device.get.side_effect = lambda prop: selected_format
        restored_device = Mock()
        restored_device.read.return_value = (True, image)
        devices = iter((device, restored_device))

        def open_device(*_):
            nonlocal selected_format
            selected_format = original_format
            return next(devices)

        output = StringIO()
        with patch('tsl_core.camera.cv2.VideoCapture', side_effect=open_device) as open_camera, \
                patch('tsl_core.camera.time.perf_counter', side_effect=camera_time), \
                patch('tsl_core.camera.create_holistic', return_value=holistic), redirect_stderr(output):
            with WebcamCapture(0) as capture:
                device.set.assert_any_call(cv2.CAP_PROP_FOURCC, MJPG)
                assert open_camera.call_count == (1 if mjpg_fps == 30 else 2)
                if mjpg_fps == 10:
                    device.release.assert_called_once()
                with patch('tsl_core.camera.time.perf_counter', side_effect=count(0, 0.5)):
                    for _ in range(11):
                        capture.read()
        expected_camera_fps = 30 if mjpg_fps == 30 else 15
        assert (f'camera at startup {expected_camera_fps:.1f} | MediaPipe input 2.0 | target 30'
                in output.getvalue())

    unavailable_mode = Mock()
    unavailable_mode.read.return_value = (False, None)
    working_mode = Mock()
    working_mode.read.return_value = (True, image)
    with patch('tsl_core.camera.cv2.VideoCapture', side_effect=[unavailable_mode, working_mode]), \
            patch('tsl_core.camera.create_holistic', return_value=holistic):
        with WebcamCapture(0) as capture:
            assert capture.read().image is image
    unavailable_mode.release.assert_called_once()
    assert all(call.args[0] != cv2.CAP_PROP_FPS for call in working_mode.set.call_args_list)


def check_crossing_hands():
    def hand(x, direction):
        return SimpleNamespace(landmark=[
            SimpleNamespace(x=x + direction * (i % 4) * 0.01, y=0.6 - i * 0.004, z=0)
            for i in range(21)
        ])

    def capture(left, right):
        return SimpleNamespace(left_hand_landmarks=left, right_hand_landmarks=right,
                               pose_landmarks=None, face_landmarks=None)

    left, right = hand(0.51, -1), hand(0.49, 1)
    seen_right = hand(0.44, 1)
    frames = [capture(hand(0.4, -1), hand(0.6, 1)), capture(hand(0.46, -1), hand(0.54, 1)),
              capture(right, left), capture(None, seen_right), capture(None, seen_right),
              capture(None, seen_right)]
    duplicate = SimpleNamespace(multi_hand_landmarks=[hand(0.443, 1)],
                                multi_handedness=[SimpleNamespace(classification=[SimpleNamespace(label='Right')])])
    image = np.full((16, 16, 3), 140, dtype=np.uint8)
    with patch('tsl_core.camera.create_holistic') as holistic, patch('tsl_core.camera.mp.solutions.hands.Hands') as detector:
        holistic.return_value.process.side_effect = frames
        detector.return_value.process.return_value = duplicate
        tracker = LandmarkTracker()
        try:
            tracker.process(image, 0)
            tracker.process(image, 0.05)
            crossed, _ = tracker.process(image, 0.10)
            assert crossed.landmarks.left_hand_landmarks is left
            assert crossed.landmarks.right_hand_landmarks is right
            missing, recovered = tracker.process(image, 0.15)
            assert not recovered and np.isnan(missing.coordinates[:21]).all()
            assert missing.landmarks.right_hand_landmarks is seen_right
            tracker.process(image, 0.20)
            detector.return_value.process.assert_called_once()
            tracker.process(image, 0.34)
            assert detector.return_value.process.call_count == 2
        finally:
            tracker.close()


def check_live_session(coordinates, target):
    predictor = Mock()
    prediction = {'sign_id': target['sign_id'], 'thai': target['thai'],
                  'raw_sign_id': target['sign_id'], 'raw_confidence': 0.8,
                  'rejected_low_confidence': False}
    predictor.predict_landmarks.return_value = prediction
    session = LiveRecognitionSession(predictor, 0.5, {target['sign_id']})
    frame = SimpleNamespace(captured_at=0, coordinates=coordinates, has_hands=True)
    for now in (0, 0.25, 0.5, 0.625):
        frame.captured_at = now
        session.update(frame)
    predictor.predict_landmarks.assert_called_once()
    np.testing.assert_array_equal(predictor.predict_landmarks.call_args.args[1], [0, 250, 500])
    assert session.view.word == target['thai'] and session.view.confidence_percent == 80
    predictor.predict_landmarks.return_value = {**prediction, 'raw_sign_id': 'null_act'}
    frame.captured_at = 0.875
    session.update(frame)
    assert session.view.word == 'ไม่พบคำในหมวดนี้'
    frame.captured_at = 1.625
    frame.has_hands = False
    session.update(frame)
    assert session.view.status.startswith('ยังไม่พบมือ') and session.view.word == 'รอเริ่มทำท่า'
    session.reset(1.625)
    assert session.view.status == 'ยกมือแล้วเริ่มทำท่าใหม่'


def check_score_only(target, class_count, image, landmarks):
    test = WordTest(target, 3, 0.5, None, 0, 0)
    predictor = Mock()
    session = WordTestSession(predictor, test, score_only=True)
    output = StringIO()
    with redirect_stdout(output):
        for now, probability in ((0, 0), (3, 0.234), (6, 1)):
            scores = [0.0] * class_count
            scores[0] = 1 - probability
            scores[target['index']] = probability
            matched = probability == 1
            sign_id = target['sign_id'] if matched else 'null_act'
            predictor.predict_landmarks.return_value = {
                'sign_id': sign_id, 'thai': target['thai'] if matched else 'ไม่พบรูปท่า',
                'raw_sign_id': sign_id, 'raw_confidence': max(scores),
                'rejected_low_confidence': False, 'probabilities': scores,
            }
            session.reset(now)
            session.update(CapturedFrame(image, now + 1.5, landmarks))
            session.update(CapturedFrame(image, now + 2, landmarks))
    assert output.getvalue().splitlines() == ['0.0%', '23.4%', '100.0%']
    assert session.view.test_result == '100.0%' and test.complete and test.path is None


def check_target_cli(directory, target, predictor, image, landmarks):
    args = ['desktop', '--target', target['sign_id'], '--window-seconds', '0.5', '--trials', '1',
            '--results-dir', directory, '--save-landmarks']
    with patch.object(sys, 'argv', args), patch.object(desktop, 'SignPredictor', return_value=predictor), \
            patch.object(desktop, 'create_window') as window, redirect_stdout(StringIO()):
        desktop.main()
        window.return_value.run.assert_called_once()
        session = window.call_args.args[3]
        session.reset(0)
        session.update(CapturedFrame(image, 1.5, landmarks))
        session.update(CapturedFrame(image, 2.0, landmarks))
    [result] = Path(directory).glob('*_word_test.csv')
    with result.open(encoding='utf-8-sig', newline='') as stream:
        [row] = list(csv.DictReader(stream))
    with result.with_name(row['landmark_file']).open(encoding='utf-8-sig', newline='') as stream:
        header, first, second = csv.reader(stream)
        assert header == ['t_ms', *COORDINATE_COLUMNS]
        assert [float(first[0]), float(second[0])] == [0, 500]
        stream.seek(0)
        coordinates = CapturedFrame(image, 0, landmarks).coordinates
        expected = landmarks_to_tensor(np.stack([coordinates, coordinates]), 4, [0, 500])
        np.testing.assert_allclose(read_landmark_csv(stream, 4), expected)


def check_web_sessions(directory, image):
    first, second = SignWord(1, 'สวัสดี'), SignWord(2, 'ขอบคุณ')
    category = Category(1, 'greetings', 'ทักทาย', [first, second])
    path = Path(directory) / 'progress.json'
    model = Mock()
    model.evaluate.return_value = {'result': {'score': 0.8}, 'state': 'predicted'}
    sessions = LessonSessions(model, ProgressTracker(path))
    learning = sessions.start_learning(category, '127.0.0.1')
    quiz = sessions.start_quiz(category, '127.0.0.1')
    assert LessonSessions(model, ProgressTracker(path)).learning_for('127.0.0.1') is None
    assert learning.evaluate_practice(image)['isPass']
    assert model.evaluate.call_args.args[3] is learning
    assert learning.next_word() is second and quiz.current_word is first
    assert quiz.check_answer(image)['status'] == 'PASSED'
    assert model.evaluate.call_args.args[3] is quiz
    assert sessions.start_learning(category, '127.0.0.1').current_word is first
    model.reset.assert_called_once_with(learning)
    assert ProgressTracker(path).get_category_progress('127.0.0.1', category) == {
        'learnedCount': 1, 'quizzedCount': 1, 'totalWords': 2, 'isCompleted': False,
    }


def main():
    result = SimpleNamespace(left_hand_landmarks=landmark_list(21), right_hand_landmarks=None,
                             pose_landmarks=landmark_list(33), face_landmarks=landmark_list(468))
    image = np.zeros((1, 1, 3), dtype=np.uint8)
    coordinates = CapturedFrame(image, 0, result).coordinates
    assert coordinates.shape == (54, 3)
    assert np.isnan(coordinates[21:42]).all()
    np.testing.assert_allclose(coordinates[42:48, 0], np.array(POSE_INDICES) / 500)
    np.testing.assert_allclose(coordinates[48:54, 0], np.array(FACE_INDICES) / 500)
    sequence = np.stack([coordinates] * 12)
    tensor = landmarks_to_tensor(sequence, 48, np.arange(12) * 100)
    assert tensor.shape == (48, 216) and np.isfinite(tensor).all()
    assert not tensor[:, 63:126].any() and not tensor[:, 183:204].any()
    predictor = SignPredictor()
    prediction = predictor.predict_landmarks(sequence, np.arange(12) * 100)
    assert prediction['sign_id'] in {item['sign_id'] for item in predictor.metadata['classes']}
    assert 0 <= prediction['raw_confidence'] <= 1
    assert len(prediction['probabilities']) == len(predictor.metadata['classes'])
    assert np.isclose(sum(prediction['probabilities']), 1.0)
    catalog = SignCatalog(predictor.metadata)
    groups = catalog.grouped_classes()
    counts = {name: len(items) for name, items in groups.items()}
    assert counts == {
        'greetings': 4, 'questions': 3, 'family': 10, 'daily': 6, 'feelings': 8,
        'places': 4, 'time': 4, 'life': 4, 'food': 3, 'communication': 5,
    } and max(counts.values()) <= 10
    assert [item['sign_id'] for item in groups['family'][:2]] == ['ฉัน_var_1', 'ฉัน_var_2']
    assert {item['thai'] for item in groups['communication']} == {'ภาษามือ', 'หูหนวก', 'ถาม', 'เรียก', 'อย่า'}
    assert [item['thai'] for item in groups['greetings']] == ['สวัสดี', 'สบายดี', 'ขอบคุณ', 'ขอโทษ']
    assert sorted(item['index'] for items in groups.values() for item in items) == [
        item['index'] for item in predictor.metadata['classes']
        if item['index'] != predictor.metadata['null_index']
    ]
    assert groups['family'][-1] == catalog.resolve_target('แมว')
    target = catalog.resolve_target('ขอบคุณ')
    assert target['sign_id'] == 'ขอบคุณ_เปิดมือสองข้าง'
    check_score_only(target, len(predictor.metadata['classes']), image, result)
    with tempfile.TemporaryDirectory() as directory:
        check_target_cli(directory, target, predictor, image, result)
        check_web_sessions(directory, image)
    try:
        catalog.resolve_target('ฉัน')
    except ValueError:
        pass
    else:
        raise AssertionError('Ambiguous Thai word was accepted')
    with tempfile.TemporaryDirectory() as directory:
        test = WordTest(target, 2, 0.5, directory, 0, 0)
        test.start(0)
        assert test.capture(0.5, coordinates)[0] == 'countdown'
        assert test.capture(1.5, coordinates)[0] == 'recording'
        assert test.capture(1.8, coordinates)[0] == 'recording'
        assert test.capture(2.0, coordinates)[0] == 'ready'
        assert test.capture(2.1, coordinates)[0] == 'idle'
        test.predict(predictor)
        scores = [0.0] * len(predictor.metadata['classes'])
        scores[target['index']] = 1.0
        correct = {'sign_id': target['sign_id'], 'thai': target['thai'],
                   'raw_sign_id': target['sign_id'], 'raw_confidence': 1.0,
                   'rejected_low_confidence': False, 'probabilities': scores}
        assert test.save_result(correct)['matched'] == 1
        incorrect = {**correct, 'sign_id': 'null_act', 'thai': 'ไม่พบรูปท่า'}
        trial_predictor = Mock()
        trial_predictor.predict_landmarks.return_value = incorrect
        session = WordTestSession(trial_predictor, test)
        session.reset(3)
        session.update(CapturedFrame(image, 3.5, result))
        assert '1.0 วินาที' in session.view.status
        for now in (4.5, 4.8, 5.0):
            session.update(CapturedFrame(image, now, result))
        assert 'ทายไม่ตรงคำเป้าหมาย' in session.view.test_result
        assert session.view.word == incorrect['thai'] and '50.0%' in session.view.test_summary
        trial_predictor.predict_landmarks.assert_called_once()
        assert test.complete and '50.0%' in test.summary()
        test.start(6)
        assert not test.active
        with test.path.open(encoding='utf-8-sig', newline='') as stream:
            saved = list(csv.DictReader(stream))
        assert len(saved) == 2 and [row['matched'] for row in saved] == ['1', '0']
        invalid = WordTest(target, 1, 0.5, directory, 0, 0)
        invalid.start(0)
        missing = np.full((54, 3), np.nan)
        invalid.capture(1.5, missing)
        invalid.capture(1.8, missing)
        assert invalid.capture(2.0, missing)[0] == 'invalid'
        assert not invalid.results and not invalid.path.exists()
        invalid.start(3)
        invalid.capture(4.5, coordinates)
        assert invalid.capture(5.3, coordinates)[0] == 'invalid'
    check_camera()
    check_camera_fps()
    check_crossing_hands()
    check_live_session(coordinates, target)
    print('PASS: exact landmark order, missing-hand masks, preprocessing, exported model prediction')
    print('PASS: themed model vocabulary, both variants of ฉัน, and the 10-sign limit')
    print('PASS: target resolution, countdown, separate trials, correct/wrong outcomes, CSV and invalid captures')
    print('PASS: --target --save-landmarks writes a model-readable CSV linked from the trial result')
    print('PASS: separate web sessions, stream cleanup on restart and progress persistence')
    print('PASS: score-only trials print only the target score from 0.0% to 100.0%')
    print('PASS: shared capture, cleanup on startup failure, and independent live and trial sessions')
    print('PASS: stable hand sides when crossing, no duplicate masks, and throttled failed recovery')


if __name__ == '__main__':
    main()
