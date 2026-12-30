"""Make the illustration shots with the Higgsfield API. Needs HIGGSFIELD_API_KEY (key id and secret joined by a colon).

python video/footage.py --estimate    prints the price of every shot and creates nothing
python video/footage.py NAME...       makes the named shots, or all shots without a name

Every shot is an AI generated illustration. No shot shows a real airport, airline, person or event.
"""
import json
import os
import ssl
import sys
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

import certifi

OUT = Path(__file__).resolve().parent / "out" / "footage"
API = "https://api.higgsfield.ai"
STILL, MOVE = "meta/muse-image-2.0/text-to-image", "kling-video/v3.0-turbo/image-to-video"
STYLE = (" Photorealistic cinematic film still, deep blue and warm orange palette, fine grain, anamorphic lens. "
         "No text, no letters, no numbers, no logos, no recognizable airline or airport, no faces.")
SHOTS = {
    "fog": ("Runway approach lights glow through thick low fog at night at a coastal airport, the wet runway disappears into the fog after a short distance, amber and white lights with soft halos, low view along the runway. No aircraft, no people.",
            "Thick fog drifts slowly over the runway from the side and hides the lights far away. The near lights keep glowing. The camera moves forward very slowly. Calm and smooth."),
    "fuel": ("Wide view of a plain white unmarked twin engine passenger jet parked at a gate at dusk, seen from the side at a distance, a plain unmarked fuel truck is parked under its wing, wet concrete reflects warm orange lamps, deep blue sky. No people.",
             "The jet and the truck stay still. The beacon light on the truck blinks slowly and the reflections shimmer on the wet concrete. The camera moves slowly sideways. Calm and smooth."),
    "landing": ("A plain white unmarked passenger jet just above a runway on a clear night, landing lights on, seen from the side at a distance, long rows of runway lights, a thin orange line of light at the horizon under a deep blue sky with a few stars. No people.",
                "The jet comes down gently, touches the runway and rolls to the right. The runway lights stay in place. The camera follows slowly. Calm and smooth."),
}
TRUST = ssl.create_default_context(cafile=certifi.where())


def call(url, body=None, method=None):
    headers = {"Authorization": f"Key {os.environ['HIGGSFIELD_API_KEY']}", "Content-Type": "application/json",
               "User-Agent": "curl/8", "Idempotency-Key": str(uuid.uuid4())}
    request = urllib.request.Request(url if url.startswith("http") else f"{API}/{url}", json.dumps(body).encode() if body else None, headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=60, context=TRUST) as answer:
            return json.load(answer)
    except urllib.error.HTTPError as error:
        raise SystemExit(f"{url.split('/requests')[0]}: {error.code} {error.read()[:400].decode()}") from None


def still(prompt):
    return {"prompt": prompt + STYLE, "resolution": "2k", "aspect_ratio": "16:9"}


def move(prompt, image):
    return {"prompt": prompt, "image_url": image, "duration": 5, "resolution": "1080p"}


def finish(model, body):
    job = call(model, body)
    while job["status"] in ("queued", "in_progress"):
        time.sleep(6)
        try:
            job = {**job, **call(job["status_url"])}
        except (TimeoutError, urllib.error.URLError):
            continue  # Only the status check is repeated, so no shot is paid for twice.
    if job["status"] != "completed":
        raise SystemExit(f"{model}: {job['status']}")
    return (job.get("video") or job["images"][0])["url"]


def save(url, path):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "curl/8"}), timeout=120, context=TRUST) as answer:
        path.write_bytes(answer.read())


def main():
    if unknown := [a for a in sys.argv[1:] if a not in (*SHOTS, "--estimate", "--stills")]:
        raise SystemExit(f"unknown: {' '.join(unknown)}")  # A typing error must not start paid work.
    if "--estimate" in sys.argv:
        for model, body in ((STILL, still(SHOTS["fog"][0])), (MOVE, move(SHOTS["fog"][1], "https://example.com/a.jpg"))):
            print(model, call(f"estimate/{model}", body))
        return
    OUT.mkdir(parents=True, exist_ok=True)
    for name in [a for a in sys.argv[1:] if a in SHOTS] or SHOTS:
        source = OUT / f"{name}.url"
        if not source.exists():
            url = finish(STILL, still(SHOTS[name][0]))
            save(url, OUT / f"{name}.jpg")
            source.write_text(url)
        if "--stills" not in sys.argv and not (OUT / f"{name}.mp4").exists():
            save(finish(MOVE, move(SHOTS[name][1], source.read_text())), OUT / f"{name}.mp4")
        print("saved", name)


if __name__ == "__main__":
    main()
