# Subnet Inventory Audit

Check proposed IPv4 and IPv6 allocations against existing allocations before a network change. Export an inventory from your IPAM or spreadsheet, add the proposed allocations, and run the audit locally. It uses Python 3.10+ and the standard library.

## Quick start

```sh
python3 audit.py examples/clean.csv
python3 audit.py examples/conflicts.csv
```

The clean inventory reports zero issues, including a subnet reused in an isolated VRF. The conflict example reports an overlap and three gateway errors. Findings identify the CSV lines involved.

## Inventory format

| Column | Value |
| --- | --- |
| `name` | A label for the subnet |
| `vrf` | A case-sensitive routing domain name. Use `default` for the global table |
| `cidr` | A network address and numeric prefix length, such as `192.0.2.0/26` |
| `gateway` | An optional IP address. Keep the column and leave the cell empty when unused |

The audit flags overlapping and duplicate prefixes within each VRF and address family. Include individual allocations in the inventory. A covering summary or IPAM container will be flagged if it overlaps a child allocation.

Gateways must belong to the specified subnet. For IPv4 prefixes through /30, network and broadcast addresses are rejected as gateways. IPv4 /31 and /32 addresses are allowed by the checker. IPv6 link-local gateways outside the listed subnet will be flagged by the membership check.

## Exit codes

| Code | Meaning |
| --- | --- |
| 0 | The audit found no issues |
| 1 | The audit found inventory issues |
| 2 | The input could not be read or the command usage was invalid |

The checker works offline against the CSV. Include every subnet relevant to the change and verify device configuration separately. The bundled CSVs use documentation address ranges.
