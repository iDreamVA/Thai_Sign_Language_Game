"""Tk window for the webcam application."""

import tkinter as tk
from tkinter import messagebox, ttk

from PIL import ImageTk

from .webcam_app import WebcamApp


class TkWebcamApp(WebcamApp):
    def __init__(self, capture, session):
        super().__init__(capture, session)
        self._root = tk.Tk()
        self._labels = {}
        self._confidence_bar = None
        self._frame_error = None

    def _build_window(self):
        root = self._root
        target = self._session.target
        seconds = self._session.seconds
        root.title('ฝึกตามท่าอ้างอิง' if self._session.is_lesson else 'ทดลองภาษามือไทย · MediaPipe + LSTM')
        root.option_add('*Font', ('Tahoma', 11))
        root.protocol('WM_DELETE_WINDOW', root.quit)
        root.bind('<Escape>', lambda event: root.quit())
        root.bind('<space>', lambda event: self._reset())
        container = ttk.Frame(root, padding=16)
        container.pack(fill='both', expand=True)
        self._preview = ttk.Label(container)
        self._preview.grid(row=0, column=0, sticky='nsew')
        panel = ttk.Frame(container, padding=(20, 0, 0, 0))
        panel.grid(row=0, column=1, sticky='n')
        if target is not None:
            ttk.Label(panel, text=f"คำเป้าหมาย {target['thai']}", font=('Tahoma', 18),
                      wraplength=320).pack(anchor='w', pady=8)
            if not self._session.score_only:
                ttk.Label(panel, text=target['sign_id'], wraplength=320).pack(anchor='w')
        if not self._session.score_only:
            heading = 'ผลเทียบกับท่าอ้างอิง' if self._session.is_lesson else 'ท่าที่โมเดลทำนาย'
            ttk.Label(panel, text=heading, font=('Tahoma', 16)).pack(anchor='w', pady=(12, 16))
            self._label(panel, 'word', font=('Tahoma', 28), wraplength=320).pack(anchor='w')
            self._label(panel, 'confidence', font=('Tahoma', 20)).pack(anchor='w', pady=16)
            self._confidence_bar = ttk.Progressbar(panel, maximum=100, length=300)
            self._confidence_bar.pack(anchor='w')
            self._label(panel, 'sign_id', wraplength=320).pack(anchor='w', pady=(12, 24))
        self._label(panel, 'status', wraplength=320).pack(anchor='w')
        if not self._session.score_only:
            self._label(panel, 'timing').pack(anchor='w', pady=12)
        if target is not None:
            self._label(panel, 'test_result', font=('Tahoma', 14), wraplength=320).pack(anchor='w')
            if not self._session.score_only:
                self._label(panel, 'test_summary', wraplength=320).pack(anchor='w', pady=8)
        ttk.Label(panel, text=f'ทำครั้งละหนึ่งท่าในช่วงประมาณ {seconds:g} วินาที\nให้เห็นใบหน้า ไหล่ และมือทั้งสองข้าง',
                  wraplength=320).pack(anchor='w', pady=12)
        if not self._session.score_only:
            note = 'เปอร์เซ็นต์แสดงความคล้ายกับท่าอ้างอิง' if self._session.is_lesson else 'เปอร์เซ็นต์คือความมั่นใจของคำทำนาย'
            ttk.Label(panel, text=note, wraplength=320).pack(anchor='w', pady=8)
        button_text = 'เริ่มรอบทดสอบ (Space)' if target is not None else 'เริ่มจับท่าใหม่ (Space)'
        ttk.Button(panel, text=button_text, command=self._reset).pack(fill='x', pady=(20, 8))
        ttk.Button(panel, text='ปิดกล้อง (Esc)', command=root.quit).pack(fill='x')

    def _label(self, parent, field, **options):
        label = ttk.Label(parent, text=getattr(self._session.view, field), **options)
        self._labels[field] = label
        return label

    def _display(self, frame):
        self._preview_image = ImageTk.PhotoImage(frame.preview(show_pose=True), master=self._root)
        self._preview.configure(image=self._preview_image)
        view = self._session.view
        for field, label in self._labels.items():
            text = getattr(view, field)
            if label['text'] != text:
                label.configure(text=text)
        if self._confidence_bar is not None:
            self._confidence_bar['value'] = view.confidence_percent

    def _tick(self):
        try:
            self._update_frame('preview')
        except Exception as exc:
            self._frame_error = exc
            self._root.quit()
            return
        self._root.after(10, self._tick)

    def run(self):
        try:
            self._build_window()
            with self._capture:
                self._root.after(0, self._tick)
                self._root.mainloop()
            if self._frame_error is not None:
                messagebox.showerror('เกิดข้อผิดพลาด', str(self._frame_error), parent=self._root)
        except Exception as exc:
            messagebox.showerror('เริ่มโปรแกรมไม่ได้', str(exc), parent=self._root)
            raise
        finally:
            self._root.destroy()
