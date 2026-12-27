"""Asks another program one question, without ever freezing this one."""
import asyncio
import os
import signal
import subprocess


class NoAnswer(Exception):
    """The program gave no usable answer. The text says why."""


async def ask(argv, seconds, wanted):
    """Starts argv and returns the first line of its output for which wanted(line) is true.

    Raises NoAnswer if there is no such line, or none within `seconds`. When this
    function returns, the program is no longer running, whatever has happened.
    """
    # Our own pipe instead of stdout=PIPE. asyncio's wait() waits until its pipes are
    # closed at the other end, and a forgotten helper may keep them open. This pipe is
    # ours, so we can close it whenever we like.
    read_end, write_end = os.pipe()
    lines = asyncio.StreamReader()
    pipe, _ = await asyncio.get_running_loop().connect_read_pipe(
        lambda: asyncio.StreamReaderProtocol(lines), os.fdopen(read_end, "rb"))
    child = None
    try:
        try:
            child = await asyncio.create_subprocess_exec(
                *argv,
                stdin=subprocess.DEVNULL,   # it can't wait for our keyboard
                stdout=write_end,
                stderr=subprocess.DEVNULL,  # a pipe that nobody reads fills up and blocks the program
                start_new_session=True)     # it gets a process group of its own, see send()
        finally:
            os.close(write_end)             # the program has a copy; with ours open, the output never ends
        return await asyncio.wait_for(first(lines, wanted), seconds)
    except asyncio.TimeoutError:
        raise NoAnswer(f"no answer within {seconds} s") from None
    except OSError as problem:
        raise NoAnswer(f"it could not be started: {problem}") from None
    finally:
        # This also runs when somebody cancels us in the middle of the waiting.
        pipe.close()
        if child:
            await end(child)


async def first(lines, wanted):
    """Reads line by line, and doesn't wait for the end of the output."""
    while True:
        try:
            line = await lines.readline()
        except ValueError:                  # more than 64 KB without a line break
            raise NoAnswer("the output has no lines") from None
        if not line:
            raise NoAnswer("it ended without an answer")
        text = line.decode(errors="replace").strip()
        if wanted(text):
            return text


async def end(child):
    """Ends the program with its helpers, and collects it. Takes 2 seconds at most."""
    send(child, signal.SIGTERM)             # please end
    try:
        await asyncio.wait_for(child.wait(), 1)
    except asyncio.TimeoutError:
        pass
    send(child, signal.SIGKILL)             # whoever is left has to go
    try:
        await asyncio.wait_for(child.wait(), 1)
    except asyncio.TimeoutError:
        pass                                # stuck inside the kernel: nobody can end it now


def send(child, sign):
    """Sends a signal to the whole process group: the program and its helpers."""
    try:
        os.killpg(child.pid, sign)          # the number of the group is that of its first process
    except (ProcessLookupError, PermissionError):
        pass                                # nobody is left; macOS says PermissionError then
