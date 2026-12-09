"""Selection Actions — GUI / global-hook application (resident tool).

This is the only module that imports tkinter and pynput. All testable
logic lives in core.py / config.py / translate.py / platforms.py.

Behaviour (unchanged from the original single-file tool):
- Drag-select text anywhere -> a small popup appears near the cursor
  with 翻訳 / 検索 / コピー buttons.
- Right-clicking while text is selected re-shows the popup.
- Translation direction is automatic: Japanese -> English, anything
  else -> Japanese.
- Quit with Ctrl+Alt+Q.

Selection capture:
- Windows: by sending Ctrl+C and reading the clipboard; the previous
  clipboard content is restored afterwards.
- Linux/X11: by reading the X11 PRIMARY selection, which a drag
  selection populates directly — no Ctrl+C is sent and the CLIPBOARD
  is never touched. If PRIMARY is empty/unavailable it falls back to
  the Ctrl+C method above. Native Wayland is NOT supported (pynput
  global hooks cannot work there); main() refuses to start and says so.

Additions in this OSS version:
- Settings and custom actions come from config.json (see config.py).
- The popup tries to show the translation inline (unofficial gtx
  endpoint, background thread). The 翻訳 button still opens Google
  Translate in the browser and is always available as the fallback.
- Processes listed in "excluded_processes" are skipped (best effort —
  see the platform_windows / platform_linux modules).
"""

import os
import sys
import threading
import time
import webbrowser

import tkinter as tk
from pynput import keyboard, mouse

from .config import default_config_path, is_excluded, load_config
from .core import build_search_url, build_translate_url, expand_template
from .platforms import WAYLAND_WARNING, choose_capture_method, is_wayland_session
from .translate import fetch_translation

# Platform-specific foreground-process detection (best effort; returns
# None when unknown, and None never blocks a capture). Dispatched here so
# the rest of the app — and any external caller — can keep using the
# single name ``foreground_process_name``.
if sys.platform == "win32":
    from .platform_windows import foreground_process_name
elif sys.platform.startswith("linux"):
    from .platform_linux import foreground_process_name
else:

    def foreground_process_name():
        return None


def _popup_font():
    """Popup font: Yu Gothic UI on Windows, a CJK-capable sans on Linux
    (Tk substitutes a default sans if the named family is missing)."""
    if sys.platform == "win32":
        return ("Yu Gothic UI", 10)
    if sys.platform.startswith("linux"):
        return ("Noto Sans CJK JP", 10)
    return ("sans", 10)


def _base_dir() -> str:
    """Directory that holds config.json: the exe's dir when frozen,
    otherwise the project root (the parent of this package)."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class SelectionActions:
    def __init__(self, config=None):
        self.config = config if config is not None else load_config(
            default_config_path(_base_dir())
        )

        self.root = tk.Tk()
        self.root.withdraw()

        self.kb = keyboard.Controller()
        self.popup = None
        self.popup_text = ""
        self.popup_shown_at = 0.0
        self.popup_xy = (0, 0)
        self.popup_size = (0, 0)
        self.last_selection = ""
        self.last_selection_at = 0.0

        self._press_pos = None
        self._lock = threading.Lock()
        # Incremented on every show/dismiss so a slow inline-translation
        # thread never writes into a newer (or already closed) popup.
        self._popup_gen = 0
        self._trans_label = None

    # ---------- クリップボード ----------
    def _clip_get(self):
        try:
            return self.root.clipboard_get()
        except tk.TclError:
            return None

    def _clip_set(self, text):
        self.root.clipboard_clear()
        if text:
            self.root.clipboard_append(text)
        self.root.update()

    def _primary_get(self):
        """Current X11 PRIMARY selection text, or None if unavailable.

        Linux/X11 only in practice: on other platforms tkinter raises
        TclError (no PRIMARY concept) and this returns None.
        """
        try:
            return self.root.selection_get(selection="PRIMARY")
        except tk.TclError:
            return None

    def capture_selection(self):
        """選択中のテキストを取得する。

        Linux/X11: a drag selection already populates PRIMARY, so read
        it directly — no Ctrl+C is sent and the CLIPBOARD is untouched.
        Falls back to the Ctrl+C method when PRIMARY is empty.
        Windows (and the Linux fallback): _capture_via_ctrl_c().
        """
        if sys.platform.startswith("linux"):
            with self._lock:
                primary = self._primary_get()
            if choose_capture_method(primary) == "primary":
                return primary
        return self._capture_via_ctrl_c()

    def _capture_via_ctrl_c(self):
        """選択中のテキストを Ctrl+C 経由で取得する。元のクリップボードは復元する。"""
        with self._lock:
            old = self._clip_get()
            self._clip_set("")  # 空にしてからコピーし、変化で判定する
            self.kb.press(keyboard.Key.ctrl)
            self.kb.press("c")
            self.kb.release("c")
            self.kb.release(keyboard.Key.ctrl)

            got = None
            deadline = time.time() + self.config["capture_timeout_sec"]
            while time.time() < deadline:
                cur = self._clip_get()
                if cur:
                    got = cur
                    break
                time.sleep(0.03)

            # 元のクリップボードに戻す（コピーはポップアップのボタンで明示的に行う）
            self._clip_set(old if old is not None else "")
            return got

    # ---------- 除外プロセス ----------
    def _capture_allowed(self):
        excluded = self.config["excluded_processes"]
        if not excluded:
            return True
        name = foreground_process_name()
        if name is None:
            # 判定できない場合は止めない（ベストエフォート。README 参照）
            return True
        return not is_excluded(name, excluded)

    # ---------- ポップアップ ----------
    def show_popup(self, text, x, y):
        self.dismiss_popup()
        self._popup_gen += 1
        gen = self._popup_gen
        self.popup_text = text
        self.popup_shown_at = time.time()
        self.popup_xy = (x, y)
        self.last_selection = text
        self.last_selection_at = time.time()

        win = tk.Toplevel(self.root)
        self.popup = win
        win.overrideredirect(True)
        win.attributes("-topmost", True)
        win.configure(bg="#222222")

        frame = tk.Frame(win, bg="#222222", padx=4, pady=3)
        frame.pack()

        def btn(label, cmd):
            b = tk.Button(
                frame, text=label, command=cmd,
                bg="#333333", fg="#ffffff", activebackground="#555555",
                activeforeground="#ffffff", relief="flat", padx=10, pady=3,
                font=_popup_font(),
            )
            b.pack(side="left", padx=2)
            return b

        btn("翻訳", self.action_translate)
        btn("検索", self.action_search)
        btn("コピー", self.action_copy)
        for action in self.config["custom_actions"]:
            btn(action["name"], self._make_custom_action(action))
        btn("✕", self.dismiss_popup)

        # インライン翻訳の結果表示エリア
        self._trans_label = tk.Label(
            win, text="", bg="#222222", fg="#dddddd",
            font=_popup_font(), justify="left",
            wraplength=380, padx=8, pady=0,
        )
        self._trans_label.pack(fill="x")

        self._place_popup(win, x, y)
        win.after(int(self.config["popup_ttl_sec"] * 1000), self._dismiss_if_same)

        if self.config["inline_translate"]:
            self._trans_label.config(text="翻訳中…", fg="#999999")
            self._place_popup(win, x, y)
            threading.Thread(
                target=self._inline_translate_worker,
                args=(gen, text),
                daemon=True,
            ).start()

    def _place_popup(self, win, x, y):
        win.update_idletasks()
        w, h = win.winfo_width(), win.winfo_height()
        self.popup_size = (w, h)
        sx = min(x + 8, self.root.winfo_screenwidth() - w - 4)
        sy = max(4, y - h - 10)
        win.geometry(f"+{max(4, sx)}+{sy}")

    def _inline_translate_worker(self, gen, text):
        result = fetch_translation(
            text, timeout=self.config["translate_timeout_sec"]
        )
        self.root.after(0, lambda: self._show_inline_result(gen, result))

    def _show_inline_result(self, gen, result):
        if gen != self._popup_gen or self.popup is None or self._trans_label is None:
            return
        if result:
            display = result if len(result) <= 500 else result[:500] + "…"
            self._trans_label.config(text=display, fg="#dddddd")
        else:
            # 失敗時はブラウザで開く従来動作（「翻訳」ボタン）へ誘導する
            self._trans_label.config(
                text="翻訳を取得できませんでした（「翻訳」ボタンでブラウザ表示）",
                fg="#999999",
            )
        x, y = self.popup_xy
        self._place_popup(self.popup, x, y)

    def _dismiss_if_same(self):
        if self.popup is not None and time.time() - self.popup_shown_at >= self.config["popup_ttl_sec"] - 0.5:
            self.dismiss_popup()

    def dismiss_popup(self):
        self._popup_gen += 1
        if self.popup is not None:
            try:
                self.popup.destroy()
            except tk.TclError:
                pass
            self.popup = None
        self._trans_label = None

    # ---------- アクション ----------
    def action_translate(self):
        # 従来動作：Google翻訳をブラウザで開く（インライン翻訳のフォールバック）
        webbrowser.open(build_translate_url(self.popup_text, self.config["max_url_text"]))
        self.dismiss_popup()

    def action_search(self):
        webbrowser.open(build_search_url(self.popup_text, self.config["max_url_text"]))
        self.dismiss_popup()

    def action_copy(self):
        self._clip_set(self.popup_text)
        self.dismiss_popup()

    def _make_custom_action(self, action):
        def run():
            try:
                url = expand_template(
                    action["url"], self.popup_text, self.config["max_url_text"]
                )
            except ValueError:
                return
            webbrowser.open(url)
            self.dismiss_popup()

        return run

    # ---------- マウス監視 ----------
    def on_click(self, x, y, button, pressed):
        if button == mouse.Button.left:
            if pressed:
                self._press_pos = (x, y)
                # ポップアップ外をクリックしたら閉じる
                if self.popup is not None:
                    px, py = self.popup_xy
                    pw, ph = self.popup_size
                    if not (px - 10 <= x <= px + pw + 10 and py - ph - 10 <= y <= py + 20):
                        self.root.after(0, self.dismiss_popup)
            else:
                if self._press_pos is not None:
                    dx = abs(x - self._press_pos[0])
                    dy = abs(y - self._press_pos[1])
                    self._press_pos = None
                    if dx >= self.config["drag_threshold_px"] or dy >= self.config["drag_threshold_px"]:
                        threading.Thread(
                            target=self._after_drag, args=(x, y), daemon=True
                        ).start()
        elif button == mouse.Button.right and pressed:
            # 選択範囲の右クリック：選択を拾い直してポップアップを出す
            threading.Thread(target=self._on_right_click, args=(x, y), daemon=True).start()

    def _after_drag(self, x, y):
        time.sleep(0.05)
        if not self._capture_allowed():
            return
        text = self.capture_selection()
        if text and text.strip():
            self.root.after(0, lambda: self.show_popup(text, x, y))

    def _on_right_click(self, x, y):
        time.sleep(0.05)
        if not self._capture_allowed():
            return
        text = self.capture_selection()
        if text and text.strip():
            self.root.after(0, lambda: self.show_popup(text, x, y))

    # ---------- 終了ホットキー ----------
    def on_hotkey(self):
        self.root.after(0, self.root.destroy)

    def run(self):
        mouse_listener = mouse.Listener(on_click=self.on_click)
        mouse_listener.start()

        hotkey_listener = keyboard.GlobalHotKeys({"<ctrl>+<alt>+q": self.on_hotkey})
        hotkey_listener.start()

        print("Selection Actions 起動中… 終了は Ctrl+Alt+Q")
        try:
            self.root.mainloop()
        finally:
            mouse_listener.stop()
            hotkey_listener.stop()


def main():
    if sys.platform.startswith("linux") and is_wayland_session(os.environ):
        # pynput's global hooks do not work under native Wayland, and
        # XWayland does not expose global input — refuse loudly instead
        # of starting up half-broken. An X11 session is required.
        print(WAYLAND_WARNING, file=sys.stderr)
        sys.exit(1)
    config = load_config(default_config_path(_base_dir()))
    SelectionActions(config).run()


if __name__ == "__main__":
    main()
