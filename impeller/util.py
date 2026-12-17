import datetime
import importlib.metadata
import os
import shlex
import signal
import subprocess
from os import PathLike
from pathlib import Path

type Arg = str | bytes | PathLike[str] | PathLike[bytes]

ENV = os.environ.copy()
ENV["GIT_TERMINAL_PROMPT"] = "0"


def get_app_version() -> str:
    return importlib.metadata.version("impeller")


def now() -> str:
    return datetime.datetime.now(datetime.UTC).isoformat()


def _kill_process_group(proc: subprocess.Popen[str]) -> None:
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass


def run_process(
    args: tuple[Arg, ...] | list[Arg],
    *,
    cwd: Path | None = None,
    env: dict[str, str] | None = None,
    capture: bool = False,
    timeout: float | None = None,
) -> subprocess.CompletedProcess[str]:
    """
    Like subprocess.run with check=False, but runs the command in its own process
    group and kills the entire group if the timeout expires or impeller is
    interrupted, so no stray child processes survive.
    Raises subprocess.TimeoutExpired if the timeout expires.
    """
    pipe = subprocess.PIPE if capture else None
    with subprocess.Popen(
        args,
        cwd=cwd,
        env=env,
        stdout=pipe,
        stderr=pipe,
        text=True,
        start_new_session=True,
    ) as proc:
        try:
            stdout, stderr = proc.communicate(timeout=timeout)
        except BaseException:
            _kill_process_group(proc)
            proc.wait()
            raise
    return subprocess.CompletedProcess(args, proc.returncode, stdout, stderr)


def run(
    *args: Arg,
    cwd: Path | None = None,
    check: bool = True,
    capture: bool = False,
    timeout: float | None = None,
) -> subprocess.CompletedProcess[str]:
    print("$ " + " ".join(shlex.quote(str(arg)) for arg in args))
    result = run_process(args, cwd=cwd, env=ENV, capture=capture, timeout=timeout)
    if capture and result.returncode != 0:
        print(f"returncode: {result.returncode}")
        print(f"stdout:\n{result.stdout}")
        print(f"stderr:\n{result.stderr}")
    if check:
        result.check_returncode()
    return result


def run_stdout(*args: Arg, cwd: Path | None = None) -> str:
    return run(*args, cwd=cwd, check=True, capture=True).stdout


def reset_workdir(repo: Path) -> None:
    run("git", "clean", "-dffx", cwd=repo)
    run("git", "checkout", "--", ".", cwd=repo)


def switch_to_ref(repo: Path, ref: str) -> None:
    reset_workdir(repo)
    run("git", "switch", "--detach", ref, cwd=repo)
    reset_workdir(repo)


def clone_and_prepare_repo(repo: Path, url: str) -> None:
    if not repo.exists():
        repo.parent.mkdir(parents=True, exist_ok=True)
        run("git", "clone", url, repo)

    # Ensure remotes are set up as expected
    remotes = set(run_stdout("git", "remote", cwd=repo).splitlines())
    for remote in remotes | {"origin"}:
        if remote != "origin":
            run("git", "remote", "remove", remote, cwd=repo)
        elif "origin" in remotes:
            run("git", "remote", "set-url", "origin", url, cwd=repo)
        else:
            run("git", "remote", "add", "origin", url, cwd=repo)

    # Sync remote data
    run(
        *("git", "fetch", "--all", "--tags"),
        *("--prune", "--prune-tags", "--force"),
        cwd=repo,
    )

    # Prepare working directory
    switch_to_ref(repo, "origin/HEAD")
