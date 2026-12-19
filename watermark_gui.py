"""Thai desktop interface for watermark.py."""
import queue
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from pathlib import Path

from PIL import Image, ImageOps, ImageTk
import watermark

try:
    from tkinterdnd2 import TkinterDnD, DND_FILES
except ImportError:
    TkinterDnD = None
    DND_FILES = None


class WatermarkApp:
    def __init__(self, root):
        self.root = root
        root.title("Microtronic.Biz | ลายน้ำภาพ")
        root.geometry("940x650")
        root.minsize(760, 530)
        self.paths = []
        self.results = {}
        self.events = queue.Queue()
        self.busy = False
        self.preview_image = None
        self.strength = tk.DoubleVar(value=32)
        self.output_dir = tk.StringVar(value="")
        self.status = tk.StringVar(value="เลือกภาพเพื่อเริ่มต้น")
        self.preview_mode = tk.StringVar(value="original")
        style = ttk.Style(root)
        style.theme_use("clam")
        style.configure(".", font=("TkDefaultFont", 11))
        style.configure("Title.TLabel", font=("TkDefaultFont", 23, "bold"), foreground="#164e63")
        style.configure("Muted.TLabel", foreground="#526471")
        style.configure("Accent.TButton", background="#126782", foreground="white", padding=9)
        style.map("Accent.TButton", background=[("active", "#0d5268"), ("disabled", "#9aabb0")])
        style.configure("TButton", padding=6)
        outer = ttk.Frame(root, padding=18)
        outer.pack(fill="both", expand=True)
        ttk.Label(outer, text="Microtronic.Biz", style="Title.TLabel").pack(anchor="w")
        ttk.Label(outer, text="ฝังและตรวจลายน้ำที่มองเห็นได้ยากในภาพ", style="Muted.TLabel").pack(anchor="w", pady=(0, 12))
        panes = ttk.Panedwindow(outer, orient="horizontal")
        panes.pack(fill="both", expand=True)
        left = ttk.Frame(panes, padding=(0, 0, 12, 0))
        right = ttk.Frame(panes, padding=(12, 0, 0, 0))
        panes.add(left, weight=2)
        panes.add(right, weight=3)
        ttk.Label(left, text="รายการภาพ", font=("TkDefaultFont", 14, "bold")).pack(anchor="w")
        row = ttk.Frame(left)
        row.pack(fill="x", pady=7)
        self.add_button = ttk.Button(row, text="เพิ่มภาพ", command=self.add_files)
        self.add_button.pack(side="left")
        self.remove_button = ttk.Button(row, text="ลบรายการ", command=self.remove)
        self.remove_button.pack(side="left", padx=5)
        self.clear_button = ttk.Button(row, text="ล้าง", command=self.clear)
        self.clear_button.pack(side="left")
        listframe = ttk.Frame(left)
        listframe.pack(fill="both", expand=True)
        self.listbox = tk.Listbox(listframe, selectmode="extended", exportselection=False,
                                  height=7, activestyle="dotbox")
        scroll = ttk.Scrollbar(listframe, orient="vertical", command=self.listbox.yview)
        self.listbox.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.listbox.pack(side="left", fill="both", expand=True)
        self.listbox.bind("<<ListboxSelect>>", self.show_preview)
        if TkinterDnD:
            self.listbox.drop_target_register(DND_FILES)
            self.listbox.dnd_bind("<<Drop>>", self.drop)
            ttk.Label(left, text="ลากไฟล์มาวางในรายการได้", style="Muted.TLabel").pack(anchor="w")
        ttk.Label(left, text="ความแรงลายน้ำ").pack(anchor="w", pady=(12, 0))
        scale_row = ttk.Frame(left)
        scale_row.pack(fill="x")
        ttk.Scale(scale_row, from_=16, to=64, variable=self.strength,
                  command=self.strength_changed).pack(side="left", fill="x", expand=True)
        self.strength_label = ttk.Label(scale_row, text="32", width=4)
        self.strength_label.pack(side="right")
        ttk.Label(left, text="โฟลเดอร์ผลลัพธ์").pack(anchor="w", pady=(10, 0))
        folder_row = ttk.Frame(left)
        folder_row.pack(fill="x")
        self.folder_button = ttk.Button(folder_row, text="เลือกโฟลเดอร์", command=self.choose_folder)
        self.folder_button.pack(side="left")
        ttk.Button(folder_row, text="ใช้ที่เดิม", command=self.reset_folder).pack(side="left", padx=5)
        ttk.Label(left, textvariable=self.output_dir, wraplength=300, style="Muted.TLabel").pack(anchor="w")
        self.reset_folder()
        actions = ttk.Frame(left)
        actions.pack(fill="x", pady=(12, 0))
        self.embed_button = ttk.Button(actions, text="ฝังลายน้ำทั้งหมด", style="Accent.TButton",
                                       command=lambda: self.start("embed"))
        self.embed_button.pack(side="left")
        self.verify_button = ttk.Button(actions, text="ตรวจทั้งหมด", command=lambda: self.start("verify"))
        self.verify_button.pack(side="left", padx=6)
        ttk.Label(right, text="ภาพตัวอย่าง", font=("TkDefaultFont", 14, "bold")).pack(anchor="w")
        mode = ttk.Frame(right)
        mode.pack(fill="x", pady=7)
        for value, label in [("original", "ต้นฉบับ"), ("result", "ผลลัพธ์")]:
            ttk.Radiobutton(mode, text=label, value=value, variable=self.preview_mode,
                            command=self.show_preview).pack(side="left", padx=(0, 12))
        self.canvas = tk.Canvas(right, background="#e4eaed", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Configure>", self.show_preview)
        ttk.Label(outer, textvariable=self.status, wraplength=850, style="Muted.TLabel").pack(fill="x", pady=(12, 0))
        root.after(100, self.poll)

    def strength_changed(self, value):
        self.strength_label.configure(text=str(round(float(value))))

    def reset_folder(self):
        self.output_dir.set("บันทึกข้างไฟล์ต้นฉบับ")

    def choose_folder(self):
        folder = filedialog.askdirectory(parent=self.root)
        if folder:
            self.output_dir.set(folder)

    def add_files(self):
        files = filedialog.askopenfilenames(parent=self.root, filetypes=[
            ("รูปภาพ", "*.jpg *.jpeg *.png *.bmp *.tif *.tiff *.webp"), ("ทุกไฟล์", "*")])
        self.add_paths(files)

    def drop(self, event):
        if not self.busy:
            self.add_paths(self.root.tk.splitlist(event.data))

    def add_paths(self, files):
        if self.busy:
            return
        for name in files:
            path = Path(name).resolve()
            if path.is_file() and path not in self.paths:
                self.paths.append(path)
                self.listbox.insert("end", path.name)
        if self.paths and not self.listbox.curselection():
            self.listbox.selection_set(0)
        self.status.set(f"มีภาพ {len(self.paths)} ไฟล์")
        self.show_preview()

    def remove(self):
        if self.busy:
            return
        for i in reversed(self.listbox.curselection()):
            self.results.pop(self.paths[i], None)
            del self.paths[i]
            self.listbox.delete(i)
        if self.paths:
            self.listbox.selection_set(0)
        self.status.set(f"มีภาพ {len(self.paths)} ไฟล์")
        self.show_preview()

    def clear(self):
        if self.busy:
            return
        self.paths.clear()
        self.results.clear()
        self.listbox.delete(0, "end")
        self.status.set("เลือกภาพเพื่อเริ่มต้น")
        self.show_preview()

    def show_preview(self, event=None):
        self.canvas.delete("all")
        width, height = self.canvas.winfo_width(), self.canvas.winfo_height()
        selection = self.listbox.curselection()
        path = self.paths[selection[0]] if selection else None
        if path and self.preview_mode.get() == "result":
            path = self.results.get(path)
        if not path or width < 10 or height < 10:
            self.canvas.create_text(width / 2, height / 2, text="ยังไม่มีภาพตัวอย่าง", fill="#526471")
            return
        try:
            with Image.open(path) as source:
                image = ImageOps.exif_transpose(source).convert("RGBA")
                image.thumbnail((max(1, width - 16), max(1, height - 16)), Image.Resampling.LANCZOS)
            self.preview_image = ImageTk.PhotoImage(image)
            self.canvas.create_image(width / 2, height / 2, image=self.preview_image)
        except (OSError, ValueError):
            self.canvas.create_text(width / 2, height / 2, text="เปิดภาพไม่ได้", fill="#526471")

    def set_busy(self, busy):
        self.busy = busy
        for button in (self.add_button, self.remove_button, self.clear_button, self.folder_button,
                       self.embed_button, self.verify_button):
            button.configure(state="disabled" if busy else "normal")

    def start(self, mode):
        if self.busy or not self.paths:
            if not self.paths:
                messagebox.showinfo("ยังไม่มีภาพ", "กรุณาเพิ่มภาพก่อน", parent=self.root)
            return
        files = list(self.paths)
        strength = round(self.strength.get())
        folder_text = self.output_dir.get()
        folder = None if folder_text == "บันทึกข้างไฟล์ต้นฉบับ" else Path(folder_text)
        self.set_busy(True)
        self.status.set("กำลังประมวลผล…")

        def worker():
            messages = []
            for path in files:
                try:
                    if mode == "embed":
                        parent = folder or path.parent
                        dest = parent / (path.stem + "_watermarked.png")
                        n = 2
                        while dest.exists() or dest == path:
                            dest = parent / (path.stem + f"_watermarked_{n}.png")
                            n += 1
                        watermark.embed(path, dest, strength)
                        self.events.put(("result", (path, dest)))
                        messages.append(f"{path.name}: บันทึก {dest.name}")
                    else:
                        found = watermark.verify(path)
                        messages.append(f"{path.name}: {'พบลายน้ำ' if found else 'ไม่พบลายน้ำ'}")
                except (OSError, ValueError, MemoryError) as exc:
                    messages.append(f"{path.name}: ผิดพลาด ({exc})")
                self.events.put(("progress", len(messages)))
            self.events.put(("done", (mode, messages)))

        threading.Thread(target=worker, daemon=True).start()

    def poll(self):
        try:
            while True:
                kind, data = self.events.get_nowait()
                if kind == "result":
                    self.results[data[0]] = data[1]
                elif kind == "progress":
                    self.status.set(f"ประมวลผลแล้ว {data}/{len(self.paths)}")
                elif kind == "done":
                    mode, messages = data
                    self.set_busy(False)
                    if mode == "embed":
                        self.preview_mode.set("result")
                    self.show_preview()
                    self.status.set("เสร็จแล้ว")
                    self.report(messages)
        except queue.Empty:
            pass
        self.root.after(100, self.poll)

    def report(self, messages):
        win = tk.Toplevel(self.root)
        win.title("ผลการประมวลผล")
        win.geometry("620x350")
        frame = ttk.Frame(win, padding=12)
        frame.pack(fill="both", expand=True)
        text = tk.Text(frame, wrap="word", font=("TkDefaultFont", 11))
        scroll = ttk.Scrollbar(frame, command=text.yview)
        text.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        text.pack(fill="both", expand=True)
        text.insert("1.0", "\n".join(messages))
        text.configure(state="disabled")
        ttk.Button(win, text="ปิด", command=win.destroy).pack(pady=(0, 10))


def main():
    root = TkinterDnD.Tk() if TkinterDnD else tk.Tk()
    app = WatermarkApp(root)

    def close():
        if app.busy:
            messagebox.showinfo("กำลังทำงาน", "กรุณารอให้ประมวลผลเสร็จก่อนปิด", parent=root)
        else:
            root.destroy()

    root.protocol("WM_DELETE_WINDOW", close)
    root.mainloop()


if __name__ == "__main__":
    main()
