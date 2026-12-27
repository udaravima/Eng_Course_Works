"""Asks another program one question. It works, as long as that program behaves well."""
import subprocess
import threading


class NoAnswer(Exception):
    """The program gave no usable answer. The text says why."""


async def ask(argv, seconds, wanted):
    """Starts argv and returns the first line of its output for which wanted(line) is true.

    Raises NoAnswer if there is no such line, or none within `seconds`. When this
    function returns, the program must no longer be running, whatever has happened.
    """
    # TODO 1 (Step 2): "async" alone doesn't make this function polite. read() below
    #         blocks the whole program. Use asyncio.create_subprocess_exec and
    #         asyncio.wait_for, so that others can run while we wait.
    # TODO 2 (Step 3): read line by line and stop at the wanted line. Don't wait for the
    #         end of the output.
    # TODO 3 (Step 4): end the program with all its helpers, collect it, and never wait
    #         without a limit. Do this also when somebody cancels us.
    child = subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                             stderr=subprocess.DEVNULL, text=True)
    timer = threading.Timer(seconds, child.kill)
    timer.start()
    output = child.stdout.read()
    child.wait()
    timer.cancel()
    for line in output.splitlines():
        if wanted(line.strip()):
            return line.strip()
    raise NoAnswer(f"no answer within {seconds} s")
