# Charli3 Oracle ODV Client SDK

Python SDK and CLI for interacting with **Charli3 ODV** multisig oracle networks on **Cardano**.

## Installation

### Requirements

- Python 3.10 or 3.11
- [Poetry](https://python-poetry.org/) (recommended)

### Install with Poetry

```bash
git clone https://github.com/Charli3-Official/odv-multisig-charli3-client-sdk.git

cd odv-multisig-charli3-client-sdk

poetry install
```

## Configuration
Create a YAML configuration file (config.yaml) with the following structure:

```yaml
network: "testnet"
  ogmios_kupo:
    ogmios_url: "ws://127.0.0.1:1337"
    kupo_url: "http://127.0.0.1:1442"


wallet:
  mnemonic: "$WALLET_MNEMONIC"

oracle_address: "addr_test1..."
policy_id: "abc123..."
odv_validity_length: 120000

nodes:
  - root_url: "https://node1.example.com"
    pub_key: "ed25519_pk1..."
  - root_url: "https://node2.example.com"
    pub_key: "ed25519_pk1..."

tokens:
  reward_token_policy: "def456..."
  reward_token_name: "544f4b454e"
```


## CLI Usage
Validate your configuration:

```bash
charli3 validate-config --config config.yaml
```

Collect feed data from oracle nodes:

```bash
charli3 feeds --config config.yaml --output feeds.json
```

Execute the full aggregation workflow:

```bash
charli3 aggregate --config config.yaml
```

Auto-submit transaction without confirmation prompt:

```bash
charli3 aggregate --config config.yaml --auto-submit
```

Use previously saved feed data:

```bash
charli3 aggregate --config config.yaml --feed-data feeds.json
```


## Programmatic Usage
```python
from charli3_odv_client import ODVClient, ODVClientConfig
from charli3_odv_client.cli.utils.shared import create_chain_query, setup_transaction_builder

# Load configuration
config = ODVClientConfig.from_yaml("config.yaml")

# Initialize components
client = ODVClient()
chain_query = create_chain_query(config)
tx_manager, tx_builder = setup_transaction_builder(config, chain_query)

# Collect feed data
node_messages = await client.collect_feed_updates(
    nodes=config.nodes,
    feed_request=feed_request
)

# Build transaction
odv_result = await tx_builder.build_odv_tx(
    node_messages=node_messages,
    signing_key=signing_key,
    change_address=change_address
)
```
