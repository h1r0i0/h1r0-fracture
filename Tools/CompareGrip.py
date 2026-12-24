"""Compare the archived V4 pose with the same camera and frame after regeneration."""
from pathlib import Path
from PIL import Image, ImageDraw

docs=Path(__file__).resolve().parents[1]/'Docs'
sheet=Image.new('RGB',(2008,752),'#10151f')
draw=ImageDraw.Draw(sheet)
for x,name,title in [(0,'AuroraBefore','V4   /   1b994c4'),(1008,'Aurora37','V5   /   corrected mesh')]:
    with Image.open(docs/(name+'.jpeg')) as frame:
        assert frame.size==(1000,700)
        sheet.paste(frame,(x,52))
    draw.text((x+20,10),title,fill='#dce5f8',font_size=24)
sheet.save(docs/'AuroraCompare.jpeg',quality=95)
