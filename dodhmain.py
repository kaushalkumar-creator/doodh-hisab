import ast
import json
import operator
import os
from datetime import date, timedelta

from kivy.app import App
from kivy.core.text import LabelBase, DEFAULT_FONT
from kivy.core.window import Window
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.gridlayout import GridLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.scrollview import ScrollView
from kivy.uix.screenmanager import ScreenManager, Screen, NoTransition
from kivy.uix.textinput import TextInput

HERE = os.path.dirname(os.path.abspath(__file__))

# हिंदी फ़ॉन्ट: पहले ऐप के fonts फोल्डर में, फिर Android सिस्टम फ़ॉन्ट
for _p in (
    os.path.join(HERE, "fonts", "NotoSansDevanagari-Regular.ttf"),
    "/system/fonts/NotoSansDevanagari-Regular.ttf",
    "/system/fonts/NotoSansDevanagariUI-Regular.ttf",
):
    if os.path.exists(_p):
        LabelBase.register(DEFAULT_FONT, fn_regular=_p)
        break

Window.clearcolor = (0.98, 0.97, 0.93, 1)
GREEN = (0.15, 0.55, 0.35, 1)
BLUE = (0.2, 0.45, 0.65, 1)
GREY = (0.45, 0.45, 0.45, 1)
RED = (0.75, 0.25, 0.2, 1)
DARK = (0.1, 0.1, 0.1, 1)

TR = {
    "hi": {
        "app": "दूध हिसाब", "hello": "नमस्ते", "today": "आज", "week": "7 दिन",
        "month": "इस महीने", "total": "कुल", "add_customer": "+ नाम जोड़ें",
        "name_hint": "व्यक्ति / दूध वाले का नाम", "save": "सेव करें",
        "report": "रिपोर्ट", "profile": "प्रोफाइल", "back": "< वापस",
        "litres_hint": "कितना दूध (लीटर)", "rate_hint": "रेट (₹ प्रति लीटर)",
        "amount": "कुल रुपए", "date": "तारीख", "settings": "सेटिंग्स",
        "language": "भाषा", "your_name": "आपका नाम", "history": "पिछला हिसाब",
        "undo": "आखिरी एंट्री हटाएँ", "calc": "कैलकुलेटर",
        "no_customers": "अभी कोई नाम नहीं है।\nनीचे '+ नाम जोड़ें' दबाएँ।",
        "name": "नाम", "L": "ली.",
    },
    "en": {
        "app": "Doodh Hisab", "hello": "Hello", "today": "Today", "week": "7 days",
        "month": "This month", "total": "Total", "add_customer": "+ Add person",
        "name_hint": "Person / dairy name", "save": "Save",
        "report": "Report", "profile": "Profile", "back": "< Back",
        "litres_hint": "Milk given (litres)", "rate_hint": "Rate (₹ per litre)",
        "amount": "Total amount", "date": "Date", "settings": "Settings",
        "language": "Language", "your_name": "Your name", "history": "History",
        "undo": "Remove last entry", "calc": "Calculator",
        "no_customers": "No names yet.\nTap '+ Add person' below.",
        "name": "Name", "L": "L",
    },
}


def fmt(x):
    return ("%.2f" % x).rstrip("0").rstrip(".") or "0"


def fmt_calc(x):
    return ("%.8f" % x).rstrip("0").rstrip(".") or "0"


def L(text, **kw):
    kw.setdefault("color", DARK)
    return Label(text=text, **kw)


def B(text, cb, h=48, color=GREEN, **kw):
    b = Button(text=text, size_hint_y=None, height=dp(h), background_normal="",
               background_color=color, color=(1, 1, 1, 1), **kw)
    b.bind(on_release=lambda *_: cb())
    return b


OPS = {ast.Add: operator.add, ast.Sub: operator.sub,
       ast.Mult: operator.mul, ast.Div: operator.truediv}


def safe_calc(expr):
    def ev(n):
        if isinstance(n, ast.Expression):
            return ev(n.body)
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)):
            return n.value
        if isinstance(n, ast.BinOp) and type(n.op) in OPS:
            return OPS[type(n.op)](ev(n.left), ev(n.right))
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.USub):
            return -ev(n.operand)
        raise ValueError("bad")
    return ev(ast.parse(expr, mode="eval"))


class Store:
    def __init__(self, path):
        self.path = path
        self.d = {"name": "", "lang": "hi", "customers": {}}
        try:
            with open(path, encoding="utf-8") as f:
                self.d.update(json.load(f))
        except Exception:
            pass

    def save(self):
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(self.d, f, ensure_ascii=False)

    def litres(self, name, start, end):
        return sum(e["l"] for e in self.d["customers"][name] if start <= e["d"] <= end)

    def money(self, name, start, end):
        return sum(e["l"] * e.get("p", 0) for e in self.d["customers"][name]
                   if start <= e["d"] <= end)

    def last_rate(self, name):
        for e in reversed(self.d["customers"][name]):
            if e.get("p"):
                return e["p"]
        return None

    def ranges(self):
        t = date.today()
        return {
            "today": (t.isoformat(), t.isoformat()),
            "week": ((t - timedelta(days=6)).isoformat(), t.isoformat()),
            "month": (t.replace(day=1).isoformat(), t.isoformat()),
        }


class Base(Screen):
    def __init__(self, **kw):
        super().__init__(**kw)
        self.box = BoxLayout(orientation="vertical", padding=dp(10), spacing=dp(8))
        self.add_widget(self.box)

    def on_pre_enter(self, *a):
        self.box.clear_widgets()
        self.build(self.box)

    def scroll_list(self, widgets):
        sv = ScrollView()
        grid = GridLayout(cols=1, size_hint_y=None, spacing=dp(6))
        grid.bind(minimum_height=grid.setter("height"))
        for w in widgets:
            grid.add_widget(w)
        sv.add_widget(grid)
        return sv


class HomeScreen(Base):
    def build(self, box):
        app, t = App.get_running_app(), App.get_running_app().t
        s = app.store
        head = BoxLayout(size_hint_y=None, height=dp(70), spacing=dp(10))
        logo = os.path.join(HERE, "logo.png")
        if os.path.exists(logo):
            head.add_widget(Image(source=logo, size_hint_x=None, width=dp(64)))
        title = t("app")
        if s.d["name"]:
            title += "\n[size=14sp]%s, %s[/size]" % (t("hello"), s.d["name"])
        head.add_widget(L(title, markup=True, font_size="24sp", bold=True, halign="left",
                          text_size=(Window.width - dp(100), None)))
        box.add_widget(head)

        r = s.ranges()["today"]
        tl = sum(s.litres(n, *r) for n in s.d["customers"])
        tm = sum(s.money(n, *r) for n in s.d["customers"])
        box.add_widget(L("%s: %s %s   |   ₹%s" % (t("today"), fmt(tl), t("L"), fmt(tm)),
                         font_size="19sp", size_hint_y=None, height=dp(36)))

        if not s.d["customers"]:
            box.add_widget(L(t("no_customers"), halign="center"))
        else:
            rows = []
            for n in s.d["customers"]:
                rows.append(B("%s   —   %s %s   |   ₹%s" % (
                    n, fmt(s.litres(n, *r)), t("L"), fmt(s.money(n, *r))),
                    lambda n=n: app.open_customer(n), h=56, color=BLUE))
            box.add_widget(self.scroll_list(rows))

        box.add_widget(B(t("add_customer"), self.add_customer))
        row = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(6))
        row.add_widget(B(t("report"), lambda: app.go("report"), color=GREY))
        row.add_widget(B(t("calc"), lambda: app.go("calc"), color=GREY))
        row.add_widget(B(t("profile"), lambda: app.go("profile"), color=GREY))
        box.add_widget(row)

    def add_customer(self):
        app, t = App.get_running_app(), App.get_running_app().t
        content = BoxLayout(orientation="vertical", padding=dp(10), spacing=dp(10))
        ti = TextInput(multiline=False, hint_text=t("name_hint"), size_hint_y=None, height=dp(46))
        content.add_widget(ti)
        pop = Popup(title=t("add_customer"), content=content, size_hint=(0.9, 0.35))

        def ok():
            n = ti.text.strip()
            if n and n not in app.store.d["customers"]:
                app.store.d["customers"][n] = []
                app.store.save()
                pop.dismiss()
                self.on_pre_enter()

        content.add_widget(B(t("save"), ok))
        pop.open()


class CustomerScreen(Base):
    def build(self, box):
        app, t = App.get_running_app(), App.get_running_app().t
        s, name = app.store, app.current
        box.add_widget(B(t("back"), lambda: app.go("home"), h=40, color=GREY))
        box.add_widget(L(name, font_size="24sp", bold=True, size_hint_y=None, height=dp(38)))
        box.add_widget(L("%s: %s" % (t("date"), date.today().strftime("%d-%m-%Y")),
                         size_hint_y=None, height=dp(28)))

        li = TextInput(multiline=False, input_filter="float", hint_text=t("litres_hint"),
                       font_size="20sp", size_hint_y=None, height=dp(50))
        lr = s.last_rate(name)
        ri = TextInput(multiline=False, input_filter="float", hint_text=t("rate_hint"),
                       text=fmt(lr) if lr else "", font_size="20sp",
                       size_hint_y=None, height=dp(50))
        amt = L("", font_size="20sp", bold=True, size_hint_y=None, height=dp(34))

        def upd(*_):
            try:
                a = float(li.text or 0) * float(ri.text or 0)
            except ValueError:
                a = 0
            amt.text = "%s: ₹%s" % (t("amount"), fmt(a))

        li.bind(text=upd)
        ri.bind(text=upd)
        upd()
        box.add_widget(li)
        box.add_widget(ri)
        box.add_widget(amt)

        def save():
            try:
                v = float(li.text)
                p = float(ri.text or 0)
            except ValueError:
                return
            if v > 0:
                s.d["customers"][name].append(
                    {"d": date.today().isoformat(), "l": v, "p": p})
                s.save()
                self.on_pre_enter()

        box.add_widget(B(t("save"), save, h=50))

        r = s.ranges()
        stats = BoxLayout(size_hint_y=None, height=dp(78))
        for key in ("today", "week", "month"):
            stats.add_widget(L("%s\n%s %s\n₹%s" % (
                t(key), fmt(s.litres(name, *r[key])), t("L"), fmt(s.money(name, *r[key]))),
                halign="center"))
        box.add_widget(stats)

        box.add_widget(L(t("history"), bold=True, size_hint_y=None, height=dp(28)))
        days = {}
        for e in s.d["customers"][name]:
            a = days.setdefault(e["d"], [0, 0])
            a[0] += e["l"]
            a[1] += e["l"] * e.get("p", 0)
        rows = []
        for d in sorted(days, reverse=True)[:60]:
            y, m, dd = d.split("-")
            rows.append(L("%s-%s-%s    %s %s    ₹%s" % (
                dd, m, y, fmt(days[d][0]), t("L"), fmt(days[d][1])),
                size_hint_y=None, height=dp(30)))
        box.add_widget(self.scroll_list(rows))

        def undo():
            if s.d["customers"][name]:
                s.d["customers"][name].pop()
                s.save()
                self.on_pre_enter()

        box.add_widget(B(t("undo"), undo, h=40, color=RED))


class ReportScreen(Base):
    def build(self, box):
        app, t = App.get_running_app(), App.get_running_app().t
        s = app.store
        box.add_widget(B(t("back"), lambda: app.go("home"), h=40, color=GREY))
        box.add_widget(L(t("report"), font_size="24sp", bold=True, size_hint_y=None, height=dp(40)))
        r = s.ranges()
        grid = GridLayout(cols=4, size_hint_y=None, spacing=dp(4))
        grid.bind(minimum_height=grid.setter("height"))
        for h in (t("name"), t("today"), t("week"), t("month")):
            grid.add_widget(L(h, bold=True, size_hint_y=None, height=dp(34)))
        tot = [[0, 0], [0, 0], [0, 0]]
        for n in s.d["customers"]:
            grid.add_widget(L(n, size_hint_y=None, height=dp(52)))
            for i, key in enumerate(("today", "week", "month")):
                lv, mn = s.litres(n, *r[key]), s.money(n, *r[key])
                tot[i][0] += lv
                tot[i][1] += mn
                grid.add_widget(L("%s %s\n₹%s" % (fmt(lv), t("L"), fmt(mn)),
                                  size_hint_y=None, height=dp(52)))
        grid.add_widget(L(t("total"), bold=True, size_hint_y=None, height=dp(56)))
        for lv, mn in tot:
            grid.add_widget(L("%s %s\n₹%s" % (fmt(lv), t("L"), fmt(mn)), bold=True,
                              size_hint_y=None, height=dp(56)))
        sv = ScrollView()
        sv.add_widget(grid)
        box.add_widget(sv)


class CalcScreen(Base):
    def build(self, box):
        app, t = App.get_running_app(), App.get_running_app().t
        self.expr = ""
        box.add_widget(B(t("back"), lambda: app.go("home"), h=40, color=GREY))
        self.disp = Label(text="0", font_size="38sp", halign="right", valign="middle",
                          size_hint_y=None, height=dp(90), color=DARK)
        self.disp.bind(size=lambda w, s: setattr(w, "text_size", s))
        box.add_widget(self.disp)
        grid = GridLayout(cols=4, spacing=dp(6))
        for k in ["7", "8", "9", "/", "4", "5", "6", "*", "1", "2", "3", "-",
                  "0", ".", "DEL", "+"]:
            grid.add_widget(self.key(k))
        box.add_widget(grid)
        row = BoxLayout(size_hint_y=None, height=dp(64), spacing=dp(6))
        row.add_widget(self.key("C", RED))
        row.add_widget(self.key("=", GREEN))
        box.add_widget(row)

    def key(self, k, color=BLUE):
        label = {"/": "÷", "*": "×"}.get(k, k)
        b = Button(text=label, font_size="26sp", background_normal="",
                   background_color=color if k not in "+-*/" else GREY, color=(1, 1, 1, 1))
        b.bind(on_release=lambda *_: self.press(k))
        return b

    def press(self, k):
        if k == "C":
            self.expr = ""
        elif k == "DEL":
            self.expr = self.expr[:-1]
        elif k == "=":
            try:
                self.expr = fmt_calc(safe_calc(self.expr))
            except Exception:
                self.expr = ""
                self.disp.text = "Error"
                return
        else:
            self.expr += k
        self.disp.text = self.expr.replace("/", " ÷ ").replace("*", " × ") or "0"


class ProfileScreen(Base):
    def build(self, box):
        app, t = App.get_running_app(), App.get_running_app().t
        s = app.store
        box.add_widget(B(t("back"), lambda: app.go("home"), h=40, color=GREY))
        box.add_widget(L(t("profile"), font_size="24sp", bold=True, size_hint_y=None, height=dp(40)))
        box.add_widget(L(t("your_name"), size_hint_y=None, height=dp(30)))
        ti = TextInput(text=s.d["name"], multiline=False, size_hint_y=None, height=dp(46))
        box.add_widget(ti)

        def save():
            s.d["name"] = ti.text.strip()
            s.save()
            app.go("home")

        box.add_widget(B(t("save"), save))
        box.add_widget(L("%s / %s" % (t("settings"), t("language")), bold=True,
                         size_hint_y=None, height=dp(40)))
        row = BoxLayout(size_hint_y=None, height=dp(52), spacing=dp(8))

        def setlang(code):
            s.d["lang"] = code
            s.save()
            self.on_pre_enter()

        row.add_widget(B("हिंदी", lambda: setlang("hi"), color=GREEN if s.d["lang"] == "hi" else GREY))
        row.add_widget(B("English", lambda: setlang("en"), color=GREEN if s.d["lang"] == "en" else GREY))
        box.add_widget(row)
        box.add_widget(Label())


class DoodhApp(App):
    title = "Doodh Hisab"

    def build(self):
        self.store = Store(os.path.join(self.user_data_dir, "data.json"))
        self.current = None
        self.sm = ScreenManager(transition=NoTransition())
        for cls, nm in ((HomeScreen, "home"), (CustomerScreen, "customer"),
                        (ReportScreen, "report"), (CalcScreen, "calc"),
                        (ProfileScreen, "profile")):
            self.sm.add_widget(cls(name=nm))
        Window.bind(on_keyboard=self.on_key)
        return self.sm

    def t(self, key):
        return TR[self.store.d["lang"]][key]

    def go(self, name):
        self.sm.current = name

    def open_customer(self, name):
        self.current = name
        self.go("customer")

    def on_key(self, window, key, *a):
        if key == 27:  # Android back button
            if self.sm.current != "home":
                self.go("home")
                return True
        return False


if __name__ == "__main__":
    DoodhApp().run()
