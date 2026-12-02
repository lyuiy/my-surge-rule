自用分流规则合集，不包含apple分流，CN是国内IP和域名大全，GL是全球IP和域名大全，所有规则引用自 blackmatrix7 感谢大佬分享，本仓库我做自用，请不要分享

## 自动生成的客户端规则集

每日同步原有上游，保留原 Surge 产物。各客户端独立使用国内（直连）和国外（代理）两份规则；规则重叠时，以客户端中的规则排列顺序为准。

| 客户端 | 国内直连 | 国外代理 |
| --- | --- | --- |
| Surge（原样保留） | [cn_merged.txt](cn_merged.txt) | [GL_merged.txt](GL_merged.txt) |
| v2rayN（GUI 导入） | [v2rayn_import_rules.json](v2rayn_import_rules.json) | [v2rayn_gl_proxy.json](v2rayn_gl_proxy.json) |
| Mihomo（classical / text） | [mihomo_cn.list](mihomo_cn.list) | [mihomo_gl.list](mihomo_gl.list) |
| sing-box（source JSON） | [sing-box_cn.json](sing-box_cn.json) | [sing-box_gl.json](sing-box_gl.json) |

v2rayN 在路由规则设置里分别导入这两份 JSON；国内文件的 `outboundTag` 是 `direct`，国外是 `proxy`。旧的 `v2rayn_cn_direct.json` 是 Xray 原生路由片段，不再生成；原 v2rayN 国内导入地址保持不变。

### Mihomo 远程引用

将以下条目合并进已有配置。把 `PROXY` 改为自己的代理组名称，并把这两条放在兜底 `MATCH` 前。示例中国内优先；如需国外优先，调整两条规则的顺序。

```yaml
rule-providers:
  my-cn:
    type: http
    behavior: classical
    format: text
    url: https://raw.githubusercontent.com/lyuiy/my-surge-rule/main/mihomo_cn.list
    interval: 86400
  my-gl:
    type: http
    behavior: classical
    format: text
    url: https://raw.githubusercontent.com/lyuiy/my-surge-rule/main/mihomo_gl.list
    interval: 86400
rules:
  - RULE-SET,my-cn,DIRECT
  - RULE-SET,my-gl,PROXY
```

### sing-box 远程引用

将两份规则集放入 `route.rule_set`，再从 `route.rules` 引用；`direct` 和 `proxy` 要与自己的出站标签一致。示例中也是国内优先，未命中的流量继续走原有规则。

```json
{
  "route": {
    "rule_set": [
      {"tag": "my-cn", "type": "remote", "format": "source", "url": "https://raw.githubusercontent.com/lyuiy/my-surge-rule/main/sing-box_cn.json", "update_interval": "1d"},
      {"tag": "my-gl", "type": "remote", "format": "source", "url": "https://raw.githubusercontent.com/lyuiy/my-surge-rule/main/sing-box_gl.json", "update_interval": "1d"}
    ],
    "rules": [
      {"rule_set": "my-cn", "action": "route", "outbound": "direct"},
      {"rule_set": "my-gl", "action": "route", "outbound": "proxy"}
    ]
  }
}
```

转换说明：`USER-AGENT` 仅留在原 Surge 产物；`IP-ASN` 和 IP 的 `no-resolve` 保留在 Mihomo，v2rayN 与 sing-box 不做等价转换。v2rayN 导入文件仍只包含域名和 IP 项；进程名规则会生成到 Mihomo 与 sing-box，实际能否匹配取决于客户端、操作系统和流量接入方式。
