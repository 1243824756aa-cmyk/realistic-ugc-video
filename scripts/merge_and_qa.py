"""
Helper script for realistic-ugc-video skill:
1. --inspect: Extract mid/late keyframes & durations from candidate Muse MP4 segments
              so the agent can visually verify exact chronological order before merging.
2. --merge:   Losslessly concatenate ordered segments (-c copy -movflags +faststart)
              and generate a 5x5 QA contact sheet + mono MP3 audio track for full QA.
"""
import argparse
import os
import subprocess
import sys
import cv2
import imageio_ffmpeg


def inspect_segments(files, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    for i, p in enumerate(files):
        cap = cv2.VideoCapture(p)
        fps = cap.get(cv2.CAP_PROP_FPS)
        n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        dur = n / fps if fps else 0.0
        print(f"[{i}] {os.path.basename(p)} | {w}x{h} | fps={fps:.2f} | frames={n} | dur={dur:.2f}s | bytes={os.path.getsize(p)}")
        for tag, frac in [("mid", 0.45), ("late", 0.85)]:
            cap.set(cv2.CAP_PROP_POS_FRAMES, min(max(0, n - 1), int(n * frac)))
            ret, frame = cap.read()
            if ret:
                out_jpg = os.path.join(out_dir, f"seg{i}_{tag}.jpg")
                cv2.imwrite(out_jpg, frame, [int(cv2.IMWRITE_JPEG_QUALITY), 88])
        cap.release()
    print(f"Inspection frames saved to: {out_dir}")


def merge_and_qa(files, output_mp4, qa_dir):
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    os.makedirs(qa_dir, exist_ok=True)
    os.makedirs(os.path.dirname(os.path.abspath(output_mp4)), exist_ok=True)

    list_file = os.path.join(qa_dir, "concat_list.txt")
    with open(list_file, "w", encoding="utf-8") as f:
        for p in files:
            f.write("file '" + os.path.abspath(p).replace("\\", "/") + "'\n")

    res = subprocess.run(
        [ffmpeg, "-y", "-f", "concat", "-safe", "0", "-i", list_file, "-c", "copy", "-movflags", "+faststart", output_mp4],
        capture_output=True,
        text=True,
    )
    if res.returncode != 0:
        print("FFmpeg concat failed:", res.stderr[-800:], file=sys.stderr)
        sys.exit(res.returncode)

    cap = cv2.VideoCapture(output_mp4)
    fps = cap.get(cv2.CAP_PROP_FPS)
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    cap.release()
    dur = n / fps if fps else 0.0
    print(f"MERGED OK: {output_mp4}")
    print(f"META: {w}x{h}, fps={fps:.2f}, frames={n}, dur={dur:.2f}s, size={os.path.getsize(output_mp4)} bytes")

    qa_sheet = os.path.join(qa_dir, "qa_sheet_5x5.jpg")
    subprocess.run(
        [ffmpeg, "-y", "-i", output_mp4, "-vf", "fps=0.5,scale=270:480,tile=5x5", "-q:v", "3", qa_sheet],
        capture_output=True,
    )
    qa_audio = os.path.join(qa_dir, "qa_audio.mp3")
    subprocess.run(
        [ffmpeg, "-y", "-i", output_mp4, "-vn", "-ac", "1", "-b:a", "64k", qa_audio],
        capture_output=True,
    )
    print(f"QA_SHEET: {qa_sheet} (exists={os.path.exists(qa_sheet)})")
    print(f"QA_AUDIO: {qa_audio} (exists={os.path.exists(qa_audio)})")


def main():
    parser = argparse.ArgumentParser(description="Inspect, losslessly merge, and QA Muse video segments.")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--inspect", action="store_true", help="Inspect segments and dump mid/late frames.")
    mode.add_argument("--merge", action="store_true", help="Merge ordered segments and generate QA sheet + audio.")
    parser.add_argument("--out-dir", required=True, help="Directory for inspection or QA outputs.")
    parser.add_argument("--output", help="Final merged MP4 path (required for --merge).")
    parser.add_argument("files", nargs="+", help="Input MP4 segment paths (ordered for --merge).")
    args = parser.parse_args()

    if args.inspect:
        inspect_segments(args.files, args.out_dir)
    else:
        if not args.output:
            parser.error("--output is required with --merge")
        merge_and_qa(args.files, args.output, args.out_dir)


if __name__ == "__main__":
    main()
