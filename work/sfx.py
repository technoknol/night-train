# sfx.py [names...]: raw recordings by ElevenLabs Sound Effects (0.12 $ a minute). key from the environment, never printed
import os, sys, json, subprocess, urllib.request, urllib.error

L = {
    "drone": (
        14,
        2,
        True,
        0.55,
        "Onboard microphone recording of a small FPV racing drone flying fast, constant high-pitched electric motor whine of four brushless motors and propellers, steady throttle, close, raw action camera audio, no music",
    ),
    "train": (
        18,
        2,
        True,
        0.5,
        "Heavy freight train rolling past very close at night, deep rumble, steel wheels on rails, rhythmic clacking over rail joints, rattling container wagons, raw outdoor recording, no horn, no music",
    ),
    "under": (
        14,
        1,
        True,
        0.5,
        "Microphone lying on the ground directly beside the rails while a heavy freight train thunders over it, extremely loud low rumble, screeching flanges, metal rattling, ground shaking, raw recording, no horn",
    ),
    "rain": (
        18,
        1,
        True,
        0.5,
        "Heavy night rain falling on wet asphalt and metal shipping containers in a harbour, wide steady downpour, raw field recording, no thunder, no music",
    ),
    "drops": (
        12,
        1,
        True,
        0.5,
        "Raindrops hitting a small plastic camera housing very close to the microphone, individual taps, quiet night rain behind, raw recording",
    ),
    "wind": (
        12,
        1,
        True,
        0.5,
        "Strong wind buffeting an action camera microphone at high speed, low rumbling air noise, raw recording, no music",
    ),
    "crash": (
        3,
        2,
        False,
        0.6,
        "Small carbon fibre racing drone hits a moving steel train at full speed, sharp crack, propellers shatter, plastic and metal tumble and slide over gravel, motors choke and stop, raw close recording",
    ),
    "clack": (
        1.5,
        2,
        False,
        0.6,
        "Single heavy double clack of freight train wheels hitting a rail joint, very close, deep metallic impact, dry",
    ),
    "port": (
        16,
        1,
        True,
        0.5,
        "Distant container port at night, crane motor hum, faint reversing beeper far away, low harbour ambience, no voices, no music",
    ),
    "box": (
        6,
        1,
        True,
        0.5,
        "Rain drumming on the steel roof heard from inside an empty shipping container, hollow metallic reverberation",
    ),
}
if __name__ == "__main__":
    os.makedirs("sfx", exist_ok=True)
    tot = 0
    for k, (d, n, lp, pi, t) in L.items():
        if len(sys.argv) > 1 and k not in sys.argv[1:]:
            continue
        for i in range(1, n + 1):
            o = f"sfx/{k}{i}"
            if os.path.exists(o + ".wav"):
                continue
            rq = urllib.request.Request(
                "https://api.elevenlabs.io/v1/sound-generation?output_format=mp3_44100_128",
                data=json.dumps(
                    {
                        "text": t,
                        "duration_seconds": d,
                        "prompt_influence": pi,
                        "loop": lp,
                        "model_id": "eleven_text_to_sound_v2",
                    }
                ).encode(),
                headers={"xi-api-key": os.environ["ELEVENLABS_API_KEY"], "Content-Type": "application/json"},
            )
            try:
                b = urllib.request.urlopen(rq, timeout=180).read()
            except urllib.error.HTTPError as e:
                print(k, "HTTP", e.code, e.read()[:300])
                sys.exit(1)
            open(o + ".mp3", "wb").write(b)
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", o + ".mp3", "-ar", "48000", "-ac", "2", o + ".wav"])
            tot += d
            print(k, i, d, "s", flush=True)
    print("seconds", tot, "about", round(tot / 60 * 0.12, 2), "$")
