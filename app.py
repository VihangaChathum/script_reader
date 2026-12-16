"""Windows desktop script reader."""

import os
import queue
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from tkinter.scrolledtext import ScrolledText

from microphone import Microphone
from script_text import Script, read_script


BACKGROUND = "#101921"
SURFACE = "#172530"
TEXT = "#ecf2f3"
MUTED = "#9fb2bd"
ACCENT = "#a7e1cd"


class ReaderApp:
    def __init__(self, root):
        self.root = root
        self.microphone = Microphone()
        self.listening = False
        self.closing = False
        self.script = None
        self.source = ""
        self.cursor = 0
        self.confirmed = set()
        self.preview = []
        self.rendered = None
        self.status = tk.StringVar(value="Paste your script or open a file.")
        self.progress = tk.StringVar()

        root.title("Script Reader")
        root.geometry("940x530")
        root.minsize(620, 420)
        root.configure(background=BACKGROUND)
        root.protocol("WM_DELETE_WINDOW", self.close)
        style = ttk.Style(root)
        style.theme_use("clam")
        style.configure("TFrame", background=BACKGROUND)
        style.configure("TLabel", background=BACKGROUND, foreground=TEXT, font=("Segoe UI", 11))
        style.configure("Title.TLabel", font=("Segoe UI", 25, "bold"))
        style.configure("Muted.TLabel", foreground=MUTED)
        style.configure("TButton", background=SURFACE, foreground=TEXT, borderwidth=0,
                        padding=(14, 8), font=("Segoe UI", 10))
        style.map("TButton", background=[("active", "#294050")],
                  foreground=[("disabled", "#78909d")])
        style.configure("Primary.TButton", background=ACCENT, foreground=BACKGROUND)
        style.map("Primary.TButton", background=[("active", "#c7f4e4")],
                  foreground=[("disabled", "#52656c")])

        frame = ttk.Frame(root, padding=(28, 20))
        frame.pack(fill="both", expand=True)
        header = ttk.Frame(frame)
        header.pack(fill="x", pady=(0, 14))
        ttk.Label(header, text="Script Reader", style="Title.TLabel").pack(side="left")
        if sys.platform == "win32":
            ttk.Button(header, text="Mic settings", command=self.open_mic_settings).pack(side="right")

        self.body = ttk.Frame(frame)
        self.body.pack(fill="both", expand=True)
        self.editor = ScrolledText(self.body, wrap="word", undo=True, font=("Segoe UI", 14),
                                  background=SURFACE, foreground=TEXT, insertbackground=TEXT,
                                  selectbackground="#31566b", relief="flat", padx=18, pady=14)
        self.editor.pack(fill="both", expand=True)
        self.reader = tk.Text(self.body, wrap="word", height=5, font=("Segoe UI", 29),
                              background=SURFACE, foreground=TEXT, relief="flat",
                              padx=24, pady=24, takefocus=False, cursor="arrow", state="disabled")
        self.reader.tag_configure("read", foreground=MUTED, overstrike=True)
        self.reader.tag_configure("next", background=ACCENT, foreground=BACKGROUND)
        self.reader.tag_configure("skipped", foreground=MUTED)

        controls = ttk.Frame(frame)
        controls.pack(fill="x", pady=(14, 10))
        self.start_button = ttk.Button(controls, text="Start", style="Primary.TButton", command=self.toggle)
        self.start_button.pack(side="left")
        self.open_button = ttk.Button(controls, text="Open file", command=self.open_file)
        self.open_button.pack(side="left", padx=(8, 0))
        self.edit_button = ttk.Button(controls, text="Edit script", command=self.show_editor)
        self.reset_button = ttk.Button(controls, text="Restart", command=self.reset)
        self.skip_button = ttk.Button(controls, text="Skip word", command=self.skip)
        ttk.Label(controls, textvariable=self.progress, style="Muted.TLabel").pack(side="right")
        ttk.Label(frame, textvariable=self.status).pack(anchor="w")
        self.editor.focus_set()
        self.root.after(40, self.poll)

    def open_mic_settings(self):
        try:
            os.startfile("ms-settings:privacy-microphone")
        except OSError as error:
            messagebox.showerror("Microphone settings", str(error), parent=self.root)

    def open_file(self):
        path = filedialog.askopenfilename(parent=self.root, title="Open a script",
                                          filetypes=[("Script files", "*.txt *.md *.docx *.pptx *.pdf"),
                                                     ("All files", "*.*")])
        if not path:
            return
        try:
            content = read_script(path)
            if not Script(content).words:
                raise ValueError("No readable text was found. For scanned pages, paste the script as text.")
        except Exception as error:
            messagebox.showerror("Could not open the script", str(error), parent=self.root)
            return
        self.editor.delete("1.0", "end")
        self.editor.insert("1.0", content)
        self.status.set("Script loaded. Edit it here or press Start.")

    def show_editor(self):
        self.reader.pack_forget()
        self.editor.pack(fill="both", expand=True)
        for button in (self.edit_button, self.reset_button, self.skip_button):
            button.pack_forget()
        self.open_button.pack(side="left", padx=(8, 0), after=self.start_button)
        self.start_button.configure(text="Start")
        self.status.set("Paste your script or open a file.")
        self.progress.set("")
        self.editor.focus_set()

    def show_reader(self):
        self.editor.pack_forget()
        self.reader.pack(fill="both", expand=True)
        self.open_button.pack_forget()
        previous = self.start_button
        for button in (self.edit_button, self.reset_button, self.skip_button):
            button.pack(side="left", padx=(8, 0), after=previous)
            previous = button
        self.render()

    def toggle(self):
        if self.listening:
            self.status.set("Stopping the microphone…")
            self.microphone.stop.set()
            self.start_button.state(["disabled"])
            return
        if self.editor.winfo_manager():
            source = self.editor.get("1.0", "end-1c")
            if self.script is None or source != self.source:
                script = Script(source)
                if not script.words:
                    self.status.set("Add some script text before starting.")
                    return
                self.source, self.script = source, script
                self.reset()
            self.show_reader()
        if self.cursor == len(self.script.words):
            self.reset()
        self.listening = True
        self.status.set("Starting the microphone…")
        self.start_button.configure(text="Stop")
        for button in (self.edit_button, self.reset_button, self.skip_button):
            button.state(["disabled"])
        self.microphone.start()

    def reset(self):
        self.cursor = 0
        self.confirmed.clear()
        self.preview = []
        self.rendered = None
        self.start_button.configure(text="Start")
        self.skip_button.state(["!disabled"])
        self.status.set("Press Start to read from the beginning.")
        self.render()

    def skip(self):
        if self.cursor < len(self.script.words):
            self.cursor += 1
            self.render()
        if self.cursor == len(self.script.words):
            self.finish()
        else:
            self.start_button.configure(text="Resume")

    def render(self):
        words = self.script.words
        position = self.preview[-1] + 1 if self.preview else self.cursor
        line_index = words[min(position, len(words) - 1)].line
        left = self.script.line_starts[line_index]
        right = (self.script.line_starts[line_index + 1]
                 if line_index + 1 < len(self.script.lines) else len(words))
        preview = set(self.preview)
        count = len(self.confirmed) + len(preview)
        self.progress.set(f"{count} / {len(words)} words read")
        tags = []
        for index in range(left, right):
            if index in self.confirmed or index in preview:
                tags.append("read")
            elif index == position:
                tags.append("next")
            elif index < self.cursor:
                tags.append("skipped")
            else:
                tags.append("")
        if self.rendered == (line_index, tags):
            return
        self.rendered = (line_index, tags)
        line = self.script.lines[line_index]
        self.reader.configure(state="normal")
        self.reader.delete("1.0", "end")
        offset = 0
        for word, tag in zip(words[left:right], tags):
            self.reader.insert("end", line[offset:word.start], ())
            self.reader.insert("end", line[word.start:word.end], (tag,) if tag else ())
            offset = word.end
        self.reader.insert("end", line[offset:], ())
        self.reader.configure(state="disabled")
        upcoming = self.reader.tag_nextrange("next", "1.0")
        self.reader.see(upcoming[0] if upcoming else "end")

    def finish(self):
        self.status.set("Script finished.")
        self.start_button.configure(text="Read again")
        self.skip_button.state(["disabled"])

    def poll(self):
        while True:
            try:
                event, value = self.microphone.events.get_nowait()
            except queue.Empty:
                break
            if event in {"status", "listening"} and not self.microphone.stop.is_set():
                self.status.set(value)
            elif event == "partial" and not self.microphone.stop.is_set():
                self.preview = self.script.match(self.cursor, value)
                self.render()
            elif event == "final":
                self.preview = []
                matched = self.script.match(self.cursor, value, final=True)
                if matched:
                    self.confirmed.update(matched)
                    self.cursor = matched[-1] + 1
                if self.cursor == len(self.script.words):
                    self.microphone.stop.set()
                self.render()
            elif event == "error" and not self.closing:
                self.status.set("Could not listen. Use Resume to try again.")
                messagebox.showerror("Could not start or continue listening", value, parent=self.root)
            elif event == "stopped":
                if self.closing:
                    self.root.destroy()
                    return
                self.listening = False
                self.preview = []
                self.render()
                for button in (self.start_button, self.edit_button, self.reset_button, self.skip_button):
                    button.state(["!disabled"])
                if self.cursor == len(self.script.words):
                    self.finish()
                else:
                    self.start_button.configure(text="Resume")
                    if not self.status.get().startswith("Could not"):
                        self.status.set("Paused · Resume or skip a word the microphone missed.")
        self.root.after(40, self.poll)

    def close(self):
        if not self.listening:
            self.root.destroy()
            return
        self.closing = True
        self.microphone.stop.set()
        self.root.withdraw()
        self.root.after(900, self.root.destroy)


if __name__ == "__main__":
    window = tk.Tk()
    ReaderApp(window)
    window.mainloop()
