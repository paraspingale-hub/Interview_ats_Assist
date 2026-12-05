"""Build a silent, captioned backup from real application screenshots.

Requires ffmpeg on PATH. This is an edited still-screen walkthrough, not a
continuous recording of model requests. Source images live in docs/screenshots.
"""
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SCENES = [
    ('01-home.jpg', 'SmartHire: a human-guided learning project.\nEdited app screenshots; this is not a live session.'),
    ('02-purpose.jpg', 'Two journeys share one Python and Streamlit application:\nresume keyword scoring and a 15-question interview.'),
    ('03-resume-tour.jpg', 'The resume pipeline reads PDF text, splits words,\nand applies the selected JSON keyword weights.'),
    ('ats-desktop.jpg', 'The fictional PDF produces 151 words.\nShow how it works exposes the real processing steps.'),
    ('04-ai-tour.jpg', 'The responsive tour also works on narrow screens.\nDomain and difficulty become a prompt for 15 questions.'),
    ('05-workers-tour.jpg', 'Each submitted answer becomes a future.\nTwo workers evaluate while the interview advances.'),
    ('06-source.jpg', 'Source expanders read the current Python functions.\nExplain the request and provider fallback directly.'),
    ('07-recorded-report.jpg', 'This saved example contains 15 real Ollama evaluations.\nReports collect results in question order and can be downloaded.'),
]
SECONDS = 9


def timestamp(seconds):
    return f'{seconds // 3600:02}:{seconds // 60 % 60:02}:{seconds % 60:02},000'


def main():
    ffmpeg = shutil.which('ffmpeg')
    if not ffmpeg:
        raise SystemExit('Install ffmpeg to rebuild the optional backup video.')
    subtitles = ROOT / 'demo/walkthrough.srt'
    subtitles.write_text('\n'.join(
        f'{i + 1}\n{timestamp(i * SECONDS)} --> {timestamp((i + 1) * SECONDS)}\n{caption}\n'
        for i, (_, caption) in enumerate(SCENES)
    ))
    with tempfile.TemporaryDirectory(prefix='smarthire-video-') as tmp:
        work = Path(tmp)
        for i, (filename, _) in enumerate(SCENES):
            subprocess.run([
                ffmpeg, '-hide_banner', '-loglevel', 'error', '-y', '-loop', '1',
                '-i', str(ROOT / 'docs/screenshots' / filename), '-t', str(SECONDS),
                '-vf', 'scale=1366:900:force_original_aspect_ratio=decrease,pad=1366:900:(ow-iw)/2:(oh-ih)/2,setsar=1',
                '-r', '10', '-c:v', 'libx264', '-preset', 'fast', '-crf', '20',
                '-pix_fmt', 'yuv420p', str(work / f'{i}.mp4'),
            ], check=True)
        playlist = work / 'concat.txt'
        playlist.write_text(''.join(f"file '{i}.mp4'\n" for i in range(len(SCENES))))
        subprocess.run([
            ffmpeg, '-hide_banner', '-loglevel', 'error', '-y', '-f', 'concat',
            '-safe', '0', '-i', str(playlist), '-i', str(subtitles),
            '-map', '0:v', '-map', '1:s', '-c:v', 'copy', '-c:s', 'mov_text',
            '-metadata:s:s:0', 'language=eng', '-disposition:s:0', 'default',
            '-metadata', 'title=SmartHire - edited screen walkthrough',
            '-movflags', '+faststart', str(ROOT / 'demo/walkthrough.mp4'),
        ], check=True)
    print(f'Created demo/walkthrough.mp4 ({len(SCENES) * SECONDS} seconds, silent, optional captions).')


if __name__ == '__main__':
    main()
