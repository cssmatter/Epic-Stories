"""Compose 100 finished quote images from generated original artwork and app lessons."""
import json, re
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
ART = ROOT / 'assets/bible-instagram/art'
OUT = ROOT / 'assets/bible-instagram/posts'
DATA = ROOT / 'data/bible-instagram'
SERIF = 'C:/Windows/Fonts/georgia.ttf' if __import__('os').name == 'nt' else '/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf'
SIZE = (1080, 1350)

def wrap(draw, text, font, max_width):
    words, rows, row = text.split(), [], ''
    for word in words:
        candidate = (row + ' ' + word).strip()
        if row and draw.textlength(candidate, font=font) > max_width:
            rows.append(row); row = word
        else: row = candidate
    if row: rows.append(row)
    return rows

def build():
    OUT.mkdir(parents=True, exist_ok=True); DATA.mkdir(parents=True, exist_ok=True)
    lessons = json.loads((ROOT/'data/bible-year/calendar.json').read_text(encoding='utf-8'))
    manifest = []
    for i, lesson in enumerate(lessons[:100], 1):
        quote = lesson['short'][2]['text'].replace('\\n', ' ').strip()
        quote = re.sub(r'\s+', ' ', quote).replace('’', "'")
        if i == 1: quote = 'God is still growing good things in you.'
        if i == 93: quote = 'His love reaches you right where you are.'
        source = f"A reflection on {lesson['scripture']}"
        base = Image.open(ART/f'{((i-1)%10)+1:02}.png').convert('RGB')
        ratio = max(SIZE[0]/base.width, SIZE[1]/base.height)
        base = base.resize((round(base.width*ratio), round(base.height*ratio)), Image.Resampling.LANCZOS)
        offset = ((base.width-SIZE[0])//2, (base.height-SIZE[1])//2)
        im = base.crop((offset[0],offset[1],offset[0]+SIZE[0],offset[1]+SIZE[1]))
        # Keep the words legible over both luminous and dark art without hiding the illustration.
        sample = im.crop((100,100,980,480)).convert('L')
        light = sum(sample.resize((20,20)).getdata())/400 > 125
        ink = '#35281f' if light else '#fff8ec'
        overlay = Image.new('RGBA', SIZE, (0,0,0,0)); od = ImageDraw.Draw(overlay)
        if not light: od.rounded_rectangle((65,95,1015,475),radius=22,fill=(8,9,12,155))
        else: od.rounded_rectangle((65,95,1015,475),radius=22,fill=(255,247,232,126))
        im = Image.alpha_composite(im.convert('RGBA'),overlay)
        draw = ImageDraw.Draw(im)
        size = 57
        while True:
            font = ImageFont.truetype(SERIF,size)
            lines = wrap(draw,quote,font,850)
            if len(lines)<=4 and len(lines)*size*1.34<=260: break
            size -= 2
            if size<37: break
        line_height=round(size*1.33); top=170-(len(lines)-2)*line_height//2
        for j,line in enumerate(lines):
            box=draw.textbbox((0,0),line,font=font)
            draw.text(((1080-(box[2]-box[0]))/2,top+j*line_height),line,font=font,fill=ink)
        detail = ImageFont.truetype(SERIF,25)
        y=top+len(lines)*line_height+18
        draw.line((440,y,482,y),fill=ink,width=2);draw.ellipse((534,y-4,546,y+8),fill=ink);draw.line((598,y,640,y),fill=ink,width=2)
        draw.text((540,y+30),source,font=detail,fill=ink,anchor='mt')
        result=OUT/f'{i:03}.jpg';im.convert('RGB').save(result,quality=86,optimize=True)
        tags=['BibleStudy','ChristianEncouragement','FaithInJesus',lesson['book'].replace('-','').title()+'BibleStudy','52WeekBibleStudy']
        caption=f"{quote}\n\nRead {lesson['scripture']} in the 52-Week Bible Study app. Find the download links in our bio.\n\n"+' '.join('#'+t for t in tags)
        manifest.append({'id':i,'file':result.name,'quote':quote,'scripture':lesson['scripture'],'caption':caption,'source_episode':lesson['id'],'art':f'{((i-1)%10)+1:02}.png'})
    (DATA/'manifest.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False),encoding='utf-8')
    assert len({x['quote'] for x in manifest})==100
    print('Created',len(manifest),'finished quote images')

if __name__=='__main__':build()
