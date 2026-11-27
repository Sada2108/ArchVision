"""Document generator for architectural design reports.

Produces a professional PDF (ReportLab) and an editable DOCX (python-docx)
from a structured architectural brief. Both documents clearly distinguish
user-provided information, assumptions, and missing/unknown engineering
information, and include a prominent engineering disclaimer.
"""

from __future__ import annotations

import os
from datetime import datetime
from typing import Any, Dict, Optional

from config import GENERATED_REPORTS_DIR


def _get(data: Dict[str, Any], key: str, default: Any = "") -> Any:
    return data.get(key, default)


def _yes_no(value: Any) -> str:
    if value in (True, "true", "True", "yes", "on", 1):
        return "Yes"
    if value in (False, "false", "False", "no", "off", 0):
        return "No"
    return "Unanswered"


def _join(items, sep=", "):
    return sep.join(str(i) for i in items if i not in (None, "", False))


class DocumentGenerator:
    """Generates PDF and DOCX design reports."""

    def __init__(self) -> None:
        os.makedirs(GENERATED_REPORTS_DIR, exist_ok=True)

    # ------------------------------------------------------------------ #
    # Public API
    # ------------------------------------------------------------------ #
    def generate_pdf(
        self,
        brief: Dict[str, Any],
        prompt: str,
        image_path: Optional[str] = None,
        filename: Optional[str] = None,
    ) -> str:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.units import mm
        from reportlab.lib.utils import ImageReader
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont
        from reportlab.platypus import (
            BaseDocTemplate,
            Frame,
            PageTemplate,
            Paragraph,
            Spacer,
            Image,
            HRFlowable,
            PageBreak,
        )
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.enums import TA_LEFT, TA_CENTER
        from reportlab.lib import colors

        filename = filename or self._safe_filename("design_report", ".pdf")
        output_path = os.path.join(GENERATED_REPORTS_DIR, filename)

        doc = BaseDocTemplate(
            output_path,
            pagesize=A4,
            leftMargin=20 * mm,
            rightMargin=20 * mm,
            topMargin=20 * mm,
            bottomMargin=20 * mm,
            title="ArchVision AI - Architectural Design Report",
            author="ArchVision AI",
        )

        frame = Frame(
            doc.leftMargin,
            doc.bottomMargin,
            doc.width,
            doc.height,
            id="main",
        )

        def _footer(canvas, doc_obj):
            canvas.saveState()
            canvas.setFont("Helvetica", 7.5)
            canvas.setFillColor(colors.HexColor("#6b7280"))
            canvas.drawString(
                20 * mm,
                10 * mm,
                "ArchVision AI - Concept Design Report (Informational Only)",
            )
            canvas.drawRightString(
                A4[0] - 20 * mm,
                10 * mm,
                f"Page {doc_obj.page}",
            )
            canvas.restoreState()

        template = PageTemplate(id="page", frames=[frame], onPage=_footer)
        doc.addPageTemplates([template])

        styles = self._pdf_styles()
        story = []

        # Header
        story.append(Paragraph("ArchVision AI", styles["brand"]))
        story.append(Paragraph("Architectural Design Report", styles["title"]))
        story.append(Spacer(1, 4))
        story.append(
            Paragraph(
                f"Generated {datetime.now().strftime('%d %B %Y %H:%M')}",
                styles["meta"],
            )
        )
        story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#cbd5e1"), spaceAfter=10))

        # Engineering disclaimer (prominent, at top)
        story.append(Paragraph("Engineering Disclaimer", styles["section"]))
        story.append(Paragraph(
            "This report is an AI-generated concept design summary based solely on "
            "user-provided questionnaire responses. It is not a structural engineering "
            "document, architectural drawing, or construction specification. No beam "
            "sizes, foundation depths, load calculations, or structural specifications "
            "have been calculated or inferred. All engineering information marked as "
            "assumption or unknown must be verified by a licensed structural engineer, "
            "architect, and local building authority before any construction. "
            "ArchVision AI accepts no liability for construction based on this report.",
            styles["disclaimer"],
        ))
        story.append(Spacer(1, 8))

        def kv_paras(items, style):
            for k, v in items:
                story.append(Paragraph(f"<b>{self._escape(str(k))}:</b> {self._escape(str(v))}", style))

        # 1. Project Overview
        story.append(Paragraph("1. Project Overview", styles["section"]))
        kv_paras(self._overview_items(brief).items(), styles["body"])
        story.append(Spacer(1, 6))

        # 2. Site Analysis
        story.append(Paragraph("2. Site Analysis", styles["section"]))
        kv_paras(self._site_items(brief).items(), styles["body"])
        story.append(Spacer(1, 6))

        # 3. Room Requirements
        story.append(Paragraph("3. Room & Space Requirements", styles["section"]))
        kv_paras(self._room_items(brief).items(), styles["body"])
        story.append(Spacer(1, 6))

        # 4. Architectural Concept
        story.append(Paragraph("4. Architectural Concept", styles["section"]))
        kv_paras(self._concept_items(brief).items(), styles["body"])
        story.append(Spacer(1, 6))

        # 5. Image Generation Prompt
        story.append(Paragraph("5. Image Generation Prompt", styles["section"]))
        story.append(Paragraph(f"<b>Final Prompt:</b> {self._escape(prompt)}", styles["prompt"]))
        if image_path and os.path.exists(image_path):
            try:
                img = Image(ImageReader(image_path), width=120 * mm, height=80 * mm)
                story.append(Spacer(1, 6))
                story.append(img)
                story.append(Paragraph("Generated concept image (if available).", styles["caption"]))
            except Exception:
                story.append(Paragraph("Concept image could not be embedded.", styles["caption"]))
        else:
            story.append(Paragraph(
                "No concept image was generated (no image provider connected).",
                styles["caption"],
            ))
        story.append(Spacer(1, 6))

        # 5a. Custom Design Instructions (user-provided)
        story.append(Paragraph("5a. Custom Design Instructions (User-Provided)", styles["section"]))
        kv_paras(self._custom_instructions_items(brief).items(), styles["body"])
        story.append(Spacer(1, 6))

        # 5b. AI Architectural Concept Suggestions (clearly marked)
        story.append(Paragraph("5b. AI Architectural Concept Suggestions", styles["section"]))
        kv_paras(self._ai_suggestions_items(prompt).items(), styles["body"])
        story.append(Paragraph(
            "AI suggestions are clearly marked and do not override user-provided requirements. "
            "No site measurements or structural specifications are invented.",
            styles["caption"],
        ))
        story.append(Spacer(1, 6))

        # 6. Structural Considerations
        story.append(Paragraph("6. Structural Considerations", styles["section"]))
        kv_paras(self._structural_items(brief).items(), styles["body"])
        story.append(Spacer(1, 6))

        # 7. Assumptions
        story.append(Paragraph("7. Assumptions", styles["section"]))
        kv_paras(self._assumptions_items(brief).items(), styles["body"])
        story.append(Spacer(1, 6))

        # 8. Missing Information
        story.append(Paragraph("8. Missing / Unknown Information", styles["section"]))
        kv_paras(self._missing_items(brief).items(), styles["body"])
        story.append(Spacer(1, 6))

        doc.build(story)
        return output_path

    def generate_docx(
        self,
        brief: Dict[str, Any],
        prompt: str,
        image_path: Optional[str] = None,
        filename: Optional[str] = None,
    ) -> str:
        from docx import Document
        from docx.shared import Pt, Inches, RGBColor
        from docx.enum.text import WD_ALIGN_PARAGRAPH

        filename = filename or self._safe_filename("design_report", ".docx")
        output_path = os.path.join(GENERATED_REPORTS_DIR, filename)

        doc = Document()

        # Base style
        style = doc.styles["Normal"]
        style.font.name = "Calibri"
        style.font.size = Pt(10.5)
        style.font.color.rgb = RGBColor(0x2D, 0x34, 0x36)

        # Title
        t = doc.add_paragraph()
        r = t.add_run("ArchVision AI")
        r.bold = True
        r.font.size = Pt(22)
        r.font.color.rgb = RGBColor(0x1F, 0x29, 0x37)

        st = doc.add_paragraph()
        r = st.add_run("Architectural Design Report")
        r.bold = True
        r.font.size = Pt(16)
        r.font.color.rgb = RGBColor(0x25, 0x63, 0xEB)

        meta = doc.add_paragraph(f"Generated {datetime.now().strftime('%d %B %Y %H:%M')}")
        meta.runs[0].font.size = Pt(9)
        meta.runs[0].font.color.rgb = RGBColor(0x6B, 0x72, 0x80)

        doc.add_paragraph("_" * 60)

        # Disclaimer
        p = doc.add_paragraph()
        r = p.add_run("Engineering Disclaimer")
        r.bold = True
        r.font.size = Pt(12)
        r.font.color.rgb = RGBColor(0x7F, 0x1D, 0x1D)
        p = doc.add_paragraph(
            "This report is an AI-generated concept design summary based solely on "
            "user-provided questionnaire responses. It is not a structural engineering "
            "document, architectural drawing, or construction specification. No beam "
            "sizes, foundation depths, load calculations, or structural specifications "
            "have been calculated or inferred. All engineering information marked as "
            "assumption or unknown must be verified by a licensed structural engineer, "
            "architect, and local building authority before any construction. "
            "ArchVision AI accepts no liability for construction based on this report."
        )
        p.runs[0].italic = True

        def heading(text):
            p = doc.add_paragraph()
            r = p.add_run(text)
            r.bold = True
            r.font.size = Pt(12)
            r.font.color.rgb = RGBColor(0x1F, 0x29, 0x37)
            p.space_before = Pt(10)

        def body(text, bold=False):
            p = doc.add_paragraph(text)
            if bold:
                for run in p.runs:
                    run.bold = True
            return p

        def kv(key, value):
            p = doc.add_paragraph()
            r = p.add_run(f"{key}: ")
            r.bold = True
            r.font.color.rgb = RGBColor(0x25, 0x63, 0xEB)
            p.add_run(str(value))

        # Sections
        heading("1. Project Overview")
        for k, v in self._overview_items(brief).items():
            kv(k, v)

        heading("2. Site Analysis")
        for k, v in self._site_items(brief).items():
            kv(k, v)

        heading("3. Room & Space Requirements")
        for k, v in self._room_items(brief).items():
            kv(k, v)

        heading("4. Architectural Concept")
        for k, v in self._concept_items(brief).items():
            kv(k, v)

        heading("5. Image Generation Prompt")
        body(f"Final Prompt: {prompt}")
        if image_path and os.path.exists(image_path):
            try:
                doc.add_picture(image_path, width=Inches(4.5))
                body("Generated concept image (if available).", bold=False)
            except Exception:
                body("Concept image could not be embedded.")
        else:
            body("No concept image was generated (no image provider connected).")

        heading("5a. Custom Design Instructions (User-Provided)")
        for k, v in self._custom_instructions_items(brief).items():
            kv(k, v)

        heading("5b. AI Architectural Concept Suggestions")
        for k, v in self._ai_suggestions_items(prompt).items():
            kv(k, v)
        body(
            "AI suggestions are clearly marked and do not override user-provided requirements. "
            "No site measurements or structural specifications are invented.",
            bold=False,
        )

        heading("6. Structural Considerations")
        for k, v in self._structural_items(brief).items():
            kv(k, v)

        heading("7. Assumptions")
        for k, v in self._assumptions_items(brief).items():
            kv(k, v)

        heading("8. Missing / Unknown Information")
        for k, v in self._missing_items(brief).items():
            kv(k, v)

        doc.save(output_path)
        return output_path

    # ------------------------------------------------------------------ #
    # Content helpers
    # ------------------------------------------------------------------ #
    def _overview_items(self, brief):
        b = _get(brief, "building", {})
        floor_labels = {
            "ground_only": "Ground floor only",
            "g_plus_1": "G+1",
            "g_plus_2": "G+2",
            "g_plus_3": "G+3",
            "other_custom": "Other / custom",
        }
        bt = _get(b, "building_type", "")
        nf = _get(b, "num_floors", "")
        return {
            "Building Type": bt if bt else "Not specified",
            "Number of Floors": floor_labels.get(nf, nf if nf else "Not specified"),
        }

    def _overview_html(self, brief):
        items = self._overview_items(brief)
        return "<br>".join(f"<b>{k}:</b> {v}" for k, v in items.items())

    def _site_items(self, brief):
        s = _get(brief, "site", {})
        return {
            "Plot Dimensions": f"{_get(s, 'plot_width', '')} x {_get(s, 'plot_depth', '')} {_get(s, 'unit', 'meters')}".strip(),
            "Plot Shape": _get(s, "shape", "Not specified"),
            "Land Level": _get(s, "land_level", "Not specified"),
            "Slope Direction": _get(s, "slope_direction", "N/A"),
            "Soil Type": _get(s, "soil_type", "Not specified"),
            "Soil Test Available": _yes_no(_get(s, "soil_test_available", False)),
            "Road Access": _get(s, "road_access", "Not specified"),
            "Site Constraints": _get(s, "site_constraints", "None specified"),
        }

    def _site_html(self, brief):
        items = self._site_items(brief)
        return "<br>".join(f"<b>{k}:</b> {v}" for k, v in items.items())

    def _room_items(self, brief):
        b = _get(brief, "building", {})
        kl = _get(brief, "kitchen_living", {})
        floor_labels = {
            "ground": "Ground",
            "first": "First",
            "second": "Second",
            "third": "Third",
            "other": "Other / custom",
        }
        items = {
            "Bedrooms": _get(b, "bedrooms", "0"),
            "Master Bedrooms": _get(b, "master_bedrooms", "0"),
            "Bathrooms": _get(b, "bathrooms", "0"),
            "Living Rooms": _get(b, "living_rooms", "0"),
            "Dining Rooms": _get(b, "dining_rooms", "0"),
            "Guest Rooms": _get(b, "guest_rooms", "0"),
            "Study Rooms": _get(b, "study_rooms", "0"),
            "Storage Rooms": _get(b, "storage_rooms", "0"),
            "Prayer Rooms": _get(b, "prayer_rooms", "0"),
            "Home Theatres": _get(b, "home_theatres", "0"),
            "Other Rooms": _get(b, "other_rooms", "0"),
            "Master Bedroom Floor": floor_labels.get(_get(b, "floor_master_bedroom", ""), _get(b, "floor_master_bedroom", "Not specified")),
            "Guest Bedroom Floor": floor_labels.get(_get(b, "floor_guest_bedroom", ""), _get(b, "floor_guest_bedroom", "Not specified")),
            "Living Room Floor": floor_labels.get(_get(b, "floor_living_room", ""), _get(b, "floor_living_room", "Not specified")),
            "Kitchen Floor": floor_labels.get(_get(b, "floor_kitchen", ""), _get(b, "floor_kitchen", "Not specified")),
            "Parking Needed": _yes_no(_get(b, "parking_needed", False)),
            "Number of Cars": _get(b, "parking_cars", "Not specified"),
            "Parking Type": _get(b, "parking_type", "Not specified"),
            "Garage Required": _yes_no(_get(b, "garage_required", False)),
            "Number of Kitchens": _get(kl, "num_kitchens", "Not specified"),
            "Kitchen Arrangement": _get(kl, "kitchen_arrangement", "Not specified"),
            "Separate Dirty Kitchen": _yes_no(_get(kl, "separate_dirty_kitchen", False)),
            "Dirty Kitchen Description": _get(kl, "dirty_kitchen_desc", "Not specified"),
            "Separate Preparation Kitchen": _yes_no(_get(kl, "separate_prep_kitchen", False)),
            "Pantry Required": _yes_no(_get(kl, "pantry", False)),
            "Pantry Description": _get(kl, "pantry_desc", "Not specified"),
            "Kitchen Island": _yes_no(_get(kl, "island", False)),
            "Breakfast Counter": _yes_no(_get(kl, "breakfast_counter", False)),
            "Preferred Kitchen Location": floor_labels.get(_get(kl, "preferred_location", ""), _get(kl, "preferred_location", "Not specified")),
            "Kitchen Connects to Dining": _yes_no(_get(kl, "connect_dining", False)),
            "Additional Kitchen Requirements": _get(kl, "kitchen_additional", "Not specified"),
            "Formal Living Room": _yes_no(_get(kl, "formal_living_room", False)),
            "Family Living Room": _yes_no(_get(kl, "family_living_room", False)),
            "Number of Dining Areas": _get(kl, "num_dining_areas", "0"),
            "Formal Dining Room": _yes_no(_get(kl, "formal_dining_room", False)),
            "Family Dining Area": _yes_no(_get(kl, "family_dining_area", False)),
            "Double-Height Living Room": _yes_no(_get(kl, "double_height_living", False)),
            "Open-Plan Living and Dining": _yes_no(_get(kl, "open_plan_living_dining", False)),
            "Main Living Area Floor": floor_labels.get(_get(kl, "main_living_floor", ""), _get(kl, "main_living_floor", "Not specified")),
            "Separate Guest Sitting Area": _yes_no(_get(kl, "guest_sitting_area", False)),
            "Additional Living & Dining Requirements": _get(kl, "living_additional", "Not specified"),
            "Kitchen-Dining Connection": _yes_no(_get(kl, "spatial_kitchen_dining", False)),
            "Kitchen-Utility Connection": _yes_no(_get(kl, "spatial_kitchen_utility", False)),
            "Living-Dining Connection": _yes_no(_get(kl, "spatial_living_dining", False)),
            "Guest Living Separation": _yes_no(_get(kl, "spatial_guest_private", False)),
            "Living-Outdoor Access": _yes_no(_get(kl, "spatial_living_outdoor", False)),
        }
        # Multiple kitchen details
        for i in range(1, 11):
            k_arr = _get(kl, f"kitchen_{i}_arrangement", "")
            k_floor = _get(kl, f"kitchen_{i}_floor", "")
            k_purpose = _get(kl, f"kitchen_{i}_purpose", "")
            k_size = _get(kl, f"kitchen_{i}_size", "")
            if k_arr or k_floor or k_purpose or k_size:
                bits = []
                if k_arr:
                    bits.append(f"arrangement: {k_arr}")
                if k_floor:
                    bits.append(f"floor: {floor_labels.get(k_floor, k_floor)}")
                if k_purpose:
                    bits.append(f"purpose: {k_purpose}")
                if k_size:
                    bits.append(f"size: {k_size}")
                items[f"Kitchen {i} Details"] = "; ".join(bits)
        if _get(b, "other_rooms_desc", ""):
            items["Other Rooms Description"] = _get(b, "other_rooms_desc", "")
        if _get(b, "special_requirements", ""):
            items["Special Requirements"] = _get(b, "special_requirements", "")
        return items

    def _rooms_html(self, brief):
        items = self._room_items(brief)
        return "<br>".join(f"<b>{k}:</b> {v}" for k, v in items.items())

    def _concept_items(self, brief):
        a = _get(brief, "architecture", {})
        w = _get(brief, "windows", {})
        c = _get(brief, "construction", {})
        return {
            "Architectural Style": _get(a, "style", "Not specified"),
            "Roof Type": _get(a, "roof_type", "Not specified"),
            "Entrance Position": _get(a, "entrance_position", "Not specified"),
            "Symmetry": _get(a, "symmetry", "Not specified"),
            "Facade Preferences": _get(a, "facade_preferences", "None specified"),
            "Balconies": _yes_no(_get(a, "balconies", False)),
            "Terrace": _yes_no(_get(a, "terrace", False)),
            "Garage": _yes_no(_get(a, "garage", False)),
            "Window Sizes": _get(w, "window_sizes", "Not specified"),
            "Floor-to-Ceiling Glazing": _yes_no(_get(w, "floor_to_ceiling_glazing", False)),
            "Skylights": _yes_no(_get(w, "skylights", False)),
            "Privacy": _get(w, "privacy", "Not specified"),
            "Primary Material": _get(c, "material", "Not specified"),
            "Cantilevers Desired": _yes_no(_get(c, "cantilevers", False)),
            "Exposed Beams Desired": _yes_no(_get(c, "exposed_beams", False)),
            "Wide Spans Desired": _yes_no(_get(c, "wide_spans", False)),
        }

    def _concept_html(self, brief):
        items = self._concept_items(brief)
        return "<br>".join(f"<b>{k}:</b> {v}" for k, v in items.items())

    def _structural_items(self, brief):
        c = _get(brief, "construction", {})
        s = _get(brief, "site", {})
        return {
            "Primary Material (user-provided)": _get(c, "material", "Unknown"),
            "Cantilevers": _yes_no(_get(c, "cantilevers", False)),
            "Exposed Beams": _yes_no(_get(c, "exposed_beams", False)),
            "Wide Spans": _yes_no(_get(c, "wide_spans", False)),
            "Soil Type (user-provided)": _get(s, "soil_type", "Unknown"),
            "Soil Test Available": _yes_no(_get(s, "soil_test_available", False)),
            "Note": (
                "No beam sizes, foundation depths, or load calculations are provided. "
                "All structural items above are user-stated preferences only and require "
                "verification by a licensed structural engineer."
            ),
        }

    def _structural_html(self, brief):
        items = self._structural_items(brief)
        return "<br>".join(f"<b>{k}:</b> {v}" for k, v in items.items())

    def _assumptions_items(self, brief):
        return {
            "Primary material": "Assumed from user-provided construction preference; not structurally verified.",
            "Soil bearing capacity": "Not provided; assumed suitable pending geotechnical report.",
            "Foundation type": "Not determined; requires structural engineer design.",
            "Roof loads": "Not calculated; requires structural engineer design.",
        }

    def _assumptions_html(self, brief):
        items = self._assumptions_items(brief)
        return "<br>".join(f"<b>{k}:</b> {v}" for k, v in items.items())

    def _missing_items(self, brief):
        s = _get(brief, "site", {})
        items = {
            "Geotechnical / soil bearing report": "Not provided",
            "Structural engineering calculations": "Not provided",
            "Foundation design": "Not provided",
            "Beam and column sizes": "Not provided (never inferred by this app)",
            "Local zoning and building code compliance": "Not checked",
        }
        if not _get(s, "soil_test_available", False):
            items["Soil test results"] = "Not available"
        return items

    def _missing_html(self, brief):
        items = self._missing_items(brief)
        return "<br>".join(f"<b>{k}:</b> {v}" for k, v in items.items())

    # ------------------------------------------------------------------ #
    # Custom instructions & AI suggestions
    # ------------------------------------------------------------------ #
    def _custom_instructions_items(self, brief):
        ci = _get(brief, "custom_instructions", {})
        instructions = _get(ci, "custom_design_instructions", "")
        return {
            "Custom Design Instructions": instructions if instructions else "None provided",
        }

    def _ai_suggestions_items(self, prompt):
        import re
        suggestions = re.findall(r"\[AI suggestion\]\s*([^.]+(?:\.[^[]*?)?)(?=\.|\[|$)", prompt)
        # Clean up: remove trailing periods that are part of sentence structure
        cleaned = []
        for s in suggestions:
            s = s.strip()
            if s:
                cleaned.append(s)
        if not cleaned:
            return {"AI Architectural Concept Suggestions": "None generated"}
        return {f"AI Suggestion {i+1}": s for i, s in enumerate(cleaned)}

    # ------------------------------------------------------------------ #
    # Utilities
    # ------------------------------------------------------------------ #
    @staticmethod
    def _safe_filename(base: str, ext: str) -> str:
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe = "".join(c for c in base if c.isalnum() or c in ("-", "_"))
        return f"{safe}_{ts}{ext}"

    @staticmethod
    def _escape(text: str) -> str:
        return (
            text.replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
        )

    @staticmethod
    def _pdf_styles():
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.enums import TA_LEFT
        from reportlab.lib import colors

        base = getSampleStyleSheet()
        return {
            "brand": ParagraphStyle(
                "brand", parent=base["Normal"],
                fontName="Helvetica-Bold", fontSize=20,
                textColor=colors.HexColor("#1f2937"),
                spaceAfter=2,
            ),
            "title": ParagraphStyle(
                "title", parent=base["Normal"],
                fontName="Helvetica-Bold", fontSize=26,
                textColor=colors.HexColor("#2563eb"),
                spaceAfter=2,
            ),
            "meta": ParagraphStyle(
                "meta", parent=base["Normal"],
                fontName="Helvetica", fontSize=9,
                textColor=colors.HexColor("#6b7280"),
            ),
            "section": ParagraphStyle(
                "section", parent=base["Normal"],
                fontName="Helvetica-Bold", fontSize=13,
                textColor=colors.HexColor("#2563eb"),
                spaceBefore=10, spaceAfter=4,
            ),
            "body": ParagraphStyle(
                "body", parent=base["Normal"],
                fontName="Helvetica", fontSize=9.5,
                textColor=colors.HexColor("#1f2937"),
                leading=14, spaceAfter=2,
            ),
            "prompt": ParagraphStyle(
                "prompt", parent=base["Normal"],
                fontName="Helvetica", fontSize=9,
                textColor=colors.HexColor("#1f2937"),
                leading=13, backColor=colors.HexColor("#f1f5f9"),
                borderPadding=6, spaceBefore=4,
            ),
            "caption": ParagraphStyle(
                "caption", parent=base["Normal"],
                fontName="Helvetica-Oblique", fontSize=8.5,
                textColor=colors.HexColor("#6b7280"),
                spaceBefore=4,
            ),
            "disclaimer": ParagraphStyle(
                "disclaimer", parent=base["Normal"],
                fontName="Helvetica-Oblique", fontSize=8.5,
                textColor=colors.HexColor("#7f1d1d"),
                leading=12, backColor=colors.HexColor("#fef2f2"),
                borderPadding=8, spaceBefore=2,
            ),
        }
