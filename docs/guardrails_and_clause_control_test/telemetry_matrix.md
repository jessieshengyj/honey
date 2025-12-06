# Telemetry Decision Matrix

| Data Collected                     | Value       | Invasiveness | Effort  | Decision                                                |
| ---------------------------------- | ----------- | ------------ | ------- | ------------------------------------------------------- |
| Source IP                          | Very High   | High         | Low     | ⚠ Keep, but shorten raw retention + aggregate long-term |
| PTR / Reverse DNS                  | High        | Low          | Low–Med | ✔ Keep                                                  |
| Payload fields / protocol messages | Medium–High | Medium–High  | Medium  | ⚠ Keep only metadata; strip content                     |
| GeoIP Country                      | Medium      | Medium       | Low     | ✔ Keep aggregated                                       |
| Exact user geolocation             | Medium      | High         | Medium  | ❌ Drop (only country-level GeoIP is needed)            |
| Autonomous System Number (ASN)     | High        | Medium       | Low     | ⚠ Keep aggregated                                       |
| Port, protocol, bytes, packets     | High        | Low          | Low     | ✔ Keep                                                  |
| Academic IP classification flag    | Medium      | Low          | Low     | ✔ Keep                                                  |
| Honeypot region + service type     | High        | Low          | Low     | ✔ Keep                                                  |
| Latency / timing signals           | Medium      | Low          | Low–Med | ✔ Keep                                                  |
| Device or user identifiers         | Low         | High         | Medium  | ❌ Drop (not needed for honeypots)                      |
| Whether the IP is excluded         | High        | Low          | Low     | ✔ Keep                                                  |
| CloudWatch Logs metadata unrelated to VPC flows | Low | Low     | Low     | ❌ Drop                                                 |
