"""Merge Sukka's Surge rules without allowing IP rules to trigger DNS."""

import argparse
from pathlib import Path

from export_rules import IP_TYPES, parse_rules


IP_RULE_TYPES = IP_TYPES | {"IP-ASN"}
NON_IP_RULE_TYPES = {
    "DOMAIN", "DOMAIN-SUFFIX", "DOMAIN-KEYWORD", "DOMAIN-WILDCARD",
    "DOMAIN-REGEX", "PROCESS-NAME", "USER-AGENT", "URL-REGEX",
}


def merge(output, sources):
    non_ip_rules = set()
    ip_rules = set()
    for source in sources:
        is_ip = source.parent.name == "ip"
        expected = IP_RULE_TYPES if is_ip else NON_IP_RULE_TYPES
        rules = set()
        for kind, value in parse_rules(source):
            if kind not in expected:
                raise ValueError(f"{source}: unexpected rule type {kind}")
            if is_ip:
                value = value.split(",", 1)[0] + ",no-resolve"
            rules.add(f"{kind},{value}")
        if not rules:
            raise ValueError(f"{source}: no rules found")
        (ip_rules if is_ip else non_ip_rules).update(rules)

    output.write_text(
        "\n".join(sorted(non_ip_rules) + sorted(ip_rules)) + "\n",
        encoding="utf-8",
        newline="\n",
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("sources", nargs="+", type=Path)
    args = parser.parse_args()
    merge(args.output, args.sources)
