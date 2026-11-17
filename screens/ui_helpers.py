# screens/ui_helpers.py
import tkinter as tk
from core.game_data import format_number


class ChuruHoverLabel(tk.Label):
    """평소엔 축약형(K, M, B)을 보여주고 마우스 호버 시 정확한 수치를 표시하는 라벨"""

    def __init__(self, parent, data, normal_fmt, hover_fmt, **kwargs):
        super().__init__(parent, **kwargs)
        self.data = data
        self.normal_fmt = normal_fmt
        self.hover_fmt = hover_fmt
        self.is_hovered = False

        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)

    def _on_enter(self, event=None):
        self.is_hovered = True
        self.refresh()

    def _on_leave(self, event=None):
        self.is_hovered = False
        self.refresh()

    def refresh(self):
        if self.is_hovered:
            raw = f"{self.data.churu:,.3f}" if isinstance(
                self.data.churu, (int, float)) else str(self.data.churu)
            self.config(text=self.hover_fmt.format(raw))
        else:
            self.config(text=self.normal_fmt.format(
                format_number(self.data.churu)))


class AutoResetLabel(tk.Label):
    """일시적인 상태 메시지를 띄운 뒤 일정 시간 후 기본 문구로 자동 복구하는 라벨"""

    def __init__(self, parent, default_text, default_fg="#333333", default_bg=None, **kwargs):
        if default_bg:
            kwargs["bg"] = default_bg
        super().__init__(parent, text=default_text, fg=default_fg, **kwargs)
        self.default_text = default_text
        self.default_fg = default_fg
        self.default_bg = default_bg or self.cget("bg")
        self._reset_id = None

    def show_temp(self, text, fg=None, bg=None, duration_ms=3000):
        self.cancel_reset()
        self.config(
            text=text,
            fg=fg or self.default_fg,
            bg=bg or self.default_bg
        )
        if duration_ms:
            self._reset_id = self.after(duration_ms, self.reset_now)

    def reset_now(self):
        self.cancel_reset()
        self.config(text=self.default_text,
                    fg=self.default_fg, bg=self.default_bg)

    def cancel_reset(self):
        if self._reset_id:
            self.after_cancel(self._reset_id)
            self._reset_id = None
