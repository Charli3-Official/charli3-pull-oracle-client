"""Utilities for validating and managing oracle state transitions."""

import logging
import random
from collections.abc import Sequence

from pycardano import ScriptHash, UTxO

from charli3_odv_client.models.datums import (
    AggState,
    NoRewards,
    OracleSettingsDatum,
    OracleSettingsVariant,
    RewardAccountDatum,
    RewardAccountVariant,
    RewardConsensusPending,
    RewardTransportVariant,
    SomePosixTime,
)
from charli3_odv_client.exceptions import StateValidationError
from charli3_odv_client.utils.oracle import utxo_filters

logger = logging.getLogger(__name__)


def convert_cbor_to_transports(transport_utxos: Sequence[UTxO]) -> list[UTxO]:
    """Convert CBOR encoded transport UTxOs to Python objects."""
    result: list[UTxO] = []
    for utxo in transport_utxos:
        if utxo.output.datum and not isinstance(
            utxo.output.datum, RewardTransportVariant
        ):
            if utxo.output.datum.cbor:
                utxo.output.datum = RewardTransportVariant.from_cbor(
                    utxo.output.datum.cbor
                )
                result.append(utxo)
        elif utxo.output.datum and isinstance(
            utxo.output.datum, RewardTransportVariant
        ):
            result.append(utxo)
    return result


def convert_cbor_to_agg_states(agg_state_utxos: Sequence[UTxO]) -> list[UTxO]:
    """Convert CBOR encoded agg state UTxOs to Python objects."""
    result: list[UTxO] = []
    for utxo in agg_state_utxos:
        if utxo.output.datum and not isinstance(utxo.output.datum, AggState):
            if utxo.output.datum.cbor:
                utxo.output.datum = AggState.from_cbor(utxo.output.datum.cbor)
                result.append(utxo)
        elif utxo.output.datum and isinstance(utxo.output.datum, AggState):
            result.append(utxo)
    return result


def filter_empty_transports(utxos: Sequence[UTxO]) -> list[UTxO]:
    """Filter UTxOs for empty reward transport states."""
    utxos_with_datum = convert_cbor_to_transports(utxos)

    return [
        utxo
        for utxo in utxos_with_datum
        if utxo.output.datum
        and isinstance(utxo.output.datum, RewardTransportVariant)
        and isinstance(utxo.output.datum.datum, NoRewards)
    ]


def filter_pending_transports(utxos: Sequence[UTxO]) -> list[UTxO]:
    """Filter UTxOs for pending reward consensus states."""
    utxos_with_datum = convert_cbor_to_transports(utxos)

    pending_transports = [
        utxo
        for utxo in utxos_with_datum
        if utxo.output.datum
        and isinstance(utxo.output.datum, RewardTransportVariant)
        and isinstance(utxo.output.datum.datum, RewardConsensusPending)
    ]
    pending_transports.sort(
        key=lambda utxo: utxo.output.datum.datum.aggregation.message.timestamp
    )

    return pending_transports


def filter_valid_agg_states(utxos: Sequence[UTxO], current_time: int) -> list[UTxO]:
    """Filter UTxOs for empty or expired aggregation states."""
    utxos_with_datum = convert_cbor_to_agg_states(utxos)

    return [
        utxo
        for utxo in utxos_with_datum
        if utxo.output.datum
        and isinstance(utxo.output.datum, AggState)
        and (
            utxo.output.datum.price_data.is_empty  # Empty state
            or (utxo.output.datum.price_data.is_expired(current_time))  # Expired state
        )
    ]


def get_oracle_settings_by_policy_id(
    utxos: Sequence[UTxO], policy_id: ScriptHash
) -> tuple[OracleSettingsDatum, UTxO]:
    """Get oracle settings datum by policy ID."""
    try:
        settings_utxos = utxo_filters.filter_utxos_by_token_name(
            utxos, policy_id, "C3CS"
        )
        if not settings_utxos:
            raise StateValidationError("No oracle settings UTxO found")

        settings_utxo = settings_utxos[0]

        if settings_utxo.output.datum and not isinstance(
            settings_utxo.output.datum, OracleSettingsVariant
        ):
            settings_utxo.output.datum = OracleSettingsVariant.from_cbor(
                settings_utxo.output.datum.cbor
            )

        return settings_utxo.output.datum.datum, settings_utxo

    except Exception as e:
        raise StateValidationError(f"Failed to get oracle settings: {e}") from e


def get_reward_account_by_policy_id(
    utxos: Sequence[UTxO], policy_id: ScriptHash
) -> tuple[RewardAccountDatum, UTxO]:
    """Get reward account datum by policy ID."""
    try:
        reward_account_utxos = utxo_filters.filter_utxos_by_token_name(
            utxos, policy_id, "C3RA"
        )
        if not reward_account_utxos:
            raise StateValidationError("No reward account UTxO found")

        reward_account_utxo = reward_account_utxos[0]

        if reward_account_utxo.output.datum and not isinstance(
            reward_account_utxo.output.datum, RewardAccountVariant
        ):
            reward_account_utxo.output.datum = RewardAccountVariant.from_cbor(
                reward_account_utxo.output.datum.cbor
            )

        return reward_account_utxo.output.datum.datum, reward_account_utxo

    except Exception as e:
        raise StateValidationError(f"Failed to get reward account: {e}") from e


def find_transport_pair(
    utxos: Sequence[UTxO], policy_id: ScriptHash, current_time: int
) -> tuple[UTxO, UTxO]:
    """Find empty transport and agg state pair (empty or expired)."""
    try:
        # Find empty transports
        transports = filter_empty_transports(
            utxo_filters.filter_utxos_by_token_name(utxos, policy_id, "C3RT")
        )
        if not transports:
            raise StateValidationError("No empty transport UTxO found")

        # Find empty or expired agg states
        agg_states = filter_valid_agg_states(
            utxo_filters.filter_utxos_by_token_name(utxos, policy_id, "C3AS"),
            current_time,
        )
        if not agg_states:
            raise StateValidationError("No valid agg state UTxO found")

        # Randomly select a pair to prevent UTxO contention
        if len(transports) == len(agg_states):
            paired = list(zip(transports, agg_states))
            return random.choice(paired)
        else:
            transport = random.choice(transports)
            agg_state = random.choice(agg_states)
            return transport, agg_state

    except Exception as e:
        raise StateValidationError(f"Failed to find UTxO pair: {e}") from e


def is_oracle_paused(settings: OracleSettingsDatum) -> bool:
    """Check if oracle is in pause period."""
    return isinstance(settings.pause_period_started_at, SomePosixTime)
