import sqlite3
from kivy.app import App
from kivy.uix.screenmanager import ScreenManager, Screen
from kivy.properties import ObjectProperty
from kivy.lang import Builder
from plyer import notification
from kivy.core.audio import SoundLoader
from datetime import datetime
import json
import os

DB_NAME = "tasks.db"
SETTINGS_FILE = "settings.json"

# تحميل الصوت
click_sound = SoundLoader.load('click.wav')

# ----- قاعدة البيانات -----
def init_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS Tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT,
            description TEXT,
            priority INTEGER,
            due_date TEXT,
            is_done INTEGER DEFAULT 0,
            created_at TEXT
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS Notes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            note_text TEXT,
            tag TEXT,
            created_at TEXT,
            updated_at TEXT
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS Reminders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            task_id INTEGER,
            reminder_time TEXT,
            is_triggered INTEGER DEFAULT 0
        )
    ''')
    conn.commit()
    conn.close()

# ----- إعدادات اللون والصوت -----
def load_settings():
    if os.path.exists(SETTINGS_FILE):
        with open(SETTINGS_FILE, "r") as f:
            return json.load(f)
    else:
        default = {"color_theme": "light", "sound_enabled": True}
        save_settings(default)
        return default

def save_settings(settings):
    with open(SETTINGS_FILE, "w") as f:
        json.dump(settings, f)

# ----- التنبيهات -----
def check_reminders():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    c.execute("SELECT t.title, r.reminder_time FROM Reminders r JOIN Tasks t ON r.task_id=t.id WHERE r.is_triggered=0")
    reminders = c.fetchall()
    for title, reminder_time in reminders:
        if reminder_time <= now:
            notification.notify(
                title="تذكير مهمة",
                message=f"المهمة: {title}",
                timeout=5
            )
            c.execute("UPDATE Reminders SET is_triggered=1 WHERE task_id=(SELECT id FROM Tasks WHERE title=?)", (title,))
    conn.commit()
    conn.close()

# ----- الشاشات -----
class MainScreen(Screen):
    task_list = ObjectProperty(None)

    def on_enter(self):
        self.load_tasks()

    def load_tasks(self):
        conn = sqlite3.connect(DB_NAME)
        c = conn.cursor()
        c.execute("SELECT id, title, priority, due_date, is_done FROM Tasks ORDER BY priority DESC")
        tasks = c.fetchall()
        self.task_list.adapter.data.clear()
        for t in tasks:
            status = "✔" if t[4] else "❌"
            self.task_list.adapter.data.append(f"[{status}] {t[1]} (أولوية: {t[2]}) - موعد: {t[3]}")
        self.task_list._trigger_reset_populate()
        conn.close()

class TaskScreen(Screen):
    title_input = ObjectProperty(None)
    desc_input = ObjectProperty(None)
    priority_input = ObjectProperty(None)
    due_date_input = ObjectProperty(None)

    def save_task(self):
        title = self.title_input.text
        desc = self.desc_input.text
        priority = int(self.priority_input.text)
        due_date = self.due_date_input.text
        created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        conn = sqlite3.connect(DB_NAME)
        c = conn.cursor()
        c.execute("INSERT INTO Tasks (title, description, priority, due_date, created_at) VALUES (?, ?, ?, ?, ?)",
                  (title, desc, priority, due_date, created_at))
        conn.commit()
        conn.close()
        self.manager.current = "main"

class NotesScreen(Screen):
    note_input = ObjectProperty(None)
    notes_list = ObjectProperty(None)

    def on_enter(self):
        self.load_notes()

    def load_notes(self):
        conn = sqlite3.connect(DB_NAME)
        c = conn.cursor()
        c.execute("SELECT id, note_text, tag FROM Notes ORDER BY created_at DESC")
        notes = c.fetchall()
        self.notes_list.adapter.data.clear()
        for n in notes:
            self.notes_list.adapter.data.append(f"[{n[2]}] {n[1]}")
        self.notes_list._trigger_reset_populate()
        conn.close()

    def save_note(self):
        text = self.note_input.text
        tag = "عام"
        created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        conn = sqlite3.connect(DB_NAME)
        c = conn.cursor()
        c.execute("INSERT INTO Notes (note_text, tag, created_at, updated_at) VALUES (?, ?, ?, ?)",
                  (text, tag, created_at, created_at))
        conn.commit()
        conn.close()
        self.note_input.text = ""
        self.load_notes()

class SettingsScreen(Screen):
    pass

# ----- مدير الشاشات -----
sm = ScreenManager()
sm.add_widget(MainScreen(name="main"))
sm.add_widget(TaskScreen(name="task"))
sm.add_widget(NotesScreen(name="notes"))
sm.add_widget(SettingsScreen(name="settings"))

# ----- التطبيق -----
class TaskManagerApp(App):
    def build(self):
        init_db()
        self.settings_data = load_settings()
        return sm

    def play_click(self):
        if self.settings_data.get("sound_enabled", True) and click_sound:
            click_sound.play()

if __name__ == "__main__":
    TaskManagerApp().run()

