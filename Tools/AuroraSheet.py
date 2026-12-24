"""Pack only the latest Aurora inspection frames from InspectMotion.py."""
from pathlib import Path
from PIL import Image, ImageDraw

root = Path(__file__).resolve().parents[1]
frames = root/'Artifacts/Frames/Aurora'
images = [Image.open(frames/f'{i:03}.jpeg').convert('RGB') for i in range(1,73,3)]
sheet = Image.new('RGB',(1232,968),'#10151f')
draw = ImageDraw.Draw(sheet)
for j,i in enumerate(range(0,24,3)):
    x,y = 8+(j%3)*408,8+(j//3)*320
    sheet.paste(images[i],(x,y))
    draw.text((x+8,y+287),f'AURORA    /    {i/10:.1f} s',fill='#c6cde1',font_size=16)
sheet.paste(images[-1],(824,648))
draw.text((832,935),'AURORA    /    2.3 s',fill='#c6cde1',font_size=16)
sheet.save(root/'Docs/AuroraSheet.jpeg',quality=94)
out = root/'Docs/Aurora.webp'
images[0].save(out,save_all=True,append_images=images[1:],duration=100,loop=0,quality=85)
with Image.open(out) as clip:
    assert clip.n_frames == 24
    clip.seek(23)
    clip.load()
