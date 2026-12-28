自用分流规则合集。CN 用于国内直连，GL 用于国外代理。

## 自动生成的客户端规则集

每日同步 [Sukka Ruleset](https://github.com/SukkaW/Surge) 的 [官方发布仓库](https://github.com/SukkaLab/ruleset.skk.moe)。CN 引用国内常见服务、网易云音乐及中国 IPv4 和 IPv6 网段。GL 引用国外常见服务、流媒体、AI 和 Telegram。规则重叠时，以客户端中的规则排列顺序为准。

域名和客户端规则来自上游的 `non_ip` 清单。Surge 与 Mihomo 的所有 IP 规则都带 `no-resolve`，只匹配已有的目标 IP。v2rayN 使用 Xray 时，请在路由设置里将 `domainStrategy` 设为 `AsIs`，避免匹配 IP 时额外解析域名。sing-box 的规则集匹配目标已有的 IP，DNS 行为由外层路由配置控制。

规则数据由 [Sukka 及贡献者](https://github.com/SukkaW/Surge/graphs/contributors) 维护。上游 `List/ip/china_ip.conf` 源于 [chnroutes2](https://github.com/misakaio/chnroutes2)，采用 [CC BY-SA 2.0](https://creativecommons.org/licenses/by-sa/2.0/) 协议。其余上游清单采用 [AGPL-3.0](https://github.com/SukkaW/Surge/blob/master/LICENSE)。本项目合并清单、给 IP 规则添加 `no-resolve`，并生成各客户端格式。

| 客户端 | 国内直连 | 国外代理 |
| --- | --- | --- |
| Surge | [cn_merged.txt](cn_merged.txt) | [GL_merged.txt](GL_merged.txt) |
| v2rayN（GUI 导入） | [v2rayn_CN.json](v2rayn_CN.json) | [v2rayn_GL.json](v2rayn_GL.json) |
| Mihomo（classical / text） | [mihomo_CN.list](mihomo_CN.list) | [mihomo_GL.list](mihomo_GL.list) |
| sing-box（source JSON） | [sing-box_CN.json](sing-box_CN.json) | [sing-box_GL.json](sing-box_GL.json) |

v2rayN 在路由规则设置里分别导入这两份 JSON；国内文件的 `outboundTag` 是 `direct`，国外是 `proxy`。客户端规则集的 Raw URL 区分大小写，已有远程引用请换成上表的新文件名。

### Mihomo 远程引用

将以下条目合并进已有配置。把 `PROXY` 改为自己的代理组名称，并把这两条放在兜底 `MATCH` 前。示例中国内优先；如需国外优先，调整两条规则的顺序。

```yaml
rule-providers:
  my-cn:
    type: http
    behavior: classical
    format: text
    url: https://raw.githubusercontent.com/lyuiy/my-surge-rule/main/mihomo_CN.list
    interval: 86400
  my-gl:
    type: http
    behavior: classical
    format: text
    url: https://raw.githubusercontent.com/lyuiy/my-surge-rule/main/mihomo_GL.list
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
      {"tag": "my-cn", "type": "remote", "format": "source", "url": "https://raw.githubusercontent.com/lyuiy/my-surge-rule/main/sing-box_CN.json", "update_interval": "1d"},
      {"tag": "my-gl", "type": "remote", "format": "source", "url": "https://raw.githubusercontent.com/lyuiy/my-surge-rule/main/sing-box_GL.json", "update_interval": "1d"}
    ],
    "rules": [
      {"rule_set": "my-cn", "action": "route", "outbound": "direct"},
      {"rule_set": "my-gl", "action": "route", "outbound": "proxy"}
    ]
  }
}
```

转换时，域名通配规则会以正则形式导出。`USER-AGENT` 仅留在原 Surge 产物；`IP-ASN` 和 IP 的 `no-resolve` 保留在 Mihomo，v2rayN 与 sing-box 不做等价转换。v2rayN 导入文件仍只包含域名和 IP 项；进程名规则会生成到 Mihomo 与 sing-box，实际能否匹配取决于客户端、操作系统和流量接入方式。
