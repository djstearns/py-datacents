# Nevermined Payment Integration Specification

## Overview
This document specifies the integration between Datacents and Nevermined protocol for decentralized, transparent payments to data contributors. Nevermined enables automated micropayments based on data usage while maintaining contributor privacy and ensuring fair compensation.

## Why Nevermined?

### Benefits
1. **Automated Micropayments**: Pay contributors per data point consumed
2. **Transparent Revenue Sharing**: Smart contracts ensure fair splits
3. **Low Transaction Costs**: Layer 2 scaling for cost-efficient micropayments
4. **Cryptographic Proof**: Immutable record of data contributions and payments
5. **Privacy Preservation**: Payments without revealing contributor identity
6. **Programmable Royalties**: Automatic, recurring payments as data is accessed
7. **Multi-chain Support**: Flexibility in payment token and blockchain

## Architecture

```
┌──────────────────┐         ┌───────────────────┐         ┌──────────────────┐
│  Data Consumer   │         │  Datacents API    │         │  Data Contributor│
│  (Purchases      │────────►│  (Orchestrates)   │────────►│  (Receives       │
│   data access)   │         │                   │         │   payment)       │
└──────────────────┘         └───────────────────┘         └──────────────────┘
         │                            │                              │
         │                            │                              │
         ▼                            ▼                              ▼
┌──────────────────────────────────────────────────────────────────────────┐
│                        Nevermined Protocol                               │
│  ┌─────────────────┐  ┌──────────────────┐  ┌─────────────────────┐   │
│  │ Smart Contracts │  │  Service Agreement│  │  Payment Conditions │   │
│  │  (Base Protocol)│  │  (Data Access)    │  │  (Escrow + Split)   │   │
│  └─────────────────┘  └──────────────────┘  └─────────────────────┘   │
└──────────────────────────────────────────────────────────────────────────┘
         │                            │                              │
         ▼                            ▼                              ▼
┌──────────────────┐         ┌───────────────────┐         ┌──────────────────┐
│  Polygon Network │         │  Ethereum Mainnet │         │  Arbitrum L2     │
│  (Micropayments) │         │  (High-value)     │         │  (Scaling)       │
└──────────────────┘         └───────────────────┘         └──────────────────┘
```

## Nevermined Core Concepts

### 1. Decentralized Data Marketplace (DDO)
Each data product is registered as a **DDO (DID Document)** with metadata:
```json
{
  "id": "did:nv:datacents:utilities:v1",
  "metadata": {
    "name": "Datacents Utilities Data Product",
    "description": "Electric and water usage data",
    "type": "dataset",
    "price": "0.001 USDC per 1000 rows",
    "license": "Commercial Use with Attribution"
  },
  "service": [
    {
      "type": "access",
      "serviceEndpoint": "https://api.datacents.io/data/utilities"
    },
    {
      "type": "compute",
      "serviceEndpoint": "https://api.datacents.io/compute"
    }
  ]
}
```

### 2. Service Execution Agreement (SEA)
When a consumer purchases access:
1. Consumer locks payment in escrow (smart contract)
2. SEA is created defining:
   - What data can be accessed
   - For how long (time-based subscription or query-based)
   - Payment amount and revenue split
3. Consumer receives access token
4. Upon completion, smart contract releases payment to contributors

### 3. Access Control
Nevermined provides **Secret Store** for access control:
- Data encrypted with key stored in Secret Store
- Access granted only after payment condition fulfilled
- No trust in centralized party required

## Payment Flow

### Flow 1: Data Consumer Purchase (Query-Based)

```
1. Consumer browses Datacents marketplace
   └─> Selects "Utilities Data Product"
   └─> Chooses query plan: 10,000 rows

2. Datacents API creates Nevermined asset
   └─> Asset ID: did:nv:datacents:utilities:query:12345
   └─> Price: 5 USDC (10,000 rows × $0.0005/row)
   └─> Payment split: 60% contributors, 25% platform, 10% Nevermined, 5% carbon offset

3. Consumer approves transaction
   └─> Wallet prompt: "Pay 5 USDC for data access"
   └─> Consumer signs transaction

4. Smart contract locks 5 USDC in escrow
   └─> Payment split calculated: 3 USDC to contributors, 1.25 to platform, etc.

5. Nevermined grants access token
   └─> Consumer receives JWT with access permissions
   └─> Token valid for specified query

6. Consumer queries data via Datacents API
   └─> API validates access token
   └─> Returns 10,000 rows from Snowflake

7. Smart contract distributes payment
   └─> 3 USDC split among contributing users (proportional to data provided)
   └─> 1.25 USDC to Datacents platform wallet
   └─> 0.5 USDC to Nevermined protocol
   └─> 0.25 USDC to carbon offset wallet
```

### Flow 2: Subscription-Based Access

```
1. Consumer purchases monthly subscription
   └─> Plan: Professional tier ($2000/month for 1M rows)

2. Smart contract created with:
   └─> Monthly recurring payment: 2000 USDC
   └─> Access limit: 1M rows/month
   └─> Auto-renewal on 1st of month

3. Consumer queries data throughout month
   └─> Each query tracked in smart contract
   └─> Running total: 450,000 rows accessed

4. At month-end, revenue split calculated
   └─> Payment distributed based on actual usage per contributor
   └─> Contributor A: 100K rows = 10% = 120 USDC
   └─> Contributor B: 50K rows = 5% = 60 USDC
   └─> ... (all contributors proportionally)

5. Next month auto-renews if consumer approves
```

### Flow 3: Real-Time Micropayments (Streaming)

```
1. Consumer subscribes to real-time data stream
   └─> Plan: $500/month for live utilities data stream

2. Smart contract with payment channel
   └─> Consumer deposits 500 USDC into payment channel
   └─> Channel allows streaming micropayments

3. Data streamed in real-time (Kafka/WebSocket)
   └─> Every 1000 events, micropayment triggered
   └─> Payment: 0.5 USDC (per 1000 events)
   └─> Off-chain transaction (Layer 2)

4. Payment channel settles periodically
   └─> Every 1 hour: batch settle on-chain
   └─> Minimizes gas fees

5. Contributors receive payments daily
   └─> Accumulated micropayments batched
   └─> Transferred to contributor wallets
```

## Smart Contract Architecture

### DataProduct Contract
```solidity
// SPDX-License-Identifier: MIT
pragma solidity ^0.8.0;

import "@nevermined-io/contracts/contracts/token/ERC20/ERC20Upgradeable.sol";
import "@nevermined-io/contracts/contracts/agreements/AgreementStoreManager.sol";

contract DatacentsDataProduct {
    struct DataProduct {
        bytes32 did;
        string name;
        uint256 pricePerRow;
        address[] contributors;
        uint256[] contributorShares; // Basis points (1/100th of %)
        uint256 platformShare;
        uint256 protocolShare;
        bool active;
    }

    mapping(bytes32 => DataProduct) public dataProducts;
    mapping(address => uint256) public pendingPayments;

    event DataProductCreated(bytes32 indexed did, string name, uint256 pricePerRow);
    event DataAccessed(bytes32 indexed did, address indexed consumer, uint256 rows);
    event PaymentDistributed(bytes32 indexed did, uint256 totalAmount);

    function createDataProduct(
        bytes32 _did,
        string memory _name,
        uint256 _pricePerRow,
        address[] memory _contributors,
        uint256[] memory _contributorShares
    ) public onlyOwner {
        require(_contributors.length == _contributorShares.length, "Length mismatch");

        dataProducts[_did] = DataProduct({
            did: _did,
            name: _name,
            pricePerRow: _pricePerRow,
            contributors: _contributors,
            contributorShares: _contributorShares,
            platformShare: 2500, // 25%
            protocolShare: 1000, // 10%
            active: true
        });

        emit DataProductCreated(_did, _name, _pricePerRow);
    }

    function purchaseAccess(bytes32 _did, uint256 _rows) public payable {
        DataProduct storage product = dataProducts[_did];
        require(product.active, "Product not active");

        uint256 totalCost = product.pricePerRow * _rows;
        require(msg.value >= totalCost, "Insufficient payment");

        // Distribute payment
        distributePayment(_did, totalCost);

        emit DataAccessed(_did, msg.sender, _rows);
    }

    function distributePayment(bytes32 _did, uint256 _amount) internal {
        DataProduct storage product = dataProducts[_did];

        // Calculate shares
        uint256 platformAmount = (_amount * product.platformShare) / 10000;
        uint256 protocolAmount = (_amount * product.protocolShare) / 10000;
        uint256 contributorAmount = _amount - platformAmount - protocolAmount;

        // Pay platform
        payable(owner()).transfer(platformAmount);

        // Pay Nevermined protocol
        payable(neverminedProtocol).transfer(protocolAmount);

        // Distribute to contributors
        for (uint256 i = 0; i < product.contributors.length; i++) {
            uint256 share = (contributorAmount * product.contributorShares[i]) / 10000;
            pendingPayments[product.contributors[i]] += share;
        }

        emit PaymentDistributed(_did, _amount);
    }

    function withdrawPayments() public {
        uint256 amount = pendingPayments[msg.sender];
        require(amount > 0, "No pending payments");

        pendingPayments[msg.sender] = 0;
        payable(msg.sender).transfer(amount);
    }
}
```

## Payment Token Options

### Primary: USDC (USD Coin)
- **Why**: Stablecoin eliminates price volatility
- **Network**: Polygon (low gas fees)
- **Benefits**: Contributors receive predictable USD value

### Alternative: ETH
- **Why**: Native Ethereum token
- **Network**: Ethereum Mainnet or Arbitrum L2
- **Benefits**: No token approval needed

### Future: Native DCENT Token
- **Why**: Platform-specific token with governance rights
- **Benefits**: Token holders vote on platform decisions
- **Staking**: Stake DCENT tokens for bonus multipliers

## Revenue Split Configuration

### Default Split (Configurable per Data Product)
```json
{
  "revenue_split": {
    "contributors": 0.60,      // 60% to data contributors
    "platform": 0.25,          // 25% to Datacents platform
    "nevermined_protocol": 0.10, // 10% to Nevermined
    "carbon_offset": 0.05      // 5% to carbon offset
  }
}
```

### Contributor Share Calculation
```python
# Proportional to data contributed in accessed dataset
def calculate_contributor_shares(query_result, total_payment):
    """
    Calculate how much each contributor earns based on
    how many rows they contributed to the result set
    """
    contributor_row_counts = {}

    # Count rows per contributor
    for row in query_result:
        contributor_id = row['contributor_id']
        contributor_row_counts[contributor_id] = \
            contributor_row_counts.get(contributor_id, 0) + 1

    total_rows = len(query_result)
    contributor_payment = total_payment * 0.60  # 60% to contributors

    # Calculate each contributor's share
    payments = {}
    for contributor_id, row_count in contributor_row_counts.items():
        share = row_count / total_rows
        payments[contributor_id] = contributor_payment * share

    return payments
```

## Implementation Steps

### Phase 1: Setup Nevermined
1. **Register with Nevermined**
   - Create organization account
   - Obtain API credentials
   - Deploy smart contracts (or use Nevermined's)

2. **Configure Networks**
   - Deploy on Polygon Mumbai (testnet)
   - Deploy on Polygon Mainnet (production)
   - Set up payment tokens (USDC)

3. **Integrate Nevermined SDK**
   ```bash
   npm install @nevermined-io/sdk
   ```

### Phase 2: Register Data Products
```javascript
import { Nevermined } from '@nevermined-io/sdk';

async function registerDataProduct() {
  const nevermined = await Nevermined.getInstance({
    nodeUri: 'https://node.nevermined.io',
    providerUri: 'https://provider.nevermined.io',
    web3Provider: web3Provider
  });

  const ddo = await nevermined.assets.create({
    metadata: {
      main: {
        name: 'Datacents Utilities Data Product',
        type: 'dataset',
        dateCreated: new Date().toISOString(),
        author: 'Datacents',
        license: 'Commercial',
        price: '0.001',
        files: []
      }
    }
  }, publisher);

  console.log('Data product DID:', ddo.id);
  return ddo.id;
}
```

### Phase 3: Implement Purchase Flow
```javascript
async function purchaseDataAccess(did, consumerAccount) {
  const nevermined = await getNeverminedInstance();

  // Get asset DDO
  const ddo = await nevermined.assets.resolve(did);

  // Consumer agrees to service agreement
  const agreementId = await nevermined.assets.order(
    did,
    consumerAccount
  );

  console.log('Agreement created:', agreementId);

  // Wait for payment confirmation
  await nevermined.agreements.conditions.lockReward(
    agreementId,
    consumerAccount
  );

  // Grant access
  const accessToken = await nevermined.assets.access(
    agreementId,
    did,
    consumerAccount
  );

  return accessToken;
}
```

### Phase 4: Payment Distribution
```javascript
async function distributePayments(agreementId, queryResult) {
  const nevermined = await getNeverminedInstance();

  // Calculate contributor shares
  const contributorShares = calculateContributorShares(queryResult);

  // Execute payment split
  const receivers = [];
  const amounts = [];

  for (const [contributorId, amount] of Object.entries(contributorShares)) {
    const walletAddress = await getContributorWallet(contributorId);
    receivers.push(walletAddress);
    amounts.push(ethers.utils.parseUnits(amount.toString(), 6)); // USDC has 6 decimals
  }

  // Release escrow with split
  await nevermined.agreements.conditions.releaseReward(
    agreementId,
    receivers,
    amounts
  );

  console.log('Payments distributed to', receivers.length, 'contributors');
}
```

## Wallet Management

### Contributor Wallet Setup
1. **Onboarding**:
   - User creates account on Datacents
   - Prompted to connect Web3 wallet (MetaMask, WalletConnect, Coinbase Wallet)
   - Wallet address stored (encrypted) in database

2. **Alternative: Custodial Wallet**:
   - For users without crypto experience
   - Datacents creates managed wallet
   - User can withdraw to external wallet anytime

3. **Wallet Verification**:
   - Sign message to prove ownership
   - Prevents wallet address spoofing

### Payment Claiming
```javascript
// Auto-claim (default): Payments automatically sent to wallet
// Manual-claim (optional): User triggers withdrawal

async function claimPayments(contributorId) {
  const contract = await getDatacentsContract();
  const pendingAmount = await contract.pendingPayments(contributorWallet);

  if (pendingAmount > minThreshold) {
    const tx = await contract.withdrawPayments({ from: contributorWallet });
    await tx.wait();
    console.log('Claimed', ethers.utils.formatUnits(pendingAmount, 6), 'USDC');
  }
}
```

## Gas Optimization

### Layer 2 Scaling
- **Use Polygon for micropayments** (<$10)
- **Use Arbitrum for mid-size** ($10-$1000)
- **Use Ethereum mainnet for large** (>$1000)

### Batching
- Accumulate small payments
- Settle batch once per day
- Minimum threshold: $5 to claim

### Payment Channels (Future)
- State channels for ultra-low latency
- Off-chain micropayments
- Periodic on-chain settlement

## Security Considerations

### Smart Contract Audits
- **Required**: Full audit by reputable firm (OpenZeppelin, Trail of Bits)
- **Bug Bounty**: $50,000 reward for critical vulnerabilities
- **Formal Verification**: Mathematically prove contract correctness

### Access Control
- Multi-sig wallet for platform funds (3-of-5 signers)
- Timelocks on critical contract updates (48 hour delay)
- Emergency pause mechanism

### Oracle Security
- Use Chainlink oracles for USDC/USD price feed
- Multiple oracle sources for redundancy
- Price deviation monitoring

## Monitoring & Analytics

### Payment Dashboard (for Contributors)
```
╔════════════════════════════════════════════╗
║  Datacents Earnings Dashboard              ║
╠════════════════════════════════════════════╣
║  Total Earned:        $127.43 (127.43 USDC)║
║  Pending Withdrawal:  $12.87               ║
║  Last Payment:        2024-11-28           ║
║                                            ║
║  This Month:          $45.20               ║
║  Avg per Day:         $1.61                ║
║                                            ║
║  By Data Product:                          ║
║    Utilities:         $89.12 (70%)         ║
║    Content:           $38.31 (30%)         ║
║    Security:          $0.00  (0%)          ║
║                                            ║
║  [Withdraw Now]  [View Transactions]       ║
╚════════════════════════════════════════════╝
```

### Transaction History
- All payments recorded on-chain (immutable)
- CSV export available
- Tax reporting integration (1099 forms)

## Compliance

### Tax Reporting
- Contributors receive 1099-MISC if >$600/year (US)
- International contributors: W-8BEN form
- Automatic reporting to IRS/tax authorities

### KYC/AML
- KYC required for withdrawals >$1000/month
- AML screening via Chainalysis
- Sanctions list checking

### Financial Regulations
- Not a securities offering (data, not equity)
- Complies with FinCEN guidance on virtual currency
- State money transmitter licenses (if required)

## Roadmap

### Q1 2025: MVP
- [x] Nevermined integration on Polygon testnet
- [x] Basic smart contracts deployed
- [x] USDC payment support
- [ ] Manual payment distribution

### Q2 2025: Automation
- [ ] Automatic payment distribution
- [ ] Custodial wallets for non-crypto users
- [ ] Payment batching and gas optimization
- [ ] Contributor earnings dashboard

### Q3 2025: Scale
- [ ] Layer 2 scaling (Arbitrum)
- [ ] Payment channels for real-time streaming
- [ ] Multi-token support (ETH, DAI)
- [ ] Cross-chain bridge

### Q4 2025: Advanced
- [ ] Native DCENT governance token
- [ ] DAO voting on revenue splits
- [ ] NFT-based data access passes
- [ ] DeFi yield farming for staked tokens

## References
- [Nevermined Documentation](https://docs.nevermined.io/)
- [Nevermined GitHub](https://github.com/nevermined-io)
- [Polygon Documentation](https://docs.polygon.technology/)
- [OpenZeppelin Contracts](https://docs.openzeppelin.com/contracts/)
