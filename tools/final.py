"""Final render: re-encode the mixed picture, set loudness to -14 LUFS (two-pass loudnorm), verify.
usage: uv run tools/final.py working <version> delivered/<name>.mp4"""
import json, re, subprocess, sys
wd, v, out = sys.argv[1:4]; src = f"{wd}/{v}/mixed.mp4"
def sh(a): return subprocess.run(a, capture_output=True, text=True)
p1 = sh(["ffmpeg", "-hide_banner", "-i", src, "-vn", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"]).stderr
m = json.JSONDecoder().raw_decode(p1[p1.rindex("{"):])[0]
ln = (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}"
      f":measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-map", "0:v", "-map", "0:a", "-vf", "scale=1080:1920:flags=lanczos,format=yuv420p",
                "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-profile:v", "high", "-r", "24000/1001", "-af", ln + ",aresample=48000",
                "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-ac", "2", "-movflags", "+faststart", out], check=True)
r = sh(["ffmpeg", "-hide_banner", "-i", out, "-af", "ebur128=peak=true", "-f", "null", "-"]).stderr
I = re.findall(r"I:\s+(-?[\d.]+) LUFS", r)[-1]; tp = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", r)[-1]
pr = json.loads(sh(["ffprobe", "-v", "error", "-show_entries", "stream=codec_name,width,height,r_frame_rate,sample_rate,channels:format=duration,size", "-of", "json", out]).stdout)
print(out, "LUFS", I, "true peak", tp, json.dumps(pr))
