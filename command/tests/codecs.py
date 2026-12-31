"""Encode a one-second fade, verify all eight files and compare H.264 paths."""
import array
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import wave
from PIL import Image, ImageChops, ImageStat, ImageDraw

here = Path(__file__).resolve().parent
probe, encoder, ffmpeg, out = map(lambda x: Path(x).resolve(),sys.argv[1:5])
shell = os.environ['AUTOMEDIA_CHROMIUM_EXECUTABLE_PATH']
out.mkdir(exist_ok=True,parents=True)
width,height = 960,540
n = 30

def run(*cmd):
    return subprocess.check_output(list(map(str,cmd)),timeout=90)

def decode(file,*args,before=()):
    return run(os.environ.get("DECODE_FFMPEG",ffmpeg),"-loglevel","error",*before,"-i",file,*args,"pipe:1")

def clock(tmp):
    click = tmp/"click.wav"
    with wave.open(str(click),"wb") as f:
        f.setparams((2,2,48000,48000,'NONE','NONE'))
        signal = array.array("h")
        for i in range(48000):
            value = int(24000 * math.exp(-i/480) * math.sin(i*math.pi/80))
            signal.extend((value,-value))
        f.writeframes(signal.tobytes())
    return click

def frames(tmp,alpha):
    ext = "png" if alpha else "jpg"
    url = (here/"step.html").as_uri() + ("#alpha" if alpha else "")
    run(probe,shell,url,width,height,ext,tmp,*range(n))
    return [tmp/f"{i+6}.{ext}" for i in range(n)]

def compare(tmp, solid):
    print(run("node",here/"reference-encode.mjs",tmp,width,height,*solid).decode().strip())
    files = [tmp/"default.h264",tmp/"software.h264",tmp/"test.mp4"]
    rect = (50,155,712,320)
    sheet = Image.new("RGB",(3*440,4*168),"#10131b")
    draw = ImageDraw.Draw(sheet)
    for row,file in enumerate([None,*files]):
        draw.text((10,row*168+3),["JPEG source","Current default","Current software","Blood software"][row],fill="white")
        pixels = decode(file,"-f","rawvideo","-pix_fmt","rgb24") if file else None
        stride = width*height*3
        if pixels: assert len(pixels)==n*stride
        errors = []
        for j,path in enumerate(solid):
            ref = Image.open(path).convert("RGB")
            img = Image.frombytes("RGB",(width,height),pixels[j*stride:(j+1)*stride]) if pixels else ref
            delta = ImageChops.difference(img.crop(rect).convert("L"),ref.crop(rect).convert("L"))
            errors.append(ImageStat.Stat(delta).rms[0])
            if j in [4,13,26]:
                clip = img.crop((55,198,275,270)).resize((440,144),Image.Resampling.NEAREST)
                sheet.paste(clip,([4,13,26].index(j)*440,row*168+22))
        print(row,"luma RMSE",round(math.sqrt(sum(e*e for e in errors)/n),3),"worst frame",round(max(errors),3))
    sheet.save(out/"fades.png")

with tempfile.TemporaryDirectory() as root:
    tmp = Path(root)
    click = clock(tmp)
    alpha, solid = frames(tmp,True),frames(tmp,False)
    for fmt in ["gif","webp","mp4","webm","wav","ogg","mp3"]:
        file = tmp/("test."+fmt)
        sound = fmt not in ("gif","webp")
        images = solid if fmt=="mp4" else alpha if fmt in ("gif","webp","webm") else []
        run(encoder,ffmpeg,fmt,file,width,height,30,80,"alpha" if images==alpha else "solid",click if sound else "",*images)
        print(fmt,file.stat().st_size,end=" ")
        if sound:
            decoded = array.array("h",decode(file,"-map","0:a","-f","s16le"))
            peak = max(range(len(decoded)),key=lambda k:abs(decoded[k]))
            print("samples",len(decoded)//2,"peak",peak//2)
            assert abs(len(decoded)//2-48000)<1024 and peak//2<240 and abs(decoded[peak])>5000
        if fmt in ("gif","webp"):
            movie = Image.open(file)
            assert movie.n_frames==n and movie.info["loop"]==0
            elapsed = 0
            unit = 10 if fmt=="gif" else 1
            for j in range(n):
                movie.seek(j)
                img = movie.convert("RGBA")
                elapsed += movie.info["duration"]
                assert elapsed==round((j+1)*1000/30/unit)*unit,(j,elapsed)
                ref = Image.open(alpha[j]).convert("RGBA")
                if fmt=="webp":
                    assert not ImageChops.difference(ref,img).getbbox(alpha_only=False),j
                else:
                    mask = ref.getchannel("A").point(lambda x: 255 if x>=128 else 0)
                    assert not ImageChops.difference(mask,img.getchannel("A")).getbbox(), j
            print("frames",n,"ms",elapsed)
        if fmt=="webm":
            raw = decode(file,"-f","rawvideo","-pix_fmt","rgba",before=("-c:v","libvpx-vp9"))
            assert len(raw)==width*height*4*n
            for j in range(n):
                frame = j*width*height*4
                assert abs(raw[frame+3]-128)<5 and raw[frame+width*height*4-1]<5
    compare(tmp,solid)
