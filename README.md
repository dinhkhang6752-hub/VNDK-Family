<div align="center">

# VNDK Family

**AI-Powered True Parametric Revit MEP Family Generator & Automated 3-Layer QA Engine**

[![Revit](https://img.shields.io/badge/Autodesk%20Revit-2022%20%7C%202023%20%7C%202024-0696D7?logo=autodesk&logoColor=white)](#community-edition-free--open-source)
[![pyRevit](https://img.shields.io/badge/pyRevit-IronPython%202.7-3776AB?logo=python&logoColor=white)](#quick-install-community-edition)
[![Edition](https://img.shields.io/badge/Model-Open--Core%20(Free%20QA%20%2B%20Pro%20AI)-16A34A)](#community-vs-pro)
[![License](https://img.shields.io/badge/Community%20License-MIT-blue)](LICENSE)

*Automate MEP Revit Family production from 2D PDF catalogs, DWG/DXF drawings, and product photos — and verify every Family Type with automated 3D solid & connector QA.*

[English](#community-vs-pro) • [Tiếng Việt](#tiếng-việt) • [Free Download](#quick-install-community-edition) • [VNDK Family Pro](PRO_EDITION.md)

</div>

---

<!-- Replace this block with your 20-30s demo GIF: ![VNDK Family Demo](assets/demo.gif) -->
> **Demo Workflow:** Upload PDF / DWG / DXF / Photo inside Revit -> Select AI (`Gemini`, `Claude`, `ChatGPT`, `Antigravity`, or offline `Ollama`) -> Click **Tạo Family** -> Generate a live-flexing `.rfa` + 4-view `QA_Report.html` + `QA_Report.csv`.

---

## Community vs. Pro

**VNDK Family** follows an **Open-Core** model: the **3-Layer Automated Family QA Checker (`Check Family`)** and sample catalogue Spec CSV templates are **100% free and open-source (MIT)**, while the **Direct AI-to-Revit Parametric Generator (`VNDK Family` & `Create Family`)** is available in **VNDK Family Pro**.

| Feature | Community Edition (Free / MIT) | VNDK Family Pro (Commercial) |
| :--- | :---: | :---: |
| **`Check Family`** — 3-Layer Automated QA Auditor for any `.rfa` | Included | Included |
| Auto-flex all Family Types (rolled-back, non-destructive) & detect `Static Geometry` | Included | Included |
| Measure real 3D `Solid` bounding boxes (`L`, `W`, `H`, `Z_min`) & MEP connectors | Included | Included |
| Auto-export 4 Shaded+Fine PNG views + `QA_Report.html` + `QA_Report.csv` (WPS / Excel) | Included | Included |
| Sample Catalogue Spec CSVs (`SHINWA`, `TRANE`, Blank Template) | Included | Included |
| **`VNDK Family`** — Direct PDF / DWG / DXF / Photo -> AI -> Revit `.rfa` | — | **Pro** |
| **Revit CAD Pre-Extractor** (reads binary `.dwg`/`.dxf` exact mm + flanges + PNG) | — | **Pro** |
| **5 AI Engines** (`Gemini`, `Claude`, `ChatGPT`, `Antigravity` Bridge, Offline `Ollama`) | — | **Pro** |
| **Self-Healing Full-Flex JSON Validator** + **AI Vision 3D Re-Check Loop** | — | **Pro** |
| **True Parametric Compiler** (`parametric_box`, `ladder_assembly`, hollow flanges, native hatches) | — | **Pro** |
| **Fast Incremental Patcher** (`Update_VNDK_Family.bat`) & Priority MEP Templates | — | **Pro** |

👉 **[See VNDK Family Pro Details & Licensing (`PRO_EDITION.md`)](PRO_EDITION.md)**

---

## Community Edition (Free & Open-Source)

Stop manually opening 20+ Family Types and eyeballing pipe directions before loading vendor families into your BIM coordination model. **`Check Family`** works on **any** `.rfa` file (in-house, vendor-downloaded, or AI-generated):

1. **Layer 1 — 3D Solid Flex Audit:** Iterates through every `FamilyType` inside a rolled-back Revit `Transaction` (your `.rfa` stays untouched), measures actual 3D solid bounding boxes (filtering out clearance frames and below-floor anchors), and flags `STATIC GEOMETRY` or zero-volume solids.
2. **Layer 2 — Catalogue Ground-Truth Diff:** Compares real 3D dimensions and every `ConnectorElement` (Pipe diameter, Rectangular Duct W×H, Electrical, and outward normal vector) against your `Spec_*.csv`.
3. **Layer 3 — Visual 4-View Report:** Exports `01_Top`, `02_Front`, `03_Side`, and `04_3D_Iso` (Shaded + Fine), opens a color-coded **`QA_Report.html`**, and saves **`QA_Report.csv`** (UTF-8 BOM — opens directly in **WPS Office** & Microsoft Excel).

### Quick Install (Community Edition)

1. Clone this repository or download **`VNDK_Family_Community.zip`** from **[Releases](../../releases)**.
2. Double-click **`community/Install_Check_Family.bat`** to add the **`Check Family`** button to your pyRevit `VNDK` tab.
3. Open Revit (2022 / 2023 / 2024) -> **pyRevit** tab -> click **Reload**.
4. Open any `.rfa` family (or run from a project), click **`Check Family`**, and pick a Spec CSV from `samples/specs/` (or click **Cancel** for free-form 3D measurement).

---

## Repository Structure

```text
VNDK_Family/
├── README.md                              # Project overview (Open-Core)
├── LICENSE                                # MIT License (Community Edition)
├── PRO_EDITION.md                         # VNDK Family Pro features & licensing
├── .gitignore                             # Strict IP & API-key protection rules
├── assets/                                # Demo GIFs & screenshots (add yours here)
├── community/
│   ├── Install_Check_Family.bat           # 1-Click installer (Free Community QA)
│   ├── Install_Check_Family.ps1
│   └── CheckFamily.pushbutton/            # Standalone 3-Layer QA Checker (MIT)
│       ├── script.py
│       ├── bundle.yaml
│       └── icon.png
└── samples/
    └── specs/                             # Sample Catalogue Ground-Truth CSVs
        ├── Spec_SHINWA_SDC-U_150-250.csv
        ├── Spec_TRANE_VDT_48Types.csv
        └── Spec_TEMPLATE.csv
```

---

## Tiếng Việt

**VNDK Family** được phát hành theo mô hình **Open-Core** dành cho kỹ sư MEP/BIM sử dụng **Autodesk Revit (2022–2024 / pyRevit)**:

* **Bản Community (Miễn phí & Mã nguồn mở — MIT):** Cung cấp đầy đủ nút **`Check Family`** chạy độc lập để kiểm duyệt **QA 3 lớp** cho mọi file `.rfa` (tự duyệt toàn bộ Family Types, đo khối Solid 3D thực, phát hiện lỗi `Static Geometry`, đối chiếu kích thước & hướng đầu nối MEP với file CSV, xuất 4 ảnh PNG + `QA_Report.html` + `QA_Report.csv` mở trực tiếp bằng **WPS Office**), kèm sẵn bộ file `Spec_*.csv` mẫu.
* **Bản VNDK Family Pro (Thương mại):** Mở khóa trọn bộ quy trình tự động hóa từ **PDF Catalogue / DWG / DXF / Ảnh thiết bị → AI (`Gemini`, `Claude`, `ChatGPT`, `Antigravity`, `Ollama` Offline) → Revit Family tham biến co giãn thật (`.rfa`) → Auto-QA & AI kiểm tra ảnh 3D**. Xem chi tiết tại **[`PRO_EDITION.md`](PRO_EDITION.md)**.

---

## Contact & Commercial Inquiries

Developed by **Võ Ngọc Đình Khang (VNDK)** — MEP/BIM Automation Engineer.
* **GitHub:** [github.com/dinhkhang6752-hub/VNDK-Family](https://github.com/dinhkhang6752-hub/VNDK-Family)
* **Pro License / Custom MEP Family Automation:** Open a GitHub Issue tagged `pro-inquiry` or contact directly via GitHub profile.
