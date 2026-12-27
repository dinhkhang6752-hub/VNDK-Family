# -*- coding: utf-8 -*-
"""
VNDK Family — Check Family (Open-Source Community Edition | MIT License)
Target Path: 01_VNDK.extension\VNDK.tab\FamilyTools.panel\CheckFamily.pushbutton\script.py
Environment: pyRevit (IronPython 2.7.12) - Autodesk Revit 2022 / 2023 / 2024
Repository: https://github.com/dinhkhang6752-hub/VNDK-Family

Standalone 3-Layer Automated Revit Family QA Auditor:
  1. 3D Solid Flex Audit (switches every Family Type in a rolled-back transaction, detects Static Geometry).
  2. Catalogue Ground-Truth Diff (verifies L, W, Total H, Z_min, and every MEP Connector size & normal).
  3. Visual 4-View Audit (exports Top, Front, Side, 3D Shaded+Fine PNGs + QA_Report.html + WPS/Excel CSV).
"""

import os
import csv
import codecs
import math
import traceback
import clr

clr.AddReference('RevitAPI')
clr.AddReference('RevitAPIUI')
clr.AddReference('System.Windows.Forms')

import Autodesk.Revit.DB as DB
from Autodesk.Revit.DB import (
    Transaction, FilteredElementCollector,
    BuiltInParameter, XYZ,
    Options, Solid, GenericForm, Material,
    ConnectorElement, Domain,
    View, View3D, ViewPlan, ViewType,
    ViewFamilyType, ViewFamily, ViewOrientation3D,
    DisplayStyle, ViewDetailLevel,
    ImageExportOptions, ExportRange, ImageFileType, ImageResolution, ZoomFitType,
    IFailuresPreprocessor, FailureProcessingResult, FailureSeverity
)
from Autodesk.Revit.UI import TaskDialog
from System.Collections.Generic import List
from System.Windows.Forms import OpenFileDialog, DialogResult

try:
    STR_TYPES = (basestring,)
except NameError:
    STR_TYPES = (str,)

FEET_TO_MM = 304.8


def ft_to_mm(val_ft):
    return float(val_ft) * FEET_TO_MM


class SuppressWarningsPreprocessor(IFailuresPreprocessor):
    def PreprocessFailures(self, failuresAccessor):
        for failure in failuresAccessor.GetFailureMessages():
            if failure.GetSeverity() == FailureSeverity.Warning:
                failuresAccessor.DeleteWarning(failure)
        return FailureProcessingResult.Continue


# =============================================================================
# 3-LAYER AUTOMATED FAMILY QA CHECKER ENGINE (Community Edition — WPS & Excel Compatible)
# =============================================================================
def safe_float(val, default=None):
    if val is None:
        return default
    s = str(val).strip()
    if not s or s == "-":
        return default
    try:
        return float(s)
    except Exception:
        return default


def html_escape(s):
    if s is None:
        return u""
    t = unicode(s) if not isinstance(s, STR_TYPES) else s
    try:
        t = unicode(t)
    except Exception:
        pass
    return (t.replace(u"&", u"&amp;")
             .replace(u"<", u"&lt;")
             .replace(u">", u"&gt;")
             .replace(u'"', u"&quot;"))


def load_spec_csv(csv_path):
    specs = {}
    ordered_names = []
    with codecs.open(csv_path, "r", encoding="utf-8-sig") as f:
        lines = f.read().splitlines()
    if not lines:
        return specs, ordered_names
    utf8_lines = [ln.encode("utf-8") for ln in lines if ln.strip()]
    reader = csv.DictReader(utf8_lines)
    for row in reader:
        clean_row = {}
        for k, v in row.items():
            if k is None:
                continue
            kk = k.decode("utf-8").strip() if isinstance(k, str) else str(k).strip()
            vv = v.decode("utf-8").strip() if isinstance(v, str) else (str(v).strip() if v is not None else "")
            clean_row[kk] = vv
        tname = clean_row.get("TypeName", "")
        if tname:
            specs[tname] = clean_row
            ordered_names.append(tname)
    return specs, ordered_names


def parse_conn_spec(spec_str):
    items = []
    if not spec_str:
        return items
    for tok in spec_str.split("|"):
        tok = tok.strip()
        if not tok:
            continue
        parts = tok.split(":")
        if len(parts) < 3:
            continue
        sys_name = parts[0].strip()
        size_str = parts[1].strip().lower()
        norm_str = parts[2].strip().replace("(", "").replace(")", "").replace("[", "").replace("]", "")
        n_parts = [safe_float(x, 0.0) for x in norm_str.split(",")]
        if len(n_parts) != 3:
            n_parts = [0.0, 0.0, 1.0]
        nlen = math.sqrt(n_parts[0] ** 2 + n_parts[1] ** 2 + n_parts[2] ** 2)
        n_vec = (n_parts[0] / nlen, n_parts[1] / nlen, n_parts[2] / nlen) if nlen > 1e-6 else (0.0, 0.0, 1.0)
        is_duct = ("x" in size_str)
        if is_duct:
            sp = size_str.split("x")
            sa = safe_float(sp[0], 0.0)
            sb = safe_float(sp[1], 0.0) if len(sp) > 1 else 0.0
        else:
            sa = safe_float(size_str, 0.0)
            sb = 0.0
        items.append({"system": sys_name, "size_a": sa, "size_b": sb, "is_duct": is_duct, "normal": n_vec, "raw": tok})
    return items


class VNDKFamilyQAChecker(object):
    def __init__(self, uiapp, fam_doc, close_after, rfa_path, spec_csv_path):
        self.uiapp = uiapp
        self.app = uiapp.Application
        self.doc = fam_doc
        self.close_after = close_after
        self.rfa_path = rfa_path
        self.spec_csv_path = spec_csv_path
        self.mat_cache = {}
        self.specs = {}
        self.spec_order = []
        if spec_csv_path and os.path.exists(spec_csv_path):
            self.specs, self.spec_order = load_spec_csv(spec_csv_path)

    def _build_material_cache(self):
        self.mat_cache = {}
        for m in FilteredElementCollector(self.doc).OfClass(Material):
            self.mat_cache[m.Id.IntegerValue] = {"name": m.Name, "transparency": int(m.Transparency)}

    def _is_clearance_material(self, elem):
        try:
            mp = elem.get_Parameter(BuiltInParameter.MATERIAL_ID_PARAM)
            if mp:
                minfo = self.mat_cache.get(mp.AsElementId().IntegerValue, None)
                if minfo:
                    lname = minfo["name"].lower()
                    if "clearance" in lname or "manhole" in lname or minfo["transparency"] >= 20:
                        return True
        except Exception:
            pass
        return False

    def _measure_current_type(self):
        opt = Options()
        opt.DetailLevel = ViewDetailLevel.Fine
        opt.IncludeNonVisibleObjects = False
        solid_records = []
        empty_solids = 0

        for elem in FilteredElementCollector(self.doc).OfClass(GenericForm):
            if not elem.IsSolid or self._is_clearance_material(elem):
                continue
            geo = elem.get_Geometry(opt)
            if not geo:
                empty_solids += 1
                continue
            has_vol = False
            for g in geo:
                if isinstance(g, Solid) and g.Volume > 1e-6:
                    has_vol = True
                    bb = g.GetBoundingBox()
                    if bb is None:
                        continue
                    tf = bb.Transform
                    corners = [
                        tf.OfPoint(XYZ(bb.Min.X, bb.Min.Y, bb.Min.Z)),
                        tf.OfPoint(XYZ(bb.Max.X, bb.Min.Y, bb.Min.Z)),
                        tf.OfPoint(XYZ(bb.Min.X, bb.Max.Y, bb.Min.Z)),
                        tf.OfPoint(XYZ(bb.Max.X, bb.Max.Y, bb.Min.Z)),
                        tf.OfPoint(XYZ(bb.Min.X, bb.Min.Y, bb.Max.Z)),
                        tf.OfPoint(XYZ(bb.Max.X, bb.Min.Y, bb.Max.Z)),
                        tf.OfPoint(XYZ(bb.Min.X, bb.Max.Y, bb.Max.Z)),
                        tf.OfPoint(XYZ(bb.Max.X, bb.Max.Y, bb.Max.Z)),
                    ]
                    xs = [ft_to_mm(p.X) for p in corners]
                    ys = [ft_to_mm(p.Y) for p in corners]
                    zs = [ft_to_mm(p.Z) for p in corners]
                    if max(zs) <= 5.0:
                        continue
                    solid_records.append({
                        "xmin": min(xs), "xmax": max(xs),
                        "ymin": min(ys), "ymax": max(ys),
                        "zmin": min(zs), "zmax": max(zs),
                        "dx": max(xs) - min(xs), "dy": max(ys) - min(ys), "dz": max(zs) - min(zs),
                        "vol_l": g.Volume * 28.3168466
                    })
            if not has_vol:
                empty_solids += 1

        if not solid_records:
            return {"L_core": 0.0, "W_core": 0.0, "H_total": 0.0, "Z_min": 0.0, "solid_count": 0, "empty_solids": empty_solids, "connectors": []}

        full_zmin = min(r["zmin"] for r in solid_records)
        full_zmax = max(r["zmax"] for r in solid_records)
        core_recs = [r for r in solid_records if r["vol_l"] >= 15.0 and r["dx"] >= 50.0 and r["dy"] >= 50.0 and r["dz"] >= 50.0]
        if not core_recs:
            core_recs = solid_records

        conns = []
        for ce in FilteredElementCollector(self.doc).OfClass(ConnectorElement):
            dom = str(ce.Domain)
            cs = ce.CoordinateSystem
            orig, n = cs.Origin, cs.BasisZ
            sys_str = ""
            try:
                p_sys = ce.get_Parameter(BuiltInParameter.RBS_SYSTEM_CLASSIFICATION_PARAM)
                if p_sys:
                    sys_str = p_sys.AsString() or ""
            except Exception:
                pass
            if not sys_str:
                try:
                    sys_str = str(ce.SystemClassification)
                except Exception:
                    sys_str = dom
            size_a, size_b, is_duct = 0.0, 0.0, False
            if ce.Domain == Domain.DomainPiping:
                p_r = ce.get_Parameter(BuiltInParameter.CONNECTOR_RADIUS)
                p_d = ce.get_Parameter(BuiltInParameter.CONNECTOR_DIAMETER)
                if p_d and p_d.HasValue:
                    size_a = ft_to_mm(p_d.AsDouble())
                elif p_r and p_r.HasValue:
                    size_a = ft_to_mm(p_r.AsDouble()) * 2.0
            elif ce.Domain == Domain.DomainHvac:
                is_duct = True
                p_w = ce.get_Parameter(BuiltInParameter.CONNECTOR_WIDTH)
                p_h = ce.get_Parameter(BuiltInParameter.CONNECTOR_HEIGHT)
                if p_w and p_w.HasValue:
                    size_a = ft_to_mm(p_w.AsDouble())
                if p_h and p_h.HasValue:
                    size_b = ft_to_mm(p_h.AsDouble())
            conns.append({
                "domain": dom, "system": sys_str,
                "x": round(ft_to_mm(orig.X), 1), "y": round(ft_to_mm(orig.Y), 1), "z": round(ft_to_mm(orig.Z), 1),
                "normal": (round(n.X, 3), round(n.Y, 3), round(n.Z, 3)),
                "size_a": round(size_a, 1), "size_b": round(size_b, 1), "is_duct": is_duct
            })

        return {
            "L_core": round(max(r["ymax"] for r in core_recs) - min(r["ymin"] for r in core_recs), 1),
            "W_core": round(max(r["xmax"] for r in core_recs) - min(r["xmin"] for r in core_recs), 1),
            "H_total": round(full_zmax, 1), "Z_min": round(full_zmin, 1),
            "solid_count": len(solid_records), "empty_solids": empty_solids, "connectors": conns
        }

    def _normalize_sys_key(self, s):
        k = str(s or "").lower().replace(" ", "").replace("_", "")
        aliases = {
            "supplyhydronic": "hydronicsupply", "hydronicsupply": "hydronicsupply",
            "returnhydronic": "hydronicreturn", "hydronicreturn": "hydronicreturn",
            "domesticcoldwater": "domesticcoldwater", "domestichotwater": "domestichotwater",
            "sanitary": "sanitary", "supplyair": "supplyair", "returnair": "returnair",
            "exhaustair": "exhaustair", "powerbalanced": "electrical",
            "powerunbalanced": "electrical", "domainelectrical": "electrical", "electrical": "electrical",
        }
        for a, target in aliases.items():
            if a in k:
                return target
        return k

    def _evaluate_connectors(self, actual_conns, expected_str, tol_conn=2.0):
        expected_list = parse_conn_spec(expected_str)
        if not expected_list:
            return "SKIP", u"Khong co Spec dau noi", []
        used, details, fail_count = set(), [], 0
        for exp in expected_list:
            exp_sys = self._normalize_sys_key(exp["system"])
            en = exp["normal"]
            best_idx, best_score = None, 1e9
            for idx, act in enumerate(actual_conns):
                if idx in used:
                    continue
                act_sys = self._normalize_sys_key(act["system"])
                if act_sys != exp_sys and not (exp_sys == "electrical" and "electrical" in act["domain"].lower()):
                    continue
                an = act["normal"]
                if (en[0] * an[0] + en[1] * an[1] + en[2] * an[2]) < 0.90:
                    continue
                if exp["is_duct"]:
                    sz_err = min(abs(act["size_a"] - exp["size_a"]) + abs(act["size_b"] - exp["size_b"]),
                                 abs(act["size_a"] - exp["size_b"]) + abs(act["size_b"] - exp["size_a"]))
                else:
                    sz_err = abs(act["size_a"] - exp["size_a"])
                if sz_err < best_score:
                    best_score, best_idx = sz_err, idx
            if best_idx is None:
                fail_count += 1
                details.append({"expected": exp["raw"], "actual": u"THIEU / SAI HUONG", "status": "FAIL"})
            else:
                used.add(best_idx)
                act = actual_conns[best_idx]
                if exp_sys == "electrical":
                    ok = True
                    act_txt = u"Electrical @ ({},{},{}) n={}".format(act["x"], act["y"], act["z"], act["normal"])
                elif exp["is_duct"]:
                    ok = (best_score <= tol_conn * 2.0)
                    act_txt = u"{} {}x{} @ ({},{},{}) n={}".format(act["system"], act["size_a"], act["size_b"], act["x"], act["y"], act["z"], act["normal"])
                else:
                    ok = (abs(act["size_a"] - exp["size_a"]) <= tol_conn)
                    act_txt = u"{} DN{} @ ({},{},{}) n={}".format(act["system"], act["size_a"], act["x"], act["y"], act["z"], act["normal"])
                if not ok:
                    fail_count += 1
                details.append({"expected": exp["raw"], "actual": act_txt, "status": "PASS" if ok else "FAIL"})
        if len(actual_conns) != len(expected_list):
            return "FAIL", u"Lech so luong dau noi (Thuc te {} / Chuan {})".format(len(actual_conns), len(expected_list)), details
        if fail_count == 0:
            return "PASS", u"Khop {}/{} dau noi (co & huong)".format(len(expected_list), len(expected_list)), details
        return "FAIL", u"Loi {}/{} dau noi".format(fail_count, len(expected_list)), details

    def _export_4_views(self, out_dir, fam_base):
        exported = {}
        t = Transaction(self.doc, "VNDK Family QA: Export Views")
        fail_opts = t.GetFailureHandlingOptions()
        fail_opts.SetFailuresPreprocessor(SuppressWarningsPreprocessor())
        t.SetFailureHandlingOptions(fail_opts)
        t.Start()
        try:
            vft_3d = None
            for vft in FilteredElementCollector(self.doc).OfClass(ViewFamilyType):
                if vft.ViewFamily == ViewFamily.ThreeDimensional:
                    vft_3d = vft
                    break
            view_targets = []
            for v in FilteredElementCollector(self.doc).OfClass(ViewPlan):
                if not v.IsTemplate and v.ViewType == ViewType.FloorPlan:
                    view_targets.append(("01_Top", v))
                    break
            elev_map = {}
            for v in FilteredElementCollector(self.doc).OfClass(View):
                if not v.IsTemplate and v.ViewType == ViewType.Elevation:
                    vn = v.Name.lower()
                    if "front" in vn and "front" not in elev_map:
                        elev_map["front"] = v
                    elif "right" in vn and "right" not in elev_map:
                        elev_map["right"] = v
                    elif "left" in vn and "left" not in elev_map:
                        elev_map["left"] = v
            if "front" in elev_map:
                view_targets.append(("02_Front", elev_map["front"]))
            if "right" in elev_map:
                view_targets.append(("03_Side_Right", elev_map["right"]))
            elif "left" in elev_map:
                view_targets.append(("03_Side_Left", elev_map["left"]))
            if vft_3d is not None:
                v3d = View3D.CreateIsometric(self.doc, vft_3d.Id)
                try:
                    v3d.Name = "VNDK_QA_Temp_3D"
                except Exception:
                    pass
                try:
                    eye = XYZ(25.0, -25.0, 20.0)
                    fwd = (XYZ.Zero - eye).Normalize()
                    right = fwd.CrossProduct(XYZ.BasisZ).Normalize()
                    up = right.CrossProduct(fwd).Normalize()
                    v3d.SetOrientation(ViewOrientation3D(eye, up, fwd))
                except Exception:
                    pass
                view_targets.append(("04_3D_Iso", v3d))
            for _, vw in view_targets:
                try:
                    vw.DisplayStyle = DisplayStyle.ShadingWithEdges
                except Exception:
                    pass
                try:
                    vw.DetailLevel = ViewDetailLevel.Fine
                except Exception:
                    pass
            self.doc.Regenerate()
            for label, vw in view_targets:
                prefix = os.path.join(out_dir, "{}_{}".format(fam_base, label))
                ieo = ImageExportOptions()
                ieo.ZoomType = ZoomFitType.FitToPage
                ieo.PixelSize = 1400
                ieo.ImageResolution = ImageResolution.DPI_150
                ieo.FitDirection = DB.FitDirectionType.Horizontal
                ieo.ExportRange = ExportRange.SetOfViews
                ieo.FilePath = prefix
                ieo.HLRandWFViewsFileType = ImageFileType.PNG
                ieo.ShadowViewsFileType = ImageFileType.PNG
                vlist = List[DB.ElementId]()
                vlist.Add(vw.Id)
                ieo.SetViewsAndSheets(vlist)
                self.doc.ExportImage(ieo)
                base_pref = os.path.basename(prefix)
                for fn in os.listdir(out_dir):
                    if fn.startswith(base_pref) and fn.lower().endswith(".png"):
                        exported[label] = fn
                        break
        except Exception:
            pass
        finally:
            if t.HasStarted():
                t.RollBack()
        return exported

    def run(self):
        self._build_material_cache()
        fam_mgr = self.doc.FamilyManager
        rfa_dir = os.path.dirname(self.rfa_path) if self.rfa_path else os.path.expanduser("~\\Desktop")
        fam_base = os.path.splitext(os.path.basename(self.rfa_path))[0] if self.rfa_path else self.doc.Title
        out_dir = os.path.join(rfa_dir, "QA_{}".format(fam_base))
        if not os.path.exists(out_dir):
            os.makedirs(out_dir)

        exported_imgs = self._export_4_views(out_dir, fam_base)
        all_types = [ft for ft in fam_mgr.Types if ft.Name and ft.Name.strip()]
        type_measurements, type_order = {}, []

        t = Transaction(self.doc, "VNDK Family QA: Flex Types")
        fail_opts = t.GetFailureHandlingOptions()
        fail_opts.SetFailuresPreprocessor(SuppressWarningsPreprocessor())
        t.SetFailureHandlingOptions(fail_opts)
        t.Start()
        try:
            for ft in all_types:
                tname = ft.Name
                type_order.append(tname)
                try:
                    fam_mgr.CurrentType = ft
                    self.doc.Regenerate()
                    m = self._measure_current_type()
                    m["flex_error"] = ""
                except Exception as ex:
                    m = {"L_core": 0.0, "W_core": 0.0, "H_total": 0.0, "Z_min": 0.0, "solid_count": 0, "empty_solids": 0, "connectors": [], "flex_error": unicode(ex)}
                type_measurements[tname] = m
        finally:
            if t.HasStarted():
                t.RollBack()

        unique_spec_lw, unique_act_lw = set(), set()
        for tname in type_order:
            m = type_measurements[tname]
            unique_act_lw.add((round(m["L_core"], 0), round(m["W_core"], 0)))
            if tname in self.specs:
                el = safe_float(self.specs[tname].get("Expected_L_mm"), None)
                ew = safe_float(self.specs[tname].get("Expected_W_mm"), None)
                if el is not None and ew is not None:
                    unique_spec_lw.add((round(el, 0), round(ew, 0)))
        static_flag = (len(unique_spec_lw) >= 2 and len(unique_act_lw) <= 1)

        rows_out = []
        all_names = list(self.spec_order) + [n for n in type_order if n not in self.specs]
        pass_cnt, warn_cnt, fail_cnt = 0, 0, 0

        for tname in all_names:
            sp = self.specs.get(tname, None)
            m = type_measurements.get(tname, None)
            if m is None:
                fail_cnt += 1
                rows_out.append({
                    "TypeName": tname, "Overall_Status": "FAIL",
                    "Exp_L": sp.get("Expected_L_mm", ""), "Act_L": "MISSING", "Delta_L": "",
                    "Exp_W": sp.get("Expected_W_mm", ""), "Act_W": "MISSING", "Delta_W": "",
                    "Exp_Total_H": sp.get("Expected_Total_H_mm", ""), "Act_Total_H": "MISSING", "Delta_H": "",
                    "Exp_Z_Min": sp.get("Expected_Z_Min_mm", "0"), "Act_Z_Min": "MISSING",
                    "Conn_Status": "FAIL", "Conn_Note": u"Thieu Family Type", "Conn_Details": [],
                    "Solids": 0, "Empty_Solids": 0, "Notes": u"MISSING TYPE"
                })
                continue

            act_l, act_w, act_h, act_z = m["L_core"], m["W_core"], m["H_total"], m["Z_min"]
            notes = []
            if m["flex_error"]:
                notes.append(u"FlexErr: " + m["flex_error"])
            if m["empty_solids"] > 0:
                notes.append(u"{} khoi rong Volume=0".format(m["empty_solids"]))
            if static_flag:
                notes.append(u"STATIC GEOMETRY")

            if sp is None:
                st = "FAIL" if (m["flex_error"] or m["empty_solids"] > 0) else "INFO"
                if st == "FAIL":
                    fail_cnt += 1
                else:
                    pass_cnt += 1
                rows_out.append({
                    "TypeName": tname, "Overall_Status": st,
                    "Exp_L": "-", "Act_L": act_l, "Delta_L": "-",
                    "Exp_W": "-", "Act_W": act_w, "Delta_W": "-",
                    "Exp_Total_H": "-", "Act_Total_H": act_h, "Delta_H": "-",
                    "Exp_Z_Min": "0", "Act_Z_Min": act_z,
                    "Conn_Status": "INFO", "Conn_Note": u"{} dau noi".format(len(m["connectors"])),
                    "Conn_Details": [{"expected": "-", "actual": u"{} {} @ ({},{},{}) n={}".format(c["system"], c["size_a"], c["x"], c["y"], c["z"], c["normal"]), "status": "INFO"} for c in m["connectors"]],
                    "Solids": m["solid_count"], "Empty_Solids": m["empty_solids"],
                    "Notes": u"; ".join(notes) if notes else u"Do tu do (khong dung CSV)"
                })
                continue

            exp_l = safe_float(sp.get("Expected_L_mm"), None)
            exp_w = safe_float(sp.get("Expected_W_mm"), None)
            exp_h = safe_float(sp.get("Expected_Total_H_mm"), None)
            exp_z = safe_float(sp.get("Expected_Z_Min_mm"), 0.0)
            tol_lw = safe_float(sp.get("Tol_Dim_mm"), 3.0)
            tol_h = safe_float(sp.get("Tol_H_mm"), 10.0)

            if exp_l is not None and exp_w is not None:
                if (abs(act_w - exp_l) + abs(act_l - exp_w) + 10.0) < (abs(act_l - exp_l) + abs(act_w - exp_w)):
                    act_l, act_w = act_w, act_l
                    notes.append(u"Truc L/W xoay 90 deg")

            dl = round(act_l - exp_l, 1) if exp_l is not None else 0.0
            dw = round(act_w - exp_w, 1) if exp_w is not None else 0.0
            dh = round(act_h - exp_h, 1) if exp_h is not None else 0.0
            dz = round(act_z - exp_z, 1) if exp_z is not None else 0.0

            ok_l = (exp_l is None) or (abs(dl) <= tol_lw)
            ok_w = (exp_w is None) or (abs(dw) <= tol_lw)
            ok_z = (exp_z is None) or (abs(dz) <= 5.0)
            ok_h = (exp_h is None) or (abs(dh) <= tol_h)
            c_stat, c_note, c_dets = self._evaluate_connectors(m["connectors"], sp.get("Conn_Spec", ""))

            if (not ok_l) or (not ok_w) or (not ok_z) or (c_stat == "FAIL") or static_flag or m["flex_error"] or m["empty_solids"] > 0:
                overall = "FAIL"
                fail_cnt += 1
                if not ok_l:
                    notes.append(u"L lech {}mm".format(dl))
                if not ok_w:
                    notes.append(u"W lech {}mm".format(dw))
                if not ok_z:
                    notes.append(u"Z_min lech {}mm".format(dz))
                if not ok_h:
                    notes.append(u"Tong H lech {}mm".format(dh))
            elif not ok_h:
                overall = "WARN"
                warn_cnt += 1
                notes.append(u"Tong H lech {}mm (vo quat/motor revolve theo co trung tam)".format(dh))
            else:
                overall = "PASS"
                pass_cnt += 1

            rows_out.append({
                "TypeName": tname, "Overall_Status": overall,
                "Exp_L": exp_l if exp_l is not None else "-", "Act_L": act_l, "Delta_L": dl,
                "Exp_W": exp_w if exp_w is not None else "-", "Act_W": act_w, "Delta_W": dw,
                "Exp_Total_H": exp_h if exp_h is not None else "-", "Act_Total_H": act_h, "Delta_H": dh,
                "Exp_Z_Min": exp_z, "Act_Z_Min": act_z,
                "Conn_Status": c_stat, "Conn_Note": c_note, "Conn_Details": c_dets,
                "Solids": m["solid_count"], "Empty_Solids": m["empty_solids"],
                "Notes": u"; ".join(notes) if notes else u"Dat chuan 100%"
            })

        csv_out = os.path.join(out_dir, "QA_Report.csv")
        headers = [
            "TypeName", "Overall_Status", "Exp_L_mm", "Act_L_mm", "Delta_L_mm",
            "Exp_W_mm", "Act_W_mm", "Delta_W_mm", "Exp_Total_H_mm", "Act_Total_H_mm",
            "Delta_H_mm", "Exp_Z_Min_mm", "Act_Z_Min_mm", "Conn_Status", "Conn_Note",
            "Solids", "Empty_Solids", "Notes"
        ]
        with codecs.open(csv_out, "w", encoding="utf-8-sig") as f:
            f.write(u",".join(headers) + u"\r\n")
            for r in rows_out:
                vals = [
                    r["TypeName"], r["Overall_Status"], r["Exp_L"], r["Act_L"], r["Delta_L"],
                    r["Exp_W"], r["Act_W"], r["Delta_W"], r["Exp_Total_H"], r["Act_Total_H"],
                    r["Delta_H"], r["Exp_Z_Min"], r["Act_Z_Min"], r["Conn_Status"], r["Conn_Note"],
                    r["Solids"], r["Empty_Solids"], r["Notes"]
                ]
                esc_vals = [u'"{}"'.format((unicode(v) if not isinstance(v, STR_TYPES) else v).replace(u'"', u'""')) for v in vals]
                f.write(u",".join(esc_vals) + u"\r\n")

        html_out = os.path.join(out_dir, "QA_Report.html")
        self._write_html_report(html_out, fam_base, rows_out, exported_imgs, pass_cnt, warn_cnt, fail_cnt, static_flag)
        return out_dir, csv_out, html_out, exported_imgs, pass_cnt, warn_cnt, fail_cnt

    def _write_html_report(self, html_path, fam_base, rows_out, imgs, pass_cnt, warn_cnt, fail_cnt, static_flag):
        badge_css = {
            "PASS": "background:#16a34a;color:#fff;",
            "WARN": "background:#d97706;color:#fff;",
            "FAIL": "background:#dc2626;color:#fff;",
            "INFO": "background:#2563eb;color:#fff;",
            "SKIP": "background:#64748b;color:#fff;",
        }
        img_cards = [
            u'<div class="img-card"><div class="img-title">{}</div><img src="{}" alt="{}"/></div>'.format(
                html_escape(k), html_escape(imgs[k]), html_escape(k)
            ) for k in sorted(imgs.keys())
        ]
        tr_list = []
        for r in rows_out:
            st, cs = r["Overall_Status"], r["Conn_Status"]
            c_det = u"<br/>".join([
                u'<span class="mini-badge" style="{}">{}</span> {} &rarr; {}'.format(
                    badge_css.get(d["status"], ""), d["status"], html_escape(d["expected"]), html_escape(d["actual"])
                ) for d in r["Conn_Details"]
            ])
            tr_list.append(
                u'<tr><td><b>{}</b></td><td><span class="badge" style="{}">{}</span></td>'
                u'<td>{} / <b>{}</b> ({})</td><td>{} / <b>{}</b> ({})</td>'
                u'<td>{} / <b>{}</b> ({})</td><td>{} / <b>{}</b></td>'
                u'<td><span class="badge" style="{}">{}</span><div class="sub">{}</div><div class="cdet">{}</div></td>'
                u'<td>{}</td></tr>'.format(
                    html_escape(r["TypeName"]), badge_css.get(st, ""), st,
                    html_escape(r["Exp_L"]), html_escape(r["Act_L"]), html_escape(r["Delta_L"]),
                    html_escape(r["Exp_W"]), html_escape(r["Act_W"]), html_escape(r["Delta_W"]),
                    html_escape(r["Exp_Total_H"]), html_escape(r["Act_Total_H"]), html_escape(r["Delta_H"]),
                    html_escape(r["Exp_Z_Min"]), html_escape(r["Act_Z_Min"]),
                    badge_css.get(cs, ""), cs, html_escape(r["Conn_Note"]), c_det, html_escape(r["Notes"])
                )
            )
        static_banner = (
            u'<div class="alert">CANH BAO NGHIEM TRONG: Phat hien STATIC GEOMETRY — Doi Family Type nhung 3D khong co gian!</div>'
            if static_flag else u""
        )
        html = u"""<!DOCTYPE html><html lang="vi"><head><meta charset="utf-8"/>
<title>VNDK Family QA - {title}</title>
<style>
body {{ font-family: Segoe UI, Arial, sans-serif; margin: 20px; background: #f8fafc; color: #0f172a; }}
h1 {{ margin-bottom: 4px; color: #1e3a8a; }} .meta {{ color: #475569; margin-bottom: 16px; font-size: 13px; }}
.summary {{ display: flex; gap: 12px; margin-bottom: 18px; flex-wrap: wrap; }}
.card {{ background: #fff; border: 1px solid #cbd5e1; border-radius: 8px; padding: 12px 18px; min-width: 140px; }}
.card .num {{ font-size: 24px; font-weight: 700; }}
.alert {{ background: #fee2e2; border: 1px solid #dc2626; color: #991b1b; padding: 12px; border-radius: 6px; font-weight: 600; margin-bottom: 16px; }}
.img-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); gap: 14px; margin-bottom: 22px; }}
.img-card {{ background: #fff; border: 1px solid #cbd5e1; border-radius: 8px; padding: 10px; }}
.img-title {{ font-weight: 600; margin-bottom: 6px; color: #334155; }}
.img-card img {{ width: 100%; height: auto; border: 1px solid #e2e8f0; border-radius: 4px; background: #000; }}
table {{ width: 100%; border-collapse: collapse; background: #fff; font-size: 13px; }}
th, td {{ border: 1px solid #cbd5e1; padding: 8px 10px; text-align: left; vertical-align: top; }}
th {{ background: #1e293b; color: #fff; position: sticky; top: 0; }} tr:nth-child(even) {{ background: #f8fafc; }}
.badge {{ display: inline-block; padding: 2px 8px; border-radius: 12px; font-weight: 700; font-size: 11px; }}
.mini-badge {{ display: inline-block; padding: 1px 5px; border-radius: 4px; font-weight: 700; font-size: 10px; margin-right: 4px; }}
.sub {{ font-size: 12px; color: #334155; margin-top: 4px; }} .cdet {{ font-size: 11px; color: #475569; margin-top: 4px; line-height: 1.5; }}
</style></head><body>
<h1>VNDK Family QA — {title}</h1>
<div class="meta">File .rfa: <b>{rfa}</b> | Spec CSV: <b>{spec}</b></div>{static_banner}
<div class="summary">
<div class="card"><div>PASS</div><div class="num" style="color:#16a34a;">{p_cnt}</div></div>
<div class="card"><div>WARN</div><div class="num" style="color:#d97706;">{w_cnt}</div></div>
<div class="card"><div>FAIL</div><div class="num" style="color:#dc2626;">{f_cnt}</div></div>
<div class="card"><div>Tong Types</div><div class="num">{tot}</div></div>
</div>
<h2>1. Doi chieu thi giac 4 hinh chieu (Shaded + Fine)</h2><div class="img-grid">{img_html}</div>
<h2>2. Bang doi chieu hinh hoc 3D thuc &amp; dau noi MEP theo Catalogue</h2>
<table><thead><tr><th>Family Type</th><th>Ket luan</th><th>L (Chuan/Thuc/Lech)</th><th>W (Chuan/Thuc/Lech)</th>
<th>Tong H (Chuan/Thuc/Lech)</th><th>Day Z_min</th><th>Dau noi MEP</th><th>Ghi chu</th></tr></thead>
<tbody>{rows_html}</tbody></table><div style="margin-top:20px;font-size:12px;color:#64748b;">Generated by <b>VNDK Family — Check Family (Community Edition)</b> | <a href="https://github.com/dinhkhang6752-hub/VNDK-Family" style="color:#1e3a8a;">github.com/dinhkhang6752-hub/VNDK</a></div></body></html>""".format(
            title=html_escape(fam_base), rfa=html_escape(self.rfa_path or self.doc.Title),
            spec=html_escape(self.spec_csv_path or u"(Do tu do)"), static_banner=static_banner,
            p_cnt=pass_cnt, w_cnt=warn_cnt, f_cnt=fail_cnt, tot=len(rows_out),
            img_html=u"".join(img_cards) if img_cards else u"<p>Khong xuat duoc anh.</p>",
            rows_html=u"".join(tr_list)
        )
        with codecs.open(html_path, "w", encoding="utf-8") as f:
            f.write(html)


def main():
    fam_doc = None
    close_after = False
    try:
        uiapp = __revit__
        app = uiapp.Application
        active_doc = uiapp.ActiveUIDocument.Document if uiapp.ActiveUIDocument else None

        if active_doc and active_doc.IsFamilyDocument:
            fam_doc = active_doc
            rfa_path = active_doc.PathName or os.path.join(os.path.expanduser("~\\Desktop"), active_doc.Title + ".rfa")
            close_after = False
        else:
            dlg_rfa = OpenFileDialog()
            dlg_rfa.Title = "VNDK Family - Chon Revit Family (.rfa)"
            dlg_rfa.Filter = "Revit Family (*.rfa)|*.rfa"
            if dlg_rfa.ShowDialog() != DialogResult.OK:
                return
            rfa_path = dlg_rfa.FileName
            fam_doc = app.OpenDocumentFile(rfa_path)
            close_after = True

        dlg_csv = OpenFileDialog()
        dlg_csv.Title = "VNDK Family - Chon Spec CSV (Cancel de do tu do)"
        dlg_csv.Filter = "CSV (*.csv)|*.csv|All Files (*.*)|*.*"
        spec_csv = dlg_csv.FileName if dlg_csv.ShowDialog() == DialogResult.OK else ""

        checker = VNDKFamilyQAChecker(uiapp, fam_doc, close_after, rfa_path, spec_csv)
        out_dir, csv_out, html_out, imgs, p_cnt, w_cnt, f_cnt = checker.run()

        if close_after and fam_doc is not None:
            fam_doc.Close(False)

        msg = (
            u"Hoan tat kiem tra QA!\n\n"
            u"PASS: {} | WARN: {} | FAIL: {}\n"
            u"Anh PNG: {}\n"
            u"Thu muc: {}"
        ).format(p_cnt, w_cnt, f_cnt, len(imgs), out_dir)
        TaskDialog.Show("VNDK Family — Check Family", msg)
        try:
            os.startfile(html_out)
        except Exception:
            pass
    except Exception:
        if close_after and fam_doc is not None:
            try:
                fam_doc.Close(False)
            except Exception:
                pass
        TaskDialog.Show("VNDK Family — Check Family", traceback.format_exc())


main()
