import customtkinter as ctk
from tkinter import messagebox
import csv
import os
import json
import shutil
import mplcursors
from tkinter import simpledialog
from tkinter import ttk
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import pandas as pd
from datetime import datetime

# ---------- Configuration ----------
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

CONFIG_FILE = "config.json"
AIM_FILE = "my_aim_data.csv"
TIME_KPM_FILE = "time_kpm_data.csv"


# ---------- Helper Functions ----------
def load_config():
    if not os.path.exists(CONFIG_FILE):
        return {"dividend": None, "goal_hitrate": None, "goal_time": None, "goal_kpm": None}
    with open(CONFIG_FILE, 'r') as f:
        return json.load(f)


def save_config(config):
    with open(CONFIG_FILE, 'w') as f:
        json.dump(config, f, indent=2)


def load_dividend():
    return load_config().get("dividend")


def save_dividend(dividend):
    config = load_config()
    config["dividend"] = dividend
    save_config(config)


def is_valid_date(date_str):
    try:
        datetime.strptime(date_str, '%Y-%m-%d')
        return True
    except ValueError:
        return False


def parse_time_to_seconds(time_str):
    try:
        if ':' in time_str:
            parts = time_str.split(':')
            if len(parts) != 2:
                return None
            minutes = int(parts[0])
            seconds_part = parts[1]
            if '.' in seconds_part:
                sec, ms = seconds_part.split('.')
                seconds = int(sec) + int(ms) / (10 ** len(ms))
            else:
                seconds = int(seconds_part)
            return minutes * 60 + seconds
        else:
            return float(time_str)
    except (ValueError, IndexError):
        return None


def get_interpretation(pct, metric_type="hitrate"):
    """Return human-readable interpretation based on percentage change."""
    if metric_type == "time":
        if pct < -20:
            return "🚀 Massive speed improvement!"
        elif pct < -10:
            return "⚡ Strong speed improvement"
        elif pct < -5:
            return "👍 Moderate speed improvement"
        elif pct < 0:
            return "📈 Slight speed improvement"
        elif pct == 0:
            return "➡️ No change"
        elif pct < 5:
            return "📉 Slight slowdown"
        elif pct < 10:
            return "⚠️ Moderate slowdown"
        else:
            return "🔻 Significant slowdown"
    else:
        if pct > 20:
            return "🚀 Massive improvement!"
        elif pct > 10:
            return "⚡ Strong improvement"
        elif pct > 5:
            return "👍 Moderate improvement"
        elif pct > 0:
            return "📈 Slight improvement"
        elif pct == 0:
            return "➡️ No change"
        elif pct > -5:
            return "📉 Slight decline"
        elif pct > -10:
            return "⚠️ Moderate decline"
        else:
            return "🔻 Significant decline"


# ---------- Main Application ----------
class CS2TrackerPro(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("CS2 Training Tracker Pro")
        self.geometry("1100x750")
        self.minsize(900, 600)

        try:
            self.iconbitmap("icon.ico")
        except:
            pass

        self.config_data = load_config()

        # ---------- Sidebar ----------
        self.sidebar = ctk.CTkFrame(self, width=200, corner_radius=0)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        ctk.CTkLabel(self.sidebar, text="CS2 Tracker Pro",
                     font=ctk.CTkFont(size=20, weight="bold")).pack(pady=(20, 10))

        ctk.CTkLabel(self.sidebar, text="━━━━━━━━━━━━━━",
                     text_color="gray").pack()

        self.nav_buttons = {}
        nav_items = [
            ("🎯", "Aim Tracker", self.show_aim_tab),
            ("⏱️", "Time & KPM", self.show_time_tab),
            ("⚙️", "Settings", self.show_settings_tab),
        ]

        for emoji, text, command in nav_items:
            btn = ctk.CTkButton(
                self.sidebar,
                text=f"{emoji}  {text}",
                command=command,
                fg_color="transparent",
                hover_color=("gray70", "gray30"),
                anchor="w",
                height=45,
                font=ctk.CTkFont(size=14)
            )
            btn.pack(fill="x", padx=10, pady=5)
            self.nav_buttons[text] = btn

        # Quick stats in sidebar
        self.sidebar_stats = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        self.sidebar_stats.pack(side="bottom", fill="x", padx=15, pady=20)

        self.stats_label = ctk.CTkLabel(
            self.sidebar_stats,
            text="Quick Stats",
            font=ctk.CTkFont(size=16, weight="bold")
        )
        self.stats_label.pack(anchor="w")

        self.stats_text = ctk.CTkLabel(
            self.sidebar_stats,
            text="No data yet",
            font=ctk.CTkFont(size=14),
            justify="left"
        )
        self.stats_text.pack(anchor="w", pady=(10, 0))

        # ---------- Main Content Area ----------
        self.main_frame = ctk.CTkFrame(self, corner_radius=0, fg_color="transparent")
        self.main_frame.pack(side="right", fill="both", expand=True)

        self.tab_frames = {}
        self.current_tab = None

        self.create_aim_tab()
        self.create_time_tab()
        self.create_settings_tab()

        self.show_aim_tab()
        self.update_sidebar_stats()
        self.setup_styles()

    def setup_styles(self):
        style = ttk.Style()
        style.theme_use('clam')
        style.configure("Treeview",
                        background="#2b2b2b",
                        foreground="white",
                        fieldbackground="#2b2b2b",
                        borderwidth=0,
                        font=('Consolas', 11))
        style.configure("Treeview.Heading",
                        background="#3b3b3b",
                        foreground="white",
                        font=('Segoe UI', 11, 'bold'),
                        borderwidth=1,
                        relief="flat")
        style.map("Treeview.Heading",
                  background=[('active', '#4b4b4b')])
        style.map("Treeview",
                  background=[('selected', '#4A90D9')],
                  foreground=[('selected', 'white')])

    # ---------- Tab Management ----------
    def hide_all_tabs(self):
        for frame in self.tab_frames.values():
            frame.pack_forget()

    def show_tab(self, tab_name):
        self.hide_all_tabs()
        frame = self.tab_frames[tab_name]
        frame.pack(fill="both", expand=True, padx=10, pady=10)
        self.current_tab = tab_name

        for name, btn in self.nav_buttons.items():
            if name == tab_name:
                btn.configure(fg_color=("gray75", "gray25"))
            else:
                btn.configure(fg_color="transparent")

        if tab_name == "Aim Tracker":
            self.refresh_aim_data()
        elif tab_name == "Time & KPM":
            self.refresh_time_data()

        self.update_sidebar_stats()

    def show_aim_tab(self):
        self.show_tab("Aim Tracker")

    def show_time_tab(self):
        self.show_tab("Time & KPM")

    def show_settings_tab(self):
        self.show_tab("Settings")

    def update_sidebar_stats(self):
        stats = []
        if os.path.exists(AIM_FILE):
            try:
                df = pd.read_csv(AIM_FILE)
                if not df.empty and 'Metric' in df.columns:
                    stats.append(f"🎯 Aim: {len(df)} sessions")
                    stats.append(f"   Best: {df['Metric'].max():.0%}")
            except:
                pass

        if os.path.exists(TIME_KPM_FILE):
            try:
                df = pd.read_csv(TIME_KPM_FILE)
                if not df.empty:
                    stats.append(f"⏱️ Time: {len(df)} sessions")
                    if 'Time_seconds' in df.columns:
                        stats.append(f"   Best: {df['Time_seconds'].min():.1f}s")
            except:
                pass

        if not stats:
            stats.append("No data yet")

        self.stats_text.configure(text="\n".join(stats))

    # ---------- Edit Methods ----------
    def edit_aim_entry(self, event=None):
        selected = self.aim_tree.selection()
        if not selected:
            return

        item = selected[0]
        values = self.aim_tree.item(item, "values")
        if not values:
            return

        current_date = values[0]
        dividend = load_dividend()
        if not dividend:
            messagebox.showerror("Error", "Dividend not set")
            return

        try:
            hitrate_str = values[1].strip('%')
            current_metric = float(hitrate_str) / 100.0
            raw_score = current_metric * dividend
        except ValueError:
            messagebox.showerror("Error", "Invalid data in table")
            return

        dialog = ctk.CTkToplevel(self)
        dialog.title("Edit Aim Entry")
        dialog.geometry("350x200")
        dialog.grab_set()

        ctk.CTkLabel(dialog, text="Date (YYYY-MM-DD):").pack(pady=(15, 5))
        date_var = ctk.StringVar(value=current_date)
        ctk.CTkEntry(dialog, textvariable=date_var, width=200).pack(pady=(0, 10))

        ctk.CTkLabel(dialog, text="Raw Score:").pack()
        score_var = ctk.StringVar(value=f"{raw_score:.2f}")
        ctk.CTkEntry(dialog, textvariable=score_var, width=200).pack(pady=(0, 10))

        def save_edit():
            new_date = date_var.get().strip()
            if not is_valid_date(new_date):
                messagebox.showerror("Error", "Invalid date", parent=dialog)
                return
            try:
                new_raw = float(score_var.get())
            except ValueError:
                messagebox.showerror("Error", "Invalid score", parent=dialog)
                return
            new_metric = new_raw / dividend

            with open(AIM_FILE, 'r') as f:
                lines = f.readlines()
            row_index = int(item)
            if row_index < len(lines):
                lines[row_index] = f"{new_date},{new_metric}\n"
                with open(AIM_FILE, 'w', newline='') as f:
                    f.writelines(lines)

            dialog.destroy()
            self.refresh_aim_data()
            self.update_sidebar_stats()

        ctk.CTkButton(dialog, text="Save", command=save_edit).pack(pady=10)

    def edit_time_entry(self, event=None):
        selected = self.time_tree.selection()
        if not selected:
            return

        item = selected[0]
        values = self.time_tree.item(item, "values")
        if not values:
            return

        current_date = values[0]
        try:
            current_time_sec = float(values[1])
            current_kpm = float(values[2])
        except (ValueError, IndexError):
            messagebox.showerror("Error", "Invalid table data")
            return

        minutes = int(current_time_sec // 60)
        seconds = current_time_sec % 60
        time_str = f"{minutes}:{seconds:06.3f}"

        dialog = ctk.CTkToplevel(self)
        dialog.title("Edit Time/KPM Entry")
        dialog.geometry("350x300")
        dialog.grab_set()

        ctk.CTkLabel(dialog, text="Date (YYYY-MM-DD):").pack(pady=(15, 5))
        date_var = ctk.StringVar(value=current_date)
        ctk.CTkEntry(dialog, textvariable=date_var, width=200).pack(pady=(0, 10))

        ctk.CTkLabel(dialog, text="Time (mm:ss.xxx):").pack()
        time_var = ctk.StringVar(value=time_str)
        ctk.CTkEntry(dialog, textvariable=time_var, width=200).pack(pady=(0, 10))

        ctk.CTkLabel(dialog, text="KPM:").pack()
        kpm_var = ctk.StringVar(value=f"{current_kpm:.2f}")
        ctk.CTkEntry(dialog, textvariable=kpm_var, width=200).pack(pady=(0, 10))

        def save_edit():
            new_date = date_var.get().strip()
            if not is_valid_date(new_date):
                messagebox.showerror("Error", "Invalid date", parent=dialog)
                return
            new_time = parse_time_to_seconds(time_var.get().strip())
            if new_time is None:
                messagebox.showerror("Error", "Invalid time format", parent=dialog)
                return
            try:
                new_kpm = float(kpm_var.get())
            except ValueError:
                messagebox.showerror("Error", "Invalid KPM", parent=dialog)
                return

            with open(TIME_KPM_FILE, 'r') as f:
                lines = f.readlines()
            row_index = int(item)
            if row_index < len(lines):
                lines[row_index] = f"{new_date},{new_time},{new_kpm}\n"
                with open(TIME_KPM_FILE, 'w', newline='') as f:
                    f.writelines(lines)

            dialog.destroy()
            self.refresh_time_data()
            self.update_sidebar_stats()

        ctk.CTkButton(dialog, text="Save", command=save_edit).pack(pady=10)

    # ---------- Aim Tracker Tab ----------
    def create_aim_tab(self):
        frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        self.tab_frames["Aim Tracker"] = frame

        # ---------- Content Frame ----------
        self.aim_content = ctk.CTkFrame(frame, fg_color="transparent")
        self.aim_content.pack(fill="both", expand=True)

        header = ctk.CTkFrame(self.aim_content, fg_color="transparent")
        header.pack(fill="x", pady=(0, 10))

        ctk.CTkLabel(header, text="🎯 Aim Tracker",
                     font=ctk.CTkFont(size=24, weight="bold")).pack(side="left")

        self.aim_dividend_label = ctk.CTkLabel(
            header,
            text="Dividend: --",
            font=ctk.CTkFont(size=14),
            text_color="gray"
        )
        self.aim_dividend_label.pack(side="right")

        # Add Entry Card
        card1 = ctk.CTkFrame(self.aim_content, corner_radius=10)
        card1.pack(fill="x", pady=(0, 10))

        ctk.CTkLabel(card1, text="Add Single Entry",
                     font=ctk.CTkFont(size=14, weight="bold")).pack(anchor="w", padx=15, pady=(10, 5))

        entry_row = ctk.CTkFrame(card1, fg_color="transparent")
        entry_row.pack(fill="x", padx=15, pady=(0, 10))

        ctk.CTkLabel(entry_row, text="Date:").pack(side="left", padx=(0, 5))
        self.aim_date_var = ctk.StringVar(value=datetime.now().strftime('%Y-%m-%d'))
        ctk.CTkEntry(entry_row, textvariable=self.aim_date_var, width=120).pack(side="left", padx=(0, 15))

        ctk.CTkLabel(entry_row, text="Raw Score:").pack(side="left", padx=(0, 5))
        self.aim_score_var = ctk.StringVar()
        ctk.CTkEntry(entry_row, textvariable=self.aim_score_var, width=80).pack(side="left", padx=(0, 15))

        ctk.CTkButton(entry_row, text="+ Add", command=self.add_aim_entry,
                      width=80).pack(side="left", padx=(0, 5))
        ctk.CTkButton(entry_row, text="Insert", command=self.insert_aim_entry,
                      width=80, fg_color="orange", hover_color="darkorange",
                      text_color="black").pack(side="left")

        # Batch Entry Card
        card2 = ctk.CTkFrame(self.aim_content, corner_radius=10)
        card2.pack(fill="x", pady=(0, 10))

        ctk.CTkLabel(card2, text="Quick Batch (same date, one score per line)",
                     font=ctk.CTkFont(size=14, weight="bold")).pack(anchor="w", padx=15, pady=(10, 5))

        self.aim_batch_text = ctk.CTkTextbox(card2, height=80, font=ctk.CTkFont(size=12))
        self.aim_batch_text.pack(fill="x", padx=15, pady=(0, 5))

        ctk.CTkButton(card2, text="Save All Scores", command=self.add_aim_batch,
                      fg_color="green", hover_color="darkgreen").pack(padx=15, pady=(0, 10))

        # Data Table Card (Treeview)
        card3 = ctk.CTkFrame(self.aim_content, corner_radius=10)
        card3.pack(fill="both", expand=True)

        ctk.CTkLabel(card3, text="Saved Data",
                     font=ctk.CTkFont(size=14, weight="bold")).pack(anchor="w", padx=15, pady=(10, 5))

        tree_container = ctk.CTkFrame(card3, fg_color="transparent")
        tree_container.pack(fill="both", expand=True, padx=15, pady=(0, 5))

        tree_scroll = ctk.CTkScrollbar(tree_container, orientation="vertical")
        tree_scroll.pack(side="right", fill="y")

        self.aim_tree = ttk.Treeview(tree_container,
                                     columns=("date", "hitrate"),
                                     show="headings",
                                     height=12,
                                     yscrollcommand=tree_scroll.set)
        self.aim_tree.heading("date", text="Date")
        self.aim_tree.heading("hitrate", text="Hit Rate")
        self.aim_tree.column("date", width=200, anchor="center")
        self.aim_tree.column("hitrate", width=200, anchor="center")
        self.aim_tree.pack(fill="both", expand=True)

        tree_scroll.configure(command=self.aim_tree.yview)
        self.aim_tree.bind("<Double-1>", self.edit_aim_entry)

        btn_row = ctk.CTkFrame(card3, fg_color="transparent")
        btn_row.pack(fill="x", padx=15, pady=(0, 10))

        ctk.CTkButton(btn_row, text="🔄 Refresh", command=self.refresh_aim_data,
                      fg_color="gray", hover_color="gray50").pack(side="left", padx=(0, 5))
        ctk.CTkButton(btn_row, text="🗑️ Delete Last", command=self.delete_last_aim,
                      fg_color="red", hover_color="darkred").pack(side="left", padx=(0, 5))
        ctk.CTkButton(btn_row, text="📊 Analyse", command=self.analyse_aim,
                      fg_color="blue", hover_color="darkblue").pack(side="right")

        # ---------- Analysis Frame ----------
        self.aim_analysis = ctk.CTkFrame(frame, fg_color="transparent")

        back_bar = ctk.CTkFrame(self.aim_analysis, fg_color="transparent")
        back_bar.pack(fill="x", pady=(0, 10))
        ctk.CTkButton(back_bar, text="← Back to Data", command=self.hide_aim_analysis,
                      fg_color="gray", hover_color="gray50").pack(side="left")

        filter_frame = ctk.CTkFrame(self.aim_analysis, fg_color="transparent")
        filter_frame.pack(fill="x", padx=15, pady=(0, 5))

        ctk.CTkLabel(filter_frame, text="Filter by date:").pack(side="left", padx=(0, 10))
        self.aim_start_date = ctk.CTkEntry(filter_frame, width=110, placeholder_text="YYYY-MM-DD")
        self.aim_start_date.pack(side="left", padx=(0, 5))
        ctk.CTkLabel(filter_frame, text="to").pack(side="left", padx=(0, 5))
        self.aim_end_date = ctk.CTkEntry(filter_frame, width=110, placeholder_text="YYYY-MM-DD")
        self.aim_end_date.pack(side="left", padx=(0, 10))
        ctk.CTkButton(filter_frame, text="Apply", command=self.analyse_aim,
                      width=60).pack(side="left")

        self.aim_ma_var = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(filter_frame, text="Moving avg", variable=self.aim_ma_var,
                        command=self.analyse_aim).pack(side="left", padx=(20, 10))
        ctk.CTkButton(filter_frame, text="📊 Distribution", command=self.show_aim_distribution,
                      fg_color="purple", hover_color="darkviolet", width=100).pack(side="right")

        # Modern dashboard container (scrollable)
        self.aim_report_container = ctk.CTkScrollableFrame(
            self.aim_analysis, fg_color="transparent", height=200
        )
        self.aim_report_container.pack(fill="x", padx=15, pady=(0, 10))

        # Graph container
        self.aim_graph_frame = ctk.CTkFrame(self.aim_analysis, fg_color="transparent")
        self.aim_graph_frame.pack(fill="both", expand=True, padx=15, pady=(0, 10))

        # Distribution frame (hidden)
        self.aim_dist_frame = ctk.CTkFrame(self.aim_analysis, fg_color="transparent")

        self.refresh_aim_data()

    def show_aim_distribution(self):
        if not os.path.exists(AIM_FILE):
            return
        df = pd.read_csv(AIM_FILE)
        if df.empty or 'Metric' not in df.columns:
            return
        df['Date'] = pd.to_datetime(df['Date'])
        start_str = self.aim_start_date.get().strip()
        end_str = self.aim_end_date.get().strip()
        if start_str and is_valid_date(start_str):
            start_dt = pd.to_datetime(start_str)
            df = df[df['Date'] >= start_dt]
        if end_str and is_valid_date(end_str):
            end_dt = pd.to_datetime(end_str) + pd.Timedelta(days=1)
            df = df[df['Date'] < end_dt]
        if df.empty:
            return

        # Hide report and graph, show distribution frame
        self.aim_report_container.pack_forget()
        self.aim_graph_frame.pack_forget()
        self.aim_dist_frame.pack(fill="both", expand=True, padx=15, pady=(10, 10))

        for widget in self.aim_dist_frame.winfo_children():
            widget.destroy()

        top_bar = ctk.CTkFrame(self.aim_dist_frame, fg_color="transparent")
        top_bar.pack(fill="x", pady=(0, 5))
        ctk.CTkButton(top_bar, text="← Back to Trend",
                      command=self.hide_aim_distribution,
                      fg_color="gray", hover_color="gray50").pack(side="left")

        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 4))
        fig.patch.set_facecolor('#2b2b2b')
        for ax in (ax1, ax2):
            ax.set_facecolor('#2b2b2b')
            ax.tick_params(colors='white')
            for spine in ax.spines.values():
                spine.set_color('white')

        ax1.hist(df['Metric'], bins=15, color='#4A90D9', edgecolor='white', alpha=0.8)
        ax1.set_title('Hit Rate Distribution', color='white', fontweight='bold')
        ax1.set_xlabel('Hit Rate', color='white')
        ax1.set_ylabel('Frequency', color='white')
        ax1.xaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f'{x:.0%}'))

        bp = ax2.boxplot(df['Metric'], patch_artist=True, vert=True)
        for element in ['boxes', 'whiskers', 'fliers', 'means', 'medians', 'caps']:
            plt.setp(bp[element], color='white')
        plt.setp(bp['boxes'], facecolor='#4A90D9')
        ax2.set_title('Box Plot', color='white', fontweight='bold')
        ax2.set_ylabel('Hit Rate', color='white')
        ax2.yaxis.set_major_formatter(plt.FuncFormatter(lambda y, _: f'{y:.0%}'))
        ax2.tick_params(colors='white')

        fig.tight_layout()

        canvas = FigureCanvasTkAgg(fig, master=self.aim_dist_frame)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)

    def hide_aim_distribution(self):
        self.aim_dist_frame.pack_forget()
        self.aim_report_container.pack(fill="x", padx=15, pady=(0, 10))
        self.aim_graph_frame.pack(fill="both", expand=True, padx=15, pady=(0, 10))

    def add_aim_entry(self):
        dividend = load_dividend()
        if dividend is None:
            messagebox.showerror("Error", "Please set dividend in Settings first!")
            return

        date_str = self.aim_date_var.get().strip()
        if not is_valid_date(date_str):
            messagebox.showerror("Error", "Invalid date format (use YYYY-MM-DD)")
            return

        try:
            raw = float(self.aim_score_var.get())
        except ValueError:
            messagebox.showerror("Error", "Invalid raw score")
            return

        metric = raw / dividend

        file_exists = os.path.exists(AIM_FILE)
        with open(AIM_FILE, 'a', newline='') as f:
            writer = csv.writer(f)
            if not file_exists or os.path.getsize(AIM_FILE) == 0:
                writer.writerow(["Date", "Metric"])
            writer.writerow([date_str, metric])

        self.aim_score_var.set("")
        self.refresh_aim_data()
        self.update_sidebar_stats()

    def add_aim_batch(self):
        dividend = load_dividend()
        if dividend is None:
            messagebox.showerror("Error", "Please set dividend in Settings first!")
            return

        date_str = self.aim_date_var.get().strip()
        if not is_valid_date(date_str):
            messagebox.showerror("Error", "Invalid date")
            return

        text = self.aim_batch_text.get("1.0", "end-1c").strip()
        if not text:
            return

        scores = []
        for line in text.split('\n'):
            line = line.strip()
            if line:
                try:
                    scores.append(float(line))
                except ValueError:
                    messagebox.showerror("Error", f"Invalid number: {line}")
                    return

        file_exists = os.path.exists(AIM_FILE)
        with open(AIM_FILE, 'a', newline='') as f:
            writer = csv.writer(f)
            if not file_exists or os.path.getsize(AIM_FILE) == 0:
                writer.writerow(["Date", "Metric"])
            for score in scores:
                writer.writerow([date_str, score / dividend])

        self.aim_batch_text.delete("1.0", "end")
        self.refresh_aim_data()
        self.update_sidebar_stats()
        messagebox.showinfo("Success", f"Added {len(scores)} entries for {date_str}")

    def refresh_aim_data(self):
        for item in self.aim_tree.get_children():
            self.aim_tree.delete(item)

        dividend = load_dividend()
        self.aim_dividend_label.configure(
            text=f"Dividend: {dividend}" if dividend else "Dividend: not set"
        )

        if not os.path.exists(AIM_FILE):
            return

        with open(AIM_FILE, 'r') as f:
            lines = f.readlines()

        if len(lines) <= 1:
            return

        for i, line in enumerate(lines[1:], 1):
            line = line.strip()
            if not line:
                continue
            parts = line.split(',')
            if len(parts) >= 2:
                try:
                    metric = float(parts[1])
                    self.aim_tree.insert("", "end", iid=str(i),
                                         values=(parts[0], f"{metric:.1%}"))
                except ValueError:
                    pass

    def delete_last_aim(self):
        if not os.path.exists(AIM_FILE):
            return

        with open(AIM_FILE, 'r') as f:
            lines = f.readlines()

        if len(lines) <= 1:
            messagebox.showinfo("Info", "No data to delete")
            return

        if messagebox.askyesno("Confirm", f"Delete last entry?\n{lines[-1].strip()}"):
            lines = lines[:-1]
            with open(AIM_FILE, 'w', newline='') as f:
                f.writelines(lines)
            self.refresh_aim_data()
            self.update_sidebar_stats()

    def analyse_aim(self):
        if not os.path.exists(AIM_FILE):
            messagebox.showwarning("Warning", "No data to analyse")
            return

        df = pd.read_csv(AIM_FILE)
        if df.empty or 'Date' not in df.columns or 'Metric' not in df.columns:
            messagebox.showwarning("Warning", "Invalid or empty data")
            return

        df['Date'] = pd.to_datetime(df['Date'])

        start_str = self.aim_start_date.get().strip()
        end_str = self.aim_end_date.get().strip()
        if start_str and is_valid_date(start_str):
            start_dt = pd.to_datetime(start_str)
            df = df[df['Date'] >= start_dt]
        if end_str and is_valid_date(end_str):
            end_dt = pd.to_datetime(end_str) + pd.Timedelta(days=1)
            df = df[df['Date'] < end_dt]
        if df.empty:
            messagebox.showwarning("Warning", "No data in selected range")
            return

        df = df.sort_values('Date')
        df = df.reset_index(drop=True)
        df['Session'] = df.index + 1

        first_val = df['Metric'].iloc[0]
        last_val = df['Metric'].iloc[-1]
        change = last_val - first_val
        pct = (change / first_val * 100) if first_val != 0 else 0
        first_date = df['Date'].iloc[0].strftime('%Y-%m-%d')
        last_date = df['Date'].iloc[-1].strftime('%Y-%m-%d')
        total_days = df['Date'].nunique()

        # ---- Modern dashboard ----
        for widget in self.aim_report_container.winfo_children():
            widget.destroy()

        # Title card
        title_card = ctk.CTkFrame(self.aim_report_container, fg_color="#3b3b3b", corner_radius=10)
        title_card.pack(fill="x", pady=(0, 5))
        ctk.CTkLabel(title_card, text="AIM ANALYSIS",
                     font=ctk.CTkFont(size=16, weight="bold"), text_color="white").pack(padx=15, pady=10)

        info_card = ctk.CTkFrame(self.aim_report_container, fg_color="#2b2b2b", corner_radius=10)
        info_card.pack(fill="x", pady=(0, 5))
        ctk.CTkLabel(info_card,
                     text=f"📅 {first_date}  →  {last_date}   |   📊 {len(df)} sessions · {total_days} days",
                     font=ctk.CTkFont(size=13)).pack(padx=15, pady=10, anchor="w")

        metrics_card = ctk.CTkFrame(self.aim_report_container, fg_color="#2b2b2b", corner_radius=10)
        metrics_card.pack(fill="x", pady=(0, 5))

        def add_metric_row(parent, label, value, color="white"):
            row = ctk.CTkFrame(parent, fg_color="transparent")
            row.pack(fill="x", padx=15, pady=3)
            ctk.CTkLabel(row, text=label, font=ctk.CTkFont(size=12), text_color="gray70",
                         width=100, anchor="w").pack(side="left")
            ctk.CTkLabel(row, text=value, font=ctk.CTkFont(size=12, weight="bold"), text_color=color,
                         width=120, anchor="e").pack(side="right")

        add_metric_row(metrics_card, "Start", f"{first_val:.1%}")
        add_metric_row(metrics_card, "End", f"{last_val:.1%}")
        add_metric_row(metrics_card, "Change", f"{change:+.1%}  ({pct:+.1f}%)",
                       color="#4CAF50" if change > 0 else "#F44336" if change < 0 else "white")
        add_metric_row(metrics_card, "Best", f"{df['Metric'].max():.1%}", color="#4CAF50")
        add_metric_row(metrics_card, "Worst", f"{df['Metric'].min():.1%}", color="#F44336")
        add_metric_row(metrics_card, "Average", f"{df['Metric'].mean():.1%}")

        verdict_color = "#4CAF50" if pct > 0 else "#F44336" if pct < 0 else "#FF9800"
        verdict_card = ctk.CTkFrame(self.aim_report_container, fg_color=verdict_color, corner_radius=10)
        verdict_card.pack(fill="x", pady=(0, 5))
        ctk.CTkLabel(verdict_card, text=f"🏆 {get_interpretation(pct, 'hitrate')}",
                     font=ctk.CTkFont(size=13, weight="bold"), text_color="white").pack(padx=15, pady=10)

        # ---- Graph (modern & interactive) ----
        for widget in self.aim_graph_frame.winfo_children():
            widget.destroy()

        # Use a clean, modern style
        plt.style.use('seaborn-v0_8-darkgrid')  # or 'ggplot' for a different look

        fig, ax = plt.subplots(figsize=(8, 4))
        fig.patch.set_facecolor('#2b2b2b')
        ax.set_facecolor('#2b2b2b')

        # Remove top/right spines for a cleaner look
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        ax.spines['left'].set_color('white')
        ax.spines['bottom'].set_color('white')

        # Plot with a slightly transparent marker edge
        line, = ax.plot(df['Session'], df['Metric'], marker='o', color='#4A90D9',
                        linewidth=2, markersize=8, markeredgewidth=1,
                        markeredgecolor='white', alpha=0.9)

        # Annotate first and last dates
        ax.annotate(first_date, (1, first_val), textcoords="offset points",
                    xytext=(0, 15), ha='center', fontweight='bold', color='white', fontsize=10)
        ax.annotate(last_date, (len(df), last_val), textcoords="offset points",
                    xytext=(0, 15), ha='center', fontweight='bold', color='white', fontsize=10)

        # Trend line
        if len(df) >= 2:
            coeffs = np.polyfit(df['Session'], df['Metric'], 1)
            trend = np.polyval(coeffs, df['Session'])
            ax.plot(df['Session'], trend, '--', color='#FF6B6B', alpha=0.8, linewidth=2, label='Trend')

        # Moving average
        if self.aim_ma_var.get() and len(df) >= 3:
            window = max(3, len(df) // 5)
            df['MA'] = df['Metric'].rolling(window=window, min_periods=1).mean()
            ax.plot(df['Session'], df['MA'], linestyle='-', color='orange', linewidth=2, alpha=0.8,
                    label=f'MA ({window})')

        ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f'{x:.0%}'))
        ax.set_xlabel('Session', color='white', fontsize=10)
        ax.set_ylabel('Hit Rate', color='white', fontsize=10)
        ax.set_title('Aim Progress', color='white', fontsize=12, fontweight='bold')
        ax.tick_params(colors='white')
        ax.grid(True, alpha=0.2, color='white')

        # ------ Hover tooltip ------
        cursor = mplcursors.cursor(line, hover=True)

        @cursor.connect("add")
        def on_add(sel):
            # sel.target.index gives the point's index in the line
            idx = int(sel.target.index)
            session = idx + 1
            date = df['Date'].iloc[idx].strftime('%Y-%m-%d')
            hitrate = df['Metric'].iloc[idx]
            sel.annotation.set_text(f"Session {session}\n{date}\n{hitrate:.1%}")
            sel.annotation.get_bbox_patch().set(fc='white', alpha=0.9)
            sel.annotation.set_fontsize(9)

        ax.legend(facecolor='#2b2b2b', edgecolor='white', labelcolor='white')
        fig.tight_layout()

        canvas = FigureCanvasTkAgg(fig, master=self.aim_graph_frame)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)

        # Switch to analysis view
        self.aim_content.pack_forget()
        self.aim_analysis.pack(fill="both", expand=True)

    def hide_aim_analysis(self):
        self.aim_analysis.pack_forget()
        self.aim_content.pack(fill="both", expand=True)
        for widget in self.aim_graph_frame.winfo_children():
            widget.destroy()

    # ---------- Time & KPM Tab ----------
    def create_time_tab(self):
        frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        self.tab_frames["Time & KPM"] = frame

        self.time_content = ctk.CTkFrame(frame, fg_color="transparent")
        self.time_content.pack(fill="both", expand=True)

        header = ctk.CTkFrame(self.time_content, fg_color="transparent")
        header.pack(fill="x", pady=(0, 10))

        ctk.CTkLabel(header, text="⏱️ Time & KPM Tracker",
                     font=ctk.CTkFont(size=24, weight="bold")).pack(side="left")

        card1 = ctk.CTkFrame(self.time_content, corner_radius=10)
        card1.pack(fill="x", pady=(0, 10))

        ctk.CTkLabel(card1, text="Add Entry",
                     font=ctk.CTkFont(size=14, weight="bold")).pack(anchor="w", padx=15, pady=(10, 5))

        entry_row = ctk.CTkFrame(card1, fg_color="transparent")
        entry_row.pack(fill="x", padx=15, pady=(0, 10))

        ctk.CTkLabel(entry_row, text="Date:").pack(side="left", padx=(0, 5))
        self.time_date_var = ctk.StringVar(value=datetime.now().strftime('%Y-%m-%d'))
        ctk.CTkEntry(entry_row, textvariable=self.time_date_var, width=120).pack(side="left", padx=(0, 15))

        ctk.CTkLabel(entry_row, text="Time (m:ss.ms):").pack(side="left", padx=(0, 5))
        self.time_var = ctk.StringVar()
        ctk.CTkEntry(entry_row, textvariable=self.time_var, width=100).pack(side="left", padx=(0, 15))

        ctk.CTkLabel(entry_row, text="KPM:").pack(side="left", padx=(0, 5))
        self.kpm_var = ctk.StringVar()
        ctk.CTkEntry(entry_row, textvariable=self.kpm_var, width=70).pack(side="left", padx=(0, 15))

        ctk.CTkButton(entry_row, text="+ Add", command=self.add_time_entry,
                      width=80).pack(side="left", padx=(0, 5))
        ctk.CTkButton(entry_row, text="Insert", command=self.insert_time_entry,
                      width=80, fg_color="orange", hover_color="darkorange",
                      text_color="black").pack(side="left")

        # Data Table (Treeview)
        card2 = ctk.CTkFrame(self.time_content, corner_radius=10)
        card2.pack(fill="both", expand=True)

        ctk.CTkLabel(card2, text="Saved Data",
                     font=ctk.CTkFont(size=14, weight="bold")).pack(anchor="w", padx=15, pady=(10, 5))

        tree_container = ctk.CTkFrame(card2, fg_color="transparent")
        tree_container.pack(fill="both", expand=True, padx=15, pady=(0, 5))

        tree_scroll = ctk.CTkScrollbar(tree_container, orientation="vertical")
        tree_scroll.pack(side="right", fill="y")

        self.time_tree = ttk.Treeview(tree_container,
                                      columns=("date", "time", "kpm"),
                                      show="headings",
                                      height=12,
                                      yscrollcommand=tree_scroll.set)
        self.time_tree.heading("date", text="Date")
        self.time_tree.heading("time", text="Time (s)")
        self.time_tree.heading("kpm", text="KPM")
        self.time_tree.column("date", width=200, anchor="center")
        self.time_tree.column("time", width=200, anchor="center")
        self.time_tree.column("kpm", width=200, anchor="center")
        self.time_tree.pack(fill="both", expand=True)

        tree_scroll.configure(command=self.time_tree.yview)
        self.time_tree.bind("<Double-1>", self.edit_time_entry)

        btn_row = ctk.CTkFrame(card2, fg_color="transparent")
        btn_row.pack(fill="x", padx=15, pady=(0, 10))

        ctk.CTkButton(btn_row, text="🔄 Refresh", command=self.refresh_time_data,
                      fg_color="gray", hover_color="gray50").pack(side="left", padx=(0, 5))
        ctk.CTkButton(btn_row, text="🗑️ Delete Last", command=self.delete_last_time,
                      fg_color="red", hover_color="darkred").pack(side="left", padx=(0, 5))
        ctk.CTkButton(btn_row, text="📊 Analyse", command=self.analyse_time,
                      fg_color="blue", hover_color="darkblue").pack(side="right")

        # ---------- Analysis Frame ----------
        self.time_analysis = ctk.CTkFrame(frame, fg_color="transparent")

        back_bar = ctk.CTkFrame(self.time_analysis, fg_color="transparent")
        back_bar.pack(fill="x", pady=(0, 10))
        ctk.CTkButton(back_bar, text="← Back to Data", command=self.hide_time_analysis,
                      fg_color="gray", hover_color="gray50").pack(side="left")

        # Modern dashboard container (scrollable)
        self.time_report_container = ctk.CTkScrollableFrame(
            self.time_analysis, fg_color="transparent", height=200
        )
        self.time_report_container.pack(fill="x", padx=15, pady=(0, 10))

        self.time_graph_frame = ctk.CTkFrame(self.time_analysis, fg_color="transparent")
        self.time_graph_frame.pack(fill="both", expand=True, padx=15, pady=(0, 10))

        self.refresh_time_data()

    def add_time_entry(self):
        date_str = self.time_date_var.get().strip()
        if not is_valid_date(date_str):
            messagebox.showerror("Error", "Invalid date")
            return

        time_sec = parse_time_to_seconds(self.time_var.get().strip())
        if time_sec is None:
            messagebox.showerror("Error", "Invalid time format (use mm:ss.xxx)")
            return

        try:
            kpm = float(self.kpm_var.get())
        except ValueError:
            messagebox.showerror("Error", "Invalid KPM")
            return

        file_exists = os.path.exists(TIME_KPM_FILE)
        with open(TIME_KPM_FILE, 'a', newline='') as f:
            writer = csv.writer(f)
            if not file_exists or os.path.getsize(TIME_KPM_FILE) == 0:
                writer.writerow(["Date", "Time_seconds", "KPM"])
            writer.writerow([date_str, time_sec, kpm])

        self.time_var.set("")
        self.kpm_var.set("")
        self.refresh_time_data()
        self.update_sidebar_stats()

    def insert_time_entry(self):
        line_str = simpledialog.askstring("Insert Time/KPM Entry",
                                          "Enter line number where new entry should appear (1 = first):")
        if not line_str:
            return
        try:
            line_num = int(line_str)
        except ValueError:
            messagebox.showerror("Error", "Invalid line number")
            return

        if not os.path.exists(TIME_KPM_FILE):
            rows = [["Date", "Time_seconds", "KPM"]]
        else:
            with open(TIME_KPM_FILE, 'r', newline='') as f:
                reader = csv.reader(f)
                rows = list(reader)

        if line_num < 1 or line_num > len(rows):
            messagebox.showerror("Error", f"Line number must be between 1 and {len(rows)}")
            return

        date_str = simpledialog.askstring("Date", "Enter date (YYYY-MM-DD):",
                                          initialvalue=datetime.now().strftime('%Y-%m-%d'))
        if not date_str or not is_valid_date(date_str):
            messagebox.showerror("Error", "Invalid date")
            return

        time_str = simpledialog.askstring("Time", "Enter time (mm:ss.xxx):")
        if not time_str:
            return
        time_sec = parse_time_to_seconds(time_str)
        if time_sec is None:
            messagebox.showerror("Error", "Invalid time format")
            return

        kpm_str = simpledialog.askstring("KPM", "Enter KPM:")
        if not kpm_str:
            return
        try:
            kpm = float(kpm_str)
        except ValueError:
            messagebox.showerror("Error", "Invalid KPM")
            return

        new_row = [date_str, time_sec, kpm]
        rows.insert(line_num, new_row)

        with open(TIME_KPM_FILE, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerows(rows)

        self.refresh_time_data()
        self.update_sidebar_stats()
        messagebox.showinfo("Success", f"Inserted entry at line {line_num}")

    def refresh_time_data(self):
        for item in self.time_tree.get_children():
            self.time_tree.delete(item)

        if not os.path.exists(TIME_KPM_FILE):
            return

        with open(TIME_KPM_FILE, 'r') as f:
            lines = f.readlines()

        if len(lines) <= 1:
            return

        for i, line in enumerate(lines[1:], 1):
            line = line.strip()
            if not line:
                continue
            parts = line.split(',')
            if len(parts) >= 3:
                try:
                    time_sec = float(parts[1])
                    kpm = float(parts[2])
                    self.time_tree.insert("", "end", iid=str(i),
                                          values=(parts[0], f"{time_sec:.2f}", f"{kpm:.2f}"))
                except ValueError:
                    pass

    def delete_last_time(self):
        if not os.path.exists(TIME_KPM_FILE):
            return

        with open(TIME_KPM_FILE, 'r') as f:
            lines = f.readlines()

        if len(lines) <= 1:
            messagebox.showinfo("Info", "No data to delete")
            return

        if messagebox.askyesno("Confirm", f"Delete last entry?"):
            lines = lines[:-1]
            with open(TIME_KPM_FILE, 'w', newline='') as f:
                f.writelines(lines)
            self.refresh_time_data()
            self.update_sidebar_stats()

    def insert_aim_entry(self):
        dividend = load_dividend()
        if dividend is None:
            messagebox.showerror("Error", "Set dividend in Settings first!")
            return

        line_str = simpledialog.askstring("Insert Aim Entry",
                                          "Enter line number where new entry should appear (1 = first):")
        if not line_str:
            return
        try:
            line_num = int(line_str)
        except ValueError:
            messagebox.showerror("Error", "Invalid line number")
            return

        if not os.path.exists(AIM_FILE):
            rows = [["Date", "Metric"]]
        else:
            with open(AIM_FILE, 'r', newline='') as f:
                reader = csv.reader(f)
                rows = list(reader)

        if line_num < 1 or line_num > len(rows):
            messagebox.showerror("Error", f"Line number must be between 1 and {len(rows)}")
            return

        date_str = simpledialog.askstring("Date", "Enter date (YYYY-MM-DD):",
                                          initialvalue=datetime.now().strftime('%Y-%m-%d'))
        if not date_str or not is_valid_date(date_str):
            messagebox.showerror("Error", "Invalid date")
            return

        score_str = simpledialog.askstring("Raw Score", "Enter raw score:")
        if not score_str:
            return
        try:
            raw = float(score_str)
        except ValueError:
            messagebox.showerror("Error", "Invalid score")
            return

        metric = raw / dividend
        new_row = [date_str, metric]
        rows.insert(line_num, new_row)

        with open(AIM_FILE, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerows(rows)

        self.refresh_aim_data()
        self.update_sidebar_stats()
        messagebox.showinfo("Success", f"Inserted entry at line {line_num}")

    def analyse_time(self):
        if not os.path.exists(TIME_KPM_FILE):
            messagebox.showwarning("Warning", "No data to analyse")
            return

        df = pd.read_csv(TIME_KPM_FILE)
        if df.empty:
            return

        df['Date'] = pd.to_datetime(df['Date'])
        df = df.sort_values('Date')
        df = df.reset_index(drop=True)
        df['Session'] = df.index + 1

        first_date = df['Date'].iloc[0].strftime('%Y-%m-%d')
        last_date = df['Date'].iloc[-1].strftime('%Y-%m-%d')
        total_days = df['Date'].nunique()

        time_first = df['Time_seconds'].iloc[0]
        time_last = df['Time_seconds'].iloc[-1]
        time_change = time_last - time_first
        time_pct = (time_change / time_first * 100) if time_first != 0 else 0

        kpm_first = df['KPM'].iloc[0]
        kpm_last = df['KPM'].iloc[-1]
        kpm_change = kpm_last - kpm_first
        kpm_pct = (kpm_change / kpm_first * 100) if kpm_first != 0 else 0

        # ---- Modern dashboard ----
        for widget in self.time_report_container.winfo_children():
            widget.destroy()

        title_card = ctk.CTkFrame(self.time_report_container, fg_color="#3b3b3b", corner_radius=10)
        title_card.pack(fill="x", pady=(0, 5))
        ctk.CTkLabel(title_card, text="TIME & KPM ANALYSIS",
                     font=ctk.CTkFont(size=16, weight="bold"), text_color="white").pack(padx=15, pady=10)

        info_card = ctk.CTkFrame(self.time_report_container, fg_color="#2b2b2b", corner_radius=10)
        info_card.pack(fill="x", pady=(0, 5))
        ctk.CTkLabel(info_card,
                     text=f"📅 {first_date}  →  {last_date}   |   📊 {len(df)} sessions · {total_days} days",
                     font=ctk.CTkFont(size=13)).pack(padx=15, pady=10, anchor="w")

        # Time metrics card
        time_card = ctk.CTkFrame(self.time_report_container, fg_color="#2b2b2b", corner_radius=10)
        time_card.pack(fill="x", pady=(0, 5))
        ctk.CTkLabel(time_card, text="⏱️  Time", font=ctk.CTkFont(size=13, weight="bold")).pack(padx=15, pady=(10, 5),
                                                                                                anchor="w")

        def add_t_row(parent, label, value, color="white"):
            row = ctk.CTkFrame(parent, fg_color="transparent")
            row.pack(fill="x", padx=15, pady=2)
            ctk.CTkLabel(row, text=label, font=ctk.CTkFont(size=12), text_color="gray70",
                         width=100, anchor="w").pack(side="left")
            ctk.CTkLabel(row, text=value, font=ctk.CTkFont(size=12, weight="bold"), text_color=color,
                         width=120, anchor="e").pack(side="right")

        time_change_color = "#4CAF50" if time_change < 0 else "#F44336" if time_change > 0 else "white"
        add_t_row(time_card, "Start", f"{time_first:.2f}s")
        add_t_row(time_card, "End", f"{time_last:.2f}s")
        add_t_row(time_card, "Change", f"{time_change:+.2f}s  ({time_pct:+.1f}%)", color=time_change_color)

        time_verdict_color = "#4CAF50" if time_change < 0 else "#F44336" if time_change > 0 else "#FF9800"
        verdict_time = ctk.CTkFrame(self.time_report_container, fg_color=time_verdict_color, corner_radius=10)
        verdict_time.pack(fill="x", pady=(0, 5))
        ctk.CTkLabel(verdict_time, text=f"🏆 {get_interpretation(time_pct, 'time')}",
                     font=ctk.CTkFont(size=12, weight="bold"), text_color="white").pack(padx=15, pady=8)

        # KPM metrics card
        kpm_card = ctk.CTkFrame(self.time_report_container, fg_color="#2b2b2b", corner_radius=10)
        kpm_card.pack(fill="x", pady=(0, 5))
        ctk.CTkLabel(kpm_card, text="🎯 KPM", font=ctk.CTkFont(size=13, weight="bold")).pack(padx=15, pady=(10, 5),
                                                                                            anchor="w")

        kpm_change_color = "#4CAF50" if kpm_change > 0 else "#F44336" if kpm_change < 0 else "white"
        add_t_row(kpm_card, "Start", f"{kpm_first:.2f}")
        add_t_row(kpm_card, "End", f"{kpm_last:.2f}")
        add_t_row(kpm_card, "Change", f"{kpm_change:+.2f}  ({kpm_pct:+.1f}%)", color=kpm_change_color)

        kpm_verdict_color = "#4CAF50" if kpm_change > 0 else "#F44336" if kpm_change < 0 else "#FF9800"
        verdict_kpm = ctk.CTkFrame(self.time_report_container, fg_color=kpm_verdict_color, corner_radius=10)
        verdict_kpm.pack(fill="x")
        ctk.CTkLabel(verdict_kpm, text=f"🏆 {get_interpretation(kpm_pct, 'hitrate')}",
                     font=ctk.CTkFont(size=12, weight="bold"), text_color="white").pack(padx=15, pady=8)

        # ---- Graph (modern & interactive) ----
        # ---- Graph (modern & interactive) ----
        for widget in self.time_graph_frame.winfo_children():
            widget.destroy()

        plt.style.use('seaborn-v0_8-darkgrid')
        fig, ax1 = plt.subplots(figsize=(8, 4))
        fig.patch.set_facecolor('#2b2b2b')
        ax1.set_facecolor('#2b2b2b')

        # ---- Clean spines (same as Aim graph) ----
        for ax in [ax1]:
            ax.spines['top'].set_visible(False)
            ax.spines['right'].set_visible(False)
            ax.spines['left'].set_color('white')
            ax.spines['bottom'].set_color('white')

        color_time = '#4A90D9'
        line_time, = ax1.plot(df['Session'], df['Time_seconds'], marker='o', color=color_time,
                              linewidth=2, markersize=8, markeredgewidth=1,
                              markeredgecolor='white', alpha=0.9, label='Time')
        ax1.set_xlabel('Session', color='white', fontsize=10)
        ax1.set_ylabel('Time (seconds)', color=color_time, fontsize=10)
        ax1.tick_params(axis='y', labelcolor=color_time)
        ax1.tick_params(colors='white')

        # Annotate first and last dates (on the Time line)
        ax1.annotate(first_date, (1, time_first), textcoords="offset points",
                     xytext=(0, 15), ha='center', color='white', fontweight='bold')
        ax1.annotate(last_date, (len(df), time_last), textcoords="offset points",
                     xytext=(0, 15), ha='center', color='white', fontweight='bold')

        # Trend line for Time
        if len(df) >= 2:
            coeffs = np.polyfit(df['Session'], df['Time_seconds'], 1)
            ax1.plot(df['Session'], np.polyval(coeffs, df['Session']),
                     '--', color='yellow', alpha=0.5, linewidth=1.5, label='Time Trend')

        # ---- Second y-axis (KPM) ----
        ax2 = ax1.twinx()
        # Apply same clean spine style to ax2
        ax2.spines['top'].set_visible(False)
        ax2.spines['left'].set_visible(False)  # hide left spine on ax2 (already shared)
        ax2.spines['right'].set_color('white')
        ax2.spines['bottom'].set_visible(False)  # bottom is shared, hide on ax2

        color_kpm = '#FF6B6B'
        line_kpm, = ax2.plot(df['Session'], df['KPM'], marker='s', color=color_kpm,
                             linewidth=2, markersize=8, markeredgewidth=1,
                             markeredgecolor='white', alpha=0.9, label='KPM')
        ax2.set_ylabel('KPM', color=color_kpm, fontsize=10)
        ax2.tick_params(axis='y', labelcolor=color_kpm)

        # Trend line for KPM
        if len(df) >= 2:
            coeffs = np.polyfit(df['Session'], df['KPM'], 1)
            ax2.plot(df['Session'], np.polyval(coeffs, df['Session']),
                     '--', color='yellow', alpha=0.5, linewidth=1.5, label='KPM Trend')

        # Grid and title
        ax1.grid(True, which='major', axis='both', alpha=0.15, color='white')
        ax1.grid(False, which='minor')
        ax2.grid(False)

        # ------ Hover tooltips (for both lines) ------
        cursor = mplcursors.cursor([line_time, line_kpm], hover=True)

        @cursor.connect("add")
        def on_add(sel):
            idx = int(sel.target.index)
            session = idx + 1
            date = df['Date'].iloc[idx].strftime('%Y-%m-%d')
            if sel.artist == line_time:
                time_val = df['Time_seconds'].iloc[idx]
                sel.annotation.set_text(f"Session {session}\n{date}\nTime: {time_val:.2f}s")
            else:
                kpm_val = df['KPM'].iloc[idx]
                sel.annotation.set_text(f"Session {session}\n{date}\nKPM: {kpm_val:.2f}")
            sel.annotation.get_bbox_patch().set(fc='white', alpha=0.9)
            sel.annotation.set_fontsize(9)

        # Legend


        fig.tight_layout()

        canvas = FigureCanvasTkAgg(fig, master=self.time_graph_frame)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)

        # Switch to analysis view
        self.time_content.pack_forget()
        self.time_analysis.pack(fill="both", expand=True)

    def hide_time_analysis(self):
        self.time_analysis.pack_forget()
        self.time_content.pack(fill="both", expand=True)
        for widget in self.time_graph_frame.winfo_children():
            widget.destroy()

    # ---------- Settings Tab ----------
    def create_settings_tab(self):
        frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        self.tab_frames["Settings"] = frame

        ctk.CTkLabel(frame, text="⚙️ Settings",
                     font=ctk.CTkFont(size=24, weight="bold")).pack(anchor="w", pady=(0, 20))

        card1 = ctk.CTkFrame(frame, corner_radius=10)
        card1.pack(fill="x", pady=(0, 10))

        ctk.CTkLabel(card1, text="Aim Settings",
                     font=ctk.CTkFont(size=16, weight="bold")).pack(anchor="w", padx=15, pady=(10, 5))

        div_frame = ctk.CTkFrame(card1, fg_color="transparent")
        div_frame.pack(fill="x", padx=15, pady=(0, 10))

        ctk.CTkLabel(div_frame, text="Dividend (attempts/session):", font=ctk.CTkFont(size=13)).pack(side="left",
                                                                                                     padx=(0, 10))

        current_div = load_dividend()
        self.dividend_var = ctk.StringVar(value=str(current_div) if current_div else "")
        ctk.CTkEntry(div_frame, textvariable=self.dividend_var, width=100).pack(side="left", padx=(0, 10))

        ctk.CTkButton(div_frame, text="Save", command=self.save_settings, width=80).pack(side="left")

        card2 = ctk.CTkFrame(frame, corner_radius=10)
        card2.pack(fill="x", pady=(0, 10))

        ctk.CTkLabel(card2, text="Backup Data",
                     font=ctk.CTkFont(size=16, weight="bold")).pack(anchor="w", padx=15, pady=(10, 5))

        ctk.CTkLabel(card2, text="Create timestamped backups of your data files.",
                     font=ctk.CTkFont(size=12), text_color="gray").pack(anchor="w", padx=15)

        backup_btns = ctk.CTkFrame(card2, fg_color="transparent")
        backup_btns.pack(fill="x", padx=15, pady=(5, 10))

        ctk.CTkButton(backup_btns, text="Backup Aim Data",
                      command=lambda: self.backup_file(AIM_FILE)).pack(side="left", padx=(0, 10))
        ctk.CTkButton(backup_btns, text="Backup Time/KPM Data",
                      command=lambda: self.backup_file(TIME_KPM_FILE)).pack(side="left")

        card3 = ctk.CTkFrame(frame, corner_radius=10)
        card3.pack(fill="x")

        ctk.CTkLabel(card3, text="Appearance",
                     font=ctk.CTkFont(size=16, weight="bold")).pack(anchor="w", padx=15, pady=(10, 5))

        theme_frame = ctk.CTkFrame(card3, fg_color="transparent")
        theme_frame.pack(fill="x", padx=15, pady=(0, 10))

        ctk.CTkLabel(theme_frame, text="Theme:", font=ctk.CTkFont(size=13)).pack(side="left", padx=(0, 10))

        ctk.CTkOptionMenu(theme_frame, values=["Dark", "Light", "System"],
                          command=self.change_theme).pack(side="left")

    def save_settings(self):
        try:
            div = float(self.dividend_var.get())
            if div <= 0:
                messagebox.showerror("Error", "Dividend must be positive")
                return
            save_dividend(div)
            messagebox.showinfo("Success", f"Dividend set to {div}")
            self.refresh_aim_data()
        except ValueError:
            messagebox.showerror("Error", "Please enter a valid number")

    def backup_file(self, filepath):
        if not os.path.exists(filepath):
            messagebox.showwarning("Warning", "No data to backup")
            return
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        backup_name = filepath.replace('.csv', f'_backup_{timestamp}.csv')
        shutil.copy(filepath, backup_name)
        messagebox.showinfo("Success", f"Backup saved as:\n{backup_name}")

    def change_theme(self, theme):
        ctk.set_appearance_mode(theme.lower())


# ---------- Run ----------
if __name__ == "__main__":
    app = CS2TrackerPro()
    app.mainloop()
