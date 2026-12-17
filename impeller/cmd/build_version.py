import hashlib
import shutil
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path

from impeller.cmd import (
    CommandContext,
    get_current_sha,
    get_manifest,
    get_toolchain,
    get_toolchain_metadata,
    install_toolchain,
)
from impeller.output import BuildStep, BuildVersionOutput
from impeller.sandbox import Sandbox
from impeller.util import now, switch_to_ref


def check_for_command(box: Sandbox, name: str) -> bool | None:
    try:
        result = box.run("lake", f"check-{name}", check=False, capture=True)
        if result.returncode == 0:
            return True
        if "unknown command" in result.stderr:
            return None
        return False
    except Exception as e:  # noqa: BLE001
        print(f"Error checking for {name}:", e)
        return None


class Deadline:
    """Tracks the time remaining for a step that may consist of multiple commands."""

    def __init__(self, timeout: float | None) -> None:
        self.end = None if timeout is None else time.monotonic() + timeout

    def remaining(self) -> float | None:
        if self.end is None:
            return None
        return max(0.0, self.end - time.monotonic())


@dataclass
class StepResult:
    success: bool = False
    timed_out: bool = False


def test_command(
    box: Sandbox, deadline: Deadline, result: StepResult, name: str, *args: str
) -> None:
    """Run `lake <name> <args>` and record the outcome in `result`."""
    try:
        box.run("lake", name, *args, timeout=deadline.remaining())
        result.success = True
    except subprocess.TimeoutExpired:
        print(f"Timeout running {name}")
        result.success = False
        result.timed_out = True
    except Exception as e:  # noqa: BLE001
        print(f"Error running {name}:", e)
        result.success = False


def run_step(box: Sandbox, timeout: float | None, name: str, *args: str) -> BuildStep:
    started = now()
    result = StepResult()
    test_command(box, Deadline(timeout), result, name, *args)
    finished = now()
    return BuildStep(
        success=result.success,
        timed_out=result.timed_out,
        started=started,
        finished=finished,
    )


@dataclass
class CmdBuildVersion:
    ctx: CommandContext
    rev: str | None
    override_toolchain: str | None
    update: bool
    pack: Path | None
    build: bool | None
    test: bool | None
    lint: bool | None
    update_timeout: float | None = None
    build_timeout: float | None = None
    pack_timeout: float | None = None
    test_timeout: float | None = None
    lint_timeout: float | None = None

    def override_toolchain_file(self) -> None:
        if self.override_toolchain is not None:
            toolchain_file = self.ctx.repo / "lean-toolchain"
            toolchain_file.write_text(self.override_toolchain + "\n")

    def install_declared_toolchain(self) -> None:
        if toolchain := get_toolchain(self.ctx.repo):
            install_toolchain(toolchain)

    def get_output(self) -> BuildVersionOutput:
        if self.rev is not None:
            switch_to_ref(self.ctx.repo, self.rev)
        self.override_toolchain_file()
        self.install_declared_toolchain()

        sha = get_current_sha(self.ctx.repo)
        toolchain = get_toolchain_metadata(self.ctx)

        update = None
        updated_toolchain = None
        updated_manifest = None
        if self.update:
            update = run_step(self.ctx.box, self.update_timeout, "update")
            self.install_declared_toolchain()  # `lake update` may modify the toolchain.
            updated_toolchain = get_toolchain_metadata(self.ctx)
            updated_manifest = get_manifest(self.ctx.repo)
            self.override_toolchain_file()  # This toolchain is already installed.

        check_build = check_for_command(self.ctx.box, "build")
        check_test = check_for_command(self.ctx.box, "test")
        check_lint = check_for_command(self.ctx.box, "lint")

        build = None
        if self.build is True or (self.build is None and check_build is not False):
            # `lake exe cache get` counts towards the build timeout.
            deadline = Deadline(self.build_timeout)
            result = StepResult()
            started = now()
            try:
                self.ctx.box.run(
                    *("lake", "exe", "cache", "get"),
                    check=False,
                    timeout=deadline.remaining(),
                )
            except subprocess.TimeoutExpired:
                print("Timeout running cache get")
                result.timed_out = True
            if not result.timed_out:
                test_command(self.ctx.box, deadline, result, "build")
            finished = now()
            build = BuildStep(
                success=result.success,
                timed_out=result.timed_out,
                started=started,
                finished=finished,
            )

        pack = None
        pack_size = None
        pack_sha256 = None
        if self.pack is not None and build is not None and build.success:
            pack_tmp = self.ctx.repo.resolve() / ".lake" / "impeller-pack.tgz"
            pack_tmp.unlink(missing_ok=True)
            pack = run_step(self.ctx.box, self.pack_timeout, "pack", str(pack_tmp))
            pack.success = pack.success and pack_tmp.is_file()
            if pack.success:
                pack_size = pack_tmp.stat().st_size
                with pack_tmp.open("rb") as f:
                    pack_sha256 = hashlib.file_digest(f, "sha256").hexdigest()
                self.pack.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(pack_tmp, self.pack)

        test = None
        if self.test is True or (self.test is None and check_test is not False):
            test = run_step(self.ctx.box, self.test_timeout, "test")

        lint = None
        if self.lint is True or (self.lint is None and check_lint is not False):
            lint = run_step(self.ctx.box, self.lint_timeout, "lint")

        return BuildVersionOutput(
            sha=sha,
            toolchain=toolchain,
            check_build=check_build,
            check_test=check_test,
            check_lint=check_lint,
            update=update,
            updated_toolchain=updated_toolchain,
            updated_manifest=updated_manifest,
            build=build,
            pack=pack,
            pack_size=pack_size,
            pack_sha256=pack_sha256,
            test=test,
            lint=lint,
        )
