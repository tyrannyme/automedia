"""Compare complete gallery exports to the captured JPEGs in BT.709 YUV.
Pass the output directory produced by both runs of gallery.py.
"""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import os,sys,subprocess as sp,numpy as np,tempfile
from examples import daemon
from gallery import fixture
ff=os.environ["DECODE_FFMPEG"]
root=Path(sys.argv[1]).resolve()
cs="colorspace=ispace=bt470bg:irange=pc:iprimaries=bt709:itrc=bt709:space=bt709:range=tv:primaries=bt709:trc=bt709:format=yuv420p"
def planes(img):
 n=1280*720
 return [img[:,:n],img[:,n:n+n//4],img[:,n+n//4:]]
def decode(cmd):
 return np.frombuffer(sp.check_output([ff,"-v","error","-threads","3",*cmd,"-an","-threads","2","-f","rawvideo","-pix_fmt","yuv420p","-"]),np.uint8).reshape(-1,1280*720*3//2)
def metrics(image,orig):
 stats=[]
 for p,q in zip(planes(image),planes(orig)):
  sums=0
  for i in range(0,len(p),8):
   diff=p[i:i+8].astype(np.int16)-q[i:i+8]
   sums+=np.sum(np.square(diff,dtype=np.float32),dtype=np.float64)
  stats.append(round(float(np.sqrt(sums/p.size)),3))
 return stats

def capture(folder):
    with tempfile.TemporaryDirectory() as tmp,daemon(True,Path(tmp)) as port:
        for name,_,_,_ in cases:
            out=folder/name
            out.mkdir()
            quality=fixture(Path(tmp),name)
            import json
            seconds=json.loads((Path(tmp)/"compositions"/name/"composition.json").read_text())["durationSeconds"]
            url=f"http://127.0.0.1:{port}/compositions/{name}/content/index.html"
            count=round(30*seconds)
            sp.run(["out/frames",os.environ["AUTOMEDIA_CHROMIUM_EXECUTABLE_PATH"],url,
                    "1280","720","jpg",out,*map(str,range(count))],check=True)
            files=[out/f"{n+6}.jpg" for n in range(count)]
            sp.run(["node","command/tests/reference-encode.mjs",out,"1280","720",*files],
                   check=True,env=dict(os.environ,COMPARE_QUALITY=str(quality)))

cases=[('opener',37,302,334),('promo',1,94,317),('kinetic',142,482,472),('beat',1,404,256)]
modes=["ref","node","sw","native"]
labels=["Source JPEG","Current default","Current software","Native software"]
font=ImageFont.load_default(size=18)
sheets=[Image.new("RGB",(4*410+100,4*198+50),"#191919") for _ in range(3)]
for sheet in sheets:
 for k,label in enumerate(labels): ImageDraw.Draw(sheet).text((108+410*k,14),label,font=font)
scratch=tempfile.TemporaryDirectory()
source_dir=Path(scratch.name)
capture(source_dir)
for row,(name,frame,x,y) in enumerate(cases):
 jpg=["-framerate","30","-start_number","6","-i",str(source_dir/name/"%d.jpg"),"-filter_threads","2","-vf",cs]
 for j,mode in enumerate(modes):
  file=root/(mode+"-"+name+".mp4")
  src=jpg if mode=="ref" else ["-i",file]
  if mode=="sw":file=source_dir/name/"software.h264";src=["-framerate","30","-i",file]
  image=decode(src)
  if mode=="ref":source=image
  else:
   print(name,mode,file.stat().st_size,*metrics(image,source),flush=True)
   print('three frames',*metrics(image[frame:frame+3],source[frame:frame+3]),flush=True)
  imgs=sp.check_output([ff,"-loglevel","error","-threads","2",*src,"-ss",str(frame/30),"-an","-frames:v","3","-pix_fmt","rgb24","-f","rawvideo","-"])
  for i,sheet in enumerate(sheets):
   image=Image.frombytes("RGB",(1280,720),imgs[i*1280*720*3:(i+1)*1280*720*3])
   tile=image.crop((x,y,x+134,y+64)).resize((402,192),Image.Resampling.NEAREST)
   sheet.paste(tile,(100+j*410,row*198+50))
   ImageDraw.Draw(sheet).text((10,row*198+115),f"{name}\nf{frame+i}",font=font)
for i,sheet in enumerate(sheets):sheet.save(root/f"gallery-{i}.png")
scratch.cleanup()
