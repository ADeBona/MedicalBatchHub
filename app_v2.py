import customtkinter as ctk
import tkinter as tk
from tkinter import filedialog
from PIL import Image, ImageTk
import cv2
import numpy as np
import pandas as pd
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from scipy.spatial.distance import directed_hausdorff, cdist
import math
import os
import sys
import glob

# ==========================================
# 1. UI COMPONENTS (Toplevel Windows)
# ==========================================

class ImageTagger(ctk.CTkToplevel):
    def __init__(self, master, img_path, current_idx, total_imgs):
        super().__init__(master)
        self.title(f"Tagging Image {current_idx}/{total_imgs}")
        self.geometry("500x650")
        self.grab_set() 
        self.lift()                           
        self.attributes("-topmost", True)     
        
        self.ver_val = ""
        self.rep_val = ""
        self.wav_val = ""
        
        ctk.CTkLabel(self, text=f"File: {os.path.basename(img_path)}", font=ctk.CTkFont(weight="bold")).pack(pady=10)
        
        try:
            pil_img = Image.open(img_path)
            pil_img.thumbnail((400, 300))
            self.preview = ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=pil_img.size)
            ctk.CTkLabel(self, image=self.preview, text="").pack(pady=10)
        except:
            ctk.CTkLabel(self, text="[Preview not available]", text_color="red").pack(pady=10)

        frame = ctk.CTkFrame(self)
        frame.pack(pady=20, padx=20, fill="x")
        
        ctk.CTkLabel(frame, text="Version:").grid(row=0, column=0, padx=10, pady=10)
        self.ver_combo = ctk.CTkComboBox(frame, values=["v1", "v2", "v3"])
        self.ver_combo.grid(row=0, column=1, padx=10, pady=10)

        ctk.CTkLabel(frame, text="Repetition:").grid(row=1, column=0, padx=10, pady=10)
        self.rep_combo = ctk.CTkComboBox(frame, values=["T1", "T2", "T3", "T4", "T5"])
        self.rep_combo.grid(row=1, column=1, padx=10, pady=10)
        
        ctk.CTkLabel(frame, text="Wave Type:").grid(row=2, column=0, padx=10, pady=10)
        self.wav_combo = ctk.CTkComboBox(frame, values=["w1", "w2", "w3", "w4", "w5"])
        self.wav_combo.grid(row=2, column=1, padx=10, pady=10)
        
        ctk.CTkButton(self, text="Confirm & Start Trace", fg_color="green", hover_color="darkgreen", command=self.confirm).pack(pady=20)

    def confirm(self):
        self.ver_val = self.ver_combo.get()
        self.rep_val = self.rep_combo.get()
        self.wav_val = self.wav_combo.get()
        self.destroy()

class WaveSummaryWindow(ctk.CTkToplevel):
    def __init__(self, master, patient_id, wave_type, repetition, results, wave_shapes, current_idx, total_imgs):
        super().__init__(master)
        self.title(f"Analysis Complete - {wave_type} ({repetition})")
        self.geometry("1300x750")
        self.grab_set()
        
        main_frame = ctk.CTkFrame(self, fg_color="transparent")
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)

        text_frame = ctk.CTkFrame(main_frame, width=480)
        text_frame.pack(side="left", fill="y", padx=(0, 20))

        lbl = ctk.CTkLabel(text_frame, text=f"Data Ready: Patient {patient_id}", font=ctk.CTkFont(weight="bold", size=16))
        lbl.pack(pady=15)

        txt = ctk.CTkTextbox(text_frame, width=460, height=580, font=("Courier", 13))
        txt.pack(padx=10, pady=5)
        
        content = f"--- REPORT: {wave_type} ({repetition}) ---\n\n"
        for r in results:
            content += f"[{r['Mode']}]\n"
            content += f"  Sim (Standard HD) : {r['Sim_HD']}%\n"
            content += f"  Sim (Mean MHD)    : {r['Sim_MHD']}%\n"
            content += f"  Sim (95th HD95)   : {r['Sim_HD95']}%\n"
            content += f"  Length / Area     : {r['Length_cm']} cm / {r['Area_cm2']} cm2\n"
            content += f"  Diagonals (d1/d2) : {r['Diag1_cm']} cm / {r['Diag2_cm']} cm\n"
            content += f"  Auto-Flags        : E={r['E']} | AR_flag={r['AR_flag']}\n"
            content += f"  Manual-Flags      : AD={r['AD']} | B={r['B']} | Dh={r['D_h']} | Dv={r['D_v']}\n"
            content += f"                    : Ir={r['I_r']} | Is={r['I_s']} | L={r['L']} | S={r['S']}\n"
            content += f"  => TOTAL ERRORS   : {r['Total_Errors']}\n"
            content += "-" * 48 + "\n"
        
        txt.insert("0.0", content)
        txt.configure(state="disabled")
        
        btn_text = f"Next Scan ({current_idx}/{total_imgs}) ->" if current_idx < total_imgs else "Finish & Show Aggregates"
        btn = ctk.CTkButton(text_frame, text=btn_text, fg_color="green", hover_color="darkgreen", command=self.destroy)
        btn.pack(pady=20)

        plot_frame = ctk.CTkFrame(main_frame)
        plot_frame.pack(side="right", fill="both", expand=True)

        if "REFERENCE" in wave_shapes:
            fig = Figure(figsize=(8, 6), facecolor='#2b2b2b' if ctk.get_appearance_mode()=="Dark" else '#f0f0f0')
            ax = fig.add_subplot(111)
            ax.set_facecolor('#2b2b2b' if ctk.get_appearance_mode()=="Dark" else '#ffffff')
            
            text_col = 'white' if ctk.get_appearance_mode()=="Dark" else 'black'
            ax.set_title(f"Automated Shape Overlay - {wave_type}", color=text_col)
            ax.tick_params(colors=text_col)
            for spine in ax.spines.values(): spine.set_edgecolor(text_col)
            
            ref_pts = wave_shapes["REFERENCE"]
            ax.scatter(ref_pts[:,0], ref_pts[:,1], c=text_col, s=8, alpha=0.4, label="Reference")
            
            colors = {"DOMINANT": "#3b82f6", "NON-DOMINANT": "#f59e0b", "BLIND": "#ef4444"}
            for m in colors:
                if m in wave_shapes:
                    pts = wave_shapes[m]
                    row = next((r for r in results if r["Mode"] == m), None)
                    # Display HD95 in the plot legend as the primary robust metric
                    score = row["Sim_HD95"] if row else 0
                    ax.scatter(pts[:,0], pts[:,1], color=colors[m], s=4, label=f"{m} (HD95: {score}%)")
            
            legend = ax.legend(markerscale=3)
            for t in legend.get_texts(): t.set_color("black")
            
            ax.grid(True, alpha=0.2)
            ax.axis('equal')

            canvas = FigureCanvasTkAgg(fig, master=plot_frame)
            canvas.draw()
            canvas.get_tk_widget().pack(fill="both", expand=True, padx=10, pady=10)


# ==========================================
# 2. THE MODERN CLINICAL ENGINE (V2.0)
# ==========================================
class MedicalAnalyzer:
    def __init__(self, master, image_path, patient_id, version, repetition, wave_type):
        self.master = master
        self.original = cv2.imread(image_path)
        self.patient_id = patient_id
        self.version = version
        self.repetition = repetition
        self.wave_type = wave_type

        # Calibration Lookup Table
        self.ref_lengths_table = {
            'v1': {'w1': 9.3, 'w2': 9.7, 'w3': 10.3, 'w4': 6.4},
            'v2': {'w1': 8.6, 'w2': 9.2, 'w3': 9.7,  'w4': 6.0},
            'v3': {'w1': 8.8, 'w2': 8.9, 'w3': 9.4,  'w4': 5.9}
        }
        self.real_ref_length_cm = self.ref_lengths_table.get(version, {}).get(wave_type, 10.0)

        # Scale Image to fit screen comfortably
        h, w = self.original.shape[:2]
        self.scale = 800 / h
        if self.scale > 1: self.scale = 1
        self.new_w, self.new_h = int(w * self.scale), int(h * self.scale)
        self.img_scaled = cv2.resize(self.original, (self.new_w, self.new_h))
        self.gray = cv2.cvtColor(self.img_scaled, cv2.COLOR_BGR2GRAY)
        
        # Convert BGR (OpenCV) to RGB (PIL/Tkinter) for the UI
        self.rgb_image = cv2.cvtColor(self.img_scaled, cv2.COLOR_BGR2RGB)

        self.states = ["REFERENCE", "DOMINANT", "NON-DOMINANT", "BLIND"]
        self.state_idx = 0
        
        self.calib_px_to_cm = 0.0
        self.clicks = []
        self.results = []
        self.wave_shapes = {}

        # Tkinter IntVars for the checkboxes
        self.flag_keys = ["AD", "B", "D_h", "D_v", "I_r", "I_s", "L", "S"]
        self.ui_flags = {} 
        self.live_meas = {"Len": 0.0, "Area": 0.0, "D1": 0.0, "D2": 0.0}

        # Screen dimensions for Maximized windows
        self.screen_w = self.master.winfo_screenwidth()
        self.screen_h = self.master.winfo_screenheight()

    # ---------------------------------------------------------
    # PART A: THE MODERN ROI SELECTOR (Replaces cv2.selectROI)
    # ---------------------------------------------------------
    def run_all_rois(self):
        self.roi_ui = ctk.CTkToplevel(self.master)
        self.roi_ui.title(f"STEP 1: Isolate Waves - Patient {self.patient_id}")
        self.roi_ui.geometry(f"{self.screen_w}x{self.screen_h}+0+0") # Maximized!
        self.roi_ui.grab_set()

        self.roi_state_idx = 0
        self.roi_start_x = 0
        self.roi_start_y = 0
        self.roi_rect = None
        self.roi_coords = None

        # Layout
        canvas_frame = ctk.CTkFrame(self.roi_ui, corner_radius=0)
        canvas_frame.pack(side="left", fill="both", expand=True)
        sidebar = ctk.CTkFrame(self.roi_ui, width=350, corner_radius=0)
        sidebar.pack(side="right", fill="y", padx=10, pady=10)

        # Canvas
        self.roi_canvas = tk.Canvas(canvas_frame, highlightthickness=0, bg="#2b2b2b")
        self.roi_canvas.pack(fill="both", expand=True)
        self.tk_image_roi = ImageTk.PhotoImage(image=Image.fromarray(self.rgb_image))
        self.roi_canvas.create_image(0, 0, anchor="nw", image=self.tk_image_roi)
        
        # Bindings for drawing bounding box
        self.roi_canvas.bind("<ButtonPress-1>", self.on_roi_press)
        self.roi_canvas.bind("<B1-Motion>", self.on_roi_drag)
        self.roi_canvas.bind("<ButtonRelease-1>", self.on_roi_release)

        # Sidebar UI
        ctk.CTkLabel(sidebar, text="STEP 1: ISOLATION", font=ctk.CTkFont(size=20, weight="bold")).pack(pady=(20, 10))
        ctk.CTkLabel(sidebar, text="Draw a box around the wave:", font=ctk.CTkFont(size=14)).pack(pady=5)
        
        self.roi_lbl_target = ctk.CTkLabel(sidebar, text=self.states[self.roi_state_idx], font=ctk.CTkFont(size=22, weight="bold"), text_color="#3b82f6")
        self.roi_lbl_target.pack(pady=10)

        self.btn_roi_confirm = ctk.CTkButton(sidebar, text="Confirm Box", state="disabled", fg_color="gray", command=self.confirm_roi)
        self.btn_roi_confirm.pack(pady=30, fill="x", padx=20)
        
        ctk.CTkButton(sidebar, text="Clear Box", fg_color="#ef4444", hover_color="#b91c1c", command=self.clear_roi).pack(pady=5, fill="x", padx=20)

        self.master.wait_window(self.roi_ui) # Pause execution until ROI selection is done

    def on_roi_press(self, event):
        self.roi_start_x = event.x
        self.roi_start_y = event.y
        if self.roi_rect:
            self.roi_canvas.delete(self.roi_rect)
        self.roi_rect = self.roi_canvas.create_rectangle(self.roi_start_x, self.roi_start_y, self.roi_start_x, self.roi_start_y, outline="#ef4444", width=2, dash=(4, 4))

    def on_roi_drag(self, event):
        if self.roi_rect:
            self.roi_canvas.coords(self.roi_rect, self.roi_start_x, self.roi_start_y, event.x, event.y)

    def on_roi_release(self, event):
        if self.roi_rect:
            x1, y1, x2, y2 = self.roi_canvas.coords(self.roi_rect)
            # Ensure proper top-left and bottom-right coords
            x_min, x_max = int(min(x1, x2)), int(max(x1, x2))
            y_min, y_max = int(min(y1, y2)), int(max(y1, y2))
            
            if x_max - x_min > 10 and y_max - y_min > 10:
                self.roi_coords = (x_min, y_min, x_max, y_max)
                self.btn_roi_confirm.configure(state="normal", fg_color="#10b981", hover_color="#059669")
            else:
                self.clear_roi()

    def clear_roi(self):
        if self.roi_rect:
            self.roi_canvas.delete(self.roi_rect)
        self.roi_rect = None
        self.roi_coords = None
        self.btn_roi_confirm.configure(state="disabled", fg_color="gray")

    def confirm_roi(self):
        if not self.roi_coords: return
        
        x_min, y_min, x_max, y_max = self.roi_coords
        mode_name = self.states[self.roi_state_idx]
        
        # Crop and process the selected area
        crop = self.gray[y_min:y_max, x_min:x_max]
        skel = self.skeletonize(crop)
        sy, sx = np.where(skel > 0)
        
        if len(sx) > 0:
            pts = np.column_stack((sx, -sy))
            self.wave_shapes[mode_name] = pts - np.mean(pts, axis=0)
        
        # Move to next wave or finish
        self.roi_state_idx += 1
        if self.roi_state_idx >= len(self.states):
            self.roi_ui.destroy() # Close ROI window, move to phase 2
        else:
            self.roi_lbl_target.configure(text=self.states[self.roi_state_idx])
            self.clear_roi()

    def skeletonize(self, img_bin):
        blur = cv2.GaussianBlur(img_bin, (3, 3), 0)
        _, binary = cv2.threshold(blur, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
        skel = np.zeros(binary.shape, np.uint8)
        element = cv2.getStructuringElement(cv2.MORPH_CROSS, (3,3))
        temp_img = binary.copy()
        while True:
            eroded = cv2.erode(temp_img, element)
            temp = cv2.dilate(eroded, element)
            temp = cv2.subtract(temp_img, temp)
            skel = cv2.bitwise_or(skel, temp)
            temp_img = eroded.copy()
            if cv2.countNonZero(temp_img) == 0: break
        return skel

    # ---------------------------------------------------------
    # PART B: THE MODERN CLINICAL CLICK TRACE UI
    # ---------------------------------------------------------
    def calculate_shape_metrics(self, ref_pts, tar_pts):
        if ref_pts is None or tar_pts is None or len(ref_pts) == 0 or len(tar_pts) == 0:
            return np.nan, np.nan, np.nan

        # TORNIAMO ALLA NORMALIZZAZIONE OG CHE FUNZIONAVA!
        # Scaliamo ogni onda su se stessa per valutare la FORMA pura.
        def scale_norm(p): return p / (np.std(p) + 1e-6)
        p1 = scale_norm(ref_pts)
        p2 = scale_norm(tar_pts)

        # 1. Standard Hausdorff (L'originale severo)
        hd_val = max(directed_hausdorff(p1, p2)[0], directed_hausdorff(p2, p1)[0])

        # 2. Matrice delle distanze per MHD e HD95
        dists = cdist(p1, p2, metric='euclidean')
        min_dists_1 = np.min(dists, axis=1)
        min_dists_2 = np.min(dists, axis=0)

        # 3. Modified Hausdorff (La media permissiva)
        mhd_val = max(np.mean(min_dists_1), np.mean(min_dists_2))

        # 4. HD95 (Il 95° Percentile clinico)
        hd95_val = max(np.percentile(min_dists_1, 95), np.percentile(min_dists_2, 95))

        # Scoring OG:
        def to_score(val):
            return round(max(0.0, (1.0 - val) * 100.0), 1)

        return to_score(hd_val), to_score(mhd_val), to_score(hd95_val)
    def order_points_clockwise(self, pts):
        cx, cy = sum(p[0] for p in pts)/4, sum(p[1] for p in pts)/4
        return sorted(pts, key=lambda p: math.atan2(p[1] - cy, p[0] - cx))

    def calculate_live_geometry(self):
        if len(self.clicks) >= 2:
            self.live_meas["Len"] = math.dist(self.clicks[0], self.clicks[1]) * self.calib_px_to_cm
        if len(self.clicks) == 6:
            pts = self.order_points_clockwise(self.clicks[2:6])
            x, y = [p[0] for p in pts], [p[1] for p in pts]
            self.live_meas["Area"] = (0.5 * np.abs(np.dot(x, np.roll(y, 1)) - np.dot(y, np.roll(x, 1)))) * (self.calib_px_to_cm ** 2)
            self.live_meas["D1"] = math.dist(pts[0], pts[2]) * self.calib_px_to_cm
            self.live_meas["D2"] = math.dist(pts[1], pts[3]) * self.calib_px_to_cm

    def show_modern_ui(self):
        self.ui = ctk.CTkToplevel(self.master)
        self.ui.title(f"STEP 2: Clinical Analysis - Patient {self.patient_id}")
        self.ui.geometry(f"{self.screen_w}x{self.screen_h}+0+0") # Maximized!
        self.ui.grab_set()

        self.canvas_frame = ctk.CTkFrame(self.ui, corner_radius=0)
        self.canvas_frame.pack(side="left", fill="both", expand=True)
        
        self.sidebar = ctk.CTkFrame(self.ui, width=350, corner_radius=0)
        self.sidebar.pack(side="right", fill="y", padx=10, pady=10)

        # 1. The Canvas
        self.canvas = tk.Canvas(self.canvas_frame, highlightthickness=0, bg="#2b2b2b")
        self.canvas.pack(fill="both", expand=True)
        self.tk_image = ImageTk.PhotoImage(image=Image.fromarray(self.rgb_image))
        self.canvas.create_image(0, 0, anchor="nw", image=self.tk_image)
        self.canvas.bind("<Button-1>", self.on_canvas_click)

        # 2. Sidebar: Header
        ctk.CTkLabel(self.sidebar, text=f"Patient: {self.patient_id} ({self.repetition})", font=ctk.CTkFont(size=18, weight="bold")).pack(pady=(10, 0))
        ctk.CTkLabel(self.sidebar, text=f"Wave: {self.wave_type} | Version: {self.version}", text_color="gray").pack(pady=(0, 20))

        self.phase_label = ctk.CTkLabel(self.sidebar, text="PHASE: REFERENCE", font=ctk.CTkFont(size=16, weight="bold"), text_color="#ef4444")
        self.phase_label.pack(pady=5)
        
        self.instruction_label = ctk.CTkLabel(self.sidebar, text="1. Click START and END of wave", font=ctk.CTkFont(slant="italic"))
        self.instruction_label.pack(pady=(0, 20))

        # 3. Sidebar: Live Measurements
        meas_frame = ctk.CTkFrame(self.sidebar)
        meas_frame.pack(fill="x", padx=15, pady=10)
        self.lbl_len = ctk.CTkLabel(meas_frame, text="Length: 0.00 cm", font=ctk.CTkFont(weight="bold"))
        self.lbl_len.pack(anchor="w", padx=10, pady=2)
        self.lbl_area = ctk.CTkLabel(meas_frame, text="Area: 0.00 cm²")
        self.lbl_area.pack(anchor="w", padx=10, pady=2)
        self.lbl_d1 = ctk.CTkLabel(meas_frame, text="Diag 1: 0.00 cm")
        self.lbl_d1.pack(anchor="w", padx=10, pady=2)
        self.lbl_d2 = ctk.CTkLabel(meas_frame, text="Diag 2: 0.00 cm")
        self.lbl_d2.pack(anchor="w", padx=10, pady=2)

        # 4. Sidebar: Checkboxes 
        ctk.CTkLabel(self.sidebar, text="Clinical Error Flags:", font=ctk.CTkFont(weight="bold")).pack(pady=(20, 5))
        checkbox_frame = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        checkbox_frame.pack(fill="x", padx=15)
        
        for i, key in enumerate(self.flag_keys):
            var = ctk.IntVar(value=0)
            self.ui_flags[key] = var
            chk = ctk.CTkCheckBox(checkbox_frame, text=key, variable=var, width=60)
            chk.grid(row=i//2, column=i%2, sticky="w", padx=10, pady=5)

        # 5. Sidebar: Action Buttons
        btn_frame = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        btn_frame.pack(side="bottom", fill="x", padx=15, pady=20)
        
        self.btn_reset = ctk.CTkButton(btn_frame, text="Reset Points", fg_color="#ef4444", hover_color="#b91c1c", command=self.reset_clicks)
        self.btn_reset.pack(fill="x", pady=5)
        
        self.btn_save = ctk.CTkButton(btn_frame, text="Save & Next Phase", fg_color="gray", state="disabled", command=self.process_next)
        self.btn_save.pack(fill="x", pady=5)

        self.update_ui_text()
        self.master.wait_window(self.ui) 

    def on_canvas_click(self, event):
        if len(self.clicks) < 6:
            self.clicks.append((event.x, event.y))
            
            # Auto-calibration on Reference Phase
            if self.states[self.state_idx] == "REFERENCE" and len(self.clicks) == 2:
                dist_px = math.dist(self.clicks[0], self.clicks[1]) or 1
                self.calib_px_to_cm = self.real_ref_length_cm / dist_px
            
            if len(self.clicks) >= 2 and self.calib_px_to_cm > 0:
                self.calculate_live_geometry()
                
            self.redraw_canvas()
            self.update_ui_text()

    def reset_clicks(self):
        self.clicks = []
        self.live_meas = {"Len": 0.0, "Area": 0.0, "D1": 0.0, "D2": 0.0}
        self.redraw_canvas()
        self.update_ui_text()

    def redraw_canvas(self):
        self.canvas.delete("overlay") 
        
        for i, pt in enumerate(self.clicks):
            x, y = pt
            self.canvas.create_oval(x-4, y-4, x+4, y+4, fill="#ef4444", outline="#ef4444", tags="overlay")
            
            if i == 1:
                self.canvas.create_line(self.clicks[0][0], self.clicks[0][1], x, y, fill="#3b82f6", width=2, tags="overlay")
                
            if len(self.clicks) == 6:
                pts = self.order_points_clockwise(self.clicks[2:6])
                flat_pts = [coord for pt in pts for coord in pt] 
                self.canvas.create_polygon(flat_pts, outline="#10b981", fill="", width=2, tags="overlay")
                self.canvas.create_line(pts[0][0], pts[0][1], pts[2][0], pts[2][1], fill="#ef4444", dash=(4,4), tags="overlay")
                self.canvas.create_line(pts[1][0], pts[1][1], pts[3][0], pts[3][1], fill="#ef4444", dash=(4,4), tags="overlay")

    def update_ui_text(self):
        mode = self.states[self.state_idx]
        self.phase_label.configure(text=f"PHASE: {mode}")
        
        self.lbl_len.configure(text=f"Length: {self.live_meas['Len']:.2f} cm")
        self.lbl_area.configure(text=f"Area: {self.live_meas['Area']:.2f} cm²")
        self.lbl_d1.configure(text=f"Diag 1: {self.live_meas['D1']:.2f} cm")
        self.lbl_d2.configure(text=f"Diag 2: {self.live_meas['D2']:.2f} cm")

        if len(self.clicks) < 2:
            instr = f"1. Trace wave Length\n(Auto-calibrating to {self.real_ref_length_cm}cm)" if mode == "REFERENCE" else "1. Trace wave Length"
            self.instruction_label.configure(text=instr)
            self.btn_save.configure(fg_color="gray", state="disabled")
        elif len(self.clicks) < 6:
            self.instruction_label.configure(text="2. Click 4 corners of parallelogram")
            self.btn_save.configure(fg_color="gray", state="disabled")
        else:
            self.instruction_label.configure(text="3. Apply Flags & Save")
            self.btn_save.configure(fg_color="#10b981", hover_color="#059669", state="normal")

    def process_next(self):
        if len(self.clicks) < 6: return

        mode = self.states[self.state_idx]
        l_cm, a_cm2, d1, d2 = self.live_meas["Len"], self.live_meas["Area"], self.live_meas["D1"], self.live_meas["D2"]
        flag_e, flag_ar = 0, 0
        # NaN, not 0, when a shape could not be extracted (empty ROI), so a
        # missing measurement is not averaged in as 0% similarity.
        hd, mhd, hd95 = np.nan, np.nan, np.nan

        if mode == "REFERENCE":
            hd, mhd, hd95 = 100.0, 100.0, 100.0
            manual_flags = {k: 0 for k in self.flag_keys} 
            total_manual = 0
        else:
            if self.real_ref_length_cm > 0 and abs((l_cm - self.real_ref_length_cm) / self.real_ref_length_cm) > 0.25: flag_e = 1
            if min(d1, d2) > 0 and (max(d1, d2) / min(d1, d2)) >= 1.8: flag_ar = 1
            if "REFERENCE" in self.wave_shapes and mode in self.wave_shapes:
                hd, mhd, hd95 = self.calculate_shape_metrics(self.wave_shapes["REFERENCE"], self.wave_shapes[mode])
            
            manual_flags = {k: self.ui_flags[k].get() for k in self.flag_keys}
            total_manual = sum(manual_flags.values())

        total_err = flag_e + flag_ar + total_manual

        self.results.append({
            "Patient_ID": self.patient_id, "Repetition": self.repetition, "Wave_Type": self.wave_type,
            "Mode": mode, "Sim_HD": hd, "Sim_MHD": mhd, "Sim_HD95": hd95, 
            "Length_cm": round(l_cm, 2), "Area_cm2": round(a_cm2, 2),
            "Diag1_cm": round(d1, 2), "Diag2_cm": round(d2, 2), "E": flag_e, "AR_flag": flag_ar,
            **manual_flags, "Total_Errors": total_err
        })

        self.state_idx += 1
        
        if self.state_idx >= len(self.states):
            self.ui.destroy() 
        else:
            self.reset_clicks()
            for var in self.ui_flags.values(): var.set(0) 
            self.update_ui_text()

    def run(self):
        self.run_all_rois()  # Runs the new Maximized CustomTkinter ROI drawer!
        self.show_modern_ui() # Runs the Maximized CustomTkinter Click Trace window!
        return self.results
    
    
# ==========================================
# 3. BATCH PROCESSOR & AGGREGATOR
# ==========================================
class BatchManager:
    def __init__(self, master_window, folder_path, patient_id):
        self.master = master_window 
        self.folder = folder_path
        self.patient_id = patient_id
        self.all_data = []
        
        valid_exts = ('*.jpg', '*.jpeg', '*.png', '*.JPG', '*.JPEG', '*.PNG')
        self.image_files = []
        for ext in valid_exts:
            self.image_files.extend(glob.glob(os.path.join(self.folder, ext)))
            
        # set() removes duplicates on case-insensitive file systems (*.jpg and
        # *.JPG match the same file); sorting keeps the order stable.
        self.image_files = sorted(set(self.image_files))
            
    def run_batch(self):
        if not self.image_files:
            err = ctk.CTkToplevel(self.master)
            err.title("Error")
            err.geometry("300x150")
            err.grab_set()
            err.lift()                        # <--- AGGIUNGI
            err.attributes("-topmost", True)  # <--- AGGIUNGI
            ctk.CTkLabel(err, text=f"No images found in:\n{os.path.basename(self.folder)}", text_color="red").pack(pady=30)
            ctk.CTkButton(err, text="OK", command=err.destroy).pack()
            self.master.wait_window(err)
            self.master.reset_ui()
            self.master.deiconify()
            return
            
        total = len(self.image_files)
        
        for idx, img_path in enumerate(self.image_files):
            tagger = ImageTagger(self.master, img_path, idx+1, total)
            self.master.wait_window(tagger)
            
            ver = tagger.ver_val
            rep = tagger.rep_val
            wav = tagger.wav_val
            
            if not ver or not rep or not wav: 
                continue
                
            # AGGIORNAMENTO V2: Passiamo self.master a MedicalAnalyzer
            analyzer = MedicalAnalyzer(self.master, img_path, self.patient_id, ver, rep, wav)
            res = analyzer.run()
            self.all_data.extend(res)
            
            summary = WaveSummaryWindow(self.master, self.patient_id, wav, rep, res, analyzer.wave_shapes, idx+1, total)
            self.master.wait_window(summary) 
            
        result = self.calculate_aggregates()
        
        if result:
            df_raw, df_agg, df_exec = result
            final_dash = FinalDashboardWindow(self.master, self.patient_id, df_raw, df_agg, df_exec)
            self.master.wait_window(final_dash)
            
        if getattr(self.master, 'wants_restart', False):
            self.master.reset_ui()
            self.master.deiconify()
        else:
            self.master.quit()
            sys.exit(0)

    def calculate_aggregates(self):
        if not self.all_data: return None
        
        df = pd.DataFrame(self.all_data)
        df['Diag1_cm'] = pd.to_numeric(df['Diag1_cm'], errors='coerce')
        df['Diag2_cm'] = pd.to_numeric(df['Diag2_cm'], errors='coerce')
        
        def safe_ratio(row):
            d1, d2 = row['Diag1_cm'], row['Diag2_cm']
            if d1 == 0 or d2 == 0 or pd.isna(d1) or pd.isna(d2): return 0
            return max(d1, d2) / min(d1, d2)
            
        df['Diag_Ratio_Actual'] = df.apply(safe_ratio, axis=1)
        df_exec = df[df['Mode'] != 'REFERENCE'].copy()

        metrics = ['Sim_HD', 'Sim_MHD', 'Sim_HD95', 'Area_cm2', 'Length_cm', 'Diag_Ratio_Actual', 'Total_Errors']
        agg_rows = []
        
        if not df_exec.empty:
            grp_rep = df_exec.groupby(['Repetition', 'Mode'])[metrics].mean().reset_index()
            for _, row in grp_rep.iterrows():
                new_row = {"Mode": f"MEAN_{row['Repetition']}_{row['Mode']}"}
                for m in metrics: new_row[m] = round(row[m], 2)
                agg_rows.append(new_row)
                
            grp_wav = df_exec.groupby(['Wave_Type', 'Mode'])[metrics].mean().reset_index()
            for _, row in grp_wav.iterrows():
                new_row = {"Mode": f"MEAN_{row['Wave_Type']}_{row['Mode']}"}
                for m in metrics: new_row[m] = round(row[m], 2)
                agg_rows.append(new_row)
                
            g_mean = df_exec[metrics].mean()
            grand_row = {"Mode": "GRAND_MEAN_TOTAL"}
            for m in metrics: grand_row[m] = round(g_mean[m], 2)
            agg_rows.append(grand_row)

        df_agg = pd.DataFrame(agg_rows)
        
        cols = ["Patient_ID", "Repetition", "Wave_Type", "Mode", "Sim_HD", "Sim_MHD", "Sim_HD95", 
                "Length_cm", "Area_cm2", "Diag1_cm", "Diag2_cm", "Diag_Ratio_Actual",
                "E", "AR_flag", "AD", "B", "D_h", "D_v", "I_r", "I_s", "L", "S", "Total_Errors"]
        
        sim_cols = ["Sim_HD", "Sim_MHD", "Sim_HD95"]
        df_raw = df.reindex(columns=cols)
        other_cols = [c for c in cols if c not in sim_cols]
        df_raw[other_cols] = df_raw[other_cols].fillna(0)
        
        return df_raw, df_agg, df_exec


# ==========================================
# 4. UI COMPONENTS (Info & Dashboard Windows)
# ==========================================
class InfoWindow(ctk.CTkToplevel):
    def __init__(self, master):
        super().__init__(master)
        self.title("📖 System Instructions")
        self.geometry("700x600")
        self.grab_set() 
        
        ctk.CTkLabel(self, text="Medical Batch Hub - User Manual", font=ctk.CTkFont(size=22, weight="bold")).pack(pady=(20, 5))
        ctk.CTkLabel(self, text="v1.0 Stable Release", text_color="gray", font=ctk.CTkFont(size=12)).pack(pady=(0, 10))

        txt = ctk.CTkTextbox(self, width=650, height=420, font=("Helvetica", 13), wrap="word")
        txt.pack(padx=20, pady=10)

        manual_text = """--- USER MANUAL ---

Welcome to the Medical Analysis Hub. This software is designed to quantify and track clinical motor control drawings via computer vision.

[ 1. BATCH SETUP ]
Create a folder for your patient and place all their scanned sheets inside. Click 'Select Patient FOLDER', assign a Patient ID, and click 'START BATCH'. The app will loop through all images automatically.

[ 2. TAGGING & CALIBRATION VERSIONS ]
For each scan, select the repetition and wave type. Most importantly, select the Sheet Version (v1, v2, or v3). 
The app knows the exact physical length of the Reference Wave for each version:
• v1: w1 (9.3cm), w2 (9.7cm), w3 (10.3cm), w4 (6.4cm)
• v2: w1 (8.6cm), w2 (9.2cm), w3 (9.7cm), w4 (6.0cm)
• v3: w1 (8.8cm), w2 (8.9cm), w3 (9.4cm), w4 (5.9cm)

[ 3. THE 6-CLICK TRACE ]
Phase 1 (Reference Wave): Click the START and END of the wave. The app instantly auto-calibrates the entire image using the lookup table above. Then, click the 4 outer vertices to form the parallelogram.
Phase 2 (Dominant/Non-Dominant/Blind): Repeat the 6 clicks. The app will calculate Area, Length, Diagonals, and Hausdorff Shape Similarity against the Reference.

[ 4. CLINICAL FLAGS ]
Use the interactive checkboxes to toggle manual clinical observations:
• AD: Abnormal Deviation
• B: Blocking / Hesitation
• D_h: Horizontal Distortion
• D_v: Vertical Distortion
• I_r: Irregular Rhythm
• I_s: Inconsistent Speed
• L: Lifting Pen
• S: Tremor / Shaking
Click [Save & Next Phase] to proceed.

[ 5. EXPORTING DATA ]
At the end of the batch, the Smart Dashboard will generate automated clinical insights and a formatted aggregate matrix. Click 'Save CSV Report' to choose where to save your final Excel-ready database!
"""
        txt.insert("0.0", manual_text)
        txt.configure(state="disabled") 

        ctk.CTkButton(self, text="Close", fg_color="#4b5563", hover_color="#374151", font=ctk.CTkFont(weight="bold"), command=self.destroy).pack(pady=(10, 20))

class FinalDashboardWindow(ctk.CTkToplevel):
    def __init__(self, master, patient_id, df_raw, df_agg, df_exec):
        super().__init__(master)
        self.patient_id = patient_id
        self.df_raw = df_raw
        self.df_agg = df_agg
        self.title(f"Batch Complete - Patient {patient_id}")
        self.geometry("900x750") 
        self.grab_set()
        self.lift()                           
        self.attributes("-topmost", True)
        
        
        ctk.CTkLabel(self, text="CLINICAL BATCH DASHBOARD", font=ctk.CTkFont(size=22, weight="bold")).pack(pady=(15, 5))
        
        self.status_label = ctk.CTkLabel(self, text="Review your data below, then export to CSV.", text_color="#f59e0b", font=ctk.CTkFont(weight="bold"))
        self.status_label.pack()
        
        txt = ctk.CTkTextbox(self, width=850, height=480, font=("Courier", 13))
        txt.pack(padx=20, pady=15)
        
        insights = "--- SMART CLINICAL INSIGHTS (Using HD95) ---\n\n"
        if not df_exec.empty:
            dom_sim = df_exec[df_exec['Mode'] == 'DOMINANT']['Sim_HD95'].mean()
            nd_sim = df_exec[df_exec['Mode'] == 'NON-DOMINANT']['Sim_HD95'].mean()
            blind_sim = df_exec[df_exec['Mode'] == 'BLIND']['Sim_HD95'].mean()
            
            if pd.notna(dom_sim) and pd.notna(nd_sim):
                diff = dom_sim - nd_sim
                insights += f"[*] MOTOR CONTROL: Dominant hand averaged {dom_sim:.1f}% vs Non-Dominant {nd_sim:.1f}% (Diff: {diff:+.1f}%).\n"
            if pd.notna(blind_sim):
                insights += f"[*] PROPRIOCEPTION: Blind execution averaged {blind_sim:.1f}% shape similarity.\n"

            reps = sorted(df_exec['Repetition'].unique())
            if len(reps) >= 2:
                first_rep, last_rep = reps[0], reps[-1]
                first_sim = df_exec[df_exec['Repetition'] == first_rep]['Sim_HD95'].mean()
                last_sim = df_exec[df_exec['Repetition'] == last_rep]['Sim_HD95'].mean()
                if pd.notna(first_sim) and pd.notna(last_sim):
                    trend = "IMPROVED" if last_sim > first_sim else "DECREASED"
                    insights += f"[*] TRAJECTORY: Overall similarity {trend} from {first_rep} ({first_sim:.1f}%) to {last_rep} ({last_sim:.1f}%).\n"

            waves = df_exec['Wave_Type'].unique()
            if len(waves) > 1:
                wave_errs = df_exec.groupby('Wave_Type')['Total_Errors'].mean()
                hardest_wave = wave_errs.idxmax()
                max_err = wave_errs.max()
                insights += f"[*] TASK DIFFICULTY: Wave '{hardest_wave}' was the most challenging (Avg {max_err:.1f} clinical errors).\n"
        
        table = "\n\n--- DETAILED AGGREGATE METRICS ---\n\n"
        table += f"{'CATEGORY':<22} | {'HD':<5} | {'MHD':<5} | {'HD95':<5} | {'AREA':<6} | {'LEN':<5} | {'DRAT':<5} | {'ERR':<4}\n"
        table += "-" * 75 + "\n"
        
        if not df_agg.empty:
            for _, row in df_agg.iterrows():
                mode = str(row['Mode']).replace('MEAN_', '')
                hd = f"{row['Sim_HD']:.1f}"
                mhd = f"{row['Sim_MHD']:.1f}"
                hd95 = f"{row['Sim_HD95']:.1f}"
                area = f"{row['Area_cm2']:.1f}"
                length = f"{row['Length_cm']:.1f}"
                d_rat = f"{row['Diag_Ratio_Actual']:.2f}"
                errs = f"{row['Total_Errors']:.1f}"
                
                if mode == "GRAND_MEAN_TOTAL":
                    table += "-" * 75 + "\n"
                table += f"{mode:<22} | {hd:<5} | {mhd:<5} | {hd95:<5} | {area:<6} | {length:<5} | {d_rat:<5} | {errs:<4}\n"

        txt.insert("0.0", insights + table)
        txt.configure(state="disabled") 
        
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(pady=10)

        ctk.CTkButton(btn_frame, text="📥 Save CSV Report", fg_color="#3b82f6", hover_color="#2563eb", width=180, height=40, font=ctk.CTkFont(weight="bold"), command=self.save_csv).pack(side="left", padx=10)
        ctk.CTkButton(btn_frame, text="🔄 Start New Batch", fg_color="#10b981", hover_color="#059669", width=180, height=40, font=ctk.CTkFont(weight="bold"), command=self.restart_app).pack(side="left", padx=10)
        ctk.CTkButton(btn_frame, text="Exit Application", fg_color="red", hover_color="darkred", width=180, height=40, font=ctk.CTkFont(weight="bold"), command=lambda: [self.master.destroy(), sys.exit(0)]).pack(side="left", padx=10)

    def save_csv(self):
        file_path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            initialfile=f"Medical_Database_Patient_{self.patient_id}.csv",
            title="Save Patient Data",
            filetypes=[("CSV files", "*.csv")]
        )
        
        if file_path:
            try:
                self.df_raw.to_csv(file_path, index=False)
                with open(file_path, 'a') as f:
                    f.write("\n\n--- AGGREGATE STATISTICS ---\n")
                self.df_agg.to_csv(file_path, mode='a', index=False)
                self.status_label.configure(text=f"✅ Successfully saved to: {os.path.basename(file_path)}", text_color="green")
            except Exception as e:
                self.status_label.configure(text=f"❌ Error saving file: {e}", text_color="red")

    def restart_app(self):
        self.master.wants_restart = True
        self.destroy()


# ==========================================
# 5. THE LAUNCHER 
# ==========================================
ctk.set_appearance_mode("System")
ctk.set_default_color_theme("blue")

class MedicalLauncher(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Medical Batch Hub")
        self.geometry("450x420") 
        self.eval('tk::PlaceWindow . center')
        
        self.folderpath = None
        self.patient_id = 1
        self.wants_restart = False 
        
        ctk.CTkLabel(self, text="Batch Analysis Session", font=ctk.CTkFont(size=20, weight="bold")).pack(pady=(20, 5))
        
        self.info_btn = ctk.CTkButton(self, text="ℹ️ Instructions", width=120, height=28, fg_color="#3b82f6", hover_color="#2563eb", font=ctk.CTkFont(size=12, weight="bold"), command=self.open_info)
        self.info_btn.pack(pady=(0, 15))

        self.folder_btn = ctk.CTkButton(self, text="1. Select Patient FOLDER", fg_color="#3b82f6", hover_color="#2563eb", command=self.upload_folder)
        self.folder_btn.pack(pady=(10, 5))
        self.folder_label = ctk.CTkLabel(self, text="No folder selected", text_color="gray")
        self.folder_label.pack(pady=(0, 20))

        id_frame = ctk.CTkFrame(self, fg_color="transparent")
        id_frame.pack(pady=5)
        ctk.CTkLabel(id_frame, text="Patient ID:").pack(side="left", padx=10)
        ctk.CTkButton(id_frame, text="-", width=30, command=self.dec_id).pack(side="left", padx=5)
        self.id_label = ctk.CTkLabel(id_frame, text=f"{self.patient_id:03d}", width=40)
        self.id_label.pack(side="left")
        ctk.CTkButton(id_frame, text="+", width=30, command=self.inc_id).pack(side="left", padx=5)

        self.start_btn = ctk.CTkButton(self, text="2. START BATCH", fg_color="green", hover_color="darkgreen", command=self.trigger_start)
        self.start_btn.pack(pady=(30, 20))

    def open_info(self):
        info_window = InfoWindow(self)
        self.wait_window(info_window)

    def upload_folder(self):
        foldername = filedialog.askdirectory(title="Select Patient Folder")
        if foldername:
            self.folderpath = foldername
            folder_name_only = os.path.basename(foldername)
            self.folder_btn.configure(text=f"📂 {folder_name_only} (Change)", fg_color="#10b981", hover_color="#059669")
            
            display = "..." + foldername[-30:] if len(foldername) > 30 else foldername
            self.folder_label.configure(text=f"Path: {display}", text_color="gray")

    def reset_ui(self):
        self.folderpath = None
        self.wants_restart = False
        self.folder_btn.configure(text="1. Select Patient FOLDER", fg_color="#3b82f6", hover_color="#2563eb")
        self.folder_label.configure(text="No folder selected", text_color="gray")
        self.patient_id += 1
        self.id_label.configure(text=f"{self.patient_id:03d}")

    def inc_id(self):
        self.patient_id += 1
        self.id_label.configure(text=f"{self.patient_id:03d}")

    def dec_id(self):
        if self.patient_id > 1:
            self.patient_id -= 1
            self.id_label.configure(text=f"{self.patient_id:03d}")

    def trigger_start(self):
        if not self.folderpath:
            self.folder_label.configure(text="PLEASE SELECT A FOLDER FIRST!", text_color="red")
            return
            
        self.iconify()
        self.update() 
        
        pid = f"{self.patient_id:03d}"
        folder = self.folderpath
        
        batch = BatchManager(self, folder, pid)
        batch.run_batch()

if __name__ == "__main__":
    launcher = MedicalLauncher()
    launcher.mainloop()
