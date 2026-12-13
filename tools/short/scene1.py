import cv2, numpy as np, subprocess, os, sys
from PIL import Image, ImageDraw, ImageFont
W,H,N=1080,1920,90
src=cv2.imread('in/gate.png'); sh,sw=src.shape[:2]
F='/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc'; FB='/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
ov=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(ov)
def text(y,s,size,fill,font=F,stroke=6):
    f=ImageFont.truetype(font,size,index=0); w=d.textlength(s,font=f)
    d.text(((W-w)/2,y),s,font=f,fill=fill,stroke_width=stroke,stroke_fill=(16,28,22,255))
text(250,'阪神ジュベナイルFを',92,(255,255,255,255))
text(380,'AIに走らせたら',118,(255,233,168,255))
f=ImageFont.truetype(FB,34,index=0); s='AIが作った画像です・実際のレースではありません'; w=d.textlength(s,font=f)
d.rounded_rectangle(((W-w)/2-24,1770,(W+w)/2+24,1838),18,fill=(16,28,22,215)); d.text(((W-w)/2,1779),s,font=f,fill=(255,255,255,255))
ova=np.array(ov); a=ova[:,:,3:4].astype(np.uint16); rgb=ova[:,:,2::-1].astype(np.uint16)
ys=np.where(a[:,:,0].any(axis=1))[0]; bands=[(250,560),(1760,1850)]
def frame(i):
    t=i/(N-1); z=(1080/1440)*(1.0+0.13*t)          # ゆっくり寄る
    cx,cy=sw/2+25, 1560-40*t
    M=np.float32([[z,0,W/2-cx*z],[0,z,H*0.56-cy*z]])
    fr=cv2.warpAffine(src,M,(W,H),flags=cv2.INTER_AREA if z<1 else cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    for y0,y1 in bands:
        r=fr[y0:y1].astype(np.uint16); aa=a[y0:y1]
        fr[y0:y1]=((r*(255-aa)+rgb[y0:y1]*aa)//255).astype(np.uint8)
    return fr
if sys.argv[1]=='--stills':
    cv2.imwrite('s1_0.jpg',frame(0),[cv2.IMWRITE_JPEG_QUALITY,85]); cv2.imwrite('s1_89.jpg',frame(89),[cv2.IMWRITE_JPEG_QUALITY,85])
else:
    out=sys.argv[1]; tmp=out[:-4]+'.part.mp4'
    ff=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-framerate','30','-i','-','-c:v','libx264','-crf','18','-preset','veryfast','-pix_fmt','yuv420p','-r','30',tmp],stdin=subprocess.PIPE)
    for i in range(N): ff.stdin.write(frame(i).tobytes())
    ff.stdin.close()
    if ff.wait()==0: os.replace(tmp,out)
