"""Prompt generator for architectural concept image generation.

Converts a structured architectural brief (questionnaire answers) into a
detailed, safe text-to-image prompt suitable for architectural visualization.

The generator combines:
1. All seven questionnaire sections
2. Custom user instructions (Section 8)
3. Architectural concept reasoning (AI suggestions, clearly marked)
4. Site-specific visual considerations
5. A coherent exterior visualization description

AI assumptions are clearly marked with "[AI suggestion]" and never override
explicit user requirements. Unanswered fields are not treated as No.
No site measurements or structural specifications are invented.
"""

from __future__ import annotations

from typing import Any, Dict


def _get(data: Dict[str, Any], key: str, default: Any = "") -> Any:
    return data.get(key, default)


def _is_yes(value: Any) -> bool:
    """Return True only when the user explicitly answered Yes."""
    return value in (True, "true", "True", "yes", "on", 1)


def _is_no(value: Any) -> bool:
    """Return True only when the user explicitly answered No."""
    return value in (False, "false", "False", "no", "off", 0)


def _kitchen_label(value: str) -> str:
    labels = {
        "ground": "ground floor",
        "first": "first floor",
        "second": "second floor",
        "third": "third floor",
        "other": "other/custom floor",
    }
    return labels.get(value, value)


FLOOR_COUNT_MAP = {
    "ground_only": 1,
    "g_plus_1": 2,
    "g_plus_2": 3,
    "g_plus_3": 4,
    "other_custom": 4,
}


def generate_prompt(brief: Dict[str, Any]) -> str:
    """Build a detailed image-generation prompt from the project brief.

    User-provided answers form the core of the prompt. AI suggestions are
    clearly marked with "[AI suggestion]" and only fill gaps where the user
    has not specified a value. No site measurements or structural specs are
    invented.
    """
    site = _get(brief, "site", {})
    building = _get(brief, "building", {})
    kitchen_living = _get(brief, "kitchen_living", {})
    architecture = _get(brief, "architecture", {})
    windows = _get(brief, "windows", {})
    construction = _get(brief, "construction", {})
    custom_instructions = _get(brief, "custom_instructions", {})

    plot_width = _get(site, "plot_width", "")
    plot_depth = _get(site, "plot_depth", "")
    unit = _get(site, "unit", "meters")
    shape = _get(site, "shape", "rectangular")
    land_level = _get(site, "land_level", "level")
    slope_direction = _get(site, "slope_direction", "")
    soil_type = _get(site, "soil_type", "unknown")
    road_access = _get(site, "road_access", "")

    building_type = _get(building, "building_type", "residential house")
    num_floors = _get(building, "num_floors", 1)
    bedrooms = _get(building, "bedrooms", 0)
    bathrooms = _get(building, "bathrooms", 0)
    total_rooms = _get(building, "total_rooms", 0)

    style = _get(architecture, "style", "contemporary")
    roof_type = _get(architecture, "roof_type", "flat roof")
    entrance = _get(architecture, "entrance_position", "central")
    symmetry = _get(architecture, "symmetry", "symmetrical")
    facade = _get(architecture, "facade_preferences", "")

    num_kitchens = _get(kitchen_living, "num_kitchens", 1)
    kitchen_arrangement = _get(kitchen_living, "kitchen_arrangement", "")
    separate_dirty_kitchen = _get(kitchen_living, "separate_dirty_kitchen", "")
    separate_prep_kitchen = _get(kitchen_living, "separate_prep_kitchen", "")
    pantry = _get(kitchen_living, "pantry", "")
    island = _get(kitchen_living, "island", "")
    breakfast_counter = _get(kitchen_living, "breakfast_counter", "")
    kitchen_location = _get(kitchen_living, "preferred_location", "")
    connect_dining = _get(kitchen_living, "connect_dining", "")
    kitchen_additional = _get(kitchen_living, "kitchen_additional", "")

    formal_living = _get(kitchen_living, "formal_living_room", "")
    family_living = _get(kitchen_living, "family_living_room", "")
    num_dining_areas = _get(kitchen_living, "num_dining_areas", 0)
    formal_dining = _get(kitchen_living, "formal_dining_room", "")
    family_dining = _get(kitchen_living, "family_dining_area", "")
    double_height_living = _get(kitchen_living, "double_height_living", "")
    open_plan_living_dining = _get(kitchen_living, "open_plan_living_dining", "")
    main_living_floor = _get(kitchen_living, "main_living_floor", "")
    guest_sitting_area = _get(kitchen_living, "guest_sitting_area", "")
    living_additional = _get(kitchen_living, "living_additional", "")

    spatial_kitchen_dining = _get(kitchen_living, "spatial_kitchen_dining", "")
    spatial_kitchen_utility = _get(kitchen_living, "spatial_kitchen_utility", "")
    spatial_living_dining = _get(kitchen_living, "spatial_living_dining", "")
    spatial_guest_private = _get(kitchen_living, "spatial_guest_private", "")
    spatial_living_outdoor = _get(kitchen_living, "spatial_living_outdoor", "")

    window_sizes = _get(windows, "window_sizes", "medium")
    floor_to_ceiling = _get(windows, "floor_to_ceiling_glazing", "")
    skylights = _get(windows, "skylights", "")
    privacy = _get(windows, "privacy", "moderate")

    material = _get(construction, "material", "unknown")
    cantilevers = _get(construction, "cantilevers", "")
    exposed_beams = _get(construction, "exposed_beams", "")
    wide_spans = _get(construction, "wide_spans", "")

    custom_design_instructions = _get(custom_instructions, "custom_design_instructions", "")

    parts: list[str] = []
    ai_suggestions: list[str] = []

    # ------------------------------------------------------------------
    # Subject and style (user-provided)
    # ------------------------------------------------------------------
    floor_count = FLOOR_COUNT_MAP.get(num_floors, 1)
    parts.append(
        f"Professional architectural exterior rendering of a {style} {building_type}, "
        f"{floor_count} storey{'s' if floor_count != 1 else ''}"
    )

    # ------------------------------------------------------------------
    # Site context (user-provided)
    # ------------------------------------------------------------------
    site_bits = [f"{shape} plot"]
    if plot_width and plot_depth:
        site_bits.append(f"approximately {plot_width} x {plot_depth} {unit}")
    if land_level == "sloping" and slope_direction:
        site_bits.append(f"sloping site, slope towards {slope_direction}")
    else:
        site_bits.append("level site")
    if soil_type and soil_type != "unknown":
        site_bits.append(f"{soil_type} soil")
    if road_access:
        site_bits.append(f"{road_access} road access")
    parts.append("on a " + ", ".join(site_bits))

    # ------------------------------------------------------------------
    # Program (user-provided room counts)
    # ------------------------------------------------------------------
    program_bits = []
    if bedrooms:
        program_bits.append(f"{bedrooms} bedroom{'s' if bedrooms != 1 else ''}")
    if bathrooms:
        program_bits.append(f"{bathrooms} bathroom{'s' if bathrooms != 1 else ''}")
    if total_rooms:
        program_bits.append(f"{total_rooms} total rooms")
    if num_kitchens and int(num_kitchens) > 1:
        program_bits.append(f"{num_kitchens} kitchens")
    elif num_kitchens and int(num_kitchens) == 1:
        program_bits.append("kitchen")
    if _is_yes(separate_dirty_kitchen):
        program_bits.append("separate dirty kitchen")
    if _is_yes(formal_living):
        program_bits.append("formal living room")
    if _is_yes(family_living):
        program_bits.append("family living room")
    if num_dining_areas and int(num_dining_areas) > 0:
        program_bits.append(f"{num_dining_areas} dining area{'s' if int(num_dining_areas) != 1 else ''}")
    if _is_yes(formal_dining):
        program_bits.append("formal dining room")
    if _is_yes(family_dining):
        program_bits.append("family dining area")
    if program_bits:
        parts.append("featuring " + ", ".join(program_bits))

    # ------------------------------------------------------------------
    # Kitchen configuration (user-provided)
    # ------------------------------------------------------------------
    kitchen_bits = []
    if kitchen_arrangement:
        kitchen_bits.append(f"{kitchen_arrangement} kitchen arrangement")
    if _is_yes(separate_dirty_kitchen):
        kitchen_bits.append("separate dirty kitchen")
    elif _is_no(separate_dirty_kitchen):
        kitchen_bits.append("no separate dirty kitchen")
    if _is_yes(separate_prep_kitchen):
        kitchen_bits.append("separate preparation kitchen")
    elif _is_no(separate_prep_kitchen):
        kitchen_bits.append("no separate preparation kitchen")
    if _is_yes(pantry):
        kitchen_bits.append("pantry")
    elif _is_no(pantry):
        kitchen_bits.append("no pantry")
    if _is_yes(island):
        kitchen_bits.append("kitchen island")
    elif _is_no(island):
        kitchen_bits.append("no kitchen island")
    if _is_yes(breakfast_counter):
        kitchen_bits.append("breakfast counter")
    elif _is_no(breakfast_counter):
        kitchen_bits.append("no breakfast counter")
    if kitchen_location:
        kitchen_bits.append(f"kitchen on {_kitchen_label(kitchen_location)}")
    if _is_yes(connect_dining):
        kitchen_bits.append("kitchen connected to dining")
    elif _is_no(connect_dining):
        kitchen_bits.append("kitchen not connected to dining")
    if kitchen_additional:
        kitchen_bits.append(kitchen_additional)
    if kitchen_bits:
        parts.append("with " + ", ".join(kitchen_bits))

    # ------------------------------------------------------------------
    # Multiple kitchen details (user-provided)
    # ------------------------------------------------------------------
    multi_kitchen_bits = []
    for i in range(1, 11):
        k_arr = _get(kitchen_living, f"kitchen_{i}_arrangement", "")
        k_floor = _get(kitchen_living, f"kitchen_{i}_floor", "")
        k_purpose = _get(kitchen_living, f"kitchen_{i}_purpose", "")
        k_size = _get(kitchen_living, f"kitchen_{i}_size", "")
        if k_arr or k_floor or k_purpose or k_size:
            bits = []
            if k_arr:
                bits.append(f"kitchen {i}: {k_arr}")
            if k_floor:
                bits.append(f"on {_kitchen_label(k_floor)}")
            if k_purpose:
                bits.append(f"purpose: {k_purpose}")
            if k_size:
                bits.append(f"size: {k_size}")
            multi_kitchen_bits.append("; ".join(bits))
    if multi_kitchen_bits:
        parts.append("individual kitchens: " + ". ".join(multi_kitchen_bits) + ".")

    # ------------------------------------------------------------------
    # Living and dining configuration (user-provided)
    # ------------------------------------------------------------------
    living_bits = []
    if _is_yes(formal_living):
        living_bits.append("formal living room")
    elif _is_no(formal_living):
        living_bits.append("no formal living room")
    if _is_yes(family_living):
        living_bits.append("separate family living room")
    elif _is_no(family_living):
        living_bits.append("no separate family living room")
    if _is_yes(double_height_living):
        living_bits.append("double-height living room")
    elif _is_no(double_height_living):
        living_bits.append("no double-height living room")
    if _is_yes(open_plan_living_dining):
        living_bits.append("open-plan living and dining")
    elif _is_no(open_plan_living_dining):
        living_bits.append("separate living and dining areas")
    if main_living_floor:
        living_bits.append(f"main living on {_kitchen_label(main_living_floor)}")
    if _is_yes(guest_sitting_area):
        living_bits.append("separate guest sitting area")
    elif _is_no(guest_sitting_area):
        living_bits.append("no separate guest sitting area")
    if living_additional:
        living_bits.append(living_additional)
    if living_bits:
        parts.append("living and dining: " + ", ".join(living_bits))

    # ------------------------------------------------------------------
    # Spatial relationships (user-provided)
    # ------------------------------------------------------------------
    spatial_bits = []
    if _is_yes(spatial_kitchen_dining):
        spatial_bits.append("kitchen connected to dining room")
    elif _is_no(spatial_kitchen_dining):
        spatial_bits.append("kitchen not connected to dining room")
    if _is_yes(spatial_kitchen_utility):
        spatial_bits.append("kitchen connected to utility/laundry")
    elif _is_no(spatial_kitchen_utility):
        spatial_bits.append("kitchen not connected to utility/laundry")
    if _is_yes(spatial_living_dining):
        spatial_bits.append("living room connected to dining area")
    elif _is_no(spatial_living_dining):
        spatial_bits.append("living room not connected to dining area")
    if _is_yes(spatial_guest_private):
        spatial_bits.append("guest living separated from private areas")
    elif _is_no(spatial_guest_private):
        spatial_bits.append("guest living not separated from private areas")
    if _is_yes(spatial_living_outdoor):
        spatial_bits.append("direct access from living to garden/outdoor")
    elif _is_no(spatial_living_outdoor):
        spatial_bits.append("no direct access from living to garden/outdoor")
    if spatial_bits:
        parts.append("spatial relationships: " + ", ".join(spatial_bits))

    # ------------------------------------------------------------------
    # Architecture / massing (user-provided)
    # ------------------------------------------------------------------
    arch_bits = [roof_type, f"{entrance} entrance", f"{symmetry} massing"]
    if facade:
        arch_bits.append(facade)
    parts.append("with " + ", ".join(arch_bits))

    # ------------------------------------------------------------------
    # Additional spaces (user-provided)
    # ------------------------------------------------------------------
    extra_spaces = []
    for key, label in [
        ("guest_room", "guest room"),
        ("study", "study"),
        ("prayer_room", "prayer room"),
        ("storage", "storage"),
        ("home_theatre", "home theatre"),
    ]:
        if _is_yes(_get(building, key, "")):
            extra_spaces.append(label)
    if extra_spaces:
        parts.append("including " + ", ".join(extra_spaces))

    # ------------------------------------------------------------------
    # Windows and lighting (user-provided)
    # ------------------------------------------------------------------
    lighting_bits = [f"{window_sizes} windows"]
    if _is_yes(floor_to_ceiling):
        lighting_bits.append("floor-to-ceiling glazing")
    elif _is_no(floor_to_ceiling):
        lighting_bits.append("no floor-to-ceiling glazing")
    if _is_yes(skylights):
        lighting_bits.append("skylights")
    elif _is_no(skylights):
        lighting_bits.append("no skylights")
    parts.append(f"with {', '.join(lighting_bits)}, {privacy} privacy")

    # ------------------------------------------------------------------
    # Construction preferences / visual features (user-provided)
    # ------------------------------------------------------------------
    visual_features = []
    if _is_yes(cantilevers):
        visual_features.append("desired cantilevered volumes")
    elif _is_no(cantilevers):
        visual_features.append("without cantilevered volumes")
    if _is_yes(exposed_beams):
        visual_features.append("exposed structural beams as an architectural feature")
    elif _is_no(exposed_beams):
        visual_features.append("without exposed structural beams")
    if _is_yes(wide_spans):
        visual_features.append("wide spans")
    elif _is_no(wide_spans):
        visual_features.append("without wide spans")
    if material and material != "unknown":
        visual_features.append(f"{material} construction materiality")
    if visual_features:
        parts.append("showing " + ", ".join(visual_features))

    # ------------------------------------------------------------------
    # Custom user instructions (Section 8 - user-provided, highest priority)
    # ------------------------------------------------------------------
    if custom_design_instructions:
        parts.append("custom design instructions: " + custom_design_instructions)

    # ------------------------------------------------------------------
    # AI architectural concept reasoning (clearly marked suggestions)
    # ------------------------------------------------------------------
    # Only suggest when user has NOT specified; never override explicit answers.
    if not facade:
        ai_suggestions.append(
            "[AI suggestion] facade treatment consistent with the selected architectural style"
        )
    floor_count = FLOOR_COUNT_MAP.get(num_floors, 1)
    if not main_living_floor and floor_count > 1:
        ai_suggestions.append(
            "[AI suggestion] main living area located on the ground floor for accessibility"
        )
    if not _is_yes(open_plan_living_dining) and not _is_no(open_plan_living_dining):
        if _is_yes(formal_living) and _is_yes(formal_dining):
            ai_suggestions.append(
                "[AI suggestion] separate formal living and dining rooms for traditional circulation"
            )
    if land_level == "sloping" and slope_direction and not kitchen_location:
        ai_suggestions.append(
            f"[AI suggestion] kitchen positioned on the {slope_direction} side to respond to the sloping site"
        )
    if ai_suggestions:
        parts.append("ai architectural concept reasoning: " + ". ".join(ai_suggestions) + ".")

    # ------------------------------------------------------------------
    # Site-specific visual considerations (user-provided site context)
    # ------------------------------------------------------------------
    site_visual = []
    if land_level == "sloping":
        site_visual.append("sloping site topography visible in section")
    if soil_type and soil_type != "unknown":
        site_visual.append(f"{soil_type} soil conditions reflected in foundation expression")
    if road_access:
        site_visual.append(f"site accessed via {road_access}")
    if site_visual:
        parts.append("site visual considerations: " + ", ".join(site_visual))

    # ------------------------------------------------------------------
    # Quality descriptors (style-only, no engineering specs)
    # ------------------------------------------------------------------
    parts.append(
        "architectural visualization, premium minimal aesthetic, warm off-white and "
        "charcoal palette, restrained blue accents, elegant typography-free composition, "
        "spacious layout, soft natural daylight, 8k resolution, highly detailed, "
        "architectural photography, unreal engine 5 render style"
    )

    prompt = ". ".join(parts) + "."
    return prompt
