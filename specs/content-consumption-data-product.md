# Content Consumption Data Product Specification

Ossie semantic model: [content-consumption-data-product.ossie.yaml](content-consumption-data-product.ossie.yaml)

## Overview
The Content Consumption Data Product captures media viewing, listening, and interaction patterns from smart home devices and media platforms integrated with Home Assistant. This data enables content recommendation optimization, advertising effectiveness analysis, and media consumption trend research.

## Data Sources
- Plex Media Server
- Amazon Alexa/Echo devices
- Google Home/Nest devices
- Apple TV
- Roku
- Spotify integration
- YouTube integration
- Smart TV integrations
- Gaming consoles (via Home Assistant)

## Data Schema

### Media Playback Events
```json
{
  "event_id": "uuid",
  "contributor_id": "hashed_user_id",
  "timestamp": "ISO8601 datetime",
  "event_type": "play|pause|stop|skip|seek|complete",
  "media_type": "movie|tv_show|music|podcast|audiobook|youtube|game",
  "platform": "plex|alexa|google_home|spotify|youtube|netflix|etc",
  "content_metadata": {
    "genre": "string (category only, not specific title)",
    "content_rating": "G|PG|PG-13|R|TV-Y|TV-PG|TV-14|TV-MA|E|T|M|etc",
    "release_decade": "1990s|2000s|2010s|2020s",
    "language": "ISO 639-1 code",
    "duration_seconds": "integer (total content length)",
    "is_live": "boolean",
    "content_hash": "sha256 (anonymized identifier)"
  },
  "playback_metadata": {
    "playback_duration_seconds": "integer",
    "completion_percentage": "float (0-100)",
    "device_type": "tv|speaker|mobile|web|console",
    "audio_quality": "low|medium|high|lossless",
    "video_quality": "sd|hd|fhd|4k|8k (if applicable)",
    "playback_speed": "float (1.0 = normal)"
  },
  "context": {
    "time_of_day": "morning|afternoon|evening|night",
    "day_of_week": "monday|tuesday|...|sunday",
    "is_weekend": "boolean",
    "device_room": "living_room|bedroom|kitchen|office|etc (optional)"
  },
  "demographic": {
    "age_range": "18-24|25-34|35-44|45-54|55-64|65+ (optional)",
    "household_size": "1|2|3|4|5+ (optional)",
    "country": "string",
    "timezone": "string"
  }
}
```

### Voice Assistant Interaction Events
```json
{
  "event_id": "uuid",
  "contributor_id": "hashed_user_id",
  "timestamp": "ISO8601 datetime",
  "assistant_type": "alexa|google_assistant|siri",
  "interaction_type": "query|command|conversation|shopping|smart_home_control",
  "domain": "music|weather|news|shopping|smart_home|knowledge|timer|alarm|etc",
  "intent_category": "play_media|get_info|control_device|set_reminder|shop|etc",
  "success": "boolean",
  "follow_up": "boolean (was this a follow-up to previous query)",
  "context": {
    "time_of_day": "morning|afternoon|evening|night",
    "day_of_week": "monday|tuesday|...|sunday",
    "device_room": "living_room|bedroom|kitchen|office|etc (optional)"
  },
  "demographic": {
    "age_range": "18-24|25-34|35-44|45-54|55-64|65+ (optional)",
    "household_size": "1|2|3|4|5+ (optional)",
    "country": "string",
    "timezone": "string"
  }
}
```

### Content Discovery Events
```json
{
  "event_id": "uuid",
  "contributor_id": "hashed_user_id",
  "timestamp": "ISO8601 datetime",
  "discovery_method": "browse|search|recommendation|autoplay|notification",
  "platform": "string",
  "resulted_in_playback": "boolean",
  "time_to_decision_seconds": "integer (time from discovery to play/skip)"
}
```

## Data Collection Frequency
- **Real-time**: Events sent as they occur (play, pause, stop)
- **Batch**: Events can be batched up to 100 events or 5 minutes
- **Session-based**: Related events grouped by session ID

## Privacy Considerations

### Critical Privacy Rules
- **NO specific content titles, artist names, or show names** are collected
- Only generalized categories and metadata (genre, decade, rating)
- Content identified by anonymized hash for deduplication
- No voice recordings or transcripts collected
- No search query text captured (only intent categories)

### Data Anonymization
- User IDs hashed with salt
- IP addresses not collected
- Device serial numbers not collected
- Content hashed to prevent reverse lookup
- Room names generalized (bedroom, kitchen, etc.)

### User Controls
- Opt-in by platform (users can share Plex but not Alexa)
- Blacklist specific devices from reporting
- Pause/resume at any time
- Delete historical data on request
- No data collected from child profiles (under 13)

### Data Retention
- Event-level data: 3 years
- Aggregated analytics: indefinite
- Deleted user data: purged within 30 days

## Use Cases

### Primary Use Cases
1. **Content Recommendation Optimization**: Improve ML recommendation algorithms
2. **Advertising Effectiveness**: Understand content consumption patterns for targeting
3. **Content Production Decisions**: Inform what types of content to produce
4. **Platform Usage Analytics**: Understand cross-platform viewing behavior
5. **Voice Assistant Improvement**: Identify common intent patterns and failure modes
6. **Peak Usage Planning**: Infrastructure capacity planning for streaming services
7. **Generational Trends**: Compare consumption patterns across age groups
8. **Second Screen Behavior**: Understand multi-device usage patterns

### Data Consumers
- Streaming platforms (Netflix, Hulu, Disney+, etc.)
- Content production studios
- Advertising agencies and networks
- Media research firms
- Voice assistant developers (Amazon, Google, Apple)
- Market research companies
- Academic researchers studying media consumption

## Pricing Model

### Payment to Contributors
- **Base rate**: $0.002 per media event
- **Base rate**: $0.001 per voice interaction event
- **Optional payout rail**: USDC via Circle developer-controlled wallets
- **Payout environments**: Circle TESTNET for development and Circle MAINNET for production
- **Bonus multipliers**:
  - Multiple platforms shared: 1.4x
  - Demographic info provided: 1.3x
  - High engagement (>50 events/week): 1.2x
  - Data completeness > 95%: 1.2x
- **Minimum payout**: $5.00 (accumulated monthly)
- **Average contributor earnings**: $15-40/month (estimated)

### Payment from Data Consumers
- **Query-based pricing**:
  - Per 1000 events: $1.00
  - Aggregated reports (genre trends, etc.): $100-1000
  - Real-time event stream: $500/month per demographic segment
- **Subscription tiers**:
  - Basic: $1000/month - Up to 50k events
  - Professional: $5000/month - Up to 500k events
  - Enterprise: Custom pricing - Unlimited with SLA
- **Custom datasets**: One-time fees from $5,000-$100,000

### Revenue Split
- 65% to data contributors (higher due to privacy sensitivity)
- 20% to platform operations
- 10% to Nevermined protocol fees
- 5% to privacy advocacy/digital rights organizations

## Data Quality Requirements

### Validation Rules
- Timestamps must be valid and reasonable
- Event types must match defined enumeration
- Required fields must be present
- Playback duration cannot exceed content duration + 10%
- Completion percentage must be 0-100
- No duplicate events (same event_id)

### Quality Score Calculation
- Completeness: All required fields present (40%)
- Consistency: Events follow logical patterns (30%)
- Timeliness: Events submitted within 1 hour (20%)
- Accuracy: Metadata validation (10%)

### Fraud Detection
- Unusual activity patterns flagged (e.g., 100 movies/day)
- Automated bot detection
- Content hash validation
- Device fingerprinting for anomaly detection

## Technical Requirements

### Data Submission
- Protocol: HTTPS REST API + WebSocket for real-time
- Format: JSON
- Max batch size: 100 events
- Authentication: OAuth 2.0 via Home Assistant
- Compression: gzip required for batches
- Rate limits: 1000 events/minute per contributor

### Data Access
- Protocol: HTTPS REST API
- Real-time streaming: Kafka/WebSocket
- Authentication: API keys + OAuth 2.0
- Rate limits: Based on subscription tier
- Data formats: JSON, CSV, Parquet
- Aggregation levels: Raw events, hourly, daily, weekly, monthly

### Integration Requirements
- Home Assistant custom component
- Platform-specific integrations:
  - Plex: Via Plex API
  - Alexa: Via Alexa Media Player custom component
  - Google Home: Via Google Cast integration
  - Spotify: Via Spotify API
  - Smart TVs: Via platform APIs

## Compliance

### Legal Requirements
- COPPA compliant (no data from children under 13)
- GDPR compliant
- CCPA compliant
- Video Privacy Protection Act (VPPA) compliant
- No PII collection
- Explicit informed consent required

### Content Rights
- No copyrighted content identification
- No DRM circumvention
- Generic metadata only
- Platform terms of service respected

### Security
- TLS 1.3 for all transmission
- AES-256 encryption at rest
- Zero-knowledge architecture (platform cannot reverse-identify content)
- Regular security audits
- Bug bounty program

## Ethical Considerations

### Transparency
- Clear disclosure of what data is collected
- Real-time dashboard showing contributor's own data
- Annual transparency report on data usage

### Fair Compensation
- Contributors own their data
- Transparent pricing model
- Ability to negotiate higher rates for rare demographics
- No data sold without contributor payment

### Bias Mitigation
- Diverse contributor base recruitment
- Geographic representation targets
- Age demographic balancing
- Bias warnings on datasets

## Roadmap

### Phase 1 (MVP)
- Plex integration only
- Basic media playback events
- Simple genre categorization
- Basic payment system

### Phase 2
- Alexa integration
- Voice interaction events
- Multi-platform support
- Enhanced quality scoring

### Phase 3
- Google Home, Spotify integration
- Content discovery events
- Real-time streaming API
- Advanced analytics for contributors
- Family account support with privacy controls

### Phase 4
- Gaming console integration
- Cross-platform session tracking
- Predictive analytics
- API marketplace for third-party integrations
