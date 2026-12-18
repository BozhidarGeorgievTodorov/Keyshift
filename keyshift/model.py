"""Persistent key mappings and platform-independent press/release logic."""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
import json
from pathlib import Path
from typing import Callable


@dataclass(frozen=True)
class Key:
    scan: int
    extended: bool
    label: str

    @property
    def identity(self) -> tuple[int, bool]:
        return self.scan, self.extended

    def validate(self) -> None:
        if type(self.scan) is not int or not 1 <= self.scan <= 255:
            raise ValueError("Invalid scan code.")
        if type(self.extended) is not bool:
            raise ValueError("Invalid extended-key flag.")
        if not isinstance(self.label, str) or not 1 <= len(self.label) <= 100:
            raise ValueError("Invalid key label.")


@dataclass(frozen=True)
class Mapping:
    source: Key
    target: Key


def validate_mappings(mappings: list[Mapping]) -> None:
    seen = set()
    for mapping in mappings:
        mapping.source.validate()
        mapping.target.validate()
        if mapping.source.identity == mapping.target.identity:
            raise ValueError("Choose two different keys.")
        if mapping.source.identity in seen:
            raise ValueError(f"{mapping.source.label} already has a mapping.")
        seen.add(mapping.source.identity)


@dataclass
class Settings:
    enabled: bool = True
    mappings: tuple[Mapping, ...] = ()
    close_to_tray: bool = False


def load_settings(path: Path) -> Settings:
    if not path.exists():
        return Settings()
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("version") != 1:
        raise ValueError("Unsupported settings format.")
    enabled = data.get("enabled")
    # Older settings files omit this field: retain all mappings and use the
    # predictable default of exiting when the window is closed.
    close_to_tray = data.get("close_to_tray", False)
    if (type(enabled) is not bool or type(close_to_tray) is not bool
            or not isinstance(data.get("mappings"), list)):
        raise ValueError("Invalid settings.")
    mappings = [Mapping(Key(**entry["source"]), Key(**entry["target"]))
                for entry in data["mappings"]]
    validate_mappings(mappings)
    return Settings(enabled, tuple(mappings), close_to_tray)


def save_settings(path: Path, settings: Settings) -> None:
    from dataclasses import asdict
    validate_mappings(list(settings.mappings))
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps({"version": 1, **asdict(settings)}, indent=2,
                               ensure_ascii=False) + "\n", encoding="utf-8")
    temp.replace(path)


Emit = Callable[[Key, bool], bool]


class RemapState:
    """One physical press selects one target until release, without chaining."""

    def __init__(self) -> None:
        self.rules: dict[tuple[int, bool], Key] = {}
        self.held: dict[tuple[int, bool], Key] = {}
        self.counts: Counter[tuple[int, bool]] = Counter()
        self.passthrough: set[tuple[int, bool]] = set()
        self.pending_release: dict[tuple[int, bool], Key] = {}
        self.failed = False

    def configure(self, mappings: list[Mapping]) -> None:
        validate_mappings(mappings)
        self.rules = {m.source.identity: m.target for m in mappings}

    def event(self, identity: tuple[int, bool], down: bool, emit: Emit) -> bool:
        """Return True to suppress the original event, False to forward it."""
        if identity in self.passthrough:
            if not down:
                self.passthrough.discard(identity)
            return False
        if down:
            if identity in self.held:
                # Preserve the operating system's key-repeat behavior.
                if not emit(self.held[identity], True):
                    self.failed = True
                return True
            target = self.rules.get(identity)
            if target is None:
                return False
            if not emit(target, True):
                self.failed = True
                self.passthrough.add(identity)
                return False
            self.held[identity] = target
            self.counts[target.identity] += 1
            return True
        target = self.held.pop(identity, None)
        if target is None:
            return False
        self.counts[target.identity] -= 1
        if self.counts[target.identity] == 0:
            del self.counts[target.identity]
            if not emit(target, False):
                self.failed = True
                self.pending_release[target.identity] = target
        return True

    def release_all(self, emit: Emit) -> bool:
        targets = {target.identity: target for target in self.held.values()}
        targets.update(self.pending_release)
        self.held.clear()
        self.counts.clear()
        self.passthrough.clear()
        self.pending_release.clear()
        for identity, target in targets.items():
            if not emit(target, False):
                self.pending_release[identity] = target
        return not self.pending_release
