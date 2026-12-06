"""Validate a subnet inventory before a network change."""
import argparse
import csv
import ipaddress
import sys
from dataclasses import dataclass
from itertools import combinations


@dataclass(frozen=True)
class Subnet:
    line: int
    name: str
    vrf: str
    network: ipaddress.IPv4Network | ipaddress.IPv6Network


def audit(stream):
    reader = csv.DictReader(stream, strict=True)
    columns = {"name", "vrf", "cidr", "gateway"}
    headers = reader.fieldnames
    if not headers or not columns.issubset(headers) or len(headers) != len(set(headers)):
        raise ValueError("CSV requires unique headers including name, vrf, cidr, gateway")

    subnets = []
    issues = []
    for row in reader:
        line = reader.line_num
        if None in row or any(value is None for value in row.values()):
            issues.append(f"line {line}: wrong number of columns")
            continue
        name, vrf, cidr, gateway = (row[key].strip() for key in ("name", "vrf", "cidr", "gateway"))
        if not name or not vrf:
            issues.append(f"line {line}: name and VRF are required")
            continue
        try:
            if "/" not in cidr or not cidr.rsplit("/", 1)[1].isascii() or not cidr.rsplit("/", 1)[1].isdigit():
                raise ValueError("CIDR must include a numeric prefix length")
            network = ipaddress.ip_network(cidr)
        except ValueError as error:
            issues.append(f"line {line}: {error}")
            continue
        subnets.append(Subnet(line, name, vrf, network))
        if gateway:
            try:
                address = ipaddress.ip_address(gateway)
                if address not in network:
                    raise ValueError(f"gateway {address} is outside {network}")
                if network.version == 4 and network.prefixlen < 31 and address in (
                    network.network_address, network.broadcast_address
                ):
                    raise ValueError(f"gateway {address} is the IPv4 network or broadcast address")
            except ValueError as error:
                issues.append(f"line {line}: {error}")

    groups = {}
    for subnet in subnets:
        groups.setdefault((subnet.vrf, subnet.network.version), []).append(subnet)
    for group in groups.values():
        for left, right in combinations(group, 2):
            if left.network.overlaps(right.network):
                issues.append(
                    f"lines {left.line} and {right.line}: {left.name} ({left.network}) overlaps "
                    f"{right.name} ({right.network}) in VRF {left.vrf}"
                )
    return len(subnets), issues


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inventory", help="path to a subnet inventory CSV")
    arguments = parser.parse_args()
    try:
        with open(arguments.inventory, encoding="utf-8-sig", newline="") as stream:
            count, issues = audit(stream)
    except (OSError, ValueError, csv.Error) as error:
        print(f"Cannot read inventory: {error}", file=sys.stderr)
        return 2

    for issue in issues:
        print(issue, file=sys.stderr)
    print(f"Checked {count} parsed subnet(s). Found {len(issues)} issue(s).")
    return 1 if issues else 0


if __name__ == "__main__":
    sys.exit(main())
