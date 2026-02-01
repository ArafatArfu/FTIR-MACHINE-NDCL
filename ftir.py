import customtkinter as ctk
from tkinter import filedialog, messagebox, ttk
import os
from datetime import datetime
import mysql.connector
import fitz  # PyMuPDF
import re

# --- CONFIG FILES ---
CONFIG_FILE = "ftir_machine_config.txt"
DB_CONFIG_FILE = "ftir_database_config.txt"

# --- THEME SETTINGS ---
ctk.set_appearance_mode("Dark") 
ctk.set_default_color_theme("dark-blue")

# --- FONTS CONSTANTS ---
FONT_HEADER = ("Roboto Medium", 24)
FONT_SUBHEADER = ("Roboto Medium", 16)
FONT_LABEL = ("Roboto", 12)
FONT_BUTTON = ("Roboto", 13, "bold")
FONT_ENTRY = ("Arial", 13)

class FTIRPDFApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        # Window Setup
        self.title("FTIR Analysis - © 2026 Metroo Solution Ltd")
        self.geometry("1200x800")
        self.minsize(1000, 700)
        
        self.test_code_locked = False

        # Grid Configuration
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # UI Initialization
        self.create_sidebar()
        self.create_dashboard()
        
        # Load Data & Styles
        self.load_config()
        self.apply_treeview_style()

    def create_sidebar(self):
        """Left navigation sidebar"""
        self.sidebar = ctk.CTkFrame(self, width=220, corner_radius=0)
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_rowconfigure(5, weight=1)

        # Branding
        self.logo = ctk.CTkLabel(self.sidebar, text="FTIR\nANALYTICS", 
                                 font=("Roboto", 28, "bold"), text_color="#3B8ED0")
        self.logo.grid(row=0, column=0, padx=20, pady=(30, 20))

        # Divider
        ttk.Separator(self.sidebar).grid(row=1, column=0, sticky="ew", padx=20, pady=10)

        # Buttons
        self.btn_db = self.create_sidebar_btn("⚙️  Database Config", self.open_db_config, 2)
        self.btn_save = self.create_sidebar_btn("💾  Save Machine Config", self.save_config, 3)

        # Theme Switcher at bottom
        self.theme_label = ctk.CTkLabel(self.sidebar, text="Theme Mode:", font=FONT_LABEL, anchor="w")
        self.theme_label.grid(row=6, column=0, padx=20, pady=(10, 0), sticky="w")
        
        self.theme_switch = ctk.CTkOptionMenu(self.sidebar, values=["Dark", "Light"],
                                              command=self.change_appearance_mode_event,
                                              font=FONT_LABEL, width=180)
        self.theme_switch.grid(row=7, column=0, padx=20, pady=(5, 20))

    def create_sidebar_btn(self, text, command, row):
        btn = ctk.CTkButton(self.sidebar, text=text, command=command,
                            font=FONT_BUTTON, fg_color="transparent", 
                            text_color=("gray10", "gray90"),
                            hover_color=("gray70", "gray30"),
                            anchor="w", height=40)
        btn.grid(row=row, column=0, padx=10, pady=5, sticky="ew")
        return btn

    def create_dashboard(self):
        """Main Content Area"""
        self.dashboard = ctk.CTkFrame(self, corner_radius=0, fg_color="transparent")
        self.dashboard.grid(row=0, column=1, sticky="nsew", padx=25, pady=25)
        self.dashboard.grid_rowconfigure(2, weight=1)
        self.dashboard.grid_columnconfigure(0, weight=1)

        # --- 1. Header Section ---
        header_frame = ctk.CTkFrame(self.dashboard, fg_color="transparent")
        header_frame.grid(row=0, column=0, sticky="ew", pady=(0, 20))
        
        ctk.CTkLabel(header_frame, text="FTIR Automation Dashboard", font=FONT_HEADER).pack(side="left")
        ctk.CTkLabel(header_frame, text=datetime.now().strftime("%B %d, %Y"), 
                     font=("Roboto", 12), text_color="gray").pack(side="right", anchor="s")

        # --- 2. Input Cards Section ---
        self.input_area = ctk.CTkFrame(self.dashboard, fg_color="transparent")
        self.input_area.grid(row=1, column=0, sticky="ew", pady=(0, 20))
        self.input_area.grid_columnconfigure((0, 1), weight=1)

        # Card 1: Machine Settings
        self.card_machine = self.create_input_card(self.input_area, "Machine Configuration", 0, 0)
        self.eqp_id_entry = self.add_input_field(self.card_machine, "EQP ID:", 0)
        self.test_code_entry = self.add_input_field(self.card_machine, "Test Code:", 1)

        # Card 2: User & Sample Info
        self.card_sample = self.create_input_card(self.input_area, "Sample Information", 0, 1)
        self.sample_id_entry = self.add_input_field(self.card_sample, "Sample ID (xsampleid):", 0)
        self.user_id_entry = self.add_input_field(self.card_sample, "User ID (xuser):", 1)

        # Action Button
        self.btn_extract = ctk.CTkButton(self.input_area, text="📂 SELECT FILE & PROCESS DATA", 
                                         font=("Roboto", 14, "bold"), height=50,
                                         corner_radius=8, fg_color="#106BA3", hover_color="#0D5582",
                                         command=self.select_pdfs)
        self.btn_extract.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(15, 0))

        # --- 3. Results Tab View ---
        self.tabview = ctk.CTkTabview(self.dashboard, width=500)
        self.tabview.grid(row=2, column=0, sticky="nsew")
        self.tabview._segmented_button.configure(font=FONT_BUTTON)
        
        self.tabview.add(" Analysis Results ")
        self.tabview.add(" System Logs ")

        # Tab 1: Data Table
        self.create_treeview(self.tabview.tab(" Analysis Results "))

        # Tab 2: Logs
        self.status_box = ctk.CTkTextbox(self.tabview.tab(" System Logs "), font=("Consolas", 12))
        self.status_box.pack(fill="both", expand=True, padx=5, pady=5)

    def create_input_card(self, parent, title, row, col):
        card = ctk.CTkFrame(parent, corner_radius=10)
        card.grid(row=row, column=col, sticky="nsew", padx=10, pady=5)
        card.grid_columnconfigure(1, weight=1)
        
        ctk.CTkLabel(card, text=title, font=FONT_SUBHEADER, text_color="#3B8ED0").grid(row=0, column=0, columnspan=2, sticky="w", padx=15, pady=(15, 10))
        return card

    def add_input_field(self, parent, label_text, row):
        ctk.CTkLabel(parent, text=label_text, font=FONT_LABEL).grid(row=row+1, column=0, sticky="w", padx=15, pady=5)
        entry = ctk.CTkEntry(parent, font=FONT_ENTRY, height=32, border_width=1)
        entry.grid(row=row+1, column=1, sticky="ew", padx=(5, 15), pady=5)
        return entry

    def create_treeview(self, parent_frame):
        # ORIGINAL LOGIC: Exact same column list
        columns = [
            "xeqpid", "xcode", "xsampleid", "xuser", "xcorrelation", "xresult",
            "report_location", "report_creator", "report_date", "filename",
            "unique_file_identifier", "creation_date", "analyst", "x_axis_units",
            "x_axis_start_value", "x_axis_end_value", "data_interval",
            "number_of_points", "y_axis_units", "description"
        ]
        
        tree_frame = ctk.CTkFrame(parent_frame, fg_color="transparent")
        tree_frame.pack(fill="both", expand=True)
        
        y_scroll = ttk.Scrollbar(tree_frame, orient="vertical")
        x_scroll = ttk.Scrollbar(tree_frame, orient="horizontal")

        self.tree = ttk.Treeview(tree_frame, columns=columns, show='headings', selectmode="browse",
                                 yscrollcommand=y_scroll.set, xscrollcommand=x_scroll.set)
        
        y_scroll.config(command=self.tree.yview)
        x_scroll.config(command=self.tree.xview)

        for col in columns:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=130, anchor="center")

        self.tree.grid(row=0, column=0, sticky="nsew")
        y_scroll.grid(row=0, column=1, sticky="ns")
        x_scroll.grid(row=1, column=0, sticky="ew")
        
        tree_frame.rowconfigure(0, weight=1)
        tree_frame.columnconfigure(0, weight=1)

    def apply_treeview_style(self):
        mode = ctk.get_appearance_mode()
        style = ttk.Style()
        style.theme_use("clam")
        
        if mode == "Dark":
            bg_color = "#242424"
            fg_color = "#DCE4EE"
            header_bg = "#1F1F1F"
            header_fg = "#DCE4EE"
            selected_bg = "#106BA3"
        else:
            bg_color = "#FFFFFF"
            fg_color = "#242424"
            header_bg = "#EBEBEB"
            header_fg = "#242424"
            selected_bg = "#3B8ED0"

        style.configure("Treeview", 
                        background=bg_color, 
                        foreground=fg_color, 
                        fieldbackground=bg_color, 
                        rowheight=30,
                        font=("Arial", 10))
        
        style.configure("Treeview.Heading", 
                        background=header_bg, 
                        foreground=header_fg, 
                        font=("Roboto", 10, "bold"),
                        relief="flat")
        
        style.map("Treeview", background=[('selected', selected_bg)])

    def change_appearance_mode_event(self, new_appearance_mode: str):
        ctk.set_appearance_mode(new_appearance_mode)
        self.apply_treeview_style()

    # ==========================================
    # LOGIC METHODS (ORIGINAL CODE PRESERVED)
    # ==========================================

    def load_config(self):
        if os.path.exists(CONFIG_FILE):
            with open(CONFIG_FILE, "r") as f:
                lines = f.read().splitlines()
                if len(lines) >= 1:
                    self.eqp_id_entry.insert(0, lines[0])
                    self.eqp_id_entry.configure(state="disabled")
                if len(lines) >= 2:
                    self.test_code_entry.insert(0, lines[1])
                    self.test_code_entry.configure(state="disabled")
                    self.test_code_locked = True

    def save_config(self):
        eqp_id = self.eqp_id_entry.get().strip()
        test_code = self.test_code_entry.get().strip()
        if not eqp_id or not test_code:
            messagebox.showwarning("Input Required", "Enter both EQP ID and Test Code before saving.")
            return
        with open(CONFIG_FILE, "w") as f:
            f.write(eqp_id + "\n" + test_code + "\n")
        self.eqp_id_entry.configure(state="disabled")
        self.test_code_entry.configure(state="disabled")
        self.test_code_locked = True
        self.log_status("✅ Configuration saved and locked.")

    def select_pdfs(self):
        # ORIGINAL LOGIC: File selection & Loop
        files = filedialog.askopenfilenames(filetypes=[("PDF Files", "*.pdf")])
        if not files:
            return

        xsampleid = self.sample_id_entry.get().strip()
        xuser = self.user_id_entry.get().strip()
        xeqpid = self.eqp_id_entry.get().strip()
        xcode = self.test_code_entry.get().strip()

        if not xsampleid or not xuser or not xeqpid or not xcode:
            messagebox.showwarning("Incomplete Data", "Please fill in Sample ID, User ID, EQP ID, and Test Code.")
            return

        self.tabview.set(" System Logs ")

        for filepath in files:
            filename = os.path.basename(filepath)
            self.log_status(f"🔄 Processing: {filename}...")
            try:
                with open(filepath, 'rb') as f:
                    doc = fitz.open(stream=f.read(), filetype='pdf')
                    text = "\n".join(page.get_text() for page in doc)
                    data = self.extract_pdf_data(text, xeqpid, xcode, xsampleid, xuser)
                    self.insert_to_db(data)
            except Exception as e:
                self.log_status(f"❌ Error reading {filename}: {e}")

    def extract_pdf_data(self, text, xeqpid, xcode, xsampleid, xuser):
        # ORIGINAL LOGIC: Parsing Logic maintained exactly
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        data = {}

        def get_after(label):
            for i, line in enumerate(lines):
                if line.lower().startswith(label.lower()):
                    if i + 1 < len(lines):
                        return lines[i + 1].strip()
            return None

        data["xeqpid"] = xeqpid
        data["xcode"] = xcode
        data["xsampleid"] = xsampleid
        data["xuser"] = xuser

        data["xcorrelation"] = lines[50] if len(lines) > 50 else ""
        data["xresult"] = lines[51] if len(lines) > 51 else ""

        data["report_location"] = get_after("Report Location")
        data["report_creator"] = get_after("Report Creator")
        data["report_date"] = get_after("Report Date")
        data["filename"] = get_after("Filename")
        data["unique_file_identifier"] = get_after("Unique File Identifier")
        data["creation_date"] = get_after("Creation Date")
        data["analyst"] = get_after("Analyst")
        data["x_axis_units"] = get_after("X-Axis Units")
        data["x_axis_start_value"] = get_after("X-Axis start value")
        data["x_axis_end_value"] = get_after("X-Axis end value")
        data["data_interval"] = get_after("Data interval")
        data["number_of_points"] = get_after("Number of points")
        data["y_axis_units"] = get_after("Y-Axis Units")

        desc_idx = next((i for i, line in enumerate(lines) if line.lower().startswith("description")), None)
        if desc_idx is not None:
            desc_lines = []
            j = desc_idx + 1
            while j < len(lines) and not re.match(r"Compare Results|Result Spectrum|Name\(ID\)", lines[j], re.IGNORECASE):
                desc_lines.append(lines[j])
                j += 1
            data["description"] = " ".join(desc_lines).strip()
        else:
            data["description"] = None

        return data

    def insert_to_db(self, data):
        # ORIGINAL LOGIC: Database Insertion
        try:
            with open(DB_CONFIG_FILE, "r") as f:
                host, port, user, pwd, db = f.read().splitlines()
            conn = mysql.connector.connect(host=host, port=port, user=user, password=pwd, database=db)
            cursor = conn.cursor()

            columns = list(data.keys())
            values = tuple(data[col] for col in columns)

            cursor.execute(f"""
                INSERT INTO ftir_analysis_results ({', '.join(columns)})
                VALUES ({', '.join(['%s']*len(columns))})
            """, values)

            self.tree.insert("", "end", values=values)

            conn.commit()
            conn.close()

            self.log_status(f"✅ Success: Data inserted for Sample {data['xsampleid']}")
            self.tabview.set(" Analysis Results ")
        except Exception as e:
            self.log_status(f"❌ Database Error: {e}")

    def open_db_config(self):
        # UI is new, but file read/write logic is original
        win = ctk.CTkToplevel(self)
        win.title("Database Connection")
        win.geometry("450x500")
        win.grab_set()

        ctk.CTkLabel(win, text="Database Settings", font=("Roboto Medium", 18)).pack(pady=20)
        
        entries = {}
        labels = ["Host", "Port", "User", "Password", "Database"]

        for label in labels:
            f = ctk.CTkFrame(win, fg_color="transparent")
            f.pack(fill="x", padx=30, pady=5)
            ctk.CTkLabel(f, text=label, width=100, anchor="w", font=FONT_LABEL).pack(side="left")
            ent = ctk.CTkEntry(f, show="*" if label == "Password" else None, font=FONT_ENTRY)
            ent.pack(side="left", fill="x", expand=True)
            entries[label] = ent

        if os.path.exists(DB_CONFIG_FILE):
            with open(DB_CONFIG_FILE, "r") as f:
                for label, line in zip(labels, f.read().splitlines()):
                    entries[label].insert(0, line)

        def save():
            with open(DB_CONFIG_FILE, "w") as f:
                for label in labels:
                    f.write(entries[label].get().strip() + "\n")
            messagebox.showinfo("Saved", "Configuration updated successfully.")
            win.destroy()

        ctk.CTkButton(win, text="Save Settings", command=save, font=FONT_BUTTON,
                      height=40, fg_color="#106BA3").pack(pady=30)

    def log_status(self, msg):
        now = datetime.now()
        timestamp = now.strftime("%H:%M:%S")
        log_message = f"[{timestamp}] {msg}"
        self.status_box.insert("end", log_message + "\n")
        self.status_box.see("end")

        log_file = f"log_{now.strftime('%Y-%m-%d')}.txt"
        
        # FIX APPLIED HERE: encoding="utf-8" to handle emojis
        with open(log_file, "a", encoding="utf-8") as f:
            f.write(log_message + "\n")


if __name__ == "__main__":
    app = FTIRPDFApp()
    app.mainloop()