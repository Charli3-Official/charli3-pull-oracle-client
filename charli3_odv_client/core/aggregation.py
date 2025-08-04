"""Aggregation utility functions."""

from typing import Dict, List

from charli3_odv_client.models.message import SignedOracleNodeMessage
from charli3_odv_client.models.datums import AggregateMessage
from charli3_odv_client.models.base import PosixTime
from charli3_odv_client.utils.crypto import get_verification_key_hash
from charli3_odv_client.utils.math import median


def build_aggregate_message(
    node_messages: List[SignedOracleNodeMessage], timestamp: PosixTime
) -> AggregateMessage:
    """Build aggregate message from node responses."""

    feeds = []
    for msg in node_messages:
        vkey_hash = get_verification_key_hash(msg.verification_key)
        feeds.append((vkey_hash, msg.message.feed))

    feeds.sort(key=lambda x: x[1])

    node_feeds_sorted = {}
    for vkh, feed in feeds:
        node_feeds_sorted[vkh] = feed

    return AggregateMessage(
        node_feeds_sorted_by_feed=node_feeds_sorted,
        node_feeds_count=len(feeds),
        timestamp=timestamp,
    )


def calculate_median(feeds: List[int]) -> int:
    """Calculate median from list of feeds using the same algorithm as on-chain."""
    if not feeds:
        raise ValueError("Cannot calculate median of empty list")

    return median(feeds, len(feeds))


def validate_node_responses(
    responses: Dict[str, SignedOracleNodeMessage], min_responses: int = 1
) -> None:
    """Validate node responses meet minimum requirements."""

    if len(responses) < min_responses:
        raise ValueError(
            f"Insufficient responses: got {len(responses)}, need {min_responses}"
        )

    policy_ids = {msg.message.oracle_nft_policy_id for msg in responses.values()}
    if len(policy_ids) > 1:
        raise ValueError("Node messages have different policy IDs")

    timestamps = [msg.message.timestamp for msg in responses.values()]
    if max(timestamps) - min(timestamps) > 300000:
        raise ValueError("Node message timestamps span too wide a range")
