"""Screenshots of a running Funk! that listens to the demo house (see demo_feed.py), taken with the
Chrome on this machine.

    python tools/demo/screenshots.py http://localhost:8513 USER PASSWORD TARGET_FOLDER [de|en]

Talks to a headless Chrome over its debugging port – nothing to install but the `websockets`
package that comes with uvicorn. Writes PNGs, 2880 pixels wide (desktop) and 1170 (phone).
"""

from __future__ import annotations

import asyncio
import base64
import json
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

import websockets

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
PORT = 9341


class Tab:
    def __init__(self, socket):
        self.socket = socket
        self.next = 0

    async def send(self, method: str, **params):
        self.next += 1
        number = self.next
        await self.socket.send(json.dumps({"id": number, "method": method, "params": params}))
        while True:
            answer = json.loads(await self.socket.recv())
            if answer.get("id") == number:
                if "error" in answer:
                    raise RuntimeError(f"{method}: {answer['error']}")
                return answer.get("result", {})

    async def js(self, code: str):
        result = await self.send("Runtime.evaluate", expression=f"(async () => {{ {code} }})()", awaitPromise=True,
                                 returnByValue=True)
        if "exceptionDetails" in result:
            raise RuntimeError(result["exceptionDetails"].get("exception", {}).get("description", str(result["exceptionDetails"])))
        return result["result"].get("value")

    async def size(self, width: int, height: int, scale: float, mobile: bool = False):
        await self.send("Emulation.setDeviceMetricsOverride", width=width, height=height, deviceScaleFactor=scale, mobile=mobile)
        await self.send("Emulation.setEmulatedMedia", features=[{"name": "prefers-color-scheme", "value": "dark"}])

    async def snap(self, path: Path, wait: float = 1.2):
        await asyncio.sleep(wait)
        shot = await self.send("Page.captureScreenshot", format="png")
        path.write_bytes(base64.b64decode(shot["data"]))
        print("  ", path.name)




async def shoot(base: str, user: str, password: str, out: Path, lang: str = "de") -> None:
    out.mkdir(parents=True, exist_ok=True)
    profile = tempfile.mkdtemp(prefix="funk-chrome-")
    chrome = subprocess.Popen([CHROME, "--headless=new", f"--remote-debugging-port={PORT}", f"--user-data-dir={profile}",
                               "--remote-allow-origins=*", "--no-first-run", "--hide-scrollbars", "about:blank"],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(50):
            try:
                pages = json.load(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json", timeout=2))
                break
            except OSError:
                time.sleep(0.2)
        target = next(page for page in pages if page["type"] == "page")
        async with websockets.connect(target["webSocketDebuggerUrl"], max_size=None) as socket:
            tab = Tab(socket)
            room, kitchen = ("Living room", "Kitchen") if lang == "en" else ("Wohnzimmer", "K%C3%BCche")
            await tab.send("Page.enable")
            await tab.size(1440, 900, 2)
            await tab.send("Page.navigate", url=base)
            await asyncio.sleep(1.5)
            await tab.js(f"""await fetch('api/login', {{method: 'POST', headers: {{'Content-Type': 'application/json'}},
                body: JSON.stringify({{username: {json.dumps(user)}, password: {json.dumps(password)}}})}});
                localStorage.setItem('funk.theme', JSON.stringify('dark'));
                localStorage.setItem('funk.lang', JSON.stringify({json.dumps(lang)}));
                localStorage.setItem('funk.start', JSON.stringify('topics'));
                await fetch('api/me/prefs', {{method: 'PUT', headers: {{'Content-Type': 'application/json'}},
                    body: JSON.stringify({{language: {json.dumps(lang)}}})}});
                localStorage.setItem('funk.open', JSON.stringify(['haus|zigbee2mqtt', 'haus|zigbee2mqtt/' + {json.dumps(room)}, 'haus|tele']));""")
            await tab.send("Page.reload")
            await asyncio.sleep(3)
            await tab.js("window.confirm = () => true; window.prompt = () => null;")

            # 1 the topic tree with one topic: value, change, chart
            await tab.js(f"location.hash = '#/t/haus/zigbee2mqtt/{room.replace(' ', '%20')}/{'Climate' if lang == 'en' else 'Klima'}';")
            await tab.snap(out / "01-topics.png", 4)
            # 2 devices, problems first
            await tab.js("location.hash = '#/geraete';")
            await tab.snap(out / "02-geraete.png", 3)
            # 3 the live log
            await tab.js("location.hash = '#/live';")
            await tab.snap(out / "03-live.png", 6)
            # 4 sending with a template
            light = "Kitchen/Light" if lang == "en" else "Küche/Licht"
            await tab.js(f"""location.hash = '#/t/haus/zigbee2mqtt/{kitchen}/{'Light' if lang == 'en' else 'Licht'}';
                await new Promise(r => setTimeout(r, 1500));
                $('btn-send').click();
                await new Promise(r => setTimeout(r, 500));
                $('send-topic').value = 'zigbee2mqtt/{light}/set';
                $('send-payload').value = '{{"state": "OFF"}}';
                $('send-payload').dispatchEvent(new Event('input', {{bubbles: true}}));""")
            await tab.snap(out / "04-senden.png", 2)
            await tab.js("document.querySelectorAll('dialog[open]').forEach(d => d.close());")
            # 5 brokers and rights
            await tab.js("location.hash = '#/einstellungen/broker';")
            await tab.snap(out / "05-broker.png", 2.5)
            # 6 the phone: devices
            await tab.size(390, 844, 3, mobile=True)
            await tab.js("location.hash = '#/geraete';")
            await tab.snap(out / "06-handy.png", 3)
    finally:
        chrome.terminate()
        shutil.rmtree(profile, ignore_errors=True)


if __name__ == "__main__":
    args = sys.argv[1:]
    if len(args) < 4:
        sys.exit(__doc__)
    asyncio.run(shoot(args[0], args[1], args[2], Path(args[3]), args[4] if len(args) > 4 else "de"))
