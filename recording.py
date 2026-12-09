"""Native frame capture, independent of desktop scaling and input polling."""
from pathlib import Path
from avi_capture import rgb_to_bgr

def next_recording_path(folder=None):
    folder=Path(folder) if folder is not None else Path(__file__).resolve().parent/'recordings'
    folder.mkdir(parents=True,exist_ok=True)
    n=1
    while (folder/f'stargate_{n:04d}.avi').exists():n+=1
    return folder/f'stargate_{n:04d}.avi'

def record_frame(capture,rgb):
    row=capture.w*3
    bottom=b''.join(rgb[y*row:(y+1)*row] for y in reversed(range(capture.h)))
    return capture.frame(rgb_to_bgr(bottom))
