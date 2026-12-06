# Security

## Signing-key withdrawal

The manager trusts the rclone signing key embedded in its bundled manifest, `manager.yaml`.

If the key is reported compromised, revoked or no longer authorised by upstream, maintainers must:

- Suspend releases of the manager that authorise the affected key.
- Publish a security advisory identifying the affected manager versions.
- Advise users to suspend installation and restoration operations using those versions.
- Independently authenticate any replacement signing key.
- Release an updated manager that withdraws trust from the affected key.
- Revalidate affected release archives where appropriate.

Automatic upstream revocation detection is planned but is not implemented in version 0.1.0.
