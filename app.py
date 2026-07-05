import tkinter as tk
from tkinter import messagebox, scrolledtext
import json
import os
import random
from ga_optimizer import run_ga # Import the GA function
from pso_optimizer import run_pso # Import the PSO function
import threading
import numpy as np
from datetime import datetime
import json

# Try to import matplotlib, but provide fallback if not available
try:
    import matplotlib
    matplotlib.use('TkAgg')  # Set the backend before importing pyplot
    import matplotlib.pyplot as plt
    import matplotlib.patches as patches
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
    # Configure matplotlib to prevent threading warnings
    plt.ioff()  # Turn off interactive mode
    MATPLOTLIB_AVAILABLE = True
except ImportError:
    MATPLOTLIB_AVAILABLE = False
    print("Warning: matplotlib not available. Charts will be displayed as text.")
except Exception as e:
    MATPLOTLIB_AVAILABLE = False
    print(f"Warning: matplotlib error: {e}. Charts will be displayed as text.")

# Validation rules for player attributes
ATTRIBUTE_RULES = {
    'physical': {
        'speed': {'min': 0, 'max': 100, 'type': 'number'},
        'stamina': {'min': 0, 'max': 100, 'type': 'number'},
        'strength': {'min': 0, 'max': 100, 'type': 'number'},
        'agility': {'min': 0, 'max': 100, 'type': 'number'}
    },
    'technical': {
        'passing': {'min': 0, 'max': 100, 'type': 'number'},
        'shooting': {'min': 0, 'max': 100, 'type': 'number'},
        'dribbling': {'min': 0, 'max': 100, 'type': 'number'},
        'tackling': {'min': 0, 'max': 100, 'type': 'number'},
        'heading': {'min': 0, 'max': 100, 'type': 'number'},
        'ball_control': {'min': 0, 'max': 100, 'type': 'number'},
        'defense': {'min': 0, 'max': 100, 'type': 'number'}
    },
    'mental': {
        'positioning': {'min': 0, 'max': 100, 'type': 'number'},
        'vision': {'min': 0, 'max': 100, 'type': 'number'},
        'decision_making': {'min': 0, 'max': 100, 'type': 'number'},
        'teamwork': {'min': 0, 'max': 100, 'type': 'number'},
        'leadership': {'min': 0, 'max': 100, 'type': 'number'},
        'composure': {'min': 0, 'max': 100, 'type': 'number'}
    },
    'advanced': {
        'work_rate': {'min': 0, 'max': 100, 'type': 'number'},
        'temperament': {'min': 0, 'max': 100, 'type': 'number'},
        'crossing': {'min': 0, 'max': 100, 'type': 'number'},
        'heading': {'min': 0, 'max': 100, 'type': 'number'},
        'positioning_sense': {'min': 0, 'max': 100, 'type': 'number'},
        'aggression': {'min': 0, 'max': 100, 'type': 'number'},
        'experience': {'min': 0, 'max': 100, 'type': 'number'},
        'form': {'min': 0, 'max': 100, 'type': 'number'},
        'injury_risk': {'min': 0, 'max': 100, 'type': 'number'},
        'potential': {'min': 0, 'max': 100, 'type': 'number'}
    }
}

def validate_attribute_value(value, attr_name, category):
    """Validate a single attribute value against its rules."""
    if not value:  # Empty value
        return 0  # Default to 0 for empty values
        
    try:
        value = int(value)
    except ValueError:
        print(f"Warning: Invalid non-numeric input for {category}.{attr_name}. Defaulting to 0.")
        return 0
        
    rules = ATTRIBUTE_RULES[category][attr_name]
    if value < rules['min']:
        print(f"Warning: {category}.{attr_name} value {value} below minimum {rules['min']}. Setting to minimum.")
        return rules['min']
    if value > rules['max']:
        print(f"Warning: {category}.{attr_name} value {value} above maximum {rules['max']}. Setting to maximum.")
        return rules['max']
    return value

def safe_int(value, default):
    try:
        return int(value)
    except (ValueError, TypeError):
        return default

def validate_player_data(player_data):
    """Validate all attributes for a player. Ensures all fields are present and int."""
    validated_data = {
        'name': player_data.get('name', '').strip(),
        'pos': player_data.get('pos', ''),
        'age': safe_int(player_data.get('age', 25), 25),  # Only convert to int, do not clamp
        'number': max(1, min(99, safe_int(player_data.get('number', 0), 1))),  # Number between 1-99
        'physical': {},
        'technical': {},
        'mental': {},
        'advanced': {}
    }
    # Validate each category of attributes
    for category in ['physical', 'technical', 'mental', 'advanced']:
        for attr_name in ATTRIBUTE_RULES[category]:
            value = player_data.get(category, {}).get(attr_name, 0)
            validated_data[category][attr_name] = validate_attribute_value(value, attr_name, category)
    # Add any extra fields with safe defaults
    validated_data['fitness'] = safe_int(player_data.get('fitness', 100), 100)
    validated_data['form'] = safe_int(player_data.get('form', 100), 100)
    validated_data['injury_proneness'] = safe_int(player_data.get('injury_proneness', 50), 50)
    validated_data['discipline'] = safe_int(player_data.get('discipline', 50), 50)
    return validated_data

class DataManager:
    def __init__(self):
        self.team_data_dir = "team_data"
        os.makedirs(self.team_data_dir, exist_ok=True)

    def save_team(self, team_name, players):
        file_path = os.path.join(self.team_data_dir, f"{team_name}.json")
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(players, f, ensure_ascii=False, indent=4)
            return True
        except Exception as e:
            messagebox.showerror("خطا", f"خطا در ذخیره تیم: {e}")
            return False

    def load_team(self, team_name):
        file_path = os.path.join(self.team_data_dir, f"{team_name}.json")
        if not os.path.exists(file_path):
            messagebox.showerror("خطا", "فایل تیم یافت نشد.")
            return None
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                players = json.load(f)
            return players
        except Exception as e:
            messagebox.showerror("خطا", f"خطا در بارگذاری تیم: {e}")
            return None

    def list_saved_teams(self):
        try:
            files = [f for f in os.listdir(self.team_data_dir) if f.endswith(".json")]
            return [os.path.splitext(f)[0] for f in files]
        except Exception as e:
            messagebox.showerror("خطا", f"خطا در لیست کردن تیم‌ها: {e}")
            return []

#

class TeamInputView:
    def __init__(self, parent, team_name, team_color, on_complete):
        # Attribute translations
        self.attribute_translations = {
            # Basic attributes
            "name": "نام",
            "position": "پست",
            "age": "سن",
            "number": "شماره",
            
            # Physical attributes
            "speed": "سرعت",
            "stamina": "استقامت",
            "strength": "قدرت",
            "agility": "چابکی",
            
            # Technical attributes
            "passing": "پاس",
            "shooting": "شوت",
            "dribbling": "دریبل",
            "tackling": "تکل",
            "heading": "سرزنی",
            "ball_control": "کنترل توپ",
            "defense": "دفاع", # Added 'defense'
            
            # Mental attributes
            "positioning": "جایگیری",
            "vision": "دید",
            "decision_making": "تصمیم‌گیری",
            "teamwork": "کار تیمی",
            "leadership": "رهبری",
            "composure": "خونسردی",
            
            # Advanced attributes
            "work_rate": "نرخ کار",
            "temperament": "خلق و خو",
            "crossing": "سانتر",
            "heading": "سرزنی",
            "positioning_sense": "حس جایگیری",
            "aggression": "پرخاشگری",
            "experience": "تجربه",
            "form": "فرم",
            "injury_risk": "خطر آسیب",
            "potential": "پتانسیل"
            # Removed: "crossing", "aggression", "positioning_sense" from here, as they are not explicitly collected by GUI now
        }
        
        self.parent = parent
        self.team_name = team_name
        self.team_color = team_color
        self.on_complete = on_complete
        self.player_entries = []  # List to store dictionaries of player widgets
        self.data_manager = DataManager()

        # Initialize Tkinter variables for tactical settings
        self.pressing_intensity_var = tk.IntVar(value=50)
        self.defensive_line_var = tk.IntVar(value=50)
        self.attacking_width_var = tk.IntVar(value=50)
        self.counter_attack_var = tk.BooleanVar(value=False)
        self.passing_style_var = tk.StringVar(value="متعادل")
        self.attacking_flanks_var = tk.StringVar(value="هر دو")
        self.defensive_pressure_var = tk.StringVar(value="عقب‌نشینی")
        self.offside_trap_var = tk.BooleanVar(value=False)

        # Initialize Tkinter variables for match preparation settings
        self.training_regime_var = tk.StringVar(value="متعادل")
        self.training_duration_var = tk.StringVar(value="متوسط")

        self.create_widgets()

    def validate_numeric_input(self, P):
        """Validate that input is a number between 0-100."""
        if P == "":  # Allow empty string
            return True
        try:
            value = int(P)
            return 0 <= value <= 100
        except ValueError:
            return False
            
    def persian_to_english_digits(self, s):
        persian_digits = '۰۱۲۳۴۵۶۷۸۹'
        english_digits = '0123456789'
        table = str.maketrans(persian_digits, english_digits)
        return s.translate(table)

    def validate_age_input(self, P):
        # User-friendly: allow any numeric input, check range on submit only
        P = self.persian_to_english_digits(P)
        if P == "":
            return True
        return P.isdigit()
            
    def validate_number_input(self, P):
        """Validate that input is a number between 1-99."""
        if P == "":  # Allow empty string
            return True
        try:
            value = int(P)
            return 1 <= value <= 99
        except ValueError:
            return False

    def add_tooltip(self, widget, text):
        # Simple tooltip implementation for Tkinter
        def on_enter(event):
            self.tooltip = tk.Toplevel(widget)
            self.tooltip.wm_overrideredirect(True)
            x = widget.winfo_rootx() + 20
            y = widget.winfo_rooty() + 20
            self.tooltip.wm_geometry(f"+{x}+{y}")
            label = tk.Label(self.tooltip, text=text, background="#ffffe0", relief="solid", borderwidth=1, font=("Arial", 10))
            label.pack(ipadx=1)
        def on_leave(event):
            if hasattr(self, 'tooltip'):
                self.tooltip.destroy()
        widget.bind("<Enter>", on_enter)
        widget.bind("<Leave>", on_leave)

    def highlight_if_invalid(self, entry, min_val, max_val):
        value = entry.get().strip()
        value = self.persian_to_english_digits(value)
        try:
            if value == "":
                entry.config(bg="#ffffff")
                return
            v = int(value)
            if v < min_val or v > max_val:
                entry.config(bg="#ffcccc")
            else:
                entry.config(bg="#ffffff")
        except ValueError:
            entry.config(bg="#ffcccc")

    def create_widgets(self):
        # Main container with scrollbar
        self.main_frame = tk.Frame(self.parent, bg="#f0f0f0")
        self.main_frame.pack(fill="both", expand=True)

        # Create canvas and scrollbar
        self.canvas = tk.Canvas(self.main_frame, bg="#f0f0f0")
        self.scrollbar = tk.Scrollbar(self.main_frame, orient="vertical", command=self.canvas.yview)
        self.scrollable_frame = tk.Frame(self.canvas, bg="#f0f0f0")

        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        )

        self.canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=self.scrollbar.set)

        # Pack canvas and scrollbar
        self.canvas.pack(side="left", fill="both", expand=True)
        self.scrollbar.pack(side="right", fill="y")

        # Header
        header = tk.Frame(self.scrollable_frame, bg="#222", pady=10)
        header.pack(fill="x", padx=20, pady=10)

        tk.Label(
            header,
            text=f"⚽ {self.team_name}",
            font=("Arial", 16, "bold"),
            fg="white",
            bg="#222"
        ).pack(pady=10)

        # Instructions
        tk.Label(
            self.scrollable_frame,
            text="لطفا اطلاعات بازیکنان را وارد کنید",
            font=("Arial", 12),
            bg="#f0f0f0"
        ).pack(pady=10)

        # Add general instruction label right after the above
        instruction_label = tk.Label(self.scrollable_frame, text="لطفاً همه فیلدها را با عدد بین ۰ تا ۱۰۰ پر کنید. نام و پست را به صورت متن وارد کنید.", font=("Arial", 12, "bold"), fg="#007bff", bg="#f0f0f0")
        instruction_label.pack(pady=2)

        # Player input rows container
        players_container = tk.Frame(self.scrollable_frame, bg="#f0f0f0")
        players_container.pack(pady=10, padx=20)

        positions = ["DEF", "MID", "FWD", "GK"]

        for i in range(15):
            player_frame = tk.LabelFrame(
                players_container,
                text=f"بازیکن {i+1}",
                font=("Arial", 12, "bold"),
                bg="#f0f0f0",
                fg="#333",
                padx=10,
                pady=10
            )
            player_frame.pack(fill="x", pady=5)

            player_data_widgets = {} # Dictionary to hold widgets for this player

            # Basic Info
            basic_frame = tk.LabelFrame(player_frame, text="اطلاعات پایه", bg="#e0e0e0", padx=5, pady=5)
            basic_frame.pack(fill="x", pady=2)

            tk.Label(basic_frame, text=f"{self.attribute_translations['name']}:", bg="#e0e0e0").grid(row=0, column=0, padx=5, pady=2, sticky="w")
            name_entry = tk.Entry(basic_frame, width=20, bg="#ffffff")
            name_entry.grid(row=0, column=1, padx=5, pady=2, sticky="ew")
            player_data_widgets['name_entry'] = name_entry

            tk.Label(basic_frame, text=f"{self.attribute_translations['position']}:", bg="#e0e0e0").grid(row=0, column=2, padx=5, pady=2, sticky="w")
            pos_var = tk.StringVar(value="")
            pos_dropdown = tk.OptionMenu(basic_frame, pos_var, *positions)
            pos_dropdown.config(width=10, bg="#ffffff", font=("Arial", 10))
            pos_dropdown.grid(row=0, column=3, padx=5, pady=2, sticky="ew")
            player_data_widgets['pos_var'] = pos_var

            tk.Label(basic_frame, text=f"{self.attribute_translations['age']}:", bg="#e0e0e0").grid(row=1, column=0, padx=5, pady=2, sticky="w")
            # Use the root window for validation registration to avoid Tkinter validation bugs
            root_window = self.parent.winfo_toplevel()
            age_entry = tk.Entry(basic_frame, width=20, bg="#ffffff", validate='key', validatecommand=(root_window.register(self.validate_age_input), '%P'))
            age_entry.grid(row=1, column=1, padx=5, pady=2, sticky="ew")
            player_data_widgets['age_entry'] = age_entry
            # Live highlight for age field
            age_entry.bind('<KeyRelease>', lambda e, entry=age_entry: self.highlight_if_invalid(entry, 16, 45))

            tk.Label(basic_frame, text=f"{self.attribute_translations['number']}:", bg="#e0e0e0").grid(row=1, column=2, padx=5, pady=2, sticky="w")
            number_entry = tk.Entry(basic_frame, width=20, bg="#ffffff", validate='key', validatecommand=(root_window.register(self.validate_number_input), '%P'))
            number_entry.grid(row=1, column=3, padx=5, pady=2, sticky="ew")
            player_data_widgets['number_entry'] = number_entry

            # Physical Attributes
            physical_frame = tk.LabelFrame(player_frame, text="فیزیکی", bg="#e0e0e0", padx=5, pady=5)
            physical_frame.pack(fill="x", pady=2)

            physical_attrs = ['speed', 'stamina', 'strength', 'agility']
            physical_entries = {}
            for col_idx, attr in enumerate(physical_attrs):
                tk.Label(physical_frame, text=f"{self.attribute_translations[attr]}:", bg="#e0e0e0").grid(row=0, column=col_idx*2, padx=5, pady=2, sticky="w")
                entry = tk.Entry(physical_frame, width=10, bg="#ffffff", validate='key', validatecommand=(self.parent.register(self.validate_numeric_input), '%P'))
                entry.grid(row=0, column=col_idx*2+1, padx=5, pady=2, sticky="ew")
                physical_entries[attr] = entry
            player_data_widgets['physical_entries'] = physical_entries

            # Technical Attributes
            technical_frame = tk.LabelFrame(player_frame, text="تکنیکی", bg="#e0e0e0", padx=5, pady=5)
            technical_frame.pack(fill="x", pady=2)

            # Added 'defense' to technical_attrs
            technical_attrs = ['passing', 'shooting', 'dribbling', 'tackling', 'heading', 'ball_control', 'defense']
            technical_entries = {}
            for col_idx, attr in enumerate(technical_attrs):
                tk.Label(technical_frame, text=f"{self.attribute_translations[attr]}:", bg="#e0e0e0").grid(row=0, column=col_idx*2, padx=5, pady=2, sticky="w")
                entry = tk.Entry(technical_frame, width=10, bg="#ffffff", validate='key', validatecommand=(self.parent.register(self.validate_numeric_input), '%P'))
                entry.grid(row=0, column=col_idx*2+1, padx=5, pady=2, sticky="ew")
                technical_entries[attr] = entry
            player_data_widgets['technical_entries'] = technical_entries

            # Mental Attributes
            mental_frame = tk.LabelFrame(player_frame, text="روانی", bg="#e0e0e0", padx=5, pady=5)
            mental_frame.pack(fill="x", pady=2)

            mental_attrs = ['positioning', 'vision', 'decision_making', 'teamwork', 'leadership', 'composure']
            mental_entries = {}
            for col_idx, attr in enumerate(mental_attrs):
                tk.Label(mental_frame, text=f"{self.attribute_translations[attr]}:", bg="#e0e0e0").grid(row=0, column=col_idx*2, padx=5, pady=2, sticky="w")
                entry = tk.Entry(mental_frame, width=10, bg="#ffffff", validate='key', validatecommand=(self.parent.register(self.validate_numeric_input), '%P'))
                entry.grid(row=0, column=col_idx*2+1, padx=5, pady=2, sticky="ew")
                mental_entries[attr] = entry
            player_data_widgets['mental_entries'] = mental_entries

            # Advanced Attributes
            advanced_frame = tk.LabelFrame(player_frame, text="پیشرفته", bg="#e0e0e0", padx=5, pady=5)
            advanced_frame.pack(fill="x", pady=2)

            advanced_attrs = ['work_rate', 'temperament', 'crossing', 'heading', 'positioning_sense', 'aggression', 'experience', 'form', 'injury_risk', 'potential']
            advanced_entries = {}
            for col_idx, attr in enumerate(advanced_attrs):
                tk.Label(advanced_frame, text=f"{self.attribute_translations[attr]}:", bg="#e0e0e0").grid(row=0, column=col_idx*2, padx=5, pady=2, sticky="w")
                entry = tk.Entry(advanced_frame, width=10, bg="#ffffff", validate='key', validatecommand=(self.parent.register(self.validate_numeric_input), '%P'))
                entry.grid(row=0, column=col_idx*2+1, padx=5, pady=2, sticky="ew")
                advanced_entries[attr] = entry
            player_data_widgets['advanced_entries'] = advanced_entries

            self.player_entries.append(player_data_widgets)

        # Tactical Settings Section
        tactical_settings_frame = tk.LabelFrame(
            self.scrollable_frame,
            text="تنظیمات تاکتیکی",
            font=("Arial", 12, "bold"),
            bg=self.team_color,
            fg="#333",
            padx=10,
            pady=10
        )
        tactical_settings_frame.pack(fill="x", pady=10, padx=20)

        # Pressing Intensity
        tk.Label(tactical_settings_frame, text="شدت پرس:", font=("Arial", 10), bg=self.team_color, fg="#333").pack(anchor="w", padx=5, pady=2)
        self.pressing_intensity_scale = tk.Scale(
            tactical_settings_frame,
            from_=0, to=100,
            orient="horizontal",
            length=300,
            bg=self.team_color,
            fg="#333",
            highlightbackground=self.team_color,
            command=self._update_tactical_display,
            variable=self.pressing_intensity_var # Link to IntVar
        )
        self.pressing_intensity_scale.set(50) # Default value
        self.pressing_intensity_scale.pack(anchor="w", padx=5)
        self.pressing_intensity_label = tk.Label(tactical_settings_frame, text="50%", font=("Arial", 10, "bold"), bg=self.team_color, fg="#333")
        self.pressing_intensity_label.pack(anchor="w", padx=5)

        # Defensive Line Height
        tk.Label(tactical_settings_frame, text="ارتفاع خط دفاعی:", font=("Arial", 10), bg=self.team_color, fg="#333").pack(anchor="w", padx=5, pady=2)
        self.defensive_line_scale = tk.Scale(
            tactical_settings_frame,
            from_=0, to=100,
            orient="horizontal",
            length=300,
            bg=self.team_color,
            fg="#333",
            highlightbackground=self.team_color,
            command=self._update_tactical_display,
            variable=self.defensive_line_var # Link to IntVar
        )
        self.defensive_line_scale.set(50)
        self.defensive_line_scale.pack(anchor="w", padx=5)
        self.defensive_line_label = tk.Label(tactical_settings_frame, text="50%", font=("Arial", 10, "bold"), bg=self.team_color, fg="#333")
        self.defensive_line_label.pack(anchor="w", padx=5)

        # Attacking Width
        tk.Label(tactical_settings_frame, text="عرض حمله:", font=("Arial", 10), bg=self.team_color, fg="#333").pack(anchor="w", padx=5, pady=2)
        self.attacking_width_scale = tk.Scale(
            tactical_settings_frame,
            from_=0, to=100,
            orient="horizontal",
            length=300,
            bg=self.team_color,
            fg="#333",
            highlightbackground=self.team_color,
            command=self._update_tactical_display,
            variable=self.attacking_width_var # Link to IntVar
        )
        self.attacking_width_scale.set(50)
        self.attacking_width_scale.pack(anchor="w", padx=5)
        self.attacking_width_label = tk.Label(tactical_settings_frame, text="50%", font=("Arial", 10, "bold"), bg=self.team_color, fg="#333")
        self.attacking_width_label.pack(anchor="w", padx=5)

        # Counter-Attack Preference
        counter_attack_checkbox = tk.Checkbutton(
            tactical_settings_frame,
            text="تمرکز بر ضدحمله",
            variable=self.counter_attack_var,
            bg=self.team_color,
            font=("Arial", 10),
            fg="#333",
            selectcolor=self.team_color
        )
        counter_attack_checkbox.pack(anchor="w", padx=5, pady=5)

        # Passing Style
        tk.Label(tactical_settings_frame, text="سبک پاس:", font=("Arial", 10), bg=self.team_color, fg="#333").pack(anchor="w", padx=5, pady=2)
        passing_style_options = ["کوتاه", "بلند", "متعادل"]
        passing_style_dropdown = tk.OptionMenu(tactical_settings_frame, self.passing_style_var, *passing_style_options)
        passing_style_dropdown.config(width=15, bg="#ffffff", font=("Arial", 10))
        passing_style_dropdown.pack(anchor="w", padx=5)

        # Attacking Flanks
        tk.Label(tactical_settings_frame, text="فلنک حمله:", font=("Arial", 10), bg=self.team_color, fg="#333").pack(anchor="w", padx=5, pady=2)
        attacking_flanks_options = ["چپ", "راست", "هر دو", "مرکز"]
        attacking_flanks_dropdown = tk.OptionMenu(tactical_settings_frame, self.attacking_flanks_var, *attacking_flanks_options)
        attacking_flanks_dropdown.config(width=15, bg="#ffffff", font=("Arial", 10))
        attacking_flanks_dropdown.pack(anchor="w", padx=5)

        # Defensive Pressure
        tk.Label(tactical_settings_frame, text="فشار دفاعی:", font=("Arial", 10), bg=self.team_color, fg="#333").pack(anchor="w", padx=5, pady=2)
        defensive_pressure_options = ["پرس بالا", "متعادل", "عقب‌نشینی"]
        defensive_pressure_dropdown = tk.OptionMenu(tactical_settings_frame, self.defensive_pressure_var, *defensive_pressure_options)
        defensive_pressure_dropdown.config(width=15, bg="#ffffff", font=("Arial", 10))
        defensive_pressure_dropdown.pack(anchor="w", padx=5)

        # Offside Trap
        offside_trap_checkbox = tk.Checkbutton(
            tactical_settings_frame,
            text="تله آفساید",
            variable=self.offside_trap_var,
            bg=self.team_color,
            font=("Arial", 10),
            fg="#333",
            selectcolor=self.team_color
        )
        offside_trap_checkbox.pack(anchor="w", padx=5, pady=5)


        # Match Preparation Settings Section
        match_prep_frame = tk.LabelFrame(
            self.scrollable_frame,
            text="تنظیمات آماده‌سازی بازی",
            font=("Arial", 12, "bold"),
            bg=self.team_color,
            fg="#333",
            padx=10,
            pady=10
        )
        match_prep_frame.pack(fill="x", pady=10, padx=20)

        # Training Regime
        tk.Label(match_prep_frame, text="برنامه تمرینی:", font=("Arial", 10), bg=self.team_color, fg="#333").pack(anchor="w", padx=5, pady=2)
        training_regime_options = ["هجومی", "دفاعی", "متعادل", "تناسب اندام", "تاکتیکی"]
        training_regime_dropdown = tk.OptionMenu(match_prep_frame, self.training_regime_var, *training_regime_options)
        training_regime_dropdown.config(width=15, bg="#ffffff", font=("Arial", 10))
        training_regime_dropdown.pack(anchor="w", padx=5)

        # Training Duration
        tk.Label(match_prep_frame, text="مدت زمان تمرین:", font=("Arial", 10), bg=self.team_color, fg="#333").pack(anchor="w", padx=5, pady=2)
        training_duration_options = ["کوتاه", "متوسط", "بلند"]
        training_duration_dropdown = tk.OptionMenu(match_prep_frame, self.training_duration_var, *training_duration_options)
        training_duration_dropdown.config(width=15, bg="#ffffff", font=("Arial", 10))
        training_duration_dropdown.pack(anchor="w", padx=5)

        # --- New: Training Intensity ---
        tk.Label(match_prep_frame, text="شدت تمرین:", font=("Arial", 10), bg=self.team_color, fg="#333").pack(anchor="w", padx=5, pady=2)
        self.training_intensity_var = tk.IntVar(value=50)
        self.training_intensity_scale = tk.Scale(
            match_prep_frame,
            from_=0, to=100,
            orient="horizontal",
            length=300,
            bg=self.team_color,
            fg="#333",
            highlightbackground=self.team_color,
            variable=self.training_intensity_var
        )
        self.training_intensity_scale.set(50)
        self.training_intensity_scale.pack(anchor="w", padx=5)
        self.training_intensity_label = tk.Label(match_prep_frame, text="50%", font=("Arial", 10, "bold"), bg=self.team_color, fg="#333")
        self.training_intensity_label.pack(anchor="w", padx=5)
        self.training_intensity_scale.bind("<Motion>", lambda e: self.training_intensity_label.config(text=f"{self.training_intensity_var.get()}%"))

        # --- New: Team Chemistry ---
        tk.Label(match_prep_frame, text="هماهنگی تیمی:", font=("Arial", 10), bg=self.team_color, fg="#333").pack(anchor="w", padx=5, pady=2)
        self.team_chemistry_var = tk.IntVar(value=50)
        self.team_chemistry_scale = tk.Scale(
            match_prep_frame,
            from_=0, to=100,
            orient="horizontal",
            length=300,
            bg=self.team_color,
            fg="#333",
            highlightbackground=self.team_color,
            variable=self.team_chemistry_var
        )
        self.team_chemistry_scale.set(50)
        self.team_chemistry_scale.pack(anchor="w", padx=5)
        self.team_chemistry_label = tk.Label(match_prep_frame, text="50%", font=("Arial", 10, "bold"), bg=self.team_color, fg="#333")
        self.team_chemistry_label.pack(anchor="w", padx=5)
        self.team_chemistry_scale.bind("<Motion>", lambda e: self.team_chemistry_label.config(text=f"{self.team_chemistry_var.get()}%"))

        # --- New: Player Morale ---
        tk.Label(match_prep_frame, text="روحیه بازیکنان:", font=("Arial", 10), bg=self.team_color, fg="#333").pack(anchor="w", padx=5, pady=2)
        self.player_morale_var = tk.IntVar(value=50)
        self.player_morale_scale = tk.Scale(
            match_prep_frame,
            from_=0, to=100,
            orient="horizontal",
            length=300,
            bg=self.team_color,
            fg="#333",
            highlightbackground=self.team_color,
            variable=self.player_morale_var
        )
        self.player_morale_scale.set(50)
        self.player_morale_scale.pack(anchor="w", padx=5)
        self.player_morale_label = tk.Label(match_prep_frame, text="50%", font=("Arial", 10, "bold"), bg=self.team_color, fg="#333")
        self.player_morale_label.pack(anchor="w", padx=5)
        self.player_morale_scale.bind("<Motion>", lambda e: self.player_morale_label.config(text=f"{self.player_morale_var.get()}%"))

        # Buttons
        button_frame = tk.Frame(self.scrollable_frame, bg="#f0f0f0")
        button_frame.pack(pady=20)
        self.button_frame = button_frame  # Expose for external use

        tk.Button(
            button_frame,
            text="تایید و ادامه",
            font=("Arial", 12, "bold"),
            bg="#007bff",
            fg="white",
            padx=20,
            pady=10,
            command=self.validate_and_proceed
        ).pack(side="left", padx=10)

        tk.Button(
            button_frame,
            text="ذخیره تیم",
            font=("Arial", 12, "bold"),
            bg="#28a745",
            fg="white",
            padx=20,
            pady=10,
            command=self.save_team
        ).pack(side="left", padx=10)

        tk.Button(
            button_frame,
            text="بارگذاری تیم",
            font=("Arial", 12, "bold"),
            bg="#ffc107",
            fg="#333",
            padx=20,
            pady=10,
            command=self.load_team
        ).pack(side="left", padx=10)

        # For each entry, add tooltip and validation
        # Example for physical attributes:
        physical_tooltips = {
            'speed': 'سرعت بازیکن (۰ تا ۱۰۰)',
            'stamina': 'استقامت بازیکن (۰ تا ۱۰۰)',
            'strength': 'قدرت بدنی بازیکن (۰ تا ۱۰۰)',
            'agility': 'چابکی بازیکن (۰ تا ۱۰۰)'
        }
        for attr, entry in physical_entries.items():
            self.add_tooltip(entry, physical_tooltips.get(attr, 'عدد بین ۰ تا ۱۰۰'))
            entry.bind('<KeyRelease>', lambda e, ent=entry: self.highlight_if_invalid(ent, 0, 100))
        # Repeat for technical, mental, advanced attributes
        technical_tooltips = {
            'passing': 'مهارت پاس (۰ تا ۱۰۰)',
            'shooting': 'مهارت شوت (۰ تا ۱۰۰)',
            'dribbling': 'مهارت دریبل (۰ تا ۱۰۰)',
            'tackling': 'مهارت تکل (۰ تا ۱۰۰)',
            'heading': 'مهارت سرزنی (۰ تا ۱۰۰)',
            'ball_control': 'کنترل توپ (۰ تا ۱۰۰)',
            'defense': 'دفاع (۰ تا ۱۰۰)'
        }
        for attr, entry in technical_entries.items():
            self.add_tooltip(entry, technical_tooltips.get(attr, 'عدد بین ۰ تا ۱۰۰'))
            entry.bind('<KeyRelease>', lambda e, ent=entry: self.highlight_if_invalid(ent, 0, 100))
        mental_tooltips = {
            'positioning': 'جایگیری (۰ تا ۱۰۰)',
            'vision': 'دید بازی (۰ تا ۱۰۰)',
            'decision_making': 'تصمیم‌گیری (۰ تا ۱۰۰)',
            'teamwork': 'کار تیمی (۰ تا ۱۰۰)',
            'leadership': 'رهبری (۰ تا ۱۰۰)',
            'composure': 'خونسردی (۰ تا ۱۰۰)'
        }
        for attr, entry in mental_entries.items():
            self.add_tooltip(entry, mental_tooltips.get(attr, 'عدد بین ۰ تا ۱۰۰'))
            entry.bind('<KeyRelease>', lambda e, ent=entry: self.highlight_if_invalid(ent, 0, 100))
        advanced_tooltips = {
            'work_rate': 'نرخ کار (۰ تا ۱۰۰)',
            'temperament': 'خلق و خو (۰ تا ۱۰۰)',
            'crossing': 'سانتر (۰ تا ۱۰۰)',
            'heading': 'سرزنی (۰ تا ۱۰۰)',
            'positioning_sense': 'حس جایگیری (۰ تا ۱۰۰)',
            'aggression': 'پرخاشگری (۰ تا ۱۰۰)',
            'experience': 'تجربه (۰ تا ۱۰۰)',
            'form': 'فرم (۰ تا ۱۰۰)',
            'injury_risk': 'خطر آسیب (۰ تا ۱۰۰)',
            'potential': 'پتانسیل (۰ تا ۱۰۰)'
        }
        for attr, entry in advanced_entries.items():
            self.add_tooltip(entry, advanced_tooltips.get(attr, 'عدد بین ۰ تا ۱۰۰'))
            entry.bind('<KeyRelease>', lambda e, ent=entry: self.highlight_if_invalid(ent, 0, 100))

    def validate_and_proceed(self):
        try:
            players = self.get_players()
            if players is None:
                return
            if len(players) < 11:
                messagebox.showerror(
                    "خطا",
                    f"حداقل {11} بازیکن باید وارد شود."
                )
                return

            # Get tactical settings from Tkinter variables
            tactical_settings = {
                "pressing_intensity": self.pressing_intensity_var.get(),
                "defensive_line_height": self.defensive_line_var.get(),
                "attacking_width": self.attacking_width_var.get(),
                "counter_attack": self.counter_attack_var.get(),
                "passing_style": self.passing_style_var.get(),
                "attacking_flanks": self.attacking_flanks_var.get(),
                "defensive_pressure": self.defensive_pressure_var.get(),
                "offside_trap": self.offside_trap_var.get()
            }

            # Get match preparation settings from Tkinter variables
            match_prep_settings = {
                "training_regime": self.training_regime_var.get(),
                "training_duration": self.training_duration_var.get(),
                "training_intensity": self.training_intensity_var.get(),
                "team_chemistry": self.team_chemistry_var.get(),
                "player_morale": self.player_morale_var.get()
            }

            self.on_complete(players, tactical_settings, match_prep_settings)

        except Exception as e:
            messagebox.showerror("خطا", str(e))

    def get_players(self):
        players = []
        for idx, player_data_widgets in enumerate(self.player_entries):
            name = player_data_widgets['name_entry'].get().strip() or f"بازیکن {idx+1}"
            pos = player_data_widgets['pos_var'].get()
            age = player_data_widgets['age_entry'].get().strip()
            age = self.persian_to_english_digits(age)
            print(f"[DEBUG] get_players: idx={idx}, name={name}, age={repr(age)}")
            number = player_data_widgets['number_entry'].get().strip()
            # --- Age range check here (simple, like other fields) ---
            if age == "" or not age.isdigit() or not (16 <= int(age) <= 45):
                print(f"[DEBUG] get_players: INVALID age for idx={idx}, name={name}, age={repr(age)}")
                messagebox.showerror(
                    "خطا",
                    f"سن بازیکن شماره {idx+1} ({name}) باید عددی بین ۱۶ تا ۴۵ باشد."
                )
                return None
            # --- Number range check here ---
            if number == "" or not number.isdigit() or not (1 <= int(number) <= 99):
                messagebox.showerror(
                    "خطا",
                    f"شماره بازیکن شماره {idx+1} ({name}) باید عددی بین ۱ تا ۹۹ باشد."
                )
                return None
            player_data = {
                'name': name,
                'pos': pos,
                'age': int(age),
                'number': int(number),
                'physical': {},
                'technical': {},
                'mental': {},
                'advanced': {}
            }
            # Check physical attributes
            for attr, entry in player_data_widgets['physical_entries'].items():
                value = entry.get().strip()
                if value == "" or not value.isdigit() or not (0 <= int(value) <= 100):
                    messagebox.showerror(
                        "خطا",
                        f"بازیکن شماره {idx+1} ({name}) - فیلد '{self.attribute_translations[attr]}' باید عددی بین ۰ تا ۱۰۰ باشد."
                    )
                    return None
                player_data['physical'][attr] = int(value)
            # Check technical attributes
            for attr, entry in player_data_widgets['technical_entries'].items():
                value = entry.get().strip()
                if value == "" or not value.isdigit() or not (0 <= int(value) <= 100):
                    messagebox.showerror(
                        "خطا",
                        f"بازیکن شماره {idx+1} ({name}) - فیلد '{self.attribute_translations[attr]}' باید عددی بین ۰ تا ۱۰۰ باشد."
                    )
                    return None
                player_data['technical'][attr] = int(value)
            # Check mental attributes
            for attr, entry in player_data_widgets['mental_entries'].items():
                value = entry.get().strip()
                if value == "" or not value.isdigit() or not (0 <= int(value) <= 100):
                    messagebox.showerror(
                        "خطا",
                        f"بازیکن شماره {idx+1} ({name}) - فیلد '{self.attribute_translations[attr]}' باید عددی بین ۰ تا ۱۰۰ باشد."
                    )
                    return None
                player_data['mental'][attr] = int(value)
            # Check advanced attributes
            for attr, entry in player_data_widgets['advanced_entries'].items():
                value = entry.get().strip()
                if value == "" or not value.isdigit() or not (0 <= int(value) <= 100):
                    messagebox.showerror(
                        "خطا",
                        f"بازیکن شماره {idx+1} ({name}) - فیلد '{self.attribute_translations[attr]}' باید عددی بین ۰ تا ۱۰۰ باشد."
                    )
                    return None
                player_data['advanced'][attr] = int(value)
            # Validate the player data
            validated_player = validate_player_data(player_data)
            validated_player.update({
                'fitness': 100,
                'form': 100,
                'injury_proneness': 50,
                'discipline': 50
            })
            players.append(validated_player)
        return players

    def save_team(self):
        # Create a Toplevel window for team name input
        name_window = tk.Toplevel(self.parent)
        name_window.title("ذخیره تیم")
        name_window.geometry("300x150")

        # Center the window
        name_window.update_idletasks()
        x = self.parent.winfo_x() + (self.parent.winfo_width() // 2) - (name_window.winfo_width() // 2)
        y = self.parent.winfo_y() + (self.parent.winfo_height() // 2) - (name_window.winfo_height() // 2)
        name_window.geometry(f"300x150+{x}+{y}")

        tk.Label(name_window, text="نام تیم را وارد کنید:", font=("Arial", 12)).pack(pady=10)
        team_name_entry = tk.Entry(name_window, width=30, font=("Arial", 12))
        team_name_entry.pack(pady=5)
        team_name_entry.focus_set()

        # Pre-fill with existing team_name (e.g., "تیم اول" or "تیم دوم")
        team_name_entry.insert(0, self.team_name)

        def on_name_entered():
            custom_team_name = team_name_entry.get().strip()
            if custom_team_name:
                name_window.destroy()
                # Pass the custom_team_name to the password dialog
                self._show_password_dialog(lambda: self._perform_save_team(custom_team_name))
            else:
                messagebox.showerror("خطا", "نام تیم نمی‌تواند خالی باشد.", parent=name_window)

        tk.Button(name_window, text="ذخیره", font=("Arial", 12), command=on_name_entered).pack(pady=10)

    def _perform_save_team(self, custom_team_name):
        players = self.get_players()
        if players:
            self.data_manager.save_team(custom_team_name, players) # Use the custom name here
            messagebox.showinfo("موفق", f"تیم \"{custom_team_name}\" با موفقیت ذخیره شد.")

    def load_team(self):
        self._show_password_dialog(self._perform_load_team)

    def _perform_load_team(self):
        teams = self.data_manager.list_saved_teams()
        if not teams:
            messagebox.showinfo("اطلاع", "هیچ تیمی ذخیره نشده است.")
            return

        select_window = tk.Toplevel(self.parent)
        select_window.title("انتخاب تیم")
        select_window.geometry("300x400")

        team_list = tk.Listbox(select_window, font=("Arial", 12))
        team_list.pack(fill="both", expand=True, padx=10, pady=10)

        for team in teams:
            team_list.insert(tk.END, team)

        def load_selected_team():
            selection = team_list.curselection()
            if selection:
                team_name = team_list.get(selection[0])
                players = self.data_manager.load_team(team_name)
                if players:
                    self.populate_fields(players)
                    select_window.destroy()

        tk.Button(
            select_window,
            text="بارگذاری",
            font=("Arial", 12, "bold"),
            bg="#28a745",
            fg="white",
            padx=20,
            pady=10,
            command=load_selected_team
        ).pack(pady=10)

    def populate_fields(self, players):
        # Clear existing entries
        for player_data_widgets in self.player_entries:
            player_data_widgets['name_entry'].delete(0, tk.END)
            player_data_widgets['pos_var'].set("")
            player_data_widgets['age_entry'].delete(0, tk.END)
            player_data_widgets['number_entry'].delete(0, tk.END)

            for entry_widget in player_data_widgets['physical_entries'].values():
                entry_widget.delete(0, tk.END)
            for entry_widget in player_data_widgets['technical_entries'].values():
                entry_widget.delete(0, tk.END)
            for entry_widget in player_data_widgets['mental_entries'].values():
                entry_widget.delete(0, tk.END)

            # Ensure advanced entries are cleared as well
            if 'advanced_entries' in player_data_widgets:
                for entry_widget in player_data_widgets['advanced_entries'].values():
                    entry_widget.delete(0, tk.END)


        # Populate with loaded data
        for i, player in enumerate(players):
            if i < len(self.player_entries):
                player_data_widgets = self.player_entries[i]

                player_data_widgets['name_entry'].insert(0, player['name'])
                player_data_widgets['pos_var'].set(player['pos'])
                player_data_widgets['age_entry'].insert(0, str(player['age']))
                player_data_widgets['number_entry'].insert(0, str(player['number']))

                for attr, value in player['physical'].items():
                    if attr in player_data_widgets['physical_entries']:
                        player_data_widgets['physical_entries'][attr].insert(0, str(value))

                for attr, value in player['technical'].items():
                    if attr in player_data_widgets['technical_entries']:
                        player_data_widgets['technical_entries'][attr].insert(0, str(value))

                for attr, value in player['mental'].items():
                    if attr in player_data_widgets['mental_entries']:
                        player_data_widgets['mental_entries'][attr].insert(0, str(value))

                # Populate advanced attributes
                if 'advanced' in player and 'advanced_entries' in player_data_widgets:
                    for attr, value in player['advanced'].items():
                        if attr in player_data_widgets['advanced_entries']:
                            player_data_widgets['advanced_entries'][attr].insert(0, str(value))

                # Populate new attributes for Approach 4 - Injury and Discipline
                if 'injury_proneness' in player:
                    # For now, no UI element, so just ensuring it's handled if loaded
                    pass
                if 'discipline' in player:
                    # For now, no UI element, so just ensuring it's handled if loaded
                    pass

    def _show_password_dialog(self, callback):
        password_window = tk.Toplevel(self.parent)
        password_window.title("ورود رمز عبور")
        password_window.geometry("300x150")

        # Center the window
        password_window.update_idletasks()
        x = self.parent.winfo_x() + (self.parent.winfo_width() // 2) - (password_window.winfo_width() // 2)
        y = self.parent.winfo_y() + (self.parent.winfo_height() // 2) - (password_window.winfo_height() // 2)
        password_window.geometry(f"300x150+{x}+{y}")

        tk.Label(password_window, text="لطفا رمز عبور را وارد کنید:", font=("Arial", 12)).pack(pady=10)

        password_entry = tk.Entry(password_window, show="*", font=("Arial", 12), width=25)
        password_entry.pack(pady=5)
        password_entry.focus_set()

        def check_password():
            if password_entry.get() == "1234":  # Simple hardcoded password for demonstration
                password_window.destroy()
                callback()
            else:
                messagebox.showerror("خطا", "رمز عبور اشتباه است.", parent=password_window)
                password_entry.delete(0, tk.END)

        tk.Button(password_window, text="ورود", font=("Arial", 12), command=check_password).pack(pady=10)

    def _update_tactical_display(self, val=None):
        self.pressing_intensity_label.config(text=f"{self.pressing_intensity_var.get()}%")
        self.defensive_line_label.config(text=f"{self.defensive_line_var.get()}%")
        self.attacking_width_label.config(text=f"{self.attacking_width_var.get()}%")

#


class ResultsView:
    def __init__(self, parent, team1_players, team2_players, team1_tactical_settings, team2_tactical_settings, advice_log, final_score, match_stats, on_back, show_placeholder=False, optimization_data=None):
        self.parent = parent
        self.on_back = on_back
        self.optimization_data = optimization_data or {}
        self.team1_players = team1_players
        self.team2_players = team2_players
        self.team1_tactical_settings = team1_tactical_settings
        self.team2_tactical_settings = team2_tactical_settings
        self.advice_log = advice_log
        self.final_score = final_score
        self.match_stats = match_stats
        
        # Initialize advanced reporting system
        self.reporting_system = AdvancedReportingSystem()
        
        self.frame = tk.Frame(parent, bg="#f0f0f0")
        self.frame.pack(fill="both", expand=True)
        
        if show_placeholder:
            self.create_placeholder()
        else:
            self.create_advanced_report()

    def create_advanced_report(self):
        # Generate comprehensive report
        team1_name = "تیم اول"
        team2_name = "تیم دوم"
        
        # Track player performance during simulation
        self.track_simulation_performance()
        
        # Generate comprehensive report
        report = self.reporting_system.generate_comprehensive_report(
            team1_name, team2_name, self.team1_players, self.team2_players,
            self.team1_tactical_settings, self.team2_tactical_settings,
            self.match_stats, self.final_score, self.advice_log
        )
        
        # Main container with scrollbar
        canvas = tk.Canvas(self.frame, bg="#f0f0f0")
        scrollbar = tk.Scrollbar(self.frame, orient="vertical", command=canvas.yview)
        scrollable_frame = tk.Frame(canvas, bg="#f0f0f0")
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # Title
        title_label = tk.Label(
            scrollable_frame,
            text="گزارش پیشرفته تحلیل بازی",
            font=("Arial", 24, "bold"),
            bg="#f0f0f0",
            fg="#333"
        )
        title_label.pack(pady=20)

        # Match Summary Section
        self.create_match_summary_section(scrollable_frame, report['match_summary'])
        
        # Football Field Visualization Section
        self.create_football_field_visualization(scrollable_frame, self.team1_players, self.team2_players, 
                                               self.team1_tactical_settings, self.team2_tactical_settings)
        
        # Statistics Comparison Section
        self.create_statistics_comparison_section(scrollable_frame, report['statistics_comparison'])
        
        # Player Performance Section
        self.create_player_performance_section(scrollable_frame, report['player_performance'])
        
        # Tactical Analysis Section
        self.create_tactical_analysis_section(scrollable_frame, report['tactical_analysis'])
        
        # Formation Analysis Section
        self.create_formation_analysis_section(scrollable_frame, report['formation_analysis'])
        
        # Coaching Recommendations Section
        self.create_coaching_recommendations_section(scrollable_frame, report['coaching_recommendations'])
        
        # Optimization Results Section (if available)
        if self.optimization_data.get('optimization_done'):
            self.create_optimization_results_section(scrollable_frame)
        
        # Back button
        back_button = tk.Button(
            scrollable_frame,
            text="بازگشت",
            font=("Arial", 12, "bold"),
            bg="#dc3545",
            fg="white",
            padx=20,
            pady=10,
            command=self.on_back
        )
        back_button.pack(pady=20)

    def track_simulation_performance(self):
        """Track player performance based on match statistics"""
        # Track goals and assists (simplified tracking)
        team1_goals = self.final_score['team1_goals']
        team2_goals = self.final_score['team2_goals']
        
        # Distribute goals among forwards
        team1_forwards = [p for p in self.team1_players if p['pos'] == 'FWD']
        team2_forwards = [p for p in self.team2_players if p['pos'] == 'FWD']
        
        for i in range(team1_goals):
            if team1_forwards:
                scorer = team1_forwards[i % len(team1_forwards)]
                self.reporting_system.track_player_performance(scorer['name'], 'goals')
                
        for i in range(team2_goals):
            if team2_forwards:
                scorer = team2_forwards[i % len(team2_forwards)]
                self.reporting_system.track_player_performance(scorer['name'], 'goals')
        
        # Track shots and other stats
        team1_shots = self.match_stats['team1']['shots']
        team2_shots = self.match_stats['team2']['shots']
        
        for i in range(team1_shots):
            if team1_forwards:
                shooter = team1_forwards[i % len(team1_forwards)]
                self.reporting_system.track_player_performance(shooter['name'], 'shots')
                
        for i in range(team2_shots):
            if team2_forwards:
                shooter = team2_forwards[i % len(team2_forwards)]
                self.reporting_system.track_player_performance(shooter['name'], 'shots')

    def create_match_summary_section(self, parent, match_summary):
        """Create match summary section with visual elements"""
        summary_frame = tk.LabelFrame(parent, text="خلاصه بازی", font=("Arial", 14, "bold"), 
                                     bg="#f0f0f0", fg="#333", padx=10, pady=10)
        summary_frame.pack(fill="x", pady=10, padx=20)
        
        # Score display with large font
        score_label = tk.Label(summary_frame, text=match_summary['score'], 
                              font=("Arial", 18, "bold"), bg="#f0f0f0", fg="#dc3545")
        score_label.pack(pady=10)
        
        # Other stats
        stats_frame = tk.Frame(summary_frame, bg="#f0f0f0")
        stats_frame.pack(fill="x", pady=5)
        
        tk.Label(stats_frame, text=f"مالکیت توپ: {match_summary['possession']}", 
                font=("Arial", 11), bg="#f0f0f0").pack(anchor="w")
        tk.Label(stats_frame, text=f"شوت‌ها: {match_summary['shots']}", 
                font=("Arial", 11), bg="#f0f0f0").pack(anchor="w")
        tk.Label(stats_frame, text=f"شوت‌های در چارچوب: {match_summary['shots_on_target']}", 
                font=("Arial", 11), bg="#f0f0f0").pack(anchor="w")
        tk.Label(stats_frame, text=f"خطاها: {match_summary['fouls']}", 
                font=("Arial", 11), bg="#f0f0f0").pack(anchor="w")
        tk.Label(stats_frame, text=f"کارت‌ها: {match_summary['cards']}", 
                font=("Arial", 11), bg="#f0f0f0").pack(anchor="w")
        tk.Label(stats_frame, text=f"مصدومیت‌ها: {match_summary['injuries']}", 
                font=("Arial", 11), bg="#f0f0f0").pack(anchor="w")

    def create_statistics_comparison_section(self, parent, stats_comparison):
        """Create statistics comparison section with charts or text-based display"""
        stats_frame = tk.LabelFrame(parent, text="مقایسه آمار", font=("Arial", 14, "bold"), 
                                   bg="#f0f0f0", fg="#333", padx=10, pady=10)
        stats_frame.pack(fill="x", pady=10, padx=20)
        
        if MATPLOTLIB_AVAILABLE:
            # Create matplotlib figure for statistics
            try:
                # Ensure we're in the main thread
                if threading.current_thread() is threading.main_thread():
                    fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(10, 8))
                    fig.patch.set_facecolor('#f0f0f0')
                    
                    # Possession chart
                    possession_data = [stats_comparison['possession']['team1'], stats_comparison['possession']['team2']]
                    ax1.pie(possession_data, labels=['تیم اول', 'تیم دوم'], autopct='%1.1f%%', 
                            colors=['#ff6b6b', '#4ecdc4'])
                    ax1.set_title('مالکیت توپ', fontsize=12, fontweight='bold')
                    
                    # Shots comparison
                    shots_data = [stats_comparison['shots']['team1'], stats_comparison['shots']['team2']]
                    ax2.bar(['تیم اول', 'تیم دوم'], shots_data, color=['#ff6b6b', '#4ecdc4'])
                    ax2.set_title('تعداد شوت‌ها', fontsize=12, fontweight='bold')
                    ax2.set_ylabel('تعداد')
                    
                    # Shots on target comparison
                    shots_on_target_data = [stats_comparison['shots_on_target']['team1'], stats_comparison['shots_on_target']['team2']]
                    ax3.bar(['تیم اول', 'تیم دوم'], shots_on_target_data, color=['#ff6b6b', '#4ecdc4'])
                    ax3.set_title('شوت‌های در چارچوب', fontsize=12, fontweight='bold')
                    ax3.set_ylabel('تعداد')
                    
                    # Cards comparison
                    cards_data = [stats_comparison['cards']['team1']['yellow'] + stats_comparison['cards']['team1']['red'], 
                                 stats_comparison['cards']['team2']['yellow'] + stats_comparison['cards']['team2']['red']]
                    ax4.bar(['تیم اول', 'تیم دوم'], cards_data, color=['#ff6b6b', '#4ecdc4'])
                    ax4.set_title('تعداد کارت‌ها', fontsize=12, fontweight='bold')
                    ax4.set_ylabel('تعداد')
                    
                    plt.tight_layout()
                    
                    # Embed chart in tkinter
                    chart_canvas = FigureCanvasTkAgg(fig, stats_frame)
                    chart_canvas.draw()
                    chart_canvas.get_tk_widget().pack(pady=10)
                else:
                    # If not in main thread, use text-based display
                    self.create_text_based_statistics(stats_frame, stats_comparison)
                    
            except Exception as e:
                print(f"Error creating charts: {e}")
                self.create_text_based_statistics(stats_frame, stats_comparison)
        else:
            # Text-based statistics display
            self.create_text_based_statistics(stats_frame, stats_comparison)
    
    def create_text_based_statistics(self, parent, stats_comparison):
        """Create text-based statistics display when matplotlib is not available"""
        # Possession
        possession_frame = tk.LabelFrame(parent, text="مالکیت توپ", font=("Arial", 12, "bold"), 
                                        bg="#f0f0f0", fg="#333")
        possession_frame.pack(fill="x", pady=5)
        
        possession_text = f"تیم اول: {stats_comparison['possession']['team1']}% | تیم دوم: {stats_comparison['possession']['team2']}%"
        tk.Label(possession_frame, text=possession_text, font=("Arial", 11), bg="#f0f0f0").pack(pady=5)
        
        # Create visual bar representation
        total_possession = stats_comparison['possession']['team1'] + stats_comparison['possession']['team2']
        if total_possession > 0:
            team1_width = int((stats_comparison['possession']['team1'] / total_possession) * 200)
            team2_width = 200 - team1_width
            
            bar_frame = tk.Frame(possession_frame, bg="#f0f0f0")
            bar_frame.pack(pady=5)
            
            team1_bar = tk.Frame(bar_frame, bg="#ff6b6b", width=team1_width, height=20)
            team1_bar.pack(side="left")
            team2_bar = tk.Frame(bar_frame, bg="#4ecdc4", width=team2_width, height=20)
            team2_bar.pack(side="left")
        
        # Shots
        shots_frame = tk.LabelFrame(parent, text="تعداد شوت‌ها", font=("Arial", 12, "bold"), 
                                   bg="#f0f0f0", fg="#333")
        shots_frame.pack(fill="x", pady=5)
        
        shots_text = f"تیم اول: {stats_comparison['shots']['team1']} | تیم دوم: {stats_comparison['shots']['team2']}"
        tk.Label(shots_frame, text=shots_text, font=("Arial", 11), bg="#f0f0f0").pack(pady=5)
        
        # Shots on target
        shots_on_target_frame = tk.LabelFrame(parent, text="شوت‌های در چارچوب", font=("Arial", 12, "bold"), 
                                             bg="#f0f0f0", fg="#333")
        shots_on_target_frame.pack(fill="x", pady=5)
        
        shots_on_target_text = f"تیم اول: {stats_comparison['shots_on_target']['team1']} | تیم دوم: {stats_comparison['shots_on_target']['team2']}"
        tk.Label(shots_on_target_frame, text=shots_on_target_text, font=("Arial", 11), bg="#f0f0f0").pack(pady=5)
        
        # Fouls
        fouls_frame = tk.LabelFrame(parent, text="تعداد خطاها", font=("Arial", 12, "bold"), 
                                   bg="#f0f0f0", fg="#333")
        fouls_frame.pack(fill="x", pady=5)
        
        fouls_text = f"تیم اول: {stats_comparison['fouls']['team1']} | تیم دوم: {stats_comparison['fouls']['team2']}"
        tk.Label(fouls_frame, text=fouls_text, font=("Arial", 11), bg="#f0f0f0").pack(pady=5)
        
        # Cards
        cards_frame = tk.LabelFrame(parent, text="کارت‌ها", font=("Arial", 12, "bold"), 
                                   bg="#f0f0f0", fg="#333")
        cards_frame.pack(fill="x", pady=5)
        
        team1_cards = f"زرد: {stats_comparison['cards']['team1']['yellow']} | قرمز: {stats_comparison['cards']['team1']['red']}"
        team2_cards = f"زرد: {stats_comparison['cards']['team2']['yellow']} | قرمز: {stats_comparison['cards']['team2']['red']}"
        tk.Label(cards_frame, text=f"تیم اول: {team1_cards}", font=("Arial", 11), bg="#f0f0f0").pack(anchor="w", padx=10)
        tk.Label(cards_frame, text=f"تیم دوم: {team2_cards}", font=("Arial", 11), bg="#f0f0f0").pack(anchor="w", padx=10)

    def create_player_performance_section(self, parent, player_performance):
        """Create player performance section"""
        perf_frame = tk.LabelFrame(parent, text="عملکرد بازیکنان", font=("Arial", 14, "bold"), 
                                  bg="#f0f0f0", fg="#333", padx=10, pady=10)
        perf_frame.pack(fill="x", pady=10, padx=20)
        
        # Team 1 players
        team1_frame = tk.LabelFrame(perf_frame, text="تیم اول", font=("Arial", 12, "bold"), 
                                   bg="#f0f0f0", fg="#333")
        team1_frame.pack(fill="x", pady=5)
        
        for player in player_performance['team1'][:5]:  # Top 5 players
            player_text = f"{player['name']} ({player['position']}) - امتیاز: {player['rating']} | گل: {player['goals']} | پاس کلیدی: {player['key_passes']}"
            tk.Label(team1_frame, text=player_text, font=("Arial", 10), bg="#f0f0f0").pack(anchor="w", padx=10)
        
        # Team 2 players
        team2_frame = tk.LabelFrame(perf_frame, text="تیم دوم", font=("Arial", 12, "bold"), 
                                   bg="#f0f0f0", fg="#333")
        team2_frame.pack(fill="x", pady=5)
        
        for player in player_performance['team2'][:5]:  # Top 5 players
            player_text = f"{player['name']} ({player['position']}) - امتیاز: {player['rating']} | گل: {player['goals']} | پاس کلیدی: {player['key_passes']}"
            tk.Label(team2_frame, text=player_text, font=("Arial", 10), bg="#f0f0f0").pack(anchor="w", padx=10)

    def create_tactical_analysis_section(self, parent, tactical_analysis):
        """Create tactical analysis section"""
        tactics_frame = tk.LabelFrame(parent, text="تحلیل تاکتیکی", font=("Arial", 14, "bold"), 
                                     bg="#f0f0f0", fg="#333", padx=10, pady=10)
        tactics_frame.pack(fill="x", pady=10, padx=20)
        
        # Team 1 tactics
        team1_tactics = tactical_analysis['team1']
        team1_frame = tk.LabelFrame(tactics_frame, text=f"تاکتیک‌های {team1_tactics['name']}", 
                                   font=("Arial", 12, "bold"), bg="#f0f0f0", fg="#333")
        team1_frame.pack(fill="x", pady=5)
        
        tk.Label(team1_frame, text=f"آرایش: {team1_tactics['formation']}", 
                font=("Arial", 10), bg="#f0f0f0").pack(anchor="w", padx=10)
        tk.Label(team1_frame, text=f"شدت پرس: {team1_tactics['pressing_intensity']}%", 
                font=("Arial", 10), bg="#f0f0f0").pack(anchor="w", padx=10)
        tk.Label(team1_frame, text=f"ارتفاع خط دفاع: {team1_tactics['defensive_line']}%", 
                font=("Arial", 10), bg="#f0f0f0").pack(anchor="w", padx=10)
        tk.Label(team1_frame, text=f"عرض حمله: {team1_tactics['attacking_width']}%", 
                font=("Arial", 10), bg="#f0f0f0").pack(anchor="w", padx=10)
        tk.Label(team1_frame, text=f"سبک پاس: {team1_tactics['passing_style']}", 
                font=("Arial", 10), bg="#f0f0f0").pack(anchor="w", padx=10)
        
        # Effectiveness ratings
        effectiveness = team1_tactics['effectiveness']
        tk.Label(team1_frame, text=f"کنترل توپ: {effectiveness['possession_control']}/10", 
                font=("Arial", 10), bg="#f0f0f0").pack(anchor="w", padx=10)
        tk.Label(team1_frame, text=f"کارایی حمله: {effectiveness['attacking_efficiency']}/10", 
                font=("Arial", 10), bg="#f0f0f0").pack(anchor="w", padx=10)
        tk.Label(team1_frame, text=f"استحکام دفاع: {effectiveness['defensive_solidity']}/10", 
                font=("Arial", 10), bg="#f0f0f0").pack(anchor="w", padx=10)
        
        # Team 2 tactics
        team2_tactics = tactical_analysis['team2']
        team2_frame = tk.LabelFrame(tactics_frame, text=f"تاکتیک‌های {team2_tactics['name']}", 
                                   font=("Arial", 12, "bold"), bg="#f0f0f0", fg="#333")
        team2_frame.pack(fill="x", pady=5)
        
        tk.Label(team2_frame, text=f"آرایش: {team2_tactics['formation']}", 
                font=("Arial", 10), bg="#f0f0f0").pack(anchor="w", padx=10)
        tk.Label(team2_frame, text=f"شدت پرس: {team2_tactics['pressing_intensity']}%", 
                font=("Arial", 10), bg="#f0f0f0").pack(anchor="w", padx=10)
        tk.Label(team2_frame, text=f"ارتفاع خط دفاع: {team2_tactics['defensive_line']}%", 
                font=("Arial", 10), bg="#f0f0f0").pack(anchor="w", padx=10)
        tk.Label(team2_frame, text=f"عرض حمله: {team2_tactics['attacking_width']}%", 
                font=("Arial", 10), bg="#f0f0f0").pack(anchor="w", padx=10)
        tk.Label(team2_frame, text=f"سبک پاس: {team2_tactics['passing_style']}", 
                font=("Arial", 10), bg="#f0f0f0").pack(anchor="w", padx=10)
        
        # Effectiveness ratings
        effectiveness = team2_tactics['effectiveness']
        tk.Label(team2_frame, text=f"کنترل توپ: {effectiveness['possession_control']}/10", 
                font=("Arial", 10), bg="#f0f0f0").pack(anchor="w", padx=10)
        tk.Label(team2_frame, text=f"کارایی حمله: {effectiveness['attacking_efficiency']}/10", 
                font=("Arial", 10), bg="#f0f0f0").pack(anchor="w", padx=10)
        tk.Label(team2_frame, text=f"استحکام دفاع: {effectiveness['defensive_solidity']}/10", 
                font=("Arial", 10), bg="#f0f0f0").pack(anchor="w", padx=10)

    def create_formation_analysis_section(self, parent, formation_analysis):
        """Create formation analysis section"""
        formation_frame = tk.LabelFrame(parent, text="تحلیل آرایش", font=("Arial", 14, "bold"), 
                                       bg="#f0f0f0", fg="#333", padx=10, pady=10)
        formation_frame.pack(fill="x", pady=10, padx=20)
        
        # Team 1 formation
        team1_formation = formation_analysis['team1']
        team1_frame = tk.LabelFrame(formation_frame, text="تیم اول", font=("Arial", 12, "bold"), 
                                   bg="#f0f0f0", fg="#333")
        team1_frame.pack(fill="x", pady=5)
        
        tk.Label(team1_frame, text=f"آرایش: {team1_formation['formation']}", 
                font=("Arial", 10), bg="#f0f0f0").pack(anchor="w", padx=10)
        
        # Player distribution
        pos_counts = team1_formation['players_by_position']
        tk.Label(team1_frame, text=f"توزیع بازیکنان: دروازه‌بان {pos_counts['GK']} | دفاع {pos_counts['DEF']} | هافبک {pos_counts['MID']} | مهاجم {pos_counts['FWD']}", 
                font=("Arial", 10), bg="#f0f0f0").pack(anchor="w", padx=10)
        
        # Strength distribution
        strength_dist = team1_formation['strength_distribution']
        tk.Label(team1_frame, text=f"میانگین قدرت: دروازه‌بان {strength_dist['GK']['avg']} | دفاع {strength_dist['DEF']['avg']} | هافبک {strength_dist['MID']['avg']} | مهاجم {strength_dist['FWD']['avg']}", 
                font=("Arial", 10), bg="#f0f0f0").pack(anchor="w", padx=10)
        
        # Team 2 formation
        team2_formation = formation_analysis['team2']
        team2_frame = tk.LabelFrame(formation_frame, text="تیم دوم", font=("Arial", 12, "bold"), 
                                   bg="#f0f0f0", fg="#333")
        team2_frame.pack(fill="x", pady=5)
        
        tk.Label(team2_frame, text=f"آرایش: {team2_formation['formation']}", 
                font=("Arial", 10), bg="#f0f0f0").pack(anchor="w", padx=10)
        
        # Player distribution
        pos_counts = team2_formation['players_by_position']
        tk.Label(team2_frame, text=f"توزیع بازیکنان: دروازه‌بان {pos_counts['GK']} | دفاع {pos_counts['DEF']} | هافبک {pos_counts['MID']} | مهاجم {pos_counts['FWD']}", 
                font=("Arial", 10), bg="#f0f0f0").pack(anchor="w", padx=10)
        
        # Strength distribution
        strength_dist = team2_formation['strength_distribution']
        tk.Label(team2_frame, text=f"میانگین قدرت: دروازه‌بان {strength_dist['GK']['avg']} | دفاع {strength_dist['DEF']['avg']} | هافبک {strength_dist['MID']['avg']} | مهاجم {strength_dist['FWD']['avg']}", 
                font=("Arial", 10), bg="#f0f0f0").pack(anchor="w", padx=10)

    def create_coaching_recommendations_section(self, parent, recommendations):
        """Create coaching recommendations section"""
        rec_frame = tk.LabelFrame(parent, text="توصیه‌های مربیگری", font=("Arial", 14, "bold"), 
                                 bg="#f0f0f0", fg="#333", padx=10, pady=10)
        rec_frame.pack(fill="x", pady=10, padx=20)
        
        if recommendations:
            for i, rec in enumerate(recommendations, 1):
                rec_text = f"{i}. {rec}"
                tk.Label(rec_frame, text=rec_text, font=("Arial", 10), bg="#f0f0f0", 
                        wraplength=600, justify="right").pack(anchor="w", padx=10, pady=2)
        else:
            tk.Label(rec_frame, text="توصیه خاصی برای نمایش وجود ندارد.", 
                    font=("Arial", 10), bg="#f0f0f0").pack(anchor="w", padx=10)

    def create_optimization_results_section(self, parent):
        """Create optimization results section"""
        opt_frame = tk.LabelFrame(parent, text="نتایج بهینه‌سازی", font=("Arial", 14, "bold"), 
                                 bg="#f0f0f0", fg="#333", padx=10, pady=10)
        opt_frame.pack(fill="x", pady=10, padx=20)
        
        data = self.optimization_data
        
        # Show original vs optimized comparison
        if 'original_score' in data and 'final_score' in data:
            orig = data['original_score']
            final = data['final_score']
            tk.Label(opt_frame, text=f"نتیجه قبل از بهینه‌سازی: {orig['team1_goals']} - {orig['team2_goals']}", 
                    font=("Arial", 11), bg="#f0f0f0").pack(anchor="w", padx=10)
            tk.Label(opt_frame, text=f"نتیجه بعد از بهینه‌سازی: {final['team1_goals']} - {final['team2_goals']}", 
                    font=("Arial", 11, "bold"), bg="#f0f0f0").pack(anchor="w", padx=10)
        
        # Show optimized lineup
        if 'best_lineup' in data:
            lineup_frame = tk.LabelFrame(opt_frame, text="بهترین ترکیب پیشنهادی (GA)", 
                                       font=("Arial", 12, "bold"), bg="#f0f0f0", fg="#333")
            lineup_frame.pack(fill="x", pady=5)
            for player in data['best_lineup']:
                info = f"{player.get('name', '')} ({player.get('pos', '')}) - سن: {player.get('age', '')}"
                tk.Label(lineup_frame, text=info, font=("Arial", 10), bg="#f0f0f0").pack(anchor="w", padx=10)
        
        # Show optimized tactics
        if 'best_tactics' in data:
            tactics_frame = tk.LabelFrame(opt_frame, text="بهترین تاکتیک پیشنهادی (PSO)", 
                                        font=("Arial", 12, "bold"), bg="#f0f0f0", fg="#333")
            tactics_frame.pack(fill="x", pady=5)
            persian_labels = {
                'pressing_intensity': 'شدت پرس',
                'defensive_line_height': 'ارتفاع خط دفاع',
                'attacking_width': 'عرض حمله',
                'counter_attack_preference': 'تمرکز بر ضدحمله',
                'offside_trap': 'تله آفساید',
                'passing_style': 'سبک پاس',
                'attacking_flanks': 'فلنک حمله',
                'defensive_pressure': 'فشار دفاعی',
                'formation': 'آرایش',
            }
            for k, v in data['best_tactics'].items():
                label = persian_labels.get(k, k)
                tk.Label(tactics_frame, text=f"{label}: {v}", font=("Arial", 10), bg="#f0f0f0").pack(anchor="w", padx=10)

    def create_placeholder(self):
        label = tk.Label(
            self.frame,
            text="برای مشاهده نتیجه، ابتدا بهینه‌سازی کامل را انجام دهید.",
            font=("Arial", 18, "bold"),
            bg="#f0f0f0",
            fg="#dc3545"
        )
        label.pack(pady=100)
        back_button = tk.Button(
            self.frame,
            text="بازگشت",
            font=("Arial", 12, "bold"),
            bg="#dc3545",
            fg="white",
            padx=20,
            pady=10,
            command=self.on_back
        )
        back_button.pack(pady=20)

    def display_results(self):
        self.advice_text.config(state="normal")
        self.advice_text.delete(1.0, tk.END)
        if self.advice_log:
            for entry in self.advice_log:
                if not isinstance(entry, str):
                    print(f"ERROR: Non-string entry found in advice_log: {type(entry)} - {entry}")
                    entry = str(entry)
                self.advice_text.insert(tk.END, entry + "\n")
        else:
            self.advice_text.insert(tk.END, "توصیه تاکتیکی در دسترس نیست.")
        self.advice_text.config(state="disabled")

    def create_football_field_visualization(self, parent, team1_players, team2_players, team1_tactics, team2_tactics):
        """Create a football field visualization showing player positions and formations"""
        try:
            # Create main frame for field visualization
            field_frame = tk.LabelFrame(parent, text="🏟️ نقشه زمین فوتبال و آرایش تیم‌ها", 
                                      font=("Arial", 14, "bold"), bg="#f8f9fa")
            field_frame.pack(fill="x", padx=10, pady=10)
            
            # Create canvas for football field
            canvas_width = 800
            canvas_height = 500
            canvas = tk.Canvas(field_frame, width=canvas_width, height=canvas_height, 
                             bg="#2d5a27", relief="raised", bd=2)
            canvas.pack(pady=10)
            
            # Draw football field
            self.draw_football_field(canvas, canvas_width, canvas_height)
            
            # Get formations
            team1_formation = team1_tactics.get('formation', '4-4-2')
            team2_formation = team2_tactics.get('formation', '4-4-2')
            
            # Get selected players (best 11 for each team)
            team1_selected, _ = select_best_players(team1_players, team1_formation)
            team2_selected, _ = select_best_players(team2_players, team2_formation)
            
            # Draw team formations
            self.draw_team_formation(canvas, team1_selected, team1_formation, "left", "#ff6b6b", "تیم اول")
            self.draw_team_formation(canvas, team2_selected, team2_formation, "right", "#4ecdc4", "تیم دوم")
            
            # Add legend
            self.add_field_legend(field_frame)
            
        except Exception as e:
            print(f"Error creating football field visualization: {e}")
            # Fallback to text-based formation display
            self.create_text_based_formation_display(parent, team1_players, team2_players, team1_tactics, team2_tactics)
    
    def draw_football_field(self, canvas, width, height):
        """Draw a more detailed and visually appealing football field."""
        # Use a more appealing green color for the pitch
        pitch_color = "#60A960" # A nice lawn green
        line_color = "#FFFFFF"
        
        # Field dimensions with a border
        x_offset = 20
        y_offset = 20
        field_width = width - (2 * x_offset)
        field_height = height - (2 * y_offset)
        center_x = width // 2
        center_y = height // 2

        # Draw the main pitch rectangle
        canvas.create_rectangle(x_offset, y_offset, x_offset + field_width, y_offset + field_height,
                                fill=pitch_color, outline=line_color, width=2)
        
        # Center line
        canvas.create_line(center_x, y_offset, center_x, y_offset + field_height, fill=line_color, width=2)
        
        # Center circle
        center_circle_radius = int(field_height * 0.15)
        canvas.create_oval(center_x - center_circle_radius, center_y - center_circle_radius,
                            center_x + center_circle_radius, center_y + center_circle_radius,
                            outline=line_color, width=2)
        
        # Center spot
        canvas.create_oval(center_x - 3, center_y - 3, center_x + 3, center_y + 3, fill=line_color, outline="")

        # --- Penalty Areas (Proportional to a real field) ---
        # A standard penalty area is 44 yards wide and 18 yards deep.
        # Field width is ~110 yards, height is ~70 yards.
        penalty_area_width = int(field_width * 0.16) # 18 / 110
        penalty_area_height = int(field_height * 0.6) # 44 / 70

        # Left penalty area
        canvas.create_rectangle(x_offset, center_y - penalty_area_height // 2,
                                x_offset + penalty_area_width, center_y + penalty_area_height // 2,
                                outline=line_color, width=2)
        
        # Right penalty area
        canvas.create_rectangle(width - x_offset - penalty_area_width, center_y - penalty_area_height // 2,
                                width - x_offset, center_y + penalty_area_height // 2,
                                outline=line_color, width=2)

        # --- Goal Areas (6-yard box) ---
        goal_area_width = int(field_width * 0.055) # 6 / 110
        goal_area_height = int(field_height * 0.27) # 20 / 70

        # Left goal area
        canvas.create_rectangle(x_offset, center_y - goal_area_height // 2,
                                x_offset + goal_area_width, center_y + goal_area_height // 2,
                                outline=line_color, width=2)
        
        # Right goal area
        canvas.create_rectangle(width - x_offset - goal_area_width, center_y - goal_area_height // 2,
                                width - x_offset, center_y + goal_area_height // 2,
                                outline=line_color, width=2)
                                
        # --- Penalty Spots & Arcs ---
        penalty_spot_dist = int(field_width * 0.1) # 12 yards from goal line
        arc_radius = int(field_height * 0.13)

        # Left penalty spot and arc
        left_spot_x = x_offset + penalty_spot_dist
        canvas.create_oval(left_spot_x - 2, center_y - 2, left_spot_x + 2, center_y + 2, fill=line_color, outline="")
        canvas.create_arc(left_spot_x - arc_radius, center_y - arc_radius,
                            left_spot_x + arc_radius, center_y + arc_radius,
                            start=310, extent=100, style=tk.ARC, outline=line_color, width=2)

        # Right penalty spot and arc
        right_spot_x = width - x_offset - penalty_spot_dist
        canvas.create_oval(right_spot_x - 2, center_y - 2, right_spot_x + 2, center_y + 2, fill=line_color, outline="")
        canvas.create_arc(right_spot_x - arc_radius, center_y - arc_radius,
                            right_spot_x + arc_radius, center_y + arc_radius,
                            start=130, extent=100, style=tk.ARC, outline=line_color, width=2)

        # --- Corner Arcs ---
        corner_radius = 10
        canvas.create_arc(x_offset - corner_radius, y_offset - corner_radius, x_offset + corner_radius, y_offset + corner_radius, start=0, extent=90, style=tk.ARC, outline=line_color, width=2)
        canvas.create_arc(width - x_offset - corner_radius, y_offset - corner_radius, width - x_offset + corner_radius, y_offset + corner_radius, start=90, extent=90, style=tk.ARC, outline=line_color, width=2)
        canvas.create_arc(x_offset - corner_radius, height - y_offset - corner_radius, x_offset + corner_radius, height - y_offset + corner_radius, start=270, extent=90, style=tk.ARC, outline=line_color, width=2)
        canvas.create_arc(width - x_offset - corner_radius, height - y_offset - corner_radius, width - x_offset + corner_radius, height - y_offset + corner_radius, start=180, extent=90, style=tk.ARC, outline=line_color, width=2)
        
        # --- Goals ---
        goal_height = int(field_height * 0.15)
        goal_depth = 10
        # Left Goal
        canvas.create_rectangle(x_offset - goal_depth, center_y - goal_height // 2,
                                x_offset, center_y + goal_height // 2,
                                outline="#AAAAAA", fill="#FFFFFF", width=2)
        # Right Goal
        canvas.create_rectangle(width - x_offset, center_y - goal_height // 2,
                                width - x_offset + goal_depth, center_y + goal_height // 2,
                                outline="#AAAAAA", fill="#FFFFFF", width=2)

    def draw_team_formation(self, canvas, players, formation, side, color, team_name):
        """Draw team formation with robust, non-overlapping assignment of the best 11 players."""
        field_width = 760
        field_height = 460
        x_offset = 20
        y_offset = 20

        # Formation map: coordinates as percent of field (x, y)
        formation_map = {
            "4-3-3": {
                'GK': [(0.05, 0.5)],
                'DEF': [(0.2, 0.15), (0.2, 0.32), (0.2, 0.5), (0.2, 0.68)],
                'MID': [(0.45, 0.22), (0.45, 0.5), (0.45, 0.78)],
                'FWD': [(0.7, 0.18), (0.75, 0.5), (0.7, 0.82)]
            },
            "4-4-2": {
                'GK': [(0.05, 0.5)],
                'DEF': [(0.2, 0.15), (0.2, 0.32), (0.2, 0.68), (0.2, 0.85)],
                'MID': [(0.45, 0.18), (0.45, 0.36), (0.45, 0.64), (0.45, 0.82)],
                'FWD': [(0.7, 0.35), (0.7, 0.65)]
            },
            "3-5-2": {
                'GK': [(0.05, 0.5)],
                'DEF': [(0.2, 0.25), (0.2, 0.5), (0.2, 0.75)],
                'MID': [(0.45, 0.13), (0.45, 0.29), (0.45, 0.5), (0.45, 0.71), (0.45, 0.87)],
                'FWD': [(0.7, 0.35), (0.7, 0.65)]
            },
            "4-2-3-1": {
                'GK': [(0.05, 0.5)],
                'DEF': [(0.2, 0.15), (0.2, 0.32), (0.2, 0.68), (0.2, 0.85)],
                'MID': [(0.35, 0.35), (0.35, 0.65), (0.55, 0.2), (0.55, 0.5), (0.55, 0.8)],
                'FWD': [(0.75, 0.5)]
            },
            "5-3-2": {
                'GK': [(0.05, 0.5)],
                'DEF': [(0.15, 0.12), (0.15, 0.28), (0.15, 0.5), (0.15, 0.72), (0.15, 0.88)],
                'MID': [(0.4, 0.3), (0.4, 0.5), (0.4, 0.7)],
                'FWD': [(0.7, 0.4), (0.7, 0.6)]
            },
            "4-1-4-1": {
                'GK': [(0.05, 0.5)],
                'DEF': [(0.2, 0.15), (0.2, 0.32), (0.2, 0.68), (0.2, 0.85)],
                'MID': [(0.35, 0.5)],
                'MID2': [(0.5, 0.18), (0.5, 0.36), (0.5, 0.64), (0.5, 0.82)],
                'FWD': [(0.75, 0.5)]
            },
            "3-4-3": {
                'GK': [(0.05, 0.5)],
                'DEF': [(0.2, 0.25), (0.2, 0.5), (0.2, 0.75)],
                'MID': [(0.45, 0.18), (0.45, 0.36), (0.45, 0.64), (0.45, 0.82)],
                'FWD': [(0.7, 0.18), (0.75, 0.5), (0.7, 0.82)]
            },
            "4-3-2-1": {
                'GK': [(0.05, 0.5)],
                'DEF': [(0.2, 0.15), (0.2, 0.32), (0.2, 0.5), (0.2, 0.68)],
                'MID': [(0.45, 0.22), (0.45, 0.5), (0.45, 0.78)],
                'FWD': [(0.65, 0.4), (0.65, 0.6)],
                'FWD2': [(0.8, 0.5)]
            }
        }
        # Robust fallback for undefined formations
        if formation not in formation_map:
            print(f"Warning: Formation {formation} not defined in formation_map. Using 4-4-2 as fallback.")
            formation = "4-4-2"
        positions = formation_map[formation]

        # Sort all players by overall rating (descending)
        sorted_players = sorted(players, key=lambda p: p.get('overall', 0), reverse=True)
        assigned = set()
        player_draw_list = []

        # Assign GK
        gk_candidates = [p for p in sorted_players if p.get('pos') == 'GK']
        if gk_candidates:
            gk = gk_candidates[0]
        else:
            gk = sorted_players[0]
        assigned.add(gk['name'])
        player_draw_list.append((gk, positions['GK'][0]))

        # Helper to assign a line (DEF, MID, FWD, etc.)
        def assign_line(role, coords):
            candidates = [p for p in sorted_players if p.get('pos') == role and p['name'] not in assigned]
            i = 0
            for pos in coords:
                if i < len(candidates):
                    player = candidates[i]
                else:
                    fallback = next((p for p in sorted_players if p['name'] not in assigned), None)
                    if fallback:
                        player = fallback
                    else:
                        break
                assigned.add(player['name'])
                player_draw_list.append((player, pos))
                i += 1

        # Assign all lines present in the formation (robust for future roles)
        for role in positions:
            if role != 'GK':
                assign_line(role, positions[role])

        # Draw all assigned players
        label_position = "below" if side == "left" else "above"
        for player, pos_coords in player_draw_list:
            if side == "left":
                final_x = x_offset + (pos_coords[0] * field_width)
            else:
                final_x = x_offset + ((1 - pos_coords[0]) * field_width)
            final_y = y_offset + (pos_coords[1] * field_height)
            self.draw_player(canvas, player, final_x, final_y, color, team_name, label_position=label_position)

    def get_player_positions_for_formation(self, players, formation, formation_map):
        if formation not in formation_map:
            formation = "4-4-2"
        positions = formation_map[formation]
        # Sort players by position
        gks = sorted([p for p in players if p.get('pos') == 'GK'], key=lambda x: x.get('overall', 0), reverse=True)
        defs = sorted([p for p in players if p.get('pos') == 'DEF'], key=lambda x: x.get('overall', 0), reverse=True)
        mids = sorted([p for p in players if p.get('pos') == 'MID'], key=lambda x: x.get('overall', 0), reverse=True)
        fwds = sorted([p for p in players if p.get('pos') == 'FWD'], key=lambda x: x.get('overall', 0), reverse=True)
        used_names = set()
        player_map = {}
        def assign_players(player_list, position_coords):
            for i, pos in enumerate(position_coords):
                # Fallback: if not enough players for this position, use next best from all players
                if i < len(player_list):
                    player = player_list[i]
                else:
                    # Find next best unused player from all players
                    fallback = next((p for p in players if p['name'] not in used_names), None)
                    if fallback:
                        player = fallback
                    else:
                        break
                player_map[player['name']] = pos
                used_names.add(player['name'])
        assign_players(gks, positions.get('GK', []))
        assign_players(defs, positions.get('DEF', []))
        assign_players(mids, positions.get('MID', []))
        assign_players(fwds, positions.get('FWD', []))
        return player_map

    def calculate_line_positions(self, num_players, field_height, y_offset):
        """Calculate Y positions for players in a line"""
        if num_players <= 1:
            return [y_offset + field_height // 2]
        
        # Distribute players evenly across the field height
        spacing = field_height // (num_players + 1)
        positions = []
        for i in range(num_players):
            y_pos = y_offset + spacing * (i + 1)
            positions.append(y_pos)
        return positions
    
    def draw_player(self, canvas, player, x, y, color, team_name, label_position="below"):
        """Draw a player on the field with number and name above or below the circle."""
        player_radius = 15

        # Player circle
        canvas.create_oval(x - player_radius, y - player_radius,
                           x + player_radius, y + player_radius,
                           fill=color, outline="white", width=2)

        # Player number and name (above or below the circle)
        player_number = player.get('number', '?')
        player_name = player.get('name', 'Unknown')
        short_name = player_name[:8] + "..." if len(player_name) > 8 else player_name
        display_text = f"{player_number} - {short_name}"
        if label_position == "above":
            text_y = y - player_radius - 12
        else:
            text_y = y + player_radius + 10
        canvas.create_text(x, text_y, text=display_text,
                          fill="white", font=("Arial", 8, "bold"))

        # Position indicator
        position = player.get('pos', '?')
        position_colors = {
            'GK': '#ff4757',  # Red for goalkeeper
            'DEF': '#2ed573',  # Green for defenders
            'MID': '#ffa502',  # Orange for midfielders
            'FWD': '#ff3838'   # Red for forwards
        }
        pos_color = position_colors.get(position, '#ffffff')
        canvas.create_oval(x - 5, y - 5, x + 5, y + 5,
                          fill=pos_color, outline="white", width=1)
    
    def add_field_legend(self, parent):
        """Add legend explaining the field visualization"""
        legend_frame = tk.Frame(parent, bg="#f8f9fa")
        legend_frame.pack(fill="x", padx=10, pady=5)
        
        # Formation info
        formation_info = tk.Label(legend_frame, text="رنگ‌ها: قرمز = دروازه‌بان | سبز = مدافع | نارنجی = هافبک | قرمز تیره = مهاجم",
                                font=("Arial", 10), bg="#f8f9fa", fg="#2c3e50")
        formation_info.pack()
        
        # Team colors
        team_colors = tk.Label(legend_frame, text="تیم اول: قرمز روشن | تیم دوم: آبی روشن",
                              font=("Arial", 10), bg="#f8f9fa", fg="#2c3e50")
        team_colors.pack()
    
    def create_text_based_formation_display(self, parent, team1_players, team2_players, team1_tactics, team2_tactics):
        """Fallback text-based formation display if visualization fails"""
        formation_frame = tk.LabelFrame(parent, text="📋 آرایش تیم‌ها (نمایش متنی)", 
                                      font=("Arial", 12, "bold"))
        formation_frame.pack(fill="x", padx=10, pady=10)
        
        # Team 1 formation
        team1_formation = team1_tactics.get('formation', '4-4-2')
        team1_selected, _ = select_best_players(team1_players, team1_formation)
        
        team1_label = tk.Label(formation_frame, text=f"تیم اول - آرایش {team1_formation}:", 
                              font=("Arial", 11, "bold"), fg="#e74c3c")
        team1_label.pack(anchor="w", padx=10, pady=5)
        
        for player in team1_selected:
            player_text = f"  {player['name']} ({player['pos']}) - شماره {player.get('number', '?')}"
            player_label = tk.Label(formation_frame, text=player_text, font=("Arial", 10))
            player_label.pack(anchor="w", padx=20)
        
        # Team 2 formation
        team2_formation = team2_tactics.get('formation', '4-4-2')
        team2_selected, _ = select_best_players(team2_players, team2_formation)
        
        team2_label = tk.Label(formation_frame, text=f"تیم دوم - آرایش {team2_formation}:", 
                              font=("Arial", 11, "bold"), fg="#3498db")
        team2_label.pack(anchor="w", padx=10, pady=5)
        
        for player in team2_selected:
            player_text = f"  {player['name']} ({player['pos']}) - شماره {player.get('number', '?')}"
            player_label = tk.Label(formation_frame, text=player_text, font=("Arial", 10))
            player_label.pack(anchor="w", padx=20)

#


class FootballApp:
    def __init__(self, root):
        self.root = root
        self.root.title("شبیه‌ساز هوشمند فوتبال")
        self.optimization_done = False  # Track if optimization has been performed

        self.team1_players = []
        self.team2_players = []
        self.team1_selected_players = []
        self.team2_selected_players = []
        self.team1_tactical_settings = {}
        self.team2_tactical_settings = {}
        self.team1_match_prep_settings = {}
        self.team2_match_prep_settings = {}

        self.create_main_frames()
        self.show_team1_input()

    def create_main_frames(self):
        # Main window frames
        self.header_frame = tk.Frame(self.root, bg="#222", pady=10)
        self.header_frame.pack(fill="x")

        tk.Label(self.header_frame, text="شبیه ساز هوشمند فوتبال", font=("Arial", 18, "bold"), fg="white", bg="#222").pack(pady=5)

        self.main_content_frame = tk.Frame(self.root, bg="#f0f0f0")
        self.main_content_frame.pack(fill="both", expand=True, pady=10)

    def show_team1_input(self):
        self.team1_view = TeamInputView(
            self.main_content_frame,
            "تیم اول",
            "#e3f2fd",
            self.on_team1_complete
        )

    def on_team1_complete(self, players, tactical_settings, match_prep_settings):
        self.team1_players = players
        self.team1_view.main_frame.pack_forget()
        self.team2_players = None # Reset team2_players when returning to team1 input
        # Determine formation based on intelligent choice for Team 1
        chosen_formation = intelligent_formation_choice(self.team1_players)
        # Ensure tactical_settings is a dictionary before adding 'formation'
        if not isinstance(tactical_settings, dict):
            print(f"ERROR: tactical_settings is not a dict in on_team1_complete. Type: {type(tactical_settings)}")
            tactical_settings = {} # Reinitialize as empty dict to prevent further errors
        tactical_settings['formation'] = chosen_formation # Add formation to tactical settings
        self.team1_tactical_settings = tactical_settings
        self.team1_match_prep_settings = match_prep_settings
        # Removed automatic GA call here
        # self.find_best_lineup_ga()
        self.show_team2_input()

    def show_team2_input(self):
        self.team2_view = TeamInputView(
            self.main_content_frame,
            "تیم دوم",
            "#fce4ec",
            self.on_team2_complete
        )
        # Only add back button to button_frame, remove GA and PSO buttons
        back_button = tk.Button(
            self.team2_view.button_frame,
            text="بازگشت",
            font=("Arial", 12, "bold"),
            bg="#dc3545",
            fg="white",
            padx=20,
            pady=10,
            command=self.back_to_team1
        )
        back_button.pack(side="left", padx=10)

    def back_to_team1(self):
        # Reset optimization state when going back to team input
        self.optimization_done = False
        if hasattr(self, 'team1_optimized_lineup'):
            delattr(self, 'team1_optimized_lineup')
        if hasattr(self, 'team1_optimized_tactics'):
            delattr(self, 'team1_optimized_tactics')
        if hasattr(self, 'original_score'):
            delattr(self, 'original_score')
        if hasattr(self, 'final_score'):
            delattr(self, 'final_score')
        if hasattr(self, 'advice_log'):
            delattr(self, 'advice_log')
        if hasattr(self, 'match_stats'):
            delattr(self, 'match_stats')
        
        # Hide the results view first
        if hasattr(self, 'results_view'):
            self.results_view.frame.pack_forget()
        # Hide team 2 view if it exists
        if hasattr(self, 'team2_view'):
            self.team2_view.main_frame.pack_forget()
        # Show team 1 input
        self.show_team1_input()

    def on_team2_complete(self, players, tactical_settings, match_prep_settings):
        self.team2_players = players
        self.team2_view.main_frame.pack_forget()
        # Determine formation based on intelligent choice for Team 2
        chosen_formation = intelligent_formation_choice(self.team2_players)
        # Ensure tactical_settings is a dictionary before adding 'formation'
        if not isinstance(tactical_settings, dict):
            print(f"ERROR: tactical_settings is not a dict in on_team2_complete. Type: {type(tactical_settings)}")
            tactical_settings = {} # Reinitialize as empty dict to prevent further errors
        tactical_settings['formation'] = chosen_formation # Add formation to tactical settings
        self.team2_tactical_settings = tactical_settings
        self.team2_match_prep_settings = match_prep_settings
        # Removed automatic PSO call here
        # self.find_best_tactics_pso()
        # Removed automatic results display here
        # print("[DEBUG] Calling show_results from on_team2_complete.")
        # self.show_results()
        # After team 2 input, only show optimization button (handled elsewhere)
        # --- ADDED: Show placeholder results view and optimization button ---
        self.results_view = ResultsView(
            self.main_content_frame,
            self.team1_players,
            self.team2_players,
            self.team1_tactical_settings,
            self.team2_tactical_settings,
            None,  # advice_log
            None,  # final_score
            None,  # match_stats
            self.back_to_team2,
            show_placeholder=True,
            optimization_data=None
        )
        self.add_optimization_buttons()

    def prepare_selected_teams(self):
        # Always select best 11 for both teams before any optimization/simulation
        self.team1_selected_players, _ = select_best_players(self.team1_players, self.team1_tactical_settings['formation'])
        self.team2_selected_players, _ = select_best_players(self.team2_players, self.team2_tactical_settings['formation'])
        # Validate and update
        self.team1_selected_players = validate_team_players(self.team1_selected_players)
        self.team2_selected_players = validate_team_players(self.team2_selected_players)

    def show_results(self):
        """Show the results view with optimization data if available"""
        try:
            if not self.optimization_done:
                self.prepare_selected_teams()
                if len(self.team1_selected_players) < 11 or len(self.team2_selected_players) < 11:
                    messagebox.showerror("خطا", "هر دو تیم باید حداقل ۱۱ بازیکن معتبر داشته باشند.")
                    return
            # If optimization is not done, simulate the match first
            if not self.optimization_done:
                # Use current selected players and tactics for initial simulation
                self.team1_selected_players, _ = select_best_players(self.team1_players, self.team1_tactical_settings['formation'])
                print(f"[DEBUG] After select_best_players (team1): {len(self.team1_selected_players)} players: {[p['name'] for p in self.team1_selected_players]}")
                self.team2_selected_players, _ = select_best_players(self.team2_players, self.team2_tactical_settings['formation'])
                print(f"[DEBUG] After select_best_players (team2): {len(self.team2_selected_players)} players: {[p['name'] for p in self.team2_selected_players]}")
                
                # Validate teams
                self.team1_selected_players = validate_team_players(self.team1_selected_players)
                print(f"[DEBUG] After validate_team_players (team1): {len(self.team1_selected_players)} players: {[p['name'] for p in self.team1_selected_players]}")
                self.team2_selected_players = validate_team_players(self.team2_selected_players)
                print(f"[DEBUG] After validate_team_players (team2): {len(self.team2_selected_players)} players: {[p['name'] for p in self.team2_selected_players]}")
                
                if len(self.team1_selected_players) < 11 or len(self.team2_selected_players) < 11:
                    print(f"[ERROR] Not enough valid players: team1={len(self.team1_selected_players)}, team2={len(self.team2_selected_players)}")
                    messagebox.showerror("خطا", "هر دو تیم باید حداقل ۱۱ بازیکن معتبر داشته باشند.")
                    return
                
                # Simulate the match
                team1_goals = 0
                team2_goals = 0
                final_score_team1, final_score_team2, advice_log, match_stats, reporting_system = simulate_match(
                    self.team1_selected_players,
                    self.team2_selected_players,
                    self.team1_tactical_settings,
                    self.team2_tactical_settings,
                    self.team1_match_prep_settings,
                    self.team2_match_prep_settings
                )
                
                # Store results
                self.final_score = {
                    'team1_goals': final_score_team1,
                    'team2_goals': final_score_team2
                }
                # Filter out error messages from advice_log
                filtered_advice_log = [advice for advice in advice_log if not advice.startswith('خطا:')]
                if not filtered_advice_log and any(advice.startswith('خطا:') for advice in advice_log):
                    # If only error, show nothing or a friendly message
                    filtered_advice_log = []
                self.advice_log = filtered_advice_log
                self.match_stats = match_stats
            
            # Prepare optimization data
            optimization_data = {}
            if hasattr(self, 'optimization_done') and self.optimization_done:
                optimization_data['optimization_done'] = True
                
                # Add original vs final score comparison
                if hasattr(self, 'original_score') and hasattr(self, 'final_score'):
                    optimization_data['original_score'] = self.original_score
                    optimization_data['final_score'] = self.final_score
                
                # Add GA optimization results
                if hasattr(self, 'team1_optimized_lineup') and self.team1_optimized_lineup:
                    optimization_data['team1_optimized_lineup'] = self.team1_optimized_lineup
                
                # Add PSO optimization results
                if hasattr(self, 'team1_optimized_tactics') and self.team1_optimized_tactics:
                    optimization_data['team1_optimized_tactics'] = self.team1_optimized_tactics
            
            # Create results view with optimization data
            self.results_view = ResultsView(
                self.main_content_frame,
                self.team1_selected_players,
                self.team2_selected_players,
                self.team1_tactical_settings,
                self.team2_tactical_settings,
                self.advice_log,
                self.final_score,
                self.match_stats,
                self.back_to_team2,
                show_placeholder=False,
                optimization_data=optimization_data
            )
            
            # Add optimization button if not done yet
            if not self.optimization_done:
                self.add_optimization_buttons()
                
        except Exception as e:
            print(f"Error showing results: {e}")
            messagebox.showerror("خطا", f"خطا در نمایش نتایج: {e}")

    def back_to_team2(self):
        # Reset optimization state when going back to team 2 input
        self.optimization_done = False
        if hasattr(self, 'team1_optimized_lineup'):
            delattr(self, 'team1_optimized_lineup')
        if hasattr(self, 'team1_optimized_tactics'):
            delattr(self, 'team1_optimized_tactics')
        if hasattr(self, 'original_score'):
            delattr(self, 'original_score')
        if hasattr(self, 'final_score'):
            delattr(self, 'final_score')
        if hasattr(self, 'advice_log'):
            delattr(self, 'advice_log')
        if hasattr(self, 'match_stats'):
            delattr(self, 'match_stats')
            
        self.results_view.frame.pack_forget()
        self.show_team2_input()

    def find_best_lineup_ga(self):
        self.prepare_selected_teams()
        if len(self.team1_selected_players) < 11 or len(self.team2_selected_players) < 11:
            messagebox.showwarning("خطا", "برای بهینه‌سازی ترکیب، هر دو تیم باید حداقل ۱۱ بازیکن معتبر داشته باشند.")
            return
        if not self.team1_players or len(self.team1_players) < 11:
            messagebox.showwarning("خطا", "لطفاً حداقل ۱۱ بازیکن برای تیم اول وارد کنید.")
            return
        fixed_team1_tactics = {
            'formation': intelligent_formation_choice(self.team1_players),
            'pressing_intensity': 50,
            'defensive_line_height': 50,
            'attacking_width': 50,
            'counter_attack': False,
            'passing_style': 'متعادل',
            'attacking_flanks': 'هر دو',
            'defensive_pressure': 'عقب‌نشینی',
            'offside_trap': False
        }
        def ensure_prep_settings(settings):
            if not isinstance(settings, dict):
                settings = {}
            if 'training_regime' not in settings:
                settings['training_regime'] = 'متعادل'
            if 'training_duration' not in settings:
                settings['training_duration'] = 'متوسط'
            return settings
        fixed_team1_match_prep = ensure_prep_settings(self.team1_match_prep_settings)
        if not self.team2_match_prep_settings:
            fixed_team2_match_prep = {'training_regime': 'متعادل', 'training_duration': 'متوسط'}
        else:
            fixed_team2_match_prep = ensure_prep_settings(self.team2_match_prep_settings)
        if not self.team2_players or len(self.team2_players) < 11:
            dummy_opponent_players = []
            for i in range(1, 12):
                pos = random.choice(['DEF', 'MID', 'FWD'])
                dummy_opponent_players.append(make_dummy_player(f'Dummy Opponent {i}', pos))
            for p in dummy_opponent_players:
                p['score'] = get_player_overall_score(p)
            opponent_for_ga = dummy_opponent_players
        else:
            self.team2_players = validate_team_players(self.team2_players)
            opponent_for_ga = self.team2_players

        fixed_team2_tactics = {
            'formation': intelligent_formation_choice(opponent_for_ga),
            'pressing_intensity': 50,
            'defensive_line_height': 50,
            'attacking_width': 50,
            'counter_attack': False,
            'passing_style': 'متعادل',
            'attacking_flanks': 'هر دو',
            'defensive_pressure': 'عقب‌نشینی',
            'offside_trap': False
        }
        def ensure_prep_settings(settings):
            if not isinstance(settings, dict):
                settings = {}
            if 'training_regime' not in settings:
                settings['training_regime'] = 'متعادل'
            if 'training_duration' not in settings:
                settings['training_duration'] = 'متوسط'
            return settings
        fixed_team1_match_prep = ensure_prep_settings(self.team1_match_prep_settings)
        if not self.team2_match_prep_settings:
            fixed_team2_match_prep = {'training_regime': 'متعادل', 'training_duration': 'متوسط'}
        else:
            fixed_team2_match_prep = ensure_prep_settings(self.team2_match_prep_settings)
        if not self.team2_players or len(self.team2_players) < 11:
            dummy_opponent_players = []
            for i in range(1, 12):
                pos = random.choice(['DEF', 'MID', 'FWD'])
                dummy_opponent_players.append(make_dummy_player(f'Dummy Opponent {i}', pos))
            for p in dummy_opponent_players:
                p['score'] = get_player_overall_score(p)
            opponent_for_ga = dummy_opponent_players
        else:
            self.team2_players = validate_team_players(self.team2_players)
            opponent_for_ga = self.team2_players

        fixed_team2_tactics = {
            'formation': intelligent_formation_choice(opponent_for_ga),
            'pressing_intensity': 50,
            'defensive_line_height': 50,
            'attacking_width': 50,
            'counter_attack': False,
            'passing_style': 'متعادل',
            'attacking_flanks': 'هر دو',
            'defensive_pressure': 'عقب‌نشینی',
            'offside_trap': False
        }
        fixed_team2_match_prep = {
            'training_intensity': 70,
            'team_chemistry': 75,
            'player_morale': 80
        }

        # messagebox.showinfo("شروع بهینه سازی", "در حال یافتن بهترین ترکیب با الگوریتم ژنتیک. لطفاً منتظر بمانید...")
        
        try:
            best_lineup_indices = run_ga(
                self.team1_selected_players,
                opponent_for_ga,
                fixed_team1_tactics,
                fixed_team2_tactics,
                fixed_team1_match_prep,
                fixed_team2_match_prep,
                simulate_match, # Pass simulate_match function
                intelligent_formation_choice, # Pass intelligent_formation_choice function
                select_best_players # Pass select_best_players function
            )

            best_lineup_players = [self.team1_selected_players[i] for i in best_lineup_indices]
            
            # ✅ APPLY THE OPTIMIZATION - Store optimized lineup
            self.team1_optimized_lineup = best_lineup_players.copy()
            
            # Calculate scores for optimized players
            for player in best_lineup_players:
                player['score'] = get_player_overall_score(player)
            
            lineup_str = "بهترین ترکیب پیشنهادی (GA):\n"
            for player in best_lineup_players:
                lineup_str += f"{player['name']} ({player['pos']}) - امتیاز: {player['score']}\n"
            # messagebox.showinfo("بهترین ترکیب یافت شد", lineup_str)
            
            # ✅ UPDATE RESULTS WITH OPTIMIZED LINEUP
            self.update_results_with_ga_optimization(best_lineup_players)

        except ValueError as e:
            messagebox.showerror("خطا در GA", str(e))
        except Exception as e:
            messagebox.showerror("خطای غیرمنتظره", f"خطا در اجرای GA: {e}")

    def find_best_tactics_pso(self):
        self.prepare_selected_teams()
        if len(self.team1_selected_players) < 11 or len(self.team2_selected_players) < 11:
            messagebox.showwarning("خطا", "برای بهینه‌سازی تاکتیک، هر دو تیم باید حداقل ۱۱ بازیکن معتبر داشته باشند.")
            return
        if not self.team1_players or len(self.team1_players) < 11:
            messagebox.showwarning("خطا", "لطفاً حداقل ۱۱ بازیکن برای تیم اول وارد کنید.")
            return
        if hasattr(self, 'team1_optimized_lineup') and self.team1_optimized_lineup:
            team1_players_for_pso = self.team1_optimized_lineup
        else:
            team1_players_for_pso = self.team1_selected_players

        print(f"[DEBUG] team1_players_for_pso type: {type(team1_players_for_pso)}, length: {len(team1_players_for_pso)}")
        print(f"[DEBUG] team1_tactical_settings before PSO: {self.team1_tactical_settings}")

        # ✅ FIX: Use selected opponent players (11) instead of full squad (15)
        if hasattr(self, 'team2_selected_players') and len(self.team2_selected_players) == 11:
            opponent_for_pso = self.team2_selected_players
        else:
            # Fallback: select best 11 real players from opponent
            real_opponents = [p for p in self.team2_players if not p['name'].startswith('Dummy')]
            if len(real_opponents) >= 11:
                # Sort by overall score and take best 11
                real_opponents.sort(key=lambda x: get_player_overall_score(x), reverse=True)
                opponent_for_pso = real_opponents[:11]
            else:
                # Add dummy players if needed
                opponent_for_pso = real_opponents + [make_dummy_player(f"Dummy Opponent {i+1}", "DEF") for i in range(11 - len(real_opponents))]

        print(f"[DEBUG] opponent_for_pso type: {type(opponent_for_pso)}, length: {len(opponent_for_pso)}")

        # Ensure we have exactly 11 players for both teams
        if len(team1_players_for_pso) != 11:
            print(f"[ERROR] Team 1 has {len(team1_players_for_pso)} players, need 11")
            messagebox.showerror("خطا", f"تیم اول باید دقیقاً ۱۱ بازیکن داشته باشد. فعلاً {len(team1_players_for_pso)} بازیکن دارد.")
            return

        if len(opponent_for_pso) != 11:
            print(f"[ERROR] Opponent has {len(opponent_for_pso)} players, need 11")
            messagebox.showerror("خطا", f"تیم حریف باید دقیقاً ۱۱ بازیکن داشته باشد. فعلاً {len(opponent_for_pso)} بازیکن دارد.")
            return

        try:
            print("[DEBUG] Calling run_pso...")
            # Run PSO optimization
            best_tactics = run_pso(
                team1_players_for_pso,  # Fixed 11-player lineup
                opponent_for_pso,       # Fixed 11-player opponent lineup
                self.team1_match_prep_settings,
                self.team2_match_prep_settings,
                self.team1_tactical_settings,  # Pass team1 tactical settings
                self.team2_tactical_settings,  # Pass team2 tactical settings
                simulate_match,  # Pass the simulate_match function
                intelligent_formation_choice,  # Pass the intelligent_formation_choice function
                get_player_overall_score  # Pass the get_player_overall_score function
            )

            if best_tactics:
                print(f"[DEBUG] PSO completed successfully. Best tactics: {best_tactics}")
                # Store optimized tactics
                self.team1_optimized_tactics = best_tactics.copy()
                
                # Update results with optimized tactics
                self.update_results_with_pso_optimization(best_tactics)
                
                # Show success message with tactics summary
                tactics_str = "بهترین تاکتیک پیشنهادی (PSO):\n"
                for param, value in best_tactics.items():
                    tactics_str += f"• {param}: {value}\n"
                
                # messagebox.showinfo("بهینه‌سازی تاکتیک", tactics_str)
            else:
                messagebox.showerror("خطا", "PSO نتوانست تاکتیک بهینه‌ای پیدا کند.")
                
        except Exception as e:
            print(f"[DEBUG] Exception in PSO: {e}")
            messagebox.showerror("خطای غیرمنتظره", f"خطا در اجرای PSO: {e}")

    def update_results_with_ga_optimization(self, optimized_lineup):
        """Update results after GA optimization (optimized lineup)"""
        try:
            # Use optimized lineup for team1
            self.team1_selected_players = optimized_lineup
            
            # Re-simulate match with optimized lineup
            team1_goals = 0
            team2_goals = 0
            final_score_team1, final_score_team2, advice_log, match_stats, reporting_system = simulate_match(
                self.team1_selected_players,  # GA-optimized lineup
                self.team2_selected_players,
                self.team1_tactical_settings,
                self.team2_tactical_settings,
                self.team1_match_prep_settings,
                self.team2_match_prep_settings
            )
            
            # Update final results
            self.final_score = {
                'team1_goals': final_score_team1,
                'team2_goals': final_score_team2
            }
            self.advice_log = advice_log
            self.match_stats = match_stats
            
            # Refresh results view
            self.refresh_results_view()
            
            # messagebox.showinfo("نتایج به‌روزرسانی شد", "نتایج با ترکیب بهینه‌سازی شده به‌روزرسانی شد!")
            
        except Exception as e:
            messagebox.showerror("خطا", f"خطا در به‌روزرسانی نتایج: {e}")

    def update_results_with_pso_optimization(self, optimized_tactics):
        """Update results after PSO optimization (optimized tactics)"""
        try:
            # Use optimized tactics for team1
            self.team1_tactical_settings.update(optimized_tactics)
            
            # Re-simulate match with optimized tactics
            team1_goals = 0
            team2_goals = 0
            final_score_team1, final_score_team2, advice_log, match_stats, reporting_system = simulate_match(
                self.team1_selected_players,
                self.team2_selected_players,
                self.team1_tactical_settings,  # PSO-optimized tactics
                self.team2_tactical_settings,
                self.team1_match_prep_settings,
                self.team2_match_prep_settings
            )
            
            # Update final results
            self.final_score = {
                'team1_goals': final_score_team1,
                'team2_goals': final_score_team2
            }
            self.advice_log = advice_log
            self.match_stats = match_stats
            
            # Refresh results view
            self.refresh_results_view()
            
            # messagebox.showinfo("نتایج به‌روزرسانی شد", "نتایج با تاکتیک بهینه‌سازی شده به‌روزرسانی شد!")
            
        except Exception as e:
            messagebox.showerror("خطا", f"خطا در به‌روزرسانی نتایج: {e}")

    def refresh_results_view(self, final_report_data=None):
        """Refresh the results view with current data and optimization results"""
        try:
            # Hide current results view
            if hasattr(self, 'results_view'):
                self.results_view.frame.pack_forget()
            # Pass final_report_data to ResultsView for unified display
            self.results_view = ResultsView(
                self.main_content_frame,
                self.team1_selected_players,
                self.team2_selected_players,
                self.team1_tactical_settings,
                self.team2_tactical_settings,
                self.advice_log,
                self.final_score,
                self.match_stats,
                self.back_to_team1,
                show_placeholder=False,
                optimization_data=final_report_data
            )
        except Exception as e:
            print(f"Error refreshing results view: {e}")

    def add_optimization_buttons(self):
        try:
            # Check if both teams have enough real, valid players
            real_team1 = [p for p in self.team1_players if not p['name'].startswith('Dummy')]
            real_team2 = [p for p in self.team2_players if not p['name'].startswith('Dummy')]
            
            # Validate all players for simulation
            def all_players_valid(players):
                if len(players) < 11:
                    return False
                for player in players:
                    valid, _ = validate_player_for_simulation(player)
                    if not valid:
                        return False
                return True
            
            team1_valid = all_players_valid(real_team1)
            team2_valid = all_players_valid(real_team2)
            
            # Only show the button if optimization is NOT done and both teams are valid
            if not self.optimization_done and team1_valid and team2_valid:
                button_frame = tk.Frame(self.results_view.frame)
                button_frame.pack(pady=10)
                combined_btn = tk.Button(
                    button_frame, 
                    text="بهینه‌سازی کامل (GA+PSO)", 
                    font=("Arial", 14, "bold"), 
                    bg="#dc3545", 
                    fg="white", 
                    padx=30, 
                    pady=15, 
                    command=self.run_optimization_with_loading
                )
                combined_btn.pack(pady=10)
            elif not self.optimization_done:
                info_lbl = tk.Label(
                    self.results_view.frame, 
                    text="برای بهینه‌سازی، هر دو تیم باید حداقل ۱۱ بازیکن واقعی داشته باشند.", 
                    font=("Arial", 11), 
                    fg="red"
                )
                info_lbl.pack(pady=10)
            # If optimization is done, do not show any optimization button
        except Exception as e:
            print(f"Error adding optimization buttons: {e}")

    def run_optimization_with_loading(self):
        # Show loading window on main thread
        self.root.after(0, self.show_loading_window)
        def task():
            try:
                self.optimize_both_ga_pso()
            finally:
                # Close loading window on main thread after optimization
                self.root.after(0, self.close_loading_window)
        threading.Thread(target=task, daemon=True).start()

    def show_loading_window(self, message="در حال بهینه‌سازی... لطفاً منتظر بمانید"):
        self.loading_window = tk.Toplevel(self.root)
        self.loading_window.title("لطفاً صبر کنید")
        self.loading_window.geometry("350x120")
        self.loading_window.transient(self.root)
        self.loading_window.grab_set()
        self.loading_window.resizable(False, False)
        tk.Label(self.loading_window, text=message, font=("Arial", 14, "bold"), fg="#007bff").pack(pady=30)
        self.loading_window.update_idletasks()

    def close_loading_window(self):
        if hasattr(self, 'loading_window') and self.loading_window:
            self.loading_window.grab_release()
            self.loading_window.destroy()
            self.loading_window = None

    def optimize_both_ga_pso(self):
        """Sequential optimization: GA first, then PSO with optimized lineup"""
        try:
            # Store original results for comparison
            self.original_score = self.final_score.copy() if hasattr(self, 'final_score') else None
            original_lineup = self.team1_selected_players.copy() if hasattr(self, 'team1_selected_players') else None
            original_tactics = self.team1_tactical_settings.copy() if hasattr(self, 'team1_tactical_settings') else None
            # messagebox.showinfo("شروع بهینه‌سازی کامل", "مرحله ۱: بهینه‌سازی ترکیب با الگوریتم ژنتیک (GA)...\n\nاین مرحله ممکن است چند ثانیه طول بکشد.")
            self.find_best_lineup_ga()
            if not hasattr(self, 'team1_optimized_lineup') or not self.team1_optimized_lineup:
                messagebox.showerror("خطا", "GA بهینه‌سازی ناموفق بود. لطفاً دوباره تلاش کنید.")
                return
            # messagebox.showinfo("ادامه بهینه‌سازی", "مرحله ۲: بهینه‌سازی تاکتیک با الگوریتم ازدحام ذرات (PSO)...\n\nاین مرحله ممکن است چند ثانیه طول بکشد.")
            self.find_best_tactics_pso()
            if not hasattr(self, 'team1_optimized_tactics') or not self.team1_optimized_tactics:
                messagebox.showerror("خطا", "PSO بهینه‌سازی ناموفق بود. لطفاً دوباره تلاش کنید.")
                return
            print(f"[DEBUG] PSO completed successfully. Optimized tactics: {self.team1_optimized_tactics}")
            # messagebox.showinfo("بهینه‌سازی کامل", "✅ بهینه‌سازی ترکیب و تاکتیک با موفقیت انجام شد!\n\nنتایج بهینه‌سازی شده در حال نمایش است.")
            self.optimization_done = True

            # --- Centralize final report data ---
            final_report_data = {
                'team1_name': self.team1_tactical_settings.get('team_name', 'تیم اول'),
                'team2_name': self.team2_tactical_settings.get('team_name', 'تیم دوم'),
                'team1_input': self.team1_players,
                'team2_input': self.team2_players,
                'original_score': self.original_score,
                'final_score': self.final_score if hasattr(self, 'final_score') else None,
                'best_lineup': self.team1_optimized_lineup,
                'best_tactics': self.team1_optimized_tactics,
                'advice_log': self.advice_log if hasattr(self, 'advice_log') else None,
                'match_stats': self.match_stats if hasattr(self, 'match_stats') else None,
                'team1_selected_11': self.team1_selected_players,
                'team2_selected_11': self.team2_selected_players
            }
            self.refresh_results_view(final_report_data)
        except Exception as e:
            print(f"Error in optimize_both_ga_pso: {e}")
            messagebox.showerror("خطا", f"خطا در بهینه‌سازی کامل: {e}")

    def show_complete_optimization_comparison(self, original_score, original_lineup, original_tactics):
        """Show comprehensive comparison between original and optimized results"""
        try:
            # Create comparison window
            comparison_window = tk.Toplevel()
            comparison_window.title("نتایج بهینه‌سازی کامل (GA + PSO)")
            comparison_window.geometry("1000x700")
            
            # Create scrollable frame
            canvas = tk.Canvas(comparison_window)
            scrollbar = tk.Scrollbar(comparison_window, orient="vertical", command=canvas.yview)
            scrollable_frame = tk.Frame(canvas)
            
            scrollable_frame.bind(
                "<Configure>",
                lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
            )
            
            canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
            canvas.configure(yscrollcommand=scrollbar.set)
            
            # Title
            title_label = tk.Label(
                scrollable_frame, 
                text="🎯 نتایج بهینه‌سازی کامل (GA + PSO)", 
                font=("Arial", 18, "bold"),
                fg="#2c3e50"
            )
            title_label.pack(pady=20)
            
            # Summary frame
            summary_frame = tk.LabelFrame(scrollable_frame, text="📊 خلاصه نتایج", font=("Arial", 14, "bold"))
            summary_frame.pack(fill="x", padx=20, pady=10)
            
            if original_score and hasattr(self, 'final_score'):
                # Score comparison
                score_comparison = tk.Frame(summary_frame)
                score_comparison.pack(fill="x", padx=20, pady=10)
                
                # Original score
                original_score_text = f"قبل از بهینه‌سازی: {original_score['team1_goals']} - {original_score['team2_goals']}"
                original_score_label = tk.Label(score_comparison, text=original_score_text, font=("Arial", 12))
                original_score_label.pack(side="left", padx=20)
                
                # Arrow
                arrow_label = tk.Label(score_comparison, text="→", font=("Arial", 16, "bold"), fg="#e74c3c")
                arrow_label.pack(side="left", padx=10)
                
                # Optimized score
                optimized_score_text = f"بعد از بهینه‌سازی: {self.final_score['team1_goals']} - {self.final_score['team2_goals']}"
                optimized_score_label = tk.Label(score_comparison, text=optimized_score_text, font=("Arial", 12, "bold"), fg="#27ae60")
                optimized_score_label.pack(side="left", padx=20)
                
                # Improvement calculation
                original_diff = original_score['team1_goals'] - original_score['team2_goals']
                optimized_diff = self.final_score['team1_goals'] - self.final_score['team2_goals']
                improvement = optimized_diff - original_diff
                
                if improvement > 0:
                    improvement_text = f"✅ بهبود: +{improvement} گل"
                    improvement_color = "#27ae60"
                elif improvement < 0:
                    improvement_text = f"❌ کاهش: {improvement} گل"
                    improvement_color = "#e74c3c"
                else:
                    improvement_text = "➖ بدون تغییر"
                    improvement_color = "#95a5a6"
                
                improvement_label = tk.Label(score_comparison, text=improvement_text, font=("Arial", 12, "bold"), fg=improvement_color)
                improvement_label.pack(side="left", padx=20)
            
            # GA Optimization Results
            ga_frame = tk.LabelFrame(scrollable_frame, text="🧬 بهینه‌سازی ترکیب (GA)", font=("Arial", 14, "bold"))
            ga_frame.pack(fill="x", padx=20, pady=10)
            
            if hasattr(self, 'team1_optimized_lineup') and self.team1_optimized_lineup:
                # Create a frame for players with better layout
                players_frame = tk.Frame(ga_frame)
                players_frame.pack(fill="x", padx=20, pady=10)
                
                # Group players by position
                positions = {"DEF": [], "MID": [], "FWD": [], "GK": []}
                for player in self.team1_optimized_lineup:
                    pos = player.get('pos', 'UNK')
                    if pos in positions:
                        positions[pos].append(player)
                    else:
                        positions["MID"].append(player)  # Default to MID
                
                # Display players by position
                for pos, players in positions.items():
                    if players:
                        pos_frame = tk.Frame(players_frame)
                        pos_frame.pack(fill="x", pady=5)
                        
                        pos_label = tk.Label(pos_frame, text=f"{pos}:", font=("Arial", 12, "bold"), width=8)
                        pos_label.pack(side="left")
                        
                        for player in players:
                            score = player.get('score', 'N/A')
                            player_text = f"{player['name']} (امتیاز: {score})"
                            player_label = tk.Label(pos_frame, text=player_text, font=("Arial", 10))
                            player_label.pack(side="left", padx=10)
            
            # PSO Optimization Results
            pso_frame = tk.LabelFrame(scrollable_frame, text="🐝 بهینه‌سازی تاکتیک (PSO)", font=("Arial", 14, "bold"))
            pso_frame.pack(fill="x", padx=20, pady=10)
            
            if hasattr(self, 'team1_optimized_tactics') and self.team1_optimized_tactics:
                tactics_frame = tk.Frame(pso_frame)
                tactics_frame.pack(fill="x", padx=20, pady=10)
                
                # Display tactics in a grid layout
                row = 0
                col = 0
                for param, value in self.team1_optimized_tactics.items():
                    tactic_frame = tk.Frame(tactics_frame)
                    tactic_frame.grid(row=row, column=col, padx=10, pady=5, sticky="w")
                    
                    param_label = tk.Label(tactic_frame, text=f"{param}:", font=("Arial", 11, "bold"))
                    param_label.pack(anchor="w")
                    
                    value_label = tk.Label(tactic_frame, text=str(value), font=("Arial", 11), fg="#3498db")
                    value_label.pack(anchor="w")
                    
                    col += 1
                    if col > 2:  # 3 columns
                        col = 0
                        row += 1
            
            # Final Results Summary
            final_frame = tk.LabelFrame(scrollable_frame, text="🏆 نتایج نهایی", font=("Arial", 14, "bold"))
            final_frame.pack(fill="x", padx=20, pady=10)
            
            if hasattr(self, 'final_score') and self.final_score:
                final_score_text = f"نتیجه نهایی: تیم اول {self.final_score['team1_goals']} - {self.final_score['team2_goals']} تیم دوم"
                final_score_label = tk.Label(final_frame, text=final_score_text, font=("Arial", 16, "bold"), fg="#2c3e50")
                final_score_label.pack(pady=20)
                
                # Determine match result
                if self.final_score['team1_goals'] > self.final_score['team2_goals']:
                    result_text = "🎉 پیروزی تیم اول!"
                    result_color = "#27ae60"
                elif self.final_score['team1_goals'] < self.final_score['team2_goals']:
                    result_text = "😔 شکست تیم اول"
                    result_color = "#e74c3c"
                else:
                    result_text = "🤝 مساوی"
                    result_color = "#f39c12"
                
                result_label = tk.Label(final_frame, text=result_text, font=("Arial", 14, "bold"), fg=result_color)
                result_label.pack(pady=10)
            
            # Close button
            close_btn = tk.Button(
                scrollable_frame, 
                text="بستن", 
                font=("Arial", 12, "bold"), 
                bg="#e74c3c", 
                fg="white", 
                padx=30, 
                pady=10, 
                command=comparison_window.destroy
            )
            close_btn.pack(pady=30)
            
            # Pack canvas and scrollbar
            canvas.pack(side="left", fill="both", expand=True)
            scrollbar.pack(side="right", fill="y")
            
        except Exception as e:
            print(f"[DEBUG] Error in complete optimization comparison: {e}")
            messagebox.showerror("خطا", f"خطا در نمایش مقایسه: {e}")

# Formation system
formation_map = {
    "4-3-3": {
        "positions": {"GK": 1, "DEF": 4, "MID": 3, "FWD": 3},
        "description": "سیستم هجومی با سه مهاجم",
        "style": "هجومی",
        "strengths": ["حمله", "فشار بالا", "پوشش وسیع"],
        "weaknesses": ["دفاع میانی", "فاصله بین خطوط"]
    },
    "4-4-2": {
        "positions": {"GK": 1, "DEF": 4, "MID": 4, "FWD": 2},
        "description": "سیستم متعادل با دو مهاجم",
        "style": "متعادل",
        "strengths": ["تعادل", "پوشش میانی", "حمله از کنار"],
        "weaknesses": ["فشار کم", "تعداد کم مهاجم"]
    },
    "3-5-2": {
        "positions": {"GK": 1, "DEF": 3, "MID": 5, "FWD": 2},
        "description": "سیستم با وینگ‌بک‌های هجومی",
        "style": "هجومی",
        "strengths": ["کنترل میانی", "حمله از کنار", "پوشش وسیع"],
        "weaknesses": ["دفاع کناری", "فاصله بین خطوط"]
    },
    "4-2-3-1": {
        "positions": {"GK": 1, "DEF": 4, "MID": 5, "FWD": 1},
        "description": "سیستم با هافبک هجومی",
        "style": "هجومی",
        "strengths": ["کنترل میانی", "حمله از پشت", "پوشش دفاعی"],
        "weaknesses": ["تعداد کم مهاجم", "فشار کم"]
    },
    "5-3-2": {
        "positions": {"GK": 1, "DEF": 5, "MID": 3, "FWD": 2},
        "description": "سیستم تدافعی با وینگ‌بک",
        "style": "تدافعی",
        "strengths": ["دفاع قوی", "پوشش کناری", "ضدحمله"],
        "weaknesses": ["فشار کم", "کنترل کم میانی"]
    },
    "4-1-4-1": {
        "positions": {"GK": 1, "DEF": 4, "MID": 5, "FWD": 1},
        "description": "سیستم با هافبک دفاعی",
        "style": "تدافعی",
        "strengths": ["پوشش میانی", "دفاع قوی", "کنترل بازی"],
        "weaknesses": ["حمله کم", "تعداد کم مهاجم"]
    },
    "3-4-3": {
        "positions": {"GK": 1, "DEF": 3, "MID": 4, "FWD": 3},
        "description": "سیستم هجومی با سه مهاجم و سه دفاع",
        "style": "هجومی",
        "strengths": ["حمله قوی", "پوشش کناری"],
        "weaknesses": ["دفاع ضعیف", "فضای زیاد در دفاع"]
    },
    "4-3-2-1": {
        "positions": {"GK": 1, "DEF": 4, "MID": 3, "FWD": 3},
        "description": "سیستم با دو هافبک هجومی پشت مهاجم",
        "style": "متعادل",
        "strengths": ["حمله از عمق", "کنترل میانی"],
        "weaknesses": ["تعداد کم مهاجم", "فشار کم"]
    }
}

def select_best_players(players, formation):
    pos_count = formation_map[formation]["positions"]
    selected = []
    used_names = set()
    # Sort players by position and overall score
    for pos, count in pos_count.items():
        filtered = [p for p in players if p["pos"] == pos and p["name"] not in used_names]
        filtered.sort(key=lambda x: get_player_overall_score(x), reverse=True)
        # print(f"[DEBUG] Selecting for position {pos}: found {len(filtered)} players, need {count}.")
        # Select best players for this position
        for p in filtered[:count]:
            selected.append(p)
            used_names.add(p["name"])
        # If not enough players for this position, fill with dummy players
        if len(filtered) < count:
            for i in range(count - len(filtered)):
                dummy_name = f"Dummy {pos} {i+1}"
                # print(f"[DEBUG] Adding dummy player for {pos}: {dummy_name}")
                selected.append(make_dummy_player(dummy_name, pos))
    # print(f"[DEBUG] select_best_players returning {len(selected)} players.")
    return selected, pos_count

def intelligent_formation_choice(players):
    defenders = [p for p in players if p["pos"] == "DEF"]
    midfielders = [p for p in players if p["pos"] == "MID"]
    forwards = [p for p in players if p["pos"] == "FWD"]

    # FIXED: Protect against division by zero in average calculations
    avg_df = sum(get_player_overall_score(p) for p in defenders)/len(defenders) if defenders else 0
    avg_mf = sum(get_player_overall_score(p) for p in midfielders)/len(midfielders) if midfielders else 0
    avg_fw = sum(get_player_overall_score(p) for p in forwards)/len(forwards) if forwards else 0

    # FIXED: Protect against division by zero in ratio calculations
    total_players = len(players)
    if total_players == 0:
        print("[ERROR] intelligent_formation_choice - No players provided")
        return "4-4-2"  # Default formation
    
    df_ratio = len(defenders) / total_players
    mf_ratio = len(midfielders) / total_players
    fw_ratio = len(forwards) / total_players

    # Choose formation based on team characteristics
    if avg_fw > avg_df and avg_fw > avg_mf and fw_ratio >= 0.2:
        return "4-3-3"  # Attacking formation
    elif avg_df > avg_mf and avg_df > avg_fw and df_ratio >= 0.3:
        return "5-3-2"  # Defensive formation
    elif avg_mf > avg_df and avg_mf > avg_fw and mf_ratio >= 0.4:
        return "4-2-3-1"  # Midfield control
    elif df_ratio >= 0.3 and mf_ratio >= 0.3:
        return "4-4-2"  # Balanced formation
    elif df_ratio >= 0.25 and mf_ratio >= 0.4:
        return "3-5-2"  # Wing play
    elif df_ratio >= 0.3 and fw_ratio >= 0.15:
        return "4-1-4-1"  # Defensive midfield
    elif df_ratio >= 0.2 and fw_ratio >= 0.2:
        return "3-4-3"  # Attacking wing play
    else:
        return "4-3-2-1"  # Default formation

def get_formation_info(formation):
    info = formation_map.get(formation, formation_map["4-3-3"])
    return {
        "name": formation,
        "description": info["description"],
        "style": info["style"],
        "strengths": info["strengths"],
        "weaknesses": info["weaknesses"]
    }

def calculate_team_strength(players, formation, tactical_settings, match_prep_settings, _debug_context=None):
    if _debug_context is not None:
        _debug_context['call_count'] = _debug_context.get('call_count', 0) + 1
        # All debug prints removed for performance
    if not players or len(players) == 0:
        print("[DEBUG] calculate_team_strength - No players provided")
        return 0.0
    total_strength = 0.0
    player_count = 0
    for i, player in enumerate(players):
        try:
            if not isinstance(player, dict):
                print(f"[ERROR] Player {i} is not a dictionary: {type(player)}")
                continue
            if 'physical' not in player or not isinstance(player['physical'], dict):
                print(f"[ERROR] Player {i} missing or invalid 'physical' attribute")
                continue
            if 'technical' not in player or not isinstance(player['technical'], dict):
                print(f"[ERROR] Player {i} missing or invalid 'technical' attribute")
                continue
            if 'mental' not in player or not isinstance(player['mental'], dict):
                print(f"[ERROR] Player {i} missing or invalid 'mental' attribute")
                continue
            if 'advanced' not in player or not isinstance(player['advanced'], dict):
                print(f"[ERROR] Player {i} missing or invalid 'advanced' attribute")
                continue
            physical_score = (
                player['physical'].get('speed', 0) * 0.3 +
                player['physical'].get('stamina', 0) * 0.3 +
                player['physical'].get('strength', 0) * 0.2 +
                player['physical'].get('agility', 0) * 0.2
            ) * 0.25
            technical_score = (
                player['technical'].get('shooting', 0) * 0.2 +
                player['technical'].get('passing', 0) * 0.2 +
                player['technical'].get('dribbling', 0) * 0.15 +
                player['technical'].get('ball_control', 0) * 0.15 +
                player['technical'].get('defense', 0) * 0.15 +
                player['technical'].get('tackling', 0) * 0.15
            ) * 0.30
            mental_score = (
                player['mental'].get('vision', 0) * 0.3 +
                player['mental'].get('decision_making', 0) * 0.3 +
                player['mental'].get('leadership', 0) * 0.2 +
                player['mental'].get('composure', 0) * 0.2
            ) * 0.25
            advanced_score = (
                player['advanced'].get('work_rate', 0) * 0.25 +
                player['advanced'].get('temperament', 0) * 0.15 +
                player['advanced'].get('crossing', 0) * 0.15 +
                player['advanced'].get('heading', 0) * 0.10 +
                player['advanced'].get('positioning_sense', 0) * 0.20 +
                player['advanced'].get('aggression', 0) * 0.15
            ) * 0.20
            player_strength = physical_score + technical_score + mental_score + advanced_score
            fitness_modifier = player.get('fitness', 100) / 100.0
            form_modifier = player.get('form', 100) / 100.0
            fatigue_modifier = 1.0 - (player.get('fatigue', 0.0) / 100.0)
            final_player_strength = player_strength * fitness_modifier * form_modifier * fatigue_modifier
            total_strength += final_player_strength
            player_count += 1
        except Exception as e:
            print(f"[ERROR] Error calculating strength for player {i} {player.get('name', 'Unknown')}: {e}")
            print(f"[ERROR] Exception type: {type(e)}")
            import traceback
            print(f"[ERROR] Full traceback:")
            traceback.print_exc()
            continue
    if player_count == 0:
        print("[ERROR] calculate_team_strength - No valid players for team strength calculation")
        print("[ERROR] This should not happen if validate_team_for_simulation was called")
        return 0.0
    average_strength = total_strength / player_count
    if average_strength <= 0:
        print("[WARNING] calculate_team_strength - Average strength is zero or negative, using minimum value")
        average_strength = 10.0
    tactical_modifier = 1.0
    if formation in formation_map:
        formation_info = formation_map[formation]
        if formation_info['style'] == 'هجومی':
            tactical_modifier *= 1.1
        elif formation_info['style'] == 'تدافعی':
            tactical_modifier *= 0.9
    pressing_intensity = tactical_settings.get('pressing_intensity', 50)
    tactical_modifier *= (0.9 + (pressing_intensity / 100.0) * 0.2)
    defensive_line_height = tactical_settings.get('defensive_line_height', 50)
    tactical_modifier *= (0.9 + (defensive_line_height / 100.0) * 0.2)
    attacking_width = tactical_settings.get('attacking_width', 50)
    tactical_modifier *= (0.9 + (attacking_width / 100.0) * 0.2)
    prep_modifier = 1.0
    training_intensity = match_prep_settings.get('training_intensity', 50)
    prep_modifier *= (0.9 + (training_intensity / 100.0) * 0.2)
    team_chemistry = match_prep_settings.get('team_chemistry', 50)
    prep_modifier *= (0.9 + (team_chemistry / 100.0) * 0.2)
    player_morale = match_prep_settings.get('player_morale', 50)
    prep_modifier *= (0.9 + (player_morale / 100.0) * 0.2)
    final_team_strength = average_strength * tactical_modifier * prep_modifier
    return final_team_strength

def simulate_match(team1_players, team2_players, team1_tactical_settings, team2_tactical_settings, team1_match_prep_settings, team2_match_prep_settings):
    import random
    
    # Initialize reporting system
    reporting_system = AdvancedReportingSystem()
    
    # Initialize stats
    team1_goals = 0
    team2_goals = 0
    team1_shots = 0
    team2_shots = 0
    team1_shots_on_target = 0
    team2_shots_on_target = 0
    team1_fouls = 0
    team2_fouls = 0
    team1_yellow_cards = 0
    team2_yellow_cards = 0
    team1_red_cards = 0
    team2_red_cards = 0
    team1_injuries = 0
    team2_injuries = 0
    team1_possession = 0
    team2_possession = 0
    advice_log = []
    match_stats = {
        'team1': {'shots': 0, 'shots_on_target': 0, 'goals': 0, 'possession': 0, 'fouls': 0, 'yellow_cards': 0, 'red_cards': 0, 'injuries': 0, 'subs': 0},
        'team2': {'shots': 0, 'shots_on_target': 0, 'goals': 0, 'possession': 0, 'fouls': 0, 'yellow_cards': 0, 'red_cards': 0, 'injuries': 0, 'subs': 0}
    }
    # Calculate team strengths
    team1_strength = calculate_team_strength(team1_players, team1_tactical_settings.get('formation', '4-4-2'), team1_tactical_settings, team1_match_prep_settings)
    team2_strength = calculate_team_strength(team2_players, team2_tactical_settings.get('formation', '4-4-2'), team2_tactical_settings, team2_match_prep_settings)
    total_strength = team1_strength + team2_strength
    # Possession-based simulation
    num_possessions = 100
    last_possession_team = 1 if random.random() < 0.5 else 2
    for possession in range(num_possessions):
        # Decide which team starts with the ball (slightly favor team that lost last possession, but weight by strength)
        if last_possession_team == 1:
            prob_team1 = 0.45 + 0.1 * (team1_strength / total_strength)
        else:
            prob_team1 = 0.55 + 0.1 * (team1_strength / total_strength)
        current_possession = 1 if random.random() < prob_team1 else 2
        last_possession_team = current_possession
        # Track possession
        if current_possession == 1:
            match_stats['team1']['possession'] += 1
        else:
            match_stats['team2']['possession'] += 1
        # Select main player for build-up (midfielder or random)
        if current_possession == 1:
            available_players = [p for p in team1_players if not p.get('is_injured', False) and not p.get('red_card', False)]
            opponent_players = [p for p in team2_players if not p.get('is_injured', False) and not p.get('red_card', False)]
            current_team_tactics = team1_tactical_settings
            opponent_team_tactics = team2_tactical_settings
            current_team_strength = team1_strength
            opponent_team_strength = team2_strength
        else:
            available_players = [p for p in team2_players if not p.get('is_injured', False) and not p.get('red_card', False)]
            opponent_players = [p for p in team1_players if not p.get('is_injured', False) and not p.get('red_card', False)]
            current_team_tactics = team2_tactical_settings
            opponent_team_tactics = team1_tactical_settings
            current_team_strength = team2_strength
            opponent_team_strength = team1_strength
        if not available_players:
            continue
        # Pick a midfielder if possible, else random
        mids = [p for p in available_players if p.get('pos') == 'MID']
        player = random.choice(mids) if mids else random.choice(available_players)
        opponent = random.choice(opponent_players) if opponent_players else player
        # Build-up phase: chance to reach attacking third
        build_up_success = simulate_pass_event(player, opponent, current_team_strength, opponent_team_strength, 'midfield')
        # Tactics: more attacking width/pressing increases build-up chance
        build_up_modifier = 1.0 + 0.002 * (current_team_tactics.get('attacking_width', 50) - 50) + 0.002 * (current_team_tactics.get('pressing_intensity', 50) - 50)
        # --- ضدحمله: اگر فعال باشد و شرایط مناسب باشد، شانس build_up و شوت را افزایش بده ---
        counter_attack_active = current_team_tactics.get('counter_attack', False)
        opponent_pressing_high = opponent_team_tactics.get('pressing_intensity', 50) > 60
        opponent_high_line = opponent_team_tactics.get('defensive_line_height', 50) > 60
        counter_attack_bonus = 1.0
        if counter_attack_active and (opponent_pressing_high or opponent_high_line):
            build_up_modifier *= 1.15  # افزایش ۱۵ درصدی شانس build-up
            counter_attack_bonus = 1.15  # افزایش ۱۵ درصدی شانس شوت
        # --- تاثیر سبک پاس ---
        passing_style = current_team_tactics.get('passing_style', 'متعادل')
        if passing_style == 'کوتاه':
            build_up_modifier *= 1.08  # پاس کوتاه شانس build-up را کمی زیاد می‌کند
            counter_attack_bonus *= 0.95  # اما ضدحمله را کمی ضعیف می‌کند
        elif passing_style == 'بلند':
            build_up_modifier *= 0.95  # پاس بلند شانس build-up را کمی کم می‌کند
            counter_attack_bonus *= 1.08  # اما ضدحمله را قوی‌تر می‌کند
        # --- تاثیر فلنک حمله ---
        attacking_flanks = current_team_tactics.get('attacking_flanks', 'هر دو')
        if attacking_flanks in ['چپ', 'راست']:
            build_up_modifier *= 1.03  # تمرکز روی یک سمت کمی شانس حمله را زیاد می‌کند
        elif attacking_flanks == 'مرکز':
            build_up_modifier *= 1.01  # حمله از مرکز تاثیر کمی دارد
        # --- تاثیر فشار دفاعی ---
        defensive_pressure = current_team_tactics.get('defensive_pressure', 'متعادل')
        if defensive_pressure == 'پرس بالا':
            build_up_modifier *= 1.05  # پرس بالا شانس گرفتن توپ را زیاد می‌کند
            foul_prob_bonus = 0.02  # اما ریسک خطا را زیاد می‌کند
        elif defensive_pressure == 'عقب‌نشینی':
            build_up_modifier *= 0.97  # عقب‌نشینی شانس حمله را کم می‌کند
            counter_attack_bonus *= 1.05  # اما ضدحمله را کمی قوی‌تر می‌کند
            foul_prob_bonus = -0.01  # ریسک خطا کمتر
        else:
            foul_prob_bonus = 0.0
        # --- تاثیر تله آفساید ---
        offside_trap = current_team_tactics.get('offside_trap', False)
        offside_trap_bonus = 0.0
        if offside_trap and current_team_tactics.get('defensive_line_height', 50) > 60:
            offside_trap_bonus = 0.03  # شانس آفساید گرفتن بیشتر
            counter_attack_bonus *= 0.97  # اما ریسک ضدحمله بیشتر
        # --- شبیه‌سازی حمله ---
        if random.random() < 0.7 * build_up_modifier and build_up_success:
            shot_chance = (0.08 + 0.001 * (current_team_tactics.get('attacking_width', 50) - 50)) * counter_attack_bonus
            if random.random() < shot_chance:
                fwds = [p for p in available_players if p.get('pos') == 'FWD']
                shooter = random.choice(fwds) if fwds else player
                shot_result = simulate_shot_event(shooter, current_team_strength, opponent_team_strength, 'attacking_third')
                if current_possession == 1:
                    team1_shots += 1
                    match_stats['team1']['shots'] += 1
                else:
                    team2_shots += 1
                    match_stats['team2']['shots'] += 1
                if shot_result == 'goal':
                    if current_possession == 1:
                        team1_goals += 1
                        match_stats['team1']['goals'] += 1
                        advice_log.append(f"⚽ دقیقه {possession+1} - گل برای تیم اول توسط {shooter['name']}!")
                    else:
                        team2_goals += 1
                        match_stats['team2']['goals'] += 1
                        advice_log.append(f"⚽ دقیقه {possession+1} - گل برای تیم دوم توسط {shooter['name']}!")
                elif shot_result == 'on_target':
                    if current_possession == 1:
                        team1_shots_on_target += 1
                        match_stats['team1']['shots_on_target'] += 1
                    else:
                        team2_shots_on_target += 1
                        match_stats['team2']['shots_on_target'] += 1
        # --- تاثیر فشار دفاعی و تله آفساید روی خطا و آفساید ---
        foul_prob = 0.08 + 0.001 * (current_team_tactics.get('pressing_intensity', 50) - 50) + foul_prob_bonus
        if random.random() < foul_prob:
            if current_possession == 1:
                team1_fouls += 1
                match_stats['team1']['fouls'] += 1
            else:
                team2_fouls += 1
                match_stats['team2']['fouls'] += 1
            # Card chance
            card_chance = 0.12
            if random.random() < card_chance:
                if random.random() < 0.85:
                    if current_possession == 1:
                        team1_yellow_cards += 1
                        match_stats['team1']['yellow_cards'] += 1
                    else:
                        team2_yellow_cards += 1
                        match_stats['team2']['yellow_cards'] += 1
                else:
                    if current_possession == 1:
                        team1_red_cards += 1
                        match_stats['team1']['red_cards'] += 1
                    else:
                        team2_red_cards += 1
                        match_stats['team2']['red_cards'] += 1
            # Injury chance
            injury_chance = 0.01
            if random.random() < injury_chance:
                if current_possession == 1:
                    team1_injuries += 1
                    match_stats['team1']['injuries'] += 1
                else:
                    team2_injuries += 1
                    match_stats['team2']['injuries'] += 1
                advice_log.append(f"⚠️ Possession {possession+1} - {player['name']} ({'تیم اول' if current_possession == 1 else 'تیم دوم'}) مصدوم شد و از بازی خارج شد.")
        # --- آفساید (فقط اگر تله آفساید فعال باشد) ---
        if offside_trap_bonus > 0 and random.random() < offside_trap_bonus:
            if current_possession == 1:
                match_stats['team2']['offsides'] = match_stats['team2'].get('offsides', 0) + 1
            else:
                match_stats['team1']['offsides'] = match_stats['team1'].get('offsides', 0) + 1
                
    # Generate tactical advice at key moments during the match
    advice_log.append("📋 تحلیل تاکتیکی اولیه:")
    advice_log.append(f"• تیم اول: قدرت {team1_strength:.1f}, آرایش {team1_tactical_settings.get('formation', '4-4-2')}")
    advice_log.append(f"• تیم دوم: قدرت {team2_strength:.1f}, آرایش {team2_tactical_settings.get('formation', '4-4-2')}")
    
    # Add tactical advice at key moments
    for minute in [15, 30, 45, 60, 75]:
        diff = team1_goals - team2_goals
        
        # Generate advice for team 1
        team1_advice = advanced_tactical_advice(
            minute, diff, team1_tactical_settings, team2_tactical_settings, 
            "تیم اول", match_stats['team1'], team1_players
        )
        advice_log.extend(team1_advice)
        
        # Generate advice for team 2
        team2_advice = advanced_tactical_advice(
            minute, -diff, team2_tactical_settings, team1_tactical_settings, 
            "تیم دوم", match_stats['team2'], team2_players
        )
        advice_log.extend(team2_advice)
        
        # Add substitution suggestions at later stages
        if minute >= 60:
            team1_sub = make_substitution(team1_players, [p for p in team1_players if not p.get('is_injured', False) and not p.get('red_card', False)], diff, team1_tactical_settings, team2_tactical_settings)
            team2_sub = make_substitution(team2_players, [p for p in team2_players if not p.get('is_injured', False) and not p.get('red_card', False)], -diff, team2_tactical_settings, team1_tactical_settings)
            if "تعویض" in team1_sub:
                advice_log.append(team1_sub)
            if "تعویض" in team2_sub:
                advice_log.append(team2_sub)
                
    # Final possession %
    total_poss = match_stats['team1']['possession'] + match_stats['team2']['possession']
    if total_poss > 0:
        match_stats['team1']['possession'] = int(100 * match_stats['team1']['possession'] / total_poss)
        match_stats['team2']['possession'] = 100 - match_stats['team1']['possession']
        
    # Add final match analysis
    advice_log.append("📊 تحلیل نهایی بازی:")
    advice_log.append(f"• نتیجه نهایی: تیم اول {team1_goals} - {team2_goals} تیم دوم")
    advice_log.append(f"• مالکیت توپ: تیم اول {match_stats['team1']['possession']}% - {match_stats['team2']['possession']}% تیم دوم")
    advice_log.append(f"• شوت‌ها: تیم اول {match_stats['team1']['shots']} ({match_stats['team1']['shots_on_target']} در چارچوب) - تیم دوم {match_stats['team2']['shots']} ({match_stats['team2']['shots_on_target']} در چارچوب)")
    
    # Add tactical recommendations based on final result
    if team1_goals > team2_goals:
        advice_log.append("✅ تیم اول پیروز شد! تاکتیک‌های تهاجمی موثر بودند.")
    elif team2_goals > team1_goals:
        advice_log.append("✅ تیم دوم پیروز شد! دفاع محکم و ضدحملات موثر بودند.")
    else:
        advice_log.append("⚖️ بازی مساوی! هر دو تیم عملکرد متعادلی داشتند.")
        
    print("[MATCH END] Team 1: Shots:", match_stats['team1']['shots'], "On Target:", match_stats['team1']['shots_on_target'], "Goals:", team1_goals, "Injuries:", team1_injuries, "Red Cards:", team1_red_cards, "Available Players:", len([p for p in team1_players if not p.get('is_injured', False) and not p.get('red_card', False)]))
    print("[MATCH END] Team 2: Shots:", match_stats['team2']['shots'], "On Target:", match_stats['team2']['shots_on_target'], "Goals:", team2_goals, "Injuries:", team2_injuries, "Red Cards:", team2_red_cards, "Available Players:", len([p for p in team2_players if not p.get('is_injured', False) and not p.get('red_card', False)]))
    return team1_goals, team2_goals, advice_log, match_stats, reporting_system

def simulate_shot_event(player, team_strength, opponent_strength, ball_location):
    shot_success = (
        player['technical'].get('shooting', 0) * 0.5 +
        player['technical'].get('ball_control', 0) * 0.3 +
        player['mental'].get('composure', 0) * 0.2
    ) / 100.0
    shot_success *= (1.0 - player.get('fatigue', 0.0) / 100.0)
    total_strength = team_strength + opponent_strength
    if total_strength > 0:
        strength_ratio = team_strength / total_strength
    else:
        strength_ratio = 0.5
    shot_success *= (0.8 + 0.4 * strength_ratio)
    r = random.random()
    print(f"[SHOT EVENT] {player['name']} shot_success: {shot_success:.3f}, r={r:.3f}")
    if r < shot_success * 0.25:
        print(f"[SHOT EVENT] {player['name']} GOAL! (r={r:.3f}, threshold={shot_success*0.25:.3f})")
        return "goal"
    elif r < shot_success * 0.7:
        print(f"[SHOT EVENT] {player['name']} ON TARGET (r={r:.3f}, threshold={shot_success*0.7:.3f})")
        return "on_target"
    else:
        print(f"[SHOT EVENT] {player['name']} OFF TARGET (r={r:.3f})")
        return "off_target"

def simulate_foul_event(player, opponent, team_strength, opponent_strength, ball_location):
    foul_probability = (
        player['advanced'].get('aggression', 0) * 0.6 +
        player['technical'].get('tackling', 0) * 0.4
    ) / 100.0
    foul_probability *= (1.0 - player.get('fatigue', 0.0) / 100.0)
    total_strength = team_strength + opponent_strength
    if total_strength > 0:
        strength_ratio = team_strength / total_strength
    else:
        strength_ratio = 0.5
    foul_probability *= (0.8 + 0.4 * strength_ratio)
    r = random.random()
    print(f"[FOUL EVENT] {player['name']} foul_probability: {foul_probability:.3f}, r={r:.3f}")
    return r < foul_probability

# Utility to run multiple simulations and print averages

def validate_result_distribution(simulations_results):
    """
    Validate that simulation results match real football statistics
    """
    expected_distribution = {
        "1-1": 0.12,    # 12% most common
        "2-1": 0.09,    # 9%
        "1-0": 0.08,    # 8%
        "0-1": 0.07,    # 7%
        "2-2": 0.08,    # 8%
        "0-0": 0.04     # 4%
    }
    
    # Count actual results
    actual_distribution = {}
    total_matches = len(simulations_results)
    
    for result in simulations_results:
        score = f"{result['team1_goals']}-{result['team2_goals']}"
        actual_distribution[score] = actual_distribution.get(score, 0) + 1
    
    # Convert to percentages
    for score in actual_distribution:
        actual_distribution[score] = actual_distribution[score] / total_matches
    
    # Validate against expected
    validation_report = []
    for expected_score, expected_percent in expected_distribution.items():
        actual_percent = actual_distribution.get(expected_score, 0)
        difference = abs(actual_percent - expected_percent)
        
        if difference > 0.05:  # More than 5% difference
            validation_report.append(f"⚠️ {expected_score}: Expected {expected_percent:.1%}, Got {actual_percent:.1%}")
        else:
            validation_report.append(f"✅ {expected_score}: Expected {expected_percent:.1%}, Got {actual_percent:.1%}")
    
    return validation_report

def run_multiple_simulations(num_runs, team1_players, team2_players, team1_tactical_settings, team2_tactical_settings, team1_match_prep_settings, team2_match_prep_settings):
    total_stats = {
        'team1_goals': 0, 'team2_goals': 0,
        'team1_shots': 0, 'team2_shots': 0,
        'team1_on_target': 0, 'team2_on_target': 0,
        'team1_injuries': 0, 'team2_injuries': 0,
        'team1_red_cards': 0, 'team2_red_cards': 0
    }
    
    # Store individual match results for validation
    match_results = []
    
    for i in range(num_runs):
        print(f"\n[SIMULATION RUN {i+1}/{num_runs}]")
        g1, g2, _, match_stats, reporting_system = simulate_match(
            team1_players, team2_players,
            team1_tactical_settings, team2_tactical_settings,
            team1_match_prep_settings, team2_match_prep_settings
        )
        
        # Store match result
        match_results.append({
            'team1_goals': g1,
            'team2_goals': g2,
            'match_stats': match_stats
        })
        
        total_stats['team1_goals'] += g1
        total_stats['team2_goals'] += g2
        total_stats['team1_shots'] += match_stats['team1']['shots']
        total_stats['team2_shots'] += match_stats['team2']['shots']
        total_stats['team1_on_target'] += match_stats['team1']['shots_on_target']
        total_stats['team2_on_target'] += match_stats['team2']['shots_on_target']
        # Injuries and red cards are printed in logs, but not in match_stats, so you can extend match_stats to include them if needed
    print("\n[SUMMARY OF MULTIPLE SIMULATIONS]")
    for k, v in total_stats.items():
        print(f"{k}: {v} (avg: {v/num_runs:.2f})")
    
    # Validate result distribution
    print("\n[RESULT DISTRIBUTION VALIDATION]")
    validation_report = validate_result_distribution(match_results)
    for report in validation_report:
        print(report)
    
    return total_stats, match_results

##
def advanced_tactical_advice(minute, diff, current_team_tactics, opponent_team_tactics, team_name, match_stats, players):
    advice = []
    header = f"⏱ دقیقه {minute} - {team_name}"
    advice.append(header)
    # --- آمار کلیدی ---
    if match_stats.get('possession', 50) < 45:
        advice.append("مالکیت توپ پایین است. توصیه به پاس کوتاه و حفظ توپ.")
    if match_stats.get('shots_on_target', 0) < 3 and minute > 30:
        advice.append("شوت در چارچوب کم است. توصیه به افزایش حمله یا تعویض بازیکن هجومی.")
    # خستگی بازیکنان
    tired_players = [p for p in players if p.get('fatigue', 0) > 70]
    if tired_players:
        advice.append(f"بازیکنان خسته: {', '.join([p.get('name', '---') for p in tired_players])}. توصیه به تعویض.")
    # کارت‌ها
    yellow_cards = [p for p in players if p.get('yellow_cards', 0) > 0]
    if len(yellow_cards) > 2:
        advice.append("تعداد کارت زرد زیاد است. مراقب اخراج باشید.")
    # وضعیت کلی بازی (برد/باخت/مساوی) و تاکتیک‌های فعلی
    tactical = ""
    opponent_attacking = opponent_team_tactics['attacking_width'] > 70
    opponent_pressing = opponent_team_tactics['pressing_intensity'] > 70
    opponent_high_line = opponent_team_tactics['defensive_line_height'] > 70
    if diff < 0:
        tactical += "در حال باخت. "
        if minute > 60:
            tactical += "نیاز به ریسک‌پذیری بالا! افزایش عرض حمله و شدت پرس. "
            if opponent_high_line:
                tactical += "استفاده از پاس‌های بلند برای نفوذ به پشت خط دفاعی حریف. "
            if opponent_pressing:
                tactical += "تمرکز بر ضدحملات سریع. "
        else:
            tactical += "افزایش شدت پرس و فشار دفاعی. "
    elif diff > 0:
        tactical += "در حال برد. "
        if minute > 60:
            tactical += "حفظ نتیجه کلید پیروزی است. عقب‌نشینی خط دفاعی و کاهش پرس. "
        else:
            tactical += "تمرکز بر ضدحمله و کنترل بازی. "
    else:
        tactical += "بازی مساوی. "
        if minute > 70:
            tactical += "وقت برای پیروزی کم است! افزایش حمله و فشار بالا. "
        else:
            tactical += "حفظ تعادل و کنترل میانه زمین. "
    if tactical:
        advice.append(tactical)
    return advice

##
def make_substitution(team, selected, diff, current_team_tactical_settings, opponent_team_tactical_settings):
    available = [p for p in team if p['name'] not in [s['name'] for s in selected]] # Ensure we compare names as objects might be different
    available.sort(key=lambda x: get_player_overall_score(x), reverse=True)
    if not available:
        return "هیچ بازیکن ذخیره‌ای موجود نیست."

    out_player = None
    in_player = None

    # Determine substitution strategy based on score difference and tactical settings
    if diff < 0: # Losing - generally need to be more attacking
        if current_team_tactical_settings['attacking_width'] < 60: # If current team is playing narrow
            out_player = min([p for p in selected if p['pos'] in ["MID", "DEF"]], key=lambda x: get_player_overall_score(x), default=None)
            in_player = next((p for p in available if p['pos'] == "FWD"), None)
            if not in_player: # If no FWD available, try an attacking MID
                in_player = next((p for p in available if p['pos'] == "MID" and get_player_overall_score(p) > get_player_overall_score(out_player)), None)
        elif current_team_tactical_settings['pressing_intensity'] < 50: # If current team is not pressing much
            out_player = min([p for p in selected if p['pos'] in ["MID"]], key=lambda x: get_player_overall_score(x), default=None)
            in_player = next((p for p in available if p['pos'] == "MID" and get_player_overall_score(p) > get_player_overall_score(out_player)), None) # Try to bring in a more energetic midfielder
        else: # Default losing substitution
            out_player = min([p for p in selected if p['pos'] in ["MID", "DEF"]], key=lambda x: get_player_overall_score(x), default=None)
            in_player = next((p for p in available if p['pos'] == "FWD"), None)

    elif diff > 0: # Winning - generally need to be more defensive or control game
        if current_team_tactical_settings['defensive_line_height'] > 40: # If current team has a high defensive line
            out_player = min([p for p in selected if p['pos'] in ["FWD", "MID"]], key=lambda x: get_player_overall_score(x), default=None)
            in_player = next((p for p in available if p['pos'] == "DEF"), None)
        elif current_team_tactical_settings['counter_attack'] and opponent_team_tactical_settings['pressing_intensity'] > 60: # If counter-attacking and opponent presses high
            out_player = min([p for p in selected if p['pos'] in ["FWD"]], key=lambda x: get_player_overall_score(x), default=None)
            in_player = next((p for p in available if p['pos'] == "FWD" and p['physical'].get('speed', 0) > 70), None) # Bring in a fast forward for counter
        else: # Default winning substitution
            out_player = min([p for p in selected if p['pos'] in ["MID", "FWD"]], key=lambda x: get_player_overall_score(x), default=None)
            in_player = next((p for p in available if p['pos'] == "DEF"), None)

    else: # Drawing - try to change the dynamic
        if current_team_tactical_settings['attacking_width'] < 50 and opponent_team_tactical_settings['defensive_line_height'] > 60: # If current team is narrow and opponent has high line
            out_player = min([p for p in selected if p['pos'] == "MID"], key=lambda x: get_player_overall_score(x), default=None)
            in_player = next((p for p in available if p['pos'] == "FWD"), None)
        elif current_team_tactical_settings['pressing_intensity'] < 50 and opponent_team_tactical_settings['attacking_width'] > 60: # If current team is not pressing and opponent is wide
            out_player = min([p for p in selected if p['pos'] == "FWD"], key=lambda x: get_player_overall_score(x), default=None)
            in_player = next((p for p in available if p['pos'] == "MID" and p['technical'].get('defense', 0) > 60), None) # Bring in a more defensive midfielder
        else: # Default drawing substitution
            out_player = min(selected, key=lambda x: get_player_overall_score(x), default=None)
            in_player = next((p for p in available if p['pos'] == out_player['pos']), None)

    if out_player and in_player:
        return f"🔁 تعویض: {out_player['name']} ({out_player['pos']}) ↔ {in_player['name']} ({in_player['pos']})"
    return "🔁 تعویض انجام نشد. بازیکن مناسب پیدا نشد."

# Global variable to track if get_player_overall_score has been overwritten
_original_get_player_overall_score = None

def get_player_overall_score(player):
    global _original_get_player_overall_score
    if _original_get_player_overall_score is None:
        _original_get_player_overall_score = get_player_overall_score
    elif _original_get_player_overall_score != get_player_overall_score:
        print(f"[ERROR] get_player_overall_score has been overwritten!")
        print(f"[ERROR] Original: {_original_get_player_overall_score}")
        print(f"[ERROR] Current: {get_player_overall_score}")
        print(f"[ERROR] Current type: {type(get_player_overall_score)}")
        raise TypeError("get_player_overall_score function has been overwritten")
    try:
        # Re-using the logic from calculate_team_strength for individual player score
        # Physical attributes (25% weight)
        physical_score = (
            player['physical'].get('speed', 0) * 0.3 +
            player['physical'].get('stamina', 0) * 0.3 +
            player['physical'].get('strength', 0) * 0.2 +
            player['physical'].get('agility', 0) * 0.2
        ) * 0.25 # Adjusted weight
        
        # Technical attributes (30% weight)
        technical_score = (
            player['technical'].get('shooting', 0) * 0.2 +
            player['technical'].get('passing', 0) * 0.2 +
            player['technical'].get('dribbling', 0) * 0.15 +
            player['technical'].get('ball_control', 0) * 0.15 +
            player['technical'].get('defense', 0) * 0.15 +
            player['technical'].get('tackling', 0) * 0.15
        ) * 0.30 # Adjusted weight
        
        # Mental attributes (25% weight)
        mental_score = (
            player['mental'].get('vision', 0) * 0.3 +
            player['mental'].get('decision_making', 0) * 0.3 +
            player['mental'].get('leadership', 0) * 0.2 +
            player['mental'].get('composure', 0) * 0.2
        ) * 0.25 # Adjusted weight

        # Advanced attributes (20% weight) - NEW
        advanced_score = (
            player['advanced'].get('work_rate', 0) * 0.25 +
            player['advanced'].get('temperament', 0) * 0.15 +
            player['advanced'].get('crossing', 0) * 0.15 +
            player['advanced'].get('heading', 0) * 0.10 +
            player['advanced'].get('positioning_sense', 0) * 0.20 +
            player['advanced'].get('aggression', 0) * 0.15
        ) * 0.20 # New weight for advanced attributes
        
        # Apply fitness and form modifiers (if applicable, assuming 100 for now or pass them in)
        fitness_modifier = player.get('fitness', 100) / 100
        form_modifier = player.get('form', 100) / 100
        
        # Apply fatigue modifier - NEW
        # Fatigue ranges from 0 to 100. Higher fatigue means lower modifier.
        fatigue_modifier = 1.0 - (player.get('fatigue', 0.0) / 100.0) # 0 fatigue = 1.0 modifier, 100 fatigue = 0.0 modifier
        
        overall_score = (physical_score + technical_score + mental_score + advanced_score) * fitness_modifier * form_modifier * fatigue_modifier
        return overall_score
    except Exception as e:
        print(f"[ERROR] Exception in get_player_overall_score for {player.get('name', 'Unknown')}: {e}")
        print(f"[ERROR] Exception type: {type(e)}")
        import traceback
        print(f"[ERROR] Full traceback:")
        traceback.print_exc()
        raise

def calculate_player_ratings(players):
    """Calculate match ratings for each player based on their performance."""
    for player in players:
        # Initialize rating at 6.0 (average performance)
        rating = 6.0
        
        # Add points for positive actions
        rating += player['stats'].get('goals', 0) * 1.0  # Each goal adds 1.0
        rating += player['stats'].get('assists', 0) * 0.8  # Each assist adds 0.8
        rating += player['stats'].get('passes_completed', 0) * 0.01  # Each completed pass adds 0.01
        rating += player['stats'].get('tackles_won', 0) * 0.5  # Each successful tackle adds 0.5
        rating += player['stats'].get('interceptions', 0) * 0.3  # Each interception adds 0.3
        rating += player['stats'].get('shots_on_target', 0) * 0.2  # Each shot on target adds 0.2
        
        # Subtract points for negative actions
        rating -= player['stats'].get('fouls', 0) * 0.2  # Each foul subtracts 0.2
        rating -= player['stats'].get('yellow_cards', 0) * 0.3  # Each yellow card subtracts 0.3
        rating -= player['stats'].get('red_card', 0) * 1.0  # Red card subtracts 1.0
        
        # Position-specific bonuses
        if player['pos'] == 'GK':
            # Goalkeeper specific stats
            rating += player['stats'].get('saves', 0) * 0.3
            rating -= player['stats'].get('goals_conceded', 0) * 0.5
        elif player['pos'] == 'DEF':
            # Defender specific stats
            rating += player['stats'].get('clearances', 0) * 0.2
            rating += player['stats'].get('blocks', 0) * 0.3
        elif player['pos'] == 'MID':
            # Midfielder specific stats
            rating += player['stats'].get('key_passes', 0) * 0.2
            rating += player['stats'].get('dribbles_completed', 0) * 0.2
        elif player['pos'] == 'FWD':
            # Forward specific stats
            rating += player['stats'].get('chances_created', 0) * 0.2
            rating += player['stats'].get('shots_on_target', 0) * 0.3
        
        # Apply fatigue penalty
        fatigue_penalty = player.get('fatigue', 0.0) * 0.02  # 2% penalty per fatigue point
        rating -= fatigue_penalty
        
        # Ensure rating stays within 1.0 to 10.0 range
        player['match_rating'] = min(10.0, max(1.0, rating))

# New Event Functions for Approach 3

def simulate_dribble_event(player, opponent, team_strength, opponent_strength, ball_location):
    # Calculate dribble success probability
    dribble_success = (
        player['technical'].get('dribbling', 0) * 0.4 +
        player['physical'].get('agility', 0) * 0.3 +
        player['mental'].get('composure', 0) * 0.3
    ) / 100.0

    dribble_success *= (1.0 - player.get('fatigue', 0.0) / 100.0)

    # Opponent's defensive attributes affect dribble success
    opponent_defense = (
        opponent['technical'].get('defense', 0) * 0.5 +
        opponent['technical'].get('tackling', 0) * 0.5
    ) / 100.0
    dribble_success *= (1.0 - opponent_defense * 0.4) # Reduce success by up to 40% based on opponent defense
    
    # FIXED: Protect against division by zero in strength ratio calculation
    total_strength = team_strength + opponent_strength
    if total_strength > 0:
        strength_ratio = team_strength / total_strength
    else:
        strength_ratio = 0.5  # Neutral value when both teams have zero strength
    dribble_success *= (0.8 + 0.4 * strength_ratio)

    return random.random() < dribble_success

def simulate_interception_event(player, opponent_player, team_strength, opponent_strength, ball_location):
    # Calculate interception success probability
    interception_success = (
        player['technical'].get('defense', 0) * 0.4 +
        player['mental'].get('vision', 0) * 0.3 +
        player['advanced'].get('positioning_sense', 0) * 0.3
    ) / 100.0

    interception_success *= (1.0 - player.get('fatigue', 0.0) / 100.0)

    # Opponent's passing attributes affect interception success
    opponent_passing = opponent_player['technical'].get('passing', 0) / 100.0
    interception_success *= (1.0 - opponent_passing * 0.3) # Reduce success by up to 30% based on opponent passing

    # FIXED: Protect against division by zero in strength ratio calculation
    total_strength = team_strength + opponent_strength
    if total_strength > 0:
        strength_ratio = team_strength / total_strength
    else:
        strength_ratio = 0.5  # Neutral value when both teams have zero strength
    interception_success *= (0.8 + 0.4 * strength_ratio)

    return random.random() < interception_success

def simulate_foul_event(player, opponent, team_strength, opponent_strength, ball_location):
    # Calculate foul probability based on aggression and tackling
    foul_probability = (
        player['advanced'].get('aggression', 0) * 0.6 +
        player['technical'].get('tackling', 0) * 0.4
    ) / 100.0

    foul_probability *= (1.0 - player.get('fatigue', 0.0) / 100.0)

    # FIXED: Protect against division by zero in strength ratio calculation
    total_strength = team_strength + opponent_strength
    if total_strength > 0:
        strength_ratio = team_strength / total_strength
    else:
        strength_ratio = 0.5  # Neutral value when both teams have zero strength
    foul_probability *= (0.8 + 0.4 * strength_ratio)

    return random.random() < foul_probability

def safe_random_choice(sequence, debug_message="Attempting random.choice on sequence."):
    if not sequence:
        return None
    # print(f"DEBUG: {debug_message} - Sequence has {len(sequence)} elements. Choosing random element.")
    return random.choice(sequence)

# Utility to create a fully validated dummy player

def make_dummy_player(name="Dummy", pos="DEF"):
    player_data = {
        'name': name,
        'pos': pos,
        'age': 25,
        'number': 1,
        'physical': {k: 0 for k in ATTRIBUTE_RULES['physical']},
        'technical': {k: 0 for k in ATTRIBUTE_RULES['technical']},
        'mental': {k: 0 for k in ATTRIBUTE_RULES['mental']},
        'advanced': {k: 0 for k in ATTRIBUTE_RULES['advanced']},
        'fitness': 100,
        'form': 100,
        'injury_proneness': 50,
        'discipline': 50
    }
    return validate_player_data(player_data)

# Utility to validate all players in a team

def validate_team_players(players):
    return [validate_player_data(p) for p in players]

def ensure_prep_settings(settings):
    if not isinstance(settings, dict):
        # print('DEBUG: ensure_prep_settings input:', settings)
        settings = {}
    if 'training_regime' not in settings:
        # print('DEBUG: training_regime missing, setting default')
        settings['training_regime'] = 'متعادل'
    if 'training_duration' not in settings:
        # print('DEBUG: training_duration missing, setting default')
        settings['training_duration'] = 'متوسط'
    # print('DEBUG: ensure_prep_settings output:', settings)
    return settings

def select_random_element(sequence, debug_message=""):
    if not sequence:
        # print(f"DEBUG: {debug_message} - Sequence is empty. Returning None.")
        return None
    # print(f"DEBUG: {debug_message} - Sequence has {len(sequence)} elements. Choosing random element.")
    return random.choice(sequence)

def simulate_pass_event(player, opponent, team_strength, opponent_strength, ball_location):
    # Calculate pass success probability based on player attributes and game state
    pass_success = (
        player['technical'].get('passing', 0) * 0.5 +
        player['technical'].get('ball_control', 0) * 0.3 +
        player['mental'].get('vision', 0) * 0.2
    ) / 100.0

    pass_success *= (1.0 - player.get('fatigue', 0.0) / 100.0)

    # Opponent's defensive attributes affect pass success
    opponent_defense = (
        opponent['technical'].get('defense', 0) * 0.6 +
        opponent['mental'].get('positioning', 0) * 0.4
    ) / 100.0
    pass_success *= (1.0 - opponent_defense * 0.3) # Reduce success by up to 30% based on opponent defense

    # FIXED: Protect against division by zero in strength ratio calculation
    total_strength = team_strength + opponent_strength
    if total_strength > 0:
        strength_ratio = team_strength / total_strength
    else:
        strength_ratio = 0.5  # Neutral value when both teams have zero strength
    pass_success *= (0.8 + 0.4 * strength_ratio)

    return random.random() < pass_success

def simulate_tackle_event(player, opponent, team_strength, opponent_strength):
    # Calculate tackle success probability
    tackle_success = (
        player['technical'].get('tackling', 0) * 0.5 +
        player['technical'].get('defense', 0) * 0.3 +
        player['physical'].get('strength', 0) * 0.2
    ) / 100.0

    tackle_success *= (1.0 - player.get('fatigue', 0.0) / 100.0)

    # Opponent's dribbling affects tackle success
    opponent_dribbling = opponent['technical'].get('dribbling', 0) / 100.0
    tackle_success *= (1.0 - opponent_dribbling * 0.4) # Reduce success by up to 40% based on opponent dribbling

    # FIXED: Protect against division by zero in strength ratio calculation
    total_strength = team_strength + opponent_strength
    if total_strength > 0:
        strength_ratio = team_strength / total_strength
    else:
        strength_ratio = 0.5  # Neutral value when both teams have zero strength
    tackle_success *= (0.8 + 0.4 * strength_ratio)

    return random.random() < tackle_success

def simulate_shot_event(player, team_strength, opponent_strength, ball_location):
    # Calculate shot success probability
    shot_success = (
        player['technical'].get('shooting', 0) * 0.5 +
        player['technical'].get('ball_control', 0) * 0.3 +
        player['mental'].get('composure', 0) * 0.2
    ) / 100.0

    shot_success *= (1.0 - player.get('fatigue', 0.0) / 100.0)

    # FIXED: Protect against division by zero in strength ratio calculation
    total_strength = team_strength + opponent_strength
    if total_strength > 0:
        strength_ratio = team_strength / total_strength
    else:
        strength_ratio = 0.5  # Neutral value when both teams have zero strength
    shot_success *= (0.8 + 0.4 * strength_ratio)

    # Determine shot outcome
    if random.random() < shot_success * 0.3:  # 30% of successful shots are goals
        return "goal"
    elif random.random() < shot_success * 0.7:  # 70% of successful shots are on target
        return "on_target"
    else:
        return "off_target"

def validate_player_for_simulation(player):
    """
    Comprehensive validation of a player for simulation.
    Returns (is_valid, error_message)
    """
    if not isinstance(player, dict):
        return False, f"Player is not a dictionary: {type(player)}"
    
    # Check required top-level attributes
    required_attrs = ['name', 'pos', 'physical', 'technical', 'mental', 'advanced']
    for attr in required_attrs:
        if attr not in player:
            return False, f"Player missing required attribute: {attr}"
    
    # Check that attribute categories are dictionaries
    attr_categories = ['physical', 'technical', 'mental', 'advanced']
    for category in attr_categories:
        if not isinstance(player[category], dict):
            return False, f"Player {category} attribute is not a dictionary: {type(player[category])}"
    
    # Check for zero or missing values in critical attributes
    critical_attrs = {
        'physical': ['speed', 'stamina', 'strength', 'agility'],
        'technical': ['passing', 'shooting', 'dribbling', 'tackling', 'ball_control', 'defense'],
        'mental': ['vision', 'decision_making', 'composure'],
        'advanced': ['work_rate', 'positioning_sense']
    }
    
    total_score = 0
    for category, attrs in critical_attrs.items():
        for attr in attrs:
            value = player[category].get(attr, 0)
            if not isinstance(value, (int, float)):
                return False, f"Player {category}.{attr} is not numeric: {value}"
            total_score += value
    
    # If total score is too low, the player is essentially useless
    if total_score < 50:  # Very low threshold
        return False, f"Player has extremely low attributes (total: {total_score})"
    
    return True, "Valid player"

def validate_team_for_simulation(players, team_name="Unknown"):
    """
    Validate an entire team for simulation.
    Returns (is_valid, valid_players, error_message)
    """
    if not players:
        return False, [], f"{team_name}: No players provided"
    
    if len(players) < 11:
        return False, [], f"{team_name}: Not enough players ({len(players)} < 11)"
    
    valid_players = []
    invalid_count = 0
    has_real_gk = False
    for i, player in enumerate(players):
        is_valid, error_msg = validate_player_for_simulation(player)
        if is_valid:
            valid_players.append(player)
            if player.get('pos') == 'GK' and not player['name'].startswith('Dummy'):
                has_real_gk = True
        else:
            invalid_count += 1
            print(f"[WARNING] {team_name} player {i} ({player.get('name', 'Unknown')}) invalid: {error_msg}")
    if len(valid_players) < 11:
        return False, valid_players, f"{team_name}: Not enough valid players ({len(valid_players)} < 11, {invalid_count} invalid)"
    # Check for at least one GK (real or dummy)
    has_gk = any(p.get('pos') == 'GK' for p in valid_players)
    if not has_gk:
        return False, valid_players, f"{team_name}: No goalkeeper (GK) in selected 11 players"
    # If only dummy GK, allow but warn
    if not has_real_gk:
        return True, valid_players, f"{team_name}: No real goalkeeper (GK) in selected 11 players. A dummy GK will be used."
    print(f"[INFO] {team_name}: {len(valid_players)} valid players out of {len(players)} total")
    return True, valid_players, f"{team_name}: {len(valid_players)} valid players ready for simulation"

class OppositionAnalyzer:
    def __init__(self):
        self.playing_styles = {
            'possession': 'تسلط بر توپ',
            'counter_attack': 'ضدحمله',
            'pressing': 'پرس بالا',
            'defensive': 'تدافعی',
            'attacking': 'هجومی'
        }
    
    def analyze_opponent(self, opponent_players, opponent_tactics):
        """
        Analyze opponent's style and suggest counter-tactics
        """
        analysis = {
            'style': self.detect_playing_style(opponent_players, opponent_tactics),
            'key_players': self.identify_key_players(opponent_players),
            'weaknesses': self.find_weaknesses(opponent_players),
            'counter_tactics': [],
            'risk_level': 'medium'
        }
        
        # Generate counter-tactics based on analysis
        analysis['counter_tactics'] = self.suggest_counter_tactics(analysis)
        
        return analysis
    
    def detect_playing_style(self, players, tactics):
        """Detect opponent's playing style"""
        # Analyze tactical settings
        pressing_intensity = tactics.get('pressing_intensity', 50)
        attacking_width = tactics.get('attacking_width', 50)
        defensive_line = tactics.get('defensive_line_height', 50)
        
        # Analyze player attributes
        avg_speed = sum(p['physical'].get('speed', 0) for p in players) / len(players)
        avg_passing = sum(p['technical'].get('passing', 0) for p in players) / len(players)
        avg_defense = sum(p['technical'].get('defense', 0) for p in players) / len(players)
        
        # Determine style based on analysis
        if pressing_intensity > 70:
            return 'pressing'
        elif attacking_width > 70 and avg_speed > 75:
            return 'counter_attack'
        elif avg_passing > 80 and pressing_intensity < 40:
            return 'possession'
        elif defensive_line < 30 and avg_defense > 80:
            return 'defensive'
        else:
            return 'attacking'
    
    def identify_key_players(self, players):
        """Identify opponent's key players"""
        key_players = []
        
        for player in players:
            overall_score = get_player_overall_score(player)
            if overall_score > 80:  # High-rated players
                key_players.append({
                    'name': player['name'],
                    'position': player['pos'],
                    'rating': overall_score,
                    'threat_level': 'high' if overall_score > 85 else 'medium'
                })
        
        return sorted(key_players, key=lambda x: x['rating'], reverse=True)[:3]
    
    def find_weaknesses(self, players):
        """Find opponent's weaknesses"""
        weaknesses = []
        
        # Analyze team composition
        positions = [p['pos'] for p in players]
        if positions.count('DEF') < 3:
            weaknesses.append('دفاع ضعیف - تعداد مدافعان کم')
        
        # Analyze average attributes
        avg_speed = sum(p['physical'].get('speed', 0) for p in players) / len(players)
        avg_stamina = sum(p['physical'].get('stamina', 0) for p in players) / len(players)
        
        if avg_speed < 60:
            weaknesses.append('سرعت پایین - مناسب برای ضدحمله')
        if avg_stamina < 65:
            weaknesses.append('استقامت پایین - مناسب برای پرس بالا')
        
        return weaknesses
    
    def suggest_counter_tactics(self, analysis):
        """Suggest counter-tactics based on opponent analysis"""
        counter_tactics = []
        
        if analysis['style'] == 'pressing':
            counter_tactics.extend([
                'استفاده از پاس‌های بلند برای دور زدن پرس',
                'تمرکز بر ضدحمله سریع',
                'حفظ فاصله مناسب بین بازیکنان'
            ])
        elif analysis['style'] == 'possession':
            counter_tactics.extend([
                'پرس بالا برای قطع پاس‌های حریف',
                'تمرکز بر بازپس‌گیری سریع توپ',
                'استفاده از ضدحمله'
            ])
        elif analysis['style'] == 'counter_attack':
            counter_tactics.extend([
                'کنترل مالکیت توپ',
                'پاس‌های کوتاه و حفظ توپ',
                'اجتناب از دادن توپ به حریف'
            ])
        elif analysis['style'] == 'defensive':
            counter_tactics.extend([
                'افزایش عرض حمله',
                'استفاده از پاس‌های عرضی',
                'شوت از فاصله دور'
            ])
        
        # Add specific tactics for key players
        for player in analysis['key_players']:
            if player['threat_level'] == 'high':
                counter_tactics.append(f"مراقب {player['name']} ({player['position']}) باشید")
        
        return counter_tactics

##
def advanced_tactical_advice(minute, diff, current_team_tactics, opponent_team_tactics, team_name, match_stats, players):
    advice = []
    header = f"⏱ دقیقه {minute} - {team_name}"
    advice.append(header)
    # --- آمار کلیدی ---
    if match_stats.get('possession', 50) < 45:
        advice.append("مالکیت توپ پایین است. توصیه به پاس کوتاه و حفظ توپ.")
    if match_stats.get('shots_on_target', 0) < 3 and minute > 30:
        advice.append("شوت در چارچوب کم است. توصیه به افزایش حمله یا تعویض بازیکن هجومی.")
    # خستگی بازیکنان
    tired_players = [p for p in players if p.get('fatigue', 0) > 70]
    if tired_players:
        advice.append(f"بازیکنان خسته: {', '.join([p.get('name', '---') for p in tired_players])}. توصیه به تعویض.")
    # کارت‌ها
    yellow_cards = [p for p in players if p.get('yellow_cards', 0) > 0]
    if len(yellow_cards) > 2:
        advice.append("تعداد کارت زرد زیاد است. مراقب اخراج باشید.")
    # وضعیت کلی بازی (برد/باخت/مساوی) و تاکتیک‌های فعلی
    tactical = ""
    opponent_attacking = opponent_team_tactics['attacking_width'] > 70
    opponent_pressing = opponent_team_tactics['pressing_intensity'] > 70
    opponent_high_line = opponent_team_tactics['defensive_line_height'] > 70
    if diff < 0:
        tactical += "در حال باخت. "
        if minute > 60:
            tactical += "نیاز به ریسک‌پذیری بالا! افزایش عرض حمله و شدت پرس. "
            if opponent_high_line:
                tactical += "استفاده از پاس‌های بلند برای نفوذ به پشت خط دفاعی حریف. "
            if opponent_pressing:
                tactical += "تمرکز بر ضدحملات سریع. "
        else:
            tactical += "افزایش شدت پرس و فشار دفاعی. "
    elif diff > 0:
        tactical += "در حال برد. "
        if minute > 60:
            tactical += "حفظ نتیجه کلید پیروزی است. عقب‌نشینی خط دفاعی و کاهش پرس. "
        else:
            tactical += "تمرکز بر ضدحمله و کنترل بازی. "
    else:
        tactical += "بازی مساوی. "
        if minute > 70:
            tactical += "وقت برای پیروزی کم است! افزایش حمله و فشار بالا. "
        else:
            tactical += "حفظ تعادل و کنترل میانه زمین. "
    if tactical:
        advice.append(tactical)
    return advice

# Advanced Reporting System for Football Simulation
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import numpy as np
from datetime import datetime
import json

class AdvancedReportingSystem:
    def __init__(self):
        self.match_events = []
        self.player_performance = {}
        self.tactical_analysis = {}
        self.match_timeline = []
        
    def add_match_event(self, minute, event_type, description, team, players_involved=None, tactical_context=None):
        """Add a significant match event to the timeline"""
        event = {
            'minute': minute,
            'type': event_type,
            'description': description,
            'team': team,
            'players': players_involved or [],
            'tactical_context': tactical_context or {}
        }
        self.match_timeline.append(event)
        
    def track_player_performance(self, player_name, action_type, success=True, value=1):
        """Track individual player performance during the match"""
        if player_name not in self.player_performance:
            self.player_performance[player_name] = {
                'goals': 0, 'assists': 0, 'shots': 0, 'shots_on_target': 0,
                'passes': 0, 'passes_completed': 0, 'tackles': 0, 'tackles_won': 0,
                'interceptions': 0, 'fouls': 0, 'yellow_cards': 0, 'red_cards': 0,
                'dribbles': 0, 'dribbles_completed': 0, 'clearances': 0, 'blocks': 0,
                'saves': 0, 'goals_conceded': 0, 'key_passes': 0, 'chances_created': 0,
                'possession_time': 0, 'distance_covered': 0, 'rating': 6.0
            }
        
        if action_type in self.player_performance[player_name]:
            self.player_performance[player_name][action_type] += value
            
    def analyze_tactical_effectiveness(self, team_name, tactics, match_stats, opponent_stats):
        """Analyze how well tactics worked during the match"""
        analysis = {
            'possession_control': 0,
            'attacking_efficiency': 0,
            'defensive_solidity': 0,
            'transition_play': 0,
            'set_piece_performance': 0,
            'tactical_adaptations': []
        }
        
        # Analyze possession control
        possession = match_stats.get('possession', 50)
        pressing_intensity = tactics.get('pressing_intensity', 50)
        if possession > 55 and pressing_intensity > 60:
            analysis['possession_control'] = 8
        elif possession > 50:
            analysis['possession_control'] = 6
        else:
            analysis['possession_control'] = 4
            
        # Analyze attacking efficiency
        shots = match_stats.get('shots', 0)
        goals = match_stats.get('goals', 0)
        if shots > 0:
            conversion_rate = (goals / shots) * 100
            if conversion_rate > 20:
                analysis['attacking_efficiency'] = 9
            elif conversion_rate > 15:
                analysis['attacking_efficiency'] = 7
            elif conversion_rate > 10:
                analysis['attacking_efficiency'] = 5
            else:
                analysis['attacking_efficiency'] = 3
                
        # Analyze defensive solidity
        goals_conceded = opponent_stats.get('goals', 0)
        if goals_conceded == 0:
            analysis['defensive_solidity'] = 9
        elif goals_conceded == 1:
            analysis['defensive_solidity'] = 7
        elif goals_conceded == 2:
            analysis['defensive_solidity'] = 5
        else:
            analysis['defensive_solidity'] = 3
            
        return analysis
        
    def generate_comprehensive_report(self, team1_name, team2_name, team1_players, team2_players, 
                                    team1_tactics, team2_tactics, match_stats, final_score, advice_log):
        """Generate a comprehensive match report with multiple sections"""
        
        # Calculate player ratings
        self.calculate_final_player_ratings(team1_players + team2_players)
        
        # Analyze tactical effectiveness
        team1_analysis = self.analyze_tactical_effectiveness(team1_name, team1_tactics, 
                                                           match_stats['team1'], match_stats['team2'])
        team2_analysis = self.analyze_tactical_effectiveness(team2_name, team2_tactics, 
                                                           match_stats['team2'], match_stats['team1'])
        
        report = {
            'match_summary': self.generate_match_summary(team1_name, team2_name, final_score, match_stats),
            'player_performance': self.generate_player_performance_report(team1_players, team2_players),
            'tactical_analysis': self.generate_tactical_analysis(team1_name, team2_name, 
                                                               team1_tactics, team2_tactics, 
                                                               team1_analysis, team2_analysis),
            'key_moments': [], # Return an empty list to prevent crashes
            'statistics_comparison': self.generate_statistics_comparison(match_stats),
            'coaching_recommendations': self.generate_coaching_recommendations(team1_analysis, team2_analysis, advice_log),
            'formation_analysis': self.generate_formation_analysis(team1_players, team2_players, team1_tactics, team2_tactics)
        }
        
        return report
        
    def calculate_final_player_ratings(self, all_players):
        """Calculate final match ratings for all players"""
        for player in all_players:
            if player['name'] in self.player_performance:
                stats = self.player_performance[player['name']]
                rating = 6.0  # Base rating
                
                # Add points for positive actions
                rating += stats['goals'] * 1.0
                rating += stats['assists'] * 0.8
                rating += stats['shots_on_target'] * 0.2
                rating += stats['passes_completed'] * 0.01
                rating += stats['tackles_won'] * 0.5
                rating += stats['interceptions'] * 0.3
                rating += stats['dribbles_completed'] * 0.2
                rating += stats['key_passes'] * 0.3
                rating += stats['clearances'] * 0.1
                rating += stats['blocks'] * 0.2
                rating += stats['saves'] * 0.3
                
                # Subtract points for negative actions
                rating -= stats['fouls'] * 0.2
                rating -= stats['yellow_cards'] * 0.3
                rating -= stats['red_cards'] * 1.0
                rating -= stats['goals_conceded'] * 0.5
                
                # Position-specific bonuses
                if player['pos'] == 'GK':
                    rating += stats['saves'] * 0.2
                elif player['pos'] == 'DEF':
                    rating += stats['clearances'] * 0.15
                    rating += stats['blocks'] * 0.25
                elif player['pos'] == 'MID':
                    rating += stats['key_passes'] * 0.25
                    rating += stats['dribbles_completed'] * 0.15
                elif player['pos'] == 'FWD':
                    rating += stats['chances_created'] * 0.2
                    rating += stats['shots_on_target'] * 0.25
                
                # Ensure rating stays within bounds
                stats['rating'] = min(10.0, max(1.0, rating))
                
    def generate_match_summary(self, team1_name, team2_name, final_score, match_stats):
        """Generate comprehensive match summary"""
        return {
            'score': f"{team1_name} {final_score['team1_goals']} - {final_score['team2_goals']} {team2_name}",
            'possession': f"{team1_name}: {match_stats['team1']['possession']}% | {team2_name}: {match_stats['team2']['possession']}%",
            'shots': f"{team1_name}: {match_stats['team1']['shots']} | {team2_name}: {match_stats['team2']['shots']}",
            'shots_on_target': f"{team1_name}: {match_stats['team1']['shots_on_target']} | {team2_name}: {match_stats['team2']['shots_on_target']}",
            'fouls': f"{team1_name}: {match_stats['team1']['fouls']} | {team2_name}: {match_stats['team2']['fouls']}",
            'cards': f"{team1_name}: {match_stats['team1']['yellow_cards']}Y {match_stats['team1']['red_cards']}R | {team2_name}: {match_stats['team2']['yellow_cards']}Y {match_stats['team2']['red_cards']}R",
            'injuries': f"{team1_name}: {match_stats['team1']['injuries']} | {team2_name}: {match_stats['team2']['injuries']}"
        }
        
    def generate_player_performance_report(self, team1_players, team2_players):
        """Generate detailed player performance report"""
        report = {'team1': [], 'team2': []}
        
        for player in team1_players:
            if player['name'] in self.player_performance:
                stats = self.player_performance[player['name']]
                report['team1'].append({
                    'name': player['name'],
                    'position': player['pos'],
                    'rating': round(stats['rating'], 1),
                    'goals': stats['goals'],
                    'assists': stats['assists'],
                    'shots': stats['shots'],
                    'passes_completed': stats['passes_completed'],
                    'tackles_won': stats['tackles_won'],
                    'key_passes': stats['key_passes']
                })
                
        for player in team2_players:
            if player['name'] in self.player_performance:
                stats = self.player_performance[player['name']]
                report['team2'].append({
                    'name': player['name'],
                    'position': player['pos'],
                    'rating': round(stats['rating'], 1),
                    'goals': stats['goals'],
                    'assists': stats['assists'],
                    'shots': stats['shots'],
                    'passes_completed': stats['passes_completed'],
                    'tackles_won': stats['tackles_won'],
                    'key_passes': stats['key_passes']
                })
                
        # Sort by rating
        report['team1'].sort(key=lambda x: x['rating'], reverse=True)
        report['team2'].sort(key=lambda x: x['rating'], reverse=True)
        
        return report
        
    def generate_tactical_analysis(self, team1_name, team2_name, team1_tactics, team2_tactics, team1_analysis, team2_analysis):
        """Generate detailed tactical analysis"""
        return {
            'team1': {
                'name': team1_name,
                'formation': team1_tactics.get('formation', '4-4-2'),
                'pressing_intensity': team1_tactics.get('pressing_intensity', 50),
                'defensive_line': team1_tactics.get('defensive_line_height', 50),
                'attacking_width': team1_tactics.get('attacking_width', 50),
                'passing_style': team1_tactics.get('passing_style', 'متعادل'),
                'effectiveness': team1_analysis
            },
            'team2': {
                'name': team2_name,
                'formation': team2_tactics.get('formation', '4-4-2'),
                'pressing_intensity': team2_tactics.get('pressing_intensity', 50),
                'defensive_line': team2_tactics.get('defensive_line_height', 50),
                'attacking_width': team2_tactics.get('attacking_width', 50),
                'passing_style': team2_tactics.get('passing_style', 'متعادل'),
                'effectiveness': team2_analysis
            }
        }
        
#   def generate_key_moments_report(self):
#       """Generate report of key match moments"""
#       key_moments = []
#       for event in self.match_timeline:
#           if event['type'] in ['goal', 'red_card', 'injury', 'tactical_change']:
#               key_moments.append({
#                   'minute': event['minute'],
#                   'type': event['type'],
#                   'description': event['description'],
#                   'team': event['team']
#               })
#       return key_moments
        
    def generate_statistics_comparison(self, match_stats):
        """Generate detailed statistics comparison"""
        return {
            'possession': {
                'team1': match_stats['team1']['possession'],
                'team2': match_stats['team2']['possession']
            },
            'shots': {
                'team1': match_stats['team1']['shots'],
                'team2': match_stats['team2']['shots']
            },
            'shots_on_target': {
                'team1': match_stats['team1']['shots_on_target'],
                'team2': match_stats['team2']['shots_on_target']
            },
            'fouls': {
                'team1': match_stats['team1']['fouls'],
                'team2': match_stats['team2']['fouls']
            },
            'cards': {
                'team1': {'yellow': match_stats['team1']['yellow_cards'], 'red': match_stats['team1']['red_cards']},
                'team2': {'yellow': match_stats['team2']['yellow_cards'], 'red': match_stats['team2']['red_cards']}
            }
        }
        
    def generate_coaching_recommendations(self, team1_analysis, team2_analysis, advice_log):
        """Generate actionable coaching recommendations"""
        recommendations = []
        
        # Add existing advice from simulation (limit to 5 most important)
        if advice_log:
            recommendations.extend(advice_log[:5])
        
        # Generate focused tactical recommendations
        recommendations.append("🎯 توصیه‌های کلیدی:")
        
        # Team 1 analysis - show more detailed feedback
        if team1_analysis['attacking_efficiency'] < 5:
            recommendations.append("🔴 تیم اول: نیاز به بهبود حمله")
            recommendations.append("  • تمرکز بر شوت‌های دقیق‌تر و ایجاد فرصت‌های بهتر")
            recommendations.append("  • افزایش تعداد بازیکنان در محوطه جریمه")
        elif team1_analysis['attacking_efficiency'] > 8:
            recommendations.append("✅ تیم اول: حمله عالی - حفظ این سطح")
        elif team1_analysis['attacking_efficiency'] < 7:
            recommendations.append("🟡 تیم اول: بهبود کارایی حمله - تمرکز بر پاس‌های کلیدی")
            
        if team1_analysis['defensive_solidity'] < 5:
            recommendations.append("🔴 تیم اول: نیاز به تقویت دفاع")
            recommendations.append("  • بهبود سازماندهی دفاعی و کاهش اشتباهات")
            recommendations.append("  • تمرکز بر تکل‌های دقیق و پاکسازی توپ")
        elif team1_analysis['defensive_solidity'] > 8:
            recommendations.append("✅ تیم اول: دفاع محکم - حفظ این سطح")
        elif team1_analysis['defensive_solidity'] < 7:
            recommendations.append("🟡 تیم اول: بهبود دفاع - تمرکز بر موقعیت‌گیری")
            
        if team1_analysis['possession_control'] < 5:
            recommendations.append("🟡 تیم اول: بهبود کنترل توپ")
            recommendations.append("  • تمرکز بر حفظ توپ و پاس‌های دقیق‌تر")
            recommendations.append("  • کاهش از دست دادن توپ در میانه زمین")
        elif team1_analysis['possession_control'] > 8:
            recommendations.append("✅ تیم اول: کنترل توپ عالی!")
            
        # Team 2 analysis - show opponent insights
        if team2_analysis['attacking_efficiency'] > 7:
            recommendations.append("🟡 حریف قوی در حمله")
            recommendations.append("  • نیاز به دفاع محکم‌تر و بستن فضاهای خالی")
            recommendations.append("  • فشار روی بازیکنان کلیدی حریف")
            
        if team2_analysis['defensive_solidity'] > 7:
            recommendations.append("🟡 حریف دفاع محکمی دارد")
            recommendations.append("  • نیاز به خلاقیت بیشتر در حمله")
            recommendations.append("  • استفاده از حرکت‌های غیرمنتظره و شوت از راه دور")
            
        if team2_analysis['possession_control'] > 7:
            recommendations.append("🟡 حریف در کنترل توپ قوی است")
            recommendations.append("  • نیاز به پرس بالا و فشار روی حریف")
            recommendations.append("  • تمرکز بر ضدحمله و استفاده از فضاهای خالی")
        
        # Formation recommendations
        recommendations.append("📐 آرایش پیشنهادی:")
        recommendations.append("  • 4-4-2: متعادل و کنترل میانه زمین")
        recommendations.append("  • 4-3-3: تهاجمی و فشار بالا")
        recommendations.append("  • 3-5-2: کنترل میانه و مالکیت توپ")
        recommendations.append("  • 5-3-2: دفاعی و ضدحمله")
        
        # Training recommendations
        recommendations.append("💪 تمرینات پیشنهادی:")
        recommendations.append("  • تمرینات فنی: کنترل توپ و پاس دقیق")
        recommendations.append("  • تمرینات تاکتیکی: درک موقعیت و حرکت")
        recommendations.append("  • تمرینات فیزیکی: استقامت و سرعت")
        recommendations.append("  • تمرینات ذهنی: تصمیم‌گیری و آرامش")
        
        # Match preparation
        recommendations.append("📋 آماده‌سازی مسابقه:")
        recommendations.append("  • تحلیل حریف: شناسایی نقاط قوت و ضعف")
        recommendations.append("  • برنامه تاکتیکی: تنظیم آرایش و استراتژی")
        recommendations.append("  • آماده‌سازی ذهنی: انگیزه و تمرکز")
        
        return recommendations
        
    def generate_formation_analysis(self, team1_players, team2_players, team1_tactics, team2_tactics):
        """Analyze formation effectiveness"""
        return {
            'team1': {
                'formation': team1_tactics.get('formation', '4-4-2'),
                'players_by_position': self.count_players_by_position(team1_players),
                'strength_distribution': self.analyze_strength_distribution(team1_players)
            },
            'team2': {
                'formation': team2_tactics.get('formation', '4-4-2'),
                'players_by_position': self.count_players_by_position(team2_players),
                'strength_distribution': self.analyze_strength_distribution(team2_players)
            }
        }
        
    def count_players_by_position(self, players):
        """Count players by position"""
        counts = {'GK': 0, 'DEF': 0, 'MID': 0, 'FWD': 0}
        for player in players:
            if player['pos'] in counts:
                counts[player['pos']] += 1
        return counts
        
    def analyze_strength_distribution(self, players):
        """Analyze strength distribution across positions"""
        strengths = {'GK': [], 'DEF': [], 'MID': [], 'FWD': []}
        for player in players:
            if player['pos'] in strengths:
                strengths[player['pos']].append(get_player_overall_score(player))
                
        return {pos: {'avg': round(sum(scores)/len(scores), 1) if scores else 0, 'count': len(scores)} 
                for pos, scores in strengths.items()}

# ... existing code ...

if __name__ == "__main__":
    root = tk.Tk()
    app = FootballApp(root)
    root.mainloop()
