import json
from contextlib import contextmanager
from pathlib import Path
import unittest
from unittest.mock import patch

from export_rules import export


@contextmanager
def rules_directory(files):
    def read_text(path, **kwargs):
        return files[path.name]

    def write_text(path, content, **kwargs):
        files[path.name] = content

    with patch.object(Path, "read_text", read_text), patch.object(Path, "write_text", write_text):
        yield Path(".")


class ExportRulesTest(unittest.TestCase):
    def test_regions_are_independent_and_have_correct_formats(self):
        files = {}
        with rules_directory(files) as directory:
            cn = (
                "DOMAIN,example.cn\nDOMAIN-SUFFIX,example.cn\nDOMAIN-KEYWORD,example\n"
                "IP-CIDR,192.0.2.0/24,no-resolve\nIP-CIDR6,2001:db8::/32\n"
                "IP-ASN,64500,no-resolve\nPROCESS-NAME,com.example.app\n"
                "USER-AGENT,Example*\nDOMAIN,example.cn\n"
            )
            gl = "DOMAIN,example.net\nIP-CIDR,203.0.113.0/24\n"
            (directory / "cn_merged.txt").write_text(cn, encoding="utf-8")
            (directory / "GL_merged.txt").write_text(gl, encoding="utf-8")
            export("cn", directory)
            export("gl", directory)

            def read(name):
                return (directory / name).read_text(encoding="utf-8")

            direct = json.loads(read("v2rayn_import_rules.json"))
            proxy = json.loads(read("v2rayn_gl_proxy.json"))
            self.assertEqual([rule["outboundTag"] for rule in direct], ["direct", "direct"])
            self.assertEqual([rule["outboundTag"] for rule in proxy], ["proxy", "proxy"])
            self.assertEqual(direct[0]["domain"], ["domain:example.cn", "full:example.cn", "keyword:example"])
            self.assertEqual(direct[1]["ip"], ["192.0.2.0/24", "2001:db8::/32"])
            self.assertEqual(proxy[0]["domain"], ["full:example.net"])
            self.assertEqual(proxy[1]["ip"], ["203.0.113.0/24"])

            self.assertEqual(read("mihomo_cn.list").count("DOMAIN,example.cn\n"), 1)
            self.assertIn("IP-ASN,64500,no-resolve\n", read("mihomo_cn.list"))
            self.assertIn("IP-CIDR,192.0.2.0/24,no-resolve\n", read("mihomo_cn.list"))
            self.assertIn("PROCESS-NAME,com.example.app\n", read("mihomo_cn.list"))
            self.assertNotIn("USER-AGENT", read("mihomo_cn.list"))
            self.assertEqual(read("mihomo_gl.list"), gl)

            self.assertEqual(json.loads(read("sing-box_cn.json")), {
                "version": 2,
                "rules": [
                    {"domain": ["example.cn"]},
                    {"domain_keyword": ["example"]},
                    {"domain_suffix": ["example.cn"]},
                    {"ip_cidr": ["192.0.2.0/24", "2001:db8::/32"]},
                    {"package_name": ["com.example.app"]},
                    {"process_name": ["com.example.app"]},
                ],
            })
            self.assertEqual(json.loads(read("sing-box_gl.json"))["rules"], [
                {"domain": ["example.net"]}, {"ip_cidr": ["203.0.113.0/24"]},
            ])
            self.assertEqual(read("cn_merged.txt"), cn)
            self.assertEqual(read("GL_merged.txt"), gl)

    def test_invalid_or_empty_input_does_not_overwrite_outputs(self):
        files = {}
        with rules_directory(files) as directory:
            source = directory / "cn_merged.txt"
            output = directory / "mihomo_cn.list"
            output.write_text("existing", encoding="utf-8")
            for rules in ("# No rules\n", "IP-CIDR,invalid\n", "404: Not Found\n"):
                with self.subTest(rules=rules):
                    source.write_text(rules, encoding="utf-8")
                    with self.assertRaises(ValueError):
                        export("cn", directory)
                    self.assertEqual(output.read_text(encoding="utf-8"), "existing")


if __name__ == "__main__":
    unittest.main()
