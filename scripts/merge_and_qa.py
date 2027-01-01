"""
Helper script for realistic-ugc-video skill:
1. --inspect: Extract mid/late keyframes, durations & loudness (volumedetect) from candidate Muse MP4
              segments so the agent can visually verify exact chronological order & audio balance.
2. --merge:   Losslessly concatenate ordered segments (-c copy -movflags +faststart), optionally
              leveling per-segment audio loudness (--level-audio, keeping video -c:v copy), and
              generate a full-span 5x5 QA contact sheet + mono MP3 audio track for dual QA.
"""
import argparse
import os
import re
import subprocess
import sys
import cv2
import imageio_ffmpeg


def detect_loudness(ffmpeg, path):
    res = subprocess.run([ffmpeg, "-i", path, "-af", "volumedetect", "-f", "null", "-"], capture_output=True, text=True)
    m_mean = re.search(r"mean_volume:\s*([-\d\.]+)\s*dB", res.stderr)
    m_max = re.search(r"max_volume:\s*([-\d\.]+)\s*dB", res.stderr)
    mean_db = float(m_mean.group(1)) if m_mean else None
    max_db = float(m_max.group(1)) if m_max else None
    return mean_db, max_db


def inspect_segments(files, out_dir):
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    os.makedirs(out_dir, exist_ok=True)
    for i, p in enumerate(files):
        cap = cv2.VideoCapture(p)
        fps = cap.get(cv2.CAP_PROP_FPS)
        n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        dur = n / fps if fps else 0.0
        mean_db, max_db = detect_loudness(ffmpeg, p)
        l_str = f"mean={mean_db:.1f}dB max={max_db:.1f}dB" if mean_db is not None else "loudness=?"
        print(f"[{i}] {os.path.basename(p)} | {w}x{h} | fps={fps:.2f} | frames={n} | dur={dur:.2f}s | {l_str} | bytes={os.path.getsize(p)}")
        for tag, frac in [("mid", 0.45), ("late", 0.85)]:
            cap.set(cv2.CAP_PROP_POS_FRAMES, min(max(0, n - 1), int(n * frac)))
            ret, frame = cap.read()
            if ret:
                out_jpg = os.path.join(out_dir, f"seg{i}_{tag}.jpg")
                cv2.imwrite(out_jpg, frame, [int(cv2.IMWRITE_JPEG_QUALITY), 88])
        cap.release()
    print(f"Inspection frames saved to: {out_dir}")


def merge_and_qa(files, output_mp4, qa_dir, level_audio=False, target_db=-16.0):
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    os.makedirs(qa_dir, exist_ok=True)
    os.makedirs(os.path.dirname(os.path.abspath(output_mp4)), exist_ok=True)

    merge_inputs = list(files)
    if level_audio:
        leveled_dir = os.path.join(qa_dir, "leveled_segments")
        os.makedirs(leveled_dir, exist_ok=True)
        merge_inputs = []
        for idx, p in enumerate(files):
            mean_db, _ = detect_loudness(ffmpeg, p)
            gain_db = (target_db - mean_db) if mean_db is not None else 0.0
            gain_db = max(-6.0, min(6.0, gain_db))
            dst = os.path.join(leveled_dir, f"seg_{idx:02d}.mp4")
            af = f"volume={gain_db:+.2f}dB,alimiter=limit=0.93:attack=5:release=50"
            r = subprocess.run(
                [
                    ffmpeg, "-y", "-i", p,
                    "-c:v", "copy",
                    "-af", af, "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
                    "-video_track_timescale", "12288",
                    dst,
                ],
                capture_output=True,
                text=True,
            )
            if r.returncode != 0:
                print(f"Audio leveling failed for {p}:", r.stderr[-800:], file=sys.stderr)
                sys.exit(r.returncode)
            new_mean, new_max = detect_loudness(ffmpeg, dst)
            print(f"LEVELED [{idx}] {os.path.basename(p)}: gain={gain_db:+.2f}dB -> mean={new_mean:.1f}dB max={new_max:.1f}dB")
            merge_inputs.append(dst)

    list_file = os.path.join(qa_dir, "concat_list.txt")
    with open(list_file, "w", encoding="utf-8") as f:
        for p in merge_inputs:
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
    final_mean, final_max = detect_loudness(ffmpeg, output_mp4)
    l_str = f"mean={final_mean:.1f}dB, max={final_max:.1f}dB" if final_mean is not None else "loudness=?"
    print(f"MERGED OK: {output_mp4}")
    print(f"META: {w}x{h}, fps={fps:.2f}, frames={n}, dur={dur:.2f}s, {l_str}, size={os.path.getsize(output_mp4)} bytes")

    sample_fps = 25.0 / max(dur, 1.0)
    qa_sheet = os.path.join(qa_dir, "qa_sheet_5x5.jpg")
    subprocess.run(
        [ffmpeg, "-y", "-i", output_mp4, "-vf", f"fps={sample_fps:.6f},scale=216:384,tile=5x5", "-frames:v", "1", "-q:v", "3", qa_sheet],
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
    mode.add_argument("--inspect", action="store_true", help="Inspect segments and dump mid/late frames + loudness.")
    mode.add_argument("--merge", action="store_true", help="Merge ordered segments and generate full-span QA sheet + audio.")
    parser.add_argument("--out-dir", required=True, help="Directory for inspection or QA outputs.")
    parser.add_argument("--output", help="Final merged MP4 path (required for --merge).")
    parser.add_argument("--level-audio", action="store_true", help="Level per-segment audio loudness while keeping -c:v copy.")
    parser.add_argument("--target-db", type=float, default=-16.0, help="Target mean loudness in dB for --level-audio (default -16.0).")
    parser.add_argument("files", nargs="+", help="Input MP4 segment paths (ordered for --merge).")
    args = parser.parse_args()

    if args.inspect:
        inspect_segments(args.files, args.out_dir)
    else:
        if not args.output:
            parser.error("--output is required with --merge")
        merge_and_qa(args.files, args.output, args.out_dir, level_audio=args.level_audio, target_db=args.target_db)


if __name__ == "__main__":
    main()
