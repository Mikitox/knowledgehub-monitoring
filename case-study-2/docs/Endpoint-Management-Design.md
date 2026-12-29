# Knowledge Hub — Intune endpoint management design

**Task 4 / REQ-S2P2-07 | Proposed configuration; no tenant changes made**

The library needs consistent management of staff workstations, including when staff are outside the building. The existing on-premises AD and file-sharing services must keep working. The design covers the ten staff PCs in the case context; the five public-use PCs are excluded from this first staff pilot and require a separate locked-down shared-device design.

## Enrollment and assignment

The initial pilot is one approved, non-production Windows 11 device and one licensed test user. Proposed groups: `KH-Staff-Pilot-Users` (enrollment scope) and `KH-Staff-Pilot-Devices` (policy assignment). After a successful pilot, a separate `KH-Staff-Managed-Devices` group can receive the approved production policies.

For a new pilot device, use Microsoft Entra join and automatic MDM enrollment only if the school tenant supplies appropriate Intune and Entra licensing and the appropriate administrator approves the scoped configuration. Set MDM user scope to the pilot user group; do not change the entire tenant. Existing domain-joined staff PCs should not be rejoined or wiped just to demonstrate enrollment. Evaluate hybrid Entra join or a controlled migration after validating identity synchronisation, the AD file-share access test and rollback. The current implementation of those identity prerequisites has not been verified.

## Proposed configuration profiles

| Profile | Suggested settings | Reason / test |
| --- | --- | --- |
| KH-Staff-DiskEncryption | Windows endpoint security disk encryption / BitLocker profile. Require operating-system drive encryption on compatible pilot hardware; escrow recovery key to approved Entra device record before enforcement. Keep recovery access restricted to delegated IT. | Protect staff files if a workstation is lost or stolen. Validate encryption and recovery-key escrow with the pilot, without disclosing the key in screenshots. |
| KH-Staff-Updates | Windows update-ring profile. Quality update deferral 2 days, deadline 1 day, grace 1 day; restart outside surveyed library active hours where possible. Retain feature-update choice until supported Windows version and application compatibility are confirmed. | Limit update exposure while reducing interruption to staff. Test update status, scheduled restart behaviour and critical file-share access. |

These are proposed settings, not a claim that the policies are assigned or enforced. Check current Windows edition, TPM and encryption capabilities, conflicting group policies and access to recovery keys before rollout.

For software deployment, use an approved pilot assignment of a library-required application following license, install and rollback review. Record result in the device/app status. No unapproved application deployment is included.

## Proposed compliance policy

Name: `KH-Staff-Windows-Compliance`. Platform: Windows 10 and later (target supported Windows 11 pilot only).

- Require BitLocker and an appropriate TPM-backed configuration on supported pilot hardware.
- Require Secure Boot on capable test devices.
- Require working antivirus and current Microsoft Defender security intelligence where Defender is the approved provider.
- Set minimum supported Windows build only after the actual pilot OS and organisational policy are confirmed.
- Report noncompliance in pilot before applying any Conditional Access restriction. No tenant-wide policy or real staff lockout is part of this design.

Compliance evaluates state; it does not itself configure encryption or software. A compliance status change can require device restart/reporting. Restrict recovery-key, user identifier and device inventory access; record only the evidence needed for assessment.

## Acceptance and rollback

| Check | Expected |
| --- | --- |
| Enrollment | Correct test device and pilot user appear under Intune management; no unrelated users/devices affected. |
| Profile assignment | Both pilot profiles show successful assignment and per-setting status; no conflict with existing policies. |
| Device state | Device is encrypted, compliant after reporting/restart, antivirus is active, and update configuration is applied. |
| Noncompliance test | Use an approved test-only mismatched requirement or lab device; confirm noncompliance reporting without disabling production protection. |
| Business continuity | Staff authentication and approved AD share work before and after the pilot; no loss of local data. |
| Rollback | Remove pilot assignment only after reviewing its effects; record recovery key and policy state; follow the tenant-approved process rather than automatically wiping or decrypting a device. |

## Sources

Microsoft Learn, checked 29 December 2026:

- [Automatic Windows MDM enrollment and licensing prerequisites](https://learn.microsoft.com/mem/intune/enrollment/windows-enroll)
- [Entra join deployment planning](https://learn.microsoft.com/en-us/entra/identity/devices/device-join-plan)
- [BitLocker encryption policy](https://learn.microsoft.com/intune/device-configuration/endpoint-security/encrypt-bitlocker-windows)
- [Windows update ring settings](https://learn.microsoft.com/en-us/intune/device-updates/windows/ref-update-ring-settings)
- [Windows compliance settings](https://learn.microsoft.com/en-us/intune/device-security/compliance/ref-windows-settings)

The group names, pilot scope and specific policy settings are proposed Knowledge Hub design choices. Authentication, licensing, role permissions, device inventory and actual status remain unverified.
