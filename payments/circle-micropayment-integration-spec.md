# Circle Developer-Controlled Wallet Micropayment Integration

## Overview

Datacents will support Circle developer-controlled wallets as an optional payout
rail alongside Nevermined. The platform creates and controls treasury and
contributor wallets, records payout intent, submits USDC transfers through Circle,
and waits for a terminal transaction state before treating a payout as complete.

This integration is intended for server-side custodial payouts. It does not imply
that data consumers or contributors control Circle wallet keys. Contributors
choose whether Datacents creates a managed payout wallet for them or supplies an
external withdrawal address.

## Payment Selection

Datacents supports a payment provider selection per contributor and payout:

```text
payment_provider: nevermined | circle
payment_asset: USDC
payment_environment: TESTNET | MAINNET
```

Nevermined remains the existing data-marketplace settlement option. Circle is
used for platform-controlled USDC treasury and automated contributor payouts.

For every payout, record:

- contributor ID (not a public wallet or identity field)
- provider
- environment
- source wallet ID
- destination wallet or address
- asset and blockchain
- amount in atomic USDC units
- idempotency key
- Circle transaction ID
- terminal state
- settlement timestamp

## Developer-Controlled Wallet Model

### Platform Wallet Set

Create one wallet set for the Datacents payout environment. Separate wallet sets
and API credentials for TESTNET and MAINNET. The wallet set owns the entity secret
used to authorize wallet operations.

Create a platform wallet for funds deposited or received for contributor payouts.
Use a separate operational wallet for treasury, compliance reserves, and
contributor disbursement.

### Contributor Wallets

On managed-wallet onboarding:

1. Create or derive a contributor wallet in Datacents's wallet set.
2. Store the Circle wallet ID and blockchain address in the contributor account
   database.
3. Encrypt any application-level mapping or metadata at rest.
4. Permit withdrawal only after account verification and destination ownership
   checks.
5. Never expose the entity secret or Circle API key to contributors or browser
   clients.

Circle wallet addresses are account identifiers. Do not treat an address as proof
of account ownership. External withdrawal destinations require explicit
confirmation and should use the platform's existing authentication and
verification controls.

## USDC and Chain Configuration

USDC contract addresses are chain-specific and must not be hardcoded in application
code. Supply `CIRCLE_USDC_TOKEN_ADDRESS` as deployment configuration.

Example testnet setup:

```text
CIRCLE_ENVIRONMENT=TESTNET
CIRCLE_BLOCKCHAIN=ARC-TESTNET
CIRCLE_USDC_TOKEN_ADDRESS=<Circle's Arc Testnet USDC contract address>
```

Before mainnet:

- Create and register separate mainnet credentials.
- Generate and register the entity secret through the Circle Console.
- Require explicit confirmation of the mainnet chain, USDC contract, source
  wallet, destination, and amount.
- Fund EOA wallets with the required gas asset. Prefer SCA with Gas Station on
  supported L2 deployments; follow Circle's latest supported-chain guidance.
- Warn before transfers over $100 USDC.
- Apply allowlists and application-level transaction limits.

## Required Deployment Credentials

Supply these variables through a deployment secret store, CI/CD secret injection,
or a deployment `.env` file:

| Variable | Purpose |
| --- | --- |
| `CIRCLE_ENVIRONMENT` | `TESTNET` or `MAINNET`; never mix credentials or wallet IDs across environments |
| `CIRCLE_API_KEY` | Circle Developer API key, in `PREFIX:ID:SECRET` format |
| `CIRCLE_ENTITY_SECRET` | 32-byte hexadecimal entity secret used to authorize signing |
| `CIRCLE_WALLET_SET_ID` | Developer-controlled wallet-set ID |
| `CIRCLE_PLATFORM_WALLET_ID` | Circle ID for the platform payout wallet |
| `CIRCLE_PLATFORM_WALLET_ADDRESS` | Source payout wallet address |
| `CIRCLE_BLOCKCHAIN` | Circle chain identifier, including testnet suffix where applicable |
| `CIRCLE_USDC_TOKEN_ADDRESS` | USDC contract address for the selected chain |
| `CIRCLE_WEBHOOK_ENDPOINT` | Optional public HTTPS transaction notification endpoint |
| `CIRCLE_WEBHOOK_SECRET` | Optional webhook verification secret |

Do not place credentials in Ossie models, source SQL, Docker images, frontend
configuration, logs, telemetry, or source control.

Use [config/circle.env.example](../config/circle.env.example) as the deployment
shape. Validate it before application startup:

```bash
python3 scripts/validate_circle_config.py
```

The validator does not print credentials. It validates environment separation,
hex entity-secret format, Circle API-key shape, EVM addresses, and the presence
of required wallet configuration.

## Entity-Secret Lifecycle

1. Generate the entity secret in Circle's secure configurator or approved SDK flow.
2. Register the entity secret through Circle before wallet operations.
3. Store the plain entity secret only in a deployment secret manager.
4. Store Circle's recovery file outside the repository and restrict access.
5. Rotate the entity secret according to Circle's entity-secret management flow.
6. Test recovery and rotation in TESTNET before mainnet use.

Never register a mainnet entity secret automatically. Mainnet entities are
generated, registered, and recovered by authorized platform operators.

## Payout Flow

1. Calculate each contributor share in exact integer atomic USDC units.
2. Aggregate payouts below the configured minimum or batch interval.
3. Obtain the destination wallet ID or external address.
4. Verify the destination and selected chain match the payout configuration.
5. Generate a UUID v4 idempotency key for the transfer.
6. Estimate fees and ensure the source wallet has enough funds and gas.
7. Call Circle's `createTransaction` SDK operation.
8. Track the transaction through a webhook or polling.
9. Accept only `COMPLETE` as success.
10. Record `FAILED`, `DENIED`, `CANCELLED`, or `STUCK` as failed and alert
    operators rather than silently retrying.

Terminal states should be handled according to Circle's asynchronous transaction
lifecycle. Do not infer final success from `CONFIRMED`; it is not terminal.

## Batching and Micropayments

Accumulate payouts below the configured threshold and submit batched disbursements
when the configured batch interval or minimum threshold is reached.

Example policy:

```text
minimum_payout_usd: 5.00
batch_interval: daily
max_transfer_usd: 100
mainnet_transfer_confirmation_required: true
```

Use separate idempotency keys for each destination. A batch operation must not
reuse one idempotency key for independent payouts.

## Webhooks

Register a public HTTPS webhook endpoint and verify Circle's
`X-Circle-Signature` and `X-Circle-Key-Id` headers. Store the verification secret
outside source control.

Webhook events may arrive out of order or more than once. Process only a terminal
transaction state and de-duplicate by Circle transaction ID.

## Security Controls

- Never return API keys or entity secrets from a server endpoint.
- Use application allowlists and destination limits before calls to Circle.
- Use least-privilege deployment secrets and rotate Circle credentials.
- Use separate test and live API keys, wallet sets, wallets, and entity secrets.
- Verify addresses and chain identifiers before every transfer.
- Generate idempotency keys with UUID v4.
- Wait for terminal states before marking a payout settled.
- Enforce KYC, AML, sanctions, withdrawal, and tax policy at the Datacents layer.
- Add Circle webhook signature verification before any payout state update.
- Log Circle transaction IDs and wallet IDs, not secret material.

## Implementation Library

The server should use Circle's official
`@circle-fin/developer-controlled-wallets` Node.js SDK or Circle's Python SDK,
rather than implementing raw signing or entity-secret encryption.

The SDK handles entity-secret ciphertext, idempotency defaults, signing
authorization, and API request formatting. Application code must still validate
destination, amount, chain, and token values and enforce Datacents business
rules.

## Deployment

### Docker or generic hosts

Inject the variables listed above at process startup. Mount a secret file only
when the runtime cannot consume environment variables.

### Kubernetes

Create a Kubernetes Secret or CSI-backed secret for the Circle credentials.
Reference it using `secretKeyRef`; do not put values in a ConfigMap or Helm values
file committed to Git.

Example:

```yaml
env:
  - name: CIRCLE_API_KEY
    valueFrom:
      secretKeyRef:
        name: datacents-circle
        key: CIRCLE_API_KEY
  - name: CIRCLE_ENTITY_SECRET
    valueFrom:
      secretKeyRef:
        name: datacents-circle
        key: CIRCLE_ENTITY_SECRET
```

Use a separate `datacents-circle-testnet` and `datacents-circle-mainnet` secret
so environment separation is explicit.

## References

- [Circle Developer-Controlled Wallets](https://developers.circle.com/wallets/dev-controlled)
- [Create a Developer-Controlled Wallet](https://developers.circle.com/wallets/dev-controlled/create-your-first-wallet.md)
- [Transfer Tokens Across Wallets](https://developers.circle.com/wallets/dev-controlled/transfer-tokens-across-wallets.md)
