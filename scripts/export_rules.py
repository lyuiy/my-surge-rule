"""Export client rule sets from the existing merged Surge lists."""

import argparse
from collections import Counter, defaultdict
from ipaddress import ip_network
import json
from pathlib import Path
import re


DOMAIN_FIELDS = {
    "DOMAIN": ("full", "domain"),
    "DOMAIN-SUFFIX": ("domain", "domain_suffix"),
    "DOMAIN-KEYWORD": ("keyword", "domain_keyword"),
    "DOMAIN-REGEX": ("regexp", "domain_regex"),
}
IP_TYPES = {"IP-CIDR", "IP-CIDR6"}
SOURCES = {
    "cn": ("cn_merged.txt", "direct", "大陆"),
    "gl": ("GL_merged.txt", "proxy", "国外"),
}


def parse_rules(source):
    for number, raw in enumerate(source.read_text(encoding="utf-8-sig").splitlines(), 1):
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        kind, separator, payload = line.partition(",")
        if not separator and "." in line and "/" not in line and not any(c.isspace() for c in line):
            kind, payload = "DOMAIN-SUFFIX", line
        elif not separator or not payload.strip():
            raise ValueError(f"{source}:{number}: invalid rule: {line!r}")
        kind, payload = kind.strip().upper(), payload.strip()
        if kind in IP_TYPES or kind == "IP-ASN":
            parts = [part.strip() for part in payload.split(",")]
            if not parts[0] or any(part != "no-resolve" for part in parts[1:]):
                raise ValueError(f"{source}:{number}: unsupported IP rule: {line!r}")
            if kind in IP_TYPES:
                parts[0] = str(ip_network(parts[0], strict=False))
            elif not parts[0].isascii() or not parts[0].isdecimal():
                raise ValueError(f"{source}:{number}: invalid ASN: {line!r}")
            payload = ",".join(parts)
        yield kind, payload


def export(region, directory):
    source, outbound, label = SOURCES[region]
    suffix = region.upper()
    mihomo = set()
    domains, ips = set(), set()
    headless = defaultdict(set)
    skipped = defaultdict(Counter)
    for kind, payload in parse_rules(directory / source):
        if kind == "DOMAIN-WILDCARD":
            kind = "DOMAIN-REGEX"
            pattern = re.escape(payload).replace(r"\*", ".*").replace(r"\?", ".")
            payload = f"^{pattern}$"
        if kind in DOMAIN_FIELDS:
            xray_prefix, singbox_field = DOMAIN_FIELDS[kind]
            domains.add(f"{xray_prefix}:{payload}")
            headless[singbox_field].add(payload)
        elif kind in IP_TYPES:
            address = payload.split(",", 1)[0]
            ips.add(address)
            headless["ip_cidr"].add(address)
        elif kind == "PROCESS-NAME":
            skipped["v2rayN"][kind] += 1
            headless["process_name"].add(payload)
            # The current Surge process rules include Android application IDs.
            if payload.count(".") >= 2 and all(part.isidentifier() for part in payload.split(".")):
                headless["package_name"].add(payload)
        else:
            skipped["v2rayN"][kind] += 1
            skipped["sing-box"][kind] += 1

        if kind in DOMAIN_FIELDS or kind in IP_TYPES or kind in {"PROCESS-NAME", "IP-ASN"}:
            # Unlike the JSON formats, classical rule providers can retain no-resolve.
            mihomo.add(f"{kind},{payload}")
        else:
            skipped["Mihomo"][kind] += 1

    if not domains and not ips:
        raise ValueError(f"{source}: no domain or IP rules; refusing to publish")

    policy = "直连" if outbound == "direct" else "代理"
    v2rayn = [
        {"enabled": True, "remarks": f"{label}{name}{policy}", "outboundTag": outbound, key: sorted(values)}
        for name, key, values in (("域名", "domain", domains), ("IP", "ip", ips))
        if values
    ]
    # Separate headless entries are OR'ed. Combining processes with destinations
    # in one entry would require both to match and change the Surge semantics.
    singbox = {"version": 2, "rules": [{field: sorted(values)} for field, values in sorted(headless.items())]}

    (directory / f"v2rayn_{suffix}.json").write_text(json.dumps(v2rayn, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
    (directory / f"mihomo_{suffix}.list").write_text("\n".join(sorted(mihomo)) + "\n", encoding="utf-8", newline="\n")
    (directory / f"sing-box_{suffix}.json").write_text(json.dumps(singbox, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

    print(f"{source}: {len(domains)} domain rules, {len(ips)} networks, {len(mihomo)} Mihomo rules")
    for client, counts in sorted(skipped.items()):
        print(f"{client}: skipped " + ", ".join(f"{kind} ({count})" for kind, count in sorted(counts.items())))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("region", choices=(*SOURCES, "all"))
    args = parser.parse_args()
    for region in SOURCES if args.region == "all" else (args.region,):
        export(region, Path.cwd())


if __name__ == "__main__":
    main()
