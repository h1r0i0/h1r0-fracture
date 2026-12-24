"""Pack the Cycles frames at 10 fps, omitting repeated end poses."""
from pathlib import Path
from PIL import Image

root = Path(__file__).resolve().parents[1]
for name in ('Aurora', 'Vector', 'Ember', 'Viewmodel'):
    frames = root/'Artifacts'/'Frames'/name
    count = 60 if name == 'Viewmodel' else 24
    images = [Image.open(frames/f'{1+i*3:03}.jpeg').convert('RGB') for i in range(count)]
    output = root/'Docs'/f'{name}.webp'
    images[0].save(output, save_all=True, append_images=images[1:], duration=100, loop=0, quality=85)
    with Image.open(output) as preview:
        assert preview.size == images[0].size
        # WebP combines identical poses during holds.
        duration = 0
        for i in range(preview.n_frames):
            preview.seek(i)
            preview.load()
            duration += preview.info["duration"]
        assert duration == count*100
        preview.seek(preview.n_frames-1)
        preview.load()
        print(name, duration, preview.n_frames, output.stat().st_size)
