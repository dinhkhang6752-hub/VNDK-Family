# VNDK Family Pro

**Direct PDF / DWG / DXF / Photo to True Parametric Revit MEP Families — Inside Autodesk Revit**

While the open-source **Community Edition (`Check Family`)** automates QA auditing of existing `.rfa` files, **VNDK Family Pro** automates the entire creation pipeline from manufacturer catalogs to production-ready parametric Revit Families.

---

## What Is Included in VNDK Family Pro

1. **`VNDK Family` (Direct AI-to-Revit Ribbon Tool)**
   * Upload multi-page **PDF catalogs**, **DWG/DXF** drawings, and real equipment **photos** in a clean, minimalist Revit UI.
   * **Revit CAD Pre-Extractor:** Reads binary `.dwg`/`.dxf` via Revit API to extract millimeter bounding boxes, layers, circular flanges/nozzles, and a 1600px preview PNG before AI analysis.
   * **5 AI Engines:** Switch seamlessly between **Gemini**, **Claude**, **ChatGPT**, **Antigravity** (local CLI / zero-API-cost Watch-Folder Bridge), and **Ollama** (100% offline for confidential projects).
   * **Self-Healing Full-Flex Validator:** Simulates Revit formulas and Reference Plane positions across every Family Type prior to compilation, automatically catching and repairing `Static Geometry` or dimension sign-flip errors.
2. **`Create Family` (True Parametric Compiler Engine)**
   * Locks flexing casings, steel frames, recessed basins, and access doors to symmetric `EQ` Reference Planes + positive offset chains.
   * Supports `parametric_box`, `parametric_frame`, `ladder_assembly`, native `NewRevolution`, parallel-plane `NewBlend`, hollow 90° `sweep_arc` elbows, drilled flanges (`bolt_holes`), 6-sided hex bolts + washers, and native Revit Model `FillPatternElement` hatches (vertical FRP siding, horizontal louvers, 45° cross-hatch).
   * Auto-binds Pipe, Rectangular Duct (with local axis check), and Electrical connectors to Family Type parameters.
3. **Closed-Loop QA & AI Vision Re-Check**
   * Runs 3-layer QA immediately after building `.rfa`, exports 4-view PNGs + `QA_Report.html` + `QA_Report.csv` (WPS Office & Excel), and optionally sends failed 3D views back to AI to auto-patch defects.
4. **Verified Starter Blueprint Pack & Fast Patcher**
   * Ready-to-compile parametric blueprints for Cooling Towers (SHINWA `SDC-U`/`SNC-U`, EBARA `CDW`), 48-Type AHUs (TRANE `VDT`), and Submersible Sewage Pumps with QDC (EBARA `DKE`).
   * Includes **`Update_VNDK_Family.bat`** for drag-and-drop single-file updates with automatic backups.

---

## Licensing Plans

| Tier | Best For | Includes |
| :--- | :--- | :--- |
| **Solo Engineer** | Freelance MEP/BIM engineers & modelers | 1 workstation license, all 5 AI connectors (BYO API key / Antigravity / Ollama), starter blueprint library, 12 months updates |
| **BIM Team (5 Seats)** | MEP design consultancies & contractors | 5 workstation licenses, shared Spec CSV library, onboarding walkthrough, priority Japanese/JIS & ISO template tuning |
| **Custom / Enterprise** | BIM departments & equipment manufacturers | Unlimited internal seats, custom Revit Shared Parameters mapping, private catalog-to-family batch pipeline |

---

## Security & Compatibility

* **Revit Versions:** Autodesk Revit 2022, 2023, 2024 (via pyRevit).
* **Spreadsheet Compatibility:** Native UTF-8 BOM `.csv` exports — works out of the box with **WPS Office** and Microsoft Excel (no Office COM dependency).
* **API Key Privacy:** Stored strictly in local `%APPDATA%\VNDK\vndk_family_config.json`; never embedded in `.rfa` files or sent to third-party servers.

---

## How to Get VNDK Family Pro

* Open a GitHub Issue on **[dinhkhang6752-hub/VNDK-Family](https://github.com/dinhkhang6752-hub/VNDK-Family/issues)** with the title `[Pro Inquiry]` and your target equipment types.
* Or contact **Võ Ngọc Đình Khang (VNDK)** directly for a live 10-minute demo using your own PDF catalog.
