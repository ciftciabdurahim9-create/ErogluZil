
import tkinter as tk
from tkinter import ttk, messagebox

SCHOOL = "EROĞLU NURİ İMAM HATİP LİSESİ"

class ErogluZil:
    def __init__(self, root):
        self.root = root
        self.root.title("Eroğlu Zil | Okul Zil Yönetim Sistemi")
        self.root.geometry("1100x720")
        self.root.minsize(900, 600)
        self.root.configure(bg="#102D48")

        self.style = ttk.Style()
        self.style.theme_use("clam")
        self.style.configure(
            "Treeview",
            background="#ffffff",
            foreground="#102D48",
            rowheight=36,
            fieldbackground="#ffffff",
            font=("Segoe UI", 10)
        )
        self.style.configure(
            "Treeview.Heading",
            background="#087E91",
            foreground="white",
            font=("Segoe UI", 10, "bold")
        )

        self.header()
        self.dashboard()
        self.lesson_table()

    def header(self):
        header = tk.Frame(self.root, bg="#102D48", height=100)
        header.pack(fill="x", padx=25, pady=20)

        tk.Label(
            header, text="🏫  EROĞLU ZİL",
            bg="#102D48", fg="#ffffff",
            font=("Segoe UI", 25, "bold")
        ).pack(anchor="w")

        tk.Label(
            header, text=SCHOOL,
            bg="#102D48", fg="#50C7CF",
            font=("Segoe UI", 11)
        ).pack(anchor="w")

    def dashboard(self):
        panel = tk.Frame(self.root, bg="#087E91")
        panel.pack(fill="x", padx=25, pady=10)

        tk.Label(
            panel, text="OKUL ZİL YÖNETİM SİSTEMİ",
            bg="#087E91", fg="white",
            font=("Segoe UI", 15, "bold")
        ).pack(pady=15)

        self.clock = tk.Label(
            panel, text="",
            bg="#087E91", fg="white",
            font=("Segoe UI", 25, "bold")
        )
        self.clock.pack(pady=5)
        self.update_clock()

    def update_clock(self):
        from datetime import datetime
        self.clock.config(
            text=datetime.now().strftime("%H:%M:%S")
        )
        self.root.after(1000, self.update_clock)

    def lesson_table(self):
        container = tk.Frame(self.root, bg="#102D48")
        container.pack(fill="both", expand=True, padx=25, pady=20)

        tk.Label(
            container, text="GÜNLÜK DERS VE ZİL PROGRAMI",
            bg="#102D48", fg="white",
            font=("Segoe UI", 14, "bold")
        ).pack(anchor="w", pady=10)

        columns = (
            "lesson", "student", "teacher", "end"
        )

        self.table = ttk.Treeview(
            container, columns=columns,
            show="headings", height=10
        )

        headings = {
            "lesson": "DERS",
            "student": "ÖĞRENCİ GİRİŞ",
            "teacher": "ÖĞRETMEN GİRİŞ",
            "end": "DERS BİTİŞ"
        }

        for col, title in headings.items():
            self.table.heading(col, text=title)
            self.table.column(col, anchor="center", width=200)

        for i in range(1, 11):
            self.table.insert(
                "", "end",
                values=(f"{i}. Ders", "--:--", "--:--", "--:--")
            )

        self.table.pack(fill="both", expand=True)

        tk.Button(
            container,
            text="PROGRAMI DÜZENLE",
            bg="#087E91", fg="white",
            font=("Segoe UI", 11, "bold"),
            relief="flat", padx=20, pady=12,
            command=self.edit_notice
        ).pack(anchor="e", pady=15)

    def edit_notice(self):
        messagebox.showinfo(
            "Eroğlu Zil",
            "Bir sonraki aşamada 30 zilin düzenleme "
            "ve müzik atama ekranını ekleyeceğiz."
        )


if __name__ == "__main__":
    root = tk.Tk()
    app = ErogluZil(root)
    root.mainloop()
      
