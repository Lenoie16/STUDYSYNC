from __future__ import annotations

from dataclasses import dataclass


@dataclass
class TextOp:
    op_type: str  # insert | delete
    pos: int
    text: str = ""
    length: int = 0


def _transform_pair(existing: TextOp, incoming: TextOp) -> TextOp:
    """
    Transform incoming op to apply after existing op.
    This is a minimal OT transform for insert/delete (single range).
    """
    incoming = TextOp(op_type=incoming.op_type, pos=incoming.pos, text=incoming.text, length=incoming.length)

    if existing.op_type == "insert":
        ins_len = len(existing.text)
        if incoming.pos >= existing.pos:
            incoming.pos += ins_len
        return incoming

    # existing delete
    del_start = existing.pos
    del_end = existing.pos + existing.length

    if incoming.op_type == "insert":
        if incoming.pos <= del_start:
            return incoming
        if incoming.pos >= del_end:
            incoming.pos -= existing.length
            return incoming
        # insert inside deleted region -> clamp to start
        incoming.pos = del_start
        return incoming

    # incoming delete
    inc_start = incoming.pos
    inc_end = incoming.pos + incoming.length

    if inc_end <= del_start:
        return incoming
    if inc_start >= del_end:
        incoming.pos -= existing.length
        return incoming

    # overlap: delete regions overlap; shrink incoming
    overlap_start = max(inc_start, del_start)
    overlap_end = min(inc_end, del_end)
    overlap_len = max(0, overlap_end - overlap_start)
    incoming.length = max(0, incoming.length - overlap_len)
    if inc_start > del_start:
        incoming.pos = del_start
    return incoming


def transform_against_history(incoming: TextOp, history: list[TextOp]) -> TextOp:
    op = incoming
    for existing in history:
        op = _transform_pair(existing, op)
    return op


def apply_op(content: str, op: TextOp) -> str:
    if op.op_type == "insert":
        pos = max(0, min(len(content), op.pos))
        return content[:pos] + (op.text or "") + content[pos:]
    if op.op_type == "delete":
        pos = max(0, min(len(content), op.pos))
        length = max(0, min(len(content) - pos, op.length))
        return content[:pos] + content[pos + length :]
    raise ValueError("Unsupported op_type")

