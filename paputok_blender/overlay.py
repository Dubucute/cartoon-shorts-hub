# Caption/pill overlay + contact sheet for paputok Blender frames (own style)
import os, sys, glob
from PIL import Image, ImageDraw, ImageFont

CAPTIONS = [
 (0.0,4.8,"Kapag sumabog ang paputok sa Bagong Taon,\nparang may nagpinta sa langit.",None),
 (4.8,11.0,"Pero hindi pintura ang laman niyan —\nmaliliit na bolang may metal salt\nang lumilipad palabas.",None),
 (11.0,14.4,"Ganito yan — umaakyat ang shell,\nmay fuse na nasusunog.",("SLOW-MO: PAANO PUMUTOK",(120,60,200))),
 (14.4,17.6,"Sumasabog ang casing —\ntumatalsik ang pellets palabas.",("SLOW-MO: CASING + BURST CHARGE",(120,60,200))),
 (17.6,22.0,"Bawat pellet, nasusunog at umiilaw —\nyan ang kulay na nakikita mo.",("SLOW-MO: PELLETS = METAL SALT",(120,60,200))),
 (22.0,25.35,"Kaya pag nasunog ang strontium,\npula ang liwanag.",("STRONTIUM = PULA",(220,40,35))),
 (25.35,26.85,"Barium, berde.",("BARIUM = BERDE",(25,180,70))),
 (26.85,28.15,"Sodium, dilaw.",("SODIUM = DILAW",(235,175,20))),
 (28.15,34.1,"Copper, asul — pinakamahirap gawin,\nkasi nawawala ang asul\npag sobrang init.",("COPPER = ASUL",(45,110,240))),
 (34.1,37.2,"Yan ang tinatawag na metal salts.",("METAL SALTS",(150,80,220))),
 (37.2,43.7,"Sa susunod na fireworks, bawat kulay\nna makita mo, may pangalan\nang metal na nasusunog.",None),
 (43.7,48.2,"Manood lang mula sa malayo —\nhuwag hahawakan ang paputok\nna hindi sumabog.",("SAFETY MUNA",(240,120,30))),
 (48.2,56.0,"At ganyan kung paano nagkukulay\nang langit tuwing Bagong Taon.\nTandaan mo:",None),
]
def font(size):
    for p in ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
              "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"]:
        if os.path.exists(p): return ImageFont.truetype(p,size)
    return ImageFont.load_default()

def overlay(path, t):
    img = Image.open(path).convert("RGB"); W,H = img.size
    cap = next((c for c in CAPTIONS if c[0] <= t < c[1]), None)
    d = ImageDraw.Draw(img, "RGBA")
    # watermark
    f = font(max(13,W//34)); txt="@kwentonijeng"
    tw = d.textlength(txt,font=f)
    d.rounded_rectangle([W-tw-26,14,W-12,14+f.size+14],radius=10,fill=(8,10,28,150))
    d.text((W-tw-19,21),txt,font=f,fill=(255,220,130,255))
    if cap:
        _,_,text,pill = cap
        if pill:
            label,col = pill; pf=font(max(17,W//24))
            pw=d.textlength(label,font=pf)+44; ph=pf.size+26; x=(W-pw)/2; y=H*0.085
            d.rounded_rectangle([x,y,x+pw,y+ph],radius=ph/2,fill=(*col,235),outline=(255,255,255,255),width=3)
            d.text((W/2,y+ph/2),label,font=pf,fill=(255,255,255),anchor="mm")
        lines=text.split("\n")
        size=max(15,W//21)
        while size>11:
            cf=font(size)
            if max(d.textlength(l,font=cf) for l in lines)+52 <= W-20: break
            size-=2
        lh=cf.size+9; bh=lh*len(lines)+30
        bw=max(d.textlength(l,font=cf) for l in lines)+52
        x=(W-bw)/2; y=H*0.80-bh/2
        d.rounded_rectangle([x,y,x+bw,y+bh],radius=20,fill=(10,12,34,205),outline=(255,205,90,255),width=3)
        for i,l in enumerate(lines):
            d.text((W/2,y+15+lh*i+lh/2),l,font=cf,fill=(255,248,230),anchor="mm")
    img.save(path.replace(".png",".jpg"),quality=90)
    return path.replace(".png",".jpg")

def contact_sheet(jpgs, out, cols=4):
    imgs=[Image.open(p) for p in jpgs]
    w,h=imgs[0].size; tw=360; th=int(h*tw/w)
    rows=(len(imgs)+cols-1)//cols
    sheet=Image.new("RGB",(cols*tw,rows*(th+26)),(16,16,24))
    d=ImageDraw.Draw(sheet); f=font(19)
    for i,(im,p) in enumerate(zip(imgs,jpgs)):
        x=(i%cols)*tw; y=(i//cols)*(th+26)
        sheet.paste(im.resize((tw,th)),(x,y+26))
        d.text((x+8,y+4),os.path.basename(p),font=f,fill=(255,220,130))
    sheet.save(out,quality=88); return out

if __name__=="__main__":
    folder=sys.argv[1]
    jpgs=[]
    for p in sorted(glob.glob(os.path.join(folder,"frame_*.png"))):
        t=float(os.path.basename(p)[6:-4])
        jpgs.append(overlay(p,t)); print("overlay",p)
    if jpgs:
        print("sheet",contact_sheet(jpgs,os.path.join(folder,"contact_sheet.jpg")))
