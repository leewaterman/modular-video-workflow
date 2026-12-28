"""Report the level (dBFS) at both edges of every rough-cut segment; edges louder than -38 dB may clip a word.
usage: uv run tools/joinlevels.py working/rough"""
import glob, subprocess, sys, numpy as np
bad = 0; n = 0
for f in sorted(glob.glob(sys.argv[1] + "/seg/*.mp4")):
    a = np.frombuffer(subprocess.run(["ffmpeg","-v","error","-i",f,"-vn","-ac","1","-ar","16000","-f","f32le","-"],capture_output=True).stdout, "<f4")
    for name, x in (("start", a[160:560]), ("end", a[-560:-160])):   # skip the 10 ms fade, look at the next 25 ms
        db = 20*np.log10(np.sqrt((x**2).mean())+1e-9); n += 1
        if db > -38: bad += 1; print(f.split("/")[-1], name, round(db,1), "dB")
print(n, "edges,", bad, "loud")
