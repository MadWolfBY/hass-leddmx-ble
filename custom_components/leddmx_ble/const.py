DOMAIN = "leddmx_ble"
CHAR_UUID = "0000ffe1-0000-1000-8000-00805f9b34fb"

EFFECT_LIST = [f"{i:03d} - Режим {i}" for i in range(1, 211)]
EFFECT_LIST[0] = "001 - Автосмена всех"
