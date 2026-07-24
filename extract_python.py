#!/usr/bin/env python3
"""ipynb(Jupyter/Colab 노트북)에서 Python 코드만 추출하는 프로그램.

code 셀의 소스만 뽑아내며, markdown 셀·셀 출력·실행결과는 무시한다.
Colab/Jupyter의 셸 매직(!, %) 라인은 옵션으로 주석 처리하거나 제거할 수 있다.

사용 예::

    # 노트북 하나를 .py 로 추출 (같은 이름의 .py 생성)
    python extract_python.py notebook.ipynb

    # 출력 파일 지정
    python extract_python.py notebook.ipynb -o out.py

    # 표준출력으로
    python extract_python.py notebook.ipynb --stdout

    # 여러 파일 / 폴더 한 번에
    python extract_python.py *.ipynb
    python extract_python.py ./notebooks -o ./scripts
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def _cell_to_source(cell: dict) -> str:
    """노트북 셀의 source(문자열 또는 문자열 리스트)를 하나의 문자열로 합친다."""
    source = cell.get("source", "")
    if isinstance(source, list):
        return "".join(source)
    return source or ""


def _handle_magic_lines(code: str, magic: str) -> str:
    """셸 명령(!)·매직(%) 라인을 처리한다.

    magic:
        keep    - 그대로 둔다 (기본, 유효한 파이썬이 아닐 수 있음)
        comment - 앞에 '# '를 붙여 주석 처리한다
        strip   - 해당 라인을 제거한다
    """
    if magic == "keep":
        return code

    kept_lines: list[str] = []
    for line in code.splitlines():
        stripped = line.lstrip()
        is_magic = stripped.startswith("!") or stripped.startswith("%")
        if is_magic:
            if magic == "comment":
                indent = line[: len(line) - len(stripped)]
                kept_lines.append(f"{indent}# {stripped}")
            # magic == "strip" 이면 라인을 건너뛴다
        else:
            kept_lines.append(line)
    return "\n".join(kept_lines)


def extract_python(notebook: dict, magic: str = "comment", add_headers: bool = True) -> str:
    """노트북 딕셔너리에서 python code 셀을 추출해 하나의 소스로 반환한다."""
    blocks: list[str] = []
    code_index = 0

    for cell in notebook.get("cells", []):
        if cell.get("cell_type") != "code":
            continue

        source = _cell_to_source(cell).rstrip("\n")
        if not source.strip():
            continue

        source = _handle_magic_lines(source, magic)
        if not source.strip():
            continue

        code_index += 1
        if add_headers:
            blocks.append(f"# %% [code] cell {code_index}\n{source}")
        else:
            blocks.append(source)

    return "\n\n\n".join(blocks) + ("\n" if blocks else "")


def _is_python_notebook(notebook: dict) -> bool:
    """노트북의 커널/언어가 파이썬인지 확인한다(정보가 없으면 True로 간주)."""
    meta = notebook.get("metadata", {})
    lang = (
        meta.get("kernelspec", {}).get("language")
        or meta.get("language_info", {}).get("name")
    )
    if lang is None:
        return True
    return str(lang).lower() == "python"


def process_file(path: Path, out: Path | None, to_stdout: bool, magic: str, add_headers: bool) -> Path | None:
    """단일 .ipynb 파일을 처리한다. 생성한 파일 경로를 반환(표준출력이면 None)."""
    try:
        notebook = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"[건너뜀] {path}: 읽기/파싱 실패 ({exc})", file=sys.stderr)
        return None

    if not _is_python_notebook(notebook):
        print(f"[경고] {path}: 파이썬 노트북이 아닐 수 있습니다.", file=sys.stderr)

    code = extract_python(notebook, magic=magic, add_headers=add_headers)

    if to_stdout:
        sys.stdout.write(code)
        return None

    if out is not None and out.is_dir():
        target = out / (path.stem + ".py")
    elif out is not None:
        target = out
    else:
        target = path.with_suffix(".py")

    target.write_text(code, encoding="utf-8")
    print(f"[생성] {target}", file=sys.stderr)
    return target


def _collect_notebooks(inputs: list[str]) -> list[Path]:
    """입력 경로(파일/폴더)에서 .ipynb 파일 목록을 모은다."""
    notebooks: list[Path] = []
    for item in inputs:
        p = Path(item)
        if p.is_dir():
            notebooks.extend(sorted(p.rglob("*.ipynb")))
        elif p.suffix == ".ipynb":
            notebooks.append(p)
        else:
            print(f"[건너뜀] {p}: .ipynb 가 아닙니다.", file=sys.stderr)
    return notebooks


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="ipynb 노트북에서 Python 코드만 추출합니다.",
    )
    parser.add_argument("inputs", nargs="+", help="입력 .ipynb 파일 또는 폴더")
    parser.add_argument(
        "-o", "--output",
        help="출력 파일(단일 입력) 또는 출력 폴더(여러 입력)",
    )
    parser.add_argument(
        "--stdout", action="store_true",
        help="파일 대신 표준출력으로 내보냅니다.",
    )
    parser.add_argument(
        "--magic", choices=["keep", "comment", "strip"], default="comment",
        help="셸(!)/매직(%%) 라인 처리 방식 (기본: comment)",
    )
    parser.add_argument(
        "--no-headers", action="store_true",
        help="셀 구분 헤더 주석을 넣지 않습니다.",
    )
    args = parser.parse_args(argv)

    notebooks = _collect_notebooks(args.inputs)
    if not notebooks:
        print("처리할 .ipynb 파일이 없습니다.", file=sys.stderr)
        return 1

    out_path = Path(args.output) if args.output else None
    if out_path is not None and len(notebooks) > 1 and not out_path.is_dir():
        # 여러 입력인데 출력이 폴더가 아니면 폴더로 만든다.
        out_path.mkdir(parents=True, exist_ok=True)

    for nb in notebooks:
        process_file(
            nb,
            out=out_path,
            to_stdout=args.stdout,
            magic=args.magic,
            add_headers=not args.no_headers,
        )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
