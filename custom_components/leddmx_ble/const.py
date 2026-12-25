DOMAIN = "leddmx_ble"
CHAR_UUID = "0000ffe1-0000-1000-8000-00805f9b34fb"


def _build_effects() -> list[str]:
    effects = ["001 - Auto Cycle (All)"]
    for i in range(2, 211):
        if i <= 15:
            category = "Rainbow"
        elif i <= 45:
            category = "Chase"
        elif i <= 80:
            category = "Wipe / Curtain"
        elif i <= 115:
            category = "Twinkle / Sparkle"
        elif i <= 150:
            category = "Fade / Breath"
        elif i <= 180:
            category = "Strobe / Flash"
        else:
            category = "Wave / Jump"
        effects.append(f"{i:03d} - {category} ({i})")
    return effects


EFFECT_LIST = _build_effects()
