"""Shared helpers of the tests of the reviewer subagent."""

import importlib.util
from types import ModuleType

import pytest

from eshopclaude.s06_reviewer_subagent.subagent_files import HOOK_SCRIPT


@pytest.fixture(scope="session")
def hook_module() -> ModuleType:
    """The hook script, loaded from its place in .claude/hooks/."""
    spec = importlib.util.spec_from_file_location("git_read_only", HOOK_SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module
