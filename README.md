# 🌊 Medical Batch Analysis Hub (v2.0)

[![Release](https://img.shields.io/badge/Release-v2.0.1-success)](#) 
[![Platform](https://img.shields.io/badge/Platform-macOS%20%7C%20Windows-blue)](#)

A fully automated, offline computer vision tool built to analyze, quantify, and track clinical motor control drawings (wave shapes). 

This software replaces manual ruler-and-paper measurements with a streamlined, deterministic batch-processing pipeline. It calculates shape similarity, lengths, and areas, and tracks clinical error flags across multiple patient repetitions, culminating in a Smart Clinical Dashboard.

## ✨ What's New in V2.0
* **Full UI Overhaul:** Completely transitioned from legacy OpenCV windows to a sleek, Dark Mode native interface (`CustomTkinter`).
* **Maximized Workspace:** Analysis now occurs on a high-resolution, full-screen canvas for maximum clinical precision.
* **Interactive Clinical Sidebar:** Say goodbye to keyboard shortcuts. Toggle clinical error flags (Tremors, Lifting Pen, etc.) directly via interactive checkboxes.
* **Dynamic ROI Selection:** Seamless drag-and-drop bounding box creation to isolate the exact wave shape before tracing.
* **Cross-Platform Standalone:** Officially supports both Windows and macOS natively without requiring a Python installation.

## 🚀 How to Use

### The 2-Step Workflow
1. **Launch & Select:** Open the app and click **Select Patient FOLDER**. Assign a Patient ID and start the batch.
2. **Tagging:** For each scan, select the Test Version, Repetition, and Wave Type.
3. **STEP 1 (Isolation):** Drag a red bounding box around the target wave to extract the ink via computer vision.
4. **STEP 2 (Clinical Trace):**
   * **Auto-Calibration:** Click the *Start* and *End* of the wave. The system instantly auto-calibrates pixels to centimeters based on the selected sheet version.
   * **Geometry:** Click the 4 vertices of the bounding parallelogram.
5. **Flags & Save:** Tick any observed manual clinical flags in the right sidebar and click **Save & Next Phase**.
6. **Smart Dashboard:** Once the folder is complete, review the aggregated clinical insights and click **Save CSV Report** for statistical analysis (Excel/SPSS).

---

## 📥 Installation & Download

You do not need to install Python or know how to code to use this software. Everything runs 100% locally to guarantee patient data privacy.

👉 **[Download the Latest Version Here (Releases Page)]([https://github.com/YOUR_USERNAME/YOUR_REPO/releases/latest](https://github.com/ADeBona/MedicalBatchHub/releases/tag/v2.0.1))**
*(Note: Remember to replace the link above with your actual GitHub releases URL!)*

### For Windows Users
1. Download `MedicalBatchHub_v2.0.1_Windows.zip` from the Releases page.
2. Extract the entire folder to your PC.
3. Open the folder and double-click `MedicalBatchHub.exe` to launch the app. *(Do not move the .exe outside of its folder).*

### For macOS Users
1. Download `MedicalBatchHub_v2.0.1_Mac.zip` from the Releases page.
2. Extract the `.zip` file — inside you will find the `.app` file.
3. Move the app to your **Applications** folder or **Desktop**.
4. **Crucial macOS Security Step:** Because this is an unsigned scientific tool, Apple's Gatekeeper will block it on the first run. 
   * **Right-click** the app and select **Open**. You will get a warning, but you will now have the option to click **"Open Anyway"**.
   * *If macOS says the app is "damaged", open your Mac's `Terminal` and run this command to clear the strict security flag:*
     ```bash
     xattr -cr /Applications/MedicalBatchHub_V2.app
     ```

---

## 🔬 Scientific Methodology & Output

The software relies on a deterministic Computer Vision pipeline rather than generative guessing. 

* **Morphological Skeletonization:** Pen strokes are mathematically eroded to a 1-pixel-wide "skeleton" using iterative cross-shaped structuring elements. This ensures geometry is based purely on the movement trajectory, eliminating bias from pen thickness or pressure.
* **Hausdorff Distance Similarity:** To calculate how closely a patient's drawing matches the perfect reference wave, the engine utilizes the Directed Hausdorff Distance algorithm:
  $$h(A, B) = \max_{a \in A} \min_{b \in B} ||a - b||$$
  Unlike average distance formulas, this strictly penalizes maximum deviations (such as sudden tremor spikes), making it highly sensitive to motor control loss.

### Exported CSV Metrics:
* **Shape Similarity:** (%) Calculated via Directed Hausdorff Distance.
* **Geometry:** Trajectory Length (cm), Area (cm²), and Diagonals (d1/d2).
* **Clinical Errors (Auto):** Length Deviation (`E`) and Aspect Ratio (`AR_flag`).
* **Clinical Errors (Manual):** `AD`, `B`, `D_h`, `D_v`, `I_r`, `I_s`, `L`, `S`.
* **Total Errors:** A cumulative severity score per execution.
