import tkinter as tk
from tkinter import ttk, messagebox
import pandas as pd
import os
from PIL import Image, ImageTk


class RustItemManager:
    def __init__(self, root):
        self.root = root
        self.root.title("Rust Item Binder v14.1 - Repair Mode")
        self.root.geometry("1250x850")

        self.selected_ids = []
        self.image_cache = {}
        self.cache_dir = "item_images_cache"

        # Placeholder resim
        self.placeholder_img = ImageTk.PhotoImage(Image.new('RGBA', (36, 36), color=(60, 60, 60, 255)))

        if self.load_data():
            self.setup_ui()
        else:
            messagebox.showerror("Hata", "Veri dosyası (Excel/CSV) okunamadı!")
            self.root.destroy()

    def load_data(self):
        try:
            file_path = 'rust_items.xlsx - Sayfa1.csv'
            if not os.path.exists(file_path):
                file_path = 'rust_items.xlsx'

            df_raw = pd.read_csv(file_path, header=None) if file_path.endswith('.csv') else pd.read_excel(file_path, header=None)

            h_idx = -1
            for i, row in df_raw.iterrows():
                if any('Shortname' in str(x) for x in row.values):
                    h_idx = i
                    break

            if h_idx == -1:
                return False

            self.df = pd.read_csv(file_path, skiprows=h_idx) if file_path.endswith('.csv') else pd.read_excel(file_path, skiprows=h_idx)
            self.df.columns = [str(c).strip() for c in self.df.columns]

            cols = self.df.columns.tolist()
            self.col_name = cols[0]
            self.col_short = cols[1]
            self.col_id = cols[2]

            self.df[self.col_id] = pd.to_numeric(self.df[self.col_id], errors='coerce')
            self.df = self.df.dropna(subset=[self.col_id])
            self.df[self.col_id] = self.df[self.col_id].astype(int).astype(str)

            return True
        except Exception as e:
            print(f"Yükleme Hatası: {e}")
            return False

    def get_image(self, iid, sn):
        if iid in self.image_cache:
            return self.image_cache[iid]

        for name in [f"{iid}.png", f"{sn}.png"]:
            path = os.path.join(self.cache_dir, name)
            if os.path.exists(path):
                try:
                    img = Image.open(path).convert("RGBA")
                    img = img.resize((36, 36), Image.Resampling.LANCZOS)
                    tk_img = ImageTk.PhotoImage(img)
                    self.image_cache[iid] = tk_img
                    return tk_img
                except Exception as e:
                    print(f"Resim hatası ({path}): {e}")
                    continue
        return self.placeholder_img

    def setup_ui(self):
        # Arama
        u_f = tk.Frame(self.root)
        u_f.pack(fill="x", padx=20, pady=10)
        tk.Label(u_f, text="🔍 Ara:", font=("Arial", 11)).pack(side="left")
        self.s_var = tk.StringVar()
        self.s_var.trace_add("write", self.filter_list)
        tk.Entry(u_f, textvariable=self.s_var, font=("Arial", 12)).pack(side="left", fill="x", expand=True, padx=10)

        # PanedWindow (weight sorunu çözüldü)
        pane = tk.PanedWindow(self.root, orient="horizontal", sashwidth=6, bg="#aaa")
        pane.pack(expand=True, fill="both", padx=20, pady=5)

        # SOL: Resimli Liste
        l_f = tk.Frame(pane)
        self.tree = ttk.Treeview(l_f, columns=("name", "short", "id"), show="tree headings")

        self.tree.heading("#0", text="Resim")
        self.tree.heading("name", text="Eşya Adı")
        self.tree.heading("short", text="Shortname")
        self.tree.heading("id", text="ID")

        self.tree.column("#0", width=50, stretch=False, anchor="center")
        self.tree.column("name", width=340, anchor="w")
        self.tree.column("short", width=140, anchor="w")
        self.tree.column("id", width=110, anchor="center")

        style = ttk.Style()
        style.configure("Treeview", rowheight=44)

        sc = ttk.Scrollbar(l_f, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sc.set)

        self.tree.pack(side="left", expand=True, fill="both")
        sc.pack(side="right", fill="y")

        pane.add(l_f)   # weight kaldırıldı

        # SAĞ: Seçilenler
        r_f = tk.LabelFrame(pane, text=" Seçilen Craft Listesi ", font=("Arial", 10, "bold"))
        self.sel_list = tk.Listbox(r_f, font=("Arial", 11), bg="#f8f8f8", selectbackground="#0078d7")
        self.sel_list.pack(expand=True, fill="both", padx=6, pady=6)
        pane.add(r_f)   # weight kaldırıldı

        # ALT: Bind alanı
        b_f = tk.Frame(self.root)
        b_f.pack(fill="x", padx=20, pady=10)

        self.cmd_box = tk.Text(b_f, height=4, font=("Consolas", 11), bg="#1e1e1e", fg="#00ff00", padx=12, pady=10)
        self.cmd_box.pack(fill="x", pady=5)

        btn_f = tk.Frame(b_f)
        btn_f.pack(fill="x")

        tk.Button(btn_f, text="📋 BİNDİ KOPYALA", bg="#0078d7", fg="white", width=25, height=2,
                  command=self.copy_cmd).pack(side="left", padx=5)
        tk.Button(btn_f, text="🔧 SİSTEM TESTİ", bg="#555", fg="white", width=20, height=2,
                  command=self.run_test).pack(side="right", padx=5)

        # Olaylar
        self.tree.bind("<Double-1>", self.add_item)
        self.sel_list.bind("<Double-1>", self.rem_item)

        self.refresh_tree(self.df)

    def run_test(self):
        files = os.listdir(self.cache_dir) if os.path.exists(self.cache_dir) else []
        report = f"Cache Klasörü: {'✅ Var' if os.path.exists(self.cache_dir) else '❌ Yok'}\n"
        report += f"Resim Sayısı: {len(files)}\n"
        if files:
            report += f"Örnek: {files[0]}\n"
        if not self.df.empty:
            report += f"İlk ID: {self.df[self.col_id].iloc[0]}.png"
        messagebox.showinfo("Sistem Testi", report)

    def refresh_tree(self, data):
        self.tree.delete(*self.tree.get_children())
        for _, row in data.iterrows():
            iid = str(row[self.col_id])
            sn = str(row[self.col_short])
            name = str(row[self.col_name])

            img = self.get_image(iid, sn)
            self.tree.insert("", "end", image=img, values=(name, sn, iid))

    def filter_list(self, *args):
        v = self.s_var.get().lower().strip()
        if not v:
            self.refresh_tree(self.df)
            return

        res = self.df[
            self.df[self.col_name].astype(str).str.lower().str.contains(v) |
            self.df[self.col_short].astype(str).str.lower().str.contains(v)
        ]
        self.refresh_tree(res)

    def add_item(self, e):
        s = self.tree.selection()
        if s:
            values = self.tree.item(s)['values']
            iid = values[2]
            name = values[0]

            if iid not in self.selected_ids:
                self.selected_ids.append(iid)
                self.sel_list.insert(tk.END, f" • {name}")
                self.update_bind()

    def rem_item(self, e):
        idx = self.sel_list.curselection()
        if idx:
            self.selected_ids.pop(idx[0])
            self.sel_list.delete(idx[0])
            self.update_bind()

    def update_bind(self):
        if self.selected_ids:
            crafts = ' ; '.join([f'craft.add {x}' for x in self.selected_ids])
            txt = f"bind F11 {crafts}"
        else:
            txt = ""

        self.cmd_box.delete("1.0", tk.END)
        self.cmd_box.insert("1.0", txt)

    def copy_cmd(self):
        c = self.cmd_box.get("1.0", tk.END).strip()
        if c:
            self.root.clipboard_clear()
            self.root.clipboard_append(c)
            messagebox.showinfo("Başarılı", "Bind komutu kopyalandı!")


if __name__ == "__main__":
    root = tk.Tk()
    app = RustItemManager(root)
    root.mainloop()