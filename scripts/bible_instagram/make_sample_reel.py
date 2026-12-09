"""Create a portrait proof reel from generated quote art and real store QR codes."""
import asyncio, io, subprocess
from pathlib import Path
import edge_tts, qrcode
from PIL import Image, ImageDraw, ImageFont

ROOT=Path(__file__).resolve().parents[2]
ART=ROOT/'assets/bible-instagram/generated-v2/004.png'
OUT=ROOT/'output/bible-instagram-v2';OUT.mkdir(parents=True,exist_ok=True)
LINKS={'iOS':'https://apps.apple.com/app/id6770936148','Android':'https://play.google.com/store/apps/details?id=com.cssmatter.biblestudylibrary'}

def run(*args):subprocess.run(['ffmpeg','-y','-hide_banner','-loglevel','error',*map(str,args)],check=True)

async def main():
    w,h=1080,1350
    im=Image.new('RGB',(w,h),'#f5ecdc');d=ImageDraw.Draw(im)
    font=ImageFont.truetype('C:/Windows/Fonts/georgia.ttf',55)
    small=ImageFont.truetype('C:/Windows/Fonts/georgia.ttf',32)
    d.text((w/2,145),'Continue your Bible study',font=font,fill='#3b302a',anchor='mm')
    d.text((w/2,230),'Scan the code for your phone',font=small,fill='#5a4d41',anchor='mm')
    icon=Image.open(ROOT/'assets/bible-year/app.png').convert('RGBA').resize((160,160))
    im.paste(icon,(460,325),icon)
    for index,(name,url) in enumerate(LINKS.items()):
        qr=qrcode.QRCode(border=4,box_size=11,error_correction=qrcode.constants.ERROR_CORRECT_H);qr.add_data(url);qr.make(fit=True)
        code=qr.make_image(fill_color='#292b27',back_color='white').convert('RGB').resize((400,400),Image.Resampling.NEAREST)
        x=90+index*500;im.paste(code,(x,605));d.text((x+200,1070),name,font=small,fill='#3b302a',anchor='mm')
    im.save(OUT/'cta.png')
    await edge_tts.Communicate('Even in deep water, Christ is near. Continue your journey in the 52 Week Bible Study app. Scan the code for iPhone or Android.','en-US-GuyNeural').save(str(OUT/'voice.mp3'))
    run('-loop','1','-framerate','30','-t','8','-i',ART,'-vf','scale=1080:1350,format=yuv420p','-an','-c:v','libx264','-preset','fast','-crf','19',OUT/'art.mp4')
    run('-loop','1','-framerate','30','-t','5','-i',OUT/'cta.png','-vf','format=yuv420p','-an','-c:v','libx264','-preset','fast','-crf','19',OUT/'cta.mp4')
    (OUT/'parts.txt').write_text("file 'art.mp4'\nfile 'cta.mp4'\n")
    run('-f','concat','-safe','0','-i',OUT/'parts.txt','-i',OUT/'voice.mp3','-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-b:a','160k','-af','apad','-t','13','-movflags','+faststart',OUT/'sample-reel.mp4')
    print(OUT/'sample-reel.mp4')
if __name__=='__main__':asyncio.run(main())
