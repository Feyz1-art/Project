from pathlib import Path
from kivymd.app import MDApp
from kivy.lang import Builder
from kivymd.uix.screen import MDScreen
from kivy.properties import NumericProperty, StringProperty, BooleanProperty
from kivy.core.window import Window
from kivy.clock import Clock
import json
import random
from kivy.graphics import Color, RoundedRectangle
from kivy.metrics import dp


BASE = Path(__file__).resolve().parent
SAVE_FILE = BASE / "save.json"


class HomeScreen(MDScreen):
    def feed_pet(self):
        app = MDApp.get_running_app()
        if app.fullness < 100:
            app.fullness = min(100, app.fullness + 10)
            app.message = "Смачного!"
        else:
            app.message = "Я вже ситий!"

    def play_pet(self):
        app = MDApp.get_running_app()
        if app.energy >= 10:
            app.energy -= 10
            app.happiness = min(100, app.happiness + 10)
            app.message = "Весело!"
        else:
            app.message = "Я втомився..."

    def sleep_pet(self):
        app = MDApp.get_running_app()
        if app.energy < 100:
            app.energy = min(100, app.energy + 20)
            app.message = "Дрімаю... Сонце сяє!"
        else:
            app.message = "Я вже виспався!"


class ShopScreen(MDScreen):
    pass


class GameScreen(MDScreen):
    score = NumericProperty(0)
    best_score = NumericProperty(0)
    timer = NumericProperty(0)
    started = BooleanProperty(False)
    finished = BooleanProperty(False)
    player_x = NumericProperty(0.5)
    game_duration = NumericProperty(30)
    jump_offset = NumericProperty(0)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.move_dir = 0
        self.update_event = None
        self.platforms = []
        self.pet_x = 0.0
        self.pet_y = 0.0
        self.vy = 0.0
        self.highest_y = 0.0
        self.start_y = 0.0
        Window.bind(on_key_down=self.on_key_down, on_key_up=self._on_key_up)

    def on_enter(self, *args):
        app = MDApp.get_running_app()
        if app:
            self.best_score = app.best_score
        return super().on_enter(*args)

    def on_leave(self, *args):
        self.move_dir = 0
        return super().on_leave(*args)

    def on_key_down(self, window, key, scancode, codepoint, modifier):
        if not self.started or (self.manager and self.manager.current != self.name):
            return False
        k = (codepoint or "").lower()
        if k == "a" or key == 276:
            self.set_move_left(True)
            return True
        if k == "d" or key == 275:
            self.set_move_right(True)
            return True
        return False

    def _on_key_up(self, window, key, scancode, *args):
        if key == 276 or scancode == 4 or key == ord("a"):
            self.set_move_left(False)
            return True
        if key == 275 or scancode == 7 or key == ord("d"):
            self.set_move_right(False)
            return True
        return False

    def _remove_platform(self, p):
        self.canvas.remove(p["color"])
        self.canvas.remove(p["shape"])

    def _clear_platforms(self):
        for p in self.platforms:
            self._remove_platform(p)
        self.platforms.clear()

    def _get_field_box(self):
        if "game_area" in self.ids:
            area = self.ids.game_area
            return area.x, area.y, area.width, area.height
        return 0, self.height * 0.2, self.width, self.height * 0.6

    def _random_platform_kind(self):
        r = random.random()
        if r < 0.60:
            return "normal"
        if r < 0.85:
            return "moving"
        return "spring"

    def _add_platform(self, x, y, w=dp(68), h=dp(12), kind=None):
        if kind is None:
            kind = self._random_platform_kind()

        if kind == "moving":
            rgba = (0.18, 0.52, 0.85, 1)
            vx = random.choice([-1, 1]) * dp(75)
        elif kind == "spring":
            rgba = (0.95, 0.58, 0.12, 1)
            vx = 0.0
        else:
            rgba = (0.22, 0.58, 0.25, 1)
            vx = 0.0

        with self.canvas:
            color = Color(*rgba)
            shape = RoundedRectangle(pos=(x, y), size=(w, h), radius=[dp(6)])

        self.platforms.append({
            "x": x,
            "y": y,
            "w": w,
            "h": h,
            "kind": kind,
            "vx": vx,
            "color": color,
            "shape": shape,
        })

    def start_game(self):
        app = MDApp.get_running_app()
        if app.energy < 5:
            return
        app.energy = max(0, app.energy - 5)
        self.best_score = app.best_score
        self._clear_platforms()

        fx, fy, fw, fh = self._get_field_box()
        pet_w = dp(65)
        movable_w = max(1, fw - pet_w)

        self.started = True
        self.finished = False
        self.score = 0
        self.timer = 0
        self.player_x = 0.5
        self.pet_x = fx + self.player_x * movable_w
        self.pet_y = fy + dp(40)
        self.jump_offset = dp(20)
        self.vy = dp(460)
        self.start_y = self.pet_y
        self.highest_y = self.pet_y

        self._add_platform(self.pet_x, fy + dp(20), w=dp(80), h=dp(12), kind="normal")
        y = fy + dp(95)
        while y < fy + fh - dp(20):
            px = random.uniform(fx + dp(8), fx + fw - dp(76))
            self._add_platform(px, y)
            y += dp(75)

        if self.update_event:
            self.update_event.cancel()
        self.update_event = Clock.schedule_interval(self.update_game, 1.0 / 60.0)

    def finish_game(self):
        self.started = False
        self.finished = True
        if self.update_event:
            self.update_event.cancel()
            self.update_event = None
        self._clear_platforms()
        self.jump_offset = 0

        app = MDApp.get_running_app()
        if self.score > app.best_score:
            app.best_score = int(self.score)
        self.best_score = app.best_score

        app.coins += self.score // 25
        app.happiness = min(100, app.happiness + min(15, self.score // 30))
        app.save_data()

    def update_game(self, dt):
        if not self.started:
            return

        fx, fy, fw, fh = self._get_field_box()
        pet_w, pet_h = dp(65), dp(65)
        movable_w = max(1, fw - pet_w)

        if self.move_dir != 0:
            step = (dp(280) * dt) / movable_w
            self.player_x = max(0.0, min(1.0, self.player_x + self.move_dir * step))

        self.pet_x = fx + self.player_x * movable_w

        for p in self.platforms:
            if p["kind"] == "moving":
                p["x"] += p["vx"] * dt
                if p["x"] <= fx + dp(4):
                    p["x"] = fx + dp(4)
                    p["vx"] = abs(p["vx"])
                elif p["x"] + p["w"] >= fx + fw - dp(4):
                    p["x"] = fx + fw - dp(4) - p["w"]
                    p["vx"] = -abs(p["vx"])
                p["shape"].pos = (p["x"], p["y"])

        prev_y = self.pet_y
        self.vy -= dp(980) * dt
        self.pet_y += self.vy * dt

        if self.vy < 0:
            pet_left, pet_right = self.pet_x + dp(10), self.pet_x + pet_w - dp(10)
            for p in self.platforms:
                p_top = p["y"] + p["h"]
                if prev_y >= p_top - dp(4) and self.pet_y <= p_top:
                    if pet_right >= p["x"] and pet_left <= p["x"] + p["w"]:
                        self.pet_y = p_top
                        if p["kind"] == "spring":
                            self.vy = dp(690)
                        else:
                            self.vy = dp(470)
                        break

        scroll_threshold = fy + fh * 0.55
        if self.pet_y > scroll_threshold:
            shift = self.pet_y - scroll_threshold
            self.pet_y = scroll_threshold
            self.highest_y += shift
            self.score = max(self.score, int((self.highest_y - self.start_y) / dp(10)))
            if self.score > self.best_score:
                self.best_score = self.score

            for p in self.platforms:
                p["y"] -= shift
                p["shape"].pos = (p["x"], p["y"])

            remaining = []
            for p in self.platforms:
                if p["y"] + p["h"] < fy:
                    self._remove_platform(p)
                else:
                    remaining.append(p)
            self.platforms = remaining

            highest_plat_y = max((p["y"] for p in self.platforms), default=fy + fh)
            while highest_plat_y < fy + fh - dp(40):
                highest_plat_y += dp(75)
                px = random.uniform(fx + dp(8), fx + fw - dp(76))
                self._add_platform(px, highest_plat_y)

        self.jump_offset = max(0.0, self.pet_y - (fy + dp(20)))

        if self.pet_y + pet_h < fy:
            self.finish_game()
            return

        self.timer += dt
        if self.timer >= self.game_duration:
            self.finish_game()

    def set_move_left(self, state):
        if state:
            self.move_dir = -1
        elif self.move_dir == -1:
            self.move_dir = 0

    def set_move_right(self, state):
        if state:
            self.move_dir = 1
        elif self.move_dir == 1:
            self.move_dir = 0


class MainApp(MDApp):
    pet_name = StringProperty("Kani")
    coins = NumericProperty(0)
    best_score = NumericProperty(0)
    happiness = NumericProperty(100)
    energy = NumericProperty(70)
    fullness = NumericProperty(50)
    message = StringProperty("Привіт!")
    pet_source = StringProperty(str(BASE / "assets/33.png"))

    def save_data(self):
        data = {
            "name": self.pet_name,
            "coins": self.coins,
            "best_score": self.best_score,
            "happiness": self.happiness,
            "energy": self.energy,
            "fullness": self.fullness,
        }
        SAVE_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    def load_data(self):
        if not SAVE_FILE.exists():
            return
        try:
            data = json.loads(SAVE_FILE.read_text(encoding="utf-8"))
        except Exception:
            print("Помилка при завантаженні даних")
            return
        self.pet_name = data.get("name", data.get("pet_name", self.pet_name))
        self.coins = data.get("coins", self.coins)
        self.best_score = data.get("best_score", self.best_score)
        self.happiness = data.get("happiness", self.happiness)
        self.energy = data.get("energy", self.energy)
        self.fullness = data.get("fullness", self.fullness)

    def on_start(self):
        self.load_data()

    def on_stop(self):
        self.save_data()

    def build(self):
        self.title = "My Capybara"
        self.theme_cls.primary_palette = "Green"
        self.theme_cls.primary_hue = "800"
        self.theme_cls.theme_style = "Light"
        self.theme_cls.material_style = "M3"
        Window.clearcolor = self.theme_cls.backgroundColor
        return Builder.load_file(str(BASE / "app.kv"))


if __name__ == "__main__":
    MainApp().run()