"""Invisible DCT watermark for images. Requires Pillow and NumPy."""
import argparse
import zlib
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

LABEL = b"Microtronic.Biz"
PAYLOAD = LABEL + zlib.crc32(LABEL).to_bytes(4, "big")
BIT_COUNT = len(PAYLOAD) * 8
# Orthonormal 8-point DCT matrix.
x = np.arange(8)
D = np.cos(np.pi * (2 * x[None, :] + 1) * x[:, None] / 16) * np.sqrt(2 / 8)
D[0] /= np.sqrt(2)


def blocks_from(y):
    h, w = y.shape
    return y.reshape(h // 8, 8, w // 8, 8).transpose(0, 2, 1, 3).reshape(-1, 8, 8)


def image_from(blocks, h, w):
    return blocks.reshape(h // 8, w // 8, 8, 8).transpose(0, 2, 1, 3).reshape(h, w)


def prepare(path):
    with Image.open(path) as source:
        im = ImageOps.exif_transpose(source)
        alpha = im.convert("RGBA").getchannel("A") if "A" in im.getbands() or "transparency" in im.info else None
        ycc = np.array(im.convert("RGB").convert("YCbCr"), dtype=np.float64)
    h, w = ycc.shape[:2]
    bh, bw = h // 8 * 8, w // 8 * 8
    count = (bh // 8) * (bw // 8)
    if count < BIT_COUNT:
        raise ValueError("Image too small. At least 152 complete 8×8 blocks are required.")
    order = np.random.default_rng(2026).permutation(count)
    return ycc, alpha, bh, bw, order


def embed(src, dst, strength):
    ycc, alpha, h, w, order = prepare(src)
    bits = np.unpackbits(np.frombuffer(PAYLOAD, dtype=np.uint8))
    assigned = np.resize(bits, len(order)).astype(np.float64)
    blocks = blocks_from(ycc[:h, :w, 0])
    coeff = D @ blocks @ D.T
    # Encode each bit in the relative magnitude of two mid-frequency coefficients.
    a = coeff[order, 2, 3].copy()
    b = coeff[order, 3, 2].copy()
    delta = np.abs(a) - np.abs(b)
    target = np.where(assigned > 0, strength, -strength)
    change = np.where(assigned > 0, np.maximum(target - delta, 0), np.minimum(target - delta, 0))
    coeff[order, 2, 3] = np.where(a < 0, -1, 1) * np.maximum(0, np.abs(a) + change / 2)
    coeff[order, 3, 2] = np.where(b < 0, -1, 1) * np.maximum(0, np.abs(b) - change / 2)
    restored = D.T @ coeff @ D
    ycc[:h, :w, 0] = image_from(restored, h, w)
    out = Image.fromarray(np.clip(np.rint(ycc), 0, 255).astype(np.uint8), "YCbCr").convert("RGB")
    suffix = Path(dst).suffix.lower()
    if suffix in (".jpg", ".jpeg"):
        out.save(dst, quality=95, subsampling=0)
    elif suffix == ".png":
        if alpha is not None:
            out.putalpha(alpha)
        out.save(dst)
    else:
        raise ValueError("Output must be .png, .jpg or .jpeg")


def verify(src):
    ycc, _, h, w, order = prepare(src)
    coeff = D @ blocks_from(ycc[:h, :w, 0]) @ D.T
    delta = np.abs(coeff[order, 2, 3]) - np.abs(coeff[order, 3, 2])
    votes = np.zeros(BIT_COUNT)
    np.add.at(votes, np.arange(len(order)) % BIT_COUNT, delta)
    decoded = np.packbits((votes > 0).astype(np.uint8)).tobytes()
    message, checksum = decoded[:-4], decoded[-4:]
    valid = zlib.crc32(message).to_bytes(4, "big") == checksum
    return valid and message == LABEL


def main():
    parser = argparse.ArgumentParser(description="Embed or verify a Microtronic.Biz watermark.")
    sub = parser.add_subparsers(dest="command", required=True)
    enc = sub.add_parser("embed")
    enc.add_argument("source")
    enc.add_argument("output")
    enc.add_argument("--strength", type=float, default=32, help="Coefficient margin (default 32)")
    dec = sub.add_parser("verify")
    dec.add_argument("image")
    args = parser.parse_args()
    try:
        if args.command == "embed":
            if args.strength <= 0:
                parser.error("strength must be positive")
            if Path(args.source).resolve() == Path(args.output).resolve():
                parser.error("Use a different output path to preserve the original.")
            embed(args.source, args.output, args.strength)
            print(f"Saved: {args.output}")
        else:
            found = verify(args.image)
            print("Detected: Microtronic.Biz" if found else "Watermark not verified")
            raise SystemExit(0 if found else 1)
    except (ValueError, OSError) as exc:
        parser.exit(2, f"Error: {exc}\n")


if __name__ == "__main__":
    main()
