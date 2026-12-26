# -*- coding: utf-8 -*-
"""生日快乐 App —— Kivy 版（可在 Android 运行）
主页显示蛋糕 + 逐句祝福语，等待几秒后切到“生日快乐”大字幕并播放生日歌。
"""
import os
import struct
import math
import wave
import tempfile
from threading import Thread

from kivy.app import App
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.widget import Widget
from kivy.graphics import Color, Ellipse, Rectangle, RoundedRectangle, Line
from kivy.clock import Clock
from kivy.core.audio import SoundLoader
from kivy.utils import platform


# ----------------- 祝福语 -----------------
BLESSINGS = [
    "🎂 愿你岁岁常欢愉",
    "🌟 愿你年年皆胜意",
    "🎉 所有的美好都奔你而来",
    "💖 愿你被这个世界温柔以待",
    "🥳 今天你最大，快乐无极限",
]

BIRTHDAY_SONG_ASSETS = "birthday.wav"

# ----------------- 12月29日 历史上的今天 -----------------
HISTORY_TODAY = [
    ("1968年", "南京长江大桥全面建成通车，是当时我国自行设计建造的最大桥梁"),
    ("1950年", "毛泽东所著《实践论》正式发表"),
    ("1899年", "无产阶级革命家、开国元帅聂荣臻诞生"),
    ("1919年", "日食观测实验成功验证了爱因斯坦的广义相对论"),
    ("1892年", "爱迪生获得无线电（收音机）相关专利"),
    ("1845年", "得克萨斯并入美国，成为美国第28个州"),
    ("2005年", "我国决定废止延续两千多年的农业税"),
]


# ----------------- 生成生日歌 WAV -----------------
def make_birthday_wav(path):
    """用真实《生日快乐》旋律合成一段 WAV。"""
    sr = 44100
    # 简谱: G G A G C B | G G A G D C
    # 音名 -> 频率
    notes = {
        "G4": 392.00, "A4": 440.00, "B4": 493.88, "C5": 523.25,
        "D5": 587.33, "E5": 659.25, "C4": 261.63,
    }
    melody = [
        ("G4", 0.5), ("G4", 0.5), ("A4", 1.0), ("G4", 1.0), ("C5", 1.0), ("B4", 2.0),
        ("G4", 0.5), ("G4", 0.5), ("A4", 1.0), ("G4", 1.0), ("D5", 1.0), ("C5", 2.0),
        ("C5", 0.5), ("C5", 0.5), ("C4", 1.0), ("A4", 1.0), ("B4", 1.0), ("C5", 2.0),
    ]
    frames = []
    for name, beats in melody:
        freq = notes[name]
        n = int(sr * beats * 0.55)
        for i in range(n):
            t = i / sr
            env = min(1.0, i / 800) * min(1.0, (n - i) / 1200)  # ADSR
            # 基音 + 少量泛音，更饱满
            v = math.sin(2 * math.pi * freq * t) + 0.3 * math.sin(2 * math.pi * 2 * freq * t)
            s = int(32767 * 0.4 * env * v / 1.3)
            frames.append(struct.pack("<hh", s, s))
    # 尾音静音
    frames.append(struct.pack("<hh", 0, 0) * sr)
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(b"".join(frames))
    return path


# ----------------- 蛋糕绘制 -----------------
class Cake(Widget):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.bind(size=self._redraw, pos=self._redraw)
        self._redraw()

    def _redraw(self, *a):
        self.canvas.clear()
        with self.canvas:
            cx, cy = self.center_x, self.center_y
            w = min(self.width, self.height) * 0.7
            # 蜡烛火焰
            Color(1, 0.8, 0.2, 1)
            Ellipse(pos=(cx - w * 0.05, cy + w * 0.42), size=(w * 0.1, w * 0.16))
            Color(1, 0.5, 0.1, 1)
            Ellipse(pos=(cx - w * 0.03, cy + w * 0.44), size=(w * 0.06, w * 0.1))
            # 蜡烛
            Color(0.9, 0.4, 0.5, 1)
            Rectangle(pos=(cx - w * 0.03, cy + w * 0.28), size=(w * 0.06, w * 0.16))
            # 上层奶油
            Color(1, 0.95, 0.85, 1)
            RoundedRectangle(pos=(cx - w * 0.32, cy + w * 0.12), size=(w * 0.64, w * 0.2),
                             radius=[w * 0.06])
            # 蛋糕体
            Color(0.98, 0.75, 0.6, 1)
            RoundedRectangle(pos=(cx - w * 0.36, cy - w * 0.28), size=(w * 0.72, w * 0.4),
                             radius=[w * 0.04])
            # 樱桃
            Color(0.9, 0.15, 0.25, 1)
            Ellipse(pos=(cx - w * 0.07, cy + w * 0.3), size=(w * 0.14, w * 0.14))


# ----------------- 彩屑 -----------------
class Confetti(Widget):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.pieces = []
        self._built = False

    def build(self):
        if self._built:
            return
        self._built = True
        import random
        colors = [(1, 0.3, 0.3), (0.3, 0.6, 1), (1, 0.8, 0.2),
                  (0.4, 1, 0.5), (0.9, 0.4, 0.9), (1, 1, 1)]
        with self.canvas:
            for _ in range(40):
                c = random.choice(colors)
                Color(*c, 0.9)
                p = {"x": random.randint(0, 800), "y": random.randint(0, 1200),
                     "s": random.randint(8, 16), "sp": random.randint(3, 8),
                     "sw": random.uniform(0, 3.14)}
                e = Ellipse(pos=(p["x"], p["y"]), size=(p["s"], p["s"]))
                p["e"] = e
                self.pieces.append(p)
        Clock.schedule_interval(self._fall, 1 / 40)

    def _fall(self, dt):
        import math
        for p in self.pieces:
            p["y"] -= p["sp"]
            p["sw"] += 0.1
            p["x"] += math.sin(p["sw"]) * 1.5
            if p["y"] < -20:
                p["y"] = self.height + 20
            p["e"].pos = (p["x"], p["y"])


# ----------------- 主界面 -----------------
class BirthdayApp(App):
    def build(self):
        self.idx = 0
        self.sound = None
        self.root = FloatLayout()
        # 背景
        with self.root.canvas.before:
            Color(1, 0.94, 0.96, 1)
            self.bg = Rectangle(pos=(0, 0), size=self.root.size)
        self.root.bind(size=self._resize_bg)

        self.cake = Cake(size_hint=(0.7, 0.4), pos_hint={"x": 0.15, "top": 0.72})
        self.root.add_widget(self.cake)

        self.bless = Label(
            text=BLESSINGS[0], font_size="22sp", bold=True,
            color=(0.85, 0.2, 0.4, 1),
            size_hint=(0.9, 0.2), pos_hint={"x": 0.05, "y": 0.12},
            halign="center", valign="middle")
        self.bless.bind(size=self.bless.setter("text_size"))
        self.root.add_widget(self.bless)

        self.hint = Label(
            text="点击屏幕跳过", font_size="13sp", color=(0.7, 0.5, 0.6, 0.8),
            size_hint=(0.9, 0.06), pos_hint={"x": 0.05, "y": 0.03},
            halign="center", valign="middle")
        self.root.add_widget(self.hint)

        self.root.bind(on_touch_down=self.on_tap)
        self._ev = Clock.schedule_interval(self.show_next_blessing, 1.8)
        return self.root

    def _resize_bg(self, *a):
        self.bg.size = self.root.size

    def show_next_blessing(self, dt=None):
        self.idx += 1
        if self.idx < len(BLESSINGS):
            self.bless.text = BLESSINGS[self.idx]
        else:
            self._ev.cancel()
            # 停留 2 秒后进入最终页
            self.bless.text = "……"
            Clock.schedule_once(self.final_scene, 2.0)

    def final_scene(self, dt=None):
        self.root.clear_widgets()
        self.root.canvas.before.clear()
        with self.root.canvas.before:
            Color(1, 0.85, 0.9, 1)
            Rectangle(pos=(0, 0), size=self.root.size)
        big = Label(
            text="🎂 生日快乐 🎂", font_size="40sp", bold=True,
            color=(0.9, 0.1, 0.35, 1),
            size_hint=(0.95, 0.4), pos_hint={"x": 0.025, "top": 0.9},
            halign="center", valign="middle")
        big.bind(size=big.setter("text_size"))
        self.root.add_widget(big)
        cake = Cake(size_hint=(0.8, 0.45), pos_hint={"x": 0.1, "y": 0.28})
        self.root.add_widget(cake)
        # 彩屑
        conf = Confetti(size_hint=(1, 1))
        self.root.add_widget(conf)
        conf.build()
        self.play_song()

        # 进入“历史上的今天”入口按钮
        hist_btn = Button(
            text="📅 看看 12月29日 历史上的今天",
            font_size="15sp", bold=True,
            color=(1, 1, 1, 1),
            size_hint=(0.8, 0.08),
            pos_hint={"x": 0.1, "y": 0.06},
            background_normal="",
            background_color=(0.35, 0.6, 0.95, 1),
        )
        hist_btn.bind(on_release=self.show_history)
        self.root.add_widget(hist_btn)

    def show_history(self, *a):
        """切换到“12月29日 历史上的今天”列表页。"""
        self.root.clear_widgets()
        self.root.canvas.before.clear()
        with self.root.canvas.before:
            Color(0.98, 0.96, 0.99, 1)
            Rectangle(pos=(0, 0), size=self.root.size)

        root = BoxLayout(orientation="vertical", padding=12, spacing=8)
        # 标题
        title = Label(
            text="📅 12月29日 · 历史上的今天",
            font_size="22sp", bold=True, color=(0.85, 0.2, 0.4, 1),
            size_hint=(1, 0.09), halign="center", valign="middle")
        title.bind(size=title.setter("text_size"))
        root.add_widget(title)

        # 可滚动卡片列表
        scroll = ScrollView(size_hint=(1, 0.78))
        box = BoxLayout(orientation="vertical", spacing=8,
                        size_hint_y=None, padding=(0, 4))
        box.bind(minimum_height=box.setter("height"))
        for year, event in HISTORY_TODAY:
            card = BoxLayout(orientation="vertical", size_hint_y=None,
                             height=90, padding=10, spacing=4)
            with card.canvas.before:
                Color(1, 1, 1, 1)
                r = RoundedRectangle(pos=card.pos, size=card.size, radius=[10])
            card.bind(pos=lambda i, v, r=r: setattr(r, "pos", i.pos),
                      size=lambda i, v, r=r: setattr(r, "size", i.size))
            yl = Label(text=year, font_size="16sp", bold=True,
                       color=(0.35, 0.6, 0.95, 1),
                       size_hint=(1, 0.35), halign="left", valign="middle")
            yl.bind(size=yl.setter("text_size"))
            el = Label(text=event, font_size="13sp", color=(0.25, 0.25, 0.3, 1),
                       size_hint=(1, 0.65), halign="left", valign="top")
            el.bind(size=el.setter("text_size"))
            card.add_widget(yl)
            card.add_widget(el)
            box.add_widget(card)
        scroll.add_widget(box)
        root.add_widget(scroll)

        # 返回按钮
        back = Button(
            text="← 返回生日页", font_size="15sp", bold=True,
            color=(1, 1, 1, 1), size_hint=(1, 0.09),
            background_normal="", background_color=(0.9, 0.4, 0.5, 1))
        back.bind(on_release=self.back_to_final)
        root.add_widget(back)
        self.root.add_widget(root)

    def back_to_final(self, *a):
        """从历史页返回最终生日页。"""
        self.final_scene()

    def play_song(self):
        try:
            if platform == "android":
                from jnius import autoclass
                path = self._song_path()
                make_birthday_wav(path)
                MediaPlayer = autoclass("android.media.MediaPlayer")
                self.player = MediaPlayer.create(
                    autoclass("org.kivy.android.PythonActivity")
                    .mActivity.getApplicationContext(),
                    autoclass("android.net.Uri").parse("file://" + path))
                self.player.setLooping(True)
                self.player.start()
            else:
                path = self._song_path()
                if not os.path.exists(path):
                    make_birthday_wav(path)
                self.sound = SoundLoader.load(path)
                if self.sound:
                    self.sound.loop = True
                    self.sound.play()
        except Exception:
            pass

    def _song_path(self):
        if platform == "android":
            from kivy.utils import get_app_root
            try:
                d = get_app_root()
            except Exception:
                d = tempfile.gettempdir()
        else:
            d = os.path.dirname(os.path.abspath(__file__))
        return os.path.join(d, BIRTHDAY_SONG_ASSETS)

    def on_tap(self, *a):
        # 跳过等待，直接最终页
        try:
            self._ev.cancel()
        except Exception:
            pass
        if not hasattr(self, "_final"):
            self._final = True
            Clock.schedule_once(self.final_scene, 0.1)


if __name__ == "__main__":
    BirthdayApp().run()
