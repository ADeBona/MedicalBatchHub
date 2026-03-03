import customtkinter as ctk
from tkinter import filedialog
from PIL import Image
import cv2
import numpy as np
import pandas as pd
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from scipy.spatial.distance import directed_hausdorff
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
            content += f"  Shape Similarity : {r['Similarity_Score']}%\n"
            content += f"  Length / Area    : {r['Length_cm']} cm / {r['Area_cm2']} cm2\n"
            content += f"  Diagonals (d1/d2): {r['Diag1_cm']} cm / {r['Diag2_cm']} cm\n"
            content += f"  Auto-Flags       : E={r['E']} | AR_flag={r['AR_flag']}\n"
            content += f"  Manual-Flags     : AD={r['AD']} | B={r['B']} | Dh={r['D_h']} | Dv={r['D_v']}\n"
            content += f"                   : Ir={r['I_r']} | Is={r['I_s']} | L={r['L']} | S={r['S']}\n"
            content += f"  => TOTAL ERRORS  : {r['Total_Errors']}\n"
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
                    score = row["Similarity_Score"] if row else 0
                    ax.scatter(pts[:,0], pts[:,1], color=colors[m], s=4, label=f"{m} ({score}%)")
            
            legend = ax.legend(markerscale=3)
            for t in legend.get_texts(): t.set_color("black")
            
            ax.grid(True, alpha=0.2)
            ax.axis('equal')

            canvas = FigureCanvasTkAgg(fig, master=plot_frame)
            canvas.draw()
            canvas.get_tk_widget().pack(fill="both", expand=True, padx=10, pady=10)


# ==========================================
# 2. THE OPENCV CLINICAL ENGINE
# ==========================================
class MedicalAnalyzer:
    def __init__(self, image_path, patient_id, version, repetition, wave_type):
        self.original = cv2.imread(image_path)
        self.patient_id = patient_id
        self.version = version
        self.repetition = repetition
        self.wave_type = wave_type

        self.ref_lengths_table = {
            'v1': {'w1': 9.3, 'w2': 9.7, 'w3': 10.3, 'w4': 6.4},
            'v2': {'w1': 8.6, 'w2': 9.2, 'w3': 9.7,  'w4': 6.0},
            'v3': {'w1': 8.8, 'w2': 8.9, 'w3': 9.4,  'w4': 5.9}
        }
        
        self.real_ref_length_cm = self.ref_lengths_table.get(version, {}).get(wave_type, 10.0)

        h, w = self.original.shape[:2]
        self.scale = 800 / h
        if self.scale > 1: self.scale = 1
        new_w, new_h = int(w * self.scale), int(h * self.scale)
        self.img_scaled = cv2.resize(self.original, (new_w, new_h))
        self.gray = cv2.cvtColor(self.img_scaled, cv2.COLOR_BGR2GRAY)

        self.sidebar_w = 350
        self.total_w = new_w + self.sidebar_w
        self.total_h = new_h
        self.display = np.zeros((self.total_h, self.total_w, 3), dtype=np.uint8)

        self.states = ["REFERENCE", "DOMINANT", "NON-DOMINANT", "BLIND"]
        self.state_idx = 0
        
        self.calib_px_to_cm = 0.0
        self.clicks = []
        self.results = []
        self.wave_shapes = {}

        self.flag_keys = ["AD", "B", "D_h", "D_v", "I_r", "I_s", "L", "S"]
        self.current_flags = {k: 0 for k in self.flag_keys}
        self.ui_buttons = {}
        self.live_meas = {"Len": 0, "Area": 0, "D1": 0, "D2": 0}

    def run_all_rois(self):
        modes = ["REFERENCE", "DOMINANT", "NON-DOMINANT", "BLIND"]
        for mode in modes:
            pts = self.extract_roi_shape(mode)
            if pts is not None:
                self.wave_shapes[mode] = pts
        cv2.destroyWindow("STEP 1: ROI SELECTION")
        cv2.waitKey(1)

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
            if cv2.countNonZero(temp_img) == 0:
                break
        return skel

    def extract_roi_shape(self, mode_name):
        roi_img = self.img_scaled.copy()
        cv2.rectangle(roi_img, (0, 0), (self.img_scaled.shape[1], 70), (255, 255, 255), -1)
        cv2.putText(roi_img, f"DRAW BOX AROUND: {mode_name}", (20, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
        cv2.putText(roi_img, "Press SPACE to confirm, or C to cancel.", (20, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)
        
        r = cv2.selectROI("STEP 1: ROI SELECTION", roi_img, showCrosshair=True, fromCenter=False)
        if r[2] == 0 or r[3] == 0: return None

        x, y, w, h = int(r[0]), int(r[1]), int(r[2]), int(r[3])
        crop = self.gray[y:y+h, x:x+w]
        skel = self.skeletonize(crop)
        
        sy, sx = np.where(skel > 0)
        if len(sx) == 0: return None
        
        pts = np.column_stack((sx, -sy))
        return pts - np.mean(pts, axis=0)

    def compare_hausdorff(self, ref_pts, tar_pts):
        if ref_pts is None or tar_pts is None: return 0.0
        def scale_norm(p): return p / (np.std(p) + 1e-6)
        p1, p2 = scale_norm(ref_pts), scale_norm(tar_pts)
        dist = max(directed_hausdorff(p1, p2)[0], directed_hausdorff(p2, p1)[0])
        return round(max(0.0, (1.0 - dist) * 100.0), 1)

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

    def run_clinical_ui(self):
        cv2.namedWindow("STEP 2: Clinical Analysis", cv2.WINDOW_NORMAL)
        cv2.setMouseCallback("STEP 2: Clinical Analysis", self.mouse_cb)

        while self.state_idx < len(self.states):
            self.draw_ui()
            cv2.imshow("STEP 2: Clinical Analysis", self.display)
            k = cv2.waitKey(20) & 0xFF
            if k == 27: break
            if k in [ord('n'), ord('N')]: self.process_next()
            if k in [ord('r'), ord('R')]: self.clicks = []
            if ord('1') <= k <= ord('8'):
                key = self.flag_keys[k - ord('1')]
                self.current_flags[key] = 1 - self.current_flags[key]

        cv2.destroyWindow("STEP 2: Clinical Analysis")
        cv2.waitKey(1)

    def draw_ui(self):
        self.display[:, :self.img_scaled.shape[1]] = self.img_scaled
        cv2.rectangle(self.display, (self.img_scaled.shape[1], 0), (self.total_w, self.total_h), (250, 250, 250), -1)
        x, y = self.img_scaled.shape[1] + 15, 30
        mode = self.states[self.state_idx] if self.state_idx < len(self.states) else "DONE"

        cv2.putText(self.display, f"PATIENT: {self.patient_id} ({self.repetition})", (x, y), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0,0,0), 1)
        cv2.putText(self.display, f"WAVE: {self.wave_type} | VER: {self.version}", (x, y+20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0,0,0), 1)
        cv2.putText(self.display, f"PHASE: {mode}", (x, y+55), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0,0,150), 2)
        y += 85
        
        if len(self.clicks) < 2:
            instr = "1. Click START and END of wave (Len)"
            if mode == "REFERENCE":
                cv2.putText(self.display, f"[Auto-Calibrates to {self.real_ref_length_cm} cm]", (x, y+20), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0,150,0), 1)
        elif len(self.clicks) < 6:
            instr = "2. Click 4 vertices of Parallelogram"
        else:
            instr = "3. Tick Flags and click SAVE [N]"
            
        cv2.putText(self.display, instr, (x, y), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (100,100,100), 1)
        y += 40

        cv2.rectangle(self.display, (x, y), (self.total_w - 15, y + 110), (230,230,230), -1)
        cv2.putText(self.display, f"Length: {self.live_meas['Len']:.2f} cm", (x+10, y+20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0,0,0), 1)
        cv2.putText(self.display, f"Area: {self.live_meas['Area']:.2f} cm2", (x+10, y+45), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0,0,0), 1)
        cv2.putText(self.display, f"Diag 1: {self.live_meas['D1']:.2f} cm", (x+10, y+70), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0,0,0), 1)
        cv2.putText(self.display, f"Diag 2: {self.live_meas['D2']:.2f} cm", (x+10, y+95), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0,0,0), 1)
        y += 130

        if mode != "REFERENCE":
            cv2.putText(self.display, "MANUAL FLAGS (Keys 1-8):", (x, y), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0,0,0), 2)
            y += 20
            for i, key in enumerate(self.flag_keys):
                bx, by = x + ((i % 2) * 140), y + ((i // 2) * 35)
                checked = self.current_flags[key] == 1
                cv2.rectangle(self.display, (bx, by), (bx+20, by+20), ((0,150,0) if checked else (200,200,200)), (-1 if checked else 2))
                cv2.rectangle(self.display, (bx, by), (bx+20, by+20), (50,50,50), 1)
                cv2.putText(self.display, key, (bx+30, by+15), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0,0,0), 1)
                self.ui_buttons[key] = (bx, by, bx+30, by+25)
            y += 160

        can_save = (len(self.clicks) == 6)
        cv2.rectangle(self.display, (x, y), (self.total_w - 15, y + 40), ((0,150,0) if can_save else (200,200,200)), -1)
        cv2.putText(self.display, "SAVE & NEXT [N]", (x+40, y+25), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255,255,255), 2)
        self.ui_buttons["NEXT"] = (x, y, self.total_w - 15, y + 40)

        for i, pt in enumerate(self.clicks):
            cv2.circle(self.display, pt, 4, (0,0,255), -1)
            if i == 1: cv2.line(self.display, self.clicks[0], self.clicks[1], (255,100,0), 2)
            if len(self.clicks) == 6:
                pts = np.array(self.order_points_clockwise(self.clicks[2:6]), np.int32)
                cv2.polylines(self.display, [pts], True, (0,255,0), 2)
                cv2.line(self.display, pts[0], pts[2], (0,0,255), 1)
                cv2.line(self.display, pts[1], pts[3], (0,0,255), 1)

    def mouse_cb(self, event, x, y, flags, param):
        if event == cv2.EVENT_LBUTTONDOWN:
            if x < self.img_scaled.shape[1]:
                if len(self.clicks) < 6:
                    self.clicks.append((x, y))
                    if self.states[self.state_idx] == "REFERENCE" and len(self.clicks) == 2:
                        dist_px = math.dist(self.clicks[0], self.clicks[1]) or 1
                        self.calib_px_to_cm = self.real_ref_length_cm / dist_px
                        self.calculate_live_geometry()
                    elif len(self.clicks) >= 2 and self.calib_px_to_cm > 0:
                        self.calculate_live_geometry()
            else:
                for k, (bx1, by1, bx2, by2) in self.ui_buttons.items():
                    if bx1 <= x <= bx2 and by1 <= y <= by2:
                        if k == "NEXT": self.process_next()
                        else: self.current_flags[k] = 1 - self.current_flags[k]

    def process_next(self):
        if len(self.clicks) < 6: return

        mode = self.states[self.state_idx]
        l_cm, a_cm2, d1, d2 = self.live_meas["Len"], self.live_meas["Area"], self.live_meas["D1"], self.live_meas["D2"]
        flag_e, flag_ar, hausdorff = 0, 0, 0.0

        if mode == "REFERENCE":
            hausdorff = 100.0
        else:
            if self.real_ref_length_cm > 0 and abs((l_cm - self.real_ref_length_cm) / self.real_ref_length_cm) > 0.25: flag_e = 1
            if min(d1, d2) > 0 and (max(d1, d2) / min(d1, d2)) >= 1.8: flag_ar = 1
            if "REFERENCE" in self.wave_shapes and mode in self.wave_shapes:
                hausdorff = self.compare_hausdorff(self.wave_shapes["REFERENCE"], self.wave_shapes[mode])

        total_err = flag_e + flag_ar + sum(self.current_flags.values()) if mode != "REFERENCE" else 0

        self.results.append({
            "Patient_ID": self.patient_id, "Repetition": self.repetition, "Wave_Type": self.wave_type,
            "Mode": mode, "Similarity_Score": hausdorff, "Length_cm": round(l_cm, 2), "Area_cm2": round(a_cm2, 2),
            "Diag1_cm": round(d1, 2), "Diag2_cm": round(d2, 2), "E": flag_e, "AR_flag": flag_ar,
            **self.current_flags, "Total_Errors": total_err
        })

        self.state_idx += 1
        self.clicks = []
        self.live_meas = {"Len": 0, "Area": 0, "D1": 0, "D2": 0}
        self.current_flags = {k: 0 for k in self.flag_keys}

    def run(self):
        self.run_all_rois()
        self.run_clinical_ui()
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
            
        self.image_files = list(set(self.image_files))
            
    def run_batch(self):
        if not self.image_files:
            err = ctk.CTkToplevel(self.master)
            err.title("Error")
            err.geometry("300x150")
            err.grab_set()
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
                
            analyzer = MedicalAnalyzer(img_path, self.patient_id, ver, rep, wav)
            res = analyzer.run()
            self.all_data.extend(res)
            
            summary = WaveSummaryWindow(self.master, self.patient_id, wav, rep, res, analyzer.wave_shapes, idx+1, total)
            self.master.wait_window(summary) 
            
        result = self.calculate_aggregates()
        
        if result:
            df_raw, df_agg, df_exec = result
            final_dash = FinalDashboardWindow(self.master, self.patient_id, df_raw, df_agg, df_exec)
            self.master.wait_window(final_dash)
            
        # TASTO RESTART: Riavvia o chiudi in base a cosa ha cliccato l'utente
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

        metrics = ['Similarity_Score', 'Area_cm2', 'Length_cm', 'Diag_Ratio_Actual', 'Total_Errors']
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
        
        cols = ["Patient_ID", "Repetition", "Wave_Type", "Mode", "Similarity_Score", 
                "Length_cm", "Area_cm2", "Diag1_cm", "Diag2_cm", "Diag_Ratio_Actual",
                "E", "AR_flag", "AD", "B", "D_h", "D_v", "I_r", "I_s", "L", "S", "Total_Errors"]
        
        df_raw = df.reindex(columns=cols).fillna(0)
        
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

[ 4. CLINICAL FLAGS (Keys 1-8) ]
Use your keyboard (1 through 8) or click to toggle manual clinical observations:
• AD: Abnormal Deviation
• B: Blocking / Hesitation
• D_h: Horizontal Distortion
• D_v: Vertical Distortion
• I_r: Irregular Rhythm
• I_s: Inconsistent Speed
• L: Lifting Pen
• S: Tremor / Shaking
Press [N] to Save and proceed.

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
        
        ctk.CTkLabel(self, text="CLINICAL BATCH DASHBOARD", font=ctk.CTkFont(size=22, weight="bold")).pack(pady=(15, 5))
        
        self.status_label = ctk.CTkLabel(self, text="Review your data below, then export to CSV.", text_color="#f59e0b", font=ctk.CTkFont(weight="bold"))
        self.status_label.pack()
        
        txt = ctk.CTkTextbox(self, width=850, height=480, font=("Courier", 13))
        txt.pack(padx=20, pady=15)
        
        insights = "--- SMART CLINICAL INSIGHTS ---\n\n"
        if not df_exec.empty:
            dom_sim = df_exec[df_exec['Mode'] == 'DOMINANT']['Similarity_Score'].mean()
            nd_sim = df_exec[df_exec['Mode'] == 'NON-DOMINANT']['Similarity_Score'].mean()
            blind_sim = df_exec[df_exec['Mode'] == 'BLIND']['Similarity_Score'].mean()
            
            if pd.notna(dom_sim) and pd.notna(nd_sim):
                diff = dom_sim - nd_sim
                insights += f"[*] MOTOR CONTROL: Dominant hand averaged {dom_sim:.1f}% vs Non-Dominant {nd_sim:.1f}% (Diff: {diff:+.1f}%).\n"
            if pd.notna(blind_sim):
                insights += f"[*] PROPRIOCEPTION: Blind execution averaged {blind_sim:.1f}% shape similarity.\n"

            reps = sorted(df_exec['Repetition'].unique())
            if len(reps) >= 2:
                first_rep, last_rep = reps[0], reps[-1]
                first_sim = df_exec[df_exec['Repetition'] == first_rep]['Similarity_Score'].mean()
                last_sim = df_exec[df_exec['Repetition'] == last_rep]['Similarity_Score'].mean()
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
        table += f"{'CATEGORY':<22} | {'SIM (%)':<8} | {'AREA':<7} | {'LENGTH':<8} | {'D_RATIO':<7} | {'ERRORS':<6}\n"
        table += "-" * 75 + "\n"
        
        if not df_agg.empty:
            for _, row in df_agg.iterrows():
                mode = str(row['Mode']).replace('MEAN_', '')
                sim = f"{row['Similarity_Score']:.1f}"
                area = f"{row['Area_cm2']:.1f}"
                length = f"{row['Length_cm']:.1f}"
                d_rat = f"{row['Diag_Ratio_Actual']:.2f}"
                errs = f"{row['Total_Errors']:.1f}"
                
                if mode == "GRAND_MEAN_TOTAL":
                    table += "-" * 75 + "\n"
                table += f"{mode:<22} | {sim:<8} | {area:<7} | {length:<8} | {d_rat:<7} | {errs:<6}\n"

        txt.insert("0.0", insights + table)
        txt.configure(state="disabled") 
        
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(pady=10)

        # 1. SAVE CSV BUTTON
        ctk.CTkButton(btn_frame, text="📥 Save CSV Report", fg_color="#3b82f6", hover_color="#2563eb", width=180, height=40, font=ctk.CTkFont(weight="bold"), command=self.save_csv).pack(side="left", padx=10)
        
        # 2. NEW BATCH BUTTON (Looping)
        ctk.CTkButton(btn_frame, text="🔄 Start New Batch", fg_color="#10b981", hover_color="#059669", width=180, height=40, font=ctk.CTkFont(weight="bold"), command=self.restart_app).pack(side="left", padx=10)

        # 3. EXIT BUTTON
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
        
        # TASTO INFO PROFESSIONALE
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
            # Il pulsante diventa Verde quando la cartella è selezionata
            folder_name_only = os.path.basename(foldername)
            self.folder_btn.configure(text=f"📂 {folder_name_only} (Change)", fg_color="#10b981", hover_color="#059669")
            
            display = "..." + foldername[-30:] if len(foldername) > 30 else foldername
            self.folder_label.configure(text=f"Path: {display}", text_color="gray")

    def reset_ui(self):
        # Ripristina l'interfaccia quando si clicca "Start New Batch"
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
            
        self.withdraw()
        self.update() 
        
        pid = f"{self.patient_id:03d}"
        folder = self.folderpath
        
        batch = BatchManager(self, folder, pid)
        batch.run_batch()

if __name__ == "__main__":
    launcher = MedicalLauncher()
    launcher.mainloop()
