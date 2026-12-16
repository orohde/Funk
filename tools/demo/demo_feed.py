"""Fill an empty MQTT broker with an invented house, for screenshots and trying Funk! out.

    python tools/demo/demo_feed.py [mqtt://host:1883] [--minutes 5] [--en]

Publishes a Zigbee2MQTT bridge with a handful of devices (one offline, one with a weak battery),
a Frigate camera, a Tasmota plug and a weather station, then keeps sending readings for a few
minutes so that the live log, the history and the charts have something to show. Every name and
value is made up. With ``--en`` the rooms and cameras have English names (for English screenshots).
"""

from __future__ import annotations

import json
import math
import random
import sys
import time
from urllib.parse import urlsplit

import paho.mqtt.client as mqtt

DEVICES = [
    # friendly name, model, vendor, power source, state
    ("Wohnzimmer/Klima", "WSDCGQ11LM", "Aqara", "Battery", {"temperature": 21.4, "humidity": 46, "battery": 92}),
    ("Kinderzimmer/Klima", "WSDCGQ11LM", "Aqara", "Battery", {"temperature": 20.1, "humidity": 51, "battery": 18}),
    ("Flur/Bewegung", "RTCGQ11LM", "Aqara", "Battery", {"occupancy": False, "illuminance": 35, "battery": 77}),
    ("Haustür/Kontakt", "MCCGQ11LM", "Aqara", "Battery", {"contact": True, "battery": 81}),
    ("Küche/Licht", "LED1836G9", "IKEA", "Mains (single phase)", {"state": "ON", "brightness": 180}),
    ("Werkstatt/Steckdose", "TS011F", "Tuya", "Mains (single phase)", {"state": "OFF", "power": 0.0, "energy": 12.37}),
    ("Garage/Tor", "MCCGQ11LM", "Aqara", "Battery", {"contact": True, "battery": 64}),
]
OFFLINE = "Garage/Tor"
# --en: the same house with English names (longest first, so that nothing is replaced twice)
ENGLISH = [("Wohnzimmer/Klima", "Living room/Climate"), ("Kinderzimmer/Klima", "Kids room/Climate"),
           ("Flur/Bewegung", "Hallway/Motion"), ("Haustür/Kontakt", "Front door/Contact"),
           ("Küche/Licht", "Kitchen/Light"), ("Werkstatt/Steckdose", "Workshop/Plug"), ("Garage/Tor", "Garage/Door"),
           ("waschmaschine", "washer"), ("wetter/station/aussen", "weather/station/outdoor"),
           ("wetter/station", "weather/station"), ("einfahrt", "driveway"), ("garten", "garden")]


def main() -> None:
    url = next((a for a in sys.argv[1:] if "://" in a), "mqtt://127.0.0.1:1883")
    minutes = float(sys.argv[sys.argv.index("--minutes") + 1]) if "--minutes" in sys.argv else 5
    u = urlsplit(url)
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="funk-demo")
    if u.username:
        client.username_pw_set(u.username, u.password or "")
    client.connect(u.hostname or "127.0.0.1", u.port or 1883)
    client.loop_start()

    english = "--en" in sys.argv

    def pub(topic: str, payload, retain: bool = False) -> None:
        if not isinstance(payload, (str, bytes)):
            payload = json.dumps(payload, ensure_ascii=False)
        if english:
            for de, en in ENGLISH:
                topic, payload = topic.replace(de, en), payload.replace(de, en)
        client.publish(topic, payload, retain=retain).wait_for_publish()

    bridge = [{"friendly_name": "Coordinator", "type": "Coordinator", "ieee_address": "0x00124b0000000001"}]
    for i, (name, model, vendor, power, _) in enumerate(DEVICES):
        bridge.append({"friendly_name": name, "type": "EndDevice" if power == "Battery" else "Router",
                       "ieee_address": f"0x00158d00000{i:05x}", "power_source": power,
                       "definition": {"model": model, "vendor": vendor, "description": "Demo"}})
    pub("zigbee2mqtt/bridge/state", {"state": "online"}, retain=True)
    pub("zigbee2mqtt/bridge/devices", bridge, retain=True)
    for name, *_, state in DEVICES:
        pub(f"zigbee2mqtt/{name}", {**state, "linkquality": random.randint(60, 200)}, retain=True)
        pub(f"zigbee2mqtt/{name}/availability", {"state": "offline" if name == OFFLINE else "online"}, retain=True)

    pub("frigate/available", "online", retain=True)
    pub("frigate/einfahrt/person", "0", retain=True)
    pub("frigate/einfahrt/car", "1", retain=True)
    pub("frigate/garten/person", "0", retain=True)
    pub("tele/waschmaschine/LWT", "Online", retain=True)
    pub("stat/waschmaschine/POWER", "ON", retain=True)
    pub("wetter/station/status", "online", retain=True)

    print(f"demo house published to {url}; sending readings for {minutes:g} minutes …")
    end = time.time() + minutes * 60
    step = 0
    while time.time() < end:
        step += 1
        t = step / 20
        pub("zigbee2mqtt/Wohnzimmer/Klima", {"temperature": round(21 + math.sin(t) * 0.8, 1),
                                             "humidity": round(46 + math.cos(t) * 3), "battery": 92,
                                             "linkquality": random.randint(90, 140)})
        pub("zigbee2mqtt/Kinderzimmer/Klima", {"temperature": round(20 + math.sin(t + 1) * 0.6, 1),
                                               "humidity": round(51 + math.cos(t) * 2), "battery": 18,
                                               "linkquality": random.randint(40, 80)})
        watts = round(max(0.0, 1900 * math.sin(t * 0.7)) + random.random() * 3, 1)
        pub("tele/waschmaschine/SENSOR", {"ENERGY": {"Power": watts, "Voltage": 230 + random.randint(-2, 2),
                                                             "Today": round(0.4 + step * 0.002, 3)}})
        pub("wetter/station/aussen", {"temperature": round(3.5 + math.sin(t / 2) * 1.5, 1),
                                      "wind": round(abs(math.sin(t * 1.3)) * 18, 1), "rain": 0.0})
        if step % 5 == 1:
            pub("frigate/stats", {"cameras": {"einfahrt": {"camera_fps": 5.0, "detection_fps": round(random.random(), 1)},
                                              "garten": {"camera_fps": 5.0, "detection_fps": 0.2}}})
        if step % 7 == 0:
            moving = step % 14 == 0
            pub("zigbee2mqtt/Flur/Bewegung", {"occupancy": moving, "illuminance": 35, "battery": 77,
                                              "linkquality": random.randint(70, 120)})
        if step % 11 == 0:
            pub("frigate/events", {"type": "new", "after": {"camera": "einfahrt", "label": random.choice(["person", "car"]),
                                                            "score": round(0.7 + random.random() * 0.25, 2)}})
        time.sleep(2)
    client.loop_stop()


if __name__ == "__main__":
    main()
