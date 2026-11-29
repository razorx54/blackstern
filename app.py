from __future__ import annotations

import io
import json
import math
import random
import threading
import time
from datetime import datetime, timezone
from typing import Generator

from flask import Flask, Response, jsonify, render_template, send_file
from PIL import Image, ImageDraw, ImageFont

app = Flask(__name__)

COMMODITIES = ["Metal", "Alüminyum", "Polimer", "Ahşap", "Elektronik", "Kauçuk", "Yağ", "VCX", "ViceX"]
BASE = {name: (1000 + i * 137, 42 + i * 8.75) for i, name in enumerate(COMMODITIES)}
state = {name: {"stock": stock, "price": price, "change": 0.0} for name, (stock, price) in BASE.items()}
state_lock = threading.Lock()
frame_condition = threading.Condition()
latest_frame = b""
latest_snapshot = []
latest_gif = b""
last_tick = 0.0


def _font(size: int, bold: bool = False):
    candidates = [
        "C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for path in candidates:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            pass
    return ImageFont.load_default()


def market_snapshot() -> list[dict]:
    with state_lock:
        return [
            {
                "commodity": name,
                "stock": round(values["stock"], 1),
                "buy": round(values["price"] * 0.992, 2),
                "sell": round(values["price"] * 1.008, 2),
                "change": round(values["change"], 2),
                "direction": "up" if values["change"] >= 0 else "down",
            }
            for name, values in state.items()
        ]


def update_market() -> None:
    global latest_frame, latest_snapshot, latest_gif, last_tick
    while True:
        now = time.time()
        with state_lock:
            for i, name in enumerate(COMMODITIES):
                drift = math.sin(now / 8 + i) * 0.42 + random.uniform(-0.2, 0.2)
                state[name]["price"] = max(1, state[name]["price"] + drift)
                state[name]["stock"] = max(0, state[name]["stock"] + random.uniform(-4.0, 4.0))
                state[name]["change"] = drift / max(state[name]["price"], 1) * 100
        snapshot = market_snapshot()
        frame = render_frame(snapshot)
        if now - last_tick >= 5 or not latest_gif:
            frames = [Image.open(io.BytesIO(frame)).convert("RGB")]
            for _ in range(2):
                time.sleep(0.03)
                frames.append(Image.open(io.BytesIO(render_frame(market_snapshot()))).convert("RGB"))
            gif_buf = io.BytesIO()
            frames[0].save(gif_buf, format="GIF", save_all=True, append_images=frames[1:], duration=700, loop=0, optimize=True)
            latest_gif = gif_buf.getvalue()
            last_tick = now
        with frame_condition:
            latest_snapshot = snapshot
            latest_frame = frame
            frame_condition.notify_all()
        time.sleep(1)


def render_frame(rows: list[dict]) -> bytes:
    width, height = 1280, 760
    image = Image.new("RGB", (width, height), "#080d14")
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, width, 108), fill="#0d1622")
    draw.rectangle((0, 108, width, 112), fill="#19d3ae")
    title_font, small, head, body = _font(34, True), _font(15), _font(16, True), _font(19)
    draw.text((48, 28), "BLACKSTERN", font=title_font, fill="#f4f8fb")
    draw.text((48, 70), "LIVE MARKET  /  RAW MATERIALS TERMINAL", font=small, fill="#7f98aa")
    draw.text((1010, 38), "SIMULATION", font=head, fill="#f4b942")
    draw.text((1010, 68), datetime.now(timezone.utc).strftime("%H:%M:%S UTC"), font=small, fill="#7f98aa")
    cols = [(55, "HAMMADDE"), (310, "GÜNCEL STOK"), (520, "ALIŞ FİYATI"), (710, "SATIŞ FİYATI"), (900, "DEĞİŞİM"), (1090, "YÖN")]
    for x, label in cols:
        draw.text((x, 145), label, font=head, fill="#7190a1")
    y = 193
    for idx, row in enumerate(rows):
        if idx % 2 == 0:
            draw.rounded_rectangle((35, y - 12, 1245, y + 53), radius=8, fill="#0c1722")
        accent = "#19d3ae" if row["direction"] == "up" else "#ff637d"
        draw.text((55, y), row["commodity"], font=body, fill="#edf4f7")
        draw.text((310, y), f"{row['stock']:,.1f} u", font=body, fill="#b7c8d3")
        draw.text((520, y), f"₺ {row['buy']:,.2f}", font=body, fill="#d9e3e8")
        draw.text((710, y), f"₺ {row['sell']:,.2f}", font=body, fill="#d9e3e8")
        draw.text((900, y), f"{row['change']:+.2f}%", font=body, fill=accent)
        draw.text((1090, y), "▲ YÜKSELİŞ" if row["direction"] == "up" else "▼ DÜŞÜŞ", font=body, fill=accent)
        y += 61
    draw.text((48, 718), "BLACKSTERN.ONION  •  ortak simülasyon verisi  •  canlı görüntü akışı", font=small, fill="#597180")
    buf = io.BytesIO()
    image.save(buf, format="JPEG", quality=86, optimize=True)
    return buf.getvalue()


@app.before_request
def ensure_worker():
    if not getattr(app, "_worker_started", False):
        app._worker_started = True
        threading.Thread(target=update_market, daemon=True, name="market-simulator").start()


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/api/market")
def api_market():
    return jsonify({"simulation": True, "updated_at": datetime.now(timezone.utc).isoformat(), "data": market_snapshot()})


@app.get("/snapshot.png")
def snapshot():
    with frame_condition:
        frame = latest_frame
    if not frame:
        frame = render_frame(market_snapshot())
    return Response(frame, mimetype="image/jpeg", headers={"Cache-Control": "no-store"})


@app.get("/animated.gif")
def animated():
    gif = latest_gif
    if not gif:
        image = Image.open(io.BytesIO(render_frame(market_snapshot()))).convert("RGB")
        buf = io.BytesIO()
        image.save(buf, format="GIF", save_all=True, loop=0, duration=700)
        gif = buf.getvalue()
    return Response(gif, mimetype="image/gif", headers={"Cache-Control": "no-store"})


@app.get("/live")
def live() -> Response:
    def stream() -> Generator[bytes, None, None]:
        while True:
            with frame_condition:
                frame_condition.wait(timeout=2)
                frame = latest_frame
            if frame:
                yield b"--frame\r\nContent-Type: image/jpeg\r\nContent-Length: " + str(len(frame)).encode() + b"\r\n\r\n" + frame + b"\r\n"
    return Response(stream(), mimetype="multipart/x-mixed-replace; boundary=frame", headers={"Cache-Control": "no-cache"})


@app.get("/health")
def health():
    return jsonify({"status": "ok", "service": "blackstern-live-market", "worker": bool(latest_frame)})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, threaded=True)
