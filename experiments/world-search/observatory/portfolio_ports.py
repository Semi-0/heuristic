"""Trusted OpenSession effect channels for installed portfolio manifests.

Selection is checked when the package is read and when a client is restored.
A port identifier is never an import path. Each bind creates new solve state.
"""
from dispatch_scope import scope_channel
from pending_deliveries import delivery_channel
from policy_registers import register_channel


# Innermost first. An order gains its queue observation before the numeric
# columns are installed. Only the admission reply can advance either one.
_CHANNELS = {"registers": register_channel, "audience": scope_channel,
             "deliveries": delivery_channel}


def validate(names):
    if (not isinstance(names, list) or not names or
            not all(isinstance(n, str) and n in _CHANNELS for n in names)
            or len(set(names)) != len(names)):
        raise ValueError("Expected distinct installed portfolio ports")
    return [key for key in _CHANNELS if key in names]


def bind(send, assembly):
    if not assembly or "ports" not in assembly:
        return send
    for name in validate(assembly["ports"]):
        send = _CHANNELS[name](send)
    return send
