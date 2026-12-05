"""Convert Microduck uploads: pip install pillow-heif imageio-ffmpeg."""
from pathlib import Path
import subprocess
import sys

import imageio_ffmpeg
import pillow_heif
from PIL import Image, ImageOps

pillow_heif.register_heif_opener()
source = Path(sys.argv[1])
root = Path(__file__).resolve().parents[1]
images = root / 'images/making'
for name in ('building', 'servo'):
    with Image.open(source / (name + '.HEIC')) as original:
        photo = ImageOps.exif_transpose(original).convert('RGB')
        photo.thumbnail((1800, 1800))
        photo.save(images / ('microduck-' + name + '.webp'), quality=88)
        print(name, photo.size)
        photo.thumbnail((800, 800))
        photo.save(images / ('microduck-' + name + '-preview.webp'), quality=82)

ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
clips = (
    (root / 'media/microduck-demo.mp4', '0', 6.2, '1080:1440:0:0'),
    (source / 'VID_20261101_150753.mp4', '2.7', 5, '900:1200:120:144'),
    (source / 'VID_20261101_145335.mp4', '54.8', 4.9, '810:1080:240:144'),
)
inputs = []
filters = []
fade_duration = 0.3
for index, (filename, start, duration, crop) in enumerate(clips):
    inputs.extend(['-ss', start, '-t', str(duration), '-i', str(filename)])
    filters.append(
        f'[{index}:v]crop={crop},scale=720:960,setsar=1,fps=30,format=yuv420p,'
        f'setpts=PTS-STARTPTS,fade=t=in:d={fade_duration},'
        f'fade=t=out:st={duration - fade_duration:.3f}:d={fade_duration}[clip{index}]'
    )
joined = ''.join(f'[clip{index}]' for index in range(len(clips)))
filters.append(f'{joined}concat=n={len(clips)}:v=1:a=0[demo]')
video = root / 'media/microduck-montage.mp4'
subprocess.run([ffmpeg, '-y', '-hide_banner', '-loglevel', 'error', *inputs,
    '-filter_complex', ';'.join(filters), '-map', '[demo]', '-an',
    '-c:v', 'libx264', '-crf', '23', '-preset', 'medium',
    '-map_metadata', '-1', '-map_chapters', '-1', '-movflags', '+faststart', str(video)], check=True)
subprocess.run([ffmpeg, '-y', '-hide_banner', '-loglevel', 'error',
    '-ss', '0.6', '-i', str(video), '-frames:v', '1', '-vf', 'scale=600:800',
    str(images / 'microduck-montage-preview.webp')], check=True)
