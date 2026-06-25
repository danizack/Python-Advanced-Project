import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
from services import HolidayAPIClient, CultureGuideGenerator
from utils import compare_countries, save_to_file

# ==========================================
# FIGMA SPECIFIC DESIGN SYSTEM COLORS & FONTS
# ==========================================
COLOR_CANVAS_BG  = "#F3F4F6"  # Light gray backdrop
COLOR_CARD_SURF  = "#FFFFFF"  # Crisp white container surfaces
COLOR_PRIMARY    = "#4361EE"  # Figma vibrant interactive blue
COLOR_PRIMARY_HOV= "#3751D0"  # Darker blue button hover state
COLOR_DISABLED   = "#A5B4FC"  # Light secondary blue for loading states
COLOR_BORDER     = "#E5E7EB"  # Light dividers
COLOR_TEXT_MAIN  = "#111827"  # Deep dark text color
COLOR_TEXT_MUTED = "#4B5563"  # Muted secondary labels

FONT_FAMILY      = "Segoe UI" # Sans-serif layout
FONT_MAIN_TITLE  = (FONT_FAMILY, 18, "bold")
FONT_CARD_HEADER = (FONT_FAMILY, 12, "bold")
FONT_LABEL       = (FONT_FAMILY, 10, "bold")
FONT_BODY        = (FONT_FAMILY, 10)

class FigmaHolidayPlannerApp:
    def __init__(self, screen_window):
        # Bind the window instance to the application class layout wrapper
        self.screen = screen_window
        self.screen.configure(bg=COLOR_CANVAS_BG)

        # Initialize core service backend workers
        self.api_client = HolidayAPIClient()
        self.ai_generator = CultureGuideGenerator()
        self.loaded_holidays = []
        self.country_mapping = {
            "Nigeria": "NG", "United States": "US", "United Kingdom": "GB",
            "Canada": "CA", "Germany": "DE", "Japan": "JP", "India": "IN"
        }

        self.apply_theme_overrides()
        self.build_navigation_tabs()
        self.build_status_bar()

    def apply_theme_overrides(self):
        """Forces the Tkinter rendering platform to match Figma designs."""
        self.style = ttk.Style()
        self.style.theme_use('clam')
        
        # Configure Notebook Tab visuals
        self.style.configure("TNotebook", background=COLOR_CANVAS_BG, borderwidth=0)
        self.style.configure("TNotebook.Tab", font=(FONT_FAMILY, 11, "bold"), padding=[24, 8], background=COLOR_CARD_SURF, foreground=COLOR_TEXT_MUTED)
        self.style.map("TNotebook.Tab", background=[("selected", COLOR_CARD_SURF)], foreground=[("selected", COLOR_PRIMARY)])

    def build_navigation_tabs(self):
        """Generates the main navigation sections seen at the top of the design."""
        self.notebook = ttk.Notebook(self.screen)
        self.notebook.pack(fill='both', expand=True, padx=20, pady=15)

        # Build tab spaces
        self.explore_tab = tk.Frame(self.notebook, bg=COLOR_CANVAS_BG)
        self.compare_tab = tk.Frame(self.notebook, bg=COLOR_CANVAS_BG)
        
        self.notebook.add(self.explore_tab, text=" 📅 EXPLORE HOLIDAYS ")
        self.notebook.add(self.compare_tab, text=" ⚖️ COMPARE COUNTRIES ")

        self.construct_explore_interface()
        self.construct_compare_interface()

    # ==========================================
    # FIGMA VIEW MODULE 1: EXPLORE DASHBOARD
    # ==========================================
    def construct_explore_interface(self):
        # 1. Configuration Panel Card Container (Top White Section)
        config_card = tk.Frame(self.explore_tab, bg=COLOR_CARD_SURF, highlightbackground=COLOR_BORDER, highlightthickness=1)
        config_card.pack(fill='x', padx=15, pady=10)
        
        tk.Label(config_card, text="Configuration", font=FONT_CARD_HEADER, fg=COLOR_TEXT_MAIN, bg=COLOR_CARD_SURF).place(x=15, y=10)

        # Country Menu Elements
        tk.Label(config_card, text="Select Country", font=FONT_LABEL, fg=COLOR_TEXT_MUTED, bg=COLOR_CARD_SURF).place(x=15, y=40)
        self.exp_country_var = tk.StringVar(value="Nigeria")
        self.exp_country_menu = ttk.Combobox(config_card, textvariable=self.exp_country_var, values=list(self.country_mapping.keys()), state="readonly", font=FONT_BODY, width=28)
        self.exp_country_menu.place(x=15, y=65)

        # Year Spinbox Input Placement
        tk.Label(config_card, text="Year", font=FONT_LABEL, fg=COLOR_TEXT_MUTED, bg=COLOR_CARD_SURF).place(x=280, y=40)
        self.exp_year_var = tk.StringVar(value="2026")
        self.exp_year_entry = ttk.Spinbox(config_card, from_=2000, to=2100, textvariable=self.exp_year_var, font=FONT_BODY, width=10)
        self.exp_year_entry.place(x=280, y=65)

        # Action Execution Button Element
        self.fetch_btn = tk.Button(config_card, text="🔄 FETCH HOLIDAYS", font=(FONT_FAMILY, 10, "bold"), bg=COLOR_PRIMARY, fg="white", activebackground=COLOR_PRIMARY_HOV, activeforeground="white", relief="flat", padx=20, pady=8, command=self.fetch_holidays)
        self.fetch_btn.place(x=600, y=52)
        
        config_card.config(height=115)

        # 2. Workspace Layout Split System (Bottom Section)
        workspace_pane = tk.Frame(self.explore_tab, bg=COLOR_CANVAS_BG)
        workspace_pane.pack(fill='both', expand=True, padx=15, pady=5)

        # Left Column Layout Frame (Holiday List Card Container)
        left_col = tk.Frame(workspace_pane, bg=COLOR_CARD_SURF, highlightbackground=COLOR_BORDER, highlightthickness=1, width=380)
        left_col.pack(side="left", fill="both", expand=False)
        left_col.pack_propagate(False)

        tk.Label(left_col, text="Holiday List", font=FONT_CARD_HEADER, fg=COLOR_TEXT_MAIN, bg=COLOR_CARD_SURF).pack(anchor="w", padx=15, pady=10)
        
        # Live Search Entry field
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", self.filter_holiday_list)
        search_bar = tk.Entry(left_col, textvariable=self.search_var, font=FONT_BODY, bg=COLOR_CANVAS_BG, bd=0, highlightthickness=1, highlightbackground=COLOR_BORDER)
        search_bar.pack(fill='x', padx=15, pady=5)

        # Dynamic Listbox Components
        self.listbox_frame = tk.Frame(left_col, bg=COLOR_CARD_SURF)
        self.listbox_frame.pack(fill='both', expand=True, padx=15, pady=10)
        
        self.holiday_listbox = tk.Listbox(self.listbox_frame, font=FONT_BODY, bd=0, selectbackground=COLOR_CANVAS_BG, selectforeground=COLOR_PRIMARY, highlightthickness=0, activestyle="none")
        self.holiday_listbox.pack(side="left", fill="both", expand=True)
        self.holiday_listbox.bind('<<ListboxSelect>>', self.on_holiday_selection_changed)

        scrollbar = ttk.Scrollbar(self.listbox_frame, orient="vertical", command=self.holiday_listbox.yview)
        scrollbar.pack(side="right", fill="y")
        self.holiday_listbox.config(yscrollcommand=scrollbar.set)

        self.ai_btn = tk.Button(left_col, text="GENERATE CULTURAL AI GUIDE", font=(FONT_FAMILY, 10, "bold"), bg=COLOR_DISABLED, fg="white", state="disabled", relief="flat", pady=10, command=self.run_ai_insight_generation)
        self.ai_btn.pack(fill='x', padx=15, pady=10)

        tk.Label(left_col, text="✔ Double-Click a Holiday to view details", font=(FONT_FAMILY, 9), fg=COLOR_TEXT_MUTED, bg=COLOR_CARD_SURF).pack(pady=5)

        # Right Column Layout Frame (AI Insights Display Dashboard)
        self.right_col = tk.Frame(workspace_pane, bg=COLOR_CARD_SURF, highlightbackground=COLOR_BORDER, highlightthickness=1)
        self.right_col.pack(side="right", fill="both", expand=True, padx=(15, 0))
        
        self.build_empty_dashboard_view("Select a holiday from the left calendar directory panel.")

    def build_empty_dashboard_view(self, messaging):
        """Clears old content layouts inside active display regions."""
        for widget in self.right_col.winfo_children():
            widget.destroy()
        placeholder = tk.Label(self.right_col, text=messaging, font=FONT_BODY, fg=COLOR_TEXT_MUTED, bg=COLOR_CARD_SURF)
        placeholder.pack(expand=True)

    # ==========================================
    # LOGIC PROCESSING HANDLERS
    # ==========================================
    def fetch_holidays(self):
        country_name = self.exp_country_var.get()
        code = self.country_mapping[country_name]
        year = self.exp_year_var.get()

        self.update_status_indicator(f"⏳ Synchronizing {country_name} calendar tables via remote API...", COLOR_PRIMARY)
        
        try:
            self.holiday_listbox.delete(0, tk.END)
            country_obj = self.api_client.get_holidays(code, year)
            self.loaded_holidays = country_obj.holidays
            
            self.repopulate_listbox_elements(self.loaded_holidays)
            self.build_empty_dashboard_view(f"System loaded {len(self.loaded_holidays)} results. Select an element to query Gemini Insights.")
            self.update_status_indicator("✔ Calendar mapping parsed successfully.", "green")
            
        except Exception as e:
            messagebox.showerror("Validation Checklist Alert", str(e))
            self.update_status_indicator("❌ Data collection process failed.", "red")

    def repopulate_listbox_elements(self, target_dataset):
        self.holiday_listbox.delete(0, tk.END)
        for h in target_dataset:
            self.holiday_listbox.insert(tk.END, f" {h.date} | {h.name} ({h.holiday_type})")

    def filter_holiday_list(self, *args):
        query = self.search_var.get().lower().strip()
        if not query:
            self.repopulate_listbox_elements(self.loaded_holidays)
            return
        filtered = [h for h in self.loaded_holidays if query in h.name.lower() or query in h.date]
        self.repopulate_listbox_elements(filtered)

    def on_holiday_selection_changed(self, event):
        selection = self.holiday_listbox.curselection()
        if selection:
            self.ai_btn.config(state="normal", bg=COLOR_PRIMARY)

    def run_ai_insight_generation(self):
        selection = self.holiday_listbox.curselection()
        if not selection: return

        raw_text = self.holiday_listbox.get(selection[0])
        selected_h = next(h for h in self.loaded_holidays if h.name in raw_text)
        country_name = self.exp_country_var.get()
        
        for widget in self.right_col.winfo_children():
            widget.destroy()

        header_bar = tk.Frame(self.right_col, bg=COLOR_CARD_SURF)
        header_bar.pack(fill='x', padx=20, pady=15)

        self.file_btn = tk.Button(header_bar, text="📥 SAVE AS GUIDE (LOCAL FILE)", font=(FONT_FAMILY, 9, "bold"),
                                  bg="#E5E7EB", fg=COLOR_TEXT_MAIN, relief="flat", padx=15, pady=8, state="active")
        self.file_btn.pack(side='right', fill='x', pady=10)
        
        tk.Label(header_bar, text="Cultural Insights Dashboard", font=FONT_LABEL, fg=COLOR_PRIMARY, bg=COLOR_CARD_SURF).pack(anchor="w")
        self.header_title_label = tk.Label(header_bar, text=f"{selected_h.name} ({country_name})", font=FONT_MAIN_TITLE, fg=COLOR_TEXT_MAIN, bg=COLOR_CARD_SURF)
        self.header_title_label.pack(anchor="w", pady=2)

        self.dashboard_viewer = scrolledtext.ScrolledText(self.right_col, font=FONT_BODY, bg=COLOR_CARD_SURF, bd=0, highlightthickness=0, wrap=tk.WORD)
        self.dashboard_viewer.pack(fill='both', expand=True, padx=20, pady=5)
        self.dashboard_viewer.insert(tk.END, " Connecting to Google AI Studio infrastructure matrices... Please hold.")
        
        export_card = tk.Frame(self.right_col, bg=COLOR_CANVAS_BG, pady=15)
        export_card.pack(fill='x', padx=20, pady=15)

        self.screen.update_idletasks()
        
        ai_payload = self.ai_generator.generate_guide(selected_h.name, self.country_mapping[country_name])
        
        self.dashboard_viewer.delete('1.0', tk.END)
        self.dashboard_viewer.insert(tk.END, ai_payload)
        
        filename = f"{selected_h.name.replace(' ', '_')}_guide.txt"
        self.file_btn.config(state="normal", bg=COLOR_PRIMARY, fg="white", command=lambda: self.export_to_disk_log(filename, selected_h, ai_payload))

    def export_to_disk_log(self, name, object_ref, data_text):
        payload_header = f"HOLIDAY PLANNER REPORT DOCUMENT\nTarget Node: {object_ref.name}\nDate: {object_ref.date}\n==============================\n\n"
        save_to_file(name, payload_header + data_text)
        messagebox.showinfo("Export Pipeline Synced", f"File output cleanly routed to disk at path:\n{name}")

    # ==========================================
    # FIGMA VIEW MODULE 2: COMPARISON CANVAS PANEL
    # ==========================================
    def construct_compare_interface(self):
        comp_card = tk.Frame(self.compare_tab, bg=COLOR_CARD_SURF, highlightbackground=COLOR_BORDER, highlightthickness=1)
        comp_card.pack(fill='x', padx=15, pady=10)
        comp_card.config(height=115)
        
        tk.Label(comp_card, text="Multi-National Evaluation Grid", font=FONT_CARD_HEADER, fg=COLOR_TEXT_MAIN, bg=COLOR_CARD_SURF).place(x=15, y=10)

        # Dropdowns
        tk.Label(comp_card, text="Country A", font=FONT_LABEL, fg=COLOR_TEXT_MUTED, bg=COLOR_CARD_SURF).place(x=15, y=40)
        self.comp_a_var = tk.StringVar(value="United States")
        self.comp_a_menu = ttk.Combobox(comp_card, textvariable=self.comp_a_var, values=list(self.country_mapping.keys()), state="readonly", font=FONT_BODY, width=20)
        self.comp_a_menu.place(x=15, y=65)

        tk.Label(comp_card, text="Country B", font=FONT_LABEL, fg=COLOR_TEXT_MUTED, bg=COLOR_CARD_SURF).place(x=220, y=40)
        self.comp_b_var = tk.StringVar(value="Nigeria")
        self.comp_b_menu = ttk.Combobox(comp_card, textvariable=self.comp_b_var, values=list(self.country_mapping.keys()), state="readonly", font=FONT_BODY, width=20)
        self.comp_b_menu.place(x=220, y=65)

        tk.Label(comp_card, text="Year Target", font=FONT_LABEL, fg=COLOR_TEXT_MUTED, bg=COLOR_CARD_SURF).place(x=430, y=40)
        self.comp_year_entry = ttk.Spinbox(comp_card, from_=2000, to=2100, font=FONT_BODY, width=8)
        self.comp_year_entry.set("2026")
        self.comp_year_entry.place(x=430, y=65)

        tk.Button(comp_card, text="⚖ RUN ENGINE COMPARISON", font=(FONT_FAMILY, 10, "bold"), bg=COLOR_PRIMARY, fg="white", relief="flat", padx=15, pady=8, command=self.execute_matrix_comparison).place(x=580, y=52)

        self.comp_display_box = scrolledtext.ScrolledText(self.compare_tab, font=("Consolas", 11), bg=COLOR_CARD_SURF, bd=0, highlightthickness=1, highlightbackground=COLOR_BORDER)
        self.comp_display_box.pack(fill='both', expand=True, padx=15, pady=10)
        self.comp_display_box.insert(tk.END, " Configure evaluation nodes above to cross-reference overlapping calendar systems.")

    def execute_matrix_comparison(self):
        c1 = self.comp_a_var.get()
        c2 = self.comp_b_var.get()
        year = self.comp_year_entry.get()

        if c1 == c2:
            messagebox.showwarning("Logic Error", "Select two completely separate nations to run a delta comparison.")
            return

        try:
            self.comp_display_box.delete('1.0', tk.END)
            obj_a = self.api_client.get_holidays(self.country_mapping[c1], year)
            obj_b = self.api_client.get_holidays(self.country_mapping[c2], year)
            
            matches = compare_countries(obj_a, obj_b)
            
            if matches:
                log_text = f"==================================================\n" \
                           f"         NATIONAL HOLIDAY SYNC DISCOVERY REPORT   \n" \
                           f"==================================================\n" \
                           f" Target systems evaluated: {c1} & {c2}\n" \
                           f" Target Temporal Range: Year {year}\n\n"
                
                for index, item in enumerate(matches):
                    log_text += f" [{index+1}] 📍 CRITICAL ALIGNMENT DATE DETECTED: {item['date']}\n" \
                                f"     - {c1} National Declaration: {item['country_a_holiday']}\n" \
                                f"     - {c2} National Declaration: {item['country_b_holiday']}\n\n"
                                
                self.comp_display_box.insert(tk.END, log_text)
                filename = f"{self.country_mapping[c1]}_{self.country_mapping[c2]}_{year}_overlaps.txt"
                save_to_file(filename, log_text)
                messagebox.showinfo("Log Synced", f"Cross-evaluation matrices stored locally as:\n{filename}")
            else:
                self.comp_display_box.insert(tk.END, " Scan Complete: No perfectly matching holiday overlapping cells found for target systems.")
        except Exception as e:
            messagebox.showerror("Comparison Failure", str(e))

    # ==========================================
    # SYSTEM DESKTOP INLINE CONTROL STATUS FOOTER
    # ==========================================
    def build_status_bar(self):
        self.footer = tk.Frame(self.screen, bg=COLOR_CARD_SURF, height=25, highlightbackground=COLOR_BORDER, highlightthickness=1)
        self.footer.pack(side="bottom", fill="x")
        self.footer.pack_propagate(False)
        
        self.status_label = tk.Label(self.footer, text="  ✔ System status: Ready", font=(FONT_FAMILY, 9), fg=COLOR_TEXT_MUTED, bg=COLOR_CARD_SURF, anchor="w")
        self.status_label.pack(side="left", fill="both")

    def update_status_indicator(self, text, color):
        self.status_label.config(text=f"  {text}", fg=color)
        self.screen.update_idletasks()

# ==========================================
# EXECUTIVE INITIALIZATION POINT
# ==========================================
if __name__ == "__main__":
    # Your explicit structural configuration parameters mapped cleanly below:
    screen = tk.Tk()
    screen.title('PYTHON ADVANCED PROJECT')
    screen.geometry("1100x680")
    
    # Run application class wrapper injection
    app = FigmaHolidayPlannerApp(screen)
    
    # Hand control loop layer processing off to your main loop executor
    screen.mainloop()