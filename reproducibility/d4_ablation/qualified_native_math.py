# SPDX-License-Identifier: Apache-2.0
"""Pure tensor/layout helpers for cue-specific KV-Value tangent steering.

This module intentionally has no vLLM imports so its numerical and TP layout
contract can be audited on CPU.  The decode hot path contains tensor operations
only; it never calls ``.cpu()``, ``.item()`` or converts a tensor to Python.
"""

from __future__ import annotations

from typing import Any

import torch


def qkv_local_layout(module: Any) -> tuple[int, int, int, int]:
    """Return ``(v_start, local_v_width, full_v_width, head_size)``.

    ``QKVParallelLinear`` emits rank-local ``[Q | K | V]`` columns.  Q and K
    use ``head_size`` while V may use ``v_head_size``.
    """
    names = (
        "num_heads",
        "num_kv_heads",
        "total_num_kv_heads",
        "head_size",
        "v_head_size",
        "num_kv_head_replicas",
    )
    values = {name: getattr(module, name, None) for name in names}
    if any(type(value) is not int or value <= 0 for value in values.values()):
        raise ValueError(f"invalid QKVParallelLinear layout: {values}")
    q_width = values["num_heads"] * values["head_size"]
    k_width = values["num_kv_heads"] * values["head_size"]
    local_v_width = values["num_kv_heads"] * values["v_head_size"]
    full_v_width = values["total_num_kv_heads"] * values["v_head_size"]
    return q_width + k_width, local_v_width, full_v_width, values["v_head_size"]


def qkv_output_tensor(output: Any) -> torch.Tensor:
    """Return the fused QKV tensor without changing its output container."""
    tensor = output[0] if isinstance(output, tuple) and output else output
    if not isinstance(tensor, torch.Tensor) or tensor.ndim != 2:
        raise ValueError(
            "QKVParallelLinear output must be a [tokens, local_qkv_width] tensor "
            "or a tuple beginning with one"
        )
    return tensor


def local_value_view(output: Any, module: Any) -> torch.Tensor:
    """Return a writable rank-local V view into a fused QKV output."""
    tensor = qkv_output_tensor(output)
    start, width, _, _ = qkv_local_layout(module)
    if tensor.shape[-1] < start + width:
        raise ValueError(
            f"QKV output width {tensor.shape[-1]} is smaller than V end "
            f"{start + width}"
        )
    return tensor[:, start : start + width]


def tp_slice_full_kv_direction(
    direction: torch.Tensor,
    *,
    total_num_kv_heads: int,
    num_kv_heads: int,
    num_kv_head_replicas: int,
    v_head_size: int,
    tp_rank: int,
) -> torch.Tensor:
    """Map a full-model KV-head direction to one TP rank.

    vLLM partitions KV heads contiguously while ``tp_size < n_kv``.  When TP
    is at least the KV-head count, each KV head is replicated across adjacent
    ranks; ranks in the same replica group receive the same head direction.
    """
    expected = total_num_kv_heads * v_head_size
    if direction.ndim != 1 or direction.numel() != expected:
        raise ValueError(
            f"full KV direction must have shape ({expected},), got "
            f"{tuple(direction.shape)}"
        )
    if min(total_num_kv_heads, num_kv_heads, num_kv_head_replicas, v_head_size) <= 0:
        raise ValueError("KV layout fields must be positive")
    if tp_rank < 0:
        raise ValueError("tp_rank must be non-negative")

    heads = direction.reshape(total_num_kv_heads, v_head_size)
    if num_kv_head_replicas > 1:
        if num_kv_heads != 1:
            raise ValueError("replicated KV layout must expose one local KV head")
        start = tp_rank // num_kv_head_replicas
    else:
        start = tp_rank * num_kv_heads
    stop = start + num_kv_heads
    if stop > total_num_kv_heads:
        raise ValueError(
            f"TP rank {tp_rank} maps outside {total_num_kv_heads} KV heads"
        )
    return heads[start:stop].reshape(-1).contiguous()


def kv_value_tangent(
    values: torch.Tensor,
    direction: torch.Tensor,
    *,
    num_heads: int,
    head_size: int,
    rho: float = 1.0,
    eps: float = 1e-8,
) -> torch.Tensor:
    """Apply the per-head unit-sphere tangent update.

    For each KV head, with ``u = unit(V)`` and ``g = unit(G)``::

        p  = g - (u dot g) u
        V' = ||V|| unit(u + rho p)

    The implementation computes in float32 and returns the input dtype.  A
    zero direction or zero Value is an exact no-op through a tensor ``where``;
    no host synchronization is introduced.
    """
    if values.ndim != 2 or values.shape[-1] != num_heads * head_size:
        raise ValueError(
            f"values must be [rows, {num_heads * head_size}], got "
            f"{tuple(values.shape)}"
        )
    if direction.ndim != 1 or direction.numel() != num_heads * head_size:
        raise ValueError(
            f"direction must have shape ({num_heads * head_size},), got "
            f"{tuple(direction.shape)}"
        )
    if rho < 0:
        raise ValueError("rho must be non-negative")

    original = values
    x = values.float().reshape(values.shape[0], num_heads, head_size)
    g = direction.float().reshape(1, num_heads, head_size)
    x_norm = torch.linalg.vector_norm(x, dim=-1, keepdim=True)
    g_norm = torch.linalg.vector_norm(g, dim=-1, keepdim=True)
    u = x / x_norm.clamp_min(eps)
    g_unit = g / g_norm.clamp_min(eps)
    tangent = g_unit - (u * g_unit).sum(dim=-1, keepdim=True) * u
    tangent_norm = torch.linalg.vector_norm(tangent, dim=-1, keepdim=True)
    candidate = u + float(rho) * tangent
    candidate_norm = torch.linalg.vector_norm(candidate, dim=-1, keepdim=True)
    updated = x_norm * candidate / candidate_norm.clamp_min(eps)
    tangent_threshold = 8 * torch.finfo(torch.float32).eps
    valid = (
        (x_norm > eps)
        & (g_norm > eps)
        & (tangent_norm > tangent_threshold)
        & (candidate_norm > eps)
    )
    result = torch.where(valid, updated, x).reshape_as(values)
    return result.to(dtype=original.dtype)
