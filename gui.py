import customtkinter as ctk
import generator
import threading
import time
from datetime import datetime
import pystray
from PIL import Image
import sys

# --- SŁOWNIKI TŁUMACZEŃ INTERFEJSU ---
LANG_MAP = {
    "PL": {
        "title": "IT Relay Node v3.5.0",
        "tab_auto": "Automatyzacja",
        "tab_sched": "Harmonogram",
        "btn_save": "ZAPISZ KONFIG",
        "lbl_lookback": "Zakres dat",
        "opt_now": "Od teraz",
        "opt_custom": "Dzień wstecz (RRRR-MM-DD):",
        "lbl_whitelist": "LISTA NADAWCÓW (White-list):",
        "lbl_targets": "LISTA ODBIORCÓW (Cele):",
        "placeholder_key": "Słowo kluczowe w temacie (opcjonalnie)",
        "lbl_custom_msg": "Własna treść dołączana do maila:",
        "btn_start": "URUCHOM MONITORING",
        "btn_stop": "STOP MONITORING",
        "lbl_interval": "Interwał skanowania:",
        "lbl_days": "Dni wysyłki:",
        "btn_add_hour": "+ Dodaj Godzinę (HHMM + Enter)",
        "log_saved": "KONFIGURACJA ZAPISANA.",
        "log_scanner": "[SKANER] Szukam od:",
        "log_found": "ZNALEZIONO:",
        "log_sending": "Okno aktywne. Przesyłam...",
        "tray_show": "Pokaż",
        "tray_exit": "Wyjdź"
    },
    "EN": {
        "title": "IT Relay Node v3.5.0",
        "tab_auto": "Automation",
        "tab_sched": "Schedule",
        "btn_save": "SAVE CONFIG",
        "lbl_lookback": "Date Range",
        "opt_now": "From now",
        "opt_custom": "Backdate (YYYY-MM-DD):",
        "lbl_whitelist": "SENDER LIST (White-list):",
        "lbl_targets": "RECIPIENT LIST (Targets):",
        "placeholder_key": "Subject keyword (optional)",
        "lbl_custom_msg": "Custom message body:",
        "btn_start": "START MONITORING",
        "btn_stop": "STOP MONITORING",
        "lbl_interval": "Scan interval:",
        "lbl_days": "Dispatch days:",
        "btn_add_hour": "+ Add Time (HHMM + Enter)",
        "log_saved": "CONFIGURATION SAVED.",
        "log_scanner": "[SCANNER] Searching from:",
        "log_found": "FOUND:",
        "log_sending": "Window active. Relaying...",
        "tray_show": "Show",
        "tray_exit": "Exit"
    }
}

ctk.set_appearance_mode("Dark")

class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.lang = "PL"
        self.title("IT Relay Node v3.5.0")
        self.geometry("1280x850")
        
        self.auto_active = False
        self.bufor_maili = set()
        self.aktywne_godziny = {}
        self.start_monitoring_time = datetime.now()
        self.tray_icon = None

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.setup_ui()
        self.load_config()
        self.update_ui_text() 
        self.show_auto()
        self.protocol("WM_DELETE_WINDOW", self.on_closing)

    def setup_ui(self):
        # --- SIDEBAR ---
        self.sidebar = ctk.CTkFrame(self, width=200, corner_radius=0)
        self.sidebar.grid(row=0, column=0, rowspan=2, sticky="nsew")
        
        self.lbl_logo = ctk.CTkLabel(self.sidebar, text="RELE v3.5", font=("Arial", 20, "bold"))
        self.lbl_logo.pack(pady=30)
        
        self.btn_tab_auto = ctk.CTkButton(self.sidebar, text="", command=self.show_auto)
        self.btn_tab_auto.pack(pady=10, padx=20)
        
        self.btn_tab_sched = ctk.CTkButton(self.sidebar, text="", command=self.show_sched)
        self.btn_tab_sched.pack(pady=10, padx=20)

        # Dynamiczny przełącznik języka (PL/EN)
        self.lang_switch = ctk.CTkSegmentedButton(self.sidebar, values=["PL", "EN"], command=self.change_lang)
        self.lang_switch.pack(side="bottom", pady=60, padx=20)
        self.lang_switch.set("PL")

        self.btn_save_all = ctk.CTkButton(self.sidebar, text="", fg_color="#1f538d", command=self.save_full_config)
        self.btn_save_all.pack(side="bottom", pady=20, padx=20)

        # --- CONTENT FRAMES ---
        self.frame_auto = ctk.CTkFrame(self, fg_color="transparent")
        self.frame_sched = ctk.CTkFrame(self, fg_color="transparent")
        
        # --- ZAKŁADKA AUTOMATYZACJA ---
        look_f = ctk.CTkFrame(self.frame_auto); look_f.pack(fill="x", padx=20, pady=10)
        self.look_var = ctk.StringVar(value="now")
        self.rad_now = ctk.CTkRadioButton(look_f, text="", variable=self.look_var, value="now")
        self.rad_now.pack(side="left", padx=10)
        self.rad_custom = ctk.CTkRadioButton(look_f, text="", variable=self.look_var, value="custom")
        self.rad_custom.pack(side="left", padx=10)
        self.ent_custom_date = ctk.CTkEntry(look_f, width=120)
        self.ent_custom_date.pack(side="left", padx=5)
        self.ent_custom_date.bind("<KeyRelease>", self.format_date_input)

        # Pola list nadawców i odbiorców umieszczone obok siebie
        lists_frame = ctk.CTkFrame(self.frame_auto, fg_color="transparent")
        lists_frame.pack(fill="both", expand=True, padx=20, pady=5)
        
        f_left = ctk.CTkFrame(lists_frame); f_left.pack(side="left", expand=True, fill="both", padx=5)
        self.lbl_in = ctk.CTkLabel(f_left, text=""); self.lbl_in.pack(pady=2)
        self.txt_in = ctk.CTkTextbox(f_left, height=200); self.txt_in.pack(fill="both", expand=True, padx=5, pady=5)

        f_right = ctk.CTkFrame(lists_frame); f_right.pack(side="left", expand=True, fill="both", padx=5)
        self.lbl_out = ctk.CTkLabel(f_right, text=""); self.lbl_out.pack(pady=2)
        self.txt_out = ctk.CTkTextbox(f_right, height=200); self.txt_out.pack(fill="both", expand=True, padx=5, pady=5)

        self.ent_key = ctk.CTkEntry(self.frame_auto, width=400); self.ent_key.pack(pady=10)
        self.lbl_msg = ctk.CTkLabel(self.frame_auto, text=""); self.lbl_msg.pack()
        self.txt_custom_msg = ctk.CTkTextbox(self.frame_auto, height=80); self.txt_custom_msg.pack(fill="x", padx=20, pady=5)
        
        self.btn_run = ctk.CTkButton(self.frame_auto, height=50, font=("Arial", 16, "bold"), command=self.toggle_auto)
        self.btn_run.pack(pady=10)
        
        self.lbl_freq = ctk.CTkLabel(self.frame_auto, text=""); self.lbl_freq.pack()
        self.slider = ctk.CTkSlider(self.frame_auto, from_=5, to=60, command=self.update_slider_lbl); self.slider.pack(pady=5)

        # --- ZAKŁADKA HARMONOGRAM ---
        self.days_vars = []
        d_f = ctk.CTkFrame(self.frame_sched); d_f.pack(pady=10)
        days_short = ["Pon", "Wt", "Śr", "Czw", "Pt", "Sob", "Ndz"]
        for d in days_short:
            v = ctk.StringVar(value="off")
            ctk.CTkCheckBox(d_f, text=d, variable=v, onvalue=d, offvalue="off", width=70).pack(side="left")
            self.days_vars.append(v)
        
        self.sched_scroll = ctk.CTkScrollableFrame(self.frame_sched, height=450); self.sched_scroll.pack(fill="both", expand=True, padx=40)
        self.btn_add_hour = ctk.CTkButton(self.frame_sched, text="", command=lambda: self.add_hour_row(""))
        self.btn_add_hour.pack(pady=10)

        # --- LOGI ---
        self.log_box = ctk.CTkTextbox(self, height=180, font=("Consolas", 11), fg_color="#0a0a0a", text_color="#00ff00")
        self.log_box.grid(row=1, column=1, sticky="nsew", padx=20, pady=(0, 20))

    def change_lang(self, new_lang):
        self.lang = new_lang
        self.update_ui_text()
        self.log_info(f"Language changed to: {new_lang}")

    def update_ui_text(self):
        m = LANG_MAP[self.lang]
        self.title(m["title"])
        self.btn_tab_auto.configure(text=m["tab_auto"])
        self.btn_tab_sched.configure(text=m["tab_sched"])
        self.btn_save_all.configure(text=m["btn_save"])
        self.rad_now.configure(text=m["opt_now"])
        self.rad_custom.configure(text=m["opt_custom"])
        self.lbl_in.configure(text=m["lbl_whitelist"])
        self.lbl_out.configure(text=m["lbl_targets"])
        self.ent_key.configure(placeholder_text=m["placeholder_key"])
        self.lbl_msg.configure(text=m["lbl_custom_msg"])
        self.btn_run.configure(text=m["btn_stop"] if self.auto_active else m["btn_start"],
                               fg_color="#e74c3c" if self.auto_active else "#2ecc71")
        self.btn_add_hour.configure(text=m["btn_add_hour"])
        self.update_slider_lbl(self.slider.get())

    def format_date_input(self, event):
        val = "".join([c for c in self.ent_custom_date.get() if c.isdigit()])
        res = ""
        if len(val) > 0: res = val[:4]
        if len(val) > 4: res += "-" + val[4:6]
        if len(val) > 6: res += "-" + val[6:8]
        self.ent_custom_date.delete(0, "end"); self.ent_custom_date.insert(0, res[:10])

    def add_hour_row(self, val=""):
        rid = str(time.time())
        row = ctk.CTkFrame(self.sched_scroll); row.pack(fill="x", pady=2)
        e = ctk.CTkEntry(row, width=100); e.insert(0, val); e.pack(side="left", padx=10)
        e.bind("<KeyRelease>", lambda ev: e.delete(0, "end") or e.insert(0, "".join([c for c in e.get() if c.isdigit()])[:4]))
        e.bind("<Return>", lambda ev: self.handle_enter(rid, e))
        ctk.CTkButton(row, text="X", width=40, fg_color="#a12323", command=lambda: row.destroy() or self.aktywne_godziny.pop(rid, None)).pack(side="right", padx=10)
        if val: self.aktywne_godziny[rid] = val
        e.focus_set()

    def handle_enter(self, rid, e):
        v = e.get()
        if len(v) == 4:
            f = f"{v[:2]}:{v[2:]}"; e.delete(0, "end"); e.insert(0, f)
            self.aktywne_godziny[rid] = f; self.add_hour_row("")

    def toggle_auto(self):
        self.auto_active = not self.auto_active
        self.update_ui_text() 
        if self.auto_active:
            self.start_monitoring_time = datetime.now()
            threading.Thread(target=self.main_engine, daemon=True).start()

    def main_engine(self):
        while self.auto_active:
            m = LANG_MAP[self.lang]
            if self.look_var.get() == "now":
                look_dt = self.start_monitoring_time
            else:
                try: look_dt = datetime.strptime(self.ent_custom_date.get(), "%Y-%m-%d").replace(hour=0, minute=0, second=1)
                except: look_dt = self.start_monitoring_time

            nadawcy = self.txt_in.get("1.0", "end-1c").split("\n")
            znalezione, raport = generator.sprawdz_poczte_diagnostyka(nadawcy, self.ent_key.get(), look_dt)
            self.log_info(f"{m['log_scanner']} {raport}")

            for mail in znalezione:
                if mail["entry_id"] not in self.bufor_maili:
                    self.bufor_maili.add(mail["entry_id"])
                    self.log_info(f"   >>> {m['log_found']} {mail['subject']}")

            now = datetime.now()
            curr_t = now.strftime("%H:%M")
            aktywne_dni = [v.get() for v in self.days_vars if v.get() != "off"]
            dzis_str = ["Pon", "Wt", "Śr", "Czw", "Pt", "Sob", "Ndz"][now.weekday()]
            
            if (not aktywne_dni or dzis_str in aktywne_dni) and curr_t in self.aktywne_godziny.values():
                if self.bufor_maili:
                    self.log_info(f"{m['log_sending']} ({curr_t})")
                    odb = self.txt_out.get("1.0", "end-1c").split("\n")
                    msg = self.txt_custom_msg.get("1.0", "end-1c")
                    for eid in list(self.bufor_maili):
                        if generator.wyslij_z_bufora(eid, odb, msg): self.bufor_maili.remove(eid)
                    time.sleep(61)
            time.sleep(int(self.slider.get()))

    def on_closing(self):
        self.save_full_config()
        self.withdraw()
        if not self.tray_icon:
            img = Image.new('RGB', (64, 64), (31, 116, 185))
            m = LANG_MAP[self.lang]
            self.tray_icon = pystray.Icon("ITRelay", img, "Relay Node", 
                                         pystray.Menu(pystray.MenuItem(m["tray_show"], self.restore), 
                                                      pystray.MenuItem(m["tray_exit"], self.quit_app)))
            threading.Thread(target=self.tray_icon.run, daemon=True).start()

    def restore(self):
        if self.tray_icon: self.tray_icon.stop(); self.tray_icon = None
        self.after(0, self.deiconify)

    def quit_app(self):
        if self.tray_icon: self.tray_icon.stop()
        self.destroy(); sys.exit()

    def save_full_config(self):
        d = {"whitelist": self.txt_in.get("1.0", "end-1c"), "targets": self.txt_out.get("1.0", "end-1c"), 
             "keyword": self.ent_key.get(), "days": [v.get() for v in self.days_vars], 
             "hours": list(self.aktywne_godziny.values()), "custom_date": self.ent_custom_date.get(), 
             "custom_msg": self.txt_custom_msg.get("1.0", "end-1c"), "interval": self.slider.get(),
             "lang": self.lang}
        generator.zapisz_ustawienia_v3(d)
        self.log_info(LANG_MAP[self.lang]["log_saved"])

    def load_config(self):
        d = generator.zaladuj_ustawienia_v3()
        self.lang = d.get("lang", "PL")
        self.lang_switch.set(self.lang)
        self.txt_in.insert("1.0", d.get("whitelist", "")); self.txt_out.insert("1.0", d.get("targets", ""))
        self.ent_key.insert(0, d.get("keyword", "")); self.ent_custom_date.insert(0, d.get("custom_date", ""))
        self.txt_custom_msg.insert("1.0", d.get("custom_msg", "")); self.slider.set(d.get("interval", 5))
        for i, v in enumerate(self.days_vars): 
            if i < len(d.get("days", [])): v.set(d["days"][i])
        for h in d.get("hours", []): self.add_hour_row(h)

    def log_info(self, m): 
        self.log_box.insert("end", f"[{datetime.now().strftime('%H:%M:%S')}] {m}\n"); self.log_box.see("end")

    def show_auto(self): self.frame_sched.grid_forget(); self.frame_auto.grid(row=0, column=1, sticky="nsew", padx=20, pady=20)
    def show_sched(self): self.frame_auto.grid_forget(); self.frame_sched.grid(row=0, column=1, sticky="nsew", padx=20, pady=20)
    def update_slider_lbl(self, v): 
        txt = LANG_MAP[self.lang]["lbl_interval"]
        self.lbl_freq.configure(text=f"{txt} {int(v)}s")

if __name__ == "__main__":
    App().mainloop()