"""The CLI depends on the `Interpreter` input port; a custom factory can be injected."""

from collections.abc import Callable

import pytest
from turing import cli

from turing_machine import ProgramPort, Step, TapePort
from turing_machine.terms import MApp


class _FakeInterpreter:
    """A stand-in that satisfies the `Interpreter` port without really computing."""

    def __init__(self, program: ProgramPort, start: str, tape: TapePort) -> None:
        self.config = MApp(start, ())
        self.tape = tape
        self.output: list[str] = []
        self.steps = 0

    @property
    def state(self) -> str:
        return 'fake'

    def step(self) -> Step:
        raise NotImplementedError

    def run(
        self, *, figures: int | None = None, max_steps: int = 1_000_000, on_step: Callable[[Step], None] | None = None
    ) -> str:
        return 'FAKE'


def test_cli_run_uses_the_injected_interpreter(capsys: pytest.CaptureFixture[str]) -> None:
    exit_code = cli.main(['run', 'examples.machine_i', '--figures', '3'], build=_FakeInterpreter)
    assert exit_code == 0
    assert capsys.readouterr().out.strip() == 'FAKE'
