// The upstream shell has no Chinese locale hook. Limit substitutions to panel UI.
const labels: Record<string, string> = {
  "About & README": "关于与说明",
  "Settings saved.": "设置已保存。",
  "Configure Oracle Cloud Infrastructure in Settings to add devices and entities.":
    "请在设置中配置 Oracle Cloud Infrastructure 以添加设备和实体。",
  "Show only issues": "仅显示问题",
  "Hide attributes": "收起属性",
  Reconfigure: "重新配置",
  "Add entry": "添加配置条目",
  Integration: "集成",
  "No entries found": "未找到配置条目",
  "Release notes": "发行说明",
  Troubleshooting: "故障排查",
  Information: "信息",
  Retry: "重试",
  "Check for updates": "检查更新",
  Updates: "更新",
  "Save Changes": "保存更改",
  Overview: "概览",
  Details: "详情",
  "Settings & About": "设置与关于",
  Settings: "设置",
  Refresh: "刷新",
  Entities: "实体",
  Devices: "设备",
  Active: "活跃",
  Issues: "问题",
  All: "全部",
  Healthy: "正常",
  Attention: "需关注",
  "Copy ID": "复制 ID",
  "Copy Entity ID": "复制实体 ID",
  "Open HA History & More Info": "查看历史和详情",
  "Inspect Attributes": "查看属性",
  "Hide Attrs": "收起属性",
  Attrs: "属性",
  "Search entities, states, or IDs...": "搜索实体、状态或 ID…",
  "No data available": "暂无数据",
  "No extra attributes reported.": "没有额外属性。",
  "No matching entities": "没有匹配的实体",
  "No entities registered yet": "尚未注册实体",
  "Clear Filters": "清除筛选",
  "Open Settings": "打开设置",
  "Try clearing the search query or platform filter.":
    "请清除搜索词或平台筛选条件。",
  "binary sensor": "二进制传感器",
  "device tracker": "设备跟踪器",
  sensor: "传感器",
  button: "按钮",
  update: "更新",
  entities: "个实体",
  Configuration: "配置",
  About: "关于",
  Save: "保存",
  Cancel: "取消",
  Close: "关闭",
  Back: "返回",
  Reload: "重新加载",
  Status: "状态",
  Diagnostics: "诊断",
  Health: "健康状态",
  Version: "版本",
  Availability: "可用率",
  "Tracked Entities": "跟踪实体",
  "Active / Running": "活跃 / 运行中",
  "Offline / Unknown": "离线 / 未知",
  "Integration Domain": "集成域",
  "Total Entities": "实体总数",
  "Available Entities": "可用实体",
  "Unavailable / Unknown": "不可用 / 未知",
  "Availability Ratio": "可用率",
  "Compute Resource Entities": "计算资源实体",
  "Active / Running States": "活跃 / 运行状态",
  Press: "按下",
  "Loading...": "加载中…",
  Documentation: "文档",
  Support: "支持",
  Changelog: "更新日志",
  License: "许可证",
  "Report issue": "报告问题",
  General: "常规",
  Search: "搜索",
  "Save changes": "保存更改",
  Reset: "重置",
  Advanced: "高级",
  Config: "配置",
  Options: "选项",
  Restart: "重启",
};
export function translate(text: string) {
  const k = text.trim();
  const translated = Object.hasOwn(labels, k)
    ? labels[k]
    : k
        .replace(
          /(\d+) entities across (\d+) device\(s\)$/,
          "$2 台设备，共 $1 个实体",
        )
        .replace(/^(\d+) Attention$/, "$1 项需关注")
        .replace(/^(\d+) entities$/, "$1 个实体")
        .replace(
          /^(All|binary sensor|device tracker|sensor|button|Attrs|update) (\(\d+\))$/,
          (_, key, count) => labels[key] + " " + count,
        );
  return translated === k ? text : text.replace(k, translated);
}
export function localize(root: Node) {
  const walker = document.createTreeWalker(
    root,
    NodeFilter.SHOW_TEXT | NodeFilter.SHOW_ELEMENT,
    {
      acceptNode(node) {
        if (
          node instanceof Element &&
          node.matches(
            "style,script,code,pre,select,oci-monitor,.ha-ov-ent-info,.ha-ov-dev-head strong,.ha-ov-dev-meta,.ha-ov-ent-row > :not(.ha-ov-ent-main)",
          )
        )
          return NodeFilter.FILTER_REJECT;
        return NodeFilter.FILTER_ACCEPT;
      },
    },
  );
  for (let n = walker.nextNode(); n; n = walker.nextNode()) {
    if (n instanceof Text) {
      const next = translate(n.data);
      if (n.data !== next) n.data = next;
    } else if (n instanceof Element) {
      for (const attr of ["title", "aria-label", "placeholder"]) {
        const v = n.getAttribute(attr);
        if (v && translate(v) !== v) n.setAttribute(attr, translate(v));
      }
      if (n.shadowRoot) localize(n.shadowRoot);
    }
  }
}
