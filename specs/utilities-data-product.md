# Utilities Data Product Specification

Ossie semantic model: [utilities-data-product.ossie.yaml](utilities-data-product.ossie.yaml)

## Overview
The Utilities Data Product captures residential and commercial energy and water consumption data from Home Assistant connected devices. This data enables energy analytics, grid optimization, demand forecasting, and sustainability research.

## Data Sources
- Electric meters (smart meters, CT clamps, Shelly devices, etc.)
- Water flow sensors
- Home Assistant energy dashboard integration
- Utility company integrations (via Home Assistant)

## Data Schema

### Electric Usage Events
```json
{
  "event_id": "uuid",
  "contributor_id": "hashed_user_id",
  "timestamp": "ISO8601 datetime",
  "reading_type": "instantaneous|cumulative",
  "power_w": "float",
  "energy_kwh": "float",
  "voltage_v": "float (optional)",
  "current_a": "float (optional)",
  "power_factor": "float (optional)",
  "grid_import_kwh": "float (optional)",
  "grid_export_kwh": "float (optional)",
  "solar_production_kwh": "float (optional)",
  "battery_charge_kwh": "float (optional)",
  "location": {
    "country": "string",
    "state_province": "string",
    "postal_code_prefix": "string (first 3 digits only)",
    "timezone": "string"
  },
  "device_metadata": {
    "device_type": "string",
    "manufacturer": "string",
    "circuit_name": "string (optional)"
  }
}
```

### Water Usage Events
```json
{
  "event_id": "uuid",
  "contributor_id": "hashed_user_id",
  "timestamp": "ISO8601 datetime",
  "reading_type": "instantaneous|cumulative",
  "flow_rate_lpm": "float",
  "volume_liters": "float",
  "location": {
    "country": "string",
    "state_province": "string",
    "postal_code_prefix": "string (first 3 digits only)",
    "timezone": "string"
  },
  "device_metadata": {
    "device_type": "string",
    "manufacturer": "string",
    "fixture_type": "string (optional)"
  }
}
```

## Data Collection Frequency
- **Electric**: 1-15 minute intervals (configurable by user)
- **Water**: Event-based or 5-minute intervals
- **Default**: 5 minute intervals to balance data granularity with contributor storage costs

## Privacy Considerations

### Data Anonymization
- User IDs are hashed with salt before transmission
- No personally identifiable information (PII) collected
- Location limited to postal code prefix (first 3 digits) + state/country
- No exact addresses or GPS coordinates

### User Controls
- Opt-in only system
- Users can pause/resume data contribution at any time
- Users can request data deletion (right to be forgotten)
- Granular control over which circuits/devices to share

### Data Retention
- Raw event data: 7 years
- Aggregated data: indefinite
- Deleted user data: purged within 30 days

## Use Cases

### Primary Use Cases
1. **Grid Load Forecasting**: Utility companies predict demand patterns
2. **Renewable Energy Analysis**: Solar production vs consumption patterns
3. **Energy Efficiency Research**: Identify consumption patterns and optimization opportunities
4. **Time-of-Use Optimization**: Analyze peak/off-peak usage for rate optimization
5. **Water Conservation**: Identify leak patterns and conservation opportunities
6. **Demand Response Programs**: Support load balancing initiatives

### Data Consumers
- Utility companies
- Energy research institutions
- Smart grid operators
- Sustainability consultants
- Government energy agencies
- IoT device manufacturers

## Pricing Model

### Payment to Contributors
- **Base rate**: $0.001 per data point uploaded
- **Optional payout rail**: USDC via Circle developer-controlled wallets
- **Payout environments**: Circle TESTNET for development and Circle MAINNET for production
- **Bonus multipliers**:
  - High-resolution data (< 5 min intervals): 1.5x
  - Solar production data included: 1.3x
  - Water data included: 1.2x
  - Data quality score > 95%: 1.2x
- **Minimum payout**: $5.00 (accumulated monthly)

### Payment from Data Consumers
- **Query-based pricing**:
  - Per 1000 rows retrieved: $0.50
  - Per aggregated dataset (monthly/yearly): $50-500 depending on scope
  - Real-time data stream: $200/month per location cluster
- **Subscription tiers**:
  - Basic: $500/month - Up to 100k rows
  - Professional: $2000/month - Up to 1M rows
  - Enterprise: Custom pricing - Unlimited with SLA

### Revenue Split
- 60% to data contributors
- 25% to platform operations
- 10% to Nevermined protocol fees
- 5% to carbon offset programs

## Data Quality Requirements

### Validation Rules
- Timestamps must be valid and within reasonable bounds (not future, not > 10 years old)
- Power readings must be non-negative and < 50kW for residential
- Water flow must be non-negative and < 100 LPM for residential
- Required fields must be present
- Duplicate events (same timestamp + contributor) rejected

### Quality Score Calculation
- Completeness: % of expected data points received
- Consistency: Variance analysis for outlier detection
- Timeliness: Data submitted within 1 hour of event
- Accuracy: Validation against expected ranges

### Data Quality Incentives
- Contributors with quality score < 70% receive 50% payment
- Contributors with quality score 70-90% receive 100% payment
- Contributors with quality score > 90% receive bonus multiplier

## Technical Requirements

### Data Submission
- Protocol: HTTPS REST API
- Format: JSON (batch uploads supported)
- Max batch size: 1000 events
- Authentication: OAuth 2.0 with Home Assistant integration
- Compression: gzip supported

### Data Access
- Protocol: HTTPS REST API + Snowflake data share
- Authentication: API keys + OAuth 2.0
- Rate limits: Based on subscription tier
- Data export formats: JSON, CSV, Parquet

## Compliance
- GDPR compliant (EU users)
- CCPA compliant (California users)
- SOC 2 Type II certification required
- Data encrypted in transit (TLS 1.3) and at rest (AES-256)

## Roadmap

### Phase 1 (MVP)
- Electric usage data collection (basic schema)
- Simple pricing model
- Basic authentication

### Phase 2
- Water usage integration
- Enhanced solar/battery tracking
- Quality score system

### Phase 3
- Gas usage tracking
- HVAC performance data
- Advanced analytics dashboard for contributors
