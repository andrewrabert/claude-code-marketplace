#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.14"
# dependencies = [
#     'bashkit>=0.22,<0.23',
# ]
# ///
"""Run one read, grep or glob tool call in a bashkit sandbox.

SOURCE is mounted read-only at /repo; a symlink leading out of it is not
followed. Everything else is in-memory and gone when the call exits. The
tool's arguments are a JSON object on stdin. The result is printed to stdout;
a failed call exits 1 with the reason on stderr.
"""

import argparse
import asyncio
import json
import pathlib
import shlex
import sys

import bashkit

MAX_BYTES = 256 * 1024
SOURCE_MOUNT = "/repo"


class UserError(Exception):
    pass


def joined_output(stdout, stderr, exit_code):
    parts = [part for part in (stdout, stderr) if part]
    if exit_code != 0:
        parts.append(f"(exit code {exit_code})")
    return "\n".join(parts)


def text_lines(text):
    lines = text.split("\n")
    if lines[-1] == "":
        lines.pop()
    return [line.removesuffix("\r") for line in lines]


def string_arg(arguments, name):
    value = arguments.get(name)
    if not isinstance(value, str):
        raise UserError(f"{name}: expected a string")
    return value


def uint_arg(arguments, name):
    value = arguments.get(name)
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise UserError(f"{name}: expected a non-negative integer")
    return value


def bool_arg(arguments, name):
    value = arguments.get(name, False)
    if not isinstance(value, bool):
        raise UserError(f"{name}: expected a boolean")
    return value


def absolute_path_arg(arguments):
    path = string_arg(arguments, "file_path")
    if not path.startswith("/"):
        raise UserError("file_path must be absolute")
    return str(pathlib.PurePosixPath(path))


class Sandbox:
    def __init__(self, bash):
        self.bash = bash
        self.fs = bash.fs()

    @classmethod
    def reading(cls, source):
        bash = bashkit.Bash(cwd=SOURCE_MOUNT)
        bash.mount(
            SOURCE_MOUNT,
            bashkit.FileSystem.real(str(source), writable=False),
            read_only=True,
        )
        return cls(bash)

    def read_text(self, path):
        if not self.fs.exists(path):
            raise UserError("File does not exist.")
        if self.fs.stat(path)["file_type"] != "file":
            raise UserError("Illegal operation on a directory")
        return self.fs.read_file(path).decode(errors="replace")

    async def read_tool(self, arguments):
        path = absolute_path_arg(arguments)
        offset = uint_arg(arguments, "offset")
        limit = uint_arg(arguments, "limit")
        if offset == 0:
            raise UserError("offset: line numbers start at 1")
        text = self.read_text(path)
        if not text:
            raise UserError("File exists but has empty contents.")
        size = len(text.encode())
        if offset in (None, 1) and limit is None and size > MAX_BYTES:
            raise UserError(
                f"File content ({size / 1024:.1f}KB) exceeds maximum allowed "
                f"size ({MAX_BYTES // 1024}KB). Use offset and limit to read "
                "specific portions of the file."
            )
        start = (offset or 1) - 1
        end = None if limit is None else start + limit
        return "\n".join(
            f"{start + i + 1:>6}\t{line}"
            for i, line in enumerate(text_lines(text)[start:end])
        )

    async def grep_tool(self, arguments):
        pattern = string_arg(arguments, "pattern")
        mode = arguments.get("output_mode", "files_with_matches")
        argv = ["rg"]
        if mode == "files_with_matches":
            argv.append("-l")
        elif mode == "count":
            argv.append("-c")
        elif mode == "content":
            if arguments.get("-n", True):
                argv.append("-n")
            for flag in ("-A", "-B", "-C"):
                lines = uint_arg(arguments, flag)
                if lines is not None:
                    argv += [flag, str(lines)]
        else:
            raise UserError(
                "output_mode: expected content, files_with_matches or count"
            )
        if bool_arg(arguments, "-i"):
            argv.append("-i")
        if arguments.get("glob") is not None:
            argv += ["--glob", string_arg(arguments, "glob")]
        argv += ["-e", pattern]
        if arguments.get("path") is not None:
            argv.append(string_arg(arguments, "path"))
        result = await self.bash.execute(shlex.join(argv))
        output = joined_output(result.stdout, result.stderr, result.exit_code)
        limit = uint_arg(arguments, "head_limit")
        if limit:
            output = "\n".join(output.split("\n")[:limit])
        return output

    async def glob_tool(self, arguments):
        pattern = string_arg(arguments, "pattern")
        base = pathlib.PurePosixPath(arguments.get("path") or SOURCE_MOUNT)
        found = []
        pending = [base]
        while pending:
            directory = pending.pop()
            for entry in self.fs.read_dir(str(directory)):
                path = directory / entry["name"]
                metadata = entry["metadata"]
                if metadata["file_type"] == "directory":
                    pending.append(path)
                elif path.relative_to(base).full_match(pattern):
                    found.append((-metadata["modified"], str(path)))
        if not found:
            return "No files found"
        return "\n".join(path for _, path in sorted(found))

TOOLS = {
    "read": Sandbox.read_tool,
    "grep": Sandbox.grep_tool,
    "glob": Sandbox.glob_tool,
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "source",
        type=pathlib.Path,
        help=f"the directory to mount read-only at {SOURCE_MOUNT}",
    )
    parser.add_argument("tool", choices=TOOLS)
    args = parser.parse_args()
    if not args.source.is_absolute() or not args.source.is_dir():
        parser.error(f"{args.source}: not an absolute path of a directory")
    sandbox = Sandbox.reading(args.source.resolve())
    try:
        arguments = json.load(sys.stdin)
        if not isinstance(arguments, dict):
            raise UserError("the arguments are not a JSON object")
        result = asyncio.run(TOOLS[args.tool](sandbox, arguments))
    except (UserError, json.JSONDecodeError, RuntimeError) as e:
        print(e, file=sys.stderr)
        return 1
    sys.stdout.write(result)
    return 0


if __name__ == "__main__":
    sys.exit(main())
