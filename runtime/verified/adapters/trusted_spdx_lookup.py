"""Minimal exact snapshot lookup. The trust configuration is not a request field."""
from types import MappingProxyType
from tools.x652_independent_anchor import PINS, rows, sha
from . import spdx_source_fixture as fixture

# Copy the historical byte identity at module initialization. This protects
# against accidental request overrides, not arbitrary code execution.
_TRUST = MappingProxyType({v: record[3] for v, record in PINS.items()})


def lookup(raw, version, identifier, *, read_allowed):
    if read_allowed is not True or not isinstance(version, str) or not isinstance(identifier, str):
        return None
    pin = _TRUST.get(version)
    if pin is None:
        return None
    try:
        return fixture.material(raw, version, identifier, pin)
    except (ValueError, KeyError, TypeError):
        return None


def publish(s, l, p, k, gate, evidence, version, identifier, proposal):
    if not isinstance(version, str) or not isinstance(identifier, str):
        return "hold_source"
    pin = _TRUST.get(version)
    if pin is None:
        return "hold_source"
    return fixture.publish(s, l, p, k, gate, evidence, version, identifier, pin, proposal)
