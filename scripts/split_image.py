#!/usr/bin/env python3
"""Split a long/tall image into overlapping segments for accurate OCR.

Usage:
    python split_image.py <image_path> [--segment-height N] [--overlap N] [--output-dir DIR]

The script analyzes the image dimensions and splits it into overlapping
vertical segments optimized for LLM vision model OCR accuracy.
"""

import argparse
import json
import os
import sys
import tempfile
from pathlib import Path
from typing import Optional

try:
    from PIL import Image
except ImportError:
    print("ERROR: Pillow is not installed. Install it with: pip install Pillow", file=sys.stderr)
    sys.exit(1)


def calculate_optimal_segment_height(width: int, height: int) -> int:
    """Calculate optimal segment height based on image dimensions.

    Goals:
    - Keep segments small enough for accurate OCR (around 1000-1500px tall)
    - Adjust based on width (wider images need shorter segments to stay within token limits)
    - Never make segments smaller than 600px (loses context)
    - Never make segments larger than 2000px (loses accuracy)
    """
    # Base height scales inversely with width
    if width <= 500:
        base = 1500
    elif width <= 1000:
        base = 1200
    elif width <= 1500:
        base = 1000
    else:
        base = 800

    # Clamp
    return max(600, min(2000, base))


def split_image(
    image_path: str,
    segment_height: Optional[int] = None,
    overlap: int = 200,
    output_dir: Optional[str] = None,
) -> dict:
    """Split image into overlapping vertical segments.

    Returns metadata dict with segment info.
    """
    img = Image.open(image_path)
    width, height = img.size

    if segment_height is None:
        segment_height = calculate_optimal_segment_height(width, height)

    # If image is short enough, no splitting needed
    if height <= segment_height * 1.3:
        if output_dir is None:
            output_dir = tempfile.mkdtemp(prefix="img_ocr_")
        os.makedirs(output_dir, exist_ok=True)
        out_path = os.path.join(output_dir, "seg_000.png")
        img.save(out_path)
        return {
            "source": str(image_path),
            "width": width,
            "height": height,
            "segment_height": height,
            "overlap": 0,
            "total_segments": 1,
            "output_dir": output_dir,
            "segments": [
                {
                    "index": 0,
                    "y_start": 0,
                    "y_end": height,
                    "path": out_path,
                }
            ],
        }

    step = segment_height - overlap
    if step <= 0:
        raise ValueError(f"Overlap ({overlap}) must be less than segment height ({segment_height})")

    if output_dir is None:
        output_dir = tempfile.mkdtemp(prefix="img_ocr_")
    os.makedirs(output_dir, exist_ok=True)

    segments = []
    y = 0
    i = 0
    while y < height:
        y_end = min(y + segment_height, height)
        crop = img.crop((0, y, width, y_end))
        out_path = os.path.join(output_dir, f"seg_{i:03d}.png")
        crop.save(out_path)
        segments.append(
            {
                "index": i,
                "y_start": y,
                "y_end": y_end,
                "height": y_end - y,
                "path": out_path,
            }
        )
        y += step
        i += 1

    return {
        "source": str(image_path),
        "width": width,
        "height": height,
        "segment_height": segment_height,
        "overlap": overlap,
        "step": step,
        "total_segments": len(segments),
        "output_dir": output_dir,
        "segments": segments,
    }


def main():
    parser = argparse.ArgumentParser(description="Split a long image into overlapping segments for OCR")
    parser.add_argument("image_path", help="Path to the image file")
    parser.add_argument("--segment-height", type=int, default=None, help="Height of each segment in pixels (auto-calculated if omitted)")
    parser.add_argument("--overlap", type=int, default=200, help="Overlap between segments in pixels (default: 200)")
    parser.add_argument("--output-dir", default=None, help="Output directory for segments (auto temp dir if omitted)")
    args = parser.parse_args()

    if not os.path.isfile(args.image_path):
        print(f"ERROR: File not found: {args.image_path}", file=sys.stderr)
        sys.exit(1)

    result = split_image(
        args.image_path,
        segment_height=args.segment_height,
        overlap=args.overlap,
        output_dir=args.output_dir,
    )

    # Print human-readable summary
    print(f"Image: {result['source']}")
    print(f"Dimensions: {result['width']}x{result['height']}")
    print(f"Segment height: {result['segment_height']}px, Overlap: {result['overlap']}px")
    print(f"Total segments: {result['total_segments']}")
    print(f"Output directory: {result['output_dir']}")
    print()
    for seg in result["segments"]:
        print(f"  Segment {seg['index']:3d}: y={seg['y_start']}-{seg['y_end']} -> {seg['path']}")

    # Also print JSON for programmatic use
    print(f"\n---JSON---\n{json.dumps(result)}")


if __name__ == "__main__":
    main()
