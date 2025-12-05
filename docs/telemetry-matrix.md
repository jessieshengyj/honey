# Telemetry Decision Matrix

| Data Collected                     | Value       | Invasiveness | Effort  | Decision                                                |
| ---------------------------------- | ----------- | ------------ | ------- | ------------------------------------------------------- |
| Source IP                          | Very High   | High         | Low     | ✔ Keep, but shorten raw retention + aggregate long-term |
| PTR / Reverse DNS                  | High        | Low          | Low–Med | ✔ Keep                                                  |
| Payload fields / protocol messages | Medium–High | Medium–High  | Medium  | ⚠ Keep only metadata; strip content                     |
| GeoIP Country                      | Medium      | Medium       | Low     | ✔ Keep aggregated                                       |
| ASN                                | High        | Medium       | Low     | ✔ Keep aggregated                                       |
| Canary Token ID (hashed)           | High        | Medium       | Low–Med | ⚠ Keep (hashed only)                                    |
| Honeypot region + service type     | High        | Low          | Low     | ✔ Keep                                                  |
| Latency / timing signals           | Medium      | Low          | Low–Med | ✔ Keep                                                  |
| Device or user identifiers         | Low         | High         | Medium  | ❌ Drop (not needed for honeypots)                       |
