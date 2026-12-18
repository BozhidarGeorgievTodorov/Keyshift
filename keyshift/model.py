"""Persistent key mappings and platform-independent press/release logic."""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
import json
from pathlib import Path
from typing import Callable


MODIFIER_ORDER = ("Ctrl", "Alt", "Shift")
MODIFIER_KEYS = {
    (0x1D, False): "Ctrl", (0x1D, True): "Ctrl",
    (0x38, False): "Alt", (0x38, True): "Alt",
    (0x2A, False): "Shift", (0x36, False): "Shift",
}

def modifier_names(identities):
    groups = {MODIFIER_KEYS.get(identity) for identity in identities}
    return tuple(name for name in MODIFIER_ORDER if name in groups)


@dataclass(frozen=True)
class Key:
    scan: int
    extended: bool
    label: str
    modifiers: tuple[str, ...] = ()

    @property
    def identity(self) -> tuple[int, bool]:
        return self.scan, self.extended

    @property
    def trigger(self):
        return self.identity, self.modifiers

    @property
    def display(self) -> str:
        return " + ".join((*self.modifiers, self.label))

    def validate(self) -> None:
        if type(self.scan) is not int or not 1 <= self.scan <= 255:
            raise ValueError("Invalid scan code.")
        if type(self.extended) is not bool:
            raise ValueError("Invalid extended-key flag.")
        if not isinstance(self.label, str) or not 1 <= len(self.label) <= 100:
            raise ValueError("Invalid key label.")
        if (type(self.modifiers) is not tuple
                or self.modifiers != tuple(name for name in MODIFIER_ORDER if name in self.modifiers)):
            raise ValueError("Invalid modifier combination.")
        if self.modifiers and self.identity in MODIFIER_KEYS:
            raise ValueError("Use a regular key with modifiers, or a modifier on its own.")


@dataclass(frozen=True)
class Mapping:
    source: Key
    target: Key


def validate_mappings(mappings: list[Mapping]) -> None:
    seen = set()
    for mapping in mappings:
        mapping.source.validate()
        mapping.target.validate()
        if mapping.source.trigger == mapping.target.trigger:
            raise ValueError("Choose two different keys.")
        if mapping.source.trigger in seen:
            raise ValueError(f"{mapping.source.display} already has a mapping.")
        seen.add(mapping.source.trigger)


@dataclass
class Settings:
    enabled: bool = True
    mappings: tuple[Mapping, ...] = ()
    close_to_tray: bool = False


def load_settings(path: Path) -> Settings:
    if not path.exists():
        return Settings()
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("version") not in (1, 2):
        raise ValueError("Unsupported settings format.")
    enabled = data.get("enabled")
    # Older settings files omit this field: retain all mappings and use the
    # predictable default of exiting when the window is closed.
    close_to_tray = data.get("close_to_tray", False)
    if (type(enabled) is not bool or type(close_to_tray) is not bool
            or not isinstance(data.get("mappings"), list)):
        raise ValueError("Invalid settings.")
    def decode_key(entry):
        entry = dict(entry)
        modifiers = entry.get("modifiers", [])
        if not isinstance(modifiers, list):
            raise ValueError("Invalid modifier combination.")
        entry["modifiers"] = tuple(modifiers)
        # Older versions could save Right Shift with a spurious E0 flag.
        if entry.get("scan") == 0x36:
            entry["extended"] = False
            entry["label"] = "Right Shift"
        return Key(**entry)

    mappings = [Mapping(decode_key(entry["source"]), decode_key(entry["target"]))
                for entry in data["mappings"]]
    validate_mappings(mappings)
    return Settings(enabled, tuple(mappings), close_to_tray)


def save_settings(path: Path, settings: Settings) -> None:
    from dataclasses import asdict
    validate_mappings(list(settings.mappings))
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps({"version": 2, **asdict(settings)}, indent=2,
                               ensure_ascii=False) + "\n", encoding="utf-8")
    temp.replace(path)


Emit = Callable[[Key, bool], bool]
BatchEmit = Callable[[list[tuple[Key, bool]]], bool]


def modifier_key(identity):
    scan, extended = identity
    return Key(scan, extended, MODIFIER_KEYS[identity])


PREFERRED_MODIFIER = {"Ctrl": (0x1D, False), "Alt": (0x38, False),
                      "Shift": (0x2A, False)}


class CaptureState:
    """Collect a single physical key or a modifier chord until all keys are up."""
    def __init__(self):
        self.held = {}
        self.modifiers_seen = set()
        self.selection = None

    def event(self, key: Key, down: bool):
        identity = key.identity
        if down:
            if identity in self.held:
                return None
            self.held[identity] = key
            if identity in MODIFIER_KEYS:
                self.modifiers_seen.add(identity)
            elif self.selection is None:
                mods = modifier_names(self.held)
                self.selection = Key(key.scan, key.extended, key.label, mods)
            return None
        if identity not in self.held:
            return None
        self.held.pop(identity)
        if self.held:
            return None
        selection = self.selection
        if selection is None and len(self.modifiers_seen) == 1:
            selection = key
        self.selection = None
        self.modifiers_seen.clear()
        return selection


def chord_events(target: Key, visible_modifiers):
    """Tap a target with its requested modifiers, restoring ambient modifiers.

    The batch does not leave any newly synthesized modifier or base key held.
    """
    visible = set(visible_modifiers)
    desired = set(target.modifiers)
    released = sorted(identity for identity in visible
                      if MODIFIER_KEYS[identity] not in desired)
    present = set(modifier_names(visible))
    added = [PREFERRED_MODIFIER[group] for group in MODIFIER_ORDER
             if group in desired and group not in present]
    events = [(modifier_key(identity), False) for identity in released]
    events += [(modifier_key(identity), True) for identity in added]
    events += [(Key(target.scan, target.extended, target.label), True),
               (Key(target.scan, target.extended, target.label), False)]
    events += [(modifier_key(identity), False) for identity in reversed(added)]
    # Restore any ambient physical/synthesized modifier states exactly.
    events += [(modifier_key(identity), True) for identity in reversed(released)]
    return events


class RemapState:
    """Resolve a physical press once, then preserve its behavior until release."""

    def __init__(self) -> None:
        self.rules = {}
        self.held: dict[tuple[int, bool], Key] = {}
        self.chords: dict[tuple[int, bool], Key] = {}
        self.counts: Counter[tuple[int, bool]] = Counter()
        self.passthrough: set[tuple[int, bool]] = set()
        self.pending_release: dict[tuple[int, bool], Key] = {}
        self.physical_modifiers: set[tuple[int, bool]] = set()
        self.visible_modifiers: set[tuple[int, bool]] = set()
        self.failed = False

    def seed_modifiers(self, identities):
        self.physical_modifiers = set(identities)
        self.visible_modifiers = set(identities)

    def configure(self, mappings: list[Mapping]) -> None:
        validate_mappings(mappings)
        self.rules = {m.source.trigger: m for m in mappings}

    def _forward(self, identity, down):
        if identity in MODIFIER_KEYS:
            if down:
                self.visible_modifiers.add(identity)
            else:
                self.visible_modifiers.discard(identity)
        return False

    def _emit(self, key, down, emit):
        if not emit(key, down):
            return False
        if key.identity in MODIFIER_KEYS:
            if down:
                self.visible_modifiers.add(key.identity)
            else:
                self.visible_modifiers.discard(key.identity)
        return True

    def _chord(self, target, emit_batch):
        # A chord is an atomic tap, repeated on OS key-repeat events. This
        # prevents injected modifiers being held across unrelated input.
        return emit_batch is not None and emit_batch(
            chord_events(target, self.visible_modifiers))

    def event(self, identity: tuple[int, bool], down: bool, emit: Emit,
              emit_batch: BatchEmit | None = None) -> bool:
        """Return True to suppress the original event, False to forward it."""
        if identity in MODIFIER_KEYS:
            if down:
                self.physical_modifiers.add(identity)
            else:
                self.physical_modifiers.discard(identity)
        if identity in self.passthrough:
            if not down:
                self.passthrough.discard(identity)
            return self._forward(identity, down)
        if identity in self.chords:
            if down:
                if not self.failed and not self._chord(self.chords[identity], emit_batch):
                    self.failed = True
            else:
                del self.chords[identity]
            return True
        if down:
            if identity in self.held:
                if not self._emit(self.held[identity], True, emit):
                    self.failed = True
                return True
            modifiers = () if identity in MODIFIER_KEYS else modifier_names(self.physical_modifiers)
            mapping = self.rules.get((identity, modifiers)) or self.rules.get((identity, ()))
            if mapping is None or self.failed:
                self.passthrough.add(identity)
                return self._forward(identity, down)
            target = mapping.target
            if mapping.source.modifiers or target.modifiers:
                if not self._chord(target, emit_batch):
                    # Some events could already have been delivered on a partial
                    # SendInput. Suppress this press rather than duplicate it.
                    self.failed = True
                self.chords[identity] = target
                return True
            if not self._emit(target, True, emit):
                self.failed = True
                self.passthrough.add(identity)
                return self._forward(identity, down)
            self.held[identity] = target
            self.counts[target.identity] += 1
            return True
        target = self.held.pop(identity, None)
        if target is None:
            return self._forward(identity, down)
        self.counts[target.identity] -= 1
        if self.counts[target.identity] == 0:
            del self.counts[target.identity]
            if not self._emit(target, False, emit):
                self.failed = True
                self.pending_release[target.identity] = target
        return True

    def release_all(self, emit: Emit) -> bool:
        targets = {target.identity: target for target in self.held.values()}
        targets.update(self.pending_release)
        self.held.clear()
        self.chords.clear()
        self.counts.clear()
        self.passthrough.clear()
        self.pending_release.clear()
        for identity, target in targets.items():
            if not self._emit(target, False, emit):
                self.pending_release[identity] = target
        return not self.pending_release
