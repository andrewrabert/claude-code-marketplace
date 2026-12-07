#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.14"
# dependencies = [
#     "pydantic>=2,<3",
#     "pydantic-settings>=2,<3",
# ]
# ///
"""Structural code search with ast-grep."""

import asyncio
import pathlib
import shlex
import sys
import typing

import pydantic
import pydantic_settings


class ProcessError(Exception):
    def __init__(
        self, process: asyncio.subprocess.Process, message: str
    ) -> None:
        self.process = process
        self.message = message

    def __str__(self) -> str:
        text = f"exit {self.process.returncode}"
        if self.message:
            text = f"{text} - {self.message}"
        return text


class NoMatchError(Exception):
    def __str__(self) -> str:
        return (
            "No matches found for the given code and rule. "
            "Try adding `stopBy: end` to your inside/has rule."
        )


class Position(pydantic.BaseModel):
    line: int
    column: int


class Range(pydantic.BaseModel, extra="allow"):
    start: Position
    end: Position


class Match(pydantic.BaseModel, extra="allow"):
    file: str
    text: str
    range: Range

    def __str__(self) -> str:
        start = self.range.start.line + 1
        end = self.range.end.line + 1
        lines = f"{start}" if start == end else f"{start}-{end}"
        return f"{self.file}:{lines}\n{self.text.rstrip()}"


class Matches(pydantic.RootModel[list[Match]]):
    def __str__(self) -> str:
        return "\n\n".join(str(found) for found in self.root)


class ast_grep:
    @staticmethod
    async def debug_query(
        command: list[str],
        *,
        code: str,
        language: str,
        format: str,
        config: pathlib.Path | None,
    ) -> str:
        argv = [*command, "run", "--pattern", code, "--lang", language]
        if config:
            argv += ["--config", str(config)]
        process = await asyncio.create_subprocess_exec(
            *argv,
            f"--debug-query={format}",
            "--stdin",
            stdin=asyncio.subprocess.DEVNULL,
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.PIPE,
        )
        _, stderr = await process.communicate()
        if process.returncode not in (0, 1):
            raise ProcessError(process, message=stderr.decode().strip())
        return stderr.decode().strip()

    @staticmethod
    async def run(
        command: list[str],
        *,
        pattern: str,
        language: str | None,
        project_folder: pathlib.Path,
        config: pathlib.Path | None,
    ) -> Matches:
        argv = [*command, "run", "--pattern", pattern]
        if language:
            argv += ["--lang", language]
        if config:
            argv += ["--config", str(config)]
        process = await asyncio.create_subprocess_exec(
            *argv,
            "--json=compact",
            project_folder,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await process.communicate()
        if process.returncode not in (0, 1):
            raise ProcessError(process, message=stderr.decode().strip())
        return Matches.model_validate_json(stdout)

    @staticmethod
    async def scan(
        command: list[str],
        *,
        rule: str,
        project_folder: pathlib.Path,
        config: pathlib.Path | None,
    ) -> Matches:
        argv = [*command, "scan", "--inline-rules", rule]
        if config:
            argv += ["--config", str(config)]
        process = await asyncio.create_subprocess_exec(
            *argv,
            "--json=compact",
            project_folder,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await process.communicate()
        if process.returncode != 0:
            raise ProcessError(process, message=stderr.decode().strip())
        return Matches.model_validate_json(stdout)

    @staticmethod
    async def scan_stdin(
        command: list[str],
        *,
        rule: str,
        code: str,
        config: pathlib.Path | None,
    ) -> Matches:
        argv = [*command, "scan", "--inline-rules", rule]
        if config:
            argv += ["--config", str(config)]
        process = await asyncio.create_subprocess_exec(
            *argv,
            "--json=compact",
            "--stdin",
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await process.communicate(code.encode())
        if process.returncode != 0:
            raise ProcessError(process, message=stderr.decode().strip())
        return Matches.model_validate_json(stdout)


class DumpSyntaxTree(pydantic.BaseModel):
    """Dump code's syntax structure or dump a query's pattern structure."""

    code: str = pydantic.Field(description="The code you need")
    language: str = pydantic.Field(description="The language of the code")
    format: typing.Literal["pattern", "cst", "ast"] = pydantic.Field(
        default="cst", description="Code dump format"
    )

    async def output(
        self, command: list[str], *, config: pathlib.Path | None
    ) -> str:
        return await ast_grep.debug_query(
            command,
            code=self.code,
            language=self.language,
            format=self.format,
            config=config,
        )


class TestMatchCodeRule(pydantic.BaseModel):
    """Test a code against an ast-grep YAML rule."""

    code: str = pydantic.Field(description="The code to test against the rule")
    yaml: str = pydantic.Field(
        description="The ast-grep YAML rule to search. It must have id, language, rule fields."
    )

    async def output(
        self, command: list[str], *, config: pathlib.Path | None
    ) -> str:
        matches = await ast_grep.scan_stdin(
            command, rule=self.yaml, code=self.code, config=config
        )
        if not matches.root:
            raise NoMatchError
        return matches.model_dump_json(indent=2)


class Search(pydantic.BaseModel):
    project_folder: pydantic.DirectoryPath = pydantic.Field(
        description="The path to the project folder"
    )
    max_results: pydantic.NonNegativeInt = pydantic.Field(
        default=0, description="Maximum results to return, 0 for all"
    )
    output_format: typing.Literal["text", "json"] = pydantic.Field(
        default="text", description="Output format"
    )

    def report(self, matches: Matches) -> str:
        shown = Matches(matches.root[: self.max_results or None])
        match self.output_format:
            case "json":
                return shown.model_dump_json(indent=2)
            case "text" if not shown.root:
                return "No matches found"
            case "text":
                header = f"Found {len(shown.root)} matches"
                if len(shown.root) < len(matches.root):
                    header += f" (showing first {self.max_results} of {len(matches.root)})"
                return f"{header}:\n\n{shown}"


class FindCode(Search):
    """Find code in a project folder that matches the given ast-grep pattern."""

    pattern: str = pydantic.Field(
        description="The ast-grep pattern to search for. It must have valid AST structure."
    )
    language: str | None = pydantic.Field(
        default=None,
        description="The language of the code. Detected from file extensions when unset.",
    )

    async def output(
        self, command: list[str], *, config: pathlib.Path | None
    ) -> str:
        return self.report(
            await ast_grep.run(
                command,
                pattern=self.pattern,
                language=self.language,
                project_folder=self.project_folder,
                config=config,
            )
        )


class FindCodeByRule(Search):
    """Find code using ast-grep's YAML rule in a project folder."""

    yaml: str = pydantic.Field(
        description="The ast-grep YAML rule to search. It must have id, language, rule fields."
    )

    async def output(
        self, command: list[str], *, config: pathlib.Path | None
    ) -> str:
        return self.report(
            await ast_grep.scan(
                command,
                rule=self.yaml,
                project_folder=self.project_folder,
                config=config,
            )
        )


class AstGrep(pydantic_settings.BaseSettings):
    """Structural code search with ast-grep."""

    model_config = pydantic_settings.SettingsConfigDict(
        env_prefix="AST_GREP_",
        cli_kebab_case=True,
        cli_enforce_required=True,
        cli_hide_none_type=True,
        cli_avoid_json=True,
        cli_show_env_vars=True,
    )

    config: pydantic.FilePath | None = pydantic.Field(
        default=None, description="Path to sgconfig.yaml"
    )
    path: str = pydantic.Field(
        default="ast-grep",
        description="Command used to run ast-grep, for example 'uv run ast-grep'",
    )
    dump_syntax_tree: pydantic_settings.CliSubCommand[DumpSyntaxTree]
    test_match_code_rule: pydantic_settings.CliSubCommand[TestMatchCodeRule]
    find_code: pydantic_settings.CliSubCommand[FindCode]
    find_code_by_rule: pydantic_settings.CliSubCommand[FindCodeByRule]

    async def cli_cmd(self) -> None:
        match pydantic_settings.get_subcommand(self):
            case (
                DumpSyntaxTree()
                | TestMatchCodeRule()
                | FindCode()
                | FindCodeByRule()
            ) as subcommand:
                print(
                    await subcommand.output(
                        shlex.split(self.path), config=self.config
                    )
                )


if __name__ == "__main__":
    try:
        pydantic_settings.CliApp.run(AstGrep)
    except (
        NoMatchError,
        OSError,
        ProcessError,
        pydantic.ValidationError,
    ) as error:
        sys.exit(f"error: {error}")
