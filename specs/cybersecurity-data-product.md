# Cyber Security Data Product Specification

Ossie semantic model: [cybersecurity-data-product.ossie.yaml](cybersecurity-data-product.ossie.yaml)

## Overview
The Cyber Security Data Product captures network security events, intrusion attempts, vulnerability scans, and device compromise indicators from residential and small business networks monitored via Home Assistant. This data enables threat intelligence, attack pattern analysis, and security research without exposing sensitive personal information.

## Data Sources
- Home Assistant security integrations
- Network monitoring tools (Pi-hole, AdGuard Home, pfSense)
- Firewall logs
- Intrusion detection systems (Suricata, Snort)
- Security cameras (motion detection, failed auth attempts)
- Smart lock access attempts
- IoT device behavior monitoring
- VPN connection logs
- Router/gateway security logs

## Data Schema

### Network Security Events
```json
{
  "event_id": "uuid",
  "contributor_id": "hashed_user_id",
  "timestamp": "ISO8601 datetime",
  "event_type": "port_scan|brute_force|malware_connection|ddos_attempt|exploit_attempt|suspicious_traffic|unauthorized_access",
  "severity": "low|medium|high|critical",
  "source": {
    "ip_prefix": "first 2 octets + .x.x (e.g., 192.168.x.x)",
    "country": "ISO country code (if external)",
    "asn": "integer (if external)",
    "is_internal": "boolean",
    "device_type": "iot|mobile|computer|router|camera|unknown"
  },
  "destination": {
    "ip_prefix": "first 2 octets + .x.x",
    "port": "integer",
    "protocol": "tcp|udp|icmp|other",
    "service": "http|https|ssh|rdp|smtp|dns|etc"
  },
  "attack_metadata": {
    "attack_type": "string (enumerated)",
    "attack_signature_id": "string (CVE, MITRE ATT&CK ID, etc.)",
    "attack_category": "reconnaissance|exploitation|lateral_movement|exfiltration|impact",
    "payload_hash": "sha256 (if applicable)",
    "packet_count": "integer",
    "byte_count": "integer"
  },
  "detection_metadata": {
    "detection_method": "signature|anomaly|behavioral|reputation",
    "detector": "firewall|ids|router|custom",
    "confidence_score": "float (0-1)",
    "false_positive_likelihood": "low|medium|high"
  },
  "response_action": {
    "action_taken": "blocked|allowed|logged|quarantined",
    "automated": "boolean",
    "rule_id": "string"
  },
  "location": {
    "country": "string",
    "state_province": "string",
    "timezone": "string",
    "network_type": "residential|small_business|home_office"
  }
}
```

### IoT Device Security Events
```json
{
  "event_id": "uuid",
  "contributor_id": "hashed_user_id",
  "timestamp": "ISO8601 datetime",
  "event_type": "unauthorized_access|firmware_vulnerability|default_credentials|insecure_communication|unexpected_behavior",
  "device": {
    "device_category": "camera|lock|thermostat|speaker|hub|sensor|appliance|tv|other",
    "manufacturer": "string (anonymized hash for rare manufacturers)",
    "model_category": "budget|midrange|premium",
    "firmware_version_hash": "sha256",
    "age_months": "integer"
  },
  "vulnerability": {
    "vulnerability_type": "auth_bypass|injection|overflow|misconfiguration|weak_encryption",
    "cve_id": "string (if known)",
    "cvss_score": "float (0-10)",
    "exploited": "boolean"
  },
  "behavioral_anomaly": {
    "anomaly_type": "unusual_traffic|unexpected_connection|config_change|data_exfiltration",
    "baseline_deviation_score": "float (0-1)",
    "traffic_destination_country": "string (if outbound)",
    "data_volume_mb": "float"
  }
}
```

### Authentication & Access Control Events
```json
{
  "event_id": "uuid",
  "contributor_id": "hashed_user_id",
  "timestamp": "ISO8601 datetime",
  "event_type": "failed_login|successful_login|lockout|credential_stuffing|password_spray",
  "access_method": "web|ssh|api|mobile_app|vpn|physical_lock",
  "device_type": "lock|camera|router|nas|home_assistant|vpn_server",
  "authentication": {
    "auth_type": "password|mfa|biometric|key|token|none",
    "attempt_count": "integer",
    "success": "boolean",
    "lockout_triggered": "boolean"
  },
  "source": {
    "ip_prefix": "first 2 octets + .x.x",
    "country": "ISO country code",
    "is_tor": "boolean",
    "is_vpn": "boolean",
    "is_known_device": "boolean"
  },
  "context": {
    "time_since_last_access_hours": "float",
    "unusual_time": "boolean (access outside normal patterns)",
    "unusual_location": "boolean"
  }
}
```

### Malware & Threat Intelligence Events
```json
{
  "event_id": "uuid",
  "contributor_id": "hashed_user_id",
  "timestamp": "ISO8601 datetime",
  "threat_type": "malware|ransomware|trojan|botnet|cryptominer|phishing|c2_communication",
  "detection_source": "dns_filter|url_filter|file_scan|network_behavior",
  "malware_family": "string (if identified)",
  "ioc": {
    "domain_hash": "sha256 (if domain-based)",
    "ip_prefix": "first 2 octets (if IP-based)",
    "file_hash": "sha256 (if file-based)",
    "url_category": "string"
  },
  "impact": {
    "devices_affected": "integer",
    "data_encrypted": "boolean",
    "data_exfiltrated": "boolean (suspected)",
    "service_disrupted": "boolean"
  },
  "remediation": {
    "action_taken": "blocked|quarantined|cleaned|monitored",
    "successful": "boolean",
    "time_to_remediation_minutes": "integer"
  }
}
```

## Data Collection Frequency
- **Real-time**: Critical events (critical severity) sent immediately
- **Near real-time**: High severity events batched every 1 minute
- **Batch**: Medium/low severity events batched every 5 minutes
- **Maximum batch size**: 500 events

## Privacy Considerations

### Critical Privacy Rules
- **NO full IP addresses** - only prefixes or anonymized
- **NO usernames** - only event metadata
- **NO passwords or credentials** - ever
- **NO personal data** in logs
- **NO device serial numbers** - only categorical data
- **NO exact locations** - only country/state
- **NO file contents** - only hashes

### Data Anonymization
- User IDs hashed with salt
- IP addresses truncated to /16 (first 2 octets)
- Device identifiers hashed
- Timestamps rounded to nearest minute
- MAC addresses never collected
- Internal network topology obscured

### Legal & Ethical Considerations
- **No offensive security data**: Platform does not facilitate attacks
- **Defensive research only**: Data used for protection, not exploitation
- **Responsible disclosure**: New vulnerabilities reported to vendors
- **No hack-back**: No data supporting unauthorized access to attacker systems
- **Law enforcement cooperation**: Illegal activity may be reported

### User Controls
- Opt-in only with explicit security event consent
- Granular control over event types shared
- Pause/resume at any time
- Delete all data on request
- View all events before submission (review mode)

### Data Retention
- Event-level data: 2 years
- Threat intelligence indicators: 5 years
- Aggregated statistics: indefinite
- Deleted user data: purged within 7 days

## Use Cases

### Primary Use Cases
1. **Threat Intelligence Feeds**: Real-world attack patterns from residential networks
2. **IoT Vulnerability Research**: Identify insecure devices and common vulnerabilities
3. **Attack Attribution**: Analyze attack sources, methods, and targets
4. **Security Product Development**: Improve firewalls, IDS/IPS, antivirus products
5. **Zero-Day Detection**: Identify novel attack patterns
6. **Geographic Threat Mapping**: Understand regional security risks
7. **Botnet Detection**: Identify compromised devices and C2 infrastructure
8. **Security Awareness**: Understand real-world threat landscape

### Data Consumers
- Security research organizations
- Threat intelligence platforms (Recorded Future, Shodan, GreyNoise)
- Antivirus/endpoint security vendors
- Firewall and network security vendors
- IoT device manufacturers
- Security Operations Centers (SOCs)
- Academic researchers
- Government cybersecurity agencies (CISA, NCSC, etc.)
- Bug bounty platforms

## Pricing Model

### Payment to Contributors
- **Base rate**: $0.005 per security event (highest rate due to value)
- **Optional payout rail**: USDC via Circle developer-controlled wallets
- **Payout environments**: Circle TESTNET for development and Circle MAINNET for production
- **Bonus multipliers**:
  - Critical severity events: 2.0x
  - High severity events: 1.5x
  - Novel attack patterns (first reporter): 3.0x
  - Multiple detection sources: 1.3x
  - High confidence (low false positive): 1.2x
- **Special rewards**:
  - First to report zero-day: $500-$5000 bonus
  - Major botnet detection: $100-$1000 bonus
- **Minimum payout**: $5.00 monthly
- **Average earnings**: $20-100/month (varies by threat exposure)

### Payment from Data Consumers
- **Query-based pricing**:
  - Per 1000 events: $2.00 (highest per-event cost)
  - Threat intelligence feed subscription: $1000-5000/month
  - Custom threat reports: $500-10,000
  - Real-time event stream: $2000/month per threat category
- **Subscription tiers**:
  - Basic: $2000/month - Up to 10k events
  - Professional: $10,000/month - Up to 100k events
  - Enterprise: Custom - Unlimited with SLA and dedicated support
- **Special datasets**:
  - IoT vulnerability reports: $10,000-50,000
  - Zero-day analysis: $50,000-500,000
  - Custom research projects: Negotiated

### Revenue Split
- 70% to data contributors (highest split - highest risk/value)
- 15% to platform operations
- 10% to Nevermined protocol fees
- 5% to security education and open-source security tools

## Data Quality Requirements

### Validation Rules
- Timestamps must be valid
- Event types must match enumeration
- Severity properly classified
- IP prefixes valid format
- Required fields present
- No PII detected (automated screening)
- Attack signatures match known databases

### Quality Score Calculation
- Accuracy: Validation against known threat intelligence (40%)
- Completeness: All required fields present (25%)
- Timeliness: Events submitted within 5 minutes (20%)
- Confidence: Detection confidence scores (15%)

### False Positive Management
- Community flagging system
- Automated pattern detection for common FPs
- Quality score penalty for high FP contributors
- Validation against multiple sources

### Fraud Prevention
- Synthetic event detection
- Honeypot validation
- Cross-contributor correlation
- Rate limiting and anomaly detection
- Security researcher verification program

## Technical Requirements

### Data Submission
- Protocol: HTTPS REST API + gRPC for high-volume
- Format: JSON (compact format for efficiency)
- Max batch size: 500 events
- Authentication: OAuth 2.0 + mTLS (mutual TLS) for verified contributors
- Compression: gzip or brotli required
- Encryption: TLS 1.3 mandatory
- Rate limits: 10,000 events/hour per contributor

### Data Access
- Protocol: HTTPS REST API
- Real-time: Kafka streams, WebSocket
- Authentication: API keys with IP whitelisting
- Threat feed formats: STIX 2.1, TAXII, JSON
- Rate limits: Tier-based
- Data exports: JSON, CSV, STIX, MISP format

### Integration Requirements
- Home Assistant security add-on
- Pi-hole/AdGuard Home integration
- Firewall log parsers (pfSense, OPNsense, etc.)
- IDS/IPS integrations (Suricata, Snort)
- Custom security sensor framework
- API for third-party security tools

## Compliance & Security

### Legal Compliance
- GDPR compliant
- CCPA compliant
- Computer Fraud and Abuse Act (CFAA) compliant
- No facilitation of unauthorized access
- Mandatory reporting of serious threats to authorities

### Security Standards
- SOC 2 Type II certified
- ISO 27001 certified
- TLS 1.3 for all communications
- AES-256 encryption at rest
- Zero-knowledge proof architecture where possible
- Regular penetration testing
- Bug bounty program with responsible disclosure

### Ethical Framework
- Defensive security only
- No offensive tools or techniques
- Responsible vulnerability disclosure
- Coordination with security community
- Transparency reports
- Independent ethics review board

## Threat Intelligence Sharing

### Industry Collaboration
- Integration with ISACs (Information Sharing and Analysis Centers)
- MITRE ATT&CK framework mapping
- CVE/CWE references
- STIX/TAXII compatibility
- Threat exchange platforms (OTX, ThreatConnect, etc.)

### Attribution Policy
- No personal attribution without explicit consent
- Geographic attribution limited to country/region
- Anonymous contributor recognition (leaderboard)
- Credit for significant discoveries

## Roadmap

### Phase 1 (MVP)
- Basic network security events
- Firewall and Pi-hole integration
- Simple threat categorization
- Core payment system

### Phase 2
- IoT device security events
- Authentication failure tracking
- Enhanced threat intelligence
- Quality scoring system
- STIX/TAXII feed support

### Phase 3
- Malware detection events
- Advanced behavioral analytics
- Real-time threat feed API
- Zero-day discovery program
- Security researcher verification

### Phase 4
- ML-based threat detection
- Predictive threat intelligence
- Cross-contributor correlation
- Threat hunting tools for contributors
- Security posture scoring for contributors
- Integration with commercial SIEM platforms

### Phase 5
- Automated incident response coordination
- Threat actor profiling
- Vulnerability marketplace (responsible disclosure)
- Decentralized threat intelligence network
- Blockchain-based attestation for high-value events
