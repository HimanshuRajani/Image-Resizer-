import os
from pathlib import Path
import argparse
from PIL import Image

SUPPORTED_EXTS = {'.jpg', '.jpeg', '.png', '.bmp', '.gif', '.tiff', '.webp'}

FORMAT_MAP = {
    'JPG': 'JPEG',
    'JPEG': 'JPEG',
    'PNG': 'PNG',
    'WEBP': 'WEBP',
    'BMP': 'BMP',
    'GIF': 'GIF',
    'TIFF': 'TIFF'
}

def normalize_format(fmt_str):
    if not fmt_str:
        return None
    k = fmt_str.strip().upper()
    print("k - ",k)
    # accept 'jpg' too
    if k == 'JPG':
        k = 'JPEG'
    return FORMAT_MAP.get(k, None)

def output_ext_from_format(format_name):
    mapping = {'JPEG':'jpg','PNG':'png','WEBP':'webp','BMP':'bmp','GIF':'gif','TIFF':'tiff'}
    print("format name -",format_name)
    return mapping.get(format_name, format_name.lower())

def is_image_file(p: Path):
    return p.suffix.lower() in SUPPORTED_EXTS


def resize_one(in_path: Path, out_path: Path, target_size, keep_aspect=True, target_format=None, quality=85):
    try:
        with Image.open(in_path) as img:
            original_mode = img.mode
            # target_size is (width,height) or None
            if target_size:
                if keep_aspect:
                    img.thumbnail(target_size, Image.LANCZOS)
                else:
                    img = img.resize(target_size, Image.LANCZOS)

            save_kwargs = {}
            fmt = target_format or img.format
            if fmt is None:
                # fallback to extension
                fmt = in_path.suffix.replace('.', '').upper()

            fmt = fmt.upper()
            # Convert mode for JPEG
            if fmt in ('JPEG', 'JPG') and img.mode in ('RGBA', 'LA', 'P'):
                img = img.convert('RGB')

            out_ext = output_ext_from_format(fmt)
            out_file = out_path / (in_path.stem + '.' + out_ext)

            if fmt == 'JPEG':
                save_kwargs['quality'] = quality
                save_kwargs['optimize'] = True
            elif fmt == 'PNG':
                save_kwargs['optimize'] = True

            img.save(out_file, fmt, **save_kwargs)
            return True, None
    except Exception as e:
        return False, str(e)

def batch_resize(input_dir: Path, output_dir: Path, width, height, keep_aspect, target_format, recursive, quality, dry_run):
    target_size = None
    if width or height:
        # If one is None, use a large number to let thumbnail maintain ratio
        w = width or 10_000
        h = height or 10_000
        target_size = (w, h)

    if not output_dir.exists():
        if not dry_run:
            output_dir.mkdir(parents=True, exist_ok=True)

    files_processed = 0
    errors = []

    if recursive:
        walker = input_dir.rglob('*')
    else:
        walker = input_dir.iterdir()

    for p in walker:
        if p.is_file() and is_image_file(p):
            rel_subpath = p.relative_to(input_dir).parent
            out_subdir = output_dir / rel_subpath
            if not dry_run:
                out_subdir.mkdir(parents=True, exist_ok=True)

            ok, err = resize_one(
                p,
                out_subdir,
                target_size,
                keep_aspect=keep_aspect,
                target_format=target_format,
                quality=quality
            )
            files_processed += 1
            if not ok:
                errors.append((str(p), err))
            else:
                print(f"[OK] {p} -> {out_subdir / (p.stem + '.' + (output_ext_from_format(target_format) if target_format else p.suffix.lstrip('.')))}")

    return files_processed, errors

def parse_args():
    p = argparse.ArgumentParser(description="Batch image resizer & converter")
    p.add_argument('-i','--input', required=True, help='Input folder containing images')
    p.add_argument('-o','--output', required=True, help='Output folder for resized images')
    p.add_argument('--width', type=int, help='Target width (pixels). Use with --height or alone with --keep-aspect')
    p.add_argument('--height', type=int, help='Target height (pixels)')
    p.add_argument('--keep-aspect', action='store_true', default=True, help='Preserve aspect ratio (default: True)')
    p.add_argument('--no-keep-aspect', dest='keep_aspect', action='store_false', help='Do not preserve aspect ratio')
    p.add_argument('--format', help='Convert images to format (jpg, png, webp, etc.)')
    p.add_argument('-r','--recursive', action='store_true', help='Process directories recursively')
    p.add_argument('--quality', type=int, default=85, help='Quality for JPEG (1-100). Default 85')
    p.add_argument('--dry-run', action='store_true', help='List what would be done without writing files')
    return p.parse_args()

def main():
    args = parse_args()
    inp = Path(args.input)
    out = Path(args.output)
    if not inp.exists() or not inp.is_dir():
        print("Input folder doesn't exist or is not a directory:", inp)
        return

    tformat = normalize_format(args.format) if args.format else None
    processed, errors = batch_resize(
        inp, out,
        width=args.width,
        height=args.height,
        keep_aspect=args.keep_aspect,
        target_format=tformat,
        recursive=args.recursive,
        quality=args.quality,
        dry_run=args.dry_run
    )

    print(f"\nProcessed {processed} file(s).")
    if errors:
        print(f"{len(errors)} error(s):")
        for f, e in errors:
            print(" -", f, "=>", e)

if __name__ == "__main__":
    main()