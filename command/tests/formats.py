"""Send the same composition through every export format and compare decodes."""
from examples import *
from PIL import Image,ImageStat,ImageChops
import numpy as np

def pcm(file):
    b=subprocess.check_output([os.environ.get("DECODE_FFMPEG","ffmpeg"),"-v","error","-i",file,"-vn","-ac","2","-ar","48000","-f","f32le","-"])
    return np.frombuffer(b,"<f4").reshape(-1,2)

def rgba(file):
    if file.suffix in [".mp4",".webm"]:
        opts=["-c:v","libvpx-vp9"] if file.suffix==".webm" else []
        b=subprocess.check_output([os.environ.get("DECODE_FFMPEG","ffmpeg"),"-v","error",*opts,"-i",file,"-an","-pix_fmt","rgba","-f","rawvideo","-"])
        return np.frombuffer(b,np.uint8).reshape(-1,180,320,4)
    with Image.open(file) as im:
        frames=[]
        for i in range(im.n_frames):
            im.seek(i)
            frames.append(np.asarray(im.convert("RGBA")))
        return np.stack(frames)

if __name__=="__main__":
    with tempfile.TemporaryDirectory() as td:
        root=Path(td)
        with daemon(False,root/"old") as old,daemon(True,root/"new") as new:
            doc=api(old,"createComposition",example="motion-clock")
            id=doc["id"]
            a=dict(compositionId=id)
            track=api(old,"createMusicBlock",**a)
            api(old,"putTrack",**a,track=dict(track,duration=2))
            api(old,"updateSettings",**a,width=320,height=180,fps=12,durationSeconds=2)
            shutil.copytree(root/"old"/"compositions"/id,root/"new"/"compositions"/id)
            for fmt in ["mp4","wav","mp3","ogg","png","gif","webp","webm"]:
                pair=[]
                for port,label in [(old,"node"),(new,"native")]:
                    if fmt=="png":api(port,"updateSettings",**a,background="transparent")
                    file=root/label
                    opts={"quality":80} if fmt not in ("png","gif","wav") else {}
                    export(port,file,id,fmt,**opts)
                    pair.append(file.with_suffix("."+fmt))
                print(fmt,"bytes",*[p.stat().st_size for p in pair],end=" ")
                if fmt in ["mp4","webm","gif","webp","png"]:
                    x,y=map(rgba,pair)
                    assert x.shape==y.shape,(x.shape,y.shape)
                    diff=x.astype(np.float32)-y
                    assert not np.any(diff[:,:,:,3])
                    assert np.mean(diff**2)**.5 < 1 if fmt in ("mp4","webm") else not np.any(diff)
                    print("frames",len(x),"rmse",round(float(np.mean(diff**2)**.5),2),"alpha max",np.max(abs(diff[:,:,:,3])),end=" ")
                if fmt in ["wav","mp4","webm","mp3","ogg"]:
                    x,y=map(pcm,pair)
                    n=min(len(x),len(y))
                    assert max(abs(96000-len(x)),abs(96000-len(y)))<=7200
                    assert np.mean((x[:n]-y[:n])**2)**.5 < .001
                    print("samples",len(x),len(y),"rmse",round(float(np.mean((x[:n]-y[:n])**2)**.5),6),end=" ")
                print(flush=True)
