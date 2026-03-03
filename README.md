# 🌊 Medical Batch Analysis Hub

A fully automated, offline computer vision tool built in Python to analyze, quantify, and track clinical motor control drawings (wave shapes). 

This software replaces manual ruler-and-paper measurements with a streamlined batch-processing pipeline. It calculates shape similarity (Hausdorff distance), lengths, areas, and tracks clinical error flags across multiple patient repetitions, culminating in a Smart Clinical Dashboard.

## ✨ Key Features
* **Batch Processing:** Select a patient's folder and the app will smoothly loop through all scans without interrupting the workflow.
* **Auto-Calibration:** Automatically scales pixels to centimeters using the Reference Wave, dynamically adjusting based on the test version (`v1`, `v2`, or `v3`).
* **Advanced Computer Vision:** Uses OpenCV and Skeletonization to extract the drawn ink and overlay it against the perfect reference target.
* **Smart Clinical Dashboard:** Automatically analyzes the patient's data at the end of the batch, generating plain-English clinical insights (e.g., comparing Dominant vs. Non-Dominant hands, or evaluating learning curves over time).
* **Data Export:** Outputs a clean, structured `.csv` file containing both the raw execution data and a formatted matrix of aggregate means, ready for Excel or SPSS.

## 🚀 How to Use

### 1. The Workflow
1. Launch the app and click **Select Patient FOLDER**.
2. For each scan, a preview window will ask you to tag the image (Test Version, Repetition, Wave Type).
3. **Reference Phase:** Trace the start and end of the reference wave. The app instantly auto-calibrates the physical scale.
4. **Execution Phase:** Click the 4 vertices of the parallelogram boundary.
5. **Flags:** Tick any observed manual clinical flags (1-8 on your keyboard) and click **Save & Next**.
6. Close the visual plot to automatically proceed to the next scan.
7. Upon finishing the folder, the **Clinical Batch Dashboard** will appear and the CSV will be saved in the patient's folder.

---

## 💻 Installation & Running

### For Windows Users
You do not need to install Python. 
1. Go to the **Actions** tab in this repository.
2. Click on the latest successful `Build Windows EXE` run.
3. Scroll down to the **Artifacts** section and download `MedicalBatchHub-Windows.zip`.
4. Extract the folder, double-click `MedicalBatchHub.exe`, and start analyzing.

### For macOS Users
You do not need to install Python.
1. Download **[Waves Analysis Hub.zip](./Waves%20Analysis%20Hub.zip)**  
   *(This file contains the macOS `.app` version of the software.)*
2. Extract the `.zip` file — inside you will find `MedicalAnalysisHub.app`.
3. **Crucial:** Move the `.app` file to your **Applications** folder or **Desktop** before opening it.
4. **Bypassing Gatekeeper:**   * Since this is a custom scientific tool, macOS will initially block it. 
   * **Right-click** the app and select **Open**. You will get a warning, but you will now have the option to click **"Open Anyway"**.
   * *If macOS says the app is "damaged", it is just a strict security flag. Open your Mac's `Terminal` and run this command to clear the flag:*
     ```bash
     xattr -cr /Applications/MedicalAnalysisHub.app
     ```
     *(Adjust the path if you placed the app on your Desktop).*

## 📊 Output Data Metrics
The final exported CSV includes:
* **Shape Similarity:** (%) Calculated via Directed Hausdorff Distance.
* **Geometry:** Trajectory Length (cm), Area (cm²), and Diagonals (d1/d2).
* **Clinical Errors (Auto):** Length Deviation (`E`) and Aspect Ratio (`AR_flag`).
* **Clinical Errors (Manual):** `AD`, `B`, `D_h`, `D_v`, `I_r`, `I_s`, `L`, `S`.
* **Total Errors:** A cumulative score of all mechanical and shape errors per wave.
